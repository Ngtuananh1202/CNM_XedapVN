import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  clearStoredGuestSessionId,
  closeConversation,
  createConversation,
  getConversationMessages,
  getStoredGuestSessionId,
  listConversations,
  sendMessage,
  trackProductClick,
} from '../../services/chatService';
import ChatPanel from './ChatPanel';

export default function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);
  const [lastFailedText, setLastFailedText] = useState(null);

  const initOrLoadConversation = useCallback(async () => {
    setIsLoadingHistory(true);
    setErrorMessage(null);
    try {
      const guestId = getStoredGuestSessionId();
      const list = await listConversations(guestId);
      const openConv = list.find((c) => c.status === 'OPEN');
      if (openConv) {
        try {
          const detail = await getConversationMessages(openConv.id, guestId);
          setConversationId(openConv.id);
          setMessages(detail.messages || []);
          return;
        } catch (err) {
          const status = err?.response?.status;
          if (status !== 403 && status !== 404) {
            throw err;
          }
          if (status === 403) {
            clearStoredGuestSessionId();
          }
        }
      }
      const created = await createConversation(getStoredGuestSessionId());
      setConversationId(created.id);
      setMessages([]);
    } catch {
      setErrorMessage('Không kết nối được tới Trợ lý AI. Vui lòng thử lại.');
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    if (isOpen && conversationId === null && !isLoadingHistory) {
      initOrLoadConversation();
    }
  }, [isOpen, conversationId, isLoadingHistory, initOrLoadConversation]);

  const handleRefresh = async () => {
    setErrorMessage(null);
    try {
      let guestForNew = getStoredGuestSessionId();
      if (conversationId) {
        try {
          await closeConversation(conversationId);
        } catch (err) {
          const status = err?.response?.status;
          if (status !== 403 && status !== 404 && status !== 400) {
            throw err;
          }
          if (status === 403) {
            clearStoredGuestSessionId();
            guestForNew = null;
          }
        }
      }
      const created = await createConversation(guestForNew);
      setConversationId(created.id);
      setMessages([]);
    } catch {
      setErrorMessage('Không thể làm mới hội thoại.');
    }
  };

  const handleSend = async (text) => {
    setErrorMessage(null);
    setLastFailedText(null);
    setIsSending(true);
    try {
      let targetConvId = conversationId;
      if (!targetConvId) {
        const created = await createConversation();
        targetConvId = created.id;
        setConversationId(created.id);
      }
      try {
        const res = await sendMessage(targetConvId, text);
        setMessages((prev) => [...prev, res.user_message, res.bot_message]);
      } catch (err) {
        const status = err?.response?.status;
        if (status === 403 || status === 404 || status === 400) {
          // Hội thoại cũ hết hạn/đóng hoặc cookie guest không khớp: tự tạo hội thoại mới và gửi lại
          const fallbackGuest = status === 403 ? null : getStoredGuestSessionId();
          const created = await createConversation(fallbackGuest);
          setConversationId(created.id);
          const res = await sendMessage(created.id, text, created.guest_session_id);
          setMessages([res.user_message, res.bot_message]);
          return;
        }
        throw err;
      }
    } catch {
      setLastFailedText(text);
      setErrorMessage('Gửi tin nhắn thất bại. Kiểm tra kết nối API và thử lại.');
    } finally {
      setIsSending(false);
    }
  };

  const handleRetry = () => {
    if (lastFailedText) {
      handleSend(lastFailedText);
    } else {
      initOrLoadConversation();
    }
  };

  const handleProductClick = async (messageId, product) => {
    try {
      await trackProductClick(messageId, product.variant_id);
    } catch {
      // Không chặn trải nghiệm người dùng nếu tracking click lỗi
    }
  };

  return (
    <div className="fixed bottom-5 right-5 z-50">
      {isOpen ? (
        <div className="flex h-[540px] w-[370px] max-w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-2xl">
          <header className="flex items-center justify-between bg-[#0A843C] px-4 py-3 text-white">
            <div className="flex items-center gap-2">
              <span className="material-symbols-outlined text-xl">smart_toy</span>
              <div>
                <h2 className="text-sm font-bold leading-tight">Trợ lý AI VeloYellow</h2>
                <Link
                  to="/assistant"
                  className="text-[11px] text-green-100 underline hover:text-white"
                >
                  Mở trang tư vấn đầy đủ
                </Link>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={handleRefresh}
                title="Làm mới cuộc trò chuyện"
                className="rounded-lg p-1.5 text-green-100 transition hover:bg-white/15 hover:text-white"
              >
                <span className="material-symbols-outlined text-lg">refresh</span>
              </button>
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                title="Thu gọn"
                className="rounded-lg p-1.5 text-green-100 transition hover:bg-white/15 hover:text-white"
              >
                <span className="material-symbols-outlined text-lg">close</span>
              </button>
            </div>
          </header>

          <div className="min-h-0 flex-1">
            <ChatPanel
              messages={messages}
              isLoadingHistory={isLoadingHistory}
              isSending={isSending}
              errorMessage={errorMessage}
              onRetry={handleRetry}
              onSendMessage={handleSend}
              onProductClick={handleProductClick}
              variant="widget"
              showInlineChips
            />
          </div>
        </div>
      ) : (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          aria-label="Mở Trợ lý AI VeloYellow"
          className="flex h-14 w-14 items-center justify-center rounded-full bg-[#0A843C] text-white shadow-lg transition hover:scale-105 hover:bg-[#086c31]"
        >
          <span className="material-symbols-outlined text-2xl">smart_toy</span>
        </button>
      )}
    </div>
  );
}


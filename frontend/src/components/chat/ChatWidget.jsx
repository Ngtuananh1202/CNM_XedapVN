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
    <div className="pointer-events-none fixed bottom-3 left-3 right-3 z-50 flex flex-col items-end sm:bottom-5 sm:left-auto sm:right-5">
      <div
        aria-hidden={!isOpen}
        className={`flex h-[min(560px,calc(100vh-5.5rem))] w-full origin-bottom-right flex-col overflow-hidden rounded-2xl border border-outline bg-surface shadow-2xl transition-all duration-200 ease-out sm:w-[380px] ${
          isOpen
            ? 'pointer-events-auto translate-y-0 scale-100 opacity-100'
            : 'pointer-events-none invisible translate-y-3 scale-95 opacity-0'
        }`}
      >
        <header className="flex items-center justify-between rounded-t-2xl bg-primary px-4 py-3 text-on-primary">
          <div className="flex min-w-0 items-center gap-2.5">
            <span className="material-symbols-outlined shrink-0 text-xl">smart_toy</span>
            <div className="min-w-0">
              <h2 className="truncate text-sm font-bold leading-tight">Trợ lý AI VeloYellow</h2>
              <Link
                to="/assistant"
                onClick={() => setIsOpen(false)}
                className="text-[11px] text-on-primary/85 underline transition hover:text-on-primary"
              >
                Mở trang tư vấn đầy đủ
              </Link>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-1">
            <button
              type="button"
              onClick={handleRefresh}
              title="Làm mới cuộc trò chuyện"
              className="rounded-full p-1.5 text-on-primary/85 transition hover:bg-on-primary/15 hover:text-on-primary"
            >
              <span className="material-symbols-outlined text-lg">refresh</span>
            </button>
            <button
              type="button"
              onClick={() => setIsOpen(false)}
              title="Thu gọn"
              className="rounded-full p-1.5 text-on-primary/85 transition hover:bg-on-primary/15 hover:text-on-primary"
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

      {!isOpen && (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          aria-label="Mở Trợ lý AI VeloYellow"
          className="pointer-events-auto flex h-14 w-14 items-center justify-center rounded-full bg-primary text-on-primary shadow-xl transition duration-200 hover:scale-105 hover:bg-primary-hover active:scale-95"
        >
          <span className="material-symbols-outlined text-2xl">smart_toy</span>
        </button>
      )}
    </div>
  );
}

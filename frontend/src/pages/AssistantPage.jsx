import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import ChatPanel from '../components/chat/ChatPanel';
import QuickSuggestionChips from '../components/chat/QuickSuggestionChips';
import {
  clearStoredGuestSessionId,
  closeConversation,
  createConversation,
  getConversationMessages,
  getStoredGuestSessionId,
  listConversations,
  sendMessage,
  trackProductClick,
} from '../services/chatService';

export default function AssistantPage() {
  const [conversations, setConversations] = useState([]);
  const [activeConvId, setActiveConvId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [isLoadingHistory, setIsLoadingHistory] = useState(true);
  const [isSending, setIsSending] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);
  const [lastFailedText, setLastFailedText] = useState(null);

  const loadHistory = useCallback(async () => {
    setIsLoadingHistory(true);
    setErrorMessage(null);
    try {
      const guestId = getStoredGuestSessionId();
      let list = await listConversations(guestId);
      if (list.length === 0) {
        const created = await createConversation(guestId);
        list = [created];
      }
      const target = list.find((c) => c.status === 'OPEN') || list[0];
      try {
        const detail = await getConversationMessages(target.id);
        setConversations(list);
        setActiveConvId(target.id);
        setMessages(detail.messages || []);
      } catch (err) {
        const status = err?.response?.status;
        if (status !== 403 && status !== 404) {
          throw err;
        }
        if (status === 403) {
          clearStoredGuestSessionId();
        }
        const created = await createConversation(status === 403 ? null : guestId);
        setConversations([created]);
        setActiveConvId(created.id);
        setMessages([]);
      }
    } catch {
      setErrorMessage('Không thể tải lịch sử tư vấn. Vui lòng thử lại.');
    } finally {
      setIsLoadingHistory(false);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleSelectConversation = async (convId) => {
    setActiveConvId(convId);
    setIsLoadingHistory(true);
    setErrorMessage(null);
    try {
      const detail = await getConversationMessages(convId);
      setMessages(detail.messages || []);
    } catch {
      setErrorMessage('Không thể tải nội dung cuộc trò chuyện.');
    } finally {
      setIsLoadingHistory(false);
    }
  };

  const handleNewConversation = async () => {
    setErrorMessage(null);
    try {
      const created = await createConversation();
      setConversations((prev) => [created, ...prev]);
      setActiveConvId(created.id);
      setMessages([]);
    } catch {
      setErrorMessage('Không thể tạo cuộc trò chuyện mới.');
    }
  };

  const handleRefreshActive = async () => {
    setErrorMessage(null);
    try {
      let guestForNew = getStoredGuestSessionId();
      if (activeConvId) {
        try {
          await closeConversation(activeConvId);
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
      const updatedList = await listConversations(created.guest_session_id);
      setConversations(updatedList.length > 0 ? updatedList : [created]);
      setActiveConvId(created.id);
      setMessages([]);
    } catch {
      setErrorMessage('Không thể làm mới cuộc trò chuyện.');
    }
  };

  const handleSend = async (text) => {
    setErrorMessage(null);
    setLastFailedText(null);
    setIsSending(true);
    try {
      let targetId = activeConvId;
      if (!targetId) {
        const created = await createConversation();
        targetId = created.id;
        setActiveConvId(created.id);
      }
      try {
        const res = await sendMessage(targetId, text);
        setMessages((prev) => [...prev, res.user_message, res.bot_message]);
        setConversations((prev) => {
          const others = prev.filter((c) => c.id !== res.conversation.id);
          return [res.conversation, ...others];
        });
      } catch (err) {
        const status = err?.response?.status;
        if (status === 403 || status === 404 || status === 400) {
          const fallbackGuest = status === 403 ? null : getStoredGuestSessionId();
          const created = await createConversation(fallbackGuest);
          setActiveConvId(created.id);
          const res = await sendMessage(created.id, text, created.guest_session_id);
          setMessages([res.user_message, res.bot_message]);
          setConversations((prev) => {
            const others = prev.filter((c) => c.id !== res.conversation.id);
            return [res.conversation, ...others];
          });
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

  const handleProductClick = async (messageId, product) => {
    try {
      await trackProductClick(messageId, product.variant_id);
    } catch {
      // Bỏ qua lỗi tracking click
    }
  };

  return (
    <div className="min-h-screen bg-gray-100 p-4 md:p-6">
      <div className="mx-auto flex h-[calc(100vh-3rem)] max-w-6xl overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-sm">
        {/* Cột trái: Lịch sử tư vấn */}
        <aside className="hidden w-80 shrink-0 flex-col border-r border-gray-200 bg-white md:flex">
          <div className="border-b border-gray-200 p-4">
            <div className="mb-3 flex items-center justify-between">
              <h1 className="text-base font-bold text-gray-900">Lịch sử tư vấn</h1>
              <Link to="/" className="text-xs font-medium text-[#0A843C] hover:underline">
                Trang chủ
              </Link>
            </div>
            <button
              type="button"
              onClick={handleNewConversation}
              className="w-full rounded-xl bg-[#0A843C] px-3 py-2 text-sm font-semibold text-white transition hover:bg-[#086c31]"
            >
              + Cuộc trò chuyện mới
            </button>
          </div>

          <div className="flex-1 space-y-1.5 overflow-y-auto p-3">
            {conversations.map((conv) => {
              const isActive = conv.id === activeConvId;
              return (
                <button
                  key={conv.id}
                  type="button"
                  onClick={() => handleSelectConversation(conv.id)}
                  className={`w-full rounded-xl border p-3 text-left transition ${
                    isActive
                      ? 'border-[#0A843C] bg-[#F0FDF4]'
                      : 'border-gray-200 bg-white hover:bg-gray-50'
                  }`}
                >
                  <p className="truncate text-sm font-semibold text-gray-900">{conv.title}</p>
                  {conv.subtitle && (
                    <p className="mt-0.5 truncate text-xs text-gray-500">{conv.subtitle}</p>
                  )}
                </button>
              );
            })}
          </div>

          <div className="border-t border-gray-200 p-3">
            <p className="mb-2 text-xs font-semibold text-gray-500">Gợi ý nhanh</p>
            <QuickSuggestionChips onSelect={handleSend} disabled={isSending} />
          </div>
        </aside>

        {/* Cột phải: Khung chat UC-03 */}
        <section className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-gray-200 bg-[#0A843C] px-5 py-3.5 text-white">
            <div className="flex items-center gap-3">
              <span className="material-symbols-outlined text-2xl">smart_toy</span>
              <div>
                <h2 className="text-base font-bold">Trợ lý AI VeloYellow</h2>
                <p className="text-xs text-green-100">
                  Đang trực tuyến · Tư vấn chọn xe và phụ tùng
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleRefreshActive}
              className="inline-flex items-center gap-1.5 rounded-xl bg-white/15 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-white/25"
            >
              <span className="material-symbols-outlined text-base">refresh</span>
              <span>Làm mới</span>
            </button>
          </header>

          <div className="min-h-0 flex-1">
            <ChatPanel
              messages={messages}
              isLoadingHistory={isLoadingHistory}
              isSending={isSending}
              errorMessage={errorMessage}
              onRetry={() => (lastFailedText ? handleSend(lastFailedText) : loadHistory())}
              onSendMessage={handleSend}
              onProductClick={handleProductClick}
              variant="full"
              showInlineChips={false}
            />
          </div>
        </section>
      </div>
    </div>
  );
}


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
  const [showMobileHistory, setShowMobileHistory] = useState(false);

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
    setShowMobileHistory(false);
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
    setShowMobileHistory(false);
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
    <div className="min-h-screen bg-surface-container-high p-2 sm:p-4 md:p-6">
      <div className="mx-auto flex h-[calc(100vh-1rem)] max-w-6xl flex-col overflow-hidden rounded-2xl border border-outline bg-surface shadow-sm sm:h-[calc(100vh-2rem)] md:h-[calc(100vh-3rem)] md:flex-row">
        {/* Cột trái (hoặc xếp trên ở màn hình hẹp): Lịch sử tư vấn */}
        <aside className="flex shrink-0 flex-col border-b border-outline bg-surface md:w-80 md:border-b-0 md:border-r">
          <div className="border-b border-outline p-3 sm:p-4">
            <div className="mb-2.5 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold text-on-surface">Lịch sử tư vấn</h1>
                <button
                  type="button"
                  onClick={() => setShowMobileHistory((prev) => !prev)}
                  className="inline-flex items-center gap-1 rounded-full border border-outline px-2.5 py-0.5 text-xs font-medium text-on-surface-variant transition hover:bg-surface-container-high md:hidden"
                >
                  <span>{showMobileHistory ? 'Thu gọn' : `Xem (${conversations.length})`}</span>
                  <span className="material-symbols-outlined text-sm">
                    {showMobileHistory ? 'expand_less' : 'expand_more'}
                  </span>
                </button>
              </div>
              <Link to="/" className="text-xs font-semibold text-primary hover:underline">
                Trang chủ
              </Link>
            </div>
            <button
              type="button"
              onClick={handleNewConversation}
              className="w-full rounded-full bg-primary px-3.5 py-2 text-sm font-semibold text-on-primary transition hover:bg-primary-hover"
            >
              + Cuộc trò chuyện mới
            </button>
          </div>

          <div
            className={`flex-1 space-y-1.5 overflow-y-auto p-3 [scrollbar-width:thin] ${
              showMobileHistory ? 'max-h-52 md:max-h-none' : 'hidden md:block'
            }`}
          >
            {conversations.map((conv) => {
              const isActive = conv.id === activeConvId;
              return (
                <button
                  key={conv.id}
                  type="button"
                  onClick={() => handleSelectConversation(conv.id)}
                  className={`w-full rounded-xl border p-3 text-left transition ${
                    isActive
                      ? 'border-primary/40 bg-success-container/60'
                      : 'border-outline bg-surface hover:bg-surface-container-high'
                  }`}
                >
                  <p className="truncate text-sm font-semibold text-on-surface">{conv.title}</p>
                  {conv.subtitle && (
                    <p className="mt-0.5 truncate text-xs text-on-surface-variant">
                      {conv.subtitle}
                    </p>
                  )}
                </button>
              );
            })}
          </div>

          <div className="hidden border-t border-outline p-3 md:block">
            <p className="mb-2 text-xs font-semibold text-on-surface-variant">Gợi ý nhanh</p>
            <QuickSuggestionChips onSelect={handleSend} disabled={isSending} />
          </div>
        </aside>

        {/* Cột phải: Khung chat UC-03 */}
        <section className="flex min-h-0 min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between gap-2 border-b border-outline bg-primary px-4 py-3 text-on-primary sm:px-5 sm:py-3.5">
            <div className="flex min-w-0 items-center gap-3">
              <span className="material-symbols-outlined shrink-0 text-2xl">smart_toy</span>
              <div className="min-w-0">
                <h2 className="truncate text-base font-bold">Trợ lý AI VeloYellow</h2>
                <p className="truncate text-xs text-on-primary/85">
                  Đang trực tuyến · Tư vấn chọn xe và phụ tùng
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={handleRefreshActive}
              className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-on-primary/15 px-3 py-1.5 text-xs font-semibold text-on-primary transition hover:bg-on-primary/25"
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

import { useEffect, useRef, useState } from 'react';
import ChatMessageBubble from './ChatMessageBubble';
import QuickSuggestionChips from './QuickSuggestionChips';

export default function ChatPanel({
  messages = [],
  isLoadingHistory = false,
  isSending = false,
  errorMessage = null,
  onRetry,
  onSendMessage,
  onProductClick,
  variant = 'widget',
  showInlineChips = true,
}) {
  const [input, setInput] = useState('');
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isSending]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isSending) return;
    setInput('');
    await onSendMessage(trimmed);
  };

  return (
    <div className="flex h-full min-h-0 flex-col bg-gray-50">
      <div className="flex-1 space-y-3 overflow-y-auto p-3.5">
        {isLoadingHistory ? (
          <div className="flex h-full items-center justify-center text-sm text-gray-500">
            Đang tải lịch sử hội thoại...
          </div>
        ) : messages.length === 0 ? (
          <div className="space-y-3">
            <div className="rounded-2xl rounded-bl-sm border border-gray-200 bg-white p-3.5 text-sm text-gray-800 shadow-sm">
              <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold text-[#0A843C]">
                <span className="material-symbols-outlined text-sm">smart_toy</span>
                <span>Trợ lý AI</span>
              </div>
              <p className="leading-relaxed">
                Xin chào! Mình là trợ lý tư vấn xe đạp VeloYellow. Bạn cho mình biết chiều cao,
                ngân sách và nhu cầu (đi phố, địa hình hay đường trường) để mình gợi ý mẫu xe phù hợp nhé!
              </p>
            </div>
            {showInlineChips && (
              <QuickSuggestionChips onSelect={onSendMessage} disabled={isSending} />
            )}
          </div>
        ) : (
          messages.map((msg) => (
            <ChatMessageBubble
              key={msg.id}
              message={msg}
              variant={variant}
              onProductClick={onProductClick}
            />
          ))
        )}

        {isSending && (
          <div className="flex justify-start">
            <div className="rounded-2xl border border-gray-200 bg-white px-3.5 py-2 text-xs text-gray-500 shadow-sm">
              Trợ lý AI đang tìm xe và soạn câu trả lời...
            </div>
          </div>
        )}

        {errorMessage && (
          <div className="flex items-center justify-between gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            <span>{errorMessage}</span>
            {onRetry && (
              <button
                type="button"
                onClick={onRetry}
                className="shrink-0 rounded-lg bg-red-600 px-2.5 py-1 font-semibold text-white hover:bg-red-700"
              >
                Thử lại
              </button>
            )}
          </div>
        )}

        <div ref={endRef} />
      </div>

      {messages.length > 0 && showInlineChips && (
        <div className="border-t border-gray-200 bg-white px-3 py-2">
          <QuickSuggestionChips onSelect={onSendMessage} disabled={isSending} />
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-2 border-t border-gray-200 bg-white p-3"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={isSending}
          placeholder="Nhập chiều cao, ngân sách hoặc tên xe..."
          className="flex-1 rounded-xl border border-gray-300 bg-gray-50 px-3.5 py-2 text-sm text-gray-900 outline-none transition focus:border-[#0A843C] focus:bg-white"
        />
        <button
          type="submit"
          disabled={isSending || !input.trim()}
          aria-label="Gửi tin nhắn"
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#0A843C] px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-[#086c31] disabled:cursor-not-allowed disabled:opacity-50"
        >
          <span className="material-symbols-outlined text-lg">send</span>
          {variant === 'full' && <span>Gửi</span>}
        </button>
      </form>
    </div>
  );
}


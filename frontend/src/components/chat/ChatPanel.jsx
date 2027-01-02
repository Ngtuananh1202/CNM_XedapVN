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
    <div className="flex h-full min-h-0 flex-col bg-surface-container-high">
      <div className="flex-1 space-y-3.5 overflow-y-auto overflow-x-hidden p-3.5 [scrollbar-width:thin]">
        {isLoadingHistory ? (
          <div className="flex h-full items-center justify-center text-sm text-on-surface-variant">
            Đang tải lịch sử hội thoại...
          </div>
        ) : messages.length === 0 ? (
          <div className="space-y-3">
            <div className="rounded-2xl rounded-bl-sm border border-outline bg-surface p-3.5 text-sm text-on-surface shadow-sm">
              <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold text-primary">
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
          <div className="flex justify-start" aria-live="polite">
            <div className="inline-flex items-center gap-2 rounded-2xl rounded-bl-sm border border-outline bg-surface px-3.5 py-2.5 text-xs text-on-surface-variant shadow-sm">
              <span className="flex items-center gap-1">
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-primary [animation-delay:0ms]" />
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-primary [animation-delay:150ms]" />
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-primary [animation-delay:300ms]" />
              </span>
              <span>Đang soạn câu trả lời...</span>
            </div>
          </div>
        )}

        {errorMessage && (
          <div className="flex items-center justify-between gap-2 rounded-xl border border-error/30 bg-error-container px-3 py-2 text-xs text-on-error-container">
            <span>{errorMessage}</span>
            {onRetry && (
              <button
                type="button"
                onClick={onRetry}
                className="shrink-0 rounded-full bg-error px-3 py-1 font-semibold text-on-primary transition hover:opacity-90"
              >
                Thử lại
              </button>
            )}
          </div>
        )}

        <div ref={endRef} />
      </div>

      {messages.length > 0 && showInlineChips && (
        <div className="border-t border-outline bg-surface px-3 py-2">
          <QuickSuggestionChips onSelect={onSendMessage} disabled={isSending} />
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-2 border-t border-outline bg-surface p-3"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          disabled={isSending}
          placeholder="Nhập chiều cao, ngân sách hoặc tên xe..."
          className="min-w-0 flex-1 rounded-full border border-outline-strong bg-surface-container-high px-4 py-2 text-sm text-on-surface outline-none transition focus:border-primary focus:bg-surface focus:ring-2 focus:ring-primary/15"
        />
        <button
          type="submit"
          disabled={isSending || !input.trim()}
          aria-label="Gửi tin nhắn"
          className={`inline-flex shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-on-primary transition hover:bg-primary-hover disabled:cursor-not-allowed disabled:opacity-45 ${
            variant === 'full' ? 'gap-1.5 px-4 py-2' : 'h-9 w-9'
          }`}
        >
          <span className="material-symbols-outlined text-lg">send</span>
          {variant === 'full' && <span>Gửi</span>}
        </button>
      </form>
    </div>
  );
}

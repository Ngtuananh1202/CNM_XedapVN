import { Fragment } from 'react';
import ProductRecommendationCard from './ProductRecommendationCard';

function renderInlineMarkdown(text) {
  const source = String(text ?? '');
  if (!source.includes('**')) {
    return source;
  }

  const nodes = [];
  let cursor = 0;
  let keyIndex = 0;

  while (cursor < source.length) {
    const openIdx = source.indexOf('**', cursor);
    if (openIdx === -1) {
      nodes.push(source.slice(cursor));
      break;
    }

    const closeIdx = source.indexOf('**', openIdx + 2);
    if (closeIdx === -1) {
      nodes.push(source.slice(cursor));
      break;
    }

    if (closeIdx === openIdx + 2) {
      nodes.push(source.slice(cursor, closeIdx + 2));
      cursor = closeIdx + 2;
      continue;
    }

    if (openIdx > cursor) {
      nodes.push(source.slice(cursor, openIdx));
    }

    nodes.push(
      <strong key={`b-${keyIndex++}`} className="font-semibold text-on-surface">
        {source.slice(openIdx + 2, closeIdx)}
      </strong>,
    );
    cursor = closeIdx + 2;
  }

  return nodes;
}

function renderBotMarkdown(text) {
  const normalized = String(text ?? '').replace(/\r\n?/g, '\n');
  const lines = normalized.split('\n');
  const blocks = [];
  let paragraphLines = [];
  let listItems = [];

  const flushParagraph = () => {
    if (paragraphLines.length === 0) return;
    blocks.push({ type: 'paragraph', lines: paragraphLines });
    paragraphLines = [];
  };

  const flushList = () => {
    if (listItems.length === 0) return;
    blocks.push({ type: 'list', items: listItems });
    listItems = [];
  };

  for (const rawLine of lines) {
    const trimmed = rawLine.trim();
    if (!trimmed) {
      flushParagraph();
      flushList();
      continue;
    }

    const trimmedStart = rawLine.trimStart();
    if (trimmedStart.startsWith('- ') || trimmedStart.startsWith('* ')) {
      flushParagraph();
      listItems.push(trimmedStart.slice(2));
      continue;
    }

    flushList();
    paragraphLines.push(rawLine);
  }

  flushParagraph();
  flushList();

  if (blocks.length === 0) {
    return null;
  }

  return (
    <div className="space-y-2 leading-relaxed break-words">
      {blocks.map((block, blockIdx) => {
        if (block.type === 'list') {
          return (
            <ul key={`ul-${blockIdx}`} className="list-disc space-y-1 pl-5">
              {block.items.map((item, itemIdx) => (
                <li key={`li-${blockIdx}-${itemIdx}`} className="break-words">
                  {renderInlineMarkdown(item)}
                </li>
              ))}
            </ul>
          );
        }

        return (
          <p key={`p-${blockIdx}`} className="break-words">
            {block.lines.map((line, lineIdx) => (
              <Fragment key={`l-${blockIdx}-${lineIdx}`}>
                {lineIdx > 0 && <br />}
                {renderInlineMarkdown(line)}
              </Fragment>
            ))}
          </p>
        );
      })}
    </div>
  );
}

export default function ChatMessageBubble({ message, variant = 'widget', onProductClick }) {
  const isUser = message.sender_type === 'USER';

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[82%] min-w-0 rounded-2xl rounded-br-sm bg-success-container px-3.5 py-2.5 text-sm text-on-success-container shadow-sm">
          <p className="whitespace-pre-line break-words leading-relaxed">
            {message.message_text}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex justify-start">
      <div className="max-w-[88%] min-w-0 space-y-2.5 rounded-2xl rounded-bl-sm border border-outline bg-surface px-3.5 py-2.5 text-sm text-on-surface shadow-sm">
        <div className="flex items-center gap-1.5 text-[11px] font-semibold text-primary">
          <span className="material-symbols-outlined text-sm">smart_toy</span>
          <span>Trợ lý AI</span>
        </div>
        {renderBotMarkdown(message.message_text)}

        {Array.isArray(message.recommended_products) && message.recommended_products.length > 0 && (
          <div className="space-y-2 pt-1">
            {message.recommended_products.map((product) => (
              <ProductRecommendationCard
                key={`${message.id}-${product.variant_id}`}
                product={product}
                messageId={message.id}
                variant={variant}
                onProductClick={onProductClick}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

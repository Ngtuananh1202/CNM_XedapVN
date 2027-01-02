import ProductRecommendationCard from './ProductRecommendationCard';

export default function ChatMessageBubble({ message, variant = 'widget', onProductClick }) {
  const isUser = message.sender_type === 'USER';

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[82%] rounded-2xl rounded-br-sm bg-[#DCFCE7] px-3.5 py-2.5 text-sm text-gray-900 shadow-sm">
          <p className="whitespace-pre-line leading-relaxed">{message.message_text}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex justify-start">
      <div className="max-w-[88%] space-y-2.5 rounded-2xl rounded-bl-sm border border-gray-200 bg-white px-3.5 py-2.5 text-sm text-gray-800 shadow-sm">
        <div className="flex items-center gap-1.5 text-[11px] font-semibold text-[#0A843C]">
          <span className="material-symbols-outlined text-sm">smart_toy</span>
          <span>Trợ lý AI</span>
        </div>
        <p className="whitespace-pre-line leading-relaxed">{message.message_text}</p>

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


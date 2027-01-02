import { useState } from 'react';

function formatVnd(price) {
  const numeric = Number(price || 0);
  return `${numeric.toLocaleString('vi-VN')}đ`;
}

export default function ProductRecommendationCard({
  product,
  messageId,
  variant = 'widget',
  onProductClick,
}) {
  const [clickedNotice, setClickedNotice] = useState(false);

  const handleClick = async () => {
    if (onProductClick) {
      await onProductClick(messageId, product);
    }
    setClickedNotice(true);
    setTimeout(() => setClickedNotice(false), 2500);
  };

  return (
    <div className="flex items-center gap-3 rounded-xl border border-outline bg-surface p-2.5 shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-outline-strong hover:shadow-md">
      <div className="h-16 w-16 shrink-0 overflow-hidden rounded-xl bg-surface-container-high">
        {product.image_url ? (
          <img
            src={product.image_url}
            alt={product.product_name}
            className="h-full w-full object-cover"
          />
        ) : (
          <div className="flex h-full w-full items-center justify-center text-on-surface-variant">
            <span className="material-symbols-outlined text-2xl">pedal_bike</span>
          </div>
        )}
      </div>

      <div className="min-w-0 flex-1">
        <p className="line-clamp-2 text-sm font-semibold leading-snug text-on-surface">
          {product.product_name}
        </p>
        <p className="truncate text-xs text-on-surface-variant">
          {product.frame_size ? `Cỡ ${product.frame_size}` : 'Tiêu chuẩn'} · {product.bike_type}
        </p>
        {variant === 'full' && product.frame_material && (
          <p className="truncate text-xs text-on-surface-variant">
            Khung: {product.frame_material}
          </p>
        )}
        <div className="mt-1.5 flex items-center justify-between gap-2">
          <span className="text-sm font-bold text-primary">{formatVnd(product.price)}</span>
          <button
            type="button"
            onClick={handleClick}
            className="shrink-0 rounded-full bg-primary px-3 py-1 text-xs font-semibold text-on-primary transition hover:bg-primary-hover"
          >
            {variant === 'full' ? 'Xem chi tiết' : 'Xem'}
          </button>
        </div>
        {clickedNotice && (
          <p className="mt-1 text-[11px] text-primary">
            Đã ghi nhận lượt xem (trang chi tiết sản phẩm sẽ liên kết khi hoàn thiện route).
          </p>
        )}
      </div>
    </div>
  );
}

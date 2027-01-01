export function formatCurrency(value) {
  return new Intl.NumberFormat("vi-VN", {
    style: "currency",
    currency: "VND",
    maximumFractionDigits: 0,
  }).format(Number(value));
}

export function stockLevel(stock, threshold = 5) {
  return Number(stock) <= threshold ? "low" : "normal";
}

function asUtcDate(value) {
  if (!value) return null;
  const timestamp = /(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? value : `${value}Z`;
  return new Date(timestamp);
}

export function toLocalInput(value) {
  const date = asUtcDate(value);
  if (!date) return "";
  const local = new Date(date.getTime() - new Date().getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

export function formatLocalDate(value) {
  return asUtcDate(value)?.toLocaleDateString("vi-VN") || "";
}

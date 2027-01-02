export const DEFAULT_SUGGESTIONS = [
  'Cao 1m68 chọn cỡ nào?',
  'Chính sách bảo hành',
  'Gợi ý phụ tùng',
];

export default function QuickSuggestionChips({
  suggestions = DEFAULT_SUGGESTIONS,
  onSelect,
  disabled = false,
}) {
  return (
    <div className="flex flex-wrap gap-2">
      {suggestions.map((text) => (
        <button
          key={text}
          type="button"
          disabled={disabled}
          onClick={() => onSelect(text)}
          className="rounded-full border border-[#0A843C]/30 bg-[#F0FDF4] px-3 py-1.5 text-xs font-medium text-[#0A843C] transition hover:bg-[#DCFCE7] disabled:cursor-not-allowed disabled:opacity-50"
        >
          {text}
        </button>
      ))}
    </div>
  );
}


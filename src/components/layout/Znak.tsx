export default function Znak({ wysokosc = 28 }: { wysokosc?: number }) {
  return (
    <span className="inline-flex items-center gap-2" aria-hidden="true">
      <svg
        width={wysokosc}
        height={wysokosc}
        viewBox="0 0 32 32"
        fill="none"
        style={{ flexShrink: 0 }}
      >
        <rect
          x="1.5"
          y="1.5"
          width="29"
          height="29"
          rx="7"
          stroke="var(--color-znak-rama-na-jasnym)"
          strokeWidth="1.75"
        />
        <path
          d="M9 22.5V9.5h4.6c3.9 0 6.3 2.5 6.3 6.5s-2.4 6.5-6.3 6.5H9Zm3.1-2.6h1.3c2.1 0 3.4-1.4 3.4-3.9s-1.3-3.9-3.4-3.9h-1.3v7.8Z"
          fill="var(--color-brand-primary)"
        />
        <path d="M21.5 22.5V9.5h2.9v10.4H29v2.6h-7.5Z" fill="var(--color-brand-gold)" />
      </svg>
    </span>
  );
}

import Link from "next/link";

export default function NieZnaleziono() {
  return (
    <div
      className="lx-pojemnik lx-pojemnik--waski"
      style={{ paddingBlock: "5rem 6rem", textAlign: "center" }}
    >
      <p
        style={{
          margin: "0 0 0.75rem",
          fontFamily: "var(--font-legal)",
          fontSize: "0.875rem",
          letterSpacing: "0.1em",
          color: "var(--color-brand-gold-dark)",
        }}
      >
        404
      </p>
      <h1 style={{ fontSize: "2.25rem", marginBottom: "1rem" }}>Nie ma takiej strony</h1>
      <p style={{ color: "var(--color-text-secondary)", marginBottom: "2rem" }}>
        Adres jest nieprawidłowy albo strona została przeniesiona. Jeśli szukasz przepisu
        albo orzeczenia — po prostu opisz je zwykłym zdaniem w wyszukiwarce.
      </p>
      <div style={{ display: "flex", gap: "0.75rem", justifyContent: "center", flexWrap: "wrap" }}>
        <Link
          href="/szukaj"
          style={{
            background: "var(--color-btn)",
            color: "var(--color-text-on-gold)",
            borderRadius: "var(--radius-button)",
            padding: "0.75rem 1.5rem",
            fontWeight: 600,
            textDecoration: "none",
          }}
        >
          Otwórz wyszukiwarkę
        </Link>
        <Link
          href="/mapa-strony"
          style={{
            border: "1px solid var(--color-border-default)",
            borderRadius: "var(--radius-button)",
            padding: "0.75rem 1.5rem",
            fontWeight: 600,
            color: "var(--color-text-primary)",
            textDecoration: "none",
          }}
        >
          Mapa strony
        </Link>
      </div>
    </div>
  );
}

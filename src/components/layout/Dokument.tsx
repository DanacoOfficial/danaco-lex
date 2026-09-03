import Link from "next/link";

/**
 * Wspólna rama stron opisowych i dokumentacyjnych. Jedno miejsce ustala
 * szerokość miary, nagłówek, ścieżkę powrotu i stopkę metryki — dzięki temu
 * dwadzieścia kilka dokumentów nie rozjeżdża się typograficznie.
 */
export default function Dokument({
  nadtytul,
  tytul,
  wprowadzenie,
  aktualizacja,
  children,
  spis,
}: {
  nadtytul?: string;
  tytul: string;
  wprowadzenie?: string;
  aktualizacja?: string;
  children: React.ReactNode;
  spis?: { id: string; nazwa: string }[];
}) {
  return (
    <article className="lx-pojemnik lx-pojemnik--waski" style={{ paddingBlock: "3rem 2rem" }}>
      <header style={{ marginBottom: "2.5rem", maxWidth: "72ch" }}>
        {nadtytul && (
          <p
            style={{
              margin: "0 0 0.625rem",
              fontSize: "0.75rem",
              fontWeight: 700,
              letterSpacing: "0.12em",
              textTransform: "uppercase",
              color: "var(--color-brand-gold-dark)",
            }}
          >
            {nadtytul}
          </p>
        )}
        <h1 style={{ fontSize: "clamp(2rem, 4vw, 2.75rem)", marginBottom: "0.875rem" }}>
          {tytul}
        </h1>
        {wprowadzenie && (
          <p
            style={{
              margin: 0,
              fontSize: "1.0625rem",
              lineHeight: 1.65,
              color: "var(--color-text-secondary)",
            }}
          >
            {wprowadzenie}
          </p>
        )}
      </header>

      {spis && spis.length > 0 && (
        <nav
          aria-label="Spis treści"
          className="lx-karta"
          style={{ padding: "1.125rem 1.375rem", marginBottom: "2.5rem", maxWidth: "72ch" }}
        >
          <p
            style={{
              margin: "0 0 0.75rem",
              fontSize: "0.6875rem",
              fontWeight: 700,
              letterSpacing: "0.07em",
              textTransform: "uppercase",
              color: "var(--color-text-muted)",
            }}
          >
            Na tej stronie
          </p>
          <ol style={{ margin: 0, paddingLeft: "1.25rem", display: "grid", gap: "0.375rem" }}>
            {spis.map((p) => (
              <li key={p.id} style={{ fontSize: "0.9375rem" }}>
                <a href={`#${p.id}`}>{p.nazwa}</a>
              </li>
            ))}
          </ol>
        </nav>
      )}

      <div className="proza">{children}</div>

      <footer
        style={{
          marginTop: "3.5rem",
          paddingTop: "1.25rem",
          borderTop: "1px solid var(--color-border-subtle)",
          display: "flex",
          flexWrap: "wrap",
          gap: "0.75rem 2rem",
          justifyContent: "space-between",
          fontSize: "0.8125rem",
          color: "var(--color-text-muted)",
        }}
      >
        <span>
          Danaco LEX v1.0.0 / © Danaco Holding Group
          {aktualizacja ? ` · aktualizacja ${aktualizacja}` : ""}
        </span>
        <Link href="/mapa-strony">Mapa strony</Link>
      </footer>
    </article>
  );
}

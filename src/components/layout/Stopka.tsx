import Link from "next/link";
import { STOPKA } from "@/data/nawigacja";
import { STAN_BAZY, liczba } from "@/data/baza";

export default function Stopka() {
  return (
    <footer
      style={{
        marginTop: "var(--space-section-y)",
        background: "var(--color-bg-hero)",
        color: "var(--color-text-light)",
        paddingBlock: "3.5rem 2rem",
      }}
    >
      <div className="kontener">
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
            gap: "2.5rem",
            marginBottom: "3rem",
          }}
        >
          <div>
            <p
              style={{
                fontFamily: "var(--font-display)",
                fontSize: "1.375rem",
                fontWeight: 700,
                margin: "0 0 0.625rem",
              }}
            >
              Danaco <span style={{ color: "var(--color-brand-gold)" }}>LEX</span>
            </p>
            <p
              style={{
                fontSize: "0.875rem",
                color: "var(--color-text-light-secondary)",
                margin: "0 0 0.875rem",
                maxWidth: "26ch",
              }}
            >
              Baza polskiego prawa z wyszukiwarką, która układa zapytania za Ciebie.
            </p>
            <p style={{ fontSize: "0.8125rem", color: "var(--color-text-light-muted)", margin: 0 }}>
              {liczba(STAN_BAZY.orzeczenia)} orzeczeń · {liczba(STAN_BAZY.artykuly)} przepisów
              <br />
              stan na {STAN_BAZY.data}
            </p>
          </div>

          {STOPKA.map((grupa) => (
            <div key={grupa.tytul}>
              <p
                style={{
                  fontSize: "0.75rem",
                  fontWeight: 700,
                  letterSpacing: "0.08em",
                  textTransform: "uppercase",
                  color: "var(--color-brand-gold)",
                  margin: "0 0 0.875rem",
                }}
              >
                {grupa.tytul}
              </p>
              <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "grid", gap: "0.5rem" }}>
                {grupa.pozycje.map((p) => (
                  <li key={p.href}>
                    <Link
                      href={p.href}
                      style={{ fontSize: "0.875rem", color: "var(--color-text-light-secondary)" }}
                    >
                      {p.nazwa}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div
          style={{
            borderTop: "1px solid var(--color-border-light)",
            paddingTop: "1.5rem",
            display: "flex",
            flexWrap: "wrap",
            gap: "1rem 2rem",
            justifyContent: "space-between",
            fontSize: "0.8125rem",
            color: "var(--color-text-light-muted)",
          }}
        >
          <p style={{ margin: 0 }}>
            Danaco LEX v1.0.0 / © Danaco Holding Group
          </p>
          <p style={{ margin: 0, maxWidth: "60ch" }}>
            Serwis udostępnia materiał źródłowy. Nie stanowi porady prawnej ani opinii
            i nie zastępuje pomocy adwokata lub radcy prawnego.
          </p>
        </div>
      </div>
    </footer>
  );
}

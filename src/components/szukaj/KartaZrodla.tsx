import Link from "next/link";
import type { Przepis, Orzeczenie } from "@/lib/silnik";

/**
 * Wyjścia z karty wyniku (§ 6): żaden wynik nie kończy się ślepo. Silnik
 * oddaje nazwę aktu i oznaczenie jednostki, nie skrót w adresie, więc trop
 * prowadzi przez wykaz repozytorium, który po tej nazwie odnajduje akt.
 */
function Wyjscia({ szukaj, etykieta }: { szukaj: string; etykieta: string }) {
  return (
    <p style={{ margin: "0.75rem 0 0", fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
      <Link href={szukaj}>{etykieta}</Link> · <Link href="/repo">Repozytorium</Link>
    </p>
  );
}

function Etykieta({ tekst }: { tekst: string }) {
  return (
    <span
      style={{
        fontFamily: "var(--font-legal)",
        fontSize: "0.6875rem",
        textTransform: "uppercase",
        letterSpacing: "0.06em",
        color: "var(--color-text-muted)",
      }}
    >
      {tekst}
    </span>
  );
}

export function KartaPrzepisu({ przepis, id }: { przepis: Przepis; id?: string }) {
  return (
    <article id={id} className="lx-karta" style={{ padding: "1.125rem 1.25rem" }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: "0.625rem", flexWrap: "wrap" }}>
        <Etykieta tekst="Przepis" />
        <h3
          style={{
            fontFamily: "var(--font-legal)",
            fontSize: "0.9375rem",
            fontWeight: 600,
            color: "var(--color-brand-primary)",
            margin: 0,
          }}
        >
          {przepis.cytat || `${przepis.jednostka} ${przepis.akt}`}
        </h3>
        <span className="stan stan-obowiazujacy">obowiązujący</span>
      </div>

      {przepis.tytul && (
        <p style={{ margin: "0.375rem 0 0", fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
          {przepis.tytul}
        </p>
      )}

      <blockquote
        className="tekst-aktu miara-akt"
        style={{
          margin: "0.875rem 0 0",
          paddingLeft: "0.875rem",
          borderLeft: "2px solid var(--color-brand-gold)",
        }}
      >
        {przepis.fragment}
      </blockquote>

      {przepis.dlaczego && (
        <p
          style={{
            margin: "0.875rem 0 0",
            fontSize: "0.875rem",
            color: "var(--color-text-secondary)",
          }}
        >
          <strong style={{ color: "var(--color-text-primary)" }}>Dlaczego tu jest: </strong>
          {przepis.dlaczego}
        </p>
      )}

      <Wyjscia szukaj={`/repo/akty?q=${encodeURIComponent(przepis.akt || "")}`} etykieta="Pełny akt i artykuły sąsiednie" />
    </article>
  );
}

export function KartaOrzeczenia({ orzeczenie, id }: { orzeczenie: Orzeczenie; id?: string }) {
  return (
    <article id={id} className="lx-karta" style={{ padding: "1.125rem 1.25rem" }}>
      <div style={{ display: "flex", alignItems: "baseline", gap: "0.625rem", flexWrap: "wrap" }}>
        <Etykieta tekst="Orzeczenie" />
        <h3
          style={{
            fontFamily: "var(--font-legal)",
            fontSize: "0.9375rem",
            fontWeight: 600,
            color: "var(--color-brand-primary)",
            margin: 0,
          }}
        >
          {orzeczenie.sygnatura}
        </h3>
        {orzeczenie.data && (
          <span style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
            {orzeczenie.data}
          </span>
        )}
      </div>

      <p style={{ margin: "0.375rem 0 0", fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
        {orzeczenie.sad}
      </p>

      <blockquote
        className="miara-akt"
        style={{
          margin: "0.875rem 0 0",
          paddingLeft: "0.875rem",
          borderLeft: "2px solid var(--color-brand-gold)",
          fontSize: "0.9375rem",
          lineHeight: 1.65,
          color: "var(--color-text-secondary)",
        }}
      >
        {orzeczenie.teza}
      </blockquote>

      {orzeczenie.dlaczego && (
        <p
          style={{
            margin: "0.875rem 0 0",
            fontSize: "0.875rem",
            color: "var(--color-text-secondary)",
          }}
        >
          <strong style={{ color: "var(--color-text-primary)" }}>Dlaczego tu jest: </strong>
          {orzeczenie.dlaczego}
        </p>
      )}

      <Wyjscia szukaj={`/repo/orzeczenia?q=${encodeURIComponent(orzeczenie.sygnatura || "")}`} etykieta="Pełne uzasadnienie w repozytorium" />
    </article>
  );
}

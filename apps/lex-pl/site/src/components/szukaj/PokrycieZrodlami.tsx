import type { WynikSzukania } from "@/lib/silnik";

/**
 * Wskaźnik pokrycia (WZORCE-PRODUKTOWE 2): ile zdań odpowiedzi ma źródło
 * i ile źródeł stoi za odpowiedzią. Czytelnik ma widzieć, na czym to stoi,
 * bez klikania w każdą kotwicę osobno.
 */
export default function PokrycieZrodlami({ wynik }: { wynik: WynikSzukania }) {
  const zdania = wynik.odpowiedz || [];
  const zKotwica = zdania.filter((z) => (z.kotwica || "").trim().length > 0).length;
  const zrodla = (wynik.przepisy?.length || 0) + (wynik.orzeczenia?.length || 0);
  const udzial = zdania.length ? Math.round((zKotwica / zdania.length) * 100) : 0;

  return (
    <div
      className="lx-karta"
      style={{ padding: "0.875rem 1rem", display: "grid", gap: "0.625rem" }}
    >
      <p
        style={{
          margin: 0,
          fontSize: "0.6875rem",
          fontWeight: 700,
          letterSpacing: "0.07em",
          textTransform: "uppercase",
          color: "var(--color-text-muted)",
        }}
      >
        Pokrycie źródłami
      </p>

      <div
        role="img"
        aria-label={`${zKotwica} z ${zdania.length} zdań ma wskazane źródło`}
        style={{
          height: "6px",
          borderRadius: "3px",
          background: "var(--color-border-subtle)",
          overflow: "hidden",
        }}
      >
        <div
          style={{
            width: `${udzial}%`,
            height: "100%",
            background: "var(--color-brand-primary)",
          }}
        />
      </div>

      <p style={{ margin: 0, fontSize: "0.8125rem", color: "var(--color-text-secondary)" }}>
        {zKotwica} z {zdania.length} zdań ze wskazanym źródłem · {zrodla}{" "}
        {zrodla === 1 ? "pozycja" : zrodla < 5 ? "pozycje" : "pozycji"} materiału
      </p>
    </div>
  );
}

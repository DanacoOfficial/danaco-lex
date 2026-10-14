"use client";

import { useMemo, useState } from "react";
import { rozpoznajTryb, OPIS_TRYBU, WYJASNIENIE_TRYBU } from "@/lib/tryb";
import { ZAKRESY } from "@/lib/zakresy";

type Props = {
  wartosc: string;
  naZmiane: (v: string) => void;
  naWyslanie: (pytanie: string, zakres: string) => void;
  zakres: string;
  naZmianeZakresu: (z: string) => void;
  pracuje: boolean;
  dataOdniesienia: string;
  autoFocus?: boolean;
};

export default function PoleZapytania({
  wartosc,
  naZmiane,
  naWyslanie,
  zakres,
  naZmianeZakresu,
  pracuje,
  dataOdniesienia,
  autoFocus,
}: Props) {
  const [dotkniete, ustawDotkniete] = useState(false);
  const tryb = useMemo(() => rozpoznajTryb(wartosc), [wartosc]);
  const pokazZeton = wartosc.trim().length > 0;

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        ustawDotkniete(true);
        if (wartosc.trim() && !pracuje) naWyslanie(wartosc.trim(), zakres);
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.625rem",
          background: "var(--color-bg-surface)",
          border: "1px solid var(--color-border-default)",
          borderRadius: "var(--radius-card)",
          padding: "0.5rem 0.5rem 0.5rem 0.875rem",
          boxShadow: "var(--shadow-sm)",
        }}
      >
        {/* Żeton trybu — użytkownik widzi, jak system zrozumiał wpis,
            zanim naciśnie Enter (DESIGN-VIEW 4). */}
        {pokazZeton && (
          <span
            title={WYJASNIENIE_TRYBU[tryb]}
            style={{
              flexShrink: 0,
              fontFamily: "var(--font-legal)",
              fontSize: "0.6875rem",
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              color: "var(--color-brand-primary)",
              background: "var(--color-bg-brand-subtle)",
              border: "1px solid var(--color-border-brand)",
              borderRadius: "0.375rem",
              padding: "0.1875rem 0.4375rem",
            }}
          >
            {OPIS_TRYBU[tryb]}
          </span>
        )}

        <label htmlFor="pole-zapytania" className="sr-only" style={{ position: "absolute", left: "-9999px" }}>
          Czego szukasz w bazie prawa
        </label>
        <input
          id="pole-zapytania"
          type="text"
          value={wartosc}
          autoFocus={autoFocus}
          onChange={(e) => naZmiane(e.target.value)}
          placeholder="Napisz zwykłym zdaniem, czego szukasz…"
          disabled={pracuje}
          style={{
            flex: 1,
            minWidth: 0,
            border: "none",
            outline: "none",
            background: "transparent",
            color: "var(--color-text-primary)",
            fontSize: "1rem",
            fontFamily: "var(--font-ui)",
            padding: "0.5rem 0",
          }}
        />

        <button
          type="submit"
          disabled={pracuje || !wartosc.trim()}
          style={{
            flexShrink: 0,
            background: pracuje || !wartosc.trim() ? "var(--color-border-strong)" : "var(--color-btn)",
            color: "var(--color-text-on-gold)",
            border: "none",
            borderRadius: "var(--radius-button)",
            padding: "0.625rem 1.375rem",
            fontSize: "0.9375rem",
            fontWeight: 600,
            cursor: pracuje || !wartosc.trim() ? "not-allowed" : "pointer",
          }}
        >
          {pracuje ? "Szukam…" : "Szukaj"}
        </button>
      </div>

      {dotkniete && !wartosc.trim() && (
        <p role="alert" style={{ margin: "0.5rem 0 0", fontSize: "0.875rem", color: "var(--color-error)" }}>
          Napisz, czego szukasz.
        </p>
      )}

      {/* Żetony zakresu i data odniesienia stoją przy polu i nie chowają się
          za interakcją — data jest widoczna na każdej szerokości. */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: "0.5rem",
          marginTop: "0.75rem",
        }}
      >
        {ZAKRESY.map((z) => {
          const wybrany = z.id === zakres;
          return (
            <button
              key={z.id}
              type="button"
              onClick={() => naZmianeZakresu(z.id)}
              aria-pressed={wybrany}
              title={z.opis}
              style={{
                fontSize: "0.8125rem",
                fontWeight: wybrany ? 600 : 500,
                color: wybrany ? "var(--color-text-on-brand)" : "var(--color-text-secondary)",
                background: wybrany ? "var(--color-brand-primary)" : "var(--color-bg-surface)",
                border: `1px solid ${wybrany ? "var(--color-brand-primary)" : "var(--color-border-default)"}`,
                borderRadius: "999px",
                padding: "0.3125rem 0.75rem",
                cursor: "pointer",
              }}
            >
              {z.nazwa}
            </button>
          );
        })}

        <span
          title="Stan prawny, względem którego czytane są wyniki."
          style={{
            marginLeft: "auto",
            fontFamily: "var(--font-legal)",
            fontSize: "0.75rem",
            color: "var(--color-text-muted)",
            whiteSpace: "nowrap",
          }}
        >
          stan na {dataOdniesienia}
        </span>
      </div>
    </form>
  );
}

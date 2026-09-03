"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

const PRZYKLADY = [
  "jak długo przedawnia się roszczenie z faktury między przedsiębiorcami",
  "czy pracodawca może wypowiedzieć umowę bez podania przyczyny",
  "kiedy sąd oddala powództwo o zapłatę z weksla in blanco",
  "art. 385(1) KC",
];

export default function PoleNaStronieGlownej() {
  const [wpis, ustawWpis] = useState("");
  const nawigator = useRouter();

  function wyslij(pytanie: string) {
    const t = pytanie.trim();
    if (!t) return;
    nawigator.push(`/szukaj?q=${encodeURIComponent(t)}`);
  }

  return (
    <div style={{ width: "100%", maxWidth: "780px" }}>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          wyslij(wpis);
        }}
        style={{
          display: "flex",
          gap: "0.5rem",
          background: "var(--color-bg-surface)",
          border: "1px solid var(--color-border-default)",
          borderRadius: "var(--radius-card)",
          padding: "0.5rem 0.5rem 0.5rem 1.125rem",
          boxShadow: "var(--shadow-lg)",
        }}
      >
        <label htmlFor="pole-glowne" style={{ position: "absolute", left: "-9999px" }}>
          Czego szukasz w bazie prawa
        </label>
        <input
          id="pole-glowne"
          type="text"
          value={wpis}
          onChange={(e) => ustawWpis(e.target.value)}
          placeholder="Napisz, czego szukasz — resztę zrobi wyszukiwarka"
          style={{
            flex: 1,
            minWidth: 0,
            border: "none",
            outline: "none",
            background: "transparent",
            fontSize: "1.0625rem",
            fontFamily: "var(--font-ui)",
            color: "var(--color-text-primary)",
            padding: "0.75rem 0",
          }}
        />
        <button
          type="submit"
          style={{
            flexShrink: 0,
            background: "var(--color-btn)",
            color: "var(--color-text-on-gold)",
            border: "none",
            borderRadius: "var(--radius-button)",
            padding: "0.75rem 1.75rem",
            fontSize: "1rem",
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          Szukaj
        </button>
      </form>

      <div
        style={{
          marginTop: "1rem",
          display: "flex",
          flexWrap: "wrap",
          gap: "0.5rem",
          justifyContent: "center",
        }}
      >
        {PRZYKLADY.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => wyslij(p)}
            style={{
              fontSize: "0.8125rem",
              color: "var(--color-text-light-secondary)",
              background: "rgba(243, 241, 235, 0.07)",
              border: "1px solid var(--color-border-light)",
              borderRadius: "999px",
              padding: "0.375rem 0.875rem",
              cursor: "pointer",
              fontFamily: "var(--font-ui)",
            }}
          >
            {p.length > 52 ? p.slice(0, 52) + "…" : p}
          </button>
        ))}
      </div>
    </div>
  );
}

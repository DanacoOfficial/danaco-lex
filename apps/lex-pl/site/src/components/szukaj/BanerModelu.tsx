"use client";

import type { WynikSzukania } from "@/lib/silnik";
import OdpowiedzZrodlowa from "./OdpowiedzZrodlowa";

/**
 * Baner nad sekcją wyników (§ 5.5): wyodrębniony, oznaczony jako wypowiedź
 * modelu, z komentarzem, analizą i co najmniej trzema pytaniami dalszymi.
 * Baner nie przepisuje treści przepisów ani orzeczeń — te stoją niżej,
 * w sekcji wyników, każdy z własnym źródłem.
 */

/** Pytania dalsze: te od modelu, a gdy jest ich mniej niż trzy — dobrane z materiału wyniku. */
export function pytaniaDalsze(wynik: WynikSzukania): string[] {
  const gotowe = (wynik.dalej || []).map((x) => (x || "").trim()).filter(Boolean);
  if (gotowe.length >= 3) return gotowe;

  const akty = Array.from(new Set((wynik.przepisy || []).map((p) => p.akt).filter(Boolean)));
  const sygnatury = (wynik.orzeczenia || []).map((o) => o.sygnatura).filter(Boolean);
  const zapasowe: string[] = [];
  if (akty[0]) zapasowe.push(`Jak sądy stosują przepisy, które wskazano z aktu: ${akty[0]}?`);
  if (sygnatury[0]) zapasowe.push(`Czy są orzeczenia odmienne niż ${sygnatury[0]}?`);
  if (akty[1]) zapasowe.push(`Co w tej sprawie zmienia ${akty[1]}?`);
  zapasowe.push("Jakie terminy i warunki formalne wiążą się z tym zagadnieniem?");
  zapasowe.push("Czego w tej sprawie nie rozstrzyga baza i co trzeba sprawdzić poza nią?");

  const komplet = [...gotowe];
  for (const p of zapasowe) {
    if (komplet.length >= 3) break;
    if (!komplet.includes(p)) komplet.push(p);
  }
  return komplet;
}

export default function BanerModelu({
  wynik,
  naKotwice,
  naPytanie,
}: {
  wynik: WynikSzukania;
  naKotwice: (kotwica: string) => void;
  naPytanie: (pytanie: string) => void;
}) {
  const pytania = pytaniaDalsze(wynik);
  return (
    <section
      className="lx-karta baner-modelu"
      aria-label="Komentarz wyszukiwarki do wyników"
      style={{
        padding: "1.25rem 1.5rem",
        display: "grid",
        gap: "1rem",
        borderLeft: "4px solid var(--color-brand-gold)",
      }}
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
        Komentarz wyszukiwarki — wypowiedź modelu, nie treść przepisu
      </p>

      <OdpowiedzZrodlowa wynik={wynik} naKotwice={naKotwice} />

      <div style={{ display: "grid", gap: "0.5rem" }}>
        <p style={{ margin: 0, fontSize: "0.875rem", fontWeight: 600, color: "var(--color-text-primary)" }}>
          Pytania, które pogłębiają wątek
        </p>
        {pytania.map((p, i) => (
          <button
            key={i}
            type="button"
            onClick={() => naPytanie(p)}
            className="lx-karta"
            style={{
              textAlign: "left",
              padding: "0.625rem 0.875rem",
              fontSize: "0.9375rem",
              color: "var(--color-text-primary)",
              cursor: "pointer",
              fontFamily: "var(--font-ui)",
              width: "100%",
            }}
          >
            {p}
          </button>
        ))}
      </div>

      <p style={{ margin: 0, fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
        Komentarz porządkuje wyniki i wskazuje źródła. Treść przepisów i orzeczeń czytaj
        w sekcji wyników poniżej — tam stoi w brzmieniu z bazy.
      </p>
    </section>
  );
}

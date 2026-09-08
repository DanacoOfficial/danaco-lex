"use client";

import { useState } from "react";

/**
 * Dopytanie przed odpytaniem bazy (§ 5.4.2).
 *
 * Pytanie pada tylko wtedy, gdy opis sprawy jest zbyt ogólny, żeby zawęzić
 * wyszukiwanie. Nie jest bramką: „Szukaj mimo to” stoi na równi z opcjami,
 * pełną szerokością i tym samym stopniem pisma, a pominięcie niczego nie blokuje.
 */

const DZIEDZINY = [
  { wartosc: "cywilne", etykieta: "Sprawa cywilna", skutek: "umowy, własność, odszkodowania, spadki" },
  { wartosc: "gospodarcze", etykieta: "Sprawa gospodarcza", skutek: "spory między przedsiębiorcami, spółki" },
  { wartosc: "pracy", etykieta: "Prawo pracy", skutek: "stosunek pracy, wynagrodzenie, zwolnienie" },
  { wartosc: "karne", etykieta: "Sprawa karna", skutek: "przestępstwa, wykroczenia, postępowanie karne" },
  { wartosc: "administracyjne", etykieta: "Sprawa administracyjna", skutek: "decyzje urzędów, pozwolenia, skargi do sądu" },
  { wartosc: "podatkowe", etykieta: "Podatki", skutek: "zobowiązania podatkowe, interpretacje, kontrola" },
];

/**
 * Opis zbyt ogólny to taki, który nie niesie ani dziedziny, ani kotwicy
 * w akcie: kilka słów bez wskazania przepisu, ustawy czy sygnatury.
 */
export function zbytOgolne(pytanie: string): boolean {
  const tekst = pytanie.trim().toLowerCase();
  if (tekst.length === 0) return false;
  const slowa = tekst.split(/\s+/).filter((x) => x.length > 2);
  if (slowa.length > 5) return false;
  const konkret = /art\.|artyku|§|ustaw|kodeks|rozporz|wyrok|sygn|uchwał|\d{2,}/.test(tekst);
  return !konkret;
}

export default function DopytanieZakresu({
  pytanie,
  naOdpowiedz,
  naPominiecie,
}: {
  pytanie: string;
  naOdpowiedz: (doprecyzowanie: string) => void;
  naPominiecie: () => void;
}) {
  const [wlasna, ustawWlasna] = useState("");

  return (
    <section
      className="lx-karta"
      aria-labelledby="dopytanie-zakresu"
      style={{ padding: "1.125rem 1.25rem", display: "grid", gap: "0.875rem", marginBottom: "2rem" }}
    >
      <div>
        <p
          style={{
            margin: "0 0 0.25rem",
            fontSize: "0.6875rem",
            fontWeight: 700,
            letterSpacing: "0.07em",
            textTransform: "uppercase",
            color: "var(--color-text-muted)",
          }}
        >
          Zanim odpytam bazę
        </p>
        <h2 id="dopytanie-zakresu" style={{ margin: 0, fontSize: "1.0625rem" }}>
          Czego dotyczy sprawa: „{pytanie}”?
        </h2>
        <p style={{ margin: "0.375rem 0 0", fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
          Dlaczego pytam: baza ma 3,17 mln orzeczeń i 39,5 tys. aktów. Wskazanie dziedziny
          odsiewa materiał z innych gałęzi prawa, zanim zapytanie pójdzie do bazy.
        </p>
      </div>

      <ul className="lista-czysta" style={{ display: "grid", gap: "0.5rem" }}>
        {DZIEDZINY.map((d) => (
          <li key={d.wartosc}>
            <button
              type="button"
              onClick={() => naOdpowiedz(d.etykieta)}
              className="lx-karta"
              style={{
                width: "100%",
                textAlign: "left",
                padding: "0.75rem 1rem",
                cursor: "pointer",
                fontFamily: "var(--font-ui)",
                color: "var(--color-text-primary)",
                display: "grid",
                gap: "0.1875rem",
              }}
            >
              <span style={{ fontSize: "0.9375rem", fontWeight: 600 }}>{d.etykieta}</span>
              <span style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>{d.skutek}</span>
            </button>
          </li>
        ))}
      </ul>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          const t = wlasna.trim();
          if (t) naOdpowiedz(t);
        }}
        style={{ display: "grid", gap: "0.5rem" }}
      >
        <label htmlFor="dopytanie-wlasna" style={{ fontSize: "0.8125rem", color: "var(--color-text-secondary)" }}>
          Albo opisz sprawę własnymi słowami
        </label>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <input
            id="dopytanie-wlasna"
            value={wlasna}
            onChange={(e) => ustawWlasna(e.target.value)}
            maxLength={500}
            placeholder="np. spór z wykonawcą o wady remontu mieszkania, umowa z 2023 r."
            style={{
              flex: "1 1 20rem",
              minWidth: 0,
              padding: "0.625rem 0.75rem",
              fontSize: "0.9375rem",
              fontFamily: "var(--font-ui)",
              border: "1px solid var(--color-border)",
              borderRadius: "6px",
              background: "var(--color-surface)",
              color: "var(--color-text-primary)",
            }}
          />
          <button
            type="submit"
            disabled={!wlasna.trim()}
            className="lx-btn lx-btn--glowny"
            style={{ cursor: wlasna.trim() ? "pointer" : "default" }}
          >
            Szukaj z tym opisem
          </button>
        </div>
      </form>

      <button
        type="button"
        onClick={naPominiecie}
        style={{
          width: "100%",
          padding: "0.75rem 1rem",
          fontSize: "0.9375rem",
          fontWeight: 600,
          fontFamily: "var(--font-ui)",
          cursor: "pointer",
          background: "transparent",
          color: "var(--color-brand-primary)",
          border: "2px solid var(--color-brand-primary)",
          borderRadius: "6px",
        }}
      >
        Szukaj mimo to
      </button>
      <p style={{ margin: 0, fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
        Pominięcie niczego nie blokuje — wyszukiwarka przejdzie wtedy wszystkimi dziedzinami naraz.
      </p>
    </section>
  );
}

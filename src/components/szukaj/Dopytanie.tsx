"use client";

import { useState } from "react";
import type { StanPytania } from "./rozmowa";

/**
 * Pytanie doprecyzowujące.
 *
 * Reguła nadrzędna: **dopytanie nie jest bramką**. Przycisk „szukaj mimo to"
 * stoi obok opcji, nie pod nimi i nie mniejszym pismem — użytkownik ma prawo
 * odmówić odpowiedzi bez poczucia, że coś traci. Pominięcie uruchamia
 * wyszukiwanie wariantowe, a wynik jest tak oznaczony.
 *
 * Pole własne jest obowiązkowe (kontrakt: `pole_wlasne` jest stałą `true`) —
 * dwie do czterech opcji nigdy nie wyczerpią sprawy.
 */
export default function Dopytanie({
  stan,
  zablokowane,
  naOdpowiedz,
}: {
  stan: StanPytania;
  zablokowane: boolean;
  naOdpowiedz: (o: { wybrana_opcja?: string; tekst?: string; pominieto?: boolean }) => void;
}) {
  const [wlasna, ustawWlasna] = useState("");
  const p = stan.ramka;
  const odpowiedziano = stan.odpowiedz !== null;

  if (odpowiedziano) {
    const o = stan.odpowiedz as NonNullable<StanPytania["odpowiedz"]>;
    const co = o.pominieto
      ? "pominięto — wyszukiwanie wariantowe"
      : o.tekst || p.opcje.find((x) => x.wartosc === o.wybrana_opcja)?.etykieta || o.wybrana_opcja;
    return (
      <div className="lx-karta" style={{ padding: "0.875rem 1rem" }}>
        <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
          {p.tresc}
        </p>
        <p style={{ margin: "0.375rem 0 0", fontSize: "0.9375rem", color: "var(--color-text-primary)" }}>
          <strong>Twoja odpowiedź:</strong> {co}
        </p>
      </div>
    );
  }

  return (
    <section
      className="lx-karta"
      aria-labelledby={`pyt-${p.id_pytania}`}
      style={{ padding: "1.125rem 1.25rem", display: "grid", gap: "0.875rem" }}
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
          Pytanie {p.numer_pytania} z 2
        </p>
        <h3 id={`pyt-${p.id_pytania}`} style={{ margin: 0, fontSize: "1.0625rem" }}>
          {p.tresc}
        </h3>
        {/* Uzasadnienie pytania jest widoczne, bo użytkownik ma prawo wiedzieć,
            po co go zatrzymano — a wyszukiwarce wolno pytać tylko wtedy,
            gdy odpowiedź realnie zmienia zbiór wyników. */}
        <p style={{ margin: "0.375rem 0 0", fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
          Dlaczego pytam: {p.czym_zmienia}
        </p>
      </div>

      <ul className="lista-czysta" style={{ display: "grid", gap: "0.5rem" }}>
        {p.opcje.map((o) => (
          <li key={o.wartosc}>
            <button
              type="button"
              disabled={zablokowane}
              onClick={() => naOdpowiedz({ wybrana_opcja: o.wartosc })}
              className="lx-karta"
              style={{
                width: "100%",
                textAlign: "left",
                padding: "0.75rem 1rem",
                cursor: zablokowane ? "default" : "pointer",
                fontFamily: "var(--font-ui)",
                color: "var(--color-text-primary)",
                display: "grid",
                gap: "0.1875rem",
              }}
            >
              <span style={{ fontSize: "0.9375rem", fontWeight: 600 }}>{o.etykieta}</span>
              <span style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>{o.skutek}</span>
            </button>
          </li>
        ))}
      </ul>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          const t = wlasna.trim();
          if (t) naOdpowiedz({ tekst: t });
        }}
        style={{ display: "grid", gap: "0.5rem" }}
      >
        <label htmlFor={`wlasna-${p.id_pytania}`} style={{ fontSize: "0.8125rem", color: "var(--color-text-secondary)" }}>
          Albo napisz własnymi słowami
        </label>
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <input
            id={`wlasna-${p.id_pytania}`}
            value={wlasna}
            onChange={(e) => ustawWlasna(e.target.value)}
            disabled={zablokowane}
            maxLength={500}
            placeholder="np. chodzi o umowę zawartą w 2019 r."
            style={{
              flex: "1 1 18rem",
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
            disabled={zablokowane || !wlasna.trim()}
            className="lx-przycisk"
            style={{ padding: "0.625rem 1rem", cursor: wlasna.trim() ? "pointer" : "default" }}
          >
            Odpowiedz
          </button>
        </div>
      </form>

      {/* Przycisk pominięcia stoi na równi z opcjami — celowo pełną szerokością
          i tym samym stopniem pisma. Schowany byłby bramką w przebraniu. */}
      <button
        type="button"
        disabled={zablokowane}
        onClick={() => naOdpowiedz({ pominieto: true })}
        style={{
          width: "100%",
          padding: "0.75rem 1rem",
          fontSize: "0.9375rem",
          fontWeight: 600,
          fontFamily: "var(--font-ui)",
          cursor: zablokowane ? "default" : "pointer",
          background: "transparent",
          color: "var(--color-brand-primary)",
          border: "2px solid var(--color-brand-primary)",
          borderRadius: "6px",
        }}
      >
        Szukaj mimo to
      </button>
      <p style={{ margin: 0, fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
        Pominięcie niczego nie blokuje. Wyszukiwarka przejdzie wtedy wariantami naraz,
        a wynik zostanie tak oznaczony.
      </p>
    </section>
  );
}

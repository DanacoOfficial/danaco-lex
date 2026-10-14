"use client";

import { NAZWA_REPOZYTORIUM, type RamkaPostep, type RamkaRozbior, type Tura } from "./rozmowa";

/**
 * Pasek postępu przeszukania.
 *
 * To jest element sprzedażowy, nie tylko techniczny. Użytkownik czekający
 * kilkanaście sekund na pustym ekranie zamyka kartę; użytkownik widzący,
 * CZEGO wyszukiwarka szuka, czeka i widzi wartość, za którą płaci. Dlatego
 * pokazujemy zdanie z rundy dosłownie („runda 3/6 — szukam orzecznictwa
 * Sądu Najwyższego o legitymacji czynnej nabywcy wierzytelności"), a nie
 * ogólnikowe „przetwarzanie".
 */

function Rozbior({ r }: { r: RamkaRozbior }) {
  const slownie = {
    ogolne: "pytanie ogólne",
    czesciowo_okreslone: "pytanie częściowo określone",
    okreslone: "pytanie określone",
  }[r.okreslonosc_slownie];

  return (
    <div style={{ display: "grid", gap: "0.5rem" }}>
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
        Co zrozumiałem z pytania
      </p>
      <ul className="lista-czysta" style={{ display: "flex", flexWrap: "wrap", gap: "0.375rem" }}>
        {r.wymiary.map((w) => (
          <li
            key={w.id}
            style={{
              fontSize: "0.8125rem",
              padding: "0.1875rem 0.5rem",
              border: "1px solid var(--color-border)",
              borderRadius: "999px",
              color: "var(--color-text-secondary)",
            }}
          >
            <span style={{ color: "var(--color-text-muted)" }}>{w.rodzaj.replace(/_/g, " ")}: </span>
            {w.nazwa}
            {w.wartosc_rozpoznana && w.wartosc_rozpoznana !== w.nazwa ? ` → ${w.wartosc_rozpoznana}` : ""}
          </li>
        ))}
      </ul>
      <p style={{ margin: 0, fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
        {slownie} ({r.ocena_okreslonosci.toLocaleString("pl-PL")}) · przeszukuję:{" "}
        {r.zbiory_planowane.map((z) => NAZWA_REPOZYTORIUM[z].toLowerCase()).join(", ")}
        {r.zlozone ? " · pytanie złożone, do 10 rund" : ""}
      </p>
    </div>
  );
}

export default function PostepRund({ tura, pracuje }: { tura: Tura; pracuje: boolean }) {
  const ostatnia: RamkaPostep | undefined = tura.rundy.at(-1);
  const maks = ostatnia?.rund_maks ?? (tura.rozbior?.zlozone ? 10 : 6);
  const teraz = ostatnia?.numer_rundy ?? 0;
  const udzial = maks > 0 ? Math.min(100, Math.round((teraz / maks) * 100)) : 0;

  if (!tura.rozbior && !tura.rundy.length) return null;

  return (
    <section
      className="lx-karta"
      style={{ padding: "1.125rem 1.25rem", display: "grid", gap: "0.875rem" }}
      aria-label="Przebieg przeszukania"
    >
      {tura.rozbior && <Rozbior r={tura.rozbior} />}

      {(tura.rundy.length > 0 || pracuje) && (
        <div style={{ display: "grid", gap: "0.5rem" }}>
          <div
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={maks}
            aria-valuenow={teraz}
            aria-valuetext={ostatnia ? ostatnia.opis : "przygotowuję zapytania"}
            style={{
              height: "0.375rem",
              borderRadius: "999px",
              background: "var(--color-border)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                width: `${udzial}%`,
                height: "100%",
                background: "var(--color-brand-gold)",
                transition: "width .4s ease",
              }}
            />
          </div>
          <p style={{ margin: 0, fontSize: "0.9375rem", color: "var(--color-text-primary)" }}>
            {ostatnia ? ostatnia.opis : "Układam plan przeszukania…"}
          </p>
          {ostatnia && (
            <p style={{ margin: 0, fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
              trafień w rundzie: {ostatnia.liczba_trafien.toLocaleString("pl-PL")} · nowych:{" "}
              {ostatnia.liczba_nowych.toLocaleString("pl-PL")} · czas:{" "}
              {(ostatnia.czas_od_startu_ms / 1000).toFixed(1).replace(".", ",")} s
            </p>
          )}
        </div>
      )}
    </section>
  );
}

"use client";

import { NAZWA_REPOZYTORIUM, type Tura } from "./rozmowa";

/**
 * Rozwijalny wykaz wykonanych zapytań.
 *
 * Prawnik chce wiedzieć, czego szukano — i czego NIE sprawdzono. To buduje
 * zaufanie mocniej niż sam wynik i dowodzi, że narzędzie zrobiło więcej niż
 * jedno zapytanie. Zapytania pokazujemy w całości: żadnych wielokropków,
 * bo urwane zapytanie nie jest dowodem niczego.
 */
export default function PrzebiegPrzeszukania({ tura }: { tura: Tura }) {
  const rundy = tura.rundy;
  if (!rundy.length) return null;

  const z = tura.zakonczono;
  const lacznie = rundy.reduce((s, r) => s + r.liczba_trafien, 0);

  return (
    <details className="lx-karta" style={{ padding: "0.875rem 1rem" }}>
      <summary
        style={{
          cursor: "pointer",
          fontSize: "0.875rem",
          fontWeight: 600,
          color: "var(--color-text-primary)",
        }}
      >
        Przebieg przeszukania — {rundy.length}{" "}
        {rundy.length === 1 ? "runda" : rundy.length < 5 ? "rundy" : "rund"},{" "}
        {lacznie.toLocaleString("pl-PL")}{" "}
        {lacznie === 1 ? "trafienie" : lacznie % 10 >= 2 && lacznie % 10 <= 4 && (lacznie % 100 < 10 || lacznie % 100 > 20) ? "trafienia" : "trafień"}
      </summary>

      <ol style={{ margin: "0.875rem 0 0", paddingLeft: "1.25rem", display: "grid", gap: "0.75rem" }}>
        {rundy.map((r) => (
          <li key={r.nr} style={{ fontSize: "0.8125rem", color: "var(--color-text-secondary)" }}>
            <p style={{ margin: 0, color: "var(--color-text-primary)" }}>{r.opis}</p>
            <p style={{ margin: "0.1875rem 0 0" }}>
              <code style={{ fontFamily: "var(--font-legal)", color: "var(--color-brand-primary)" }}>
                szukaj(„{r.zapytanie_wykonane.zapytanie}”)
              </code>
            </p>
            <p style={{ margin: "0.1875rem 0 0", color: "var(--color-text-muted)" }}>
              zbiory: {r.zapytanie_wykonane.zbiory.map((x) => NAZWA_REPOZYTORIUM[x].toLowerCase()).join(", ")}
              {" · "}limit: {r.zapytanie_wykonane.limit}
              {r.zapytanie_wykonane.filtry && Object.keys(r.zapytanie_wykonane.filtry).length > 0
                ? " · filtry: " +
                  Object.entries(r.zapytanie_wykonane.filtry)
                    .map(([k, v]) => `${k}=${String(v)}`)
                    .join(", ")
                : " · bez filtrów"}
              {" · "}trafień: {r.liczba_trafien} (nowych: {r.liczba_nowych})
              {" · "}
              {(r.czas_od_startu_ms / 1000).toFixed(1).replace(".", ",")} s od startu
            </p>
          </li>
        ))}
      </ol>

      {z && (
        <p style={{ margin: "0.875rem 0 0", fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
          Zużycie: {z.zuzycie.wywolan_szukaj ?? 0} wywołań wyszukiwania,{" "}
          {z.zuzycie.wywolan_modelu ?? 0} wywołań modelu, czas łączny{" "}
          {(z.czas_calkowity_ms / 1000).toFixed(1).replace(".", ",")} s.
        </p>
      )}
    </details>
  );
}

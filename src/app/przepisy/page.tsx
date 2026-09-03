import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { KODEKSY } from "@/data/kodeksy";
import { STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = {
  title: "Przepisy",
  description:
    "870 tys. jednostek redakcyjnych z 37 tys. aktów prawnych. Kodeksy podstawowe " +
    "i punkty wejścia do wyszukiwania przepisów w bazie Danaco LEX.",
  alternates: { canonical: "https://danaco-lex.pl/przepisy" },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Baza"
      tytul="Przepisy"
      wprowadzenie={`${liczba(STAN_BAZY.artykuly)} jednostek redakcyjnych z ${liczba(STAN_BAZY.akty)} aktów prawnych. Możesz wpisać oznaczenie wprost — „art. 118 KC" — albo opisać zagadnienie zwykłym zdaniem.`}
      aktualizacja={STAN_BAZY.data}
    >
      <h2>Kodeksy podstawowe</h2>
      <p>
        Każdy kodeks jest w bazie w całości, z podziałem na artykuły i jednostki niższego
        rzędu, z metryką aktu i stanem obowiązywania.
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
          gap: "1.25rem",
          margin: "2rem 0 2.5rem",
        }}
      >
        {KODEKSY.map((k) => (
          <div key={k.skrot} className="karta" style={{ padding: "1.375rem" }}>
            <p
              style={{
                margin: "0 0 0.375rem",
                fontFamily: "var(--font-legal)",
                fontSize: "0.8125rem",
                fontWeight: 600,
                color: "var(--color-brand-gold-dark)",
              }}
            >
              {k.skrot}
            </p>
            <h3 style={{ fontSize: "1.125rem", marginTop: 0, marginBottom: "0.5rem" }}>
              {k.nazwa}
            </h3>
            <p style={{ margin: "0 0 0.875rem", fontSize: "0.875rem", color: "var(--color-text-secondary)" }}>
              {k.opis}
            </p>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.375rem" }}>
              {k.przyklady.map((p) => (
                <Link
                  key={p}
                  href={`/szukaj?q=${encodeURIComponent(p)}`}
                  style={{
                    fontFamily: "var(--font-legal)",
                    fontSize: "0.75rem",
                    color: "var(--color-brand-primary)",
                    background: "var(--color-bg-brand-subtle)",
                    borderRadius: "0.375rem",
                    padding: "0.1875rem 0.5rem",
                    textDecoration: "none",
                  }}
                >
                  {p}
                </Link>
              ))}
            </div>
          </div>
        ))}
      </div>

      <h2>Jak szukać przepisu</h2>
      <p>
        Pole zapytania rozpoznaje cztery postacie wpisu i pokazuje żetonem, jak zrozumiało
        to, co napisałeś:
      </p>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Wpis</th>
              <th>Rozpoznany tryb</th>
              <th>Co dostajesz</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>
                <code>art. 118 KC</code>
              </td>
              <td>przepis</td>
              <td>Brzmienie jednostki, metryka aktu, orzecznictwo do niej.</td>
            </tr>
            <tr>
              <td>
                <code>III CZP 29/16</code>
              </td>
              <td>sygnatura</td>
              <td>Orzeczenie wprost, wraz z powołanymi przepisami.</td>
            </tr>
            <tr>
              <td>
                <code>Dz.U. 1964/16/93</code>
              </td>
              <td>dziennik ustaw</td>
              <td>Akt spod wskazanej pozycji.</td>
            </tr>
            <tr>
              <td>
                <code>od kiedy liczy się termin przedawnienia</code>
              </td>
              <td>pytanie</td>
              <td>Wyszukiwarka układa zapytania i wykonuje je za Ciebie.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <p style={{ marginTop: "2rem" }}>
        <Link
          href="/szukaj"
          style={{
            display: "inline-block",
            background: "var(--color-btn)",
            color: "var(--color-text-on-gold)",
            borderRadius: "var(--radius-button)",
            padding: "0.75rem 1.5rem",
            fontWeight: 600,
            textDecoration: "none",
          }}
        >
          Otwórz wyszukiwarkę
        </Link>
      </p>
    </Dokument>
  );
}

import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Kontakt",
  description:
    "Zgłoszenie błędu w treści, wniosek o klucz API, sprawy licencyjne i kontakt " +
    "w sprawie danych osobowych.",
  alternates: { canonical: "https://danaco-lex.pl/kontakt" },
  openGraph: {
    title: "Kontakt",
    description: "Zgłoszenie błędu w treści, wniosek o klucz API, sprawy licencyjne i kontakt " +
    "w sprawie danych osobowych.",
    url: "https://danaco-lex.pl/kontakt",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const SPRAWY = [
  {
    tytul: "Błąd w treści",
    opis:
      "Zły przepis w wyniku, przekręcona teza, nieaktualne brzmienie. Podaj zapytanie " +
      "i to, co się nie zgadza — poprawiamy dane u źródła, nie obchodzimy ich w interfejsie.",
    adres: "support@danaco-core.pl",
  },
  {
    tytul: "Klucz API",
    opis:
      "Podaj nazwę instytucji, przewidywane zastosowanie i szacowaną liczbę zapytań dziennie.",
    adres: "support@danaco-core.pl",
  },
  {
    tytul: "Licencja i wykorzystanie danych",
    opis: "Pytania o warunki dalszego udostępniania materiału pobranego z serwisu.",
    adres: "support@danaco-core.pl",
  },
  {
    tytul: "Dane osobowe",
    opis:
      "Wnioski dotyczące danych osobowych, w tym danych występujących w opublikowanych " +
      "orzeczeniach.",
    adres: "support@danaco-core.pl",
  },
];

export default function Strona() {
  return (
    <Dokument
      nadtytul="Kontakt"
      tytul="Kontakt"
      wprowadzenie="Serwis nie prowadzi kont użytkowników ani czatu. Wszystkie sprawy załatwiamy mailem."
      aktualizacja={STAN_BAZY.data}
    >
      <div style={{ display: "grid", gap: "1rem", margin: "1.5rem 0 2.5rem" }}>
        {SPRAWY.map((s) => (
          <div key={s.tytul} className="lx-karta" style={{ padding: "1.125rem 1.375rem" }}>
            <h3 style={{ fontSize: "1.0625rem", marginTop: 0, marginBottom: "0.375rem" }}>
              {s.tytul}
            </h3>
            <p style={{ margin: "0 0 0.625rem", fontSize: "0.9375rem", color: "var(--color-text-secondary)" }}>
              {s.opis}
            </p>
            <a href={`mailto:${s.adres}`} style={{ fontFamily: "var(--font-legal)", fontSize: "0.875rem" }}>
              {s.adres}
            </a>
          </div>
        ))}
      </div>

      <h2>Dane podmiotu</h2>
      <div className="przewijana">
        <table>
          <tbody>
            <tr>
              <th>Właściciel serwisu</th>
              <td>Danaco Holding Group Sp. z o.o.</td>
            </tr>
            <tr>
              <th>System</th>
              <td>Danaco Core CRS</td>
            </tr>
            <tr>
              <th>Produkt</th>
              <td>Danaco LEX</td>
            </tr>
            <tr>
              <th>Adres poczty</th>
              <td>support@danaco-core.pl</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2>Czego tu nie załatwimy</h2>
      <p>
        Nie udzielamy porad prawnych i nie oceniamy indywidualnych spraw — także mailem.
        Serwis udostępnia materiał źródłowy; sprawa wymagająca oceny prawnej należy do
        adwokata lub radcy prawnego. Zakres opisuje{" "}
        <Link href="/granice">Czego nie robimy</Link>.
      </p>
    </Dokument>
  );
}

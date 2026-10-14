import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Dokumentacja",
  description:
    "Dokumentacja Danaco LEX: architektura, metodyka wyszukiwania, kontrakt odpowiedzi, " +
    "API dla instytucji, granice systemu i stan usługi.",
  alternates: { canonical: "https://danaco-lex.pl/dokumentacja" },
  openGraph: {
    title: "Dokumentacja",
    description: "Dokumentacja Danaco LEX: architektura, metodyka wyszukiwania, kontrakt odpowiedzi, " +
    "API dla instytucji, granice systemu i stan usługi.",
    url: "https://danaco-lex.pl/dokumentacja",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const DZIALY = [
  {
    href: "/jak-to-dziala",
    nazwa: "Zasada działania",
    opis: "Droga zapytania od pola do bazy, przez trzy maszyny o rozdzielonych rolach.",
  },
  {
    href: "/metodyka",
    nazwa: "Metodyka wyszukiwania",
    opis: "Warstwa pełnotekstowa, warstwa znaczeniowa, scalanie rankingów, autotezy.",
  },
  {
    href: "/dokumentacja/api",
    nazwa: "API dla instytucji",
    opis: "Dostęp maszynowy do bazy: uwierzytelnianie, czynności, limity, kontrakt odpowiedzi.",
  },
  {
    href: "/o-bazie",
    nazwa: "Skład bazy",
    opis: "Co dokładnie jest w bazie, w jakich liczbach i jak zbiory są ze sobą powiązane.",
  },
  {
    href: "/aktualnosc",
    nazwa: "Aktualność danych",
    opis: "Cykl odświeżania, data odniesienia, stany artykułu.",
  },
  {
    href: "/granice",
    nazwa: "Czego nie robimy",
    opis: "Czego serwis nie robi i czego nie wie — spisane wprost.",
  },
  {
    href: "/status",
    nazwa: "Stan usługi",
    opis: "Bieżący stan witryny, wyszukiwarki i połączenia z bazą.",
  },
];

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumentacja"
      tytul="Dokumentacja Danaco LEX"
      wprowadzenie="Wszystko, co trzeba wiedzieć, żeby ocenić, czy i jak można na tym serwisie polegać."
      aktualizacja={STAN_BAZY.data}
    >
      <h2>Działy</h2>
      <div style={{ display: "grid", gap: "1rem", margin: "1.75rem 0 2.5rem" }}>
        {DZIALY.map((d) => (
          <Link
            key={d.href}
            href={d.href}
            className="lx-karta"
            style={{ padding: "1.125rem 1.375rem", textDecoration: "none", color: "inherit" }}
          >
            <h3
              style={{
                fontSize: "1.0625rem",
                marginTop: 0,
                marginBottom: "0.3125rem",
                color: "var(--color-brand-primary)",
              }}
            >
              {d.nazwa}
            </h3>
            <p style={{ margin: 0, fontSize: "0.9375rem", color: "var(--color-text-secondary)" }}>
              {d.opis}
            </p>
          </Link>
        ))}
      </div>

      <h2>Kontrakt odpowiedzi</h2>
      <p>
        Każde wyszukiwanie zwraca ten sam zestaw pól. Znajomość kontraktu przydaje się przy
        korzystaniu z API, ale tłumaczy też, co widzisz na ekranie.
      </p>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Pole</th>
              <th>Zawartość</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>
                <code>odpowiedz</code>
              </td>
              <td>
                Lista zdań. Każde zdanie ma <code>źródło</code> — oznaczenie jednostki
                albo sygnaturę. Zdanie bez źródła nie jest pokazywane.
              </td>
            </tr>
            <tr>
              <td>
                <code>zapytania</code>
              </td>
              <td>Zapytania faktycznie wykonane w bazie: narzędzie, fraza, liczba trafień.</td>
            </tr>
            <tr>
              <td>
                <code>przepisy</code>
              </td>
              <td>Akt, jednostka, tytuł, dosłowny fragment, uzasadnienie doboru.</td>
            </tr>
            <tr>
              <td>
                <code>orzeczenia</code>
              </td>
              <td>Sygnatura, sąd, data, teza z bazy, uzasadnienie doboru.</td>
            </tr>
            <tr>
              <td>
                <code>dalej</code>
              </td>
              <td>Propozycje kolejnego kroku wyszukiwania, gotowe do wykonania.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2>Zasada nadrzędna</h2>
      <p>
        Jedna reguła stoi ponad resztą dokumentacji:{" "}
        <strong>
          treść wygenerowana bez wskazania artykułu nie pojawia się na ekranie
        </strong>
        . Nie ma widoku, w którym serwis twierdzi coś o prawie bez podania źródła. Wynika
        z tego budowa wszystkich widoków odpowiedzi: najpierw źródło, potem zdanie.
      </p>
    </Dokument>
  );
}

import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { ZBIORY, STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = {
  title: "Co jest w bazie",
  description:
    "3,17 mln orzeczeń, 912 tys. przepisów, 38 tys. aktów, 84 tys. autotez, komentarze " +
    "i linie orzecznicze. Skład bazy Danaco LEX z liczbami zmierzonymi, nie szacowanymi.",
  alternates: { canonical: "https://danaco-lex.pl/o-bazie" },
  openGraph: {
    title: "Co jest w bazie",
    description: "3,17 mln orzeczeń, 912 tys. przepisów, 38 tys. aktów, 84 tys. autotez, komentarze " +
    "i linie orzecznicze. Skład bazy Danaco LEX z liczbami zmierzonymi, nie szacowanymi.",
    url: "https://danaco-lex.pl/o-bazie",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Baza"
      tytul="Co jest w bazie"
      wprowadzenie={`Liczby poniżej pochodzą z pomiaru bazy z ${STAN_BAZY.data}, nie z materiałów reklamowych. Całość zajmuje ${STAN_BAZY.rozmiarGiB} GiB.`}
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "zbiory", nazwa: "Zbiory" },
        { id: "orzecznictwo", nazwa: "Zakres orzecznictwa" },
        { id: "akty", nazwa: "Zakres aktów prawnych" },
        { id: "powiazania", nazwa: "Powiązania między rekordami" },
        { id: "czego-nie-ma", nazwa: "Czego w bazie nie ma" },
      ]}
    >
      <h2 id="zbiory">Zbiory</h2>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Zbiór</th>
              <th>Liczba</th>
              <th>Co obejmuje</th>
            </tr>
          </thead>
          <tbody>
            {ZBIORY.map((z) => (
              <tr key={z.nazwa}>
                <td>
                  <strong>{z.nazwa}</strong>
                </td>
                <td style={{ fontFamily: "var(--font-legal)", whiteSpace: "nowrap" }}>
                  {liczba(z.liczba)}
                </td>
                <td>{z.opis}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 id="orzecznictwo">Zakres orzecznictwa</h2>
      <p>
        Baza obejmuje orzeczenia Sądu Najwyższego, sądów apelacyjnych, okręgowych
        i rejonowych, wojewódzkich sądów administracyjnych, Naczelnego Sądu
        Administracyjnego oraz Trybunału Konstytucyjnego.
      </p>
      <p>
        Rozkład jest nierówny i musisz o tym wiedzieć: orzecznictwo Sądu Najwyższego
        i sądów administracyjnych jest pokryte bardzo dobrze, orzecznictwo sądów
        rejonowych — wyrywkowo, bo tylko część trafia do zbiorów publicznych.
      </p>
      <p>
        Dla orzeczeń SN, SA i SO baza zawiera {liczba(STAN_BAZY.autotezy)} autotez —
        tez wyprowadzonych maszynowo z uzasadnień tam, gdzie orzeczenie nie ma tezy
        redakcyjnej. Autoteza jest zawsze oznaczona jako autoteza.
      </p>

      <h2 id="akty">Zakres aktów prawnych</h2>
      <p>
        {liczba(STAN_BAZY.akty)} aktów — ustawy, rozporządzenia i akty wykonawcze —
        rozłożonych na {liczba(STAN_BAZY.artykuly)} artykułów. Każdy akt ma
        metrykę: publikator, datę wejścia w życie, wersję i status.
      </p>
      <p>
        Kodeksy podstawowe (cywilny, karny, pracy, rodzinny i opiekuńczy, postępowania
        cywilnego, postępowania administracyjnego) są pokryte w całości, z podziałem na
        artykuły i jednostki niższego rzędu.
      </p>

      <h2 id="powiazania">Powiązania między rekordami</h2>
      <p>
        Rekordy nie leżą osobno. Baza przechowuje powiązania orzeczenie–przepis
        (które orzeczenie stosuje który przepis), orzeczenie–orzeczenie (co cytuje co)
        oraz ranking cytowań. Na tej podstawie powstaje{" "}
        {liczba(STAN_BAZY.linie)} linii orzeczniczych — ustalonych kierunków wykładni.
      </p>
      <p>
        Dzięki temu wyszukiwarka może przejść od przepisu do orzecznictwa i z powrotem
        w jednym wyszukiwania, zamiast traktować każde zapytanie jak osobne.
      </p>

      <h2 id="czego-nie-ma">Czego w bazie nie ma</h2>
      <ul>
        <li>Akt sądowych i dokumentów spraw — baza zawiera wyłącznie źródła prawa.</li>
        <li>Danych osobowych stron poza tym, co jest w opublikowanych orzeczeniach.</li>
        <li>Prawa obcego i unijnego w zakresie systematycznym.</li>
        <li>Piśmiennictwa naukowego poza komentarzami do przepisów.</li>
      </ul>
      <p>
        O ograniczeniach mówi szerzej <Link href="/granice">Czego nie robimy</Link>,
        a o dacie danych — <Link href="/aktualnosc">Aktualność danych</Link>.
      </p>
    </Dokument>
  );
}

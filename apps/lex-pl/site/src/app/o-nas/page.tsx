import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = {
  title: "O projekcie",
  description:
    "Kto stoi za Danaco LEX, po co powstał dostęp do bazy polskiego prawa z wyszukiwarką " +
    "i jakimi zasadami kieruje się ten serwis.",
  alternates: { canonical: "https://danaco-lex.pl/o-nas" },
  openGraph: {
    title: "O projekcie",
    description: "Kto stoi za Danaco LEX, po co powstał dostęp do bazy polskiego prawa z wyszukiwarką " +
    "i jakimi zasadami kieruje się ten serwis.",
    url: "https://danaco-lex.pl/o-nas",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="O projekcie"
      tytul="O Danaco LEX"
      wprowadzenie="Baza polskiego prawa z wyszukiwarką, która wykonuje pracę wyszukiwawczą za użytkownika."
      aktualizacja={STAN_BAZY.data}
    >
      <h2>Po co to powstało</h2>
      <p>
        Prawo jest jawne, ale dostęp do niego bywa pozorny. Teksty są publicznie dostępne,
        a mimo to znalezienie odpowiedzi wymaga umiejętności, których większość ludzi nie ma
        i nie musi mieć: znajomości nazw aktów, terminologii ustawowej i sposobu, w jaki sąd
        opisuje daną instytucję w uzasadnieniu.
      </p>
      <p>
        Danaco LEX zdejmuje ten wymóg. Pytanie zadaje się zwykłym zdaniem, a układanie
        i wykonywanie zapytań przejmuje system.
      </p>

      <h2>Zasady</h2>
      <ol>
        <li>
          <strong>Bez źródła nie ma zdania.</strong> Treść, której nie da się przypiąć do
          artykułu albo sygnatury, nie pojawia się na ekranie. To reguła
          konstrukcyjna, nie deklaracja.
        </li>
        <li>
          <strong>Jawność zapytań.</strong> Skoro zapytania układa system, użytkownik musi
          widzieć, jakie padły — inaczej nie wie, czego nie sprawdzono.
        </li>
        <li>
          <strong>Data zawsze widoczna.</strong> Wzięcie brzmienia archiwalnego za
          obowiązujące to najpoważniejsze ryzyko tego produktu. Oznaczenie stanu i data
          odniesienia nie chowają się za interakcją na żadnej szerokości ekranu.
        </li>
        <li>
          <strong>Granice wypowiedziane wprost.</strong> Czego serwis nie potrafi, jest
          napisane na osobnej stronie, nie ukryte w regulaminie.
        </li>
        <li>
          <strong>Pusty wynik jest odpowiedzią.</strong> Wymyślona sygnatura nie jest.
        </li>
      </ol>

      <h2>Skala</h2>
      <p>
        {liczba(STAN_BAZY.orzeczenia)} orzeczeń, {liczba(STAN_BAZY.artykuly)} jednostek
        redakcyjnych z {liczba(STAN_BAZY.akty)} aktów, {liczba(STAN_BAZY.autotezy)} autotez
        i {liczba(STAN_BAZY.linie)} linii orzeczniczych. Razem {STAN_BAZY.rozmiarGiB} GiB,
        stan na {STAN_BAZY.data}. Skład opisuje{" "}
        <Link href="/o-bazie">Co jest w bazie</Link>.
      </p>

      <h2>Kto za tym stoi</h2>
      <p>
        Danaco LEX jest częścią systemu <strong>Danaco Core CRS</strong>, którego
        właścicielem jest Danaco Holding Group Sp. z o.o. Serwis jest witryną bliźniaczą
        wobec <a href="https://e-kancelaria.app">e-kancelaria.app</a> — tam prowadzona jest
        analiza konkretnej sprawy, tutaj udostępniany jest przepisy i wyroki.
      </p>

      <h2>Wyszukiwarka utrzymania</h2>
      <p>
        Dostęp do bazy jest płatny w pakiecie Pro — z tego finansujemy utrzymanie bazy, wyszukiwarki i serwerów. Strony tematyczne, słownik i dokumenty serwisu pozostają otwarte dla każdego.
      </p>

      <p style={{ marginTop: "2rem" }}>
        Kontakt: <Link href="/kontakt">strona kontaktu</Link>.
      </p>
    </Dokument>
  );
}

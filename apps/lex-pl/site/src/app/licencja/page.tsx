import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Licencja i źródła",
  description:
    "Skąd pochodzą dane w bazie Danaco LEX, co można z nimi zrobić i na jakich warunkach " +
    "korzystać z opracowań własnych serwisu.",
  alternates: { canonical: "https://danaco-lex.pl/licencja" },
  openGraph: {
    title: "Licencja i źródła",
    description: "Skąd pochodzą dane w bazie Danaco LEX, co można z nimi zrobić i na jakich warunkach " +
    "korzystać z opracowań własnych serwisu.",
    url: "https://danaco-lex.pl/licencja",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumenty"
      tytul="Licencja i źródła"
      wprowadzenie="Teksty prawa są dobrem wspólnym. Opracowania, które wokół nich zbudowaliśmy, mają swojego autora — poniżej gdzie przebiega granica."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "zrodla", nazwa: "Skąd pochodzą dane" },
        { id: "teksty", nazwa: "Teksty aktów i orzeczeń" },
        { id: "opracowania", nazwa: "Opracowania własne" },
        { id: "zasady", nazwa: "Zasady dalszego wykorzystania" },
        { id: "znak", nazwa: "Znak towarowy" },
      ]}
    >
      <h2 id="zrodla">Skąd pochodzą dane</h2>
      <p>
        Materiał pochodzi z publicznie dostępnych zbiorów źródeł prawa: publikatorów
        urzędowych, portali orzeczeń sądów powszechnych, bazy orzeczeń sądów
        administracyjnych, zbiorów Sądu Najwyższego i Trybunału Konstytucyjnego.
      </p>
      <p>
        Dane są pobierane cyklicznie i wciągane do bazy bez pośredniej poczekalni. Przy
        każdym akcie zachowana jest metryka: publikator, data wejścia w życie i status.
      </p>

      <h2 id="teksty">Teksty aktów i orzeczeń</h2>
      <p>
        Zgodnie z art. 4 ustawy o prawie autorskim i prawach pokrewnych nie stanowią
        przedmiotu prawa autorskiego akty normatywne i ich urzędowe projekty, urzędowe
        dokumenty, materiały, znaki i symbole, a także opublikowane opisy patentowe.
        Orzeczenia sądów mieszczą się w kategorii dokumentów urzędowych.
      </p>
      <p>
        Oznacza to, że sam tekst przepisu i sam tekst orzeczenia możesz wykorzystywać
        swobodnie. Nasza rola sprowadza się do ich zebrania, uporządkowania i udostępnienia.
      </p>

      <h2 id="opracowania">Opracowania własne</h2>
      <p>Ochronie podlega natomiast to, co powstało w Serwisie:</p>
      <ul>
        <li>autotezy — tezy wyprowadzone maszynowo z uzasadnień;</li>
        <li>linie orzecznicze i powiązania między rekordami;</li>
        <li>układ bazy, struktura jednostek i sposób oznaczania stanu;</li>
        <li>interfejs, identyfikacja wizualna i dokumentacja Serwisu.</li>
      </ul>
      <p>
        Uprawnionym jest Danaco Holding Group Sp. z o.o. Korzystanie z tych elementów poza
        zwykłym użytkiem Serwisu wymaga uzgodnienia.
      </p>

      <h2 id="zasady">Zasady dalszego wykorzystania</h2>
      <p>
        Jeśli udostępniasz dalej materiał pobrany z Serwisu — w publikacji, w systemie
        wewnętrznym, w pracy naukowej — prosimy o zachowanie trzech rzeczy:
      </p>
      <ol>
        <li>
          <strong>Pochodzenia i daty.</strong> Podaj, że materiał pochodzi z Danaco LEX,
          i wskaż datę pobrania. Bez daty czytelnik nie wie, jaki stan prawny widzi.
        </li>
        <li>
          <strong>Oznaczeń stanu jednostki.</strong> Nie usuwaj informacji o tym, czy przepis
          obowiązuje, czy jest archiwalny. Usunięcie ich tworzy dokładnie to ryzyko, którego
          cały ten projekt unika.
        </li>
        <li>
          <strong>Rozróżnienia tezy od autotezy.</strong> Autoteza jest opracowaniem
          maszynowym i nie może być prezentowana jako teza redakcyjna sądu.
        </li>
      </ol>
      <p>
        Masowe pobieranie z pominięciem API oraz odsprzedaż dostępu bez uzgodnienia są
        niedozwolone. Warunki dostępu maszynowego opisuje{" "}
        <Link href="/dokumentacja/api">API dla instytucji</Link>.
      </p>

      <h2 id="znak">Znak towarowy</h2>
      <p>
        Nazwa i znak graficzny „Danaco LEX" oraz „Danaco Core CRS" należą do Danaco Holding
        Group Sp. z o.o. Powołanie nazwy przy podawaniu źródła jest wolne; posługiwanie się
        znakiem w sposób sugerujący powiązanie lub certyfikację wymaga zgody.
      </p>
    </Dokument>
  );
}

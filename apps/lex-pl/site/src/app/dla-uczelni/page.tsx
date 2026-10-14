import type { Metadata } from "next";
import StronaDlaKogos from "@/components/layout/StronaDlaKogos";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Dla uczelni",
  description:
    "Dostęp do 3,17 mln orzeczeń dla studentów, doktorantów i badaczy. " +
    "Danaco LEX z jawnym śladem zapytań — nadaje się do opisania w metodologii.",
  alternates: { canonical: "https://danaco-lex.pl/dla-uczelni" },
  openGraph: {
    title: "Dla uczelni",
    description: "Dostęp do 3,17 mln orzeczeń dla studentów, doktorantów i badaczy. " +
    "Danaco LEX z jawnym śladem zapytań — nadaje się do opisania w metodologii.",
    url: "https://danaco-lex.pl/dla-uczelni",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <StronaDlaKogos
      nadtytul="Dla instytucji"
      tytul="Dla uczelni"
      wprowadzenie="Dostęp do orzecznictwa bywa dla studenta barierą finansową. Tu jej nie ma — a pełna lista zapytań sprawia, że zapytanie da się opisać w pracy."
      aktualizacja={STAN_BAZY.data}
      problem={[
        "Komercyjne bazy prawa są dla studenta i doktoranta kosztowne, a dostęp uczelniany bywa ograniczony liczbą stanowisk i wygasa po obronie.",
        "Przy pracy naukowej liczy się nie tylko wynik zapytania, ale i jej powtarzalność. Wyszukiwarka, która nie pokazuje, czego szukała, jest w metodologii bezużyteczna.",
      ]}
      korzysci={[
        {
          tytul: "Zapytanie, którą da się opisać",
          tresc:
            "Każde wyszukiwanie zwraca listę wykonanych zapytań: narzędzie, dokładną frazę i liczbę trafień. To materiał wprost do rozdziału metodologicznego.",
        },
        {
          tytul: "Wyszukiwanie po znaczeniu",
          tresc:
            "Przydaje się tam, gdzie terminologia nie jest ustalona: znajduje orzeczenia opisujące to samo zagadnienie innymi słowami niż Twoje zapytanie.",
        },
        {
          tytul: "Linie orzecznicze",
          tresc:
            "Gotowy punkt wyjścia do analizy ewolucji wykładni — orzeczenia spięte w kierunki, z powiązaniami cytowań.",
        },
        {
          tytul: "Licencja uczelniana ustalana osobno",
          tresc:
            "Konto indywidualne to pakiet Pro; dla wydziałów i bibliotek ustalamy licencję zespołową z dostępem dla studentów i doktorantów. Dla badań wymagających przetwarzania wsadowego jest API.",
        },
      ]}
      zastosowania={[
        { pytanie: "jak zmieniała się wykładnia pojęcia rażącego naruszenia interesów konsumenta" },
        { pytanie: "kiedy Sąd Najwyższy dopuszcza zasądzenie zadośćuczynienia na rzecz osoby najbliższej" },
        { pytanie: "jak sądy rozumieją przesłankę winy w rozkładzie pożycia" },
        { pytanie: "jak orzecznictwo traktuje nadużycie prawa podmiotowego przy zarzucie przedawnienia" },
      ]}
    />
  );
}

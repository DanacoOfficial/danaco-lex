import type { Metadata } from "next";
import StronaDlaKogos from "@/components/layout/StronaDlaKogos";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Dla firm",
  description:
    "Sprawdź stan prawny zanim zapłacisz za godzinę doradztwa. Danaco LEX dla działów " +
    "prawnych, compliance i osób prowadzących działalność.",
  alternates: { canonical: "https://danaco-lex.pl/dla-firm" },
  openGraph: {
    title: "Dla firm",
    description: "Sprawdź stan prawny zanim zapłacisz za godzinę doradztwa. Danaco LEX dla działów " +
    "prawnych, compliance i osób prowadzących działalność.",
    url: "https://danaco-lex.pl/dla-firm",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <StronaDlaKogos
      nadtytul="Dla instytucji"
      tytul="Dla firm"
      wprowadzenie="Nie każde pytanie prawne wymaga od razu godziny doradztwa. Część z nich rozstrzyga przepis, którego wystarczy nie przeoczyć."
      aktualizacja={STAN_BAZY.data}
      problem={[
        "Pytanie pojawia się w środku pracy: czy możemy tak zapisać karę umowną, czy ten termin już minął, czy klient ma rację. Odpowiedź jest potrzebna teraz, a umówienie się z prawnikiem trwa.",
        "Wyszukiwarka internetowa zwraca poradniki sprzed nowelizacji i teksty pisane pod pozycjonowanie. Nie da się z nich odczytać, co obowiązuje dziś i skąd to wiadomo.",
      ]}
      korzysci={[
        {
          tytul: "Źródło zamiast poradnika",
          tresc:
            "Dostajesz brzmienie przepisu i orzeczenia z bazy, nie tekst napisany pod wyszukiwarkę. Przy każdym zdaniu widać, z czego wynika.",
        },
        {
          tytul: "Data odniesienia zawsze na ekranie",
          tresc:
            "Widzisz, względem jakiego dnia czytasz odpowiedź, i czy jednostka obowiązuje, czy jest archiwalna. Ta informacja nie chowa się za kliknięciem.",
        },
        {
          tytul: "Materiał do rozmowy z prawnikiem",
          tresc:
            "Wchodzisz na spotkanie z konkretnymi przepisami i sygnaturami zamiast z opisem problemu. Godzina doradztwa idzie wtedy na rozstrzygnięcie, nie na rozpoznanie.",
        },
        {
          tytul: "Jedno konto, jedna cena",
          tresc:
            "Pakiet Pro to 299 zł miesięcznie za bibliotekę bez ograniczeń i wyszukiwarkę z miesięcznym limitem pytań. Dla integracji z systemem wewnętrznym jest API, wyceniane osobno.",
        },
      ]}
      zastosowania={[
        { pytanie: "czy kara umowna może przewyższać wysokość szkody" },
        { pytanie: "jak długo przechowywać dokumentację pracowniczą po ustaniu zatrudnienia" },
        { pytanie: "kiedy można odstąpić od umowy zawartej na odległość z przedsiębiorcą" },
        { pytanie: "jakie są terminy przedawnienia roszczeń między przedsiębiorcami" },
      ]}
    />
  );
}

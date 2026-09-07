import type { Metadata } from "next";
import StronaDlaKogos from "@/components/layout/StronaDlaKogos";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Dla kancelarii",
  description:
    "Rozpoznanie zagadnienia w minutę zamiast w kwadrans. Danaco LEX dla adwokatów, " +
    "radców prawnych i aplikantów — z jawnym śladem wykonanych zapytań.",
  alternates: { canonical: "https://danaco-lex.pl/dla-kancelarii" },
  openGraph: {
    title: "Dla kancelarii",
    description: "Rozpoznanie zagadnienia w minutę zamiast w kwadrans. Danaco LEX dla adwokatów, " +
    "radców prawnych i aplikantów — z jawnym śladem wykonanych zapytań.",
    url: "https://danaco-lex.pl/dla-kancelarii",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <StronaDlaKogos
      nadtytul="Dla instytucji"
      tytul="Dla kancelarii"
      wprowadzenie="Pierwsze rozpoznanie zagadnienia zajmuje w klasycznej bazie kwadrans i wymaga wiedzy, od czego zacząć. Tutaj zajmuje minutę i nie wymaga jej wcale."
      aktualizacja={STAN_BAZY.data}
      problem={[
        "Rozpoznanie nowego zagadnienia zaczyna się od pytania, którego nie da się jeszcze dobrze zadać. Nie wiadomo, jakim terminem posłużył się ustawodawca ani jak sąd nazwał tę instytucję w uzasadnieniu. Zapytanie rozłazi się na kilkanaście prób.",
        "Delegowanie tego aplikantowi kosztuje godzinę jego czasu i drugie tyle na sprawdzenie, czy niczego nie pominął — bo nie widać, czego szukał.",
      ]}
      korzysci={[
        {
          tytul: "Zapytania układa system",
          tresc:
            "Opisujesz zagadnienie zdaniem, jakim opisałbyś je wspólnikowi. Wyszukiwarka dobiera frazy, wykonuje zwykle od czterech do siedmiu zapytań i przeformułowuje te, które nie trafiły.",
        },
        {
          tytul: "Widzisz, czego szukano",
          tresc:
            "Jawna lista wykonanych zapytań z liczbą trafień. To odpowiedź na pytanie, którego nie da się zadać aplikantowi po fakcie: czego NIE sprawdzono.",
        },
        {
          tytul: "Każde zdanie ma sygnaturę albo przepis",
          tresc:
            "Zdanie bez wskazania źródła nie trafia na ekran. Nie dostaniesz zgrabnego akapitu, pod którym nic nie stoi.",
        },
        {
          tytul: "Kontrola wierności cytatu",
          tresc:
            "Zanim powołasz tezę w piśmie, możesz sprawdzić, czy jest wierna treści orzeczenia. Ta sama czynność jest dostępna przez API.",
        },
        {
          tytul: "Linie orzecznicze, nie pojedyncze wyroki",
          tresc:
            "Baza spina orzeczenia rozstrzygające to samo zagadnienie w ten sam sposób. Linia jest w piśmie mocniejszym argumentem niż jeden wyrok.",
        },
      ]}
      zastosowania={[
        { pytanie: "jakie przyczyny wypowiedzenia umowy o pracę sąd uznaje za nieuzasadnione" },
        { pytanie: "kiedy sąd oddala powództwo z weksla in blanco wypełnionego niezgodnie z porozumieniem" },
        { pytanie: "jak liczy się termin na sprzeciw od nakazu zapłaty doręczonego przez awizo" },
        { pytanie: "kiedy klauzula waloryzacyjna w umowie pytania jest niedozwolona" },
      ]}
    />
  );
}

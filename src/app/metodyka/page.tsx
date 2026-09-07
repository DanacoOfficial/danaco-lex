import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Metodyka wyszukiwania",
  description:
    "Warstwa pełnotekstowa, warstwa znaczeniowa i scalanie rankingów. Jak Danaco LEX " +
    "znajduje orzeczenia, których nie da się znaleźć po słowie kluczowym.",
  alternates: { canonical: "https://danaco-lex.pl/metodyka" },
  openGraph: {
    title: "Metodyka wyszukiwania",
    description: "Warstwa pełnotekstowa, warstwa znaczeniowa i scalanie rankingów. Jak Danaco LEX " +
    "znajduje orzeczenia, których nie da się znaleźć po słowie kluczowym.",
    url: "https://danaco-lex.pl/metodyka",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumentacja"
      tytul="Metodyka wyszukiwania"
      wprowadzenie="Wyszukiwanie idzie dwiema drogami naraz — po słowach i po znaczeniu — a wyniki są scalane jednym rankingiem. Ten dokument opisuje, dlaczego tak, i co z tego wynika dla trafności."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "dwie-warstwy", nazwa: "Dwie warstwy wyszukiwania" },
        { id: "pelnotekst", nazwa: "Warstwa pełnotekstowa" },
        { id: "znaczeniowa", nazwa: "Warstwa znaczeniowa" },
        { id: "scalanie", nazwa: "Scalanie rankingów" },
        { id: "autotezy", nazwa: "Autotezy" },
        { id: "trafnosc", nazwa: "Trafność i jej granice" },
      ]}
    >
      <h2 id="dwie-warstwy">Dwie warstwy wyszukiwania</h2>
      <p>
        Pytanie zadane po polsku rzadko zawiera te słowa, których użył sąd w uzasadnieniu.
        Pytasz o „karę za spóźnioną dostawę", a orzeczenie mówi o „karze umownej za zwłokę
        w wykonaniu zobowiązania". Sama wyszukiwarka słów tego nie połączy.
      </p>
      <p>
        Dlatego każde zapytanie idzie równolegle dwiema drogami: dosłowną i znaczeniową.
        Wyniki obu są następnie scalane w jeden ranking.
      </p>

      <h2 id="pelnotekst">Warstwa pełnotekstowa</h2>
      <p>
        Indeks pełnotekstowy obejmuje orzeczenia, przepisy, komentarze, linie orzecznicze
        i autotezy. Obok indeksu słownego działa indeks trigramowy, który wybacza odmianę
        i drobne różnice zapisu.
      </p>
      <p>
        Ta warstwa jest niezastąpiona przy zapytaniu precyzyjnym: sygnatura, numer artykułu,
        nazwa instytucji prawnej, zwrot ustawowy. Zawodzi przy opisie potocznym.
      </p>

      <h2 id="znaczeniowa">Warstwa znaczeniowa</h2>
      <p>
        Treść orzeczeń jest pocięta na fragmenty i zamieniona na wektory. Zapytanie
        przechodzi tę samą zamianę, a system szuka fragmentów najbliższych znaczeniowo —
        niezależnie od użytych słów.
      </p>
      <p>
        Przy trzech milionach orzeczeń porównanie z każdym wektorem byłoby zbyt wolne, więc
        wyszukiwanie idzie przez przybliżony indeks sąsiedztwa. Indeks jest wczytywany do
        pamięci przy starcie usługi, nie przy pytaniu użytkownika — inaczej pierwsze
        wyszukanie po restarcie trwałoby ponad dwie minuty.
      </p>
      <p>
        Gdy warstwa wektorowa jest niedostępna, system schodzi na rezerwową metodę
        statystyczną. Stopniowa degradacja jest wpisana w konstrukcję: gorszy wynik jest
        lepszy niż brak wyniku, ale wynik gorszy nigdy nie jest podawany jako pewny.
      </p>

      <h2 id="scalanie">Scalanie rankingów</h2>
      <p>
        Obie listy trafiają do jednego rankingu metodą odwrotności rang. Pozycja wysoka na
        którejkolwiek liście wynosi rekord w górę, a rekord obecny na obu — najwyżej.
      </p>
      <p>
        Każde trafienie jest następnie rozwiązywane do rekordu bazy: fragment tekstu musi
        dać się przypisać do konkretnego orzeczenia albo artykułu. Trafienie,
        którego nie da się rozwiązać, jest odrzucane. To ta sama zasada, która na ekranie
        objawia się źródłem przy zdaniu.
      </p>

      <h2 id="autotezy">Autotezy</h2>
      <p>
        Znaczna część orzeczeń sądów powszechnych nie ma tezy redakcyjnej — jest tylko
        uzasadnienie. Dla orzeczeń Sądu Najwyższego, sądów apelacyjnych i okręgowych baza
        zawiera autotezy: tezy wyprowadzone maszynowo z uzasadnień.
      </p>
      <p>
        Autoteza jest oznaczona jako autoteza i nigdy nie jest podawana jako teza
        redakcyjna. Służy do znalezienia orzeczenia; do zacytowania służy uzasadnienie.
      </p>

      <h2 id="trafnosc">Trafność i jej granice</h2>
      <p>
        Wyszukiwarka dobiera zwykle od czterech do siedmiu zapytań na jedno pytanie
        użytkownika. Pierwsze nietrafione przeformułowuje i powtarza innym słownictwem.
        Nie oznacza to jednak, że przeszukała wszystko, co istotne.
      </p>
      <p>
        Traktuj wynik jak dobrze wykonane pierwsze rozpoznanie, nie jak wyczerpującą zapytanie.
        Lista wykonanych zapytań jest jawna właśnie po to, żebyś mógł ocenić, czego nie
        sprawdzono, i dopytać.
      </p>
      <p>
        O tym, jak aktualne są dane, mówi osobno{" "}
        <Link href="/aktualnosc">Aktualność danych</Link>.
      </p>
    </Dokument>
  );
}

/** Słownik pojęć potrzebnych, żeby zrozumieć wynik wyszukiwania. */
export type Haslo = { termin: string; opis: string; grupa: string; slug?: string };

export const SLOWNIK: Haslo[] = [
  {
    grupa: "Wynik wyszukiwania",
    termin: "Źródło przy zdaniu",
    slug: "kotwica",
    opis:
      "Oznaczenie artykułu albo sygnatury, z której wynika dane zdanie odpowiedzi. " +
      "Zdanie bez źródła nie jest w tym serwisie pokazywane.",
  },
  {
    grupa: "Wynik wyszukiwania",
    termin: "Lista sprawdzonych zapytań",
    slug: "slad-kwerendy",
    opis:
      "Jawna lista zapytań, które wyszukiwarka wykonała w Twoim imieniu, wraz z liczbą trafień. " +
      "Pozwala ocenić, czego nie sprawdzono.",
  },
  {
    grupa: "Wynik wyszukiwania",
    termin: "Data odniesienia",
    opis:
      "Dzień, względem którego należy czytać odpowiedź. Nie chowa się za interakcją, bo wzięcie " +
      "brzmienia archiwalnego za obowiązujące jest najpoważniejszym ryzykiem tego produktu.",
  },
  {
    grupa: "Wynik wyszukiwania",
    termin: "Pokrycie źródłami",
    opis: "Udział zdań odpowiedzi mających wskazane źródło oraz liczba pozycji materiału.",
  },
  {
    grupa: "Baza",
    termin: "Artykuł (jednostka redakcyjna)",
    slug: "jednostka-redakcyjna",
    opis:
      "Najmniejsza wyodrębniona część aktu prawnego: artykuł, paragraf, ustęp, punkt. " +
      "Do niej, a nie do aktu jako całości, przypięte są komentarze i orzecznictwo.",
  },
  {
    grupa: "Baza",
    termin: "Metryka aktu",
    opis:
      "Publikator, data wejścia w życie, wersja i status aktu. Pozwala w minutę sprawdzić " +
      "brzmienie w Dzienniku Ustaw.",
  },
  {
    grupa: "Baza",
    termin: "Autoteza",
    opis:
      "Teza wyprowadzona maszynowo z uzasadnienia orzeczenia, które własnej tezy redakcyjnej " +
      "nie ma. Służy do znalezienia orzeczenia; do cytowania służy uzasadnienie.",
  },
  {
    grupa: "Baza",
    termin: "Linia orzecznicza",
    opis:
      "Ustalony kierunek wykładni, spinający orzeczenia rozstrzygające to samo zagadnienie " +
      "w ten sam sposób. W piśmie zwykle mocniejszy argument niż pojedynczy wyrok.",
  },
  {
    grupa: "Baza",
    termin: "Prowenancja",
    opis: "Pochodzenie orzeczenia i możliwość jego zweryfikowania w źródle pierwotnym.",
  },
  {
    grupa: "Wyszukiwanie",
    termin: "Wyszukiwanie pełnotekstowe",
    opis:
      "Dopasowanie po słowach występujących w tekście. Niezastąpione przy sygnaturze albo " +
      "numerze artykułu, zawodne przy opisie potocznym.",
  },
  {
    grupa: "Wyszukiwanie",
    termin: "Wyszukiwanie znaczeniowe",
    opis:
      "Dopasowanie po znaczeniu, niezależnie od użytych słów. Znajduje orzeczenie mówiące " +
      "o \u201ekarze umownej za zwłokę\u201d, gdy pytasz o \u201ekarę za spóźnioną dostawę\u201d.",
  },
  {
    grupa: "Wyszukiwanie",
    termin: "Scalanie rankingów",
    opis:
      "Połączenie list z obu warstw w jeden ranking metodą odwrotności rang. Rekord obecny " +
      "na obu listach trafia najwyżej.",
  },
  {
    grupa: "Wyszukiwanie",
    termin: "Indeks przybliżonego sąsiedztwa",
    opis:
      "Struktura pozwalająca szukać znaczeniowo w milionach rekordów bez porównywania " +
      "z każdym z osobna. Wczytywana przy starcie usługi, nie przy pytaniu użytkownika.",
  },
  {
    grupa: "Stan prawny",
    termin: "Obowiązujący",
    opis: "Jednostka obowiązuje w dacie odniesienia.",
  },
  {
    grupa: "Stan prawny",
    termin: "Uchylony",
    opis: "Jednostka została uchylona; brzmienie ma znaczenie historyczne.",
  },
  {
    grupa: "Stan prawny",
    termin: "Przyszły",
    opis: "Brzmienie wejdzie w życie po dacie odniesienia.",
  },
  {
    grupa: "Stan prawny",
    termin: "Archiwalny",
    opis: "Brzmienie sprzed nowelizacji, zachowane do porównania.",
  },
];

export type Pozycja = { href: string; nazwa: string; opis?: string };
export type Grupa = { nazwa: string; href?: string; pozycje: Pozycja[] };

/**
 * Pasek górny: pięć pozycji, nie trzynaście. Pomiar na e-kancelaria.app z 04.09
 * pokazał, że pasek o trzynastu pozycjach wymaga 1650 px, a włącza się od 1024 px
 * — między tymi wartościami nagłówek jest obcięty i strona przewija się w bok.
 * Repozytorium i wyszukiwarka stoją osobno, bo to dwa osobne produkty.
 */
export const NAWIGACJA_GLOWNA: Grupa[] = [
  {
    nazwa: "Repozytorium",
    href: "/repozytorium",
    pozycje: [
      { href: "/przepisy", nazwa: "Przepisy", opis: "Akty prawne i pełne brzmienie jednostek" },
      { href: "/orzecznictwo", nazwa: "Orzecznictwo", opis: "SN, SA, SO, WSA, NSA, KIO, interpretacje" },
      { href: "/komentarze", nazwa: "Komentarze", opis: "Opracowania do jednostek redakcyjnych" },
      { href: "/o-bazie", nazwa: "Co jest w bazie", opis: "Zakres, liczby, źródła" },
      { href: "/aktualnosc", nazwa: "Aktualność danych", opis: "Kiedy co było pobrane" },
    ],
  },
  {
    nazwa: "Wyszukiwarka",
    href: "/wyszukiwarka",
    pozycje: [
      { href: "/szukaj", nazwa: "Szukaj w bazie", opis: "Napisz zwykłym zdaniem, czego potrzebujesz" },
      { href: "/jak-to-dziala", nazwa: "Zasada działania", opis: "Od pytania do materiału ze źródłem" },
      { href: "/przewodniki", nazwa: "Jak pytać, żeby znaleźć" },
      { href: "/metodyka", nazwa: "Metodyka wyszukiwania" },
      { href: "/granice", nazwa: "Granice systemu" },
    ],
  },
  {
    nazwa: "Zagadnienia",
    href: "/zagadnienia",
    pozycje: [
      { href: "/zagadnienia", nazwa: "Wszystkie zagadnienia", opis: "Punkty wejścia w tematy prawa" },
      { href: "/slownik", nazwa: "Słownik pojęć" },
      { href: "/klauzule", nazwa: "Klauzule niedozwolone" },
      { href: "/linie", nazwa: "Linie orzecznicze" },
    ],
  },
  {
    nazwa: "Dla instytucji",
    pozycje: [
      { href: "/dla-kancelarii", nazwa: "Dla kancelarii" },
      { href: "/dla-firm", nazwa: "Dla firm" },
      { href: "/dla-uczelni", nazwa: "Dla uczelni" },
      { href: "/dokumentacja/api", nazwa: "API dla instytucji" },
    ],
  },
  { nazwa: "Cennik", href: "/cennik", pozycje: [] },
];

export const STOPKA: { tytul: string; pozycje: Pozycja[] }[] = [
  {
    tytul: "Repozytorium",
    pozycje: [
      { href: "/repozytorium", nazwa: "Czym jest repozytorium" },
      { href: "/przepisy", nazwa: "Przepisy" },
      { href: "/orzecznictwo", nazwa: "Orzecznictwo" },
      { href: "/komentarze", nazwa: "Komentarze" },
      { href: "/o-bazie", nazwa: "Co jest w bazie" },
      { href: "/aktualnosc", nazwa: "Aktualność danych" },
    ],
  },
  {
    tytul: "Wyszukiwarka",
    pozycje: [
      { href: "/wyszukiwarka", nazwa: "Czym jest wyszukiwarka" },
      { href: "/szukaj", nazwa: "Szukaj w bazie" },
      { href: "/jak-to-dziala", nazwa: "Zasada działania" },
      { href: "/przewodniki", nazwa: "Jak pytać, żeby znaleźć" },
      { href: "/metodyka", nazwa: "Metodyka wyszukiwania" },
      { href: "/granice", nazwa: "Granice systemu" },
    ],
  },
  {
    tytul: "Zagadnienia",
    pozycje: [
      { href: "/zagadnienia", nazwa: "Wszystkie zagadnienia" },
      { href: "/slownik", nazwa: "Słownik pojęć" },
      { href: "/klauzule", nazwa: "Klauzule niedozwolone" },
      { href: "/linie", nazwa: "Linie orzecznicze" },
      { href: "/faq", nazwa: "Pytania i odpowiedzi" },
      { href: "/status", nazwa: "Stan usługi" },
    ],
  },
  {
    tytul: "Serwis",
    pozycje: [
      { href: "/cennik", nazwa: "Cennik" },
      { href: "/dla-kancelarii", nazwa: "Dla kancelarii" },
      { href: "/dla-firm", nazwa: "Dla firm" },
      { href: "/dla-uczelni", nazwa: "Dla uczelni" },
      { href: "/dokumentacja/api", nazwa: "API dla instytucji" },
      { href: "/kontakt", nazwa: "Kontakt" },
    ],
  },
  {
    tytul: "Dokumenty",
    pozycje: [
      { href: "/regulamin", nazwa: "Regulamin" },
      { href: "/polityka-prywatnosci", nazwa: "Polityka prywatności" },
      { href: "/polityka-cookies", nazwa: "Polityka cookies" },
      { href: "/licencja", nazwa: "Licencja i źródła" },
      { href: "/zastrzezenia", nazwa: "Zastrzeżenia prawne" },
      { href: "/dostepnosc", nazwa: "Deklaracja dostępności" },
      { href: "/mapa-strony", nazwa: "Mapa strony" },
    ],
  },
];

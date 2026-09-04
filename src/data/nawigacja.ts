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
      { href: "/repo", nazwa: "Wejdź do repozytorium", opis: "Akty, orzeczenia, komentarze, linie, klauzule — po zalogowaniu" },
      { href: "/repo/akty", nazwa: "Akty i przepisy", opis: "Pełne brzmienie jednostek z orzecznictwem do każdej" },
      { href: "/repo/orzeczenia", nazwa: "Orzecznictwo", opis: "SN, SA, SO, WSA, NSA, TK, KIO, interpretacje" },
      { href: "/repo/klauzule", nazwa: "Klauzule niedozwolone", opis: "Rejestr z sygnaturą SOKiK i branżą" },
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
      { href: "/klauzule", nazwa: "Klauzule niedozwolone", opis: "Rejestr UOKiK z wyszukiwarką" },
      { href: "/linie", nazwa: "Linie orzecznicze", opis: "Jak sądy zwykle rozstrzygają" },
      { href: "/przyklady", nazwa: "Przykładowe biegi", opis: "Prawdziwe wyniki z kotwicami" },
      { href: "/slownik", nazwa: "Słownik pojęć" },
    ],
  },
  {
    nazwa: "Dla instytucji",
    pozycje: [
      { href: "/dla-kancelarii", nazwa: "Dla kancelarii" },
      { href: "/dla-firm", nazwa: "Dla firm" },
      { href: "/dla-uczelni", nazwa: "Dla uczelni" },
      { href: "/dla-mediow", nazwa: "Dla mediów" },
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
      { href: "/repo", nazwa: "Wejdź do repozytorium" },
      { href: "/repo/akty", nazwa: "Akty i przepisy" },
      { href: "/repo/orzeczenia", nazwa: "Orzecznictwo" },
      { href: "/repo/komentarze", nazwa: "Komentarze" },
      { href: "/repo/linie", nazwa: "Linie orzecznicze" },
      { href: "/repo/klauzule", nazwa: "Klauzule niedozwolone" },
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
      { href: "/klauzule", nazwa: "Klauzule niedozwolone" },
      { href: "/linie", nazwa: "Linie orzecznicze" },
      { href: "/przyklady", nazwa: "Przykładowe biegi" },
      { href: "/porownanie", nazwa: "Danaco LEX a ręczne szukanie" },
      { href: "/slownik", nazwa: "Słownik pojęć" },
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
      { href: "/dla-mediow", nazwa: "Dla mediów" },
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

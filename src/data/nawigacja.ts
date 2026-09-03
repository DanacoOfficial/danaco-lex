export type Pozycja = { href: string; nazwa: string; opis?: string };

export const NAWIGACJA_GLOWNA: Pozycja[] = [
  { href: "/szukaj", nazwa: "Wyszukiwarka" },
  { href: "/przepisy", nazwa: "Przepisy" },
  { href: "/orzecznictwo", nazwa: "Orzecznictwo" },
  { href: "/zagadnienia", nazwa: "Zagadnienia" },
  { href: "/jak-to-dziala", nazwa: "Jak to działa" },
  { href: "/dokumentacja", nazwa: "Dokumentacja" },
];

export const STOPKA: { tytul: string; pozycje: Pozycja[] }[] = [
  {
    tytul: "Baza",
    pozycje: [
      { href: "/szukaj", nazwa: "Wyszukiwarka" },
      { href: "/przepisy", nazwa: "Przepisy" },
      { href: "/orzecznictwo", nazwa: "Orzecznictwo" },
      { href: "/komentarze", nazwa: "Komentarze" },
      { href: "/zagadnienia", nazwa: "Zagadnienia" },
      { href: "/o-bazie", nazwa: "Co jest w bazie" },
      { href: "/aktualnosc", nazwa: "Aktualność danych" },
    ],
  },
  {
    tytul: "Jak to działa",
    pozycje: [
      { href: "/jak-to-dziala", nazwa: "Zasada działania" },
      { href: "/przewodniki", nazwa: "Jak pytać, żeby znaleźć" },
      { href: "/slownik", nazwa: "Słownik pojęć" },
      { href: "/metodyka", nazwa: "Metodyka wyszukiwania" },
      { href: "/granice", nazwa: "Granice systemu" },
      { href: "/faq", nazwa: "Pytania i odpowiedzi" },
      { href: "/status", nazwa: "Stan usługi" },
    ],
  },
  {
    tytul: "Dla instytucji",
    pozycje: [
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

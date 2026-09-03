/**
 * Gałęzie prawa — punkty wejścia do przeglądania orzecznictwa.
 * Kodeksy mają własny, bogatszy zbiór w `kodeksy-strony.ts`.
 */
export const GALEZIE = [
  {
    nazwa: "Prawo cywilne",
    opis: "Umowy, odpowiedzialność odszkodowawcza, własność, spadki, przedawnienie.",
    pytania: [
      "kiedy sąd uznaje klauzulę umowną za niedozwoloną",
      "jak liczy się termin przedawnienia roszczenia o zapłatę",
      "czy zadatek przepada przy odstąpieniu od umowy",
    ],
  },
  {
    nazwa: "Prawo pracy",
    opis: "Wypowiedzenie, rozwiązanie bez wypowiedzenia, wynagrodzenie, mobbing.",
    pytania: [
      "jakie przyczyny wypowiedzenia sąd uznaje za nieuzasadnione",
      "kiedy rozwiązanie umowy bez wypowiedzenia jest wadliwe",
      "co musi wykazać pracownik dochodzący mobbingu",
    ],
  },
  {
    nazwa: "Prawo rodzinne",
    opis: "Rozwód, alimenty, władza rodzicielska, podział majątku.",
    pytania: [
      "jak sąd ustala wysokość alimentów na dziecko",
      "kiedy sąd orzeka rozwód z winy jednej ze stron",
      "jak dzieli się majątek wspólny po rozwodzie",
    ],
  },
  {
    nazwa: "Postępowanie cywilne",
    opis: "Pozew, sprzeciw, nakaz zapłaty, apelacja, egzekucja.",
    pytania: [
      "w jakim terminie wnosi się sprzeciw od nakazu zapłaty",
      "kiedy sąd odrzuca apelację z przyczyn formalnych",
      "jak zaskarżyć czynność komornika",
    ],
  },
  {
    nazwa: "Prawo karne",
    opis: "Przestępstwa przeciwko mieniu, zdrowiu i rodzinie, postępowanie karne.",
    pytania: [
      "kiedy oszustwo różni się od niewywiązania się z umowy",
      "jak sąd ocenia znęcanie się nad członkiem rodziny",
      "kiedy przedawnia się karalność przestępstwa",
    ],
  },
  {
    nazwa: "Prawo administracyjne",
    opis: "Decyzje organów, odwołania, skargi do sądu administracyjnego.",
    pytania: [
      "kiedy decyzja administracyjna jest nieważna",
      "jaki jest termin na skargę do sądu administracyjnego",
      "kiedy organ musi uzasadnić decyzję",
    ],
  },
] as const;

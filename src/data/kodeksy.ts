/** Kodeksy podstawowe — punkty wejścia do przeglądania przepisów. */
export const KODEKSY = [
  {
    skrot: "KC",
    nazwa: "Kodeks cywilny",
    opis: "Zobowiązania, własność, spadki, czynności prawne, przedawnienie.",
    przyklady: ["art. 118 KC", "art. 385(1) KC", "art. 415 KC"],
  },
  {
    skrot: "KPC",
    nazwa: "Kodeks postępowania cywilnego",
    opis: "Proces cywilny, postępowanie nakazowe i upominawcze, egzekucja.",
    przyklady: ["art. 187 KPC", "art. 339 KPC", "art. 840 KPC"],
  },
  {
    skrot: "KP",
    nazwa: "Kodeks pracy",
    opis: "Stosunek pracy, wypowiedzenie, wynagrodzenie, mobbing i dyskryminacja.",
    przyklady: ["art. 30 KP", "art. 52 KP", "art. 183a KP"],
  },
  {
    skrot: "KRO",
    nazwa: "Kodeks rodzinny i opiekuńczy",
    opis: "Małżeństwo, rozwód, alimenty, władza rodzicielska.",
    przyklady: ["art. 23 KRO", "art. 56 KRO", "art. 133 KRO"],
  },
  {
    skrot: "KK",
    nazwa: "Kodeks karny",
    opis: "Przestępstwa, kary, środki karne, przedawnienie karalności.",
    przyklady: ["art. 156 KK", "art. 207 KK", "art. 286 KK"],
  },
  {
    skrot: "KPA",
    nazwa: "Kodeks postępowania administracyjnego",
    opis: "Postępowanie przed organami, decyzje, odwołania, terminy.",
    przyklady: ["art. 7 KPA", "art. 10 KPA", "art. 104 KPA"],
  },
] as const;

/** Gałęzie orzecznictwa — punkty wejścia do przeglądania orzeczeń. */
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

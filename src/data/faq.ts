export type Pytanie = { p: string; o: string };

export const FAQ: { grupa: string; pytania: Pytanie[] }[] = [
  {
    grupa: "Podstawy",
    pytania: [
      {
        p: "Ile to kosztuje?",
        o: "Pierwsze 7 dni po potwierdzeniu adresu są bezpłatne i obejmują pełne repozytorium oraz wyszukiwarkę. Potem dostęp do obu wymaga pakietu Pro — 299 zł miesięcznie, bez umowy na czas określony. Strony tematyczne, słownik i dokumenty serwisu są otwarte dla każdego.",
      },
      {
        p: "Czy muszę zakładać konto?",
        o: "Tak, do repozytorium i wyszukiwarki. Konto to jeden adres poczty — bez hasła i bez karty; logowanie odbywa się jednorazowym linkiem z listu. Strony tematyczne czytasz bez konta.",
      },
      {
        p: "Czym to się różni od zwykłej wyszukiwarki prawa?",
        o: "Tym, że nie musisz umieć szukać. W klasycznej bazie sam układasz zapytanie i sam je poprawiasz, gdy nie trafi. Tutaj opisujesz zagadnienie zwykłym zdaniem, a system dobiera frazy, wykonuje kilka zapytań i przeformułowuje te nietrafione.",
      },
      {
        p: "Dlaczego wyszukiwanie trwa kilkadziesiąt sekund?",
        o: "Bo to czas realnej pracy, nie opóźnienie sieci. System wykonuje zwykle od czterech do siedmiu zapytań w bazie liczącej ponad trzy miliony orzeczeń, pobiera brzmienie przepisów i składa odpowiedź ze wskazaniem źródeł.",
      },
    ],
  },
  {
    grupa: "Wiarygodność",
    pytania: [
      {
        p: "Skąd wiem, że odpowiedź nie jest zmyślona?",
        o: "Każde zdanie odpowiedzi ma kotwicę do jednostki redakcyjnej albo sygnatury. Zdanie bez wskazania źródła jest odrzucane przez widok i nie trafia na ekran — serwis podaje wtedy, ile takich zdań pominął. Model nie ma prawa podać sygnatury spoza wyniku wyszukiwania.",
      },
      {
        p: "Czy mogę sprawdzić, czego wyszukiwarka szukała?",
        o: "Tak, i warto to robić. Pod każdą odpowiedzią jest rozwijana lista wykonanych zapytań: użyte narzędzie, dokładna fraza i liczba trafień. Stamtąd najszybciej zobaczysz, czego nie sprawdzono.",
      },
      {
        p: "Co znaczy pusty wynik?",
        o: "Że baza nic nie zwróciła na te zapytania. Pusty wynik jest poprawną odpowiedzią — brak trafienia nie dowodzi jednak, że orzeczenia nie ma. Może go nie być w tej bazie albo zapytanie mogło go nie objąć.",
      },
      {
        p: "Czy teza w wyniku to dosłowny cytat?",
        o: "Teza pochodzi z bazy, ale jej streszczenie w polu odpowiedzi jest sformułowaniem systemu. Przed powołaniem w piśmie otwórz orzeczenie i sprawdź uzasadnienie w oryginale.",
      },
    ],
  },
  {
    grupa: "Zakres i aktualność",
    pytania: [
      {
        p: "Czy baza jest kompletna?",
        o: "Nie i nie może być. Nie każde orzeczenie sądu powszechnego trafia do zbiorów publicznych. Orzecznictwo Sądu Najwyższego i sądów administracyjnych jest pokryte bardzo dobrze, orzecznictwo sądów rejonowych — wyrywkowo.",
      },
      {
        p: "Jak aktualne są dane?",
        o: "Materiał jest pobierany cyklicznie i wciągany do bazy od razu, bez pośredniej poczekalni. Pozostaje opóźnienie po stronie źródeł: publikacja orzeczenia w zbiorze publicznym potrafi trwać tygodnie od jego wydania.",
      },
      {
        p: "Czy przepis w wyniku na pewno obowiązuje?",
        o: "Przy każdej jednostce widzisz stan: obowiązujący, uchylony, przyszły albo archiwalny, oraz datę odniesienia. Przed powołaniem przepisu w piśmie procesowym sprawdź jego brzmienie w publikatorze urzędowym.",
      },
      {
        p: "Czy baza obejmuje prawo unijne?",
        o: "Nie w zakresie systematycznym. Baza obejmuje polskie źródła prawa; prawo unijne pojawia się o tyle, o ile powołują je polskie orzeczenia.",
      },
    ],
  },
  {
    grupa: "Zastosowanie",
    pytania: [
      {
        p: "Czy to jest porada prawna?",
        o: "Nie. Serwis podaje materiał źródłowy i wskazuje, co z niego wynika dla zadanego pytania. Nie ocenia sprawy, nie przewiduje rozstrzygnięcia i nie zastępuje adwokata ani radcy prawnego.",
      },
      {
        p: "Czy mogę użyć wyniku w piśmie procesowym?",
        o: "Możesz użyć znalezionych źródeł, po sprawdzeniu ich w oryginale. Nie kopiuj streszczenia z pola odpowiedzi jako cytatu — to sformułowanie systemu, nie tekst orzeczenia.",
      },
      {
        p: "Czy moje zapytania są zapisywane?",
        o: "Treść zapytania jest przekazywana do silnika wyłącznie po to, żeby je wykonać, i nie jest wiązana z Tobą. Szczegóły w polityce prywatności.",
      },
      {
        p: "Znalazłem błąd w treści. Co zrobić?",
        o: "Napisz na support@danaco-core.pl, podając zapytanie i to, co się nie zgadza. Dane wejściowe poprawiamy u źródła, a nie obchodzimy ich w interfejsie.",
      },
    ],
  },
];

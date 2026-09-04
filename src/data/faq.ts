export type Pytanie = { p: string; o: string };

export const FAQ: { grupa: string; pytania: Pytanie[] }[] = [
  {
    grupa: "Podstawy",
    pytania: [
      {
        p: "Ile to kosztuje?",
        o: "Pierwsze 7 dni po potwierdzeniu adresu e-mail są bezpłatne i obejmują całą bibliotekę oraz wyszukiwarkę. Potem dostęp do obu wymaga pakietu Pro — 299 zł miesięcznie, bez umowy na czas określony. Strony tematyczne, słownik i dokumenty serwisu są otwarte dla każdego.",
      },
      {
        p: "Czy muszę zakładać konto?",
        o: "Tak, do biblioteki i wyszukiwarki. Konto to tylko adres e-mail — bez hasła i bez karty; logujesz się jednorazowym linkiem z wiadomości. Strony tematyczne czytasz bez konta.",
      },
      {
        p: "Czym to się różni od zwykłej wyszukiwarki prawa?",
        o: "Tym, że nie musisz umieć szukać. W klasycznej bazie sam układasz zapytanie i sam je poprawiasz, gdy nie trafi. Tutaj opisujesz sprawę zwykłym zdaniem, a wyszukiwarka sama układa kilka zapytań i poprawia te, które nie trafiły.",
      },
      {
        p: "Dlaczego wyszukiwanie trwa kilkadziesiąt sekund?",
        o: "Bo w tym czasie naprawdę trwa szukanie. Wyszukiwarka zadaje bazie kilka zapytań, przegląda ponad trzy miliony orzeczeń, pobiera pełne brzmienie przepisów i składa odpowiedź ze wskazaniem źródeł.",
      },
    ],
  },
  {
    grupa: "Wiarygodność",
    pytania: [
      {
        p: "Skąd wiem, że odpowiedź nie jest zmyślona?",
        o: "Każde zdanie odpowiedzi wskazuje konkretny artykuł albo sygnaturę wyroku. Zdanie bez źródła nie trafia na ekran — serwis podaje wtedy, ile takich zdań pominął. Wyszukiwarka może powołać tylko wyroki, które naprawdę znalazła; nie może podać sygnatury spoza wyniku wyszukiwania.",
      },
      {
        p: "Czy mogę sprawdzić, czego wyszukiwarka szukała?",
        o: "Tak, i warto to robić. Pod każdą odpowiedzią jest lista wykonanych zapytań: gdzie szukano, jakie hasło padło i ile dało trafień. Stamtąd najszybciej zobaczysz, czego nie sprawdzono.",
      },
      {
        p: "Co znaczy pusty wynik?",
        o: "Że baza nic nie znalazła na te zapytania. To uczciwa odpowiedź — brak trafienia nie znaczy jednak, że takiego wyroku nie ma. Może go nie być w tej bazie albo zapytanie mogło go nie objąć.",
      },
      {
        p: "Czy teza w wyniku to dosłowny cytat?",
        o: "Teza pochodzi z bazy, ale zdanie w odpowiedzi jest jej streszczeniem. Zanim powołasz wyrok w piśmie, otwórz go i sprawdź uzasadnienie w oryginale.",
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
        o: "Nowe orzeczenia i zmiany przepisów trafiają do bazy od razu po pobraniu. Opóźnienie bierze się ze źródeł: sądy publikują wyroki w swoich zbiorach nieraz tygodnie po ich wydaniu.",
      },
      {
        p: "Czy przepis w wyniku na pewno obowiązuje?",
        o: "Przy każdym przepisie widzisz, czy obowiązuje, został uchylony, dopiero wejdzie w życie albo jest archiwalny, oraz datę, na którą to sprawdzono. Przed powołaniem przepisu w piśmie sprawdź jego brzmienie w Dzienniku Ustaw.",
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
        o: "Nie. Serwis pokazuje, co mówią przepisy i sądy, i wskazuje, co z tego wynika dla Twojego pytania. Nie ocenia sprawy, nie przewiduje wyroku i nie zastępuje adwokata ani radcy prawnego.",
      },
      {
        p: "Czy mogę użyć wyniku w piśmie procesowym?",
        o: "Możesz powołać znalezione przepisy i wyroki, po sprawdzeniu ich w oryginale. Nie kopiuj zdań z odpowiedzi jako cytatu — to streszczenie, nie tekst orzeczenia.",
      },
      {
        p: "Czy moje zapytania są zapisywane?",
        o: "Historię pytań widzisz w swoim panelu i możesz do niej wracać. Poza tym treść pytania służy wyłącznie do wykonania wyszukiwania. Szczegóły w polityce prywatności.",
      },
      {
        p: "Znalazłem błąd w treści. Co zrobić?",
        o: "Napisz przez formularz kontaktowy, podając pytanie i to, co się nie zgadza. Błędy poprawiamy w bazie, u źródła.",
      },
    ],
  },
];

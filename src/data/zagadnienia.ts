/**
 * Strony zagadnień — punkt wejścia dla kogoś, kto zna swój problem, ale nie
 * zna jego nazwy prawnej. Każda prowadzi do wyszukiwarki z gotowym pytaniem;
 * treść opisowa nie zastępuje wyniku z bazy i niczego o prawie nie przesądza.
 */
export type Zagadnienie = {
  slug: string;
  tytul: string;
  galaz: string;
  skrot: string;
  wstep: string;
  odCzegoZaczac: string[];
  naCoUwazac: string[];
  pytania: string[];
  powiazane: string[];
};

export const ZAGADNIENIA: Zagadnienie[] = [
  {
    slug: "przedawnienie-roszczen",
    tytul: "Przedawnienie roszczeń",
    galaz: "Prawo cywilne",
    skrot: "Po jakim czasie druga strona może skutecznie odmówić zapłaty.",
    wstep:
      "Przedawnienie nie umarza roszczenia — pozbawia je ochrony sądowej, jeżeli dłużnik " +
      "podniesie zarzut. Dlatego w sporze liczy się nie tylko to, czy termin upłynął, ale " +
      "i to, czy ktokolwiek się na to powołał.",
    odCzegoZaczac: [
      "Ustal rodzaj roszczenia — od tego zależy długość terminu.",
      "Ustal dzień wymagalności; od niego, a nie od dnia zdarzenia, biegnie termin.",
      "Sprawdź, czy nie doszło do przerwania albo zawieszenia biegu.",
    ],
    naCoUwazac: [
      "Termin dla roszczeń związanych z działalnością gospodarczą jest krótszy niż podstawowy.",
      "Koniec terminu przypada zwykle na ostatni dzień roku kalendarzowego.",
      "Wobec konsumenta sąd uwzględnia przedawnienie z urzędu — inaczej niż w obrocie profesjonalnym.",
    ],
    pytania: [
      "jak długo przedawnia się roszczenie o zapłatę z faktury między przedsiębiorcami",
      "jakie zdarzenia przerywają bieg przedawnienia",
      "czy sąd uwzględnia przedawnienie z urzędu wobec konsumenta",
      "czy zarzut przedawnienia może być nadużyciem prawa podmiotowego",
    ],
    powiazane: ["nakaz-zaplaty", "klauzule-niedozwolone"],
  },
  {
    slug: "nakaz-zaplaty",
    tytul: "Nakaz zapłaty i sprzeciw",
    galaz: "Postępowanie cywilne",
    skrot: "Przyszedł nakaz z sądu — co teraz i ile masz czasu.",
    wstep:
      "Nakaz zapłaty jest wydawany bez rozprawy, na podstawie samego pozwu. Staje się " +
      "prawomocny, jeżeli w terminie nie wniesiono sprzeciwu albo zarzutów — i wtedy " +
      "obrona co do meritum jest już bardzo utrudniona.",
    odCzegoZaczac: [
      "Sprawdź datę doręczenia — od niej biegnie termin, a nie od daty na nakazie.",
      "Ustal tryb: upominawczy, nakazowy czy elektroniczny; środek zaskarżenia jest inny.",
      "Zachowaj kopertę z awizem — data doręczenia bywa sporna.",
    ],
    naCoUwazac: [
      "Termin liczy się w tygodniach od doręczenia i jest nieprzywracalny bez wniosku.",
      "Sprzeciw wniesiony po terminie sąd odrzuci bez badania sprawy.",
      "Doręczenie przez awizo jest skuteczne także wtedy, gdy przesyłki nie odebrano.",
    ],
    pytania: [
      "w jakim terminie wnosi się sprzeciw od nakazu zapłaty",
      "kiedy doręczenie przez awizo jest skuteczne",
      "co musi zawierać sprzeciw od nakazu zapłaty",
      "kiedy sąd nie może wydać nakazu w postępowaniu upominawczym",
    ],
    powiazane: ["przedawnienie-roszczen", "egzekucja-komornicza"],
  },
  {
    slug: "klauzule-niedozwolone",
    tytul: "Klauzule niedozwolone w umowie",
    galaz: "Prawo cywilne",
    skrot: "Kiedy postanowienie umowy z konsumentem po prostu nie wiąże.",
    wstep:
      "Postanowienie nieuzgodnione indywidualnie, które kształtuje prawa konsumenta " +
      "sprzecznie z dobrymi obyczajami i rażąco narusza jego interesy, nie wiąże go. " +
      "Umowa w pozostałej części wiąże strony nadal — o ile da się ją wykonać.",
    odCzegoZaczac: [
      "Ustal, czy postanowienie było indywidualnie uzgodnione — wzorzec przemawia przeciw temu.",
      "Sprawdź, czy dotyczy głównego świadczenia i czy jest sformułowane jednoznacznie.",
      "Poszukaj orzecznictwa do tego samego typu klauzuli.",
    ],
    naCoUwazac: [
      "Ocena jest dokonywana według stanu z chwili zawarcia umowy.",
      "Niejednoznaczne postanowienie wzorca tłumaczy się na korzyść konsumenta.",
      "Skutek dla całej umowy zależy od tego, czy bez klauzuli da się ją wykonać.",
    ],
    pytania: [
      "kiedy sąd uznaje klauzulę w umowie kredytu za niedozwoloną",
      "co oznacza, że postanowienie nie było indywidualnie uzgodnione",
      "jakie są skutki uznania klauzuli za abuzywną dla całej umowy",
      "czy klauzulę abuzywną można zastąpić przepisem dyspozytywnym",
    ],
    powiazane: ["przedawnienie-roszczen", "odpowiedzialnosc-odszkodowawcza"],
  },
  {
    slug: "wypowiedzenie-umowy-o-prace",
    tytul: "Wypowiedzenie umowy o pracę",
    galaz: "Prawo pracy",
    skrot: "Kiedy wypowiedzenie jest wadliwe i co wtedy przysługuje.",
    wstep:
      "Wypowiedzenie umowy zawartej na czas nieokreślony wymaga wskazania przyczyny. " +
      "Przyczyna musi być prawdziwa i konkretna — ogólnikowe sformułowanie jest wadą " +
      "samo w sobie, niezależnie od tego, czy powód faktycznie istniał.",
    odCzegoZaczac: [
      "Sprawdź, czy w oświadczeniu wskazano przyczynę i czy jest konkretna.",
      "Ustal datę doręczenia oświadczenia — od niej biegnie termin na odwołanie.",
      "Sprawdź, czy pracownik nie był objęty ochroną szczególną.",
    ],
    naCoUwazac: [
      "Termin na odwołanie do sądu pracy jest krótki i liczony od doręczenia.",
      "Pracodawca nie może w procesie powołać przyczyny, której nie wskazał w wypowiedzeniu.",
      "Wadliwość formalna wystarcza do uwzględnienia roszczenia — nie trzeba wykazywać, że powód był nieprawdziwy.",
    ],
    pytania: [
      "jakie przyczyny wypowiedzenia sąd uznaje za nieuzasadnione",
      "w jakim terminie odwołać się od wypowiedzenia do sądu pracy",
      "czy pracodawca może powołać w procesie inną przyczynę niż w wypowiedzeniu",
      "kiedy sąd zasądza odszkodowanie zamiast przywrócenia do pracy",
    ],
    powiazane: ["mobbing-i-dyskryminacja", "rozwiazanie-bez-wypowiedzenia"],
  },
  {
    slug: "rozwiazanie-bez-wypowiedzenia",
    tytul: "Rozwiązanie umowy bez wypowiedzenia",
    galaz: "Prawo pracy",
    skrot: "Zwolnienie dyscyplinarne — przesłanki i termin, którego pracodawca nie może przekroczyć.",
    wstep:
      "Rozwiązanie umowy bez wypowiedzenia z winy pracownika jest środkiem wyjątkowym. " +
      "Wymaga ciężkiego naruszenia podstawowych obowiązków i musi nastąpić w terminie " +
      "miesiąca od uzyskania przez pracodawcę wiadomości o okoliczności uzasadniającej.",
    odCzegoZaczac: [
      "Ustal dokładną datę, w której pracodawca dowiedział się o zdarzeniu.",
      "Oceń, czy naruszenie było ciężkie — samo naruszenie nie wystarcza.",
      "Sprawdź, czy zachowano formę pisemną i wskazano przyczynę.",
    ],
    naCoUwazac: [
      "Termin miesięczny jest liczony od wiadomości, nie od samego zdarzenia.",
      "Ciężar wykazania winy pracownika spoczywa na pracodawcy.",
      "Przekroczenie terminu czyni rozwiązanie wadliwym niezależnie od zasadności przyczyny.",
    ],
    pytania: [
      "kiedy rozwiązanie umowy bez wypowiedzenia jest wadliwe",
      "od kiedy liczy się miesięczny termin na zwolnienie dyscyplinarne",
      "co sąd uznaje za ciężkie naruszenie podstawowych obowiązków pracowniczych",
      "jakie roszczenia przysługują przy wadliwym rozwiązaniu bez wypowiedzenia",
    ],
    powiazane: ["wypowiedzenie-umowy-o-prace", "mobbing-i-dyskryminacja"],
  },
  {
    slug: "mobbing-i-dyskryminacja",
    tytul: "Mobbing i dyskryminacja w pracy",
    galaz: "Prawo pracy",
    skrot: "Co trzeba wykazać i na kim spoczywa ciężar dowodu.",
    wstep:
      "Mobbing i dyskryminacja to dwie różne instytucje o różnych przesłankach i różnym " +
      "rozkładzie ciężaru dowodu. Pomylenie ich jest najczęstszą przyczyną oddalenia " +
      "powództwa w tego typu sprawach.",
    odCzegoZaczac: [
      "Ustal, czy chodzi o nierówne traktowanie ze względu na cechę chronioną, czy o uporczywe nękanie.",
      "Zbierz dowody na uporczywość i długotrwałość — pojedyncze zdarzenie zwykle nie wystarcza.",
      "Ustal skutek: rozstrój zdrowia albo rozwiązanie umowy przez pracownika.",
    ],
    naCoUwazac: [
      "Przy dyskryminacji ciężar dowodu przesuwa się na pracodawcę po uprawdopodobnieniu przez pracownika.",
      "Przy mobbingu to pracownik wykazuje wszystkie przesłanki.",
      "Ocena ma charakter obiektywny — nie decyduje samo odczucie pracownika.",
    ],
    pytania: [
      "co musi wykazać pracownik dochodzący mobbingu",
      "jak rozkłada się ciężar dowodu w sprawie o dyskryminację",
      "czym mobbing różni się od nierównego traktowania",
      "jakie roszczenia przysługują pracownikowi za mobbing",
    ],
    powiazane: ["wypowiedzenie-umowy-o-prace", "rozwiazanie-bez-wypowiedzenia"],
  },
  {
    slug: "alimenty",
    tytul: "Alimenty",
    galaz: "Prawo rodzinne",
    skrot: "Jak sąd ustala wysokość i kiedy można ją zmienić.",
    wstep:
      "Wysokość alimentów wyznaczają dwie wielkości: usprawiedliwione potrzeby uprawnionego " +
      "oraz zarobkowe i majątkowe możliwości zobowiązanego. Możliwości ocenia się według " +
      "tego, ile zobowiązany zarabiać może, a nie ile faktycznie zarabia.",
    odCzegoZaczac: [
      "Zestaw usprawiedliwione potrzeby uprawnionego w ujęciu miesięcznym.",
      "Ustal rzeczywiste i potencjalne możliwości zobowiązanego.",
      "Sprawdź, czy od poprzedniego orzeczenia zmieniły się stosunki.",
    ],
    naCoUwazac: [
      "Celowe obniżenie dochodów przez zobowiązanego nie zmniejsza jego możliwości w ocenie sądu.",
      "Osobiste starania o wychowanie dziecka mogą stanowić część wykonania obowiązku.",
      "Roszczenia alimentacyjne przedawniają się w krótszym terminie niż podstawowy.",
    ],
    pytania: [
      "jak sąd ustala wysokość alimentów na dziecko",
      "kiedy można żądać podwyższenia alimentów",
      "jakie są terminy przedawnienia roszczeń alimentacyjnych",
      "czy alimenty należą się dziecku pełnoletniemu, które się uczy",
    ],
    powiazane: ["rozwod", "wladza-rodzicielska"],
  },
  {
    slug: "rozwod",
    tytul: "Rozwód",
    galaz: "Prawo rodzinne",
    skrot: "Przesłanki, wina i to, co sąd rozstrzyga przy okazji.",
    wstep:
      "Sąd orzeka rozwód, gdy nastąpił zupełny i trwały rozkład pożycia. Nawet wtedy " +
      "rozwód jest niedopuszczalny, jeżeli ucierpiałoby na tym dobro wspólnych małoletnich " +
      "dzieci albo gdyby był sprzeczny z zasadami współżycia społecznego.",
    odCzegoZaczac: [
      "Ustal, czy rozkład pożycia jest zupełny i trwały — wymagane są obie cechy.",
      "Zdecyduj, czy żądasz orzeczenia o winie; to zmienia przebieg i długość procesu.",
      "Przygotuj stanowisko co do władzy rodzicielskiej, kontaktów i alimentów.",
    ],
    naCoUwazac: [
      "Orzeczenie o winie ma skutki alimentacyjne między małżonkami.",
      "Zgodny wniosek o zaniechanie orzekania o winie zwykle znacząco skraca postępowanie.",
      "Podział majątku wspólnego sąd przeprowadza w wyroku rozwodowym tylko wyjątkowo.",
    ],
    pytania: [
      "kiedy sąd orzeka rozwód z winy jednej ze stron",
      "kiedy sąd może oddalić powództwo o rozwód mimo rozkładu pożycia",
      "jakie skutki ma orzeczenie o winie dla alimentów między małżonkami",
      "jak dzieli się majątek wspólny po rozwodzie",
    ],
    powiazane: ["alimenty", "wladza-rodzicielska"],
  },
  {
    slug: "wladza-rodzicielska",
    tytul: "Władza rodzicielska i kontakty",
    galaz: "Prawo rodzinne",
    skrot: "Czym różni się władza rodzicielska od kontaktów i co sąd bierze pod uwagę.",
    wstep:
      "Władza rodzicielska i kontakty z dzieckiem to dwie odrębne instytucje. Ograniczenie " +
      "albo pozbawienie władzy nie znosi samo przez się prawa do kontaktów, a zakaz kontaktów " +
      "wymaga osobnego rozstrzygnięcia.",
    odCzegoZaczac: [
      "Rozdziel żądania: władza rodzicielska osobno, kontakty osobno.",
      "Zbierz materiał o dotychczasowym sposobie sprawowania pieczy.",
      "Uwzględnij zdanie dziecka, jeżeli jego rozwój na to pozwala.",
    ],
    naCoUwazac: [
      "Kryterium nadrzędnym jest dobro dziecka, nie interes żadnego z rodziców.",
      "Utrudnianie kontaktów ma własne skutki procesowe i egzekucyjne.",
      "Orzeczenie o kontaktach musi być na tyle konkretne, by dało się je wyegzekwować.",
    ],
    pytania: [
      "kiedy sąd ogranicza władzę rodzicielską jednemu z rodziców",
      "jak sąd ustala kontakty z dzieckiem po rozwodzie",
      "co grozi za utrudnianie kontaktów z dzieckiem",
      "czy sąd bierze pod uwagę zdanie dziecka przy ustalaniu miejsca pobytu",
    ],
    powiazane: ["rozwod", "alimenty"],
  },
  {
    slug: "egzekucja-komornicza",
    tytul: "Egzekucja komornicza",
    galaz: "Postępowanie cywilne",
    skrot: "Jak bronić się przed egzekucją prowadzoną bezpodstawnie lub nadmiernie.",
    wstep:
      "Egzekucja opiera się na tytule wykonawczym. Obrona idzie dwiema drogami: skargą " +
      "na czynność komornika, gdy błąd leży w sposobie prowadzenia egzekucji, albo " +
      "powództwem przeciwegzekucyjnym, gdy podważasz sam obowiązek.",
    odCzegoZaczac: [
      "Ustal, co jest tytułem wykonawczym i czy został prawidłowo doręczony.",
      "Rozstrzygnij, czy kwestionujesz sposób egzekucji, czy sam obowiązek.",
      "Sprawdź terminy — skarga na czynność komornika ma termin krótki.",
    ],
    naCoUwazac: [
      "Zarzutu przedawnienia nie podnosi się u komornika, lecz w powództwie przeciwegzekucyjnym.",
      "Część składników majątku jest wyłączona spod egzekucji z mocy prawa.",
      "Wniosek o zawieszenie egzekucji nie wstrzymuje jej sam przez się.",
    ],
    pytania: [
      "jak zaskarżyć czynność komornika",
      "kiedy przysługuje powództwo przeciwegzekucyjne",
      "co jest wyłączone spod egzekucji komorniczej",
      "jak podnieść zarzut przedawnienia na etapie egzekucji",
    ],
    powiazane: ["nakaz-zaplaty", "przedawnienie-roszczen"],
  },
  {
    slug: "odpowiedzialnosc-odszkodowawcza",
    tytul: "Odszkodowanie i zadośćuczynienie",
    galaz: "Prawo cywilne",
    skrot: "Co trzeba wykazać, żeby sąd zasądził odszkodowanie.",
    wstep:
      "Odpowiedzialność odszkodowawcza wymaga wykazania trzech elementów: zdarzenia, " +
      "szkody i związku przyczynowego między nimi. Przy odpowiedzialności deliktowej " +
      "dochodzi wina, przy kontraktowej — nienależyte wykonanie zobowiązania.",
    odCzegoZaczac: [
      "Rozstrzygnij podstawę: czyn niedozwolony czy niewykonanie umowy.",
      "Wykaż szkodę co do wysokości — samo wskazanie kwoty nie wystarcza.",
      "Wykaż związek przyczynowy; jest to element najczęściej kwestionowany.",
    ],
    naCoUwazac: [
      "Zadośćuczynienie za krzywdę przysługuje tylko w wypadkach wskazanych w ustawie.",
      "Przyczynienie się poszkodowanego zmniejsza odszkodowanie.",
      "Terminy przedawnienia roszczeń z czynów niedozwolonych liczy się inaczej niż kontraktowych.",
    ],
    pytania: [
      "co trzeba wykazać, żeby sąd zasądził odszkodowanie",
      "kiedy przysługuje zadośćuczynienie za krzywdę",
      "jak sąd ocenia przyczynienie się poszkodowanego",
      "jak liczy się przedawnienie roszczeń z czynu niedozwolonego",
    ],
    powiazane: ["klauzule-niedozwolone", "przedawnienie-roszczen"],
  },
  {
    slug: "spadek-i-zachowek",
    tytul: "Spadek i zachowek",
    galaz: "Prawo cywilne",
    skrot: "Dziedziczenie, odrzucenie spadku i roszczenie o zachowek.",
    wstep:
      "Spadkobierca nabywa spadek z chwilą jego otwarcia, ale ma czas na oświadczenie " +
      "o przyjęciu albo odrzuceniu. Brak oświadczenia w terminie ma własny skutek prawny — " +
      "i to on najczęściej zaskakuje strony.",
    odCzegoZaczac: [
      "Ustal krąg spadkobierców ustawowych i sprawdź, czy jest testament.",
      "Sprawdź termin na oświadczenie o przyjęciu albo odrzuceniu spadku.",
      "Ustal skład i wartość spadku, w tym długi spadkowe.",
    ],
    naCoUwazac: [
      "Termin na odrzucenie spadku liczy się od dowiedzenia się o tytule powołania.",
      "Odrzucenie spadku przez rodzica otwiera dziedziczenie dla jego dzieci.",
      "Roszczenie o zachowek przedawnia się w terminie liczonym od ogłoszenia testamentu.",
    ],
    pytania: [
      "w jakim terminie można odrzucić spadek",
      "komu przysługuje zachowek i w jakiej wysokości",
      "jak odpowiada się za długi spadkowe po przyjęciu spadku",
      "kiedy sąd uznaje testament za nieważny",
    ],
    powiazane: ["przedawnienie-roszczen", "odpowiedzialnosc-odszkodowawcza"],
  },
];

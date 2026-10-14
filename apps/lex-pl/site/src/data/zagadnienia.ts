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
  {
    slug: "umowa-najmu-mieszkania",
    tytul: "Najem mieszkania",
    galaz: "Prawo mieszkaniowe",
    skrot: "Wypowiedzenie, podwyżka czynszu, kaucja i eksmisja — co wolno wynajmującemu, a co najemcy.",
    wstep:
      "Najem lokalu mieszkalnego rządzi się dwoma zbiorami przepisów naraz: Kodeksem cywilnym " +
      "i ustawą o ochronie praw lokatorów. Ta druga ogranicza swobodę wynajmującego dużo " +
      "mocniej, niż wynika z samej umowy.",
    odCzegoZaczac: [
      "Ustal rodzaj najmu: zwykły, okazjonalny czy instytucjonalny — od tego zależy tryb wypowiedzenia.",
      "Sprawdź, czy umowa jest na czas oznaczony i czy przewiduje przyczyny wypowiedzenia.",
      "Policz terminy: wypowiedzenie, podwyżka czynszu i zwrot kaucji mają ustawowe minimum.",
    ],
    naCoUwazac: [
      "Wypowiedzenie najmu mieszkania wymaga formy pisemnej i wskazania przyczyny z ustawy.",
      "Podwyżka czynszu ponad określony próg może być zakwestionowana przed sądem.",
      "Samodzielne usunięcie lokatora bez wyroku eksmisyjnego jest bezprawne niezależnie od zaległości.",
    ],
    pytania: [
      "kiedy wynajmujący może wypowiedzieć umowę najmu mieszkania na czas nieoznaczony",
      "w jakim terminie trzeba zwrócić kaucję po zakończeniu najmu",
      "czym różni się najem okazjonalny od zwykłego najmu",
      "kiedy sąd przyznaje prawo do lokalu socjalnego przy eksmisji",
    ],
    powiazane: ["klauzule-niedozwolone", "egzekucja-komornicza"],
  },
  {
    slug: "reklamacja-i-rekojmia",
    tytul: "Reklamacja i rękojmia",
    galaz: "Prawo konsumenckie",
    skrot: "Wadliwy towar, odmowa naprawy, zwrot pieniędzy — uprawnienia kupującego i obowiązki sprzedawcy.",
    wstep:
      "Konsument reklamuje towar u sprzedawcy na podstawie ustawy o prawach konsumenta, " +
      "przedsiębiorca — z rękojmi w Kodeksie cywilnym. Gwarancja producenta jest trzecią, " +
      "osobną ścieżką i nie wyłącza pozostałych.",
    odCzegoZaczac: [
      "Ustal, kto kupował: konsument, przedsiębiorca na prawach konsumenta czy przedsiębiorca.",
      "Sprawdź datę wydania towaru — od niej liczy się okres odpowiedzialności sprzedawcy.",
      "Wybierz żądanie: naprawa, wymiana, obniżenie ceny albo odstąpienie od umowy.",
    ],
    naCoUwazac: [
      "Brak odpowiedzi sprzedawcy na reklamację w ustawowym terminie oznacza jej uznanie.",
      "Odstąpienie od umowy nie przysługuje, gdy wada jest nieistotna.",
      "Domniemanie istnienia wady w chwili wydania działa na korzyść konsumenta tylko przez określony czas.",
    ],
    pytania: [
      "ile czasu ma sprzedawca na rozpatrzenie reklamacji konsumenta",
      "kiedy konsument może odstąpić od umowy z powodu wady towaru",
      "czy przedsiębiorca może reklamować towar z rękojmi",
      "czy gwarancja wyłącza uprawnienia z rękojmi",
    ],
    powiazane: ["klauzule-niedozwolone", "odstapienie-od-umowy-zawartej-na-odleglosc"],
  },
  {
    slug: "odstapienie-od-umowy-zawartej-na-odleglosc",
    tytul: "Odstąpienie od umowy zawartej na odległość",
    galaz: "Prawo konsumenckie",
    skrot: "14 dni na zwrot zakupu przez internet — kiedy przysługuje, kiedy nie i kto płaci za odesłanie.",
    wstep:
      "Zakup przez internet albo poza lokalem przedsiębiorcy daje konsumentowi prawo odstąpienia " +
      "bez podania przyczyny. Prawo to ma jednak wyjątki, o których sprzedawcy chętnie " +
      "zapominają w regulaminach — i o których konsumenci nie wiedzą.",
    odCzegoZaczac: [
      "Sprawdź, czy sprzedawca poinformował o prawie odstąpienia — brak informacji wydłuża termin.",
      "Ustal, czy towar nie należy do kategorii wyłączonych (rzeczy na zamówienie, treści cyfrowe, produkty łatwo psujące się).",
      "Złóż oświadczenie w formie dającej dowód nadania.",
    ],
    naCoUwazac: [
      "Termin liczy się od objęcia rzeczy w posiadanie, nie od dnia zamówienia.",
      "Konsument odpowiada za zmniejszenie wartości rzeczy wynikające z korzystania ponad sprawdzenie.",
      "Regulamin sklepu nie może skracać ustawowego terminu ani obciążać konsumenta kosztami ponad zwrot przesyłki.",
    ],
    pytania: [
      "od kiedy liczy się 14 dni na odstąpienie od umowy zawartej przez internet",
      "kiedy konsument nie może odstąpić od umowy zawartej na odległość",
      "kto ponosi koszt odesłania towaru przy odstąpieniu od umowy",
      "jaki jest termin odstąpienia gdy sprzedawca nie poinformował o tym prawie",
    ],
    powiazane: ["reklamacja-i-rekojmia", "klauzule-niedozwolone"],
  },
  {
    slug: "kara-umowna",
    tytul: "Kara umowna",
    galaz: "Prawo cywilne",
    skrot: "Kiedy kara umowna się należy, kiedy sąd ją obniża i czy można żądać więcej niż zastrzeżono.",
    wstep:
      "Kara umowna zastępuje odszkodowanie za niewykonanie zobowiązania niepieniężnego. " +
      "Nie trzeba udowadniać szkody, ale dłużnik może żądać jej miarkowania, a wierzyciel " +
      "odszkodowania ponad karę tylko wtedy, gdy umowa to przewiduje.",
    odCzegoZaczac: [
      "Sprawdź, czy kara dotyczy zobowiązania niepieniężnego — za opóźnienie w zapłacie kara umowna jest nieważna.",
      "Ustal, czy zastrzeżono karę za zwłokę czy za opóźnienie: przy zwłoce liczy się wina dłużnika.",
      "Porównaj wysokość kary z wartością zobowiązania — rażące wygórowanie uzasadnia miarkowanie.",
    ],
    naCoUwazac: [
      "Kara umowna należy się co do zasady bez względu na wysokość poniesionej szkody.",
      "Dłużnik może żądać zmniejszenia kary, gdy zobowiązanie wykonał w znacznej części.",
      "Kara bez określenia jej maksymalnej wysokości albo terminu końcowego bywa uznawana za nieważną.",
    ],
    pytania: [
      "czy można zastrzec karę umowną za opóźnienie w zapłacie",
      "kiedy sąd miarkuje karę umowną jako rażąco wygórowaną",
      "czy wierzyciel musi wykazać szkodę żeby żądać kary umownej",
      "czy kara umowna bez górnej granicy jest ważna",
    ],
    powiazane: ["odpowiedzialnosc-odszkodowawcza", "klauzule-niedozwolone"],
  },
  {
    slug: "zasiedzenie-nieruchomosci",
    tytul: "Zasiedzenie nieruchomości",
    galaz: "Prawo cywilne",
    skrot: "Po jakim czasie posiadacz staje się właścicielem i co znaczy dobra oraz zła wiara.",
    wstep:
      "Zasiedzenie przenosi własność na posiadacza samoistnego po upływie ustawowego terminu. " +
      "Kluczem jest charakter posiadania — władanie jak właściciel, nie jak najemca czy " +
      "dzierżawca — oraz to, czy posiadacz wiedział, że właścicielem nie jest.",
    odCzegoZaczac: [
      "Ustal początek posiadania samoistnego i sposób jego wykonywania.",
      "Oceń dobrą albo złą wiarę w chwili objęcia w posiadanie — od tego zależy termin.",
      "Sprawdź, czy bieg terminu nie został przerwany pozwem o wydanie nieruchomości.",
    ],
    naCoUwazac: [
      "Posiadanie zależne (najem, dzierżawa, użyczenie) nie prowadzi do zasiedzenia.",
      "Nieruchomości należące do Skarbu Państwa i gmin miały w przeszłości wyłączenia — liczy się data.",
      "Zasiedzenie stwierdza sąd w postępowaniu nieprocesowym; wniosek może złożyć każdy zainteresowany.",
    ],
    pytania: [
      "ile lat trwa zasiedzenie nieruchomości w złej wierze",
      "czym różni się posiadanie samoistne od zależnego przy zasiedzeniu",
      "czy można zasiedzieć udział we współwłasności nieruchomości",
      "czy pozew o wydanie nieruchomości przerywa bieg zasiedzenia",
    ],
    powiazane: ["sluzebnosc-i-droga-konieczna", "spadek-i-zachowek"],
  },
  {
    slug: "sluzebnosc-i-droga-konieczna",
    tytul: "Służebność i droga konieczna",
    galaz: "Prawo cywilne",
    skrot: "Dostęp do drogi publicznej przez cudzy grunt, służebność przesyłu i wynagrodzenie za nią.",
    wstep:
      "Nieruchomość bez dostępu do drogi publicznej może uzyskać go sądownie przez cudzy grunt " +
      "za wynagrodzeniem. Podobną konstrukcję ma służebność przesyłu dla urządzeń sieciowych — " +
      "z osobnym orzecznictwem o wynagrodzeniu i zasiedzeniu.",
    odCzegoZaczac: [
      "Ustal, czy nieruchomość rzeczywiście nie ma odpowiedniego dostępu — nie wystarczy dostęp niewygodny.",
      "Rozważ przebieg drogi najmniej uciążliwy dla gruntu obciążonego.",
      "Przy słupach i rurach sprawdź, czy przedsiębiorstwo przesyłowe nie zasiedziało już służebności.",
    ],
    naCoUwazac: [
      "Droga konieczna jest ustanawiana za wynagrodzeniem, także gdy właściciel obciążonego gruntu nie żąda go wprost.",
      "Brak dostępu wywołany własnym działaniem właściciela może wyłączyć roszczenie.",
      "Wynagrodzenie za bezumowne korzystanie z gruntu pod urządzeniami przesyłowymi przedawnia się jak inne roszczenia majątkowe.",
    ],
    pytania: [
      "kiedy sąd ustanawia drogę konieczną przez sąsiednią działkę",
      "jak liczy się wynagrodzenie za ustanowienie służebności przesyłu",
      "czy przedsiębiorstwo energetyczne może zasiedzieć służebność przesyłu",
      "czy dostęp do drogi publicznej przez drogę wewnętrzną jest odpowiedni",
    ],
    powiazane: ["zasiedzenie-nieruchomosci", "odpowiedzialnosc-odszkodowawcza"],
  },
  {
    slug: "umowa-o-dzielo-a-zlecenie",
    tytul: "Umowa o dzieło a zlecenie",
    galaz: "Prawo cywilne",
    skrot: "Rezultat czy staranne działanie — od tego zależą składki ZUS, odpowiedzialność i wypowiedzenie.",
    wstep:
      "Rozróżnienie dzieła od zlecenia ma skutki daleko poza Kodeksem cywilnym: ZUS kwestionuje " +
      "umowy o dzieło zawarte na czynności powtarzalne, a sądy badają, czy strony umówiły się " +
      "na konkretny, sprawdzalny rezultat.",
    odCzegoZaczac: [
      "Nazwij rezultat: czy da się go zbadać na istnienie wad w chwili odbioru.",
      "Sprawdź, czy czynności są powtarzalne i ciągłe — to cechy zlecenia lub stosunku pracy.",
      "Przy sporze z ZUS zbierz dowody na indywidualny charakter dzieła.",
    ],
    naCoUwazac: [
      "Nazwa umowy nie przesądza jej charakteru — liczy się treść i sposób wykonania.",
      "Umowa zlecenia może być wypowiedziana w każdym czasie, dzieło — tylko na zasadach szczególnych.",
      "Roszczenia z umowy o dzieło przedawniają się z krótszym terminem niż ogólny.",
    ],
    pytania: [
      "czym różni się umowa o dzieło od umowy zlecenia w orzecznictwie Sądu Najwyższego",
      "kiedy ZUS może uznać umowę o dzieło za umowę zlecenia",
      "jaki jest termin przedawnienia roszczeń z umowy o dzieło",
      "czy wykonawca dzieła odpowiada za wady po odbiorze",
    ],
    powiazane: ["wypowiedzenie-umowy-o-prace", "przedawnienie-roszczen"],
  },
  {
    slug: "wynagrodzenie-i-nadgodziny",
    tytul: "Wynagrodzenie i nadgodziny",
    galaz: "Prawo pracy",
    skrot: "Niewypłacona pensja, praca w nadgodzinach, dodatki i termin dochodzenia zaległości.",
    wstep:
      "Wynagrodzenie za pracę podlega szczególnej ochronie: nie można się go zrzec, potrącenia " +
      "są ograniczone, a za pracę ponad normę należy się dodatek albo czas wolny. Spory najczęściej " +
      "dotyczą dowodów — ewidencji czasu pracy, którą prowadzi pracodawca.",
    odCzegoZaczac: [
      "Zbierz własne zapisy czasu pracy — grafiki, wiadomości, logowania do systemów.",
      "Ustal system czasu pracy i okres rozliczeniowy z regulaminu pracy.",
      "Sprawdź termin przedawnienia roszczeń ze stosunku pracy — jest krótszy niż w prawie cywilnym.",
    ],
    naCoUwazac: [
      "Brak ewidencji czasu pracy obciąża pracodawcę, ale nie zwalnia pracownika z uprawdopodobnienia nadgodzin.",
      "Ryczałt za nadgodziny jest dopuszczalny tylko przy pracy stale poza zakładem i musi odpowiadać przewidywanemu wymiarowi.",
      "Kierownicy wyodrębnionych komórek nie mają prawa do dodatku, chyba że nadgodziny są stałe.",
    ],
    pytania: [
      "jak udowodnić pracę w nadgodzinach gdy pracodawca nie prowadził ewidencji",
      "ile wynosi dodatek za pracę w godzinach nadliczbowych w niedzielę",
      "kiedy przedawnia się roszczenie o zaległe wynagrodzenie",
      "czy kierownik ma prawo do wynagrodzenia za nadgodziny",
    ],
    powiazane: ["wypowiedzenie-umowy-o-prace", "mobbing-i-dyskryminacja"],
  },
  {
    slug: "urlop-i-zwolnienie-lekarskie",
    tytul: "Urlop i zwolnienie lekarskie",
    galaz: "Prawo pracy",
    skrot: "Wymiar urlopu, zaległy urlop, ekwiwalent, zwolnienie chorobowe i ochrona przed wypowiedzeniem.",
    wstep:
      "Prawo do urlopu i do świadczeń w czasie choroby to dwa najczęstsze punkty sporu przy " +
      "rozstaniu z pracodawcą. Zasady wydają się proste, ale terminy wykorzystania urlopu, " +
      "kontrola zwolnień i ochrona w czasie choroby mają bogate orzecznictwo.",
    odCzegoZaczac: [
      "Policz wymiar urlopu na podstawie stażu, w tym okresów nauki.",
      "Ustal, do kiedy pracodawca musi udzielić zaległego urlopu.",
      "Przy chorobie sprawdź długość okresu ochronnego zależnego od stażu.",
    ],
    naCoUwazac: [
      "Ekwiwalent za niewykorzystany urlop należy się tylko przy rozwiązaniu umowy.",
      "Pracodawca może wysłać na zaległy urlop bez zgody pracownika, ale nie na bieżący.",
      "Wypowiedzenie w czasie usprawiedliwionej nieobecności jest niedopuszczalne tylko do upływu okresu ochronnego.",
    ],
    pytania: [
      "czy pracodawca może zmusić do wykorzystania zaległego urlopu",
      "kiedy pracodawca może rozwiązać umowę z pracownikiem na długim zwolnieniu lekarskim",
      "jak liczy się ekwiwalent za niewykorzystany urlop",
      "czy urlop na żądanie może być odmówiony",
    ],
    powiazane: ["wypowiedzenie-umowy-o-prace", "rozwiazanie-bez-wypowiedzenia"],
  },
  {
    slug: "podzial-majatku-po-rozwodzie",
    tytul: "Podział majątku po rozwodzie",
    galaz: "Prawo rodzinne",
    skrot: "Co wchodzi do majątku wspólnego, nierówne udziały, nakłady i rozliczenie kredytu.",
    wstep:
      "Po ustaniu wspólności majątkowej każdy z małżonków ma udział w majątku wspólnym. " +
      "Spór toczy się o to, co do niego należy, czy udziały są równe i jak rozliczyć nakłady " +
      "z majątku osobistego oraz kredyt hipoteczny na wspólne mieszkanie.",
    odCzegoZaczac: [
      "Sporządź spis składników majątku wspólnego według stanu z dnia ustania wspólności.",
      "Zbierz dowody nakładów z majątku osobistego — darowizny, spadki, środki sprzed ślubu.",
      "Rozważ, czy zachodzą ważne powody do nierównych udziałów.",
    ],
    naCoUwazac: [
      "Wartość składników sąd ustala według cen z chwili podziału, nie z dnia rozwodu.",
      "Kredyt hipoteczny nie jest dzielony między małżonków wobec banku — rozliczenie dotyczy tylko spłat.",
      "Nierówne udziały wymagają wykazania rażącego i uporczywego nieprzyczyniania się do majątku, nie samej różnicy zarobków.",
    ],
    pytania: [
      "czy przy podziale majątku sąd uwzględnia kredyt hipoteczny",
      "kiedy sąd ustala nierówne udziały w majątku wspólnym",
      "jak rozliczyć nakłady z majątku osobistego na wspólne mieszkanie",
      "według jakiej daty ustala się wartość majątku wspólnego",
    ],
    powiazane: ["rozwod", "alimenty"],
  },
  {
    slug: "kontakty-z-dzieckiem",
    tytul: "Kontakty z dzieckiem",
    galaz: "Prawo rodzinne",
    skrot: "Uregulowanie kontaktów, ich egzekwowanie, ograniczenie i zakaz — niezależnie od władzy rodzicielskiej.",
    wstep:
      "Kontakty z dzieckiem są prawem i obowiązkiem rodzica, odrębnym od władzy rodzicielskiej. " +
      "Sąd ustala je, gdy rodzice nie potrafią się porozumieć, a przy utrudnianiu może nakazać " +
      "zapłatę sumy pieniężnej za każde naruszenie.",
    odCzegoZaczac: [
      "Spisz dotychczasowy sposób kontaktów i próby porozumienia.",
      "Sformułuj wniosek konkretnie: dni, godziny, miejsce, święta, wakacje, kontakt telefoniczny.",
      "Przy utrudnianiu kontaktów rozważ wniosek o zagrożenie sumą pieniężną.",
    ],
    naCoUwazac: [
      "Pozbawienie władzy rodzicielskiej nie odbiera prawa do kontaktów.",
      "Ograniczenie kontaktów wymaga wykazania zagrożenia dobra dziecka, nie konfliktu rodziców.",
      "Suma pieniężna za naruszenie kontaktów wymaga wcześniejszego postanowienia o zagrożeniu.",
    ],
    pytania: [
      "jak sąd ustala kontakty z dzieckiem gdy rodzice mieszkają w różnych miastach",
      "co zrobić gdy matka utrudnia kontakty z dzieckiem ustalone przez sąd",
      "czy dziadkowie mogą żądać uregulowania kontaktów z wnukiem",
      "kiedy sąd zakazuje kontaktów z dzieckiem",
    ],
    powiazane: ["wladza-rodzicielska", "alimenty"],
  },
  {
    slug: "dziedziczenie-i-testament",
    tytul: "Dziedziczenie ustawowe i testament",
    galaz: "Prawo spadkowe",
    skrot: "Kto dziedziczy bez testamentu, jak ważnie sporządzić testament i kiedy można go podważyć.",
    wstep:
      "Brak testamentu uruchamia dziedziczenie ustawowe według kolejności krewnych i małżonka. " +
      "Testament zmienia tę kolejność, ale musi spełnić wymogi formy; nieważny testament " +
      "odsyła do ustawy, a zapisy windykacyjne wymagają formy aktu notarialnego.",
    odCzegoZaczac: [
      "Ustal krąg spadkobierców ustawowych i ich udziały.",
      "Sprawdź formę testamentu: własnoręczny musi być w całości napisany ręką, datowany i podpisany.",
      "Policz termin na odrzucenie spadku — od dowiedzenia się o tytule powołania.",
    ],
    naCoUwazac: [
      "Testament sporządzony w stanie wyłączającym świadome powzięcie decyzji jest nieważny, ale zarzut ma termin.",
      "Przyjęcie spadku z dobrodziejstwem inwentarza jest dziś zasadą przy milczeniu spadkobiercy.",
      "Wydziedziczenie wymaga wskazania w testamencie przyczyny z ustawy.",
    ],
    pytania: [
      "kto dziedziczy po zmarłym gdy nie ma testamentu i dzieci",
      "jakie wymogi musi spełniać testament własnoręczny",
      "w jakim terminie można odrzucić spadek",
      "kiedy testament jest nieważny z powodu stanu psychicznego spadkodawcy",
    ],
    powiazane: ["spadek-i-zachowek", "podzial-majatku-po-rozwodzie"],
  },
  {
    slug: "przestepstwo-oszustwa",
    tytul: "Oszustwo",
    galaz: "Prawo karne",
    skrot: "Kiedy niewykonanie umowy staje się oszustwem, zamiar i rozporządzenie mieniem.",
    wstep:
      "Nie każdy niezapłacony dług jest oszustwem. Przestępstwo wymaga zamiaru wprowadzenia " +
      "w błąd już w chwili zawierania umowy i doprowadzenia do niekorzystnego rozporządzenia " +
      "mieniem — sądy karne badają to bardzo szczegółowo.",
    odCzegoZaczac: [
      "Ustal, co sprawca wiedział i zamierzał w chwili transakcji — dowody z tego okresu są kluczowe.",
      "Odróżnij oszustwo od zwykłego niewykonania zobowiązania.",
      "Rozważ zawiadomienie o przestępstwie i pozew cywilny równolegle.",
    ],
    naCoUwazac: [
      "Późniejsza niewypłacalność nie dowodzi zamiaru w chwili umowy.",
      "Pokrzywdzony może dochodzić naprawienia szkody w procesie karnym.",
      "Oszustwo na małą wartość może być wykroczeniem, nie przestępstwem.",
    ],
    pytania: [
      "kiedy niewykonanie umowy jest oszustwem a kiedy sprawą cywilną",
      "czym jest niekorzystne rozporządzenie mieniem przy oszustwie",
      "czy pokrzywdzony oszustwem może żądać naprawienia szkody w procesie karnym",
      "jaka jest kara za oszustwo w stosunku do mienia znacznej wartości",
    ],
    powiazane: ["odpowiedzialnosc-odszkodowawcza", "nakaz-zaplaty"],
  },
  {
    slug: "jazda-po-alkoholu",
    tytul: "Prowadzenie pojazdu po alkoholu",
    galaz: "Prawo karne",
    skrot: "Stan nietrzeźwości a stan po użyciu, zakaz prowadzenia pojazdów, warunkowe umorzenie i blokada alkoholowa.",
    wstep:
      "Granica między wykroczeniem a przestępstwem przebiega przez stężenie alkoholu. " +
      "Konsekwencje obejmują nie tylko karę, ale obligatoryjny zakaz prowadzenia pojazdów " +
      "i świadczenie pieniężne; orzecznictwo dotyczy głównie ich wymiaru i skrócenia.",
    odCzegoZaczac: [
      "Ustal wynik badania i sposób jego przeprowadzenia — błędy procedury bywają podstawą obrony.",
      "Sprawdź przesłanki warunkowego umorzenia postępowania.",
      "Rozważ wniosek o blokadę alkoholową po połowie okresu zakazu.",
    ],
    naCoUwazac: [
      "Zakaz prowadzenia pojazdów jest obligatoryjny, a jego minimalny wymiar wynika z ustawy.",
      "Ponowne prowadzenie w stanie nietrzeźwości w okresie zakazu jest odrębnym przestępstwem.",
      "Warunkowe umorzenie nie wyłącza zakazu, ale pozwala go skrócić.",
    ],
    pytania: [
      "od jakiego stężenia alkoholu prowadzenie pojazdu jest przestępstwem",
      "kiedy sąd może warunkowo umorzyć postępowanie za jazdę po alkoholu",
      "kiedy można ubiegać się o blokadę alkoholową zamiast zakazu",
      "jaka jest kara za prowadzenie pojazdu mimo zakazu sądowego",
    ],
    powiazane: ["przestepstwo-oszustwa", "odpowiedzialnosc-odszkodowawcza"],
  },
  {
    slug: "odwolanie-od-decyzji-administracyjnej",
    tytul: "Odwołanie od decyzji administracyjnej",
    galaz: "Prawo administracyjne",
    skrot: "Terminy, organ odwoławczy, skarga do WSA i co znaczy, że decyzja jest ostateczna.",
    wstep:
      "Decyzja organu pierwszej instancji podlega odwołaniu do organu wyższego stopnia, " +
      "a potem skardze do sądu administracyjnego. Każdy etap ma własny termin i własne " +
      "wymogi; przekroczenie któregokolwiek zamyka drogę bez badania sprawy.",
    odCzegoZaczac: [
      "Sprawdź pouczenie w decyzji — błędne pouczenie nie może szkodzić stronie.",
      "Policz termin od doręczenia, uwzględniając zasady doręczeń zastępczych.",
      "Przy skardze do WSA pamiętaj o wyczerpaniu środków zaskarżenia i o wpisie sądowym.",
    ],
    naCoUwazac: [
      "Odwołanie nie wymaga uzasadnienia — wystarczy, że strona nie jest zadowolona z decyzji.",
      "Uchybienie terminu można naprawić wnioskiem o przywrócenie tylko przy braku winy.",
      "Skarga do WSA idzie za pośrednictwem organu, nie bezpośrednio do sądu.",
    ],
    pytania: [
      "w jakim terminie wnosi się odwołanie od decyzji administracyjnej",
      "kiedy sąd administracyjny przywraca termin do wniesienia skargi",
      "czy organ odwoławczy może wydać decyzję mniej korzystną dla odwołującego",
      "co oznacza że decyzja administracyjna jest ostateczna i prawomocna",
    ],
    powiazane: ["dostep-do-informacji-publicznej", "pozwolenie-na-budowe"],
  },
  {
    slug: "pozwolenie-na-budowe",
    tytul: "Pozwolenie na budowę i samowola",
    galaz: "Prawo administracyjne",
    skrot: "Co wymaga pozwolenia, co zgłoszenia, legalizacja samowoli i nakaz rozbiórki.",
    wstep:
      "Prawo budowlane rozróżnia roboty wymagające pozwolenia, zgłoszenia i te wolne od obu. " +
      "Budowa bez wymaganej zgody to samowola, którą można zalegalizować za opłatą albo " +
      "która kończy się nakazem rozbiórki — orzecznictwo WSA i NSA jest tu obszerne.",
    odCzegoZaczac: [
      "Zakwalifikuj roboty: budowa, przebudowa, remont czy rozbiórka — każda ma inny reżim.",
      "Sprawdź zgodność z planem miejscowym albo warunkami zabudowy.",
      "Przy samowoli oceń możliwość legalizacji i wysokość opłaty.",
    ],
    naCoUwazac: [
      "Milczenie organu po zgłoszeniu oznacza zgodę dopiero po upływie ustawowego terminu.",
      "Nakaz rozbiórki dotyczy obiektu niezależnie od zmiany właściciela.",
      "Legalizacja uproszczona dotyczy obiektów zakończonych co najmniej dwadzieścia lat wcześniej.",
    ],
    pytania: [
      "jakie budynki gospodarcze można postawić bez pozwolenia na budowę",
      "kiedy organ nadzoru budowlanego nakazuje rozbiórkę samowoli budowlanej",
      "jak przebiega legalizacja samowoli budowlanej i ile kosztuje",
      "czy sprzeciw do zgłoszenia budowy można zaskarżyć",
    ],
    powiazane: ["odwolanie-od-decyzji-administracyjnej", "sluzebnosc-i-droga-konieczna"],
  },
  {
    slug: "dostep-do-informacji-publicznej",
    tytul: "Dostęp do informacji publicznej",
    galaz: "Prawo administracyjne",
    skrot: "Co jest informacją publiczną, terminy, odmowa i bezczynność organu przed WSA.",
    wstep:
      "Każdy może żądać informacji publicznej bez wykazywania interesu. Organ ma krótki termin, " +
      "odmawia decyzją, a jego bezczynność zaskarża się do sądu administracyjnego. Spory dotyczą " +
      "granic pojęcia informacji publicznej i informacji przetworzonej.",
    odCzegoZaczac: [
      "Sformułuj wniosek konkretnie: jaki dokument, jaka informacja, w jakiej formie.",
      "Licz termin od dnia wpływu wniosku do organu.",
      "Przy milczeniu organu rozważ skargę na bezczynność bez wcześniejszego ponaglenia.",
    ],
    naCoUwazac: [
      "Informacja przetworzona wymaga wykazania szczególnie istotnego interesu publicznego.",
      "Odmowa musi mieć formę decyzji administracyjnej z uzasadnieniem.",
      "Spółki komunalne i inne podmioty wykonujące zadania publiczne też są zobowiązane.",
    ],
    pytania: [
      "czym różni się informacja publiczna prosta od przetworzonej",
      "w jakim terminie organ musi udostępnić informację publiczną",
      "czy umowa zawarta przez gminę jest informacją publiczną",
      "jak złożyć skargę na bezczynność w sprawie informacji publicznej",
    ],
    powiazane: ["odwolanie-od-decyzji-administracyjnej"],
  },
  {
    slug: "odpowiedzialnosc-czlonkow-zarzadu",
    tytul: "Odpowiedzialność członków zarządu",
    galaz: "Prawo gospodarcze",
    skrot: "Kiedy członek zarządu spółki z o.o. odpowiada za długi spółki własnym majątkiem i jak się uwolnić.",
    wstep:
      "Bezskuteczność egzekucji przeciwko spółce z ograniczoną odpowiedzialnością otwiera wierzycielowi " +
      "drogę do majątku członków zarządu. Obroną jest wykazanie, że wniosek o upadłość złożono " +
      "w czasie właściwym albo że wierzyciel i tak nie poniósłby szkody.",
    odCzegoZaczac: [
      "Zbierz dowód bezskuteczności egzekucji wobec spółki — postanowienie komornika albo inne.",
      "Ustal skład zarządu w chwili powstania i wymagalności zobowiązania.",
      "Sprawdź, kiedy spółka stała się niewypłacalna i czy złożono wniosek o upadłość.",
    ],
    naCoUwazac: [
      "Odpowiedzialność obejmuje także byłych członków zarządu za zobowiązania z okresu ich kadencji.",
      "Roszczenie przedawnia się z terminem właściwym dla czynów niedozwolonych.",
      "Podobna odpowiedzialność za zaległości podatkowe działa na zasadach Ordynacji podatkowej.",
    ],
    pytania: [
      "kiedy członek zarządu spółki z o.o. odpowiada za jej długi",
      "co znaczy złożenie wniosku o upadłość we właściwym czasie",
      "czy były członek zarządu odpowiada za zobowiązania powstałe po jego odwołaniu",
      "jak przedawnia się roszczenie przeciwko członkowi zarządu",
    ],
    powiazane: ["egzekucja-komornicza", "nakaz-zaplaty"],
  },
  {
    slug: "spor-z-bankiem-o-kredyt",
    tytul: "Spór z bankiem o kredyt",
    galaz: "Prawo konsumenckie",
    skrot: "Klauzule przeliczeniowe, nieważność umowy, sankcja kredytu darmowego i rozliczenie stron.",
    wstep:
      "Spory kredytowe toczą się o abuzywność postanowień umownych i skutki ich usunięcia: " +
      "od nieważności całej umowy, przez rozliczenie świadczeń, po sankcję kredytu darmowego " +
      "przy błędach w umowie konsumenckiej. Orzecznictwo SN i TSUE zmienia się szybko.",
    odCzegoZaczac: [
      "Zidentyfikuj kwestionowane postanowienia i ich wpływ na wysokość świadczeń.",
      "Ustal, czy kredytobiorca był konsumentem w chwili zawarcia umowy.",
      "Policz roszczenia obu stron przy założeniu nieważności umowy.",
    ],
    naCoUwazac: [
      "Bieg przedawnienia roszczeń konsumenta zaczyna się od chwili, gdy dowiedział się o abuzywności.",
      "Bank nie może żądać wynagrodzenia za korzystanie z kapitału po unieważnieniu umowy.",
      "Sankcja kredytu darmowego ma roczny termin od wykonania umowy.",
    ],
    pytania: [
      "jakie są skutki uznania klauzuli przeliczeniowej za niedozwoloną",
      "od kiedy biegnie przedawnienie roszczeń konsumenta wobec banku",
      "czy bank może żądać wynagrodzenia za korzystanie z kapitału",
      "kiedy konsumentowi przysługuje sankcja kredytu darmowego",
    ],
    powiazane: ["klauzule-niedozwolone", "przedawnienie-roszczen"],
  },
  {
    slug: "wypadek-komunikacyjny",
    tytul: "Wypadek komunikacyjny",
    galaz: "Prawo cywilne",
    skrot: "Zadośćuczynienie, odszkodowanie z OC, przyczynienie się poszkodowanego i roszczenia bliskich.",
    wstep:
      "Szkoda z wypadku drogowego jest naprawiana z OC sprawcy: koszty leczenia, utracony dochód, " +
      "zadośćuczynienie za krzywdę, a przy śmierci — roszczenia bliskich. Spór toczy się " +
      "o wysokość i o przyczynienie się poszkodowanego.",
    odCzegoZaczac: [
      "Zbierz dokumentację medyczną i dowody kosztów — one wyznaczają odszkodowanie.",
      "Zgłoś szkodę ubezpieczycielowi; odmowa albo zaniżenie otwierają drogę sądową.",
      "Przy śmierci bliskiego ustal krąg uprawnionych do zadośćuczynienia.",
    ],
    naCoUwazac: [
      "Brak pasów albo jazda z nietrzeźwym kierowcą bywa uznawane za przyczynienie się i obniża świadczenie.",
      "Zadośćuczynienie ma być odpowiednie — orzecznictwo daje przedziały, nie tabelę.",
      "Roszczenia z OC przedawniają się z terminem dłuższym, gdy szkoda wynika z przestępstwa.",
    ],
    pytania: [
      "od czego zależy wysokość zadośćuczynienia po wypadku komunikacyjnym",
      "kiedy poszkodowany przyczynił się do szkody w wypadku drogowym",
      "komu przysługuje zadośćuczynienie po śmierci osoby bliskiej w wypadku",
      "jak przedawniają się roszczenia z OC sprawcy wypadku",
    ],
    powiazane: ["odpowiedzialnosc-odszkodowawcza", "jazda-po-alkoholu"],
  },
  {
    slug: "zamowienia-publiczne-odwolanie-kio",
    tytul: "Odwołanie do KIO w zamówieniach publicznych",
    galaz: "Prawo gospodarcze",
    skrot: "Terminy, wpis, rażąco niska cena, wykluczenie wykonawcy i unieważnienie postępowania.",
    wstep:
      "Wykonawca, który uważa, że zamawiający naruszył prawo zamówień publicznych, wnosi odwołanie " +
      "do Krajowej Izby Odwoławczej. Terminy liczy się w dniach od powzięcia wiadomości, " +
      "a orzecznictwo Izby rozstrzyga większość praktycznych sporów o warunki udziału i ocenę ofert.",
    odCzegoZaczac: [
      "Ustal wartość zamówienia — od niej zależy termin odwołania i wysokość wpisu.",
      "Sprecyzuj zarzuty: każda czynność zamawiającego to osobny zarzut z własnym terminem.",
      "Zbierz dowody, że naruszenie miało wpływ na wynik postępowania.",
    ],
    naCoUwazac: [
      "Odwołanie wniesione po terminie Izba odrzuca bez badania zarzutów.",
      "Wezwanie do wyjaśnień rażąco niskiej ceny przenosi ciężar dowodu na wykonawcę.",
      "Skarga na orzeczenie KIO idzie do Sądu Zamówień Publicznych w krótkim terminie.",
    ],
    pytania: [
      "w jakim terminie wnosi się odwołanie do KIO od wyboru najkorzystniejszej oferty",
      "kiedy zamawiający może odrzucić ofertę z powodu rażąco niskiej ceny",
      "jakie są przesłanki wykluczenia wykonawcy z postępowania o zamówienie publiczne",
      "kiedy zamawiający może unieważnić postępowanie o udzielenie zamówienia",
    ],
    powiazane: ["odwolanie-od-decyzji-administracyjnej", "kara-umowna"],
  },
  {
    slug: "interpretacja-podatkowa",
    tytul: "Interpretacja indywidualna prawa podatkowego",
    galaz: "Prawo podatkowe",
    skrot: "Jak uzyskać interpretację, jaką daje ochronę i jak zaskarżyć niekorzystną do WSA.",
    wstep:
      "Interpretacja indywidualna chroni podatnika, który zastosował się do jej treści. " +
      "Wniosek wymaga wyczerpującego opisu stanu faktycznego; niekorzystną interpretację " +
      "zaskarża się do sądu administracyjnego, a orzecznictwo WSA i NSA jest tu najobszerniejsze w bazie.",
    odCzegoZaczac: [
      "Opisz stan faktyczny wyczerpująco — ochrona sięga tylko tak daleko, jak opis.",
      "Sformułuj własne stanowisko z uzasadnieniem prawnym.",
      "Licz termin na wydanie interpretacji; milczenie organu oznacza interpretację milczącą.",
    ],
    naCoUwazac: [
      "Interpretacja nie chroni, gdy stan faktyczny różni się od opisanego we wniosku.",
      "Zmiana interpretacji przez Szefa KAS działa na przyszłość.",
      "Skargę do WSA wnosi się bez wezwania do usunięcia naruszenia prawa, w ustawowym terminie.",
    ],
    pytania: [
      "jaką ochronę daje zastosowanie się do interpretacji indywidualnej",
      "kiedy organ może odmówić wydania interpretacji indywidualnej",
      "co oznacza interpretacja milcząca w Ordynacji podatkowej",
      "jak zaskarżyć interpretację indywidualną do sądu administracyjnego",
    ],
    powiazane: ["odwolanie-od-decyzji-administracyjnej", "odpowiedzialnosc-czlonkow-zarzadu"],
  },
  {
    slug: "ochrona-danych-osobowych-rodo",
    tytul: "Ochrona danych osobowych",
    galaz: "Prawo administracyjne",
    skrot: "Podstawy przetwarzania, prawa osoby, kary Prezesa UODO i odszkodowanie za naruszenie.",
    wstep:
      "RODO stosuje się bezpośrednio, a polska ustawa dokłada organ nadzorczy i postępowanie. " +
      "Spory dotyczą podstawy przetwarzania, zakresu obowiązku informacyjnego, monitoringu " +
      "i wysokości kar; decyzje Prezesa UODO trafiają do WSA w Warszawie.",
    odCzegoZaczac: [
      "Ustal podstawę przetwarzania dla każdego celu — zgoda jest tylko jedną z sześciu.",
      "Sprawdź, czy administrator spełnił obowiązek informacyjny.",
      "Przy naruszeniu rozważ skargę do Prezesa UODO i osobno roszczenie cywilne.",
    ],
    naCoUwazac: [
      "Zgoda musi być dobrowolna i odwoływalna — nie może być warunkiem usługi, jeśli nie jest niezbędna.",
      "Monitoring wizyjny w pracy wymaga poinformowania pracowników i określenia celu.",
      "Odszkodowanie za naruszenie RODO wymaga wykazania szkody, także niemajątkowej.",
    ],
    pytania: [
      "kiedy pracodawca może przetwarzać dane pracownika bez jego zgody",
      "jakie kary nakłada Prezes UODO za brak obowiązku informacyjnego",
      "czy można żądać odszkodowania za naruszenie ochrony danych osobowych",
      "czy monitoring w miejscu pracy jest zgodny z RODO",
    ],
    powiazane: ["dostep-do-informacji-publicznej", "mobbing-i-dyskryminacja"],
  },
  {
    slug: "ubezwlasnowolnienie-i-opieka",
    tytul: "Ubezwłasnowolnienie i opieka",
    galaz: "Prawo rodzinne",
    skrot: "Przesłanki ubezwłasnowolnienia całkowitego i częściowego, opiekun, kurator i zgoda sądu na czynności.",
    wstep:
      "Ubezwłasnowolnienie ogranicza zdolność do czynności prawnych osoby, która z powodu " +
      "choroby albo zaburzeń nie jest w stanie kierować swoim postępowaniem. Orzeka sąd okręgowy; " +
      "opiekun potrzebuje zgody sądu na ważniejsze czynności majątkowe.",
    odCzegoZaczac: [
      "Zbierz dokumentację medyczną — sąd i tak powoła biegłych, ale wniosek musi być uprawdopodobniony.",
      "Ustal krąg osób uprawnionych do złożenia wniosku.",
      "Rozważ, czy wystarczy kurator dla osoby niepełnosprawnej zamiast ubezwłasnowolnienia.",
    ],
    naCoUwazac: [
      "Ubezwłasnowolnienie służy dobru osoby, nie wygodzie rodziny — sąd bada interes ubezwłasnowolnianego.",
      "Osoba ubezwłasnowolniona częściowo może sama zawierać drobne umowy życia codziennego.",
      "Sprzedaż nieruchomości podopiecznego wymaga zezwolenia sądu opiekuńczego.",
    ],
    pytania: [
      "jakie są przesłanki ubezwłasnowolnienia całkowitego",
      "kto może złożyć wniosek o ubezwłasnowolnienie",
      "na jakie czynności opiekun potrzebuje zgody sądu opiekuńczego",
      "czym różni się kurator dla osoby niepełnosprawnej od ubezwłasnowolnienia",
    ],
    powiazane: ["dziedziczenie-i-testament", "wladza-rodzicielska"],
  },
  {
    slug: "znieslawienie-i-dobra-osobiste",
    tytul: "Zniesławienie i dobra osobiste",
    galaz: "Prawo cywilne",
    skrot: "Naruszenie czci i wizerunku, przeprosiny, zadośćuczynienie oraz odpowiedzialność karna za pomówienie.",
    wstep:
      "Ochrona dobrego imienia biegnie dwiema drogami: cywilną (usunięcie skutków, zadośćuczynienie) " +
      "i karną (prywatny akt oskarżenia o zniesławienie). Granicę wyznacza prawo do krytyki " +
      "i wolność wypowiedzi, o których orzecznictwo SN i ETPC mówi dużo.",
    odCzegoZaczac: [
      "Zabezpiecz dowód wypowiedzi: zrzuty, adresy, świadkowie, data.",
      "Odróżnij twierdzenie o faktach od oceny — ocena podlega innej mierze.",
      "Wybierz drogę: pozew cywilny, prywatny akt oskarżenia albo obie.",
    ],
    naCoUwazac: [
      "Bezprawność wyłącza działanie w obronie uzasadnionego interesu społecznego przy prawdziwości zarzutu.",
      "Wpis anonimowy w internecie wymaga najpierw ustalenia sprawcy — także przez sąd.",
      "Termin na prywatny akt oskarżenia jest krótki i liczy się od dowiedzenia się o sprawcy.",
    ],
    pytania: [
      "kiedy krytyka w internecie narusza dobra osobiste",
      "jak ustalić tożsamość autora anonimowego wpisu naruszającego dobre imię",
      "czym różni się zniesławienie od zniewagi",
      "jak sąd ustala wysokość zadośćuczynienia za naruszenie dóbr osobistych",
    ],
    powiazane: ["odpowiedzialnosc-odszkodowawcza", "przestepstwo-oszustwa"],
  },
  {
    slug: "upadlosc-konsumencka",
    tytul: "Upadłość konsumencka",
    galaz: "Prawo gospodarcze",
    skrot: "Kto może ogłosić upadłość, plan spłaty, umorzenie długów i skutki dla majątku oraz małżonka.",
    wstep:
      "Upadłość konsumencka pozwala osobie fizycznej nieprowadzącej działalności wyjść z długów " +
      "przez likwidację majątku i plan spłaty albo umorzenie. Sąd bada, czy niewypłacalność " +
      "nie wynika z umyślnego działania albo rażącego niedbalstwa.",
    odCzegoZaczac: [
      "Spisz wszystkich wierzycieli i cały majątek — pominięcie może kosztować umorzenie.",
      "Ustal przyczyny niewypłacalności i zbierz dokumenty na ich poparcie.",
      "Rozważ skutki dla wspólnego majątku małżonków — wspólność ustaje z dniem ogłoszenia.",
    ],
    naCoUwazac: [
      "Umyślne doprowadzenie do niewypłacalności wydłuża plan spłaty, a nie zawsze wyklucza oddłużenie.",
      "Ze sprzedaży mieszkania upadłego wydziela się kwotę na wynajem na okres do dwóch lat.",
      "Niektóre zobowiązania — alimenty, grzywny, naprawienie szkody z przestępstwa — nie podlegają umorzeniu.",
    ],
    pytania: [
      "kiedy sąd może odmówić ogłoszenia upadłości konsumenckiej",
      "jakie długi nie podlegają umorzeniu w upadłości konsumenckiej",
      "co dzieje się z mieszkaniem w upadłości konsumenckiej",
      "jak ustala się plan spłaty wierzycieli w upadłości konsumenckiej",
    ],
    powiazane: ["egzekucja-komornicza", "spor-z-bankiem-o-kredyt"],
  },
  {
    slug: "wspolnota-mieszkaniowa",
    tytul: "Wspólnota mieszkaniowa",
    galaz: "Prawo mieszkaniowe",
    skrot: "Uchwały właścicieli, ich zaskarżanie, zarząd, koszty utrzymania i spory o części wspólne.",
    wstep:
      "Właściciele lokali tworzą wspólnotę z mocy ustawy. Decyzje przekraczające zwykły zarząd " +
      "wymagają uchwały, którą każdy właściciel może zaskarżyć do sądu w krótkim terminie. " +
      "Spory dotyczą kosztów, remontów i granicy między lokalem a częścią wspólną.",
    odCzegoZaczac: [
      "Sprawdź, czy wspólnota jest mała czy duża — od tego zależą zasady zarządu.",
      "Licz termin na zaskarżenie uchwały od dnia jej podjęcia albo powiadomienia.",
      "Ustal, co jest częścią wspólną: balkon, okna, instalacje bywają sporne.",
    ],
    naCoUwazac: [
      "Uchwała podjęta niezgodnie z prawem albo naruszająca interes właściciela podlega uchyleniu, nie jest nieważna z mocy prawa.",
      "Wspólnota może żądać sprzedaży lokalu właściciela, który długotrwale zalega z opłatami.",
      "Fundusz remontowy jest obowiązkowy tylko wtedy, gdy uchwalono go w tym trybie.",
    ],
    pytania: [
      "w jakim terminie można zaskarżyć uchwałę wspólnoty mieszkaniowej",
      "czy balkon jest częścią wspólną nieruchomości",
      "kiedy wspólnota może żądać sprzedaży lokalu w drodze licytacji",
      "jak dzieli się koszty zarządu nieruchomością wspólną",
    ],
    powiazane: ["umowa-najmu-mieszkania", "sluzebnosc-i-droga-konieczna"],
  },
];

/**
 * Strony poszczególnych kodeksów. Każda jest punktem wejścia dla kogoś, kto
 * wie tylko tyle, że sprawa „jest z pracy" albo „z rozwodu" — i stamtąd
 * prowadzi do wyszukiwarki z gotowym pytaniem.
 */
export type StronaKodeksu = {
  slug: string;
  skrot: string;
  nazwa: string;
  publikator: string;
  wstep: string;
  dzialy: { nazwa: string; opis: string }[];
  kluczowe: { jednostka: string; tytul: string; o_czym: string }[];
  pytania: string[];
};

export const KODEKSY_STRONY: StronaKodeksu[] = [
  {
    slug: "kodeks-cywilny",
    skrot: "KC",
    nazwa: "Kodeks cywilny",
    publikator: "Dz.U. 1964 nr 16 poz. 93",
    wstep:
      "Podstawowy akt prawa prywatnego: reguluje czynności prawne, własność, zobowiązania, " +
      "odpowiedzialność odszkodowawczą i dziedziczenie. Do niego sięga się w sprawach " +
      "o zapłatę, o odszkodowanie, o wykonanie umowy i w sprawach spadkowych.",
    dzialy: [
      { nazwa: "Część ogólna", opis: "Czynności prawne, przedstawicielstwo, przedawnienie, terminy." },
      { nazwa: "Własność i prawa rzeczowe", opis: "Własność, użytkowanie wieczyste, służebności, zastaw, hipoteka." },
      { nazwa: "Zobowiązania", opis: "Umowy, bezpodstawne wzbogacenie, czyny niedozwolone, wykonanie i skutki niewykonania." },
      { nazwa: "Spadki", opis: "Dziedziczenie ustawowe i testamentowe, zachowek, odpowiedzialność za długi spadkowe." },
    ],
    kluczowe: [
      { jednostka: "art. 118", tytul: "Terminy przedawnienia", o_czym: "Sześć lat, a dla roszczeń okresowych i związanych z działalnością gospodarczą — trzy." },
      { jednostka: "art. 385(1)", tytul: "Klauzule niedozwolone", o_czym: "Kiedy postanowienie umowy z konsumentem go nie wiąże." },
      { jednostka: "art. 415", tytul: "Odpowiedzialność za czyn niedozwolony", o_czym: "Kto ze swojej winy wyrządził szkodę, obowiązany jest do jej naprawienia." },
      { jednostka: "art. 471", tytul: "Odpowiedzialność kontraktowa", o_czym: "Skutki niewykonania lub nienależytego wykonania zobowiązania." },
      { jednostka: "art. 5", tytul: "Nadużycie prawa podmiotowego", o_czym: "Granica korzystania z własnego prawa wyznaczona zasadami współżycia społecznego." },
    ],
    pytania: [
      "jak liczy się termin przedawnienia roszczenia o zapłatę",
      "kiedy klauzula w umowie z konsumentem jest niedozwolona",
      "kiedy można żądać odszkodowania za niewykonanie umowy",
      "czy zarzut przedawnienia może być nadużyciem prawa",
    ],
  },
  {
    slug: "kodeks-postepowania-cywilnego",
    skrot: "KPC",
    nazwa: "Kodeks postępowania cywilnego",
    publikator: "Dz.U. 1964 nr 43 poz. 296",
    wstep:
      "Reguluje przebieg procesu cywilnego: od pozwu, przez postępowanie dowodowe " +
      "i środki zaskarżenia, po egzekucję. To tu są terminy, których przekroczenie " +
      "kończy sprawę niezależnie od tego, kto ma rację co do meritum.",
    dzialy: [
      { nazwa: "Postępowanie rozpoznawcze", opis: "Pozew, odpowiedź na pozew, rozprawa, dowody, wyrok." },
      { nazwa: "Postępowania odrębne", opis: "Nakazowe, upominawcze, uproszczone, w sprawach z zakresu prawa pracy." },
      { nazwa: "Środki zaskarżenia", opis: "Apelacja, zażalenie, skarga kasacyjna, sprzeciw i zarzuty." },
      { nazwa: "Postępowanie egzekucyjne", opis: "Tytuł wykonawczy, czynności komornika, powództwa przeciwegzekucyjne." },
    ],
    kluczowe: [
      { jednostka: "art. 187", tytul: "Wymogi pozwu", o_czym: "Co pozew musi zawierać, żeby sąd nadał mu bieg." },
      { jednostka: "art. 339", tytul: "Wyrok zaoczny", o_czym: "Kiedy sąd orzeka bez udziału pozwanego." },
      { jednostka: "art. 505", tytul: "Postępowanie upominawcze", o_czym: "Kiedy sąd nie może wydać nakazu zapłaty." },
      { jednostka: "art. 840", tytul: "Powództwo przeciwegzekucyjne", o_czym: "Jak bronić się przed egzekucją prowadzoną bezpodstawnie." },
    ],
    pytania: [
      "w jakim terminie wnosi się sprzeciw od nakazu zapłaty",
      "co musi zawierać pozew, żeby sąd nadał mu bieg",
      "kiedy sąd odrzuca apelację z przyczyn formalnych",
      "jak zaskarżyć czynność komornika",
    ],
  },
  {
    slug: "kodeks-pracy",
    skrot: "KP",
    nazwa: "Kodeks pracy",
    publikator: "Dz.U. 1974 nr 24 poz. 141",
    wstep:
      "Reguluje stosunek pracy: nawiązanie, treść, zmianę i rozwiązanie umowy, czas pracy, " +
      "wynagrodzenie, urlopy oraz odpowiedzialność stron. Większość sporów sądowych z tego " +
      "zakresu dotyczy sposobu rozwiązania umowy.",
    dzialy: [
      { nazwa: "Stosunek pracy", opis: "Umowa o pracę, jej rodzaje, zmiana warunków, rozwiązanie." },
      { nazwa: "Wynagrodzenie i świadczenia", opis: "Wynagrodzenie za pracę, odprawy, ochrona wynagrodzenia." },
      { nazwa: "Czas pracy i urlopy", opis: "Normy czasu pracy, nadgodziny, urlop wypoczynkowy." },
      { nazwa: "Obowiązki i odpowiedzialność", opis: "Obowiązki stron, odpowiedzialność porządkowa i materialna, mobbing." },
    ],
    kluczowe: [
      { jednostka: "art. 30", tytul: "Rozwiązanie umowy o pracę", o_czym: "Sposoby rozwiązania i wymóg wskazania przyczyny przy wypowiedzeniu umowy bezterminowej." },
      { jednostka: "art. 45", tytul: "Wypowiedzenie nieuzasadnione", o_czym: "Roszczenia pracownika: przywrócenie do pracy albo odszkodowanie." },
      { jednostka: "art. 52", tytul: "Rozwiązanie bez wypowiedzenia z winy pracownika", o_czym: "Przesłanki i termin miesięczny na złożenie oświadczenia." },
      { jednostka: "art. 183a", tytul: "Zakaz dyskryminacji", o_czym: "Równe traktowanie w zatrudnieniu i rozkład ciężaru dowodu." },
    ],
    pytania: [
      "jakie przyczyny wypowiedzenia sąd uznaje za nieuzasadnione",
      "kiedy rozwiązanie umowy bez wypowiedzenia jest wadliwe",
      "co musi wykazać pracownik dochodzący mobbingu",
      "w jakim terminie odwołać się od wypowiedzenia do sądu pracy",
    ],
  },
  {
    slug: "kodeks-rodzinny-i-opiekunczy",
    skrot: "KRO",
    nazwa: "Kodeks rodzinny i opiekuńczy",
    publikator: "Dz.U. 1964 nr 9 poz. 59",
    wstep:
      "Reguluje małżeństwo, stosunki majątkowe małżonków, pochodzenie dziecka, władzę " +
      "rodzicielską, alimenty i opiekę. Sprawy z tego zakresu są zwykle najbardziej " +
      "obciążające dla stron i najczęściej wymagają pomocy pełnomocnika.",
    dzialy: [
      { nazwa: "Małżeństwo", opis: "Zawarcie, prawa i obowiązki małżonków, rozwód i separacja." },
      { nazwa: "Ustroje majątkowe", opis: "Wspólność ustawowa, rozdzielność, podział majątku wspólnego." },
      { nazwa: "Rodzice i dzieci", opis: "Pochodzenie dziecka, władza rodzicielska, kontakty." },
      { nazwa: "Obowiązek alimentacyjny", opis: "Zakres, kolejność zobowiązanych, zmiana wysokości." },
    ],
    kluczowe: [
      { jednostka: "art. 23", tytul: "Prawa i obowiązki małżonków", o_czym: "Wspólne pożycie, wzajemna pomoc, współdziałanie dla dobra rodziny." },
      { jednostka: "art. 56", tytul: "Przesłanki rozwodu", o_czym: "Zupełny i trwały rozkład pożycia oraz przesłanki negatywne." },
      { jednostka: "art. 133", tytul: "Obowiązek alimentacyjny rodziców", o_czym: "Wobec dziecka, które nie jest w stanie utrzymać się samodzielnie." },
      { jednostka: "art. 138", tytul: "Zmiana wysokości alimentów", o_czym: "Żądanie zmiany przy zmianie stosunków." },
    ],
    pytania: [
      "jak sąd ustala wysokość alimentów na dziecko",
      "kiedy sąd orzeka rozwód z winy jednej ze stron",
      "jak dzieli się majątek wspólny po rozwodzie",
      "kiedy można żądać podwyższenia alimentów",
    ],
  },
  {
    slug: "kodeks-karny",
    skrot: "KK",
    nazwa: "Kodeks karny",
    publikator: "Dz.U. 1997 nr 88 poz. 553",
    wstep:
      "Określa, jakie czyny są przestępstwami i jakie grożą za nie kary. Część ogólna " +
      "reguluje zasady odpowiedzialności, część szczególna — poszczególne typy czynów.",
    dzialy: [
      { nazwa: "Zasady odpowiedzialności", opis: "Wina, formy stadialne i zjawiskowe, okoliczności wyłączające odpowiedzialność." },
      { nazwa: "Kary i środki karne", opis: "Katalog kar, dyrektywy wymiaru, warunkowe zawieszenie." },
      { nazwa: "Przestępstwa przeciwko mieniu", opis: "Kradzież, przywłaszczenie, oszustwo, zniszczenie mienia." },
      { nazwa: "Przestępstwa przeciwko osobie i rodzinie", opis: "Uszczerbek na zdrowiu, znęcanie się, niealimentacja." },
    ],
    kluczowe: [
      { jednostka: "art. 156", tytul: "Ciężki uszczerbek na zdrowiu", o_czym: "Typy kwalifikowane naruszenia czynności narządu ciała." },
      { jednostka: "art. 207", tytul: "Znęcanie się", o_czym: "Znęcanie fizyczne lub psychiczne nad osobą najbliższą." },
      { jednostka: "art. 286", tytul: "Oszustwo", o_czym: "Doprowadzenie do niekorzystnego rozporządzenia mieniem." },
      { jednostka: "art. 9", tytul: "Umyślność i nieumyślność", o_czym: "Kiedy czyn jest popełniony umyślnie, a kiedy nieumyślnie." },
    ],
    pytania: [
      "kiedy oszustwo różni się od niewywiązania się z umowy",
      "jak sąd ocenia znęcanie się nad członkiem rodziny",
      "kiedy przedawnia się karalność przestępstwa",
      "co odróżnia kradzież od przywłaszczenia",
    ],
  },
  {
    slug: "kodeks-postepowania-administracyjnego",
    skrot: "KPA",
    nazwa: "Kodeks postępowania administracyjnego",
    publikator: "Dz.U. 1960 nr 30 poz. 168",
    wstep:
      "Reguluje postępowanie przed organami administracji: wszczęcie sprawy, dowody, " +
      "decyzję, odwołanie i wznowienie postępowania. Reguluje też terminy, których " +
      "przekroczenie przez organ ma własne skutki.",
    dzialy: [
      { nazwa: "Zasady ogólne", opis: "Praworządność, prawda obiektywna, czynny udział strony, zaufanie do organów." },
      { nazwa: "Postępowanie", opis: "Wszczęcie, dowody, rozprawa, zawieszenie, umorzenie." },
      { nazwa: "Decyzje i odwołania", opis: "Elementy decyzji, odwołanie, decyzja organu drugiej instancji." },
      { nazwa: "Weryfikacja rozstrzygnięć", opis: "Wznowienie postępowania, stwierdzenie nieważności, uchylenie decyzji." },
    ],
    kluczowe: [
      { jednostka: "art. 7", tytul: "Zasada prawdy obiektywnej", o_czym: "Obowiązek dokładnego wyjaśnienia stanu faktycznego." },
      { jednostka: "art. 10", tytul: "Czynny udział strony", o_czym: "Prawo wypowiedzenia się co do zebranych dowodów." },
      { jednostka: "art. 104", tytul: "Załatwienie sprawy decyzją", o_czym: "Kiedy organ rozstrzyga sprawę co do istoty." },
      { jednostka: "art. 129", tytul: "Odwołanie", o_czym: "Termin i tryb wniesienia odwołania od decyzji." },
    ],
    pytania: [
      "kiedy decyzja administracyjna jest nieważna",
      "jaki jest termin na odwołanie od decyzji organu",
      "kiedy organ musi uzasadnić decyzję",
      "co zrobić, gdy organ nie załatwia sprawy w terminie",
    ],
  },
];

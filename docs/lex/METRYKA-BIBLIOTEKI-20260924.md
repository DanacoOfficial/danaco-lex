# Metryka biblioteki źródeł — pomiar z 24.09.2026

Pomiar, nie naprawa: w bibliotece niczego nie zmieniono. Każda liczba ma polecenie, które ją
przelicza (rozdział 6). Biblioteka nie zmieniła się od 21.09.2026 — żaden plik ani katalog nie
ma daty zmiany późniejszej niż 22.09.

## 1. Odpowiedź krótka

- **Liczba plików się zgadza.** Jest 5 453 127 plików `.txt`, tyle samo co 21.09, co do sztuki
  w każdej gałęzi.
- **Forma plików się zgadza.** Każdy plik poza jednym ma metryczkę, znacznik treści i nazwę
  wedle wzoru. Poza biblioteką nie leży żaden materiał źródłowy prawa.
- **Liczba plików to nie liczba dokumentów.** Około 250 tys. plików powtarza dokument, który
  biblioteka już ma: ta sama treść w dwóch–trzech plikach albo plik z samą tezą obok pliku
  z pełną treścią tej samej pozycji. Zasada „jeden dokument = jeden plik” nie jest dotrzymana.
- **Pod pozycją stoi właściwy dokument — ale często z wadą.** W odczytanej próbce 351 plików
  dokument inny, niż obiecuje nazwa, stał w 9 (około 3 %). Wadę innego rodzaju miało 145 plików
  (około 41 %): metryczka niezgodna z treścią 45, treść niekompletna albo z doklejoną sąsiednią
  pozycją 30, zły katalog sądu 26, nieczytelny tekst 16, zły rodzaj dokumentu 14, obcy język 14.
  Próbka jest warstwowa (po 13–14 plików z każdej kategorii), więc odsetek dotyczy kategorii,
  nie całej biblioteki — wady skupiają się w małych i starych zbiorach. Kontrola plik po pliku
  potwierdziła te grupy na całości: akty pocięte po stronie numeru zamiast po pozycji, pliki
  Sądu Najwyższego nazwane sygnaturą sądu niższego, teksty skonsolidowane UE, orzeczenia
  ETPCz bez polskiej treści, ucięte i sklejone treści.
- **Czego sprawdzić się nie da:** zgodności z wydawcą. Wykazy wydawców skasowano 21.09,
  pobierania są wstrzymane — świadkiem jest sama treść pliku i, częściowo, baza zastana.

## 2. Jak sprawdzano

1. **Liczenie z dysku** — `kontrola/drzewo_zrodel.py`: liczba plików w każdej gałęzi,
   rozszerzenia.
2. **Forma plik po pliku** — `kontrola/umowa_biblioteki.py`, `kontrola/kontrola_skladu.py`,
   `kontrola/straznik_zrodel.py`: metryczka, znacznik treści, wzór nazwy, brak dowiązań,
   nic źródłowego poza biblioteką.
3. **Zawartość plik po pliku** — nowa kontrola `kontrola/tozsamosc_plikow.py`. Dla każdego
   z 5 453 127 plików sprawdza, czy nazwa, metryczka i treść mówią o tym samym dokumencie:
   dla aktów rok, pozycję i tytuł (tytuł z metryczki szukany w nagłówku treści), dla
   orzeczeń sygnaturę, datę i sąd (instancja z kodu repertorium w sygnaturze), dla
   komentarzy numer artykułu. Do tego język treści, zepsute znaki, „$” zamiast „§”,
   znaczniki HTML i odcisk treści każdego pliku — ta sama treść pod dwiema nazwami.
   Czytelność mierzy `kontrola/slownikowosc_tresci.py`: jaki udział wyrazów w treści to
   wyrazy ze słownika zebranego z tekstów urzędowych samej biblioteki.
4. **Odczyt próbki** — 351 plików wylosowanych z każdej kategorii (po 13–14 z każdego
   publikatora i każdej instancji, 30 z dzienników wojewódzkich i interpretacji). Każdy plik
   przeczytany wedle jednej listy: czy to ten dokument, czy to właściwy rodzaj, czy po polsku
   i czytelny, czy kompletny, czy metryczka zgadza się z treścią. Próbka po 13–14 plików daje
   rząd wielkości, nie dokładny odsetek.
5. **Drugi świadek: baza zastana** — `kontrola/pliki_orzeczen.py`,
   `kontrola/rozjazd_sklad_baza.py`, `kontrola/zgodnosc_galezi.py`,
   `kontrola/rozjazd_organu.py`, `kontrola/akty_bez_oznaczen.py`. Świadek niepełny: baza
   powstała z tych samych źródeł, więc potwierdza spójność, nie prawdziwość.

Wszystkie kontrole z punktów 1, 2 i 5 dały dziś te same liczby co 21.09.

## 3. Metryka gałąź po gałęzi

### Akty prawne — 2 035 863 plików

Kontrola plik po pliku nie ma żadnej uwagi do 98,3 % plików dzienników wojewódzkich,
98,5 % plików UE, 96,1 % Dz.U. i 96,4 % M.P. Odczyt próbki znalazł więcej, bo widzi wady,
których automat nie mierzy (akt ucięty, doklejona sąsiednia pozycja, zgubiona tabela):
wady w 42 plikach ze 114.

**Dziennik Ustaw — 97 794 plików.** Próbka: wady w 8 z 14.
- 18 962 plików z lat 1918–2009 zawiera początek sąsiedniej pozycji (numer pozycji
  i rodzaj innego aktu w środku treści); 6 995 plików dzieli z innym plikiem identyczną
  treść — ta sama strona numeru stoi pod dwiema albo trzema pozycjami. Od 2010 r. tej wady
  nie ma.
- 1 471 plików z tekstem nieczytelnym (mniej niż 60 % wyrazów słownikowych) i 8 493
  z wyraźnymi usterkami rozpoznania skanu (60–80 %) — niemal wyłącznie roczniki sprzed 1990.
- 7 443 pliki mają w miejscu załącznika napis „patrz oryginał” — załącznik był grafiką.
- 6 727 ustaw i rozporządzeń nie oznacza jednostek w treści (znane od 21.09), 739 plików
  ma „$” zamiast „§”.

**Monitor Polski — 66 644 plików.** Próbka: wady w 7 z 14.
- 14 687 plików zawiera początek sąsiedniej pozycji, 7 472 dzieli identyczną treść
  z innym plikiem; część to cały numer dziennika pod jedną pozycją.
- 3 254 pliki nieczytelne i 12 424 z wyraźnymi usterkami rozpoznania — głównie roczniki
  sprzed 1990.

**Dziennik Urzędowy UE — 108 309 plików.** Próbka: wady w 4 z 14.
- 21 473 pliki to teksty skonsolidowane EUR-Lex (numer CELEX z zerem na początku i datą
  konsolidacji), z zastrzeżeniem „nie ma mocy prawnej”. Zasada 6 opisu biblioteki mówi,
  że tekst ujednolicony nie jest wydaniem — wydań Dziennika Urzędowego jest 86 836.
- 261 plików w innym języku niż polski, 1 035 plików dzieli treść z innym plikiem.

**Dzienniki urzędowe ministrów — 19 445 plików.** Próbka: wady w 7 z 14.
- 12 272 pliki mają metryczkę powieloną wewnątrz treści (drugi komplet pól i drugi wiersz
  `Treść:`) i nie mają wiersza `Oznaczenie`. Sama treść aktu jest w nich poprawna.

**Dzienniki urzędowe urzędów centralnych — 8 970 plików.** Próbka: wady w 9 z 14.
- 5 z 14 plików próbki urywa się dokładnie na końcu pierwszej strony PDF — w całej gałęzi
  tego nie policzono, a odsetek z próbki wskazuje na tysiące plików.
- 444 pliki z powieloną metryczką, 409 z „$” zamiast „§”, pliki UKE z oznaczeniem
  „Internetowy System Aktów Prawnych” zamiast dziennika urzędu.

**Dzienniki wojewódzkie — 1 723 281 plików.** Próbka: wady w 4 z 30.
- 13 764 pliki dzielą identyczną treść z innym plikiem (strona numeru pod kilkoma
  pozycjami), głównie roczniki sprzed 2012.
- 24 265 plików ma w metryczce zepsute polskie litery („uchwa³y”, „okrelenia”); w części
  z nich przedmiot w metryczce opisuje inny akt niż treść.
- 4 428 plików bez tytułu (przedmiotu) z metryczki w nagłówku treści, 477 nieczytelnych
  i 10 323 z usterkami rozpoznania, 444 ze znacznikami HTML, 397 z „$” zamiast „§”.
- W próbce: załączniki-tabele budżetowe zgubione (same nagłówki), gdy w PDF były grafiką.

**Samorządy zawodowe — 11 420 plików.** Próbka: wady w 3 z 14.
- 596 plików z „$” albo cyfrą („51.”, „81.”) zamiast „§”.

### Orzeczenia — 2 874 008 plików

- **Z treścią: 2 603 840 plików. Bez treści: 270 168** — 269 031 z samą tezą i 1 137 z samą
  metryczką. Opis biblioteki podaje 452 689 plików tezowych; reszta tej liczby przeszła
  21.09 do interpretacji podatkowych.
- **Kopie: 61 554 pliki** mają treść identyczną z innym plikiem tej samej pozycji. 46 814
  z nich to pliki bez numeru DanacoLex, których treść stoi już pod numerem; 10 646 to dalsze
  kopie bez numeru; 4 094 to dwa pliki z numerem pod tą samą sygnaturą. Osobno 10 413 plików
  spraw seryjnych (inna sygnatura, ta sama treść) — to postać opisana w opisie biblioteki.
- **Po odjęciu kopii zostaje około 2,54 mln odrębnych orzeczeń z treścią i około 0,27 mln
  pozycji z samą tezą albo metryczką.**

Kontrola plik po pliku, gałąź po gałęzi:
- **Sąd Najwyższy — 237 980.** 27 205 plików nosi w nazwie i metryczce sygnaturę sprawy
  sądu niższego („IV Pa 145/24”), a w treści jest orzeczenie SN („I PSK 588/26”).
  26 133 z nich to kopie plików, które leżą obok pod właściwą sygnaturą i numerem; 1 096
  to jedyny egzemplarz. Próbka: wady w 2 z 13.
- **NSA — 388 246.** 2 618 plików z sygnaturą w postaci WSA — część to nazwa sprawy
  I instancji, część to własne sygnatury NSA sprzed 2004 r. (ośrodki zamiejscowe), które
  wadą nie są; 315 z treścią krótszą niż 200 znaków. Próbka: wady w 6 z 13 — daty
  zaskarżonego wyroku w miejscu daty orzeczenia, same sentencje.
- **WSA — 1 610 898.** 3 082 pliki z sygnaturą NSA (orzeczenie NSA w katalogu WSA). Próbka:
  wady w 1 z 13; 5 plików to same sentencje wyroków oddalających, co jest dopuszczalne.
- **Sądy apelacyjne — 110 520, okręgowe — 279 336, rejonowe — 135 639.** Orzeczenia sądu
  okręgowego w katalogu rejonowych: 3 630; rejonowego i innych w katalogu okręgowych: 2 275;
  inna sygnatura w nagłówku treści niż w nazwie: 1 765. Próbka: wady w 7 z 13 w każdej
  z trzech, w większości metryczka (data pozwu albo zaskarżonego wyroku, „Rodzaj:
  zarządzenie” przy uzasadnieniu, ogólnik „Sąd powszechny”).
- **Szczebel nieustalony — 23 715.** 1 935 plików da się przypisać do szczebla z samej
  sygnatury. Próbka: szczebel ustalony z treści w 12 z 13.
- **Inne organy — 3 625.** 913 plików to według sygnatury sądy, w tym 662 Sąd Najwyższy
  (rewizje nadzwyczajne „III RN”, „III ARN”). Próbka: 13 z 13 to sądy.
- **ETPCz — 6 259.** 4 914 plików nie ma polskiej treści (4 352 po angielsku, 562 po
  francusku); 4 285 kończy się doklejonym skryptem strony Cloudflare. Próbka: 13 z 13 z wadą.
- **TSUE — 17 772.** 2 102 pliki niosą za wyrokiem doklejoną opinię rzecznika generalnego,
  82 są po angielsku. Próbka: wady w 5 z 13.
- **Trybunał Konstytucyjny — 12 000.** 1 628 plików z menu i stopką portalu („Twoja sesja
  wygasła”). Próbka: wady w 3 z 13.
- **KIO — 48 018.** Czysto. Próbka: wady w 1 z 13.
- 3 227 plików orzeczeń ma treść sklejoną z dwóch kanałów (znacznik „Treść z kanału”).

### Interpretacje podatkowe — 488 268 plików

- **Z treścią: 287 708. Z samą tezą: 200 560** — tego opis biblioteki nie podaje.
- **Kopie: około 181 800 plików.** 122 304 pliki z samą tezą leżą obok pliku z pełną treścią
  tej samej interpretacji (ta sama sygnatura i data), a 6 143 powtarzają inny plik z samą
  tezą. 52 517 plików bez numeru ma treść identyczną z plikiem z numerem — w większości
  pliki `bez-sygnatury_…`, których treść stoi już pod sygnaturą.
- **Po odjęciu kopii zostaje około 234 tys. odrębnych interpretacji z treścią i około 72 tys.
  pozycji z samą tezą.** W próbce 12 z 14 „tez” to pytanie wnioskodawcy albo samo hasło
  („Fakturowanie usług najmu”), nie teza.
- 114 531 plików (interpretacje eureki) nie ma w metryczce wiersza `DanacoLex`, a niesie
  `Identyfikator Danaco` — dawny numer eureki. Numer w nazwie pliku jest numerem bazy
  (sprawdzone: 222427252 to w `interpretacje_budowa.interpretacja` pozycja
  IPPB1/415-1024/11-2/IF), więc brakuje tylko wiersza w metryczce.
- Treść poprawna: w próbce wszystkie 16 plików z treścią to właściwa interpretacja
  właściwego organu.

### Komentarze — 8 049 plików

- 1 508 plików ma treść identyczną z innym plikiem tego samego artykułu, pod nazwiskiem
  innego autora tego samego komentarza (kodeks cywilny 870, k.p.c. 306, k.k. 221).
- 138 plików to wpis ze spisu treści zamiast komentarza (126 w prawie o prokuraturze:
  390 plików na 196 artykułów), 564 pliki nie mają numeru swojego artykułu w treści.
- Próbka: wady w 10 z 15 — poza powyższymi puste pola metryczki (rok, wydawnictwo),
  spłaszczone indeksy górne („Art. 7731” zamiast 773¹), doklejone nagłówki kolejnych
  jednostek.

### Linie orzecznicze — 1 115 plików

Czysto w kontroli i w próbce (8 z 8). Uwaga: 2 106 plików w
`pismiennictwo/komentarze-zrodlowe/legalis/` to dwa dalsze egzemplarze 1 053 z tych linii.

### Wzory pism — 95 plików

Czysto w kontroli i w próbce (4 z 4).

### Piśmiennictwo — 45 729 plików

- **Otwarte — 32 405.** 10 157 tekstów nie jest po polsku (9 309 po angielsku), 1 161 ma
  treść identyczną z innym plikiem. Próbka: 4 z 6 po angielsku.
- **Tezy — 10 909**, z tego 6 869 autotez „spoza bazy” policzonych modelem. Próbka: 4 z 4
  z nich niesie wyjście modelu nie do przyjęcia — zmyślone fakty, cudzy temat, własne uwagi
  modelu. Opis biblioteki mówi o autotezach „sprawdzonych ręcznie” — dla tego zbioru to
  nieprawda. Autotezy redakcji (3 559) w próbce czyste.
- **Komentarze źródłowe — 2 397**, z tego 2 106 to kopie linii orzeczniczych (wyżej).
- **Biuletyny SN — 17.** Czysto.

## 4. Co z tego wynika przed budową bazy

Wady, których budowa bazy sama nie naprawi, a które przeniosłyby się do niej:
1. **Kopie tego samego dokumentu** — około 250 tys. plików. Bez ich zdjęcia baza policzy te
   same orzeczenia i interpretacje po dwa–trzy razy.
2. **Pliki SN pod cudzą sygnaturą** — 27 205, z czego 26 133 to zwykłe kopie do zdjęcia,
   a 1 096 do przemianowania.
3. **Akty pocięte po stronie numeru** — Dz.U. i M.P. sprzed 2010 (około 33 tys. plików
   z początkiem sąsiedniej pozycji) i dzienniki wojewódzkie sprzed 2012 (13 764 pliki
   ze wspólną stroną). Treść pozycji trzeba wyciąć od nowa z tego, co jest.
4. **Teksty skonsolidowane UE** — 21 473 pliki, wbrew zasadzie 6 opisu biblioteki.
5. **Autotezy modelu „spoza bazy”** — 6 869 plików, w próbce wszystkie wadliwe.

Wady do rozstrzygnięcia przy budowie bazy, bez ruszania plików: instancja orzeczenia
z kodu repertorium (plik w złym katalogu sądu), metryczki z datą zaskarżonego orzeczenia
albo ogólnikiem „Sąd powszechny”, metryczki powielone w treści dzienników ministrów.

Wady, które zamyka tylko pobranie od wydawcy: polska treść ETPCz (dla większości wyroków
polskiego tłumaczenia nie ma w ogóle), pliki urzędów centralnych ucięte po pierwszej
stronie, załączniki-grafiki („patrz oryginał”), nieczytelne skany sprzed 1990, 6 727 aktów
bez oznaczeń jednostek.

## 5. Opis biblioteki a stan zmierzony

Zdania w `zrodla_biblioteka/README.md`, które pomiar podważa:
- „Jeden dokument = jeden plik” — około 250 tys. plików to powtórzenia.
- „452 689” plików orzeczeń z samą tezą — dziś 269 031 w orzeczeniach i 200 560
  w interpretacjach.
- `komentarze-zrodlowe/` to „źródłowe wydania komentarzy” — 2 106 z 2 397 to linie
  orzecznicze.
- Autotezy „sprawdzone ręcznie” — nie dotyczy 6 869 autotez „spoza bazy”.
- „Tekst ujednolicony nie jest wydaniem” — biblioteka niesie 21 473 teksty skonsolidowane UE.
- Pliki bez numeru DanacoLex to „materiał dociągnięty po ostatnim wczytaniu” (344 910
  orzeczeń, 295 249 interpretacji) — w orzeczeniach 46 814 z nich to kopie plików z numerem,
  a 10 646 kopie innych plików bez numeru; w interpretacjach 122 304 to pliki z samą tezą przy
  pozycji, która ma już pełną treść, a 59 456 to kopie. Nowego materiału jest około 287 tys.
  orzeczeń i około 113 tys. interpretacji.

## 6. Polecenia do przeliczenia

Wszystkie z katalogu projektu, wyniki w katalogu biegów (`baza/miejsca.py`).

- `python-lex kontrola/drzewo_zrodel.py` — liczba plików w gałęziach.
- `python-lex kontrola/umowa_biblioteki.py`, `python-lex kontrola/kontrola_skladu.py`,
  `python-lex kontrola/straznik_zrodel.py` — forma.
- `python-lex kontrola/tozsamosc_plikow.py` — zawartość plik po pliku (około 10 minut);
  wykaz wad `tozsamosc/WADY.tsv`, odciski treści `tozsamosc/ODCISKI.tsv`
  (kopie: pliki o tym samym odcisku).
- `python-lex kontrola/slownikowosc_tresci.py` — czytelność.
- `python-lex kontrola/pliki_orzeczen.py`, `python-lex kontrola/rozjazd_sklad_baza.py`,
  `python-lex kontrola/zgodnosc_galezi.py`, `python-lex kontrola/rozjazd_organu.py`,
  `python-lex kontrola/akty_bez_oznaczen.py` — zgodność z bazą zastaną.
- Pliki z samą tezą: `rg -c 'Treści nie ma u źródła' zrodla_biblioteka/<gałąź>`;
  teksty skonsolidowane UE: `fd -I 'DzUrzUE_\d{4}_0.*-\d{8}\.txt$' zrodla_biblioteka/akty`.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

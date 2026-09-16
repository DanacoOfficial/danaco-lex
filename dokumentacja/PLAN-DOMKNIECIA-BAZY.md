---
name: PLAN-DOMKNIECIA-BAZY
description: Plan wykonawczy domknięcia błędów, braków i luk bazy Danaco LEX — jedenaście pozycji otwartych, miary, bramki akceptacji, kolejność i koszt czasowy
product: Danaco LEX
version: 2.0.0
date: 15.09.2026
mark: w realizacji — wydanie drugie, po domknięciu rozbioru normy tezy
---

# Plan domknięcia bazy `lex`

| Pole | Wartość |
|---|---|
| Dokument | plan wykonawczy domknięcia wad bazy `lex` przed budową warstwy silników |
| Podstawa faktyczna | `kontrola/luki/REJESTR-LUK.json` — pomiar 15.09.2026, godz. 15:40 |
| Narzędzie pomiaru | `kontrola/rejestr_luk.py`, `kontrola/pokrycie_tresci_orzeczen.py` |
| Stan wyjściowy | 27 pozycji rejestru, **13 otwartych** (rozbiór normy tezy domknięty 15.09; cztery pozycje dołożone albo przepisane, żeby zaległość nie chowała się za granicą materiału, a miara nie stała na stałej wpisanej w zapytanie) |
| Warunek przejścia dalej | wszystkie pozycje o wadze **krytyczna** i **wysoka** domknięte albo świadomie odroczone decyzją Operatora |
| Co zmieniło wydanie drugie | trzy luki wektorowe nieobecne w wydaniu pierwszym, zmierzony koszt czasowy każdego biegu, rozpoznanie treści orzeczeń w źródłach (94,9 % pokrycia z korpusu), sprostowanie powodu braku tekstu aktów, zmierzony prawdziwy zakres rozbioru aktów |

## Spis treści

1. [Po co ten plan i co się w nim zmieniło](#1-po-co-ten-plan-i-co-się-w-nim-zmieniło)
2. [Stan zmierzony — jedenaście pozycji otwartych](#2-stan-zmierzony--jedenaście-pozycji-otwartych)
3. [Co domknięto i czego to nauczyło](#3-co-domknięto-i-czego-to-nauczyło)
4. [Etapy domknięcia](#4-etapy-domknięcia)
5. [Koszt czasowy — liczby zmierzone, nie szacowane](#5-koszt-czasowy--liczby-zmierzone-nie-szacowane)
6. [Bramki akceptacji](#6-bramki-akceptacji)
7. [Kolejność i zależności](#7-kolejność-i-zależności)
8. [Ryzyka i drogi odwrotu](#8-ryzyka-i-drogi-odwrotu)
9. [Co wymaga decyzji Operatora](#9-co-wymaga-decyzji-operatora)

## 1. Po co ten plan i co się w nim zmieniło

Baza `lex` stoi na produkcji i obsługuje zapytania, ale niesie wady z budowy:
część materiału jest pobrana i nierozebrana, część rozebrana i niepowiązana,
część powiązana wadliwie, a trzy duże zbiory stoją poza wyszukiwaniem po
znaczeniu. Dopóki te wady są otwarte, każdy silnik zbudowany nad bazą —
aktualizacja, wyszukiwanie, generowanie — powiela je dalej i utrwala.

Plan zamyka wady w kolejności ich wpływu na odpowiedź dawaną prawnikowi, a nie
w kolejności łatwości naprawy. Każdy etap ma miarę w rejestrze luk, wartość
graniczną i bramkę, której nie wolno obejść.

Zasada nadrzędna: **naprawa idzie do przodu, nie przez cofanie danych.** Kopia
cofnięcia jest warunkiem rozpoczęcia etapu, nie jego celem.

Wydanie drugie różni się od pierwszego w czterech miejscach:

1. **Trzy luki wektorowe.** Wydanie pierwsze ich nie miało, bo warstwa wektorowa
   powstała po jego napisaniu. Poza wyszukiwaniem po znaczeniu stoi 550 278
   jednostek, 908 464 tezy i 2 871 304 orzeczenia — czyli większość korpusu.
2. **Zmierzony koszt czasowy.** Każdy bieg ma tu liczbę godzin wyprowadzoną
   z pomiaru na tym serwerze, a nie z oszacowania. Bez tego nie da się ułożyć
   kolejności ani powiedzieć Operatorowi, na co czeka.
3. **Treść orzeczeń przestała być domysłem.** Wydanie pierwsze nazywało ją
   „granicą korpusu”. Pomiar pokazał, że to zaległość wczytania: materiał leży
   w źródłach, a ładowacz uruchomiono z przełącznikiem `--bez-tresci`.
4. **Sprostowany powód braku tekstu aktów.** Adnotacja `brak-w-eli` na 15 019
   aktach nie znaczyła, że tekstu nie ma w ELI — znaczyła tylko, że nie widzi go
   lokalna reguła. Po rozdzieleniu powodów poza zasięgiem źródła zostały **32 akty**.
5. **Zmierzony prawdziwy zakres rozbioru aktów.** Z 43 120 aktów bez jednostek
   30 666 to typy, które jednostek redakcyjnych nie mają. Właściwy zakres etapu
   to 12 454 akty, a ich wąskim gardłem jest jakość OCR-u, nie segmentator.

## 2. Stan zmierzony — jedenaście pozycji otwartych

Pomiar `kontrola/rejestr_luk.py` z 15.09.2026, godz. 15:40.

| Waga | Pozycja rejestru | Zmierzone | Granica | Etap |
|---|---|---:|---:|---|
| krytyczna | `orzeczenie-bez-tresci` | 2 871 304 | 0 | E6 |
| krytyczna | `orzeczenie-bez-tresci-z-kluczem` | 2 855 295 | 0 | E6 |
| krytyczna | `orzeczenie-bez-wektora` | 2 767 059 | 0 | E12 |
| krytyczna | `teza-bez-wektora` | 894 268 | 0 | E11 |
| krytyczna | `akt-z-jednostkami-bez-rozbioru` | 11 697 | 0 | E2 |
| niska | `akt-bez-jednostek-redakcyjnych` | 30 611 | — | E2 |
| wysoka | `akt-w-mocy-tekst-nie-wczytany` | 12 499 | 0 | E5 |
| średnia | `akt-w-mocy-tylko-skan` | 10 293 | — | E5 |
| średnia | `akt-w-mocy-tylko-brzmienie-oglaszane` | 2 488 | — | E5 |
| niska | `kolekcja-testowa-qdrant` | 180 086 | 0 | E9 |
| wysoka | `jednostka-bez-wektora` | 360 446 | 0 | E10 |
| wysoka | `akt-w-mocy-bez-tekstu` | 25 312 | 0 | E5 |
| wysoka | `orzeczenie-tresc-poza-baza` | 23 670 | 0 | E6 |
| wysoka | `orzeczenie-bez-sygnatury` | 651 | 0 | E8 |
| wysoka | `jednostka-bez-brzmienia` | 73 | 0 | E8 |
| średnia | `tekst-aktu-wadliwy` | 90 | 0 | E7 |

Pozycje mierzone informacyjnie, bez granicy — ich zakres rozstrzyga Operator,
nie sama naprawa: orzeczenia bez sądu dopasowanego do rejestru (506 506),
orzeczenia bez gałęzi prawa (381 782), orzeczenia bez daty (15 358), akty w mocy
bez rozbioru niezależnie od tekstu (50 056), normy tezy bez przypięcia (7 965).

### Rozkłady, których rejestr nie pokazuje

Sama liczba nie mówi, ile z niej waży. Rozkłady zmierzone przy układaniu tego planu:

**43 120 aktów z tekstem bez rozbioru** (E2) — wagę niesie mniejszość:

| Typ aktu | Sztuk | Średnio znaków |
|---|---:|---:|
| Postanowienie | 16 277 | 8 721 |
| Obwieszczenie | 6 510 | 10 752 |
| Uchwała | 6 237 | 8 824 |
| Komunikat | 3 253 | 3 287 |
| **Rozporządzenie** | **3 166** | 7 449 |
| Zarządzenie | 2 962 | 12 191 |
| Orzeczenie | 1 564 | 73 402 |
| **Ustawa** | **89** | 4 188 |

Prawnik powołuje wprost rozporządzenie i ustawę — to 3 255 aktów z 43 120.
Osobno: **1 564 pozycje typu „Orzeczenie” nie są aktami prawnymi**. To orzeczenia
Trybunału Konstytucyjnego, które weszły do tabeli aktów przez nierozpoznany sufiks
ELI — ta sama wada, którą opisuje pozycja 5a w `dokumentacja/NAPRAWY-DANYCH-BACKLOG.md`. Rozbierać ich nie
należy; należy je stamtąd wyprowadzić.

**25 312 aktów w mocy bez tekstu** (E5) — powody z bazy:

| Powód w kolumnie `brak_tekstu_powod` | Sztuk |
|---|---:|
| `brak-w-eli` | 15 019 |
| `tylko-skan` | 10 209 |
| `ocr-nieuzyteczny` | 84 |

Wśród nich 17 392 rozporządzenia i **631 ustaw obowiązujących**, w tym ustawa
budżetowa na rok 2026.

**651 orzeczeń bez znormalizowanej sygnatury** (E8) — NSA 483, TSUE 86, WSA 29,
KIO 18, SO 13, SR 8. Skupienie w NSA wskazuje na jedną regułę rozbioru, nie na
651 osobnych przypadków.

## 3. Co domknięto i czego to nauczyło

### E1. Adresowanie przepisu — domknięte

Regresja po przepięciu UPOL nie brała się z braku skrótów, lecz z tego, że rozbiór
podaje słownikowi frazę w przypadku zależnym. Warstwa rdzeni w
`uslugi/zapytania/skroty.py` sprowadza odmienione słowa do mianownika i do trzonu;
spór imienników rozstrzyga moc obowiązująca. Skróty robocze 31 aktów zastąpiono
postacią prawniczą. Bramka `uslugi/zapytania/test_skroty.py`: 21 prób, zero błędów.

### E3. Poziom ustępu — domknięte

Hierarchia miała artykuł, paragraf i punkt; ustępu nie miała wcale, mimo że
„art. 6 ust. 2” jest adresem, którego prawnik używa codziennie. Cięcie brzmień po
znaczniku ustępu wstawiło **106 578 ustępów w 26 566 artykułach**
(`dzienniki/METRYKA-ustepy.json`, bieg 15.09 godz. 15:05).

### E4. Rozbiór normy tezy — domknięte 15.09.2026

Bieg stał na 20 000 norm, a rejestr pokazywał 112 435 tez z normą bez rozbioru.
Pełny bieg `2026-09-15-b` dał **194 109 norm i 220 239 przypięć** (213 673 do
warstwy 1), a orzeczeń osiągalnych przez normę tezy jest **119 935**. Punkty
kontrolne z projektu: art. 398⁹ k.p.c. — 14 068 tez przy 11 548 orzeczeniach;
art. 233 k.p.c. — 8 462 tezy przy 8 269 orzeczeniach.

Ten etap wyszedł na jaw dopiero razem z **dwiema wadami samego pomiaru**, które
warto zapamiętać, bo obie tej samej rodziny:

1. **Rejestr luk mierzył pozycję złączeniem, które nigdy nie trafiało.**
   `norma_tezy.teza_id` niesie `teza.id`, a zapytanie łączyło je z `teza.nr`.
   Pozycja pokazywała pełną liczbę tez z normą niezależnie od tego, ile ich
   rozebrano — i przy dowolnym biegu nie mogła się domknąć. To ta sama klasa wady,
   którą weryfikacja S3 opisała słowami „klucz obcy to stare `id`, nie `danaco_id`”.
2. **Bramka akceptacji porównywała pełny bieg do liczb z próby.** Kontrola
   `--sprawdzenia` wymagała, żeby liczba orzeczeń mieściła się w paśmie jednego
   procenta wokół wartości zmierzonych przy 20 000 norm. Pełny bieg dał ich więcej
   — i bramka nazwała to błędem. Warunek zamieniono na dolną granicę: liczba
   orzeczeń ma nie **spaść**, wzrost jest celem biegu. Przy okazji poprawiono
   zapytanie `NOT IN %s`, którego psycopg 3 nie rozwija i które wywracało kontrolę
   błędem składni.

**Nauka na resztę planu: pozycja rejestru, która nie drgnęła po biegu, wymaga
sprawdzenia zapytania, zanim uzna się bieg za nieskuteczny.** Miara, której nikt
nie sprawdził, jest gorsza od braku miary, bo wygląda na dowód.

## 4. Etapy domknięcia

### E2. Rozbiór aktów w mocy na jednostki — 43 120

43 120 aktów obowiązujących ma pobrany tekst i ani jednej jednostki. Liczba
wygląda groźnie, ale pomiar z 15.09 pokazuje, że **większość z niej nie jest
zadaniem do wykonania**:

| Grupa | Sztuk | Co z tym zrobić |
|---|---:|---|
| Typy bez jednostek redakcyjnych — postanowienia, obwieszczenia, komunikaty, ogłoszenia, oświadczenia rządowe, umowy | 30 666 | nic; akt tej postaci nie dzieli się na artykuły ani paragrafy |
| Typy z jednostkami — rozporządzenie, ustawa, dekret, zarządzenie, uchwała | 12 454 | właściwy zakres etapu |
| w tym: tekst pochodzi ze skanu (`O`, `O-ocr`) | 12 361 | wymaga lepszego OCR-u, nie rozbioru |
| w tym: ELI ma lepszą postać tekstu (H/T/U) do pobrania | 127 | pobrać i rozebrać |
| 1 564 pozycje typu „Orzeczenie” | 1 564 | wyprowadzić z tabeli aktów — to orzeczenia TK |

**Wąskim gardłem nie jest ani rozbiór, ani OCR — była nim własna pagina aktu.**
Segmentator `baza/naprawy/16_segmentacja_aktow_w_mocy.py` ma bramki sprawdzone
dowodem na 6 392 aktach ze znaną prawdą: precyzja 99,57 %. Pierwszy bieg z 15.09
przepuścił 70 aktów, a 3 789 odesłał do kolejki ręcznej — z czego 943 z powodem
`w-tekscie-inny-akt`.

Obejrzenie tekstów tych aktów zamiast poprzestania na nazwie powodu pokazało, że
**tekst jest czytelny**, a przyczyną odrzutu jest żywa pagina wydawnictwa:
Dziennik Ustaw drukuje na każdej stronie nagłówek „Dziennik Ustaw Nr 196 —
14363 — Poz. 1299”, a wzorzec ochronny czyta człon „Poz. 1299” jako początek
innego aktu. Każdy akt dłuższy niż jedna strona wpadał w pułapkę własnego
nagłówka.

Poprawione 15.09: przed sprawdzeniem usuwana jest pagina z **własnym** numerem
pozycji aktu; pagina z cudzym numerem zostaje i nadal odrzuca.

Poprawka wymagała dwóch podejść. Pierwsze zdejmowało numer pozycji z paginy,
ale zostawiało pod nim wiersz „ROZPORZĄDZENIE MINISTRA…”, który sam pasuje do
wzorca ochronnego — liczba odrzutów nie drgnęła. Drugie zdejmuje cały blok
nagłówka naraz: paginę, numer pozycji w osobnym wierszu i wiersz z rodzajem
aktu wersalikami.

| | pierwszy bieg | po poprawce 1 | po poprawce 2 |
|---|---:|---:|---:|
| aktów przepuszczonych | 70 | 400 | **742** |
| jednostek wstawionych | 200 | 1 244 | **2 285** |
| odrzut `w-tekscie-inny-akt` | 943 | 543 | **201** |
| precyzja bramki | 99,56 % | 99,57 % | **99,57 %** |

W ostatniej partii 242 rozporządzenia — materiał powoływany wprost.

Skąd się bierze pozostałe 11 697. Segmentator bada tylko część z nich — dwa
wyłączenia zastane w zapytaniu o kandydatów zdejmują większość:

| Grupa | Aktów | Co pokazał pomiar |
|---|---:|---|
| `MP` sprzed 2000 — wyłączone z kandydatów | 6 411 | **354 przeszłyby bramki**; reszta to brak znacznika i sygnał N6 |
| tekst postaci `O-ocr` — wyłączony z kandydatów | 2 239 | kilkadziesiąt by przeszło; przeważa brak znacznika i sygnał N6 |
| w kandydatach, odrzucone przez bramki | 3 047 | rozkład niżej |

Żadne z tych wyłączeń nie ma w kodzie zapisanego uzasadnienia, ale **zdejmowanie
ich nie ma sensu** — rozkład 354 aktów `MP` sprzed 2000, które przeszłyby bramki,
rozstrzyga sprawę:

| Typ | Aktów | Co to jest |
|---|---:|---|
| Zarządzenie | 229 | nadanie orderów i krzyży zasługi, 1930–1939 |
| Uchwała | 122 | uchwały Rady Państwa o nadaniu odznaczeń, 1952–1953 |
| Rozporządzenie | 3 | zmiany nazw miejscowości, 1947–1948 |

Po dwie–pięć jednostek każdy. Prawnik takiego aktu nie powołuje, a koszt
zbudowania dla nich zbioru kontrolnego przewyższa wartość materiału. Wyłączenie
zostaje; komentarz z liczbami przy nim tłumaczy, czego się nie traci.

Osobno warto odnotować, czego zdjęcie wyłączenia **i tak by nie dało**: czterech
wyroków Trybunału Konstytucyjnego z 1998 r. znalezionych w tej puli. Odpadają one
na typie (`Orzeczenie`), nie na roku — to ta sama sprawa, co 1 564 orzeczenia TK
stojące w tabeli aktów.

Co zostaje w kolejce ręcznej po poprawce:

| Powód odrzutu | Aktów | Czy to wada |
|---|---:|---|
| brak znacznika `§`/`Art.` | 1 970 | **nie** — uchwała o powołaniu członka komisji nie dzieli się na paragrafy |
| sygnał z biegu N6 (numeracja, nagłówki w cytatach) | 800 | do zbadania — jedyna grupa, która może jeszcze dać jednostki |
| `w-tekscie-inny-akt` | 201 | **tak** — prawdziwy przeciek; DU/2002/1202 niesie w środku „1203 OBWIESZCZENIE PREZESA RADY MINISTRÓW”, czyli pozycję następną w tym samym numerze Dziennika |
| numeracja nierosnąca, restart, znacznik z literą, pozostałe | 76 | do zbadania |

Bramka: precyzja rozbioru ≥ 98 % na próbie ręcznej (bramka istniejąca mierzy
99,56 %); żaden akt typu „Orzeczenie” nie dostaje jednostek; pozycja
`akt-w-mocy-z-tekstem-bez-jednostek` spada do liczby aktów typów bez jednostek
redakcyjnych, a nie do zera.

### E5. Teksty aktów w mocy — 25 312

Wydanie pierwsze mówiło o „biegu pobrania po ELI”. Dwa pomiary z 15.09 pokazały,
że ani „pobranie”, ani „po ELI” nie było tu właściwym słowem.

**Pomiar pierwszy — adnotacja `brak-w-eli` była fałszywie ujemna.**
`powod_braku()` w `baza/ladowanie/akty_tekst.py` wyprowadzała ją z lokalnego pola
`postacie_w_rejestrze`: każdy zestaw postaci inny niż `{O}` albo `{O, W}` lądował
w `brak-w-eli`, także wtedy, gdy rejestr wykazywał `H`. Sprawdzenie pięciu aktów
z tej grupy w API ELI: wszystkie mają `textHTML: true` i HTML od 4,9 do 118 kB.

**Pomiar drugi — ale postać `H` jest odrzucana świadomie.** Nagłówek
`akty_tekst.py` mówi wprost: „baza zastana stała na `H` i pokazywała Kodeks
cywilny w brzmieniu z 1964 r.”. `H` to brzmienie z dnia ogłoszenia, więc przy
akcie nowelizowanym pokazywałoby stan sprzed nowelizacji. Zakaz jest słuszny —
ale **dotyczy wyłącznie aktów nowelizowanych**. Przy akcie nienowelizowanym
brzmienie ogłoszone i obowiązujące to ten sam tekst, a wtedy `H` jest materiałem
zaległym, nie materiałem złym.

Naprawione 15.09: pięć wartości powodu zamiast trzech (kod, schemat i `CHECK`
w bazie), skrypt `baza/naprawy/19_powod_braku_tekstu.py` z kopią cofnięcia
w `naprawy.powod_braku_20260915`.

| Powód | Aktów | Co to znaczy |
|---|---:|---|
| `nie-wczytano` | **12 499** | akt nienowelizowany, rejestr ma tekst — **zaległość wczytania** |
| `tylko-skan` | 10 209 | rejestr zna wyłącznie obraz — zadanie dla OCR-u |
| `tylko-brzmienie-oglaszane` | 2 488 | akt nowelizowany, jest tylko `H` — wziąć nie wolno |
| `ocr-nieuzyteczny` | 84 | OCR przeszedł, jakość poniżej progu |
| `brak-w-eli` | 32 | naprawdę nie ma czego wziąć — **granica źródła** |

**Pliki już są na dysku.** Z 14 988 aktów, przy których rejestr wykazuje postać
tekstową, **14 314 ma pobrany plik HTML** w `zrodla/01-akty-prawne/eli-sejm-html`
(39 109 plików w całym katalogu), 12 ma plik poniżej 2 kB, a 662 nie ma wcale.
Etap nie jest więc biegiem pobrania — jest biegiem wczytania, z pobraniem 662
pozycji jako czynnością poboczną.

> **Metodyka pomiaru.** Pierwsza próba dostępności sprawdzała sam kod HTTP
> i dała 30/30 — ELI odpowiada `200` z pustym ciałem, gdy tekstu w danej postaci
> nie ma. Dostępność mierzy się rozmiarem pobranej treści, nie kodem odpowiedzi.

**Wykonane 15.09 — narzędzie gotowe, czeka na kopię.** Reguła doboru postaci
rozszerzona o `H` na końcu kolejności (`U → T → O → O-ocr → H`), przyjmowaną
wyłącznie przy akcie nienowelizowanym: stała `ELI_SEJM_HTML`, `kandydaci_h()`
z warunkiem `czy_nowelizowany` i progiem 2 kB na plik, `_z_html()` składający
tekst z jednostek redakcyjnych przez semantyczny parser
`pozyskiwanie/eli-sejm/parsuj_eli_html.py`. Sprawdzian etapu przepisany:
warunek „postać H nie wchodzi nigdy” zastąpiono warunkiem „H tylko przy akcie
nienowelizowanym”, bo pilnuje właściwej rzeczy.

Bieg na sucho: **19 146 aktów dostaje tekst z postaci `H`, zero przy akcie
nowelizowanym**; aktów z tekstem 91 309 → 110 362; wszystkie cztery sprawdziany
etapu przechodzą. Liczba jest wyższa niż 12 499, bo obejmuje też akty już
nieobowiązujące.

Do zrobienia: uruchomić `akty_tekst.py --tryb wstaw` **po zdjęciu migawki**;
dobrać 662 brakujące pliki HTML; dla 10 293 pozycji obrazowych — tor PDF z OCR.

Bramka: pozycja `akt-w-mocy-tekst-nie-wczytany` zeruje się; żaden akt
nowelizowany nie dostaje tekstu postaci `H`; wskaźnik trafień nie spada.

### E6. Treść orzeczeń — 2 871 304

Największa luka bazy i jedyna, która zmienia odpowiedź w każdym zapytaniu:
`orzecznictwo.orzeczenie.tresc` jest pusta dla wszystkich orzeczeń, więc
wyszukiwarka nie sięga do uzasadnienia, a jedynym materiałem tekstowym są tezy.

Wydanie pierwsze nazywało to „granicą korpusu”. **To zaległość wczytania, i to
w całości.** Wykaz ładowano poleceniem `orzeczenia_wykaz.py --bez-tresci`
(`dzienniki/orzeczenia-wykaz.json`, bieg 15.09 godz. 3:19), a ładowacz ma tryb
`--tylko-tresc`, który dopina treść do wierszy już wstawionych, bez `TRUNCATE`
i bez kasowania tez kaskadą.

Pomiar `kontrola/pokrycie_tresci_orzeczen.py --pelny` rozszerzony 15.09 o tor
korpusu — największy i jedyny obejmujący wszystkie organy:

| Tor źródłowy | Pozycji z treścią | Dopasowanych do bazy |
|---|---:|---:|
| **`korpus`** | **2 703 934** | **2 424 022** |
| `portal-ms-tresc` | 459 188 | 367 154 |
| `standardyprawa` | 171 371 | 159 649 |
| `bez-pliku-zrodlowego` | 131 660 | 17 101 |
| `standardyprawa-z-bazy` | 8 216 | 8 182 |

**Sam korpus pokrywa 2 424 022 z 2 555 612 orzeczeń bez treści — 94,9 %.**
Rozkład po organach pokazuje, że to nie jest pokrycie jednego sądu:

| Organ | Wierszy | Dopasowanych |
|---|---:|---:|
| WSA | 1 468 131 | 1 398 107 |
| NSA | 307 617 | 301 751 |
| SN | 203 454 | 199 920 |
| SO | 160 855 | 157 763 |
| sądy powszechne (zbiorczo) | 144 503 | 143 348 |
| SA | 94 238 | 92 301 |
| SR | 37 105 | 36 781 |
| KIO | 22 094 | 22 075 |
| TK | 10 374 | 10 372 |
| TSUE | 3 925 | 3 588 |

Osobno: 198 254 interpretacje w korpusie nie dopasowały się do żadnego wiersza —
i tak być powinno, bo decyzją Operatora interpretacje stoją poza sześcioma
komponentami bazy.

**Potwierdzenie z drugiej strony.** Pomiar pokrycia dopasowuje po sygnaturze
i dacie; ładowacz dopasowuje inaczej — po starym `id` przez
`mapa-id-danaco.tsv` (3 181 383 pary), czyli dokładnie. Bieg próbny
`orzeczenia_wykaz.py --tryb na-sucho --tylko-tresc --probka 40000` dał
**40 000 treści z korpusu na 40 000 pozycji wykazu**. Dwie niezależne metody
dopasowania zgadzają się co do jednego: materiał jest.

**Objętość.** Średnia długość treści w korpusie to 23 413 znaków (próba 2 134
orzeczeń z sześciu roczników). Dla 2,42 mln orzeczeń daje to rzędu **57 GB
tekstu surowego**; po kompresji TOAST rząd wielkości przyrostu bazy to 15–20 GB
wobec dzisiejszych 20 GB. Na dysku jest 366 GB wolnego — miejsce nie jest
przeszkodą, ale rozmiar kopii zapasowej i czas jej wykonania urosną dwukrotnie.

**Warunek uruchomienia.** To jest największy pojedynczy zapis do bazy
produkcyjnej w całym planie i wymaga migawki zdjętej przed biegiem — dokładnie
tej, którą buduje warstwa silników (`dokumentacja/PLAN-SILNIKOW-LEX.md`,
rozdz. 6). Bieg partiami po torze, z liczbą znaków w dzienniku po każdej partii.

Osobno: 23 670 orzeczeń z adnotacją `tresc-jeszcze-niepobrana`. Nazwa adnotacji
jest myląca — pomiar istnienia plików wskazanych w wykazie v4 pokazuje, że
**20 311 z nich leży już w `zrodla/`**: TSUE 14 094 z 14 094 oznaczonych, ETPCz
6 217 z 9 576. Pobrać trzeba 3 359 pozycji ETPCz; resztę wczytać. Do tego 35 321
orzeczeń Portalu leży w `zrodla/03-orzecznictwo/portal-ms-brakujace`
i czeka na włączenie.

Bramka: `orzeczenie-bez-tresci` spada poniżej 150 000 (reszta to pozycje spoza
pokrycia torów), wczytane orzeczenia mają niezerowe `znakow_tresci`, a wskaźnik
trafień nie spada.

### E7. Teksty wadliwe — z 987 zostaje 90

987 aktów niesie wadę `najlepszy-tekst:*` — zaślepka HTML, bełkot OCR, zła
diakrytyka. Pomiar z 15.09 pokazał, że **wada opisuje historię wyboru, nie stan
bazy**. Pole `najlepszy_tekst` z wykazu ładowacz jawnie pomija („złączenie
powstaje od nowa”), więc wada mówi o postaci, której w bazie nie ma.

Stan rzeczywisty tych 987 aktów:

| Postać tekstu w bazie dziś | Aktów | Średnio znaków |
|---|---:|---:|
| `O-ocr` | 789 | 10 782 |
| `O` | 67 | 28 935 |
| `U` | 26 | 29 160 |
| `T` | 15 | 29 927 |
| **bez tekstu** | **90** | — |

Luką jest 90 aktów bez tekstu, nie 987. Pozycja rejestru mierzy teraz stan bazy,
a liczbę nieaktualnych wad przeniesiono do osobnej pozycji informacyjnej
`wada-tekstu-nieaktualna` — wada do sprzątnięcia, nie tekst do naprawy.

Sposób dla 90: tor PDF z OCR, a dla pozostałości — `brak_tekstu_powod`.

### E8. Sygnatury i jednostki bez brzmienia — 651 i 73

651 orzeczeń bez znormalizowanej sygnatury skupia się w NSA (483 z 651). Pierwsza
hipoteza — jedna wadliwa reguła rozbioru — **nie potwierdziła się**: sprawdzenie
pięciu rekordów w korpusie pokazało, że pole `sygnatura` jest tam puste u źródła.
To orzeczenia NSA z lat 1988–1992, ogłoszone bez sygnatury. Domknięcie tej pozycji
do zera wymagałoby wymyślenia sygnatury, więc jej nie domykamy — pozycja dostaje
opis „granica materiału”, a nie zadanie.

73 jednostki bez brzmienia domyka ponowne cięcie tekstu aktu macierzystego.

### E10–E12. Wektory — 550 278 jednostek, 908 464 tezy, 2 871 304 orzeczenia

Wyszukiwanie po znaczeniu obejmuje dziś 90 043 jednostki i 155 039 aktów.
Poza nim stoi **większość korpusu**: 360 446 jednostek w mocy i nieuchylonych,
894 268 tez i 2 767 059 orzeczeń. Kolekcja `lex_tezy_v1` stoi pusta jako znacznik
zajętego zakresu, `lex_orzeczenia` nie istnieje.

Liczby są tu niższe niż w wydaniu pierwszym, bo pozycje rejestru mierzą teraz
**różnicę wobec liczby punktów odczytanej z Qdranta** i liczą wyłącznie byty,
które do kolekcji wejdą: jednostki w mocy i nieuchylone, tezy bez duplikatów
i bez wstrzymanych decyzją 35, orzeczenia bez duplikatów. Poprzednia postać
odejmowała stałą 90 043 wpisaną w zapytanie — miara stała w miejscu niezależnie
od tego, ile punktów naprawdę było w kolekcji.

Kolejność jest wymuszona zależnością: **E12 nie ma sensu przed E6** — wektor
orzeczenia liczy się z jego treści, a treści w bazie nie ma. E11 (tezy) można
liczyć od razu, bo tezy mają tekst.

Dla każdego zbioru bieg jest ten sam: etykieta krótka (`buduj_etykiety_v2.py`,
decyzje 28/37/38), policzenie BGE-M3 przez ONNX (`licz_wektory_onnx.py`, okno 128),
zasilenie kolekcji (`zasil_qdrant.py`), kontrola (`kontrola_wektorow.py`).

### E9. Postać wektora przepisu — decyzja Operatora

Pomiar z 15.09: rozdzielenie etykiety na osobny wektor numeru, aktu i tytułu
działa tak samo lub lepiej niż jedna długa etykieta (fraza @5: 72,5 % wobec 69,8 %;
tytuł dosłownie 94,7 % wobec 91,3 %). Po decyzji: przeliczenie wektorów, podmiana
`lex_przepisy` i skasowanie kolekcji testowych `lex_przepisy_rozczl`
i `lex_przepisy_trzy` (po 90 043 punkty każda).

## 5. Koszt czasowy — liczby zmierzone, nie szacowane

Bez tej tabeli nie da się ułożyć kolejności ani powiedzieć, na co czeka Operator.

**Pomiar tempa wektorów na tym serwerze** (BGE-M3, ONNX Runtime, okno 128,
24 rdzenie, obciążenie tła ~1,7):

| Wątków `intra_op` | Etykiet na sekundę |
|---:|---:|
| 4 | 27,4 |
| **8** | **45,5** |
| 16 | 37,9 |
| 24 | 41,3 |

Skalowanie wewnątrz jednej sesji nasyca się przy ośmiu wątkach — powyżej tempo
spada. Wniosek dla biegów masowych: **trzy procesy po osiem wątków**, nie jeden
proces na dwudziestu czterech.

| Etap | Pozycji | Tempo | Czas biegu |
|---|---:|---|---:|
| E10 wektory jednostek | 360 446 | 45,5/s (etykieta krótka) | 2,2 h |
| E11 wektory tez | 894 268 | **21,4/s** (etykieta do 600 znaków) | 11,6 h |
| E12 wektory orzeczeń | 2 767 059 | ≤ 21,4/s | ≥ 36 h |

**Tempo zależy od długości etykiety, nie tylko od maszyny.** 45,5 etykiety na
sekundę zmierzono na etykietach przepisu — krótkich, po kilkadziesiąt znaków.
Etykieta tezy ma do 600 znaków i bieg z 15.09 daje na niej **21,4 na sekundę**,
czyli dokładnie o połowę mniej. Liczby dla orzeczeń trzeba więc czytać jako
górną granicę tempa, nie jako przewidywanie.

**Zrównoleglenie tu nie pomaga i to też jest zmierzone.** Do skryptu dołożono
podział na plastry (`licz_wektory_onnx.py <zbiór> <wątki> <okno> N/i`, sklejenie
`scal_plastry.py`) i uruchomiono bieg tez w trzech procesach po osiem wątków.
Wynik: 7,8 + 7,6 + 8,7 = **24,1 etykiety na sekundę łącznie**, wobec 21,4 przy
jednym procesie. Trzy procesy zajęły 23 z 24 rdzeni, żeby dołożyć trzynaście
procent — bieg jest ograniczony przepustowością pamięci, nie liczbą rdzeni.

Wniosek wykonawczy: **liczyć jednym procesem po osiem wątków.** Reszta maszyny
zostaje wolna, a różnica w czasie biegu jest w granicach godziny. Plastry zostają
w narzędziu, bo przydadzą się, gdyby liczenie szło na kilku maszynach — ale na
tej jednej nie ma po co ich używać.

Zastrzeżenie do E12: liczby zakładają **jedną etykietę na orzeczenie**. Orzeczenie
jest długie — jeśli wejdzie do wektora całą treścią ciętą na okna, liczba wektorów
urośnie kilkukrotnie, a z nią czas. Postać etykiety orzeczenia jest osobną decyzją
i trzeba ją podjąć **przed** biegiem, nie w jego trakcie.

Pozostałe etapy są ograniczone tempem źródła albo wejściem-wyjściem, nie
procesorem: E5 i E6 pobierają z ELI i z serwisów sądowych w oknie nocnym,
E2 czyta 43 120 tekstów o średniej 9 tys. znaków (rzędu 400 MB — minuty, nie godziny).

## 6. Bramki akceptacji

Bramka jest sprawdzalna maszynowo albo jej nie ma. Etap uznaje się za domknięty,
gdy spełnione są łącznie cztery warunki:

1. pozycja rejestru luk osiąga wartość graniczną (`kontrola/rejestr_luk.py`),
2. **zapytanie mierzące tę pozycję zostało sprawdzone na znanym przypadku** —
   warunek dopisany po wadzie z E4, gdzie miara nie trafiała w klucz i nie mogła
   się domknąć przy żadnym biegu,
3. wskaźnik trafień nie spada w żadnym zestawie o więcej niż punkt procentowy
   wobec pomiaru z 15.09 (`kontrola/wskaznik_trafien.py`),
4. walidacja budowy nie zgłasza nowego werdyktu czerwonego
   (`baza/walidacja/walidacja_budowy.py`).

Warunek trzeci jest bramką odwrotu: etap, który domyka lukę i psuje wyszukiwanie,
jest cofany, a nie tłumaczony.

## 7. Kolejność i zależności

Kolejność zmieniła się wobec wydania pierwszego w dwóch miejscach, oba
z powodu pomiaru, a nie z powodu namysłu: E6 okazało się zaległością wczytania
(a nie granicą korpusu), więc idzie wysoko; E2 okazało się zależne od jakości
tekstu (a nie od segmentatora), więc schodzi za OCR.

| Kolejność | Etap | Zależy od | Dlaczego |
|---|---|---|---|
| 1 | E5 rozdzielenie powodów braku tekstu | — | **wykonane 15.09** — zła adnotacja przekłamywała miarę całego etapu |
| 2 | E6 pomiar pokrycia torów źródłowych | — | **wykonane 15.09** — rozstrzygnęło, że treść jest w źródłach |
| 3 | E4 rozbiór normy tezy | E1 | **wykonane 15.09** — 194 109 norm, 220 239 przypięć |
| 4 | **E6 wczytanie treści orzeczeń** | migawka produkcyjna | 2,42 mln orzeczeń; największa zmiana odpowiedzi w całym planie |
| 5 | E5 wczytanie 12 499 tekstów aktów | 1 | pliki są na dysku; pobrać trzeba 662 |
| 6 | E5/E7 OCR 10 293 aktów obrazowych i 987 tekstów wadliwych | 5 | ten sam tor, ta sama ścieżka co bieg N8/N9 |
| 7 | E2 zbadanie 800 sygnałów z N6 i 543 odrzutów `w-tekscie-inny-akt` | — | po poprawce paginy to jedyne, co jeszcze może dać jednostki |
| 8 | E2 wyprowadzenie 1 564 orzeczeń TK z tabeli aktów | — | niezależne; dotyczy też pozycji 5a wykazu zaległych napraw |
| 9 | E11 wektory tez | — | tezy mają tekst, nie czekają na E6 |
| 10 | E8 sygnatury i jednostki bez brzmienia | 5, 7 | mierzalne dopiero po biegach głównych |
| 11 | E10 wektory jednostek | 7 | liczenie przed rozbiorem byłoby pracą do powtórzenia |
| 12 | E9 postać wektora przepisu | 11, decyzja | przeliczenie i sprzątnięcie kolekcji testowych |
| 13 | E12 wektory orzeczeń | 4, decyzja o postaci etykiety | wektor orzeczenia liczy się z treści, której dziś nie ma |

**Warunki dla kroku 4.** Wczytanie treści orzeczeń to największy pojedynczy
zapis do produkcji w całym planie — rzędu 57 GB tekstu surowego. Muszą go
poprzedzić dwie rzeczy, w tej kolejności: **przycinanie archiwum dziennika
przedzapisu** (15.09 archiwum urosło do 71 GB w trzynaście godzin i zostało
skasowane ręcznie; zapis tej wielkości da WAL rzędu dziesiątek gigabajtów)
oraz **migawka produkcyjna**. Nie wolno go uruchomić przed jednym ani drugim. To domyka warstwa silników
(`dokumentacja/PLAN-SILNIKOW-LEX.md`, rozdz. 6), więc oba plany spinają się
właśnie tutaj: silnik migawki jest warunkiem wykonania kroku 4 tego planu.

## 8. Ryzyka i drogi odwrotu

| Ryzyko | Skutek | Droga odwrotu |
|---|---|---|
| Bieg masowy zamyka tabelę na produkcji | usługa zapytań stoi | zmiany partiami i `CREATE INDEX CONCURRENTLY`; nigdy `ALTER … GENERATED` na tabeli w użyciu |
| **Druga sesja pracuje na tym samym klastrze** | zapisy się przeplatają, jedna ze stron cofa pracę drugiej | ciężkie zapisy tylko po uzgodnieniu; przed biegiem sprawdzić, czy nie trwa `pg_dump` ani restart klastra |
| Segmentacja wstawia jednostki błędnie | fałszywe adresy w wynikach | próg precyzji 98 % przed wczytaniem; kopia cofnięcia w schemacie `naprawy` |
| Wczytanie treści orzeczeń zwiększa bazę kilkukrotnie | brak miejsca, dłuższe kopie | 45 GB źródeł to rząd wielkości przyrostu; sprawdzić miejsce przed biegiem, bieg partiami po torze |
| Pobranie ze źródła obciąża API | odcięcie dostępu | ograniczenie tempa, bieg w oknie nocnym |
| Domknięcie luki psuje wskaźnik trafień | gorsza odpowiedź mimo pełniejszych danych | bramka trzecia z rozdz. 6 — etap cofany |
| Miara pozycji nie trafia w klucz | luka wygląda na otwartą albo domkniętą wbrew stanowi | warunek drugi bramki — sprawdzenie zapytania na znanym przypadku |

## 9. Co wymaga decyzji Operatora

| Sprawa | Na czym polega | Czego potrzeba |
|---|---|---|
| **Wczytanie treści orzeczeń** | 2,42 mln orzeczeń, rzędu 57 GB tekstu surowego, baza rośnie z 20 GB do rzędu 40 GB | zgoda na największy zapis planu **po** zdjęciu migawki produkcyjnej; wydłuży się czas kopii |
| Postać etykiety orzeczenia | jedna etykieta na orzeczenie czy treść cięta na okna | rozstrzyga koszt E12: 5,9 h wobec kilkudziesięciu godzin |
| Postać wektora przepisu (E9) | jedna etykieta czy trzy osobne wektory | pomiar wskazuje trzy; decyzja uruchamia przeliczenie i sprzątnięcie kolekcji testowych |
| OCR 10 293 aktów obrazowych | bez tego E2 stoi na 12 361 aktach, a E5 na 10 209 | zgoda na bieg OCR; ścieżka sprawdzona na 1 110 aktach w biegu N8/N9 |
| 1 564 „orzeczenia” w tabeli aktów | wyprowadzić do orzecznictwa czy oznaczyć i zostawić | dotyczy też pozycji 5a wykazu zaległych napraw |
| Orzeczenia bez sądu (506 506) i bez gałęzi (381 782) | pozycje bez granicy w rejestrze | bez decyzji o zakresie nie da się nazwać ich domkniętymi |

### Czego ten plan nie obiecuje

Trzy liczby z rejestru nie zejdą do zera i nie należy tego planować:

- `akt-w-mocy-z-tekstem-bez-jednostek` nie zejdzie poniżej rzędu 30 000, bo tyle
  jest aktów typów, które jednostek redakcyjnych nie mają;
- `akt-w-mocy-bez-tekstu` nie zejdzie poniżej 32, bo tylu aktów rejestr ELI nie
  zna w żadnej postaci tekstowej;
- `orzeczenie-bez-tresci` nie zejdzie poniżej rzędu 130 000, bo tyle orzeczeń
  nie dopasowało się do żadnego z pięciu zmierzonych torów źródłowych;
- `orzeczenie-bez-sygnatury` nie zejdzie do zera, bo 483 z 651 to orzeczenia NSA
  z lat 1988–1992, które w źródle mają puste pole sygnatury;
- `akt-z-jednostkami-bez-rozbioru` nie zejdzie o 354 akty `MP` sprzed 2000, bo to
  zarządzenia i uchwały o nadaniu odznaczeń, których rozbiór nie ma odbiorcy.

Granica w rejestrze luk jest dla nich zapisana jako zero i tak zostaje — po to,
żeby różnica była widoczna i nazwana, a nie po to, żeby ją kiedyś osiągnąć.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group

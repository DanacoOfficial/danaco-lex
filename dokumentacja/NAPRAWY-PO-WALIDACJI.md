# Naprawy po walidacji rozdz. 15 — 15.09.2026

Walidacja `bazy/WALIDACJA-20260915.json` z 03:43 dała **5 kontroli czerwonych** i wstrzymała
publikację. Ten dokument spisuje, co z nich zostało naprawione i czym.

## Kontrole czerwone

| Kontrola | Stan | Czym naprawione |
|---|---|---|
| `pismiennictwo.teza` + kolejka ręczna = 1 107 478 | **naprawione** | odzysk 20 785 tez portalowych (`03_tezy_portal_odzysk.py`) + 199 014 pozycji odłożonych w kolejce (`07_kolejka_tez_odlozonych.py`); 908 464 + 199 014 = 1 107 478 |
| autotezy wstrzymane z numerem DanacoLex | **naprawione** | `06-autotezy-bez-numeru.sql` — 446 pozycji bez numeru, rejestr rodzaju `autoteza` ma 46 521 |
| numer DanacoLex rodzaju `autoteza` (nadmiar 446) | **naprawione** | jak wyżej |
| graf — przesłanka krawędzi w bazie | **nieaktualne** | `orzecznictwo.cytowanie` ma dziś kolumny `przeslanka` i `do_rankingu` (63 548 krawędzi z przesłanką) |
| gałęzie prawa niezatwierdzone | **zielone** | słownik v3 zatwierdzony wpisem 46 rejestru decyzji — sesja sąsiednia powołuje się tam na warunkowe upoważnienie Operatora; ta sesja flagi nie ustawiała |

**Walidacja powtórzona po naprawach (15.09 05:00): zielonych 65, czerwonych 0, opisanych 3,
pomiarów 10 — warunek publikacji spełniony.** Raport: `dokumentacja/WALIDACJA-BAZY.md`.
Dwa oczekiwania w `kontrola/walidacja_budowy.py` poszły za stanem po naprawach: tezy bez postaci
112 448 → 0 i tezy wczytane 887 679 → 908 464.

## Pięć zadań ze zlecenia

### 1. Linie budowane wg decyzji 44–45

Ładowacz `pismiennictwo_03_linie_budowane.py` przeszedł — w bazie stoi **552 351 linii
budowanych** i 4 842 045 wiązań, z tego 4 833 167 z miernikiem dopasowania i 4 268 363
rankingowych; ugruntowanych linii **40 096**.

Brakowało tytułu: kolumna `tytul` jest NOT NULL, a wsad miał puste pole, więc wszystkie
552 351 wierszy miały pusty tytuł i linia nie dawała się pokazać w wynikach. `01-linie-tytuly.sql`
składa tytuł z adresu przepisu i sygnatury orzeczenia, wokół którego linia powstała:

    art. 89 UGH — linia wokół II GPS 1/16 (NSA, 2016-05-16)      8 737 cytowań, ugruntowana
    art. 15 PPSA — linia wokół II FPS 8/09 (NSA, 2010-02-15)     8 290 cytowań, ugruntowana

Przy okazji z orzeczenia wiodącego wchodzi `dziedzina`, a z jednostki redakcyjnej `zagadnienie`.
Linii bez tytułu: **0**. Dla 2 313 linii przy aktach bez skrótu adresem jest oznaczenie jednostki
(„art. 99 DU/2025/636 — linia wokół …”).

Uwaga na marginesie, poza zakresem tej naprawy: tytuł powtarza oznaczenie jednostki ze źródła,
a źródło spłaszcza indeks górny — art. 393³ k.p.c. występuje jako „art. 3933 KPC”.

### 2. Autotezy bez `postac`

112 448 wierszy `pismiennictwo.teza` o pochodzeniu `autoteza-ai-baza` (89 360) i `autoteza-gpu`
(23 088) miało `postac` pustą, bo więz `teza_postac_check` dopuszcza tylko `teza`
i `fragment-uzasadnienia`.

Rozstrzygnięcie: autoteza jest **zdaniem normatywnym wygenerowanym z uzasadnienia**, nie
cytatem z niego — więc `postac = 'teza'`. Więzu nie rozszerzamy: proweniencję niesie kolumna
`pochodzenie` i nie ma powodu dublować jej w `postac`. Wierszy bez postaci: **0**.

### 3. 219 799 tez, które nie weszły do bazy

Rozbiór odłożonych z `dzienniki/tezy-wczytanie.json`:

| powód | ile | co z tym |
|---|---:|---|
| `pozycja-interpretacyjna-poza-wykazem-orzeczen` (Eureka) | 198 240 | interpretacja podatkowa nie jest orzeczeniem i nie wchodzi do sześciu komponentów — **zostaje poza bazą**, w kolejce ręcznej z powodem |
| `teza-bez-orzeczenia` | 21 559 | ładowacz wiązał tezy portalu wyłącznie przez `portal_id` wykazu v4; gdy wykaz go nie niósł, teza wypadała mimo obecnego orzeczenia |

Druga droga — para (sygnatura znormalizowana, data) wskazująca **dokładnie jedno** orzeczenie:

    dopasowane          20 785
    wieloznaczne           593
    brak dopasowania       181

20 785 tez wczytanych z flagą `odzysk-po-sygnaturze` i własnym numerem DanacoLex.
Tabela tez: **908 464**. Reszta (199 014) stoi w `wspolne.kolejka_reczna` z powodem, więc
równanie walidacji zamyka się co do sztuki.

**Stan tezy orzeczeń przeliczony** (`tezy_stan.py`, zapis tylko wierszy, których stan się zmienia):

| stan | przed | po |
|---|---:|---:|
| `z-teza` | 27 283 | **47 298** |
| `z-autoteza` | 89 582 | 89 511 |
| `bez-tezy` | 2 754 439 | 2 734 495 |

Warunek `z-teza` wprost wyklucza pochodzenie autotez — bez tego, po nadaniu autotezom
`postac = 'teza'`, wchłonąłby je wszystkie. Skrypt zgłasza trzy „błędy” własnych sprawdzeń;
żaden nie jest regresją: rachunek na plikach nie zna tez dowiązanych po sygnaturze, a progi
„rząd 150 tys.” i „rząd 200 tys.” pochodzą z planu i źródła nigdy ich nie osiągały.

### 4. Etykiety wektorowe

**Zrobione — obie kolekcje stoją na etykietach v2.**

| kolekcja | punktów | stan |
|---|---:|---|
| `lex_przepisy` | **90 043** | etykiety v2 + 37 odzyskanych po naprawie deduplikacji |
| `lex_akty` | **155 039** | etykiety v2 **identyczne** z v1 dla wszystkich 155 039 aktów — wektory bez zmian |

Rozwinięcie nazwy aktu przestało zależeć od słownika 287 skrótów: `buduj_etykiety_v2.py` dokłada
`akty_zrodlo` i `akty_aliasy` (42 985 par) oraz mapę głów łańcucha tekstów jednolitych
(164 434 klucze).

| | v1 | v2 |
|---|---:|---:|
| etykiet przepisów | 62 358 | **90 043** |
| różnych nazw aktu w członie 2 | 3 212 | **4 167** |

Przepisy zwektoryzowała sesja sąsiednia: przeliczyła tylko etykiety nowe względem v1
(39 195) i 37 odzyskanych, po tym jak znalazła wadę deduplikacji v2 — grupowanie po treści
etykiety zderzało jednostki dwóch różnych rozporządzeń o tej samej nazwie „w sprawie …”.

**Akty nie wymagały przeliczenia.** Porównanie etykieta po etykiecie: v2 różni się od v1
wyłącznie polami metadanych, tekst etykiety jest ten sam we wszystkich 155 039 aktach.
Bieg liczący je od nowa został zatrzymany po sprawdzeniu, zanim zjadł trzy godziny procesora.

Dwie rzeczy z tego etapu warte zapamiętania:

* **ONNX Runtime zamiast PyTorcha** na procesorze: 7,1 wobec 18,6 etykiety/s przy tych samych
  czterech wątkach, wynik identyczny (cosinus 1,0) — `licz_wektory_onnx.py`;
* **okno 128 tokenów** jest konwencją kolekcji i toru zapytań; biegi uruchomione z oknem 192
  zatrzymano, a ich częściowe wyjście leży jako `wektory-*-okno192-porzucone.f32`.

### 5. GIN, naprawy N5/N6/N8/N9/S4/S5, rozdz. 15

**GIN.** Kolumny `tsv` w bazie nie było w ogóle. Indeksy powstają **po wyrażeniu**
`to_tsvector('polski', …)` — tabeli nie ruszają, budują się równolegle i same się utrzymują.
Warunek: usługa zapytań musi składać to samo wyrażenie co do znaku.

| indeks | tabela | czas budowy |
|---|---|---:|
| `teza_tsv` | `pismiennictwo.teza` | 2:12 |
| `brzmienie_tsv` | `akty.brzmienie` | 5:07 |
| `autoteza_tsv` | `pismiennictwo.autoteza` | 0:13 |
| `komentarz_tsv` | `pismiennictwo.komentarz` | 1:02 |
| `linia_tsv` | `pismiennictwo.linia` | 0:09 |
| `akt_tekst_tsv` | `akty.akt_tekst` | odrzucony przy pierwszym podejściu |

`akt_tekst_tsv` przerwał się na dokumencie 1 285 656 B: `tsvector` nie przyjmuje dłuższego
niż 1 048 575 B. Indeks obejmuje pierwszy milion znaków aktu — dalej są już tylko końce
załączników.

**Ranking wymagał jednak kolumny.** Indeks wyrażeniowy odpowiada na „czy pasuje”, ale
`ts_rank_cd` musi dostać tsvector, więc przy samym wyrażeniu PostgreSQL rozbiera tekst drugi
raz, w czasie zapytania: pomiar dał **7,3 s** na 2 000 brzmień. Dlatego `akty.brzmienie`
(922 MB tekstu), po którym porządkuje tor pełnotekstowy, dostaje kolumnę `tsv` z indeksem
nad kolumną.

**Pierwsze podejście zamknęło brzmienia dla usługi na 27 minut i zostało przerwane.**
`ALTER TABLE … ADD COLUMN … GENERATED ALWAYS AS … STORED` przepisuje stertę jednym wątkiem
pod `AccessExclusiveLock`, a potem przebudowuje wszystkie indeksy tabeli — łącznie z GIN po
wyrażeniu, czyli drugi raz rozbiera Hunspellem każdy tekst. Przez cały ten czas żadne zapytanie
nie mogło przeczytać brzmienia; w kolejce zamków stało osiem sesji. Po 27 minutach bez widoku na
koniec polecenie przerwano — wycofanie jest natychmiastowe, usługa odpowiedziała od razu.

**Drugie podejście bez zamykania tabeli** (`baza/indeksy/11_tsv_brzmienia_online.py`):
zdjęcie indeksu po wyrażeniu `CONCURRENTLY`, kolumna zwykła (zmiana katalogu, ułamek sekundy),
wyzwalacz utrzymujący ją przy zapisie, wypełnienie partiami po 5 000 wierszy w ośmiu
połączeniach i `CREATE INDEX CONCURRENTLY`. Wypełnienie 673 751 brzmień trwa około trzech
minut, a usługa przez cały czas odpowiada.

`pismiennictwo.teza` kolumny nie dostaje: tezy dochodzą do wyniku przy orzeczeniu, nie jako
trafienia rankingowane, a indeks po wyrażeniu `teza_tsv` wystarcza do pytania „czy pasuje”.
Pełne teksty aktów i tytuły też zostają przy indeksach wyrażeniowych.

**Tor pełnotekstowy usługi był martwy** — i po ożywieniu wymagał jeszcze dwóch poprawek. `TorPelnotekstowy._szukaj_pg` pytał o kolumnę
`akty.jednostka.szukajka`, której w bazie nie ma — każde zapytanie opisowe odpadało
z `pominieto: pełnotekstowy niedostępny` i wynik składał sam tor wektorowy. Tor przepisany
na brzmienia z rankingiem po kolumnie `tsv`.

Surowe `ts_rank_cd` wynosiło na szczyt ustawy nowelizujące i artykuły „(uchylony)”. Ranking
ustawiono na próbie zapytań opisowych: słowa przez LUB z premią za komplet, miara dzielona
przez długość, tylko brzmienie obowiązujące, bez aktów zmieniających, akt ze skrótem i akt
w mocy wyżej.

Złączenie torów (RRF) rozdzielało tę samą jednostkę na dwie pozycje, bo tor wektorowy zwraca
identyfikator punktu Qdranta bez numeru DanacoLex, a pełnotekstowy — `akty.jednostka.id`.
Klucz jednostki to teraz (ELI, numer kanoniczny). Po tej zmianie jednostka znaleziona przez
oba tory idzie na górę, a to jest cała wartość RRF:

    „przedawnienie roszczeń majątkowych”   art. 117, 120, 118 k.c., art. 292 k.p.
    „zasiedzenie nieruchomości w dobrej wierze”   art. 172, 292, 304 k.c.
    „wypowiedzenie umowy najmu lokalu”   art. 692, 679 k.c.

Usługa :8713 uruchomiona ponownie z tym kodem. Przy pierwszym restarcie wyszło, że
złożenie odpowiedzi (zmiana sąsiedniej sesji, jeszcze niezatwierdzona) czyta kolumnę
`orzecznictwo.orzeczenie.cytowan`, której w bazie nie było — każde zapytanie kończyło się
błędem 500. Kolumna została dołożona w tej samej postaci, w jakiej zakłada ją skrypt tamtej
sesji (`integer NOT NULL DEFAULT 0`, zmiana katalogu), więc jej bieg ją rozpozna i wypełni.

**N5 — gałęzie prawa.** Wczytane `orzeczenia-galezie-v3.jsonl`: **321 211 przypisań**,
pokrycie gałęzią **97,89 %** (bez gałęzi zostaje 60 571 — nierozpoznane kody izb SN i SOKiK
oraz 516 orzeczeń NSA bez sygnatury).

**N6 — pełna segmentacja.** Agent N6 zastrzegł, że produktu **nie wolno wczytać w całości**:
plik postaci `O` bywa zakresem stron z kilkoma pozycjami Dziennika, więc część jednostek
należy do sąsiedniej pozycji. Wczytany został podzbiór, którego to zastrzeżenie nie dotyczy
(`baza/naprawy/09_n6_jednostki_bezpieczne.py`):

| filtr | aktów odpadło |
|---|---:|
| akt ma już jednostki w bazie | 6 629 |
| wady numeracji (restart, nieciągłość, indeks górny) | 24 215 |
| data aktu nie pada w nagłówku tekstu | 2 151 |
| tekst z OCR | 394 |
| Monitor Polski sprzed 2000 r. (skany z warstwą tekstu) | 5 580 |
| w tekście jednostki zaczyna się nagłówek innego aktu | 5 583 |
| **wczytane** | **6 523 akty · 29 987 jednostek · 29 914 brzmień** |

Dwa ostatnie filtry dołożyła próbka: w skanie MP/1958/127 § 2 wchłonął początek następnego
zarządzenia, choć numeracja się nie zrestartowała. Po zaostrzeniu próbka ośmiu losowych aktów
nie pokazała cudzego tekstu. Brzmienia mają `pewnosc = 'n6-segmentacja-pelna'`; 73 jednostki
bez brzmienia (akt uchylony nie później niż wszedł w życie) stoją w kolejce ręcznej.
Jednostek w bazie: 374 584 → **404 571**. Reszta N6 czeka na przycięcie tekstu `O`
do granicy pozycji Dziennika.

**N8 — parser nowelizacji.** 27,49 % naniesionych operacji. Wąskim gardłem nie jest tekst
bazowy, tylko lokalizacja adresata w akcie zmieniającym. Nic do wczytania.

**N9 — odzyskane teksty aktów.** 1 173 akty z werdyktem „zysk” wczytane do `akty.akt_tekst`
(`08_teksty_n9.py`).

**S4 poz. 5a — 318 aktów „z wyrokiem TK”.** Zgłoszenie mówiło o podmienionym tekście.
Sprawdzenie na danych pokazało co innego:

| typ pozycji rejestru | ile |
|---|---:|
| Orzeczenie (wyrok TK ogłoszony w Dz.U.) | 244 |
| Uchwała TK w sprawie wykładni | 58 |
| Obwieszczenie Prezesa TK o utracie mocy | 16 |

To pozycje Dziennika Ustaw, które **same są** rozstrzygnięciami Trybunału — tytuł zgadza się
z treścią co do jednego. Skasowanie tekstu zabrałoby aktowi jego własną treść, więc **nic nie
kasujemy**; pozycje dostają wadę `pozycja-orzecznicza-w-rejestrze-aktow`, żeby nie udawały
aktów normatywnych. Jednostek redakcyjnych mają pięć.

**S5 — klauzula ↔ orzeczenie.** Materiał leży w `zrodla/90-poza-baza/klauzule/` — poza sześcioma
komponentami, w bazie nie ma i nie ma mieć tabeli klauzul. Sufit źródeł automatycznych
wyczerpany (1 693 z 7 463 klauzul z wyrokiem); dalej tylko wniosek do SOKiK — decyzja Operatora.

## Kopia i pomiar

**Kopia zapasowa, pokolenie 2** — `/danaco/kopie/danaco-lex/20260915T050227Z/`: 20,32 GiB
w 55 plikach, błędów brak. Zrzut bazy spójny (skrypt doczekał pięciu minut ciszy ładowania),
32 tabele z danymi, migawki obu kolekcji Qdrant. Po zrzucie `VACUUM (ANALYZE)` na tabelach,
które naprawy przepisały.

**Pomiar warstwy zapytań** (`uslugi/zapytania/KONTROLA-ZAPYTAN.md`):

| | wynik |
|---|---|
| rozbiór zapytania | 7/7 |
| trafienie adresowane | 4/4 (przed poprawką etykiet 0/4) |
| trafienie opisowe | 4/6 |
| mediana zapytania opisowego | **92,9 ms** — w budżecie planu 90–120 ms |
| złożenie RAG na jednostkę | 4,4 ms |

Budżet opisowy dotrzymany dopiero po trzech poprawkach toru pełnotekstowego, bo to on, a nie
zanurzenie zapytania, zjadał czas (tor wektorowy ~40 ms): kandydat musi mieć dwa znaczące
słowa zapytania, indeks GIN jest częściowy — tylko brzmienia obowiązujące — a próg długości
czyta rozmiar składowany zamiast rozpakowywać tekst. Pojedyncze zapytanie: 880 ms → 1–365 ms.

Dwa chybienia opisowe to kolejność, nie brak: „odpowiedzialność za szkodę wyrządzoną z winy
własnej” daje art. 122 k.p., 416 k.c. i 415 k.c. z wynikami RRF różnymi o 0,0003;
„jazda samochodem po pijanemu” daje art. 87 k.w., a pomiar oczekuje kodeksu karnego.

## Znalezione przy okazji, poza zakresem

* **Dwie jednostki tego samego artykułu.** W k.p.c. stoją obok siebie `424^4` i spłaszczone
  `4244`; w k.c. numer ma daszek (`449^9`), w k.p.c. bywa spłaszczony (`3933`). RRF liczy
  już byt raz na tor, ale dubel w `akty.jednostka` zostaje do rozstrzygnięcia w rozdz. 5.
* **Złożenie odpowiedzi podaje ten sam numer DanacoLex dla różnych artykułów** (art. 117,
  220, 484 i 679 k.c. — `0171112995`). To objaw rozjazdu adresów trwałych opisanego
  w `STAN-BUDOWY.md`; sesja sąsiednia ma na to `baza/napraw_adresy_jednostek.py`.
* **Restart usługi odsłonił niezatwierdzoną zmianę złożenia** sesji sąsiedniej, która czyta
  `orzecznictwo.orzeczenie.cytowan` — kolumna dołożona pustą, wypełni ją
  `baza/naprawy/10_budzet_zlozenia.py` tamtej sesji.

## Zostaje dla Operatora

1. **Wniosek do SOKiK** o wyroki do 4 126 klauzul niedozwolonych.
2. **Regeneracja 446 autotez** wstrzymanych błędem gałęzi — wymaga uchylenia decyzji 33 i poda.
3. **Klucz RunPod** wklejony na czacie — do unieważnienia.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

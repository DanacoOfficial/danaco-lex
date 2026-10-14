# Dziennik zmian — Danaco LEX

Ślad zmian kodu i opisów trzyma git i ten plik. Biblioteka źródeł jest poza gitem — ślad jej
zmian to kopie sprzed zmiany z `MANIFEST.tsv` w katalogu biegów (`zdjete/<data>-<powód>/`)
i ten plik. Katalogu z rejestrami w projekcie nie ma (decyzja Operatora z 21.09.2026).

## 07.10.2026

**Obsługa zapytań — poprawki z audytu (weryfikacja, obszar 1).** Treść bazy bez zmian.

- `most/api_lex_v2.py`, `most/repo_prawa_v2.py`: spis i nawigacja jednostek aktu (`/akt_spis`,
  `/akt_nawigacja`, repozytorium `/akty/{skrot}`, `/struktura/{skrot}`) układane liczbowo
  (`kolejnosc_naturalna`): kolumna `akty.jednostka.pozycja` jest ułożona jak tekst
  (29 → 3 → 30 → 300) we wszystkich kodeksach, więc nawigacja podawała złych sąsiadów.
  Akt z numeracją inną niż arabska zostaje w kolejności z bazy.
- `most/api_lex_v2.py`: `znajdz_akt` — gdy brak dokładnego trafienia albo trafiony jest tylko akt
  uchylony, rozstrzyga słownik skrótów usługi zapytań: „Konstytucja RP” i „Konstytucja” dawały
  „nie odnaleziono aktu” albo Konstytucję MOP, „Konstytucja Rzeczypospolitej Polskiej” —
  konstytucję z 1921 r.
- `most/api_lex_v2.py`, `most/repo_prawa_v2.py`: połączenie z PostgreSQL zamykane po każdym
  żądaniu (po serii 300 żądań zostawało 40 bezczynnych połączeń przy `max_connections` 100);
  kolejka nasłuchu 128 zamiast 5 także w `uslugi/zapytania/usluga.py` (przy 32 równoczesnych
  klientach jądro zrywało połączenia).
- Kopie sprzed zmian: `*.przed-audytu-20261007` obok plików.

**Obsługa zapytań — runda 2 weryfikacji (obszar 1).** Treść bazy bez zmian.

- `uslugi/zapytania/rozbior.py`: `norm_jednostka` zapisuje indeks górny jako `^n`, tak jak
  `akty.jednostka.numer_kanon` (było `_n`). Każde zapytanie adresowane z indeksem górnym
  („art. 385¹ kc”, „art. 22¹ kp”) mijało tor dosłowny i dostawało z wektora cudzy przepis
  (art. 221 Prawa lotniczego, art. 613 Pzp). Próba 60 losowych jednostek z indeksem górnym
  w ośmiu kodeksach: 60/60 trafień toru dosłownego. Postacie `385_1` i `385[1]` są przyjmowane.
- `uslugi/zapytania/zlozenie.py`: `_numer_z_oznaczenia` nie gubi indeksu górnego („Art. 680¹”
  składało się jako art. 680).
- `uslugi/zapytania/usluga.py`: trafienie wektorowe, którego nie dało się złożyć po skrócie
  z ładunku („KRO”, „DU/1964/93”, „ORDYNACJA-PODATKOWA” — baza ma „KRIO”, „KC” albo brak skrótu),
  jest składane po ELI z ładunku i numerze z bazy (dokładnym, a gdy go nie ma — spłaszczonym:
  „613” → `61^3`). Bez tego 40 ze 125 trafień w 25 zapytaniach opisowych nie miało składu,
  a API gubiło je w całości: „władza rodzicielska” i „rozwód z orzeczeniem o winie” dawały pusty
  wynik. Po zmianie 0 ze 125. Adres `/akty/{eli}/art-385-1` (także `art-385^1`, `art-385¹`)
  rozpoznawany; brak jednostki w akcie daje 404 zamiast 400.
- `uslugi/wspolne.py`, `uslugi/zapytania/usluga.py`: połączenie wątku z PostgreSQL zamykane na
  końcu żądania i zadania toru (przy 32 klientach wisiało do 27 bezczynnych połączeń); zapasowa
  droga przez `psql` dostaje `LD_LIBRARY_PATH` z paczki PostgreSQL (bez niego psql nie startuje).
- `most/api_lex_v2.py`: `/akt_spis` z `wokol` podanym liczbą dawał 500; pola tekstowe przyjmują
  liczbę całkowitą („jednostka”: 415); błędny nagłówek Content-Length daje 400.
- Bramka `wskaznik_trafien.py` po zmianach: A1 1,0; A2 0,985; A3 0,977; B 0,127; C 0,683;
  D 0,503/0,268 — bez zmian względem pomiaru z 21.09 i z rana.

**Obsługa zapytań — runda 3 weryfikacji (obszar 1).** Treść bazy bez zmian.

- `most/api_lex_v2.py`: filtr `sad` (fragment nazwy sądu, opisany w narzędziu MCP
  `lex_szukaj_z_parametrami`) dawał 500 UndefinedTable — licznik orzeczeń nie miał złączenia
  z `wspolne.sad`. Pola dat (`data`, `filtry.data_od`/`data_do`) i znak NUL w polach tekstowych
  dają 400 zamiast 500 z PostgreSQL (`data_iso`). Filtry `akt`, `autor`, `wydawnictwo`, `status`
  i `sortowanie` z opisu narzędzia MCP były przyjmowane bez skutku — działają teraz na oknie
  kandydatów (`_filtry_okna`, `_sortuj_okno`).
- `uslugi/zapytania/usluga.py`: `/zasoby` bez kryteriów dawało 500 (zapowiedź `left(tresc)`
  liczona dla 2,8 mln orzeczeń przed sortowaniem, 14 s przy limicie 8 s) — zapowiedź liczona
  po LIMIT, 0,2 s. Błędne dane wejściowe (`limit`, `stan_na`, `tekst` nie-tekst, zły JSON,
  NUL w adresie) dają 400, przekroczony limit czasu bazy 504 zamiast 500.
- `most/repo_prawa_v2.py`: NUL w adresie i błędne daty w filtrach dają 400 zamiast 500.
- `danaco-core/baza-lex-asystent-pdf/pdf/serwer_pdf.py`: drugie żądanie o brakujące orzeczenie
  (w ciągu 5 min) dawało 500 `blad_skladu` zamiast 404; chwilowy błąd odczytu nie blokuje już
  ponownej próby.

## 27.09.2026

**Biblioteka: 5 453 127 plików** (policzone z dysku 27.09 — tyle samo co rano 24.09).

**Ręczna naprawa — stan łączny od 24.09.** Plik po pliku sprawdzono 8 771 plików (dzienniki
w katalogu biegów: `przeglad-reczny/agenci/agent-NN.tsv`, `przeglad-reczny/skany-obowiazujace.tsv`):
5 338 poprawionych, 742 poprawione z uwagą, 578 poprawionych z luką (rysunek z druku oznaczony
`[BRAK TEKSTU]`), 605 dobrych z uwagą, 215 dobrych, 1 156 bez treści u źródła, 136 niepewnych.
Kopie sprzed zmian: `zdjete/20260924-agenci-reczna-naprawa`, `zdjete/20260924-reczne-pobranie`.

**Kodeks cywilny przywrócony do pełnej treści.** `akty/dziennik-ustaw/1964/DzU_1964_93.txt` po
niedokończonym przepisaniu z 25.09 kończył się na art. 537 § 1 (brakowało art. 537 § 2 – art. 1088
i podpisów). Wróciła treść sprzed 25.09 — pełna, bez oznaczeń jednostek; częściowe przepisanie
art. 1–537 leży w `zdjete/20260927-czesciowe-przepisanie`.

**Fala 5 (20 agentów) uruchomiona ok. 15:00 i zatrzymana przez koordynatora po ok. 6 minutach** —
błąd koordynatora, tokeny poszły na rozruch agentów. Efekt: 12 plików poprawionych, 21 zapisów
z 25.09 bez wpisu sprawdzonych i wpisanych (`przeglad-reczny/agenci/NIEZAPISANE-fala2…4.tsv`).

**Audyt „co teraz zrobić”** — jedna orkiestracja z jednym weryfikatorem: 300 losowych plików
porównywanych programem z tekstem urzędowego źródła; wyniki w katalogu biegów,
`audyt-domkniecia-20260927/co-dalej/`. Wcześniejszy szacunek „ok. 60% plików dobrych” (próba
z 24.09 oceniana czytaniem, bez porównania ze źródłem) jest nieważny — tak oceniane pliki miały błędy.

**Porządki w projekcie** (do kosza serwera; śledzone pliki zostają w historii gita):
- zdjęto pamięci podręczne (`.pytest_cache`, `.ruff_cache`, `__pycache__`);
- zdjęto kod zakończony albo martwy: `baza/biblioteka/orzeczenia_do_biblioteki.py`;
  `baza/indeksy/buduj_indeksy.py`, `11-sprawdzenie.sql`, `dzienniki_resortowe_nr.py`;
  `baza/segmentacja/cofniecie_centralne_html.py`; `baza/walidacja/porzadek_indeksu.sql`,
  `walidacja_budowy.py`; `baza/wektory/sprawdzian_wektory_jednostek.py`, `sprawdzian_wektory_orzeczen.py`,
  `sprawdzian_wektory_tezy.py`, `wektory_tezy.py`, `zasil_autotezy_v3.py`, `buduj_etykiety_autotez.py`,
  `wektory_orzeczenia.py`; `baza/narzedzia-tekstu/`;
- zdjęto słownik wyszukiwania pełnotekstowego (`baza/schematy/07_slownik_polski.sql`,
  `baza/przygotuj_slownik_polski.sh`, `baza/konfiguracja/polski.stop`) razem z jego krokiem
  w `baza/zaloz_baze.sh` i sprawdzeniem w `baza/walidacja/sprawdzenia.sql`;
- zdjęto starą kopię `baza/konfiguracja/danaco-postgresql-18.service` (aktualny odpis:
  `produkcja/jednostki/`), `dokumentacja/REJESTR-LUK.md`, `dokumentacja/POLKA-PRZEGLADANIA.md`;
- usunięto puste katalogi: `baza/czyszczenie`, `baza/biblioteka`, `baza/naprawy`, `baza/indeksy/testy`
  i 11 pustych katalogów roczników w bibliotece;
- przebudowano `README.md` (stan i układ katalogów), `CLAUDE.md` (zasady pracy na bibliotece,
  katalog biegów, stan Qdranta) i `LICENSE` (MIT → licencja zastrzeżona Danaco Holding Group
  z opisem statusu materiałów zewnętrznych).

**Otwarte:**
- 97 plików kodu usuniętych z dysku przed 27.09 bez zapisu w gicie (m.in. `kontrola/`,
  `baza/miejsca.py`) — przywrócić albo potwierdzić; bez `baza/miejsca.py` nie działają
  `baza/segmentacja/segmentuj_przepisy.py` i `lokalne_terytorium.py`;
- `baza/zaloz_baze.sh` szuka `baza/sprawdzenia.sql`, a plik leży w `baza/walidacja/`;
- ręczna naprawa wstrzymana — dalszy tok po wyniku audytu.

## 25.09.2026

**Ręczna naprawa agentami.** Biblioteka podzielona na 30 zakresów
(`przeglad-reczny/agenci/PODZIAL.tsv`), 20 agentów naraz (limit klienta). Każdy plik poprawiany
pojedynczo, z kopią i wpisem w dzienniku. Cztery fale zatrzymał limit API: limit sesji ok. 00:27,
01:56 i 06:56, limit tygodniowy ok. 11:12. Zapisy przerwane przed wpisem w dzienniku spisano
w `NIEZAPISANE-fala2…4.tsv` i domknięto 27.09.

**CBOSA** (orzeczenia.nsa.gov.pl) nie odpowiadała od ok. 06:30 — agenci sądów administracyjnych
czekali; 27.09 serwis znów działał.

**Ustalenia agentów** (`przeglad-reczny/agenci/UWAGI-KOORDYNACJI-20260925.md`): orzeczenia WSA i NSA
ucięte na 64 KiB (błąd dawnego pobrania, ok. 5 tys. plików), tysiące plików z samą tezą bez treści,
śmieci strony CBOSA w treści, akty z HTML ISAP bez oznaczeń jednostek (z kodem „var tree”).

## 24.09.2026 (wieczór)

**Wszystkie biegi skryptowe z 24.09 cofnięto** na polecenie Operatora
(`zdjete/20260924-cofniecie-dnia/MANIFEST.tsv`): 491 396 plików przywrócono z kopii sprzed zmian,
9 093 pliki dodane tego dnia odłożono. Biblioteka wróciła do 5 453 127 plików; zostało ok. 100
poprawek ręcznych. Liczby z wpisu „24.09.2026” niżej opisują stan przed cofnięciem.

## 24.09.2026

Biblioteka ma teraz 5 185 391 plików; rano miała 5 453 127 (liczone z dysku, stan
18:00 UTC, `dokumentacja/DRZEWO-BIBLIOTEKI.md`). Wykazy zmian plik po pliku i odpisy
sprzed zmian leżą w katalogu biegów, w `zdjete/20260924-*/MANIFEST.tsv`.

**Zdjęto powtórzenia, scalono pytanie i odpowiedź interpretacji** (bieg `powtorzenia`).
Zeszło 118 967 kopii i 128 065 plików bez własnej treści. W 111 732 interpretacjach
pytanie i odpowiedź stoją teraz w jednym pliku. Interpretacje: z 488 268 do 306 482
plików. Orzeczenia: z 2 874 008 do 2 813 615. Komentarze: z 8 049 do 6 296.

**Zdjęto teksty skonsolidowane prawa UE**: 21 388 plików. Wydanie aktu podstawowego
zostaje w bibliotece.

**Inne naprawy** (liczba plików wedle katalogu biegu):
- `wady-aktow`: 45 773 zmiany, jedna z nich cofnięta; `wady-aktow-2`: 2 562 zmiany, 1 zdjęcie.
- `znaki-c1-tresc`: 30 326 plików, znaki C1 odczytane jako Windows-1250.
- `ciecie-dzu-mp`: 21 889 aktów Dz.U. i M.P. przyciętych do własnej pozycji.
- `danacolex-interpretacje`: 113 177 zmian.
- `data-rodzaj-orzeczen`: 6 869 przemianowań, 4 559 zmian.
- `wady-orzeczen`: 5 777 przeniesień, 6 263 zmiany, 458 przemianowań.
- `komentarze`: 1 302 zdjęte, 36 zmian, 3 dodane.
- `sygnatura-z-naglowka`: 555 przemianowań, 90 przeniesień, 161 kopii zdjętych, 3 zmiany.
- `opinie-tsue`: 1 854 opinie rzeczników wydzielone do osobnych plików;
  `wyroki-w-opiniach-tsue`: 325 wyroków wydzielonych; `tsue-bloki-niepublikowane`: 126 zmian;
  `opinie-tsue-rodzaj`: 3 zmiany.
- `etpcz-metryczki`: 43 przemianowania, 7 zmian; `etpcz-obrazy`: 6 zdjętych, 5 zmian;
  `etpcz-warianty-jezykowe`: 19 przekładów zdjętych.
- `tytuly-pismiennictwa`: 9 580 plików piśmiennictwa dostało na początku tytuł oryginalny
  i polski. Wykaz nie ma wpisów cofnięcia.

**Przekłady maszynowe wstawiono i w całości cofnięto.** Przekład dostało 3 960 dokumentów;
na polecenie Operatora cofnięto wszystkie 3 960. Biblioteka niesie tylko oryginały.

**Na polecenie Operatora cofnięto też dwie naprawy.** Czyszczenie znaczników HTML
w 1 051 orzeczeniach: przywrócono wszystkie 1 051. Zdjęcie autotez: przywrócono 417
z 684 plików; 267 plików w `pismiennictwo/tezy/autotezy-gpu` i `autotezy` nadal różni się
od odpisu sprzed zmiany.

**Przycinanie dzienników wojewódzkich zatrzymano przed pierwszą zmianą.** Był tylko
przebieg na sucho.

**Zasady Operatora z 24.09:** z biblioteki niczego się nie zdejmuje. Naprawy robi się
ręcznie, plik po pliku. Hurtowych zmian skryptem się nie robi.

**Archiwizacja WAL jest wyłączona, baza nie ma kopii** (`CLAUDE.md`, „Stan zabezpieczeń").

**Otwarte:**
- dzienniki wojewódzkie z tekstem sąsiedniej pozycji, około 68 tys. plików;
- znaczniki HTML w orzeczeniach, jeszcze niepoprawione ręcznie;
- 34 895 autotez niesprawdzonych;
- 267 plików autotez nieprzywróconych (wyżej);
- 9 580 polskich tytułów piśmiennictwa: do rozstrzygnięcia, czy podlegają poleceniu
  cofnięcia przekładów;
- sekret mostu e-kancelarii: wymaga polecenia uruchomionego poza sesją agenta,
  w `/etc/danaco`;
- książek z komentarzami nie ma na serwerze.

## Stan na koniec 21.09.2026

**Źródła: zamknięte co do postaci, otwarte co do braków.** Biblioteka niesie 5 453 127
plików `.txt` w siedmiu gałęziach i nic poza nimi; każdy plik poza jednym trzyma umowę
(metryczka, znacznik treści, nazwa wedle wzoru, brak dowiązań i kopii). Poza biblioteką
nie ma w projekcie materiału źródłowego prawa. Czego brakuje i jakie wady mają pliki,
które są — stoi w `zrodla_biblioteka/README.md`, z poleceniem do przeliczenia każdej liczby.

**Kod: 5,2 MB, zero martwych ścieżek.** Warstwa ładowania czytająca zdjęty materiał
pośredni zniknęła; zostało to, co czyta bibliotekę albo bazę. Katalogi nazywają się tym,
czym są. Wyniki biegów, dzienniki i rejestry GUS leżą poza projektem. Zestaw testów:
153 przeszły, 75 pominiętych (baza, model, rejestr TERC), zero błędów.

**Następny krok to budowa bazy od nowa z biblioteki** — kolejność i warunki
w `dokumentacja/ZRODLA-ZAMKNIECIE-I-UKLAD.md`, rozdział 5.

## 21.09.2026 — biblioteka źródeł

**Katalog źródeł przemianowany na `zrodla_biblioteka/`** (`zrodla` zostaje jako dowiązanie
zgodności dla żywej usługi e-kancelarii, do zdjęcia po przepisaniu ścieżek w kodzie).
Opis zasad i układu: `zrodla_biblioteka/README.md`.

**Biblioteka ma siedem gałęzi i nic poza nimi**: `akty`, `orzeczenia`,
`interpretacje-podatkowe`, `komentarze`, `linie-orzecznicze`, `wzory-pism`,
`pismiennictwo`. Katalogi publikatorów noszą pełne nazwy (`dziennik-ustaw`,
`monitor-polski`, `dzienniki-urzedowe-wojewodztw`, `dziennik-urzedowy-unii-europejskiej`,
`dzienniki-urzedowe-ministrow`, `dzienniki-urzedowe-urzedow-centralnych`,
`samorzady-zawodowe`); skrót publikatora został w nazwie pliku, bo tam jest oznaczeniem
wydawcy. Przełożenie skrótu na katalog: `baza/nazwy_galezi.py`.

**Metryczka i wersjonowanie w plikach aktów** (naprawa 129): oznaczenie, ELI, tytuł,
nazwa potoczna, skrót, typ, `Status: obowiązujący|uchylony`, daty, liczba nowelizacji,
akty zmieniające, teksty jednolite, numer DanacoLex. Gdy baza statusu nie zna, wiersza
nie ma. Opatrzono 164 411 aktów centralnych, 1 722 370 miejscowych, 108 309 UE,
28 325 resortowych, 11 420 samorządowych.

**Gałęzie kanałowe orzecznictwa rozebrane** (naprawy 124–125): z 59 024 plików
50 843 było kopiami, 2 561 kartami metadanych bez treści, 1 396 plików biblioteki dostało
pełną treść w miejsce karty portalu, 3 456 treść z kanału dołożoną obok własnej,
607 orzeczeń weszło jako nowe pliki.

**Paczki starej bazy rozłożone na pliki** (naprawa 126): przejrzano 3,07 mln rekordów
(korpus, standardyprawa, Portal MS, SN — 30 GB). Dołożono 34 352 orzeczenia,
uzupełniono 3 817 plików o pełną treść; 2,75 mln rekordów biblioteka już miała,
17 297 dotyczy orzeczeń oznaczonych w bazie jako dublety. Odłożono 82 321 rekordów
(sygnatura znana pod inną datą przy innej treści) i 194 524 bez czytelnej sygnatury.
Metryka rekordu korpusu bywa rozjechana z treścią — sygnaturę czyta się z nagłówka
treści i z nazwy pliku źródłowego, nie z pola rekordu.

**Tezy i pisma urzędowe rozdzielone** (naprawa 127): 16 878 pism organów podatkowych
przeniesiono do `interpretacje-podatkowe/<rok>/`, 24 tezy dopisano do plików orzeczeń,
63 orzeczenia założono z tezą jako jedynym materiałem.

**Wyprowadzone z biblioteki** (naprawa 128): kwarantanna (367 754 pliki), półprodukty
i teksty ujednolicone (89 559), indeksy i wykazy Portalu (130), biuletyny SN i
piśmiennictwo otwarte przełożone w obrębie gałęzi `pismiennictwo`.

**Weryfikacja napraw z 16–19.09** (`kontrola/weryfikacja_napraw.py`): na próbie
10 479 par plik sprzed naprawy ↔ plik dzisiejszy — 1 679 lepszych, 3 538 pełniejszych,
1 121 zamierzonych wymian dokumentu, 1 534 bez zmiany, 1 335 krótszych celowo (pozycja
wycięta z pliku zbiorczego), 1 162 bez pary (orzeczenie stało się dubletem).
**Ani jednego przypadku zniszczenia tekstu.** 110 plików oznaczonych początkowo jako
gorsze okazało się skutkiem późniejszego cięcia albo niedoskonałości miernika
(słownikowość spada, gdy naprawa odsłoni nazwiska własne i wyrazy z dywizem).

**Skasowane** (decyzje Operatora z 21.09): `material-odniesienia` (148 983 pliki, 4,4 GB),
wykazy wydawców (`ewidencja/poza-baza`, 7,7 GB), kwarantanna (376 174 pliki, 14 GB),
katalog `ewidencja` w całości. Wszystko poszło do kosza serwera `/danaco/kosz`.
Spis braków biblioteki stoi na trwałe w `zrodla_biblioteka/README.md` — mazowieckiego
(88 269 pozycji) i interpretacji 2022–2025 (71 676) nie dociągamy, bo w godzinę tego
nie da się pobrać.

**Poprawione własne błędy**: jeden plik wszedł do biblioteki pod nazwą z sygnaturą ze
śmieciem (`I_Ns_388_13ć_apelację_…`), a orzeczenie już tam było z pełną treścią i tą
samą tezą — plik zdjęty. Kierunek powiązań w `akty.powiazanie_aktu` odczytany najpierw
odwrotnie, przez co wiersz „Zmieniany przez” był pusty — metryczki nałożone od nowa.

### 21.09.2026, wieczór — pełna weryfikacja projektu

**Zdjęte z projektu** (wszystko do kosza serwera, odwracalne): katalog z rejestrami
`ewidencja` (7,7 GB), kwarantanna (14 GB, 376 174 pliki) — po weryfikacji napraw,
`material-odniesienia` (4,4 GB), wykazy wydawców (7,7 GB), migawka bazy zastanej
z 15.09 (2,9 GB) i migawki Qdranta obejmujące dwie kolekcje z sześciu (1,2 GB),
indeks przejściowy `uslugi/indeksy/lex.sqlite` (3,8 GB), wykazy OCR (25 MB),
dzienniki obcej sesji, bufory `__pycache__`, `.ruff_cache`, `.pytest_cache`.

**Kod**: 138 wykonanych napraw 01–123 (zostają w historii gita), 15 opisów
zakończonych biegów i nieaktualnych planów, `kontrola/orzeczenia-po-normie`,
osiem jednorazowych sprawdzianów w kontroli, `uslugi/repozytorium` (stało na zdjętym
indeksie), `rrf.py` i `pomiar.py` po odrzuconym układzie trzech torów, próby wektorowe
v2 i rozczłonkowane, sześć zdezaktualizowanych ładowaczy, pięć skryptów czyszczenia.

**Przeniesione tam, gdzie należą**: bramka wejścia na produkcję do `produkcja/bramka/`
(wskaźnik trafień i zbiór 149 zapytań), przybory kodu z napraw do `baza/ladowanie/`
i `baza/segmentacja/`, kopie sprzed zmiany i wszystkie wykazy biegów poza projekt
(`baza/miejsca.py`).

**Biblioteka**: tezy zbioru rozłożone na pliki — 518 518 tez już stało w plikach
orzeczeń, 57 012 dopisano, 452 689 dotyczyło orzeczeń, których biblioteka nie ma
(powstały pliki z tezą i jawnym „Treści nie ma u źródła"). Źródła tezowe w JSONL
zdjęte po przepisaniu. Rekordy paczek starej bazy bez sygnatury rozdzielone: tezy
idą do `pismiennictwo/tezy-bez-orzeczenia/<rok>/`, orzeczenia do swoich instancji.

**Stan**: kod, opisy i warstwa produkcyjna to 4,9 MB w projekcie; biblioteka 160 GB,
4,88 mln plików `.txt`; baza i jej kopia 177 GB.

### 21.09.2026, nocą — domknięcie źródeł i warstwy kodu

**Biblioteka niesie wyłącznie `.txt`.** Paczki starej bazy (korpus, standardyprawa,
Portal MS treść i braki, SN, uzupełnienia SN — 806 plików, 29 GB) zdjęte z gałęzi
orzeczeń: bieg 131 domknął przepisywanie (5 739 orzeczeń z sygnaturą, 112 308 bez
sygnatury, 2,79 mln rekordów biblioteka już miała, 175 392 rozpoznane po treści).
Biblioteka: 5 453 127 plików  130 8 GB  zero plików spoza `.txt`.

**Interpretacje wyszły z gałęzi orzeczeń** (naprawa 132). Paczka korpusu niesie obok
wyroków interpretacje indywidualne, wiążące informacje stawkowe i akcyzowe oraz
wyjaśnienia Ministerstwa Finansów; organu nie ma w wykazie sądów, więc wpadały do
`orzeczenia/sady-powszechne-szczebel-nieustalony/`. Przeniesiono 297 686 plików do
`interpretacje-podatkowe/<rok>/`; w gałęzi zostało 23 835 pozycji sądowych.

**Ogon zrzutu strony wydawcy zdjęty z aktów** (naprawa 133): napis przycisku
„Pokaż całość" usunięty z 31 886 plików. Drzewa nawigacji (`var tree = [ … ]`,
3 794 pliki) **zostawiono świadomie** — w plikach bez oznaczeń jednostek w treści
jest ono jedynym zapisem podziału na artykuły.

**Zmierzona wada oznaczeń jednostek** (nowa kontrola `kontrola/akty_bez_oznaczen.py`):
z 90 746 aktów, które muszą mieć jednostki (ustawa, rozporządzenie, dekret, kodeks),
6 727 nie oznacza ich w treści — plik powstał ze zrzutu strony wydawcy, który numerów
nie oddał. W 3 520 z nich podział wynika jeszcze z drzewa nawigacji. Naprawa to
pobranie tekstu ogłoszonego z ISAP; zapisane w `zrodla_biblioteka/README.md`.

**Martwa warstwa ładowania zdjęta.** 48 ładowaczy i biegów segmentacji czytało materiał
pośredni (`wyciag`, wykazy wydawców, `orzecznictwo/pomocnicze`, paczki `artykuly`,
`eli-O-tekst`, rejestry ELI), którego po sprzątaniu nie ma — uruchomić się nie dały.
Baza buduje się od nowa z biblioteki, więc warstwa ładowania będzie pisana pod pliki
`.txt`; poprzednia stoi w historii gita. Zostało to, co czyta bibliotekę albo bazę:
silnik segmentacji przepisów (przepięty na `akty/<publikator>/<rok>/`), rozbiór prawa
miejscowego, rozbiór normy tezy (`normy_tez.py` z wydzielonym `normy_tez_pomoce.py`
w miejsce zdjętego `wspolne_89.py`), pisarz plików orzeczeń, wektory, indeksy i schematy.

**Ścieżki mówią prawdę.** Rejestry GUS (TERC, SIMC) to dane odniesienia, nie dokumenty
prawa — idą do katalogu biegów, nie do biblioteki. Wyniki biegów, metryki i dzienniki
`polaczenie.py` też leżą poza projektem. Zdjęty plik orzeczenia schodzi do
`zdjete/<data>-<powód>` w katalogu biegów, nie do kwarantanny w bibliotece.

**Kontrola umowy sprawdza też nazwy** orzeczeń i interpretacji (wzór
`<sygnatura>_<data>[_<DanacoLex>].txt` albo `bez-sygnatury_<data>_<odcisk>.txt`).
W interpretacjach 2 306 nazw stoi poza wzorem — przyrostki `-2` po zbiegu nazw i nazwy
bez daty. Osobno wyszło, że 2 140 interpretacji nosi w metryczce **sygnaturę sądu
administracyjnego** zamiast własnej: treść jest interpretacją (sprawdzone), sygnaturę
pomyliła baza zastana — wpisała numer sprawy sądowej o tę interpretację.

**Ile pozycji baza już zna**: numer DanacoLex w nazwie pliku ma 2 529 904 orzeczeń
i 193 024 interpretacji; bez numeru stoi 344 910 orzeczeń i 295 249 interpretacji —
to materiał dociągnięty po ostatnim wczytaniu, do wprowadzenia przy budowie bazy od nowa.

**Trzy kontrole liczyły zera albo nie wstawały** — wszystkie z tego samego powodu:
katalogi publikatorów noszą pełne nazwy, a bramka wejścia stoi w `produkcja/bramka/`.
Poprawione: `kontrola/zgodnosc_galezi.py` (liczyło zera), `kontrola/metryka_bazy.py`
(każda gałąź i każde województwo wychodziło na zero plików), `kontrola/sprawdzian_sygnatur.py`
i `produkcja/bramka/wskaznik_trafien.py` (korzeń projektu o poziom za wysoko),
`kontrola/rozjazd_samorzady.py` (wymagał zmiennej środowiska). Wszystkie przechodzą.

**Kontrole zamykające**: skład aktów 2 035 863 plików — po dołożeniu metryczek
(naprawa 135) kontrola przechodzi **czysto**, wcześniej 14 naruszeń progu długości;
treść aktów wobec bazy (`kontrola/rozjazd_sklad_baza.py`, przepięty: odcina metryczkę
przed odciskiem, dostał tryb próby i domyślny DSN) — 132 535 aktów zgadza się bajt
w bajt, jeden różni się białymi znakami, a 31 886 różniących się to **co do jednego**
te same pliki, z których naprawa 133 zdjęła napis „Pokaż całość" (zbiory pokrywają się
bez reszty, sprawdzone `comm`); jeden wiersz bazy ma wadliwy adres ELI i pliku mieć
nie może; orzeczenia wobec bazy — 2 529 894 zgodne, 10 plików baza nie zna; gałęzie aktów
(`kontrola/zgodnosc_galezi.py`, przepięta na pełne nazwy katalogów — liczyła zera):
prawo UE i samorządy zawodowe zgodne co do sztuki, Dz.U. i M.P. mają w bibliotece
4 pozycje ponad bazę, prawo miejscowe 1 069, resortowe 6 — wszystkie dociągnięte
po ostatnim wczytaniu;
drzewo biblioteki przeliczone (`dokumentacja/DRZEWO-BIBLIOTEKI.md`).

**Dowód, że źródła są w jednym miejscu**: `kontrola/straznik_zrodel.py` przeszedł
czysto — poza biblioteką nie ma w projekcie materiału źródłowego prawa (strażnik
przestał brać opisy `.md` za materiał; dokumentacja repozytorium zawsze cytuje przepisy).
`kontrola/zamkniecie_zrodel.py` kończy się kodem 2 i mówi wprost, czego brakuje do
pomiaru kompletności: wykazów wydawców, skasowanych 21.09. Rejestr luk przeliczony
(`dokumentacja/REJESTR-LUK.md`): 28 pozycji, 12 otwartych — największe to warstwa
wektorowa (2 529 894 orzeczenia i 894 268 tez bez wektora) i 10 977 aktów z jednostkami
bez rozbioru; wszystkie czekają na budowę bazy od nowa.

**Zestaw testów**: 153 przeszły, 75 pominiętych (baza, model, rejestr TERC), zero błędów.
Trzy biegi pomiarowe wektorów przemianowane na `sprawdzian_*.py` — pytest brał je za
testy i wywracał się na oprawach, których nie mają.

**Katalogi nazywają się tym, czym są.** Po zdjęciu warstwy ładowania w `baza/ladowanie/`
zostały trzy rzeczy, które ładowaniem nie są: pisarz plików biblioteki (`baza/biblioteka/`)
i rozbiór normy tezy ze słownikiem (`baza/normy/`). Katalog `ladowanie` zniknął. Pomoce
kontroli rozjazdu indeksu, których używają przebiegi numerujące gałęzie, stoją teraz
w `baza/indeksy/rozjazd_indeksu.py` — wcześniej brały je z modułu zdjętej warstwy, więc
dwa przebiegi numerujące były po cichu zepsute.

**Rozjazd organu zmierzony, nie „naprawiony"** (naprawa 134). Bieg miał przenieść
orzeczenia do gałęzi instancji, którą nazywa ich metryczka. Próba pokazała, że w 20 960
przypadkach myli się metryczka, nie katalog: „III Ca 1713/19" — sygnatura Sądu Okręgowego —
ma w metryczce „Trybunał Konstytucyjny", bo kolumna `organ` bazy zastanej jest tam błędna.
Przenoszenia zaniechano; rozjazd stoi w wykazie i w opisie biblioteki jako wada do
rozstrzygnięcia przy budowie bazy od nowa (instancję rozstrzygnie kod repertorium
z sygnatury). Przeniesiono tylko to, co potwierdza treść: 105 pism Szefa KAS i izb
administracji skarbowej do interpretacji.

**Opis stanu źródeł przepisany** (`dokumentacja/ZRODLA-ZAMKNIECIE-I-UKLAD.md`): rozdziały
„gdzie czego szukać" i „układ docelowy" opisywały katalogi, których nie ma, i bałagan,
którego już nie ma. Teraz mówią, gdzie co leży dzisiaj i co zostało do zrobienia w trzech
krokach: baza od nowa z biblioteki, krótkie wektory, przedsionek z bramką.

**Umowa biblioteki policzona plik po pliku i dociągnięta** (nowa kontrola
`kontrola/umowa_biblioteki.py`, naprawa 135). Na 5 453 940 plików umowy nie trzymało
20 089: 16 878 interpretacji eureki w starym układzie metryczki (`Sad:`, `Danaco ID:`,
sekcja `TEZA` pod kreską, bez wiersza `Treść:`), 1 028 aktów bez metryczki (goły tekst
uchwały), 1 140 orzeczeń z pustą sekcją treści, 3 plików odłożonych do obejrzenia.
Po naprawie: interpretacje eureki stoją w układzie biblioteki i pod nazwą wedle umowy
(`<sygnatura>_<data>_<DanacoLex>.txt` zamiast `<DanacoLex>_<sygnatura>.txt`), akty mają
metryczkę z oznaczenia wydawcy w nazwie pliku i jawny wiersz „Metryczka: niepełna",
a orzeczenia bez treści mówią to wprost zamiast milczeć pustą sekcją.

Gałąź `pismiennictwo` jest z wymogu metryczki wyjęta — niesie zbiory o własnej postaci
(teksty otwarte wyjęte z PDF-ów, zrzuty autotez, biuletyny Izb SN) i umowa mówi o niej
„wedle zbioru". Kontrola to teraz uwzględnia, więc jej liczby mierzą wady, nie różnicę
konwencji.

**Zdanie o braku treści mówi prawdę** (naprawy 136 i 137). W interpretacjach wystawca
nazywa się teraz `Organ:`, nie `Sąd:` — interpretację wydaje organ administracji skarbowej
(314 670 plików; 173 603 miały `Organ:` od początku). A w 1 137 plikach z pustą sekcją
treści zdanie „źródłem tej pozycji jest teza" było nieprawdą, bo tezy tam nie ma —
stoi w nich „baza zna tę pozycję wyłącznie z metryczki".

**Umowa biblioteki sprawdzona plik po pliku i trzymana**: na 5 453 127 plików wszystkie
poza jednym (zrzut autotezy 199 B, o bajt pod progiem) mają metryczkę, znacznik treści,
nazwę wedle wzoru gałęzi, jeden dokument na plik i żadnych dowiązań. Zdjęto dwa pliki
zerowej długości i 811 kopii spod nazw z licznikiem.

**Nazwy wróciły do wzoru** (naprawy 138 i 139). Dawne biegi przy zajętej nazwie dokładały
licznik (`…_2020-03-10-2.txt`); umowa mówi: rozstrzyga odcisk treści. Przemianowano
34 470 plików, a z 652, dla których nazwa z odciskiem była już zajęta, **628 okazało się
kopią co do bajtu** pliku stojącego obok — kopie zdjęte, bo biblioteka trzyma jeden
dokument w jednym pliku; 24 osobne dokumenty dostały odcisk liczony z całej treści.
Plików z licznikiem w nazwie nie ma już ani jednego.

Kontrola umowy sprawdza też nazwy i przyjmuje dwie postacie, które mówią prawdę zamiast
zmyślać: `bez-daty` w miejscu nieznanej daty i `eureka-<id>` jako odcisk pozycji, której
u wydawcy szuka się tylko po jego identyfikatorze.

**Odcisk przestał udawać numer** (naprawa 140). Odcisk treści zapisany szesnastkowo bywa
złożony z samych cyfr i wtedy nazwa wygląda jak numer DanacoLex — a numer w nazwie znaczy
„baza zna tę pozycję". 799 takich nazw dostało znacznik `odc-`. Bieg rusza wyłącznie liczby,
które **są** odciskiem, sprawdzonym `blake2b`: pierwsza postać biegu brała za odcisk każdą
liczbę bez potwierdzenia w metryczce i przemianowałaby 117 680 plików, niszcząc numery
(próba: 297 z 300 takich liczb to numery, bo metryczka nazywa je „Identyfikator Danaco").

Po tej poprawce `kontrola/pliki_orzeczen.py` wraca do czystego wyniku: 2 529 894 orzeczenia
bazy mają po jednym poprawnie nazwanym pliku, 10 plików baza nie zna — tyle samo, ile przed
przemianowaniami.

**Punkt odniesienia dla nowych silników zmierzony** (`produkcja/bramka/wskaznik_trafien.py`,
21.09.2026 w nocy, na dzisiejszej — niepełnej — warstwie wektorowej): zapytania adresowane
idą torem dosłownym i trafiają prawie zawsze (A1 1,000, A2 0,985, A3 0,977 trafienia@1),
zapytania opisowe idą wektorem i trafiają rzadko (C 0,683, D-bliskie 0,503, D-opisowe 0,268,
B 0,127). Nowa warstwa nie może być gorsza od tych liczb — to warunek wejścia z `CLAUDE.md`.

### Zdjęte wcześniej tego dnia

Zacommitowano zaległości z 18–19.09: zdjęcie toru pełnotekstowego z indeksów, usługi
i mostu; sprzątanie po domknięciu źródeł (463 pliki pobierania i 43 stare opisy);
naprawy składu i bazy 59–123 wraz z kontrolą zgodności składu z bazą; pomiar zamknięcia
źródeł.

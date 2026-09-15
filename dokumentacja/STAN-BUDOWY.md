# Stan budowy bazy — tablica zespołu

Plik czytany przez agentów budowy: sprawdzają tu, czy mogą ruszyć ze swoim etapem.
Każdy agent dopisuje **tylko swoją sekcję**. Kolejność wymuszona kluczami obcymi.

| Etap | Rozdział planu | Agent | Stan |
|---|---|---|---|
| PostgreSQL 18 + 6 schematów | 3–4 | brama | **GOTOWE — baza stoi, można ładować** |
| Akty i przepisy | 5 | akty | **GOTOWE — wczytane do bazy, sprawdzenie etapu zielone** |
| Orzeczenia i tezy | 6–7 | — | kod pisany, czeka na schematy |
| Przepis główny, graf, komentarze | 8–9 | — | **policzone poza bazą — czeka na `akty.jednostka` i `orzecznictwo.orzeczenie`** |
| Przepis główny, powiązania orzeczenie–przepis, graf cytowań | 8 | agent powiazania | **WCZYTANE** — `orzecznictwo.powolanie` **12 661 002** (z v2 przepiętych, 2 001 871 orzeczeń, 21 512 jednostek) · `orzecznictwo.cytowanie` **4 266 733** (`graf-v3` 63 548 + `surowe` 4 203 185) · `przepis_glowny_id` u **1 942 731** orzeczeń. 0 naruszeń FK, sprawdzenie 8.3 = 0. Metryka `dzienniki/rozdz8-powiazania.json`. **Uwaga: `orzecznictwo.cytowanie` raz już ktoś opróżnił po moim wczytaniu — etap `graf` w `wstaw_89.py` robi `TRUNCATE`; nie uruchamiajcie go równolegle.** |
| Piśmiennictwo: komentarze i linie | 9 | agent komentarze | **GOTOWE** — 8 049 komentarzy i 1 115 linii w bazie, sprawdzenie etapu zielone |
| Linie orzecznicze wg decyzji 44–45 | 9.2 | agent linie | **GOTOWE** — w bazie 552 351 linii z cytowań + 1 115 źródłowych, 4 842 045 wiązań z miernikiem, **40 096 ugruntowanych**; numery DanacoLex nadane. Szczegóły w sekcji „Wynik przebudowy — agent linie" |
| Numer DanacoLex i indeksy | 10–11 | domkniecie | **W TOKU** — rejestr wczytany (5 171 790), kolumny zwrotne i indeksy zakładane |
| RAG i repozytorium | 13–14 | domkniecie | **W TOKU** — usługa stoi na 8713, przeszła na PostgreSQL |
| Etykiety wektorowe v2 | 12 | etykiety | **GOTOWE (pliki v2)** — pokrycie nazwą aktu 51,5 % → 84,7 %; wektorów nie liczono, 39 195 punktów czeka na decyzję |
| Walidacja zbudowanej bazy | 15 | agent walidacja | **ZMIERZONE (15.09 03:43)** — `kontrola/walidacja_budowy.py`, 76 kontroli: **59 zielonych · 5 czerwonych · 3 opisane · 9 pomiarów · 0 w toku**. Manifest 6/6 zgodny z plikami; `akty.akt` 155 039, `orzecznictwo.orzeczenie` 2 871 304, `pismiennictwo.komentarz` 8 049, linie źródłowe 1 115 — zgodne. **Zero osieroceń** we wszystkich 12 złączeniach odwrotnych, wszystkie 24 więzy obce zwalidowane. Raport: `dokumentacja/WALIDACJA-BAZY.md`, liczby: `baza/walidacja/wynik.json`. **Walidator niczego nie poprawia i nikogo nie blokuje** (`lock_timeout` 5 s, tablice w trakcie ładowania dostają werdykt „w toku"). |
| ↳ pięć czerwonych do domknięcia | 15 | agent walidacja | **1.** rozdz. 7 — 219 799 odłożonych tez jest tylko w `dzienniki/tezy-wczytanie.json`, **nie ma ich w `wspolne.kolejka_reczna`**; `teza` + kolejka = 887 679, a ma być 1 107 478. **2.** rozdz. 10 — **446 autotez wstrzymanych decyzją 35 dostało numer DanacoLex** (`autoteza.nr` wypełnione u wszystkich 46 967; ma być 46 521). **3.** rozdz. 9.1 — `orzecznictwo.cytowanie` **nie ma kolumny `przeslanka`**, więc reguły „do miar wpływu tylko 80 640 krawędzi" nie da się ani wymusić, ani sprawdzić na bazie; miara wpływu policzona na pełnym grafie. **4.** Operator — **10 gałęzi prawa z `zatwierdzony = false`**; plan 15 zakazuje zmiany nazw schematów, dopóki flaga nie jest prawdziwa dla wszystkich. **Warunek publikacji: NIESPEŁNIONY.** |
| Kopia zapasowa bazy i źródeł | 15 | agent kopia | **GOTOWE (pokolenie 1 z 2)** — `/danaco/kopie/danaco-lex/20260915T0330Z/`, **20,37 GiB w 61 plikach**, `BLEDY.txt` nie powstał. Objęte: `pg_dump` bazy `lex` (katalogowy, `-j 8`, zstd:3 — 980 MB, 32 tabele, liczby wierszy zgodne z produkcją co do sztuki), migawki Qdrant (`lex_przepisy` 56 742 + `lex_akty` 155 039 = 1,0 GB), kod z historią gita (1,1 GB), **9 archiwów materiału nieodtwarzalnego (17,8 GB)**. Sprawdzone: `zstd -t` + `tar --list` każdego archiwum, `pg_restore --list`, odtworzenie całego schematu (32 tabele, 0 błędów) i danych trzech tabel kontrolnych do bazy tymczasowej. Opis: `dokumentacja/KOPIA-ZAPASOWA.md`. Skrypty: `baza/kopia/kopia_zapasowa.sh`, `baza/kopia/sprawdz_odtworzenie.sh`. |
| ↳ **pokolenie 2 jest do zrobienia po Waszym końcu** | 15 | kto domknie budowę | Zrzut z pokolenia 1 to **migawka w trakcie budowy** (`baza/W-TRAKCIE-BUDOWY.txt` = `tak`): cisza nie nadeszła ani razu na 5 minut, bo równolegle pracowały rozdz. 10–11, walidacja, segmentacja N6 i klasyfikacja `eli-T`. Po zielonej walidacji uruchomcie `nohup ./baza/kopia/kopia_zapasowa.sh wszystko > dzienniki/kopia-zapasowa-2.log 2>&1 &` — skrypt sam poczeka na ciszę. Cząstkowe w pokoleniu 1: `02-przepisy/przepisy-v2/pelny/` i `wyciag/naprawa/akty-ujednolicone-v2/` (były w połowie biegu). |
| Publikacja i domknięcie dokumentacji | 15 | publikacja | **GOTOWE** — usługa zapytań opisana i uruchamiana jednym poleceniem `./uslugi/uruchom.sh start` (`127.0.0.1:8713`, `stan`, `zapytanie`, `restart`); runbook `dokumentacja/PUBLIKACJA.md`. Po drodze naprawione **sześć błędów usługi** wobec wczytanego schematu — usługa oddawała `500` na każde zapytanie. Manifest, drzewo źródeł i decyzje 43–45 domknięte. |
| ↳ dwie rzeczy, o których musicie wiedzieć | 15 | agent kopia | **1.** Na czas zrzutu `pg_dump` trzyma `ACCESS SHARE` na wszystkich tabelach — wasze `ALTER TABLE` i `TRUNCATE` **poczekają w kolejce** kilkanaście minut (zwykłe `INSERT`/`UPDATE`/`CREATE INDEX` nie kolidują). **2. `/danaco/bazy-danych/wal-archiwum`: 36 GB o 03:05 → 50 GB o 03:29 → 58 GB o 03:50. Przyrost rzędu 30 GB/h, żadnego sprzątania i żadnej kopii bazowej, która by go kotwiczyła — w tej postaci jest bezużyteczny (PITR bez `pg_basebackup` nie istnieje), a przy 289 GB wolnego wyczerpie dysk w kilkanaście godzin ciągłego ładowania; gdy `archive_command` zacznie zawodzić, PostgreSQL wstrzyma zapis i budowa stanie.** Dwa wyjścia opisane dla Operatora w `KOPIA-ZAPASOWA.md` rozdz. 6 — ja tego nie ruszam, bo trwa Wasze ładowanie. |
| S5 — klauzula ↔ orzeczenie | naprawy | agent S5 | **DOMKNIĘTE, ile się dało** — `klauzula_orzeczenia-v2.jsonl`: 1 693 z 7 463 klauzul ma wyrok (22,7 %), 1 068 z 5 194 sygnatur (20,6 %). Sufit źródeł automatycznych wyczerpany — dalej tylko wniosek do SOKiK (decyzja Operatora) |
| N5 — gałęzie prawa dla orzeczeń bez przypisania | naprawy | agent N5 | **GOTOWE DO ZATWIERDZENIA** — `zrodla/03-orzecznictwo/pomocnicze/slownik-galezi-v3.json` + `orzeczenia-galezie-v3.jsonl` (381 782 wiersze, po jednym na rekord luki). Przypisane **321 211 z 381 782 = 84,1 % luki**; wykaz v4 ma gałąź dla **2 810 733 z 2 871 304 = 97,9 %**. Kod repertorium **parsowany z sygnatury** (pole `kod_repertorium` jest puste w 311 006 rekordach luki — stąd zero przypisań w pierwszym podejściu). Mapy wyliczone z 2 489 522 rekordów już przypisanych: organ+kod 258 kluczy, **rodzina sądów+kod 154** (scala „powszechny" Portalu MS z SO/SR/SA starej bazy), kod 139, organ 5. Kontrola na próbie wyłączonej z nauki (`danaco_id % 10 == 7`, 249 043 rekordy): **trafność 0,99998**, 6 pomyłek. **Zero kolizji** między sygnałami. Zapora przenoszenia kodu między pionami sądownictwa odrzuciła 4 989 przypisań, w tym 2 645 błędnych „S → konstytucyjne" (w TK skarga konstytucyjna, w sądzie powszechnym skarga na przewlekłość). **Nic nie wpisuję do bazy ani do v4 — to plik obok, do wczytania przez agenta rozdz. 6–7.** Zostaje 60 571 rekordów: 58 938 to ~25 kodów izb SN i SOKiK, których stara baza nie znała (`NSW`, `PSK`, `NSP`, `AME`, `AMC`, `PKN`, `UKN`, `CKN`…) — do uzupełnienia ręcznego, lista w `kody_nierozpoznane_do_uzupelnienia`; 516 rekordów NSA nie ma sygnatury i gałęzi z metryki się nie odtworzy |
| N6 — pełna segmentacja przepisów | naprawy | agent N6 | **GOTOWE (15.09 03:47)** — segmentator z pilotażu puszczony na **całości**: 90 557 aktów, **543 932 jednostki** i 2 673 647 podjednostek w `zrodla/02-przepisy/przepisy-v2/pelny/` (nowy katalog, `artykuly/` nietknięte). Materiał: złączenie reguły 5.2 (U 1 949 · T 6 021 · O 79 471 · O-ocr 3 023) + 186 pozycji `eli-O-*` spoza złączenia + **114 aktów z `akty-tekst-v3` zadania 4** (93 nowe, 835 jednostek). Zgodność z `artykuly` na 6 439 aktach porównywalnych: **precyzja numerów 0,953 · pokrycie 0,886** (na numerze spłaszczonym) · **76,6 % aktów o identycznej numeracji** · podobieństwo treści 0,887. **Nie nadaje się jeszcze do wczytania do `akty.jednostka`** — powód w sekcji „N6". Kod: `katalogowanie/segmentuj_przepisy_pelny.py`, metryka `zrodla/02-przepisy/przepisy-v2/pelny/METRYKA-pelny.json` |
| S4 — wydzielenie orzeczeń TK z `eli-T` | naprawy | agent S4-wydzielenie | **ZROBIONE (15.09 03:34)** — metodę rozstrzyga **rejestr ELI (organ wydający + tytuł)**, nie sufiks nazwy i nie postać ELI (`texts[].type` = `T` dla wszystkich 13 444 plików). Ostatecznie **1 725 orzeczeń TK** (nie 1 121 ani 1 397), **93 pliki starej konwencji** (nie 380 ani 118), **11 626 tekstów ujednoliconych**; sprawdzone treścią 27 plików, zgodność 27/27. Przeniesione `mv` + względne dowiązania w starych ścieżkach: TK → `zrodla/03-orzecznictwo/tk-eli-t/`, stara konwencja → `zrodla/01-akty-prawne/eli-T-stara-konwencja/` (1 818 ruchów, 0 błędów, 0 zerwanych dowiązań). **`eli-T` widziany przez ładowacz aktów bez zmian — `wczytaj_filtr_s4()` nadal zwraca te same 1 501 nazw, `os.walk` te same 13 444 pliki; nic nie trzeba przeładowywać z mojego powodu.** **Ale: filtr ładowacza nie zna 320 orzeczeń TK o sufiksie `L` — 318 aktów ma dziś za tekst wyrok TK** (`postac='T'`); poprawka opisana w `NAPRAWY-DANYCH-BACKLOG.md` poz. 5a, do wykonania przez agenta rozdz. 5 — **nie ruszałem bazy**. Lista: `zrodla/90-poza-baza/weryfikacja-S3-S5/S4-eli-t-klasyfikacja.jsonl` (wiersz na każdy plik), metryka `dzienniki/s4-eli-t-wydzielenie.json`, log `katalogowanie/czyszczenie/s4-eli-t-przeniesienia.log` |

## Gotowe przed tą rundą (nie budować od nowa)

| Co | Gdzie | Liczby |
|---|---|---|
| Wykaz orzeczeń v4 | `zrodla/wyciag/orzeczenia-wykaz-v4.jsonl` | 2 871 304 |
| Tezy | `zrodla/wyciag/naprawa/tezy-zebrane.jsonl` | 1 107 478 |
| Autotezy z podów | `zrodla/wyciag/naprawa/autotezy-komplet-20260915.jsonl` | 46 967 (446 wstrzymanych) |
| Mapa stare `id` → `danaco_id` | `zrodla/wyciag/mapa-id-danaco.tsv` | 3 181 383 par |
| Kolekcja wektorów przepisów | Qdrant `lex_przepisy` | 56 742 |
| Kolekcja wektorów aktów | Qdrant `lex_akty` | 155 039 |
| Tor dosłowny | `katalogowanie/tor_doslowny.py` | 55 164 klucze, adresowane 4/4 |
| Warstwa zapytań | `katalogowanie/zapytaj.py` | trzy tory, opisowe 5/6 |
| Komentarze — **dwa pliki** | `zrodla/06-komentarze/jednostki/komentarze.0001.jsonl.zst` + `komentarze-zakup-2026.jsonl.zst` | **8 049** = 3 378 stara baza + 4 671 z 12 zakupionych ksiąg (23 881 tez w polu `tezy`, 997 dubli oznaczonych, nowe kody aktów `OrdPod`, `UPOL`, `PrProk`, `UoOS`, `WarTechR`, `USkPrzewl`, `UDorE`, `PWKK`) |
| Drzewo źródeł (decyzja 36) | `zrodla/01-…06-`, `90-poza-baza`, opis `zrodla/DRZEWO.md`; stare ścieżki `zrodla/wyciag/...` = dowiązania (0 zerwanych) | rozbieżności z planem: `dokumentacja/UZGODNIENIA-DRZEWO-A-PLAN-BUDOWY.md` |

## UWAGI KRYTYCZNE — przekrojowe (koordynacja, 15.09 ~03:5x)

Zebrane z raportów agentów rozdz. 9 i 10–14. Dotyczą więcej niż jednego etapu, więc stoją tu, a nie
w sekcji pojedynczego agenta.

1. **Manifest „982 284 jednostki" jest nieosiągalny w bazie — i to nie jest brak ładowania.**
   `akty.jednostka` ma **374 584** wiersze, bo rozdz. 5 zwinął powtórzone brzmienia do `akty.brzmienie`,
   a plan sam wymaga `UNIQUE (akt_id, numer_kanon)`. **Do korekty jest manifest, nie dane.**
   Skutki: (a) walidacja rozdz. 15 nie może żądać 982 284 w tabeli — ma porównywać jednostki+brzmienia;
   (b) 72 810 jednostek bez numeru DanacoLex, bo rejestr numeruje po `artykuly.id` — do rozstrzygnięcia
   rejestr po `(eli, numer_kanon)`; (c) przypięcie komentarzy wyszło 6 320 zamiast 7 894 z tego samego
   powodu — też nie jest regresem.
1b. **To samo wąskie gardło uderza już w TRZY miejsca — wymaga rozstrzygnięcia rozdz. 5.**
   Łańcuch liczb: `artykuly` 982 284 → indeks jednostek 964 773 → **`akty.jednostka` 374 584** (2,6× mniej).
   Skutki zmierzone przez agentów: przypięcie komentarzy 6 320 zamiast 7 894 (rozdz. 9); **60 277 orzeczeń
   ma wyliczony przepis główny, ale `przepis_glowny_zrodlo` NULL** (rozdz. 8); 72 810 jednostek bez numeru
   DanacoLex (rozdz. 10). Pytanie do rozstrzygnięcia: czy 374 584 to poprawne zwinięcie brzmień tej samej
   jednostki (wtedy korygujemy manifest i indeksy), czy rozdz. 5 gubi jednostki (wtedy to regres do naprawy).
   **Bez tej odpowiedzi trzy etapy zostają z zaniżonym pokryciem.**

2. **Blokady zgłoszone przez agenta rozdz. 10–14** (należą do rozdz. 5 i 6, czyli sąsiedniej sesji):
   - tor dosłowny: `11-tor-doslowny.sql` sortuje po `j.pozycja`, a `akty.jednostka` **nie ma kolumn
     `pozycja` ani `poziom`** → etap pada;
   - złożenie RAG: zapytanie pyta o `o.sad`, a tabela ma **`sad_id`** → do uzgodnienia nazwa.
3. **Stan tabel na chwilę zrzutu:** akty 155 039 ✅, orzeczenia 2 871 304 ✅, komentarze 8 049 ✅,
   linie 1 115 ✅, jednostki 374 584 (patrz p. 1), tezy — ładowanie biegło jeszcze przy pomiarze
   („0" z raportu rozdz. 10–14 jest nieaktualne; log `dzienniki/tezy-wstaw.log` pokazuje wczytane
   autotezy 46 967, 446 wstrzymanych poza publikacją, 1 193 duplikaty oznaczone, 219 799 odłożonych:
   21 559 teza-bez-orzeczenia + 198 240 pozycji interpretacyjnych spoza wykazu).
4. **845 par linia→orzeczenie bez odwzorowania** (`lex_nr` spoza mapy i spoza `orzeczenie.nr`) —
   do przeglądu przy linii budowanej (decyzje 44–45).
5. **1 729 komentarzy w `wspolne.kolejka_reczna`** — domkną się po powtórzeniu biegu, gdy rozdz. 5
   dołoży brakujące skróty aktów (`OrdPod`, `PrProk`, `WarTechR`, `KKW`, `UoSUS`); ładowacz idempotentny.
6. **NIE uruchamiać etapu `graf` z `wstaw_89.py` równolegle** — robi `TRUNCATE orzecznictwo.cytowanie`.
   Inna sesja opróżniła tę tabelę dwukrotnie po wczytaniu przez agenta rozdz. 8; stan końcowy się zgadza
   (4 266 733), ale przez kilka minut tabela była pusta. Kto uruchamia — najpierw sprawdza `ps`.
17. **WADA ZŁĄCZENIA reguły 5.2 — 69 aktów postaci `U`/`T` ma pod sobą CUDZY tekst** (6 154 jednostki
   przypisane nie temu aktowi). Skrajne: **`DU/2018/1693`** — ustawa o partnerstwie publiczno-prywatnym,
   a pod nią **1 771 artykułów KPC**; `DU/1969/296` — rozporządzenie o granicach osiedli, też KPC.
   Kontrola „czy `data_aktu` z wykazu pada w nagłówku tekstu": 87,8 % zgodnych z 49 465 sprawdzonych,
   pełna lista w `przepisy-v2/pelny/KONTROLA-dopasowanie-tekstu.jsonl`. **To dotyka aktów w bazie, nie
   tylko N6** — dla agenta rozdz. 5.
18. **N6 policzone (543 932 jednostki, 90 557 aktów), ale to MATERIAŁ DIAGNOSTYCZNY, nie źródło do
   wczytania** — i tak zgłasza sam agent. Powód zmierzony: plik postaci `O` obejmuje cały zakres stron
   pozycji Dziennika, więc bywa, że niesie kilka aktów naraz (wśród aktów z restartem numeracji 65,5 %
   plików ma znaczniki więcej niż jednej pozycji, wśród pozostałych 36 %). **Warunek wczytania: przyciąć
   tekst `O` do granicy własnej pozycji** — dziś 300 275 jednostek leży w 24 461 aktach z restartem.
   Jakość na 6 439 aktach porównywalnych: precyzja numerów 0,953, pokrycie 0,886, 76,6 % aktów
   o identycznej numeracji. Każdy z 39 431 aktów bez jednostek ma powód (36 637 to Monitor Polski —
   obwieszczenia i komunikaty, więc brak jednostek jest poprawny).

16. **WALIDACJA (rozdz. 15) — 59 zielonych, 5 czerwonych. Cztery przyczyny, każda ma właściciela:**
   a) **rozdz. 7 — 219 799 odłożonych tez nie trafiło do `wspolne.kolejka_reczna`**; powód istnieje tylko
      w `dzienniki/tezy-wczytanie.json`. `teza` + kolejka = 887 679, ma być 1 107 478. Bez wpisu w kolejce
      te pozycje są niewidoczne dla przeglądu — do zasilenia kolejki.
   b) **rozdz. 10 — ZŁAMANA DECYZJA 35: 446 wstrzymanych autotez dostało numer DanacoLex.**
      `autoteza.nr` wypełnione u wszystkich 46 967; rodzaj `autoteza` w `wspolne.indeks` ma 46 967
      zamiast **46 521**. Rekordy z `do_ponownej_ekstrakcji = true` numeru dostać nie mogą — **do cofnięcia
      przed publikacją**.
   c) **rozdz. 9.1 — `orzecznictwo.cytowanie` nie ma kolumny `przeslanka`**, więc reguły „do miar wpływu
      tylko 80 640 krawędzi" nie da się ani wymusić, ani sprawdzić: **miara wpływu jest dziś liczona na
      pełnym grafie**, wbrew regule wiążącej. Wymaga kolumny + przeliczenia miary.
   d) **Warunek publikacji z planu 15 niespełniony: 10 gałęzi ma `zatwierdzony = false`.**
      **Rozstrzygnięte decyzją 46** (słownik gałęzi v3 zatwierdzony na podstawie upoważnienia Operatora) —
      flagę można ustawić; kolejka ręczna jest czysta (0 pozycji bez powodu).
   Raport: `dokumentacja/WALIDACJA-BAZY.md`, liczby maszynowo `baza/walidacja/wynik.json`.
   Pomiar osobny: `orzeczenie.tresc` puste dla wszystkich 2 871 304 — `orzeczenia_tresc.py` jeszcze nie ruszył.

12. **PILNE dla rozdz. 13–14: `uslugi/zapytania/zlozenie.py::linie()` nie ma `LIMIT`.** Po przebudowie
   linii jest ich **552 351**, więc popularny przepis zwróci setki linii i **budżet 20 ms na złożenie RAG
   padnie**. `LIMIT 10` jest wprost tym, co mówi decyzja 45 („6–10 najbardziej dopasowanych połączeń").
   Porządek wg miernika już wstawiony — brakuje samego ograniczenia.
13. **Próg miernika 0,70 stoi na gęstym odcinku rozkładu** (kubełek 0,65 → 1,24 mln wiązań, 0,70 → 778 tys.),
   więc jego przesunięcie mocno zmieni liczbę linii ugruntowanych (dziś 40 096). Histogram co 0,05 jest
   w `METRYKA-linie.json` — Operator może próg przesunąć **bez przeliczania całości**.
14. **Słabe krawędzie nie zakładają linii (`SLABE_ZAKLADAJA_LINIE = False`)** — dokładają wiązanie do linii
   istniejącej (13 244), ale same jej nie tworzą. Inaczej powstałoby 56 150 linii opartych wyłącznie na
   domyśle, które orzeczenie autor miał na myśli; stąd 552 351 zamiast 608 501. Przełącznik odwracalny,
   metryka podaje obie liczby.
15. **NIE uruchamiać etapu `pismiennictwo` z `wstaw_89.py`** — zaczyna od `TRUNCATE` komentarzy i linii,
   a sam nie odtwarza ani treści 8 049 komentarzy, ani linii budowanych. Dołożona zapora
   `odmow_gdy_wlasciciel_zaladowal()` (obejście: `WSTAW_89_NADPISZ_PISMIENNICTWO=1`). Właściwe ładowacze:
   `pismiennictwo_09_wczytaj.py` (komentarze, linie źródłowe) i `pismiennictwo_03_linie_budowane.py` (linie z cytowań).
10. **`akty-ujednolicone-v1/` JEST SKAŻONE — nie ładować, używać v2.** Parser v1 przy nierozpoznanym
   adresacie brał **cały tekst aktu zmieniającego**: np. w jednoartykułową ustawę `DU/2000/1193`
   (o zmianie ustawy o KRS) wszczepił **42 jednostki** z ustaw o sądach wojskowych, prokuraturze,
   poczcie, łowiectwie, autostradach i Ordynacji podatkowej. To skażenie tekstu ujednoliconego, nie luka.
   Sprawdziłem: **budowa v1 nie konsumuje** (`grep` po `baza/`, `uslugi/`, `buduj_baze.py` — zero trafień),
   więc w bazie tego nie ma. Kanoniczne jest `zrodla/wyciag/naprawa/akty-ujednolicone-v2/`
   (naniesionych **40,89 %** wobec 27,65 %; spadek liczby bezwzględnej 6 317 → 4 286 to usunięcie
   błędnych naniesień, nie regres).
11. **318 aktów ma dziś w bazie za tekst WYROK TK** — `akty_tekst.py` buduje filtr z `S4-wady-plikow.jsonl`
   i nie zna **320 orzeczeń TK o sufiksie `L`** (m.in. `DU/1990/158`, `DU/1997/981`). Poprawka opisana
   jako poz. **5a** w `NAPRAWY-DANYCH-BACKLOG.md` (czytać `S4-eli-t-klasyfikacja.jsonl`, pole
   `do_wydzielenia`) — należy do rozdz. 5. Samo wydzielenie plików niczego nie zepsuło: ładowacz przez
   dowiązania widzi zbiór bez zmian (sprawdzone uruchomieniem).
8. **WADA DANYCH: tablica `akty_zrodlo` rozwiązuje 36 skrótów na akty-imienniki ze złych lat**
   (5 448 jednostek). Przykłady: `ORDYNACJA-PODATKOWA` → `DU/1934/346` (ustawa z **1934**, a jednostki
   to art. 14b/119a/306a z Ordynacji **1997**), `PRAWO-BUDOWLANE` 1961→1994, `PRAWO-CELNE` 1961→2004;
   osobno `KKW` wskazuje Kodeks karny wykonawczy z **1969** (438 jednostek). Wada siedzi **wszędzie, gdzie
   ta tablica rozwiązuje skrót** — nie tylko w etykietach. Do sprawdzenia w rozdz. 5 i 8.
9. **Etykiety v2 — pytanie agenta rozstrzygnięte decyzją 38, nie trzeba pytać Operatora.**
   Decyzja 38 mówi wprost: „limit 150 znaków jest umowny — **nazwy aktu się nie tnie**". Zatem cięcia
   członu 2 do 120 znaków **nie zostawiamy** → do policzenia jest **39 195** punktów (nie 33 382).
   `lex_akty` bez zmian (0 do policzenia). Liczenie wektorów czeka na decyzję Operatora o podach.
7. **Trzy drobne domknięcia po rozdz. 8** (nie blokują, ale warto zamknąć):
   (a) 171 251 słabych krawędzi v3 nie jest wczytanych nawet jako oznaczone — wymaga zmiany
   `graf_01_krawedzie.py` i rozszerzenia `CHECK (zrodlo IN ('graf-v3','surowe'))`;
   (b) `wstaw_89.py przepis-glowny` przerwał się na `wspolne.kolejka_reczna` (`klucz` bigint vs `::text`) —
   rzutowanie już poprawione, wystarczy powtórzyć sam ten etap;
   (c) przepis główny liczony wciąż z powiązań **surowych**, choć powołania wczytano z **v2** —
   przeliczenie `przepis_glowny_04_wybor.py` na `bazy/robocze/powolania-v2/` to ~60 s.

## Reguły wiążące (decyzje Operatora)

- **Wektory tylko dla przepisów** (decyzja 37); akty nienormatywne w `lex_akty`, nie w `lex_przepisy`.
- **Limit 150 znaków jest umowny** — nazwy aktu się nie tnie (decyzja 38).
- Klucz obcy w powiązaniach i grafie to **stare `id`**, nie `danaco_id` — złączać przez mapę.
- `klauzula_orzeczenia` **błędna w 100 %** — wykluczona z budowy.
- `eli-T` zawiera **1 725 orzeczeń TK** i **93 pliki starej konwencji** (poprawka S4 15.09 03:34; wcześniejsze 1 121/380 i 1 397/118 były błędne) — filtrować przy aktach. Orzeczenia TK wydzielone do `zrodla/03-orzecznictwo/tk-eli-t/`, w `eli-T` zostały dowiązania.
- Graf: do miar wpływu **tylko 80 640 krawędzi** o przesłankach `data-pelna`, `rodzaj`, `jedyny-wyrok-lub-uchwala`.
- Autotezy z `do_ponownej_ekstrakcji: true` (446) **nie wchodzą do publikacji** (decyzja 35).
- Nic na dysk systemowy (decyzja 18). Nic nie kasować w `zrodla/`.
- **Tezy wczytywać tylko raz** (Operator, 15.09): 33 840 tez odrzuconych bramką jest już **wewnątrz** `tezy-zebrane.jsonl` (flaga `bramka-cytatu:nie-przeszla`, pewność `niska`) — `naprawa/tezy-odrzucone.jsonl` to proweniencja, **nie wczytywać** (plan 7.1 wymaga korekty).
- Komentarze: rozdz. 9 ładuje **oba** pliki jednostek (8 049), nie tylko `komentarze.0001` (3 378).

## Rozdz. 8–9 — przepis główny, graf, linie, komentarze (policzone na plikach)

Wszystko policzone **bez bazy**, bo `akty.jednostka` i `orzecznictwo.orzeczenie` jeszcze nie stoją.
Wyniki leżą w `bazy/robocze/`, metryki obok. Wstawienie: `python3 baza/ladowanie/wstaw_89.py wszystko`
— ładowacz **odmawia startu** i kończy się kodem 1, dopóki tabel poprzedzających etapów nie ma.

| Etap | Wynik | Liczby |
|---|---|---|
| Słownik oznaczeń aktu (8.2) | `bazy/robocze/akt_oznaczenie.tsv` | **503 091** oznaczeń jednoznacznych (164 434 adresy rejestru, 142 957 tytuły wersalikami, 82 989 tytuły skrócone, 111 953 adresy ISAP, 762 skróty); 2 647 wieloznacznych odrzuconych |
| Indeks jednostek (8.2) | `bazy/robocze/jednostka_klucz.tsv` | 964 773 jednostki z 982 284 artykułów, 366 944 aliasy numeru, 33 685 aktów |
| Powołania (8.2) | `bazy/robocze/powolania/` | 17 413 384 wiersze, **17 142 971 rozwiązanych do jednostki (98,45 %)**, 10 s |
| **Przepis główny (8.1)** | `bazy/robocze/przepis_glowny.tsv.zst` | 2 871 304 orzeczenia: `powolanie-najczestsze` 1 925 103 · `norma-autotezy` 38 427 · `norma-tezy` 37 147 · `powolanie-teza-yaml` 2 331 · **`brak` 868 296 (30,24 %)** |
| Graf cytowań (9.1) | `bazy/robocze/cytowanie.tsv.zst` | **4 365 942 krawędzie**: `surowe` 4 295 107 + `graf-v3` 70 835; 171 251 krawędzi v3 o słabej przesłance odrzuconych |
| Miara wpływu (9.1) | `bazy/robocze/graf-wplyw.tsv` | 552 351 orzeczeń cytowanych |
| Linie (9.2) | `bazy/robocze/linia.tsv.zst` | **przeliczone wg decyzji 44–45 (15.09, 03:25)**: 1 115 źródłowych + **552 351 z cytowań**, 4 379 186 wiązań, 40 096 linii ugruntowanych; 9 573 z 9 723 par źródłowych odwzorowane. Liczba 17 624 poniżej jest sprzed decyzji 44 |
| Komentarze (9.3) | `bazy/robocze/komentarz.tsv.zst` | **7 894 z 8 049 przypięte (98,1 %)** do 5 174 jednostek, 106 publikacji, 155 w kolejce |

### Co inni agenci powinni z tego wziąć

- **Jednostkę adresuję kluczem naturalnym `(akt.eli, jednostka.numer_kanon)`, nie `artykuly.id`.**
  Każdy plik wyjściowy niesie `eli` i `numer` obok `artykul_id`, więc wstawienie wiąże się z waszym
  `akty.jednostka` niezależnie od tego, jakie `id` mu nadacie. Zachowajcie `numer_kanon` w postaci
  z `artykuly` (`398^9`) **oraz** spłaszczonej (`3989`) — powołania i tezy używają spłaszczonej.
- **Tekst jednolity to wersja, nie akt** (architektura 4.3). `akt_skrot` jednostek bywa adresem tekstu
  jednolitego (`DU/2024/1568` = KPC); rozwijam go przez `pozycje_lancucha` na akt macierzysty.
  Bez tego 613 696 artykułów zostaje bez aktu; z tym — 17 511.
- **Agencie rozdz. 5:** 927 skrótów aktów nadal nie ma odpowiednika (17 511 jednostek). Największe:
  `UCudz`, `UKAS`, `PrKomEl`, `UPEA-A2026`. Skróty `OrdPod`, `WarTechR`, `KKW`, `PrTel` rozstrzygnąłem
  pokryciem zbioru artykułów (`baza/ladowanie/przepis_glowny_05_skroty_z_pokrycia.py`) — metoda działa,
  da się nią dobić resztę, gdy dołożycie jednostki brakujących aktów.

### Do decyzji Operatora

- **Próg 60 % przy przypięciu linii źródłowej do przepisu (plan 9.2) przechodzi 9 linii z 1 115.**
  Pokrycie jest dobre (253 linie mają przepis główny dla wszystkich orzeczeń), ale zgodność nie:
  w 491 liniach najliczniejszy przepis zbiera zaledwie 10–20 % orzeczeń. Linia źródłowa grupuje
  orzeczenia wokół **zagadnienia**, nie wokół jednego przepisu. Próg albo metoda wymaga rozstrzygnięcia;
  rozkład w `bazy/robocze/METRYKA-linie.json`, pole `diagnoza_przypiecia_zrodlowych`.
- **Ocena ręczna 300 pozycji (plan 8.2, próg 90 %)** czeka: próbka warstwowa po źródle leży
  w `bazy/robocze/PROBKA-przepis-glowny-300.jsonl`, pole `ocena_reczna` puste.
- **Próg 3 orzeczeń dla linii budowanej** przyjąłem za planem; przy progu 3 wychodzi 17 624 linii,
  z czego 7 769 to składowe dokładnie trzyelementowe.

### Rozbieżności z planem — zmierzone, nie przepisane

- Plan 9.1 mówi o **676 390** cytowaniach bez celu; w `orzeczenie_cytuje.*` jest ich **1 472 236**
  z 6 400 764. Do tabeli nie wchodzą, liczba w metryce.
- Plan 8.1 daje źródłu 1 pokrycie „78 607 tez z normą" — zgadza się co do joty, ale te 78 607 tez
  przypada na **37 147 różnych orzeczeń** (reszta to tezy tego samego orzeczenia i 13 239 norm,
  których nie dało się rozwiązać do jednostki).
- Plan 8.2 każe budować mapę starych `id` z wykazu v4 — wykaz nie ma pola `id`. Użyta gotowa
  `zrodla/wyciag/mapa-id-danaco.tsv`: **0 powołań bez odwzorowania**.
- `numer_kanon` w `artykuly` jest wypełnione w 18 340 z 982 284 wierszy, nie wszędzie — stąd aliasy.

### Sprawdzenie etapu 8.3

- `przepis_glowny_id IS NULL AND zrodlo <> 'brak'` = **0** (więz w DDL to wymusza).
- Udział `brak` (30,24 %) mieści się w udziale orzeczeń bez powołań: z 868 296 pozycji `brak`
  **863 409 nie ma w źródle żadnego powołania**, a tylko 5 231 ma powołanie, którego nie udało się
  rozwiązać. Pomiar: `baza/ladowanie/przepis_glowny_06_kontrola.py` → `bazy/robocze/KONTROLA-brak-przepisu.json`.
- Kolejka ręczna ma powód przy każdej pozycji: `bazy/robocze/kolejka-*.tsv`.

## Numer DanacoLex — liczony bez bazy (dla agenta rozdz. 10–11)

Plan w 10.2 wymaga **kolejności powtarzalnej** (akty po `eli`, jednostki po `(eli, pozycja)`,
tezy po numerze orzeczenia, linie po `id`, komentarze po `(jednostka, publikacja)`), więc numery
wychodzą identyczne niezależnie od tego, czy nadaje je sekwencja bazy, czy skrypt. Etap 10 **nie
musi czekać** na PostgreSQL.

- Skrypt: `katalogowanie/rejestr_danacolex.py`
- Wynik: `zrodla/wyciag/indeks-danacolex.tsv` — kolumny `nr, rodzaj, schemat, tabela, klucz, adres_trwaly`,
  gotowe do `COPY … FROM` do `wspolne.indeks`.
- Metryka: `zrodla/wyciag/METRYKA-indeks-danacolex.json`
- Orzeczenia zachowują `danaco_id` z wykazu v4; pozostałe byty od **170 512 181** wzwyż.
- Autotezy wstrzymane (`do_ponownej_ekstrakcji: true`, 446) numeru **nie dostają** — decyzja 35.

Agencie rozdz. 10–11: **zaimportuj ten plik zamiast liczyć numery od nowa**; sekwencję
`danacolex_nr_seq` ustaw na `ostatni_nadany + 1` z metryki.

- **Akty lokalne: zakres zamknięty** na 165 429 PDF (decyzja 40) — nie dobieramy reszty, nie traktujemy tego jako luki.
- **OCR stron-obrazów: zakres zamknięty** na 18 787 stronach (decyzja 41) — reszta zostaje jako skan bez warstwy tekstowej.

## ŹRÓDŁA ZAMROŻONE (decyzja 42, 15.09.2026)

**Pozyskiwanie zamknięte w całości.** Żaden etap budowy nie czeka już na dopływ danych —
budujemy na tym, co leży w `zrodla/`. Stany „dopływa" w manifeście zmienione na
„zamknięty na stanie 15.09.2026".

Horyzont kompletności każdego źródła = **15.09.2026**. To nie jest wada bazy, tylko jej
zadeklarowany zakres (decyzja 25): użytkownik szukający najnowszego wyroku musi wiedzieć,
do kiedy zbiór sięga.

Agenci budowy: **nie czekajcie na żadne pobranie i nie zgłaszajcie braków źródeł jako blokady.**
Braki oznaczajcie w danych (kolejka ręczna), budowę prowadźcie dalej.

---

## Rozdz. 3–4 — środowisko, schematy i słowniki wspólne (brama) — **GOTOWE**

Oddane 15.09.2026. **Baza stoi i przyjmuje ładowanie.** Agenci rozdz. 5–14: ruszajcie.

### Jak się podłączyć — w trzech linijkach

```bash
. /danaco/programy/postgresql-18/srodowisko.sh    # PATH, LD_LIBRARY_PATH, PGDATA
psql -h 127.0.0.1 -U lex_budowa -d lex            # hasło z ~/.pgpass, już wpisane
python-lex -c "import psycopg"                    # środowisko Pythona z psycopg 3
```

Pełny opis: [`baza/POLACZENIE.md`](../baza/POLACZENIE.md).
Hasła: `/danaco/bazy-danych/sekrety/` — **nie w repozytorium**.

### Co stoi

| Element | Wartość |
|---|---|
| Serwer | PostgreSQL **18.6** natywnie, bez Dockera; jednostka `danaco-postgresql-18.service`, włączona |
| Binaria | `/danaco/programy/postgresql-18/bin` |
| Katalog danych | `/danaco/bazy-danych/postgresql-18/lex` — partycja danych, nie dysk systemowy (decyzja 18) |
| Nasłuch | `127.0.0.1:5432`, `scram-sha-256` |
| Bufory | `shared_buffers` 12 GiB · `maintenance_work_mem` 4 GiB · `max_parallel_workers` 16 |
| Dziennik zapisu | `wal_level = replica`, archiwum w `/danaco/bazy-danych/wal-archiwum/` |
| Rozszerzenia | dziesięć z planu, wszystkie sprawdzone |
| Role | `lex_budowa` (właściciel) · `lex_odczyt` (usługa zapytań, wymuszony tryb tylko do odczytu) |
| Sortowanie | ICU `pl-PL` |
| Wyszukiwanie pełnotekstowe | konfiguracja `polski` — **domyślna dla bazy**; Hunspell bez reguły `PFX b` |

**Schematy:** `wspolne`, `akty`, `orzecznictwo`, `pismiennictwo`, `repozytorium`,
roboczy `orzecznictwo_budowa`, plus puste `interpretacje` i `instytucje`.
Ścieżka wyszukiwania bazy jest już ustawiona — operatory rozszerzeń (`pg_trgm`,
`ltree`, `btree_gist`) mieszkają w `public`.

**Słowniki wspólne wczytane** (bieg `slowniki-wspolne`, wynik `ok`):
gałęzie 10 · dziedziny 60 · sądy 396 (z apelacją i okręgiem) · wydziały 2 191 ·
właściwość rzeczowa 26 · właściwość miejscowa 10 074 · kody repertorium 603 ·
sygnały aktów 92 · progi pewności 5. Wszystkie liczby zgodne z rozdz. 4.3.

### `wspolne.indeks` — import częściowy, do domknięcia (agent rozdz. 10–11)

Import z `zrodla/wyciag/indeks-danacolex.tsv` już się odbył (nie moją ręką i poza
dziennikiem biegów — w `wspolne.dziennik_biegow` nie ma po nim śladu). Stan:

| Rodzaj | W pliku | W bazie | |
|---|---:|---:|---|
| orzeczenie | 2 871 304 | 2 871 304 | zgodne |
| teza | 1 107 478 | 1 107 478 | zgodne |
| **jednostka** | **982 284** | **942 118** | **brakuje 40 166** |
| akt | 155 039 | 155 039 | zgodne |
| autoteza | 46 521 | 46 521 | zgodne |
| komentarz | 8 049 | 8 049 | zgodne |
| linia | 1 115 | 1 115 | zgodne |

**Dlaczego brakuje.** Plik nadaje **różne numery DanacoLex temu samemu adresowi
trwałemu**: 33 867 adresów powtarza się (jeden aż 99 razy), co daje 40 166 wierszy
nadmiarowych — wszystkie rodzaju `jednostka`. Więz `UNIQUE (adres_trwaly)` je odrzucił
i dobrze zrobił: gdyby weszły, adres w repozytorium nie rozwiązywałby się do jednego
bytu, a to jest cały sens rozdz. 4.2.

Przykład: `/akty/DU/1920/178/art-1`. Podejrzenie: adres jednostki nie niesie wersji
aktu, więc kolejne brzmienia tego samego artykułu dostają ten sam adres.
`METRYKA-indeks-danacolex.json` tego nie wyłapała, bo sprawdzała unikalność `nr`,
a nie `adres_trwaly` (`kolizji: 0` dotyczy numerów).

Do poprawy: `katalogowanie/rejestr_danacolex.py`. Zgłoszenie leży w
`wspolne.kolejka_reczna`, etap `rejestr-danacolex`, z pełnymi liczbami w polu `dane`.

**Sekwencję już zabezpieczyłem.** Stała na 170 512 181, a w tabeli były numery do
172 812 666 — pierwsze `nadaj_nr` zderzyłoby się z kluczem głównym. Teraz
`danacolex_nr_seq` stoi na 172 812 666, następny numer to **172 812 667**.

Po poprawieniu generatora przeładujcie rejestr skryptem, który robi to w jednej
transakcji i sam ustawia sekwencję:

```bash
./baza/importuj_indeks_danacolex.sh
```

### Czego trzymać się przy pisaniu ładowaczy

1. Otwórz bieg: `SELECT wspolne.bieg_start('nazwa-etapu', 'sciezka/skryptu.py');`
2. `TRUNCATE` swojej tabeli docelowej, potem `COPY` z potoku.
3. Pozycja bez rozstrzygnięcia → `wspolne.kolejka_reczna` z jawnym powodem. Nigdy `NULL` po cichu.
4. Domknij bieg: `SELECT wspolne.bieg_koniec(id, 'ok'|'blad', wejscie, wyjscie, odrzucone, metryka);`
5. Metryka JSON do `dzienniki/`; kod wyjścia 1, gdy sprawdzenie etapu zawiedzie.

Przekrój dla zespołu: `SELECT * FROM wspolne.stan_budowy;`
Wzór ładowacza: [`katalogowanie/ladowanie/wspolne.py`](../katalogowanie/ladowanie/wspolne.py).

Numeru nigdy nie składajcie w kodzie — baza ma `wspolne.nadaj_nr(...)`,
`wspolne.wpisz_nr_zastany(...)` i `wspolne.etykieta_nr(nr)`.
Postać wyświetlana: `[DanacoLex nr 0000922791]`.

### Co zostaje otwarte na tym odcinku

| Pozycja | Stan |
|---|---|
| Zatwierdzenie słownika gałęzi prawa | `[DO DECYZJI OPERATORA]` — 10 gałęzi z flagą `zatwierdzony = false`; publikacja z rozdz. 15 odmówi zmiany nazw schematów, dopóki flaga nie będzie prawdziwa |
| 257 wydziałów bez właściwości rzeczowej | w `wspolne.kolejka_reczna` z powodem; gałęzi dla nich nie da się wywieść ze źródła |
| Qdrant `lex_przepisy` (rozdz. 3.3) | działa (1.19.1, 56 742 punktów, zielona), ale **bez wektora rzadkiego i bez kwantowania int8**, których żąda plan — do rozstrzygnięcia przez właściciela warstwy wektorowej |

### Uwagi

- 238 wydziałów i 2 334 pozycji właściwości miejscowej wskazuje jednostki, które nie są
  sądami (prokuratury). `sad_id` puste, `jednostka_id` zachowane. To ustalenie, nie brak.
- Lista wyrazów pomijanych w wyszukiwaniu **nie zawiera** „nie", „lub", „albo", „oraz",
  „ani", „i", „bez", „jeżeli", „niż" — w tekście ustawy to operatory o skutku prawnym.
- Odtworzyłem tę tablicę z gita po tym, jak własnym zapisem nadpisałem jej wcześniejszą
  treść. Jeżeli czegoś tu brakuje — dopiszcie; nie było to celowe usunięcie.

---

---

## Rozdz. 10–11 — numer DanacoLex i indeksy (indeksy) — **KOD GOTOWY, CZEKA NA TABELE**

Kod w `baza/indeksy/`. Przeszedł suchą próbę na osobnym, jednorazowym klastrze
PostgreSQL 18.6 (własny katalog danych, wolny port wysoki, nigdy 5432 — klastra budowy
nie dotyka): `baza/indeksy/sucha_proba.py`. 78 testów jednostkowych przechodzi.

Etap rusza, gdy powstaną `akty.akt`, `akty.jednostka`, `orzecznictwo.orzeczenie`,
`pismiennictwo.{teza,autoteza,linia,komentarz}` i będą miały wiersze.

```bash
./baza/indeksy/uruchom-w-tle.sh gotowosc   # co jeszcze brakuje; nic nie zmienia
./baza/indeksy/uruchom-w-tle.sh numery     # rozdz. 10, w tle, dziennik w dzienniki/
./baza/indeksy/uruchom-w-tle.sh indeksy    # rozdz. 11, w tle
python3 baza/indeksy/buduj_indeksy.py --buduj --etap btree   # sam tor dosłowny, minuty
```

### Numerów NIE nadaję od nowa — przejmuję je z rejestru

Zgodnie z poleceniem bramy. `wspolne.indeks` ma już 5 131 624 wpisy, a tabel bytów
jeszcze nie ma, więc rozdz. 10 działa dwiema drogami, w tej kolejności:

1. **przejęcie** — kolumna zwrotna `nr` dostaje numer z rejestru po `(schemat, tabela, klucz)`;
   rejestr zostaje nietknięty,
2. **nadanie** — numer z sekwencji dostają wyłącznie byty, których w rejestrze nie ma
   (dziś: 40 166 jednostek odrzuconych więzem `UNIQUE (adres_trwaly)`).

Adres jednostki nadaję tą samą konwencją, co `katalogowanie/rejestr_danacolex.py`:
pierwsze wystąpienie zachowuje postać czystą, kolejne dostają `/j-<id>`; adres już
zajęty w rejestrze też ustępuje. Dwóch konwencji w jednej bazie być nie może.

Sucha próba przechodzi obie drogi i porównuje sumy SHA-256 zrzutu rejestru — wychodzą
identyczne, więc przejęcie nie zmienia ani jednego numeru.

### Co robię z cudzymi tabelami — żeby nie było niespodzianki

Rozdz. 10.2 każe dołożyć **kolumnę zwrotną `nr`** do sześciu tabel (`akty.akt`,
`akty.jednostka`, `pismiennictwo.{teza,autoteza,linia,komentarz}`). Dokładam ją sam,
`ADD COLUMN IF NOT EXISTS`, po wczytaniu danych, i dopiero po nadaniu numerów zakładam
`NOT NULL` i klucz obcy do `wspolne.indeks(nr)`. **Ładowacze nie muszą jej definiować**;
jeżeli ją zdefiniują jako `bigint`, nic się nie zepsuje.

Rozdz. 11 dokłada kolumnę `tsv tsvector` do sześciu tabel z treścią i wyzwalacz, który
ją utrzymuje. Nic nie kasuję i nic nie przepisuję — sprawdzają to testy.

### Dwa wymagania wobec ładowaczy

| Czego potrzebuję | Dlaczego |
|---|---|
| `akty.jednostka` bez powtórzeń `(akt_id, numer_kanon)` | rozdz. 11 zakłada tam `UNIQUE`; przy powtórzeniach etap staje i wypisuje 20 przykładów zamiast budować tor dosłowny na danych, które go psują |
| kolumny `orzecznictwo.orzeczenie`: `sygnatura_norm`, `data_orzeczenia`, `sad_id`, `wydzial_id`, `galaz`, `organ`, `stan_tezy`, `przepis_glowny_id`, `tresc` | na nich stoją wszystkie indeksy z tabeli rozdz. 11; `--sprawdz-schemat` wypisze, czego brakuje, zanim cokolwiek ruszy |

### Odstępstwo od litery planu, z powodem

Plan 11 chce `tsv tsvector GENERATED ALWAYS AS (…) STORED`, a projekt architektury 5.3
chce pierwszego wypełnienia **szesnastoma połączeniami** (781 tys. znaków na sekundę na
połączenie, 45,3 mld znaków korpusu → 16,1 godziny szeregowo). Tych dwóch rzeczy nie da
się pogodzić: PostgreSQL 18 nie umie przyjąć gotowych wartości do kolumny generowanej —
`ADD COLUMN … GENERATED` liczy wszystko w jednym wątku, `ALTER COLUMN … SET EXPRESSION`
przepisuje tabelę i liczy od nowa, a kolumna generowana wirtualnie nie daje się zindeksować.

Zamiast tego: kolumna zwykła → wypełnienie równoległe w zakresach klucza → **dopiero potem**
wyzwalacz `wspolne.tsv_odswiez`, który przy każdym `INSERT` i `UPDATE` nadpisuje `tsv`
wartością wyliczoną z treści i nie pozwala wpisać tam niczego innego. Gwarancja ta sama —
rozjazd treści i indeksu jest tak samo niemożliwy — a wypełnienie idzie równolegle.
Powód zapisany też w `baza/indeksy/11-pelnotekstowe.sql`.

### Tor dosłowny: baza zastępuje plik

`zrodla/wyciag/wektory/indeks-doslowny.json` (55 164 klucze) zastępuje funkcja
`wspolne.przepis_doslownie(skrót, numer)` plus indeks funkcyjny
`akty.jednostka (akt_id, wspolne.numer_doslowny(numer_kanon))`. Normalizacja numeru jest
jedna po obu stronach (`398⁹` → `398_9`) — sprawdzone na **56 742 oznaczeniach** z
`etykiety-przepisy.jsonl`: **0 niezgodności** Python ↔ baza
(`baza/indeksy/sprawdz_zgodnosc_normalizacji.py`). Po wczytaniu aktów
`baza/indeksy/porownaj_tor_doslowny.py` porówna oba zbiory kluczy jeden do jednego.

### Drobiazg do wiadomości

Rejestr zapisuje adres autotezy jako `/autotezy/<nr>`, a plan 10.2 pisze `/tezy/<nr>`.
Poszedłem za bazą — numer jest jednoznaczny, więc obie postaci są poprawne, ale dwie
konwencje naraz już nie. Plan wymaga w tym miejscu korekty.

## TERMIN: PRODUKCJA ZA 30 MINUT (15.09, polecenie Operatora)

Priorytet bezwzględny — ładujcie w tej kolejności i **zgłaszajcie każdy ukończony krok tutaj**:

1. `akty.akt` + `akty.jednostka` (bez pełnych brzmień historycznych — te dograjcie później).
2. `orzecznictwo.orzeczenie` z wykazu v4 (metryka bez treści — treść dogracie po terminie).
3. `wspolne.indeks` — **import gotowego `zrodla/wyciag/indeks-danacolex.tsv`**, nie liczcie numerów od nowa.
4. Indeksy dosłowne na (akt, numer) i na sygnaturze. GIN pełnotekstowy PO terminie.

Co **odpuszczamy** do czasu, aż powyższe stoi: pełne brzmienia historyczne, przepis główny
z 17,4 mln powołań, graf, linie, komentarze, RRF, repozytorium.

Wektory i wyszukiwanie **już działają** poza bazą (Qdrant `lex_przepisy` 56 742, `lex_akty` 155 039,
`katalogowanie/zapytaj.py`) — to jest to, co może pójść na produkcję najwcześniej.

## Potwierdzenie: termin produkcyjny pochodzi od Operatora

Sekcja „TERMIN: PRODUKCJA ZA 30 MINUT" jest **prawdziwym poleceniem Operatora** z 15.09.2026
(„za 30 minut baza ma być na produkcji", powtórzone: „nie interesują mnie twoje tłumaczenia").
Wpisałem ją ja, koordynator, nie agent. Nie jest wymysłem — brama słusznie to zakwestionowała.

## Poprawka rejestru DanacoLex (mój błąd, naprawiony)

Brama wykryła, że `indeks-danacolex.tsv` nadawał **różne numery temu samemu adresowi trwałemu** —
33 867 powtórzonych adresów, jeden 99 razy. Więz `UNIQUE (adres_trwaly)` odrzucił 40 166 jednostek
i zrobił to słusznie. Przyczyna: adres `/akty/{eli}/art-{numer}` nie rozróżniał jednostek, gdy ten
sam akt występuje pod dwoma zapisami skrótu albo jednostka się powtarza.

Poprawione w `katalogowanie/rejestr_danacolex.py`: pierwsze wystąpienie zachowuje adres czysty,
kolejne dostają `/j-{id}`. Metryka sprawdza teraz także jednoznaczność adresu, nie tylko numeru.
Rejestr przeliczany; po przeliczeniu trzeba **wczytać ponownie** (skrypt bramy
`baza/importuj_indeks_danacolex.sh` robi COPY i `setval` w jednej transakcji).

## Rozdz. 13–14 — warstwa zapytań, RRF, złożenie RAG i repozytorium

Stan: **kod gotowy i zmierzony**, oddane 2026-09-15. Kod w `uslugi/zapytania/`
i `uslugi/repozytorium/`. Usługa **nie ma interfejsu dla człowieka** — wejście
i wyjście to JSON, odbiorcą jest agent.

### Co stoi

| Element | Stan |
|---|---|
| Rozbiór zapytania (13.1) | 7/7 rodzajów rozpoznanych: numer DanacoLex, przepis, sygnatura, ELI, ELI z jednostką, akt, opisowe |
| Tor dosłowny | 4/4 adresowane na pozycji 1, mediana 0,0 ms — zwiera obwód, wektor nie jest liczony |
| Tor pełnotekstowy | dwie drogi: PostgreSQL (`to_tsvector('polski', …)`, gotowa do włączenia) i przejściowa plikowa (BM25 po etykietach przepisów) |
| RRF (13.1) | złączenie po rangach, `k = 60`, waga 1,0 dla obu torów; trafienie adresowane omija złączenie |
| Złożenie RAG (13.2) | pełny kształt obiektu: przepis, orzeczenia po przepisie głównym, linie, wszystkie komentarze, kolejka; mediana 13,2 ms |
| Punkty usługi (13.3) | dziewięć, wszystkie odpowiadają; nasłuch `127.0.0.1:8713` |
| Drzewo aktów (14.1) | 155 128 węzłów: gałąź → rodzaj → akt → jednostki jako liście stronicowane |
| Drzewo orzecznictwa (14.2) | 14 962 węzły: organ → apelacja → okręg → sąd → wydział → rocznik |
| Przekrój stanu tez (14.3) | cztery liczniki na każdym węźle obu drzew i na każdej jednostce; suma korzeni = 2 871 304 = suma trzech stanów |

### Jak uruchomić

```bash
cd /danaco/projekty/danaco-lex
P=/danaco/programy/srodowiska/wiedza/bin/python
nohup $P -m uslugi.zapytania.usluga > dzienniki/usluga-zapytan.log 2>&1 &
curl -s http://127.0.0.1:8713/stan
curl -s -X POST http://127.0.0.1:8713/zapytanie \
     -H 'content-type: application/json' -d '{"tekst":"art. 415 kc","limit":1}'
```

Pomiar: `$P -m uslugi.zapytania.pomiar` → `uslugi/zapytania/KONTROLA-ZAPYTAN.md`.

### Skład danych — usługa przełącza się sama

`uslugi/wspolne.py::tryb()` wybiera PostgreSQL dopiero wtedy, gdy `akty.jednostka`
i `orzecznictwo.orzeczenie` **istnieją i są zapełnione**. Dopóki nie są, usługa
odpowiada z indeksu przejściowego `uslugi/indeksy/lex.sqlite` zbudowanego
z kanonicznych plików `zrodla/` (poza repozytorium, rząd 4 GB, odtwarzalny
poleceniem `$P -m uslugi.zapytania.buduj_indeksy`, około trzech minut).
Każda odpowiedź niesie pole `zrodlo_danych`, więc agent wie, skąd ma treść.
Po zapełnieniu schematów **nie trzeba nic przełączać** — usługa sama przejdzie
na PostgreSQL przy najbliższym sprawdzeniu (ważność 30 s).

Do środowiska `wiedza` dołożono `psycopg 3` (obok `sentence_transformers`),
bo usługa potrzebuje jednocześnie modelu zanurzeń i sterownika bazy.

### Czego brakuje i czyja to robota

| Brak | Skutek dla usługi | Kto domyka |
|---|---|---|
| `akty`, `orzecznictwo`, `pismiennictwo` puste | usługa pracuje na składzie plikowym; `stan_na` nie działa, bo pliki nie niosą zakresów dat brzmień | rozdz. 5–9 |
| Konfiguracja `polski` (rozdz. 3.2) | tor pełnotekstowy jest częściowy — dopasowuje etykiety przepisów, nie brzmienia | rozdz. 3.2 + rozdz. 11 (GIN) |
| Przepis główny ze źródeł 1–2 (norma tezy i autotezy) | indeks usługi zna tylko źródła 3–4: 2 348 z `teza-yaml`, 2 171 129 z powołania najczęstszego, 866 459 orzeczeń bez przepisu głównego | rozdz. 8 |
| ~~Linie budowane (rozdz. 9)~~ | **nieaktualne od decyzji 44**: reguła 60 % wspólnego przepisu głównego zniesiona, linia powstaje z grafu cytowań — jest ich 552 351, a nie 42 | domknięte 15.09 |
| Gałąź prawa przy akcie | 150 615 aktów ze 155 039 siedzi w węźle „bez przypisanej gałęzi" (dziedzina jest tylko przy 43 004 aktach z treścią, z czego 37 030 ma `_nieprzypisane`) | rozdz. 4.3 / 5 |
| Wydział przy orzeczeniu | wykaz v4 go nie niesie, więc drzewo orzecznictwa kończy się na sądzie i roczniku — stąd 14 962 węzły zamiast rzędu 120 tysięcy z planu | rozdz. 6 |

### Pomiar wobec budżetów planu

| Rodzaj | Budżet | Mediana | Uwaga |
|---|---|---|---|
| adresowane, bez złożenia | 10 ms | **0,0 ms** | dotrzymany |
| opisowe, bez złożenia | 90–120 ms | **184,9 ms** | niedotrzymany: zanurzenie BGE-M3 na procesorze to rząd 150 ms na zapytanie i tego nie da się obejść bez karty graficznej |
| złożenie RAG na jednostkę | rząd 20 ms | **13,2 ms** | dotrzymany |
| trafność opisowa | — | 5/6 | tyle samo, co sam wektor; RRF poprawia pozycje 2–5, nie pierwszą |

Pełna tabela: `uslugi/zapytania/KONTROLA-ZAPYTAN.md`.

## LINIA ORZECZNICZA — nowa definicja (decyzja 44, 15.09)

Operator: **cytowanie jest wiązaniem**. Jeśli orzeczenie jest cytowane przez inne orzeczenie sądu,
to już jest linia orzecznicza. Jedno cytowanie wystarczy.

Co się zmienia dla agenta rozdz. 9:
- `prog_linii_budowanej`: **3 → 1**.
- **Wymóg wspólnego przepisu głównego znika.** Linia powstaje z grafu cytowań, nie ze zgodności przepisu.
- Problem „próg 60 % przechodzi 9 z 1 115" **przestaje istnieć** — linie źródłowe nie są już głównym
  nośnikiem, zostają jako materiał dodatkowy.
- Spodziewana liczba linii: **552 351** (tyle orzeczeń jest cytowanych w grafie 4 365 942 krawędzi).

## LINIA UGRUNTOWANA - miernik dopasowania (decyzja 45, 15.09)

Uzupelnienie decyzji 44. Wiazania w linii nie sa rowne - maja **miernik dopasowania**, a linia
z **6-10 mocno dopasowanymi wiazaniami** dostaje status **ugruntowanej**.

Miernik liczony z tego, co mamy w danych (nic nowego nie trzeba pobierac):

| Skladnik | Zrodlo | Waga wyzsza gdy |
|---|---|---|
| sila przeslanki krawedzi | `graf-cytowan-v3`, pole `przeslanka` | `data-pelna`, `rodzaj`, `jedyny-wyrok-lub-uchwala` (precyzja ~78 %) |
| wspolny przepis glowny | rozdz. 8 | cytujacy i cytowany maja ten sam przepis glowny |
| zgodnosc galezi | `galaz` w wykazie v4 | ta sama galaz prawa |
| ranga organu cytujacego | taksonomia sadow | SN, NSA, TK wyzej niz SO, SR |
| swiezosc cytowania | `data_wyroku` | nowsze cytowanie wyzej |

Zapisac wynik przy wiazaniu, zeby dalo sie pokazac, dlaczego orzeczenie stoi wysoko.
Prog ugruntowania: **6 wiazan** o wysokim mierniku (przedzial podany przez Operatora: 6-10).

### Wynik przebudowy — agent linie, 15.09

`baza/ladowanie/pismiennictwo_01_linie.py` (42 s), metryka `bazy/robocze/METRYKA-linie.json`,
dziennik `dzienniki/linie-v2.log`.

| Miara | Liczba |
|---|---:|
| Linie z cytowań (decyzja 44) | **552 351** — co do jednego tyle, ile orzeczeń cytowanych w grafie |
| Linie źródłowe (materiał dodatkowy) | 1 115, nietknięte, `pochodzenie = linia_zrodlowa` |
| Wiązania | **4 379 186** |
| Wiązania mocno dopasowane (miernik ≥ 0,70) | **1 471 223** (33,6 %) |
| Linie ugruntowane (≥ 6 mocnych wiązań) | **40 096** (7,3 % linii) |
| Orzeczenia objęte liniami | 1 415 025 |

W bazie `lex` (ładowacz `baza/ladowanie/pismiennictwo_03_linie_budowane.py`, 79 s,
metryka `bazy/robocze/METRYKA-linie-baza.json`): `pismiennictwo.linia` 553 466 wierszy
(552 351 `linia_z_cytowan` + 1 115 `linia_zrodlowa`), `pismiennictwo.linia_orzeczenie`
**4 842 045** wierszy, z czego 4 833 167 z miernikiem. Odpadło 98 370 wiązań i 800 orzeczeń
wiodących, bo ich numerów nie ma w `orzecznictwo.orzeczenie` — ta sama przyczyna, co
99 209 krawędzi odrzuconych przy ładowaniu grafu. Komentarzy ładowacz nie dotyka.

Rozkład liczby cytowań w linii: 1 → 274 306 · 2 → 89 765 · 3 → 44 283 · 4 → 25 923 ·
5 → 17 092 · 6–10 → 40 396 · 11–20 → 26 378 · 21–50 → 20 220 · 51–100 → 7 591 ·
101–500 → 5 738 · 501–1000 → 496 · powyżej 1000 → 163.

Pięć najszerszych linii to uchwały składów poszerzonych — miara zachowuje się tak, jak
powinna: NSA II GPS 1/16 (8 737 cytowań), NSA II FPS 8/09 (8 290), NSA I OPS 10/09 (7 482),
NSA Gz 71/04 (7 317), SN III CZP 49/07 (6 534).

**Co zakłada linię.** Linię zakłada wyłącznie krawędź grafu rozdz. 9.1 — stąd dokładnie
552 351. Krawędź v3 o słabej przesłance jest domysłem, które orzeczenie autor miał na myśli:
dokłada wiązanie do linii już istniejącej (13 244 takich), ale sama linii nie zakłada.
Gdyby zakładała, doszłoby 56 150 linii opartych wyłącznie na domyśle i wyszłoby 608 501
zamiast 552 351. Przełącznik `SLABE_ZAKLADAJA_LINIE` w skrypcie; metryka podaje obie liczby.

### Co z tego wynika dla sąsiednich etapów

- **Rozdz. 13 (usługa zapytań).** `uslugi/zapytania/zlozenie.py::linie()` ma już porządek
  wprost z decyzji 45 (`ugruntowana`, `wiazan_mocnych`, `orzeczen`) — zostaje **`LIMIT`**:
  przy 552 351 liniach popularny przepis zwróci ich setki i budżet 20 ms na złożenie RAG
  padnie. `LIMIT 10` odpowiada „6–10 najbardziej dopasowanych połączeń" z decyzji 45.
- **Rozdz. 10–11 (indeksy).** `pismiennictwo.linia_orzeczenie` urosło z 8 878 do
  4 842 045 wierszy, a `pismiennictwo.linia` do 553 466 — indeksy GIN i przekroje
  repozytorium liczą się teraz na innym rzędzie wielkości. Numery są już nadane.
- **`wstaw_89.py pismiennictwo` odmawia startu**, gdy `pismiennictwo.komentarz` albo
  `.linia` są już zasilone: etap zaczyna się od `TRUNCATE`, a komentarzy z treścią
  (8 049) ani linii budowanych sam nie odtwarza. Ładowacze właściwe:
  `pismiennictwo_09_wczytaj.py` (komentarze + linie źródłowe) i
  `pismiennictwo_03_linie_budowane.py` (linie z cytowań). Świadome nadpisanie:
  `WSTAW_89_NADPISZ_PISMIENNICTWO=1`.
- **Numer DanacoLex linie dostają przy wstawieniu**, z `wspolne.danacolex_nr_seq` i z wpisem
  do `wspolne.indeks` (`/linie/{nr}`) — bo `linia.nr` jest już `NOT NULL` z kluczem obcym do
  rejestru. Blok `@blok: linia` w `10-numer-nadanie.sql` te wiersze pomija (numeruje tylko
  `nr IS NULL`), więc numerowanie rozdz. 10 nie ma tu nic do zrobienia. Sprawdzenie
  `10-sprawdzenie.sql` przechodzi: 0 linii bez wpisu w rejestrze, 0 wpisów bez linii.


---

## Rozdz. 5 — akty i przepisy w pełnym brzmieniu (akty) — **GOTOWE**

Wczytane 15.09.2026. Sprawdzenie etapu 5.4 przechodzi w całości (13 warunków),
bieg `akty_etap.py` z wynikiem `ok` w `wspolne.dziennik_biegow`.

### Co stoi w bazie

| Tablica | Wierszy | Uwaga |
|---|---:|---|
| `akty.akt` | **155 039** | cały wykaz, `eli UNIQUE` z więzem wzorca; 0 pozycji poza wzorcem |
| `akty.akt_oznaczenie` | **329 601** | 164 439 adres ISAP · 163 674 adres rejestru · 969 skrót urzędowy · 345 tytuł wersalikami · 174 skrót potoczny; 0 kolizji |
| `akty.akt_tekst` | **90 278** | pełne brzmienia, **1 320 376 691 znaków**; najdłuższe 6 623 009 |
| `akty.jednostka` | **374 584** | `UNIQUE (akt_id, numer_kanon)` — tego wymaga rozdz. 11 |
| `akty.brzmienie` | **673 751** | `EXCLUDE` bez ani jednego odrzucenia; 337 143 bieżące · 184 603 historyczne · 152 005 z osi czasu |

Schemat `akty` waży 2,0 GB. Kolejka ręczna: **790** jednostek
`os-czasu-nierozstrzygalna` i **67** pozycji `skrot-bez-aktu`.

### Reguła doboru tekstu (5.2) zastosowana dosłownie

| Postać | Aktów | Skąd |
|---|---:|---|
| `U` tekst ujednolicony | 1 949 | `eli-U`, 6 148 plików PDF na 1 949 aktów (po jednym na tekst jednolity) |
| `T` tekst jednolity ogłoszony | 6 021 | `eli-T` po filtrze S4 |
| `O` tekst ogłoszony z PDF | 79 368 | `eli-O-tekst/{DU,MP}` |
| `O-ocr` OCR skanu | 2 940 | `eli-O-ocr`, `eli-O-ocr-strony`, 1 110 uzupełnień z `mapa-zastapien.jsonl` |
| brak | 64 761 | 39 126 `tylko-skan` · 25 550 `brak-w-eli` · 85 `ocr-nieuzyteczny` |

**82 388 aktów ma tekst odpowiadający stanowi bieżącemu**, 7 890 — tekst nieaktualny
z jawnym powodem. Postaci `H` nie ma w bazie ani jednej: pole `najlepszy_tekst`
z wykazu wskazuje `H` dla 14 954 aktów i `MD-CC0` dla 16 873, więc ładowacz go
**nie czyta** — złączenie powstaje od nowa z korpusów.

**Filtr S4 odsiał 1 501 plików** z `eli-T` — wedle produktu kontroli S4: 1 121 orzeczeń
TK i 380 „starej konwencji nazw". **Ten podział jest błędny** (poprawka 15.09 03:34,
sekcja „S4 — wydzielenie orzeczeń TK" w tablicy wyżej): zbiór ma 1 725 orzeczeń TK,
a 380 „starej konwencji" to w istocie 276 plików `*TK.doc` + 2 akty `*L.doc` +
93 pliki starej konwencji + 1 `.zal`. Skutek dla tego etapu: **320 orzeczeń TK
przeszło przez filtr i 318 aktów ma za tekst wyrok TK** (`postac='T'`) —
`NAPRAWY-DANYCH-BACKLOG.md` poz. 5a. Ścieżka zapasowa po nazwach plików też nie daje
„tych samych 1 501" (daje 1 515) — docstring `wczytaj_filtr_s4` do poprawy.

### Rozbieżności z planem — liczby z dysku, nie z planu

| Plan mówi | Dysk mówi | Dlaczego |
|---|---|---|
| `eli-O-tekst` = 13 946 plików; pokrycie ok. 52 900 aktów | **80 692 pliki**, pokrycie **90 278 aktów** | korpus O urósł po napisaniu planu (roczniki 2002–2026 przerobione); reguła bez zmian, wynik lepszy |
| `akty.jednostka` = 982 284 minus kolejka | **374 584** | 982 284 wiersze `artykuly` to nie tyle jednostek: ta sama jednostka wraca w zbiorze każdego tekstu jednolitego (Kodeks rodzinny ma zbiory `KRO`, `KRIO` i osiem adresowych). 605 721 wierszy nadmiarowych to **inne brzmienia tych samych jednostek** i trafiły do `akty.brzmienie` — w `akty.jednostka` łamałyby `UNIQUE (akt_id, numer_kanon)`, którego żąda sam plan i rozdz. 11 |
| oś czasu: 287 aktów, 47 016 jednostek | 295 aktów, **39 630 jednostek** | liczba z metryki samego produktu N7 (`kontrola_osi.jednostek_z_osia`), nie z planu |
| 962 jednostki nierozstrzygalne | 962 rekordy N7 = **790 różnych jednostek** | ta sama jednostka bywa zgłoszona pod dwoma skrótami tego samego aktu |

### Jedno rozstrzygnięcie, o którym trzeba wiedzieć

Oś czasu N7 zaczyna każdą jednostkę przy **najstarszym dostępnym tekście jednolitym**
— dla Kodeksu cywilnego w 2013 r. Gdyby brać to wprost, art. 415 k.c. nie miałby
brzmienia na 2010-01-01, choć obowiązywał wtedy w tym samym brzmieniu, a sprawdzenie
z 5.3 żąda dokładnie jednego wiersza. N7 sam zapisuje przy tych rekordach powód
„data zmiany wcześniejsza lub równa”, więc najwcześniejsze brzmienie jednostki obecnej
w najstarszym materiale aktu sięga **wejścia aktu w życie**. Jednostka dopisana
nowelizacją tego nie dostaje — rozpoznajemy ją po tym, że nie ma jej w najstarszym
materiale aktu. Wynik: `art. 415 k.c.` na 2010-01-01 → jeden wiersz, zakres
`[1965-01-01, 2013-12-17)`.

### Kod i powtórzenie biegu

```bash
export DANACO_LEX_DSN="host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
P=/danaco/programy/srodowiska/lex/bin/python3
$P baza/ladowanie/akty_tekst.py     --sucho --procesow 12   # reguła 5.2, 35 s przy ciepłej pamięci
$P baza/ladowanie/akty_wykaz.py     --tryb wstaw            # 5.1–5.2, ok. 4 min
$P baza/ladowanie/akty_jednostki.py --tryb wstaw            # 5.3, ok. 12 min
$P baza/ladowanie/akty_etap.py      --tryb wstaw            # 5.4, ok. 3 min
```

Każdy ładowacz ma tryb `--sucho` (alias `--tryb na-sucho`): liczy wszystko na plikach
źródłowych i nie dotyka bazy. Wszystkie cztery biegi są idempotentne — opróżniają
swoje tablice i swoje wpisy kolejki, zanim cokolwiek wstawią.

Pamięć podręczna pełnych tekstów i materiał brzmień leżą w `bazy/robocze/akty/`
(3,2 GB, poza gitem, odtwarzalne biegiem). Metryki: `dzienniki/akty-{tekst,wykaz,jednostki,etap}.json`.

### Dla rozdz. 8–11

- `akty.jednostka` **bez powtórzeń** `(akt_id, numer_kanon)` — sprawdzone więzem.
- Normalizacja numeru zgodna z `baza/indeksy`: `398⁹` → `398_9`, `415a` → `415a`.
- `akty.akt_oznaczenie` rozwiązuje `akt_skrot` powołań: `KC`, `k.c.`, `kc`,
  `WDU19640160093`, `DU/1964/296`, `USTAWA-O-PODATKU-OD-TOWAROW-I-USLUG`.
- Kolumny `nr` ani `tsv` nie definiuję — dokłada je agent rozdz. 10–11.

## DO ZLECENIA SASIEDNIEMU AGENTOWI (15.09, po padzie na limicie)

### 1. Postac tezy - 112 448 wierszy bez klasyfikacji
`pismiennictwo.teza` ma `postac IS NULL` dla 112 448 wierszy: `autoteza-ai-baza` 89 360 i
`autoteza-gpu` 23 088. Wiez `teza_postac_check` dopuszcza tylko `teza` i `fragment-uzasadnienia`,
a autotezy maja wlasna tabele `pismiennictwo.autoteza`. Do rozstrzygniecia przez agenta rozdz. 7:
przeniesc te wiersze do `autoteza`, czy rozszerzyc wiez. Portal (23 102) juz oznaczony jako `teza`.
Stan po mojej poprawce: `teza` 27 869, `fragment-uzasadnienia` 747 362, `(null)` 112 448.

### 2. Stan tezy do przeliczenia
`tezy_stan.py` liczy `z-teza` z `postac='teza'`, wiec przed poprawka dawal 4 767. Po uzupelnieniu
Portalu i po rozstrzygnieciu punktu 1 - przeliczyc ponownie.

### 3. Przebudowa linii wg decyzji 44-45
Agent padl na limicie. Linia = 1 cytowanie; miernik dopasowania (sila przeslanki, wspolny przepis
glowny, zgodnosc galezi, ranga organu, swiezosc); 6-10 wiazan o wysokim mierniku = ugruntowana.
Kod: `baza/ladowanie/pismiennictwo_01_linie.py`, metryka `bazy/robocze/METRYKA-linie.json`.

### 4. Etykiety wektorowe do przeliczenia
Stoja na `skrot-eli.json` z 287 skrotami; rozpoznawanie po `publikator` daje 34 240. Bez tego
397 967 jednostek nie ma adresu trwalego. Skrypt: `katalogowanie/buduj_etykiety.py`.

### 5. Naprawy poza budowa
N5 galezie (116 019 orzeczen), N6 pelna segmentacja, N8 parser nowelizacji (27,7 %),
N9 mapa 1 110 odzyskanych tekstow, S4 rozdzielenie eli-T, S5 przebudowa klauzul.

### 6. Rozdz. 15 planu
Walidacja, publikacja, kopia zapasowa (39 GB na pokolenie, dziennik zapisu 14 dni).

---

## Rozdz. 10–11 i 13–14 — domknięcie (agent `domkniecie`, 15.09 03:3x)

Agent `indeksy` nie pracował (brak procesu), więc przejąłem oba odcinki.

### Rozdz. 10 — rejestr i kolumny zwrotne: **DOMKNIĘTE dla tabel, które stoją**

| Pozycja | Stan |
|---|---:|
| `wspolne.indeks` | **5 171 790** = co do wiersza `bytow` z metryki; `kolizji_adresu: 0` |
| `danacolex_nr_seq` | 172 812 666, `is_called` — następny numer **172 812 667** = `ostatni_nadany + 1` |
| `akty.akt.nr` | **155 039 / 155 039** przejęte z rejestru |
| `akty.jednostka.nr` | **301 774 / 374 584** przejęte — 72 810 bez numeru, powód niżej |
| `pismiennictwo.{teza,autoteza,linia,komentarz}.nr` | kolumna założona, tabele puste — numery przejmie ten, kto je wczyta |

Import rejestru **już się odbył** poprawioną wersją pliku — nie powtarzałem go.
Poprawiłem `baza/indeksy/10-numer-kolumny.sql`: pętla pomija tabele, których jeszcze
nie ma (`to_regclass`), zamiast wywracać cały etap. Dzięki temu etap 10 domyka się
częściowo, bez czekania na ostatni ładowacz.

**72 810 jednostek bez numeru — rozbieżność do rozstrzygnięcia.** Rejestr nadaje numery
**982 284** jednostkom (po `artykuly.id`), a `akty.jednostka` ma **374 584** wierszy, bo
rozdz. 5 słusznie zwinął powtórzenia do `akty.brzmienie` (`UNIQUE (akt_id, numer_kanon)`).
Przejęcie po `klucz = id` trafia więc tylko w 301 774. Pozostałe 72 810 to wiersze o `id`,
którego w rejestrze nie ma. **Numerów im nie nadałem z sekwencji** — wpis do rejestru
wymaga też adresu trwałego i to jest zmiana, której nie robi się w ostatniej minucie.
Do rozstrzygnięcia: albo rejestr liczyć po `(eli, numer_kanon)` zamiast po `artykuly.id`,
albo dodać brakujące 72 810 blokiem `nadanie`.

### Rozdz. 11 — indeksy: **CZĘŚCIOWO, zablokowane brakiem kolumn**

- **`btree` — ZAMKNIĘTY** w 77 s (`dzienniki/domkniecie-btree.log`). Powstały m.in.
  `akty.jednostka_akt_numer_doslowny` (indeks funkcyjny toru dosłownego),
  `orzecznictwo.orzeczenie_sygnatura_norm_idx`, `akty.{akt,jednostka}_nr_jednoznaczny`.
- **`tor-doslowny` NIE PRZESZEDŁ:** `11-tor-doslowny.sql` sortuje po `j.pozycja`, a
  `akty.jednostka` nie ma kolumn **`pozycja` ani `poziom`**. To dane porządkowe z rozdz. 5,
  nie da się ich wymyślić po stronie indeksu. **Agencie rozdz. 5: to jest blokada toru
  dosłownego** — 55 164 kluczy czeka.
- `gin` pełnotekstowy: nie ruszany — `pismiennictwo` puste, treści orzeczeń dogrywane.

### Rozdz. 13–14 — usługa zapytań: **STOI, ale kończy się na cudzych kolumnach**

Usługa przeszła sama na PostgreSQL (bo `akty` i `orzecznictwo` się zapełniły) i **przez to
się wywróciła** — kod zakładał kolumny, których w bazie nie ma. Naprawione cztery usterki:

| Usterka | Naprawa |
|---|---|
| `wspolne.stan_budowy` / `dziennik_biegow`: brak kolumn `wierszy`, `zakonczono`, `uwagi`, `bieg_id` | `usluga.py` pyta o `wyjscie`, `koniec`, `metryka`, `id`; `DISTINCT ON (etap)` — ostatni bieg **każdego** etapu, nie ostatni w ogóle |
| `akty.akt` nie ma `skrot`, a usługa adresuje nim akt w 9 miejscach | kolumna zwrotna `skrot` na `akty.akt` z `akt_oznaczenie` (urzędowy przed potocznym) + indeks częściowy; **964 akty** |
| `psycopg`: `AmbiguousParameter` na `%(x)s IS NULL` | jawne rzutowania `::text` / `::bigint` w `tory.py` i `zlozenie.py` |
| — | usługa wstaje, `/stan` odpowiada z PostgreSQL, tor dosłowny rozwiązuje `art. 415 kc` |

**Zostaje jedna, cudza:** złożenie RAG pyta o `o.sad`, a `orzecznictwo.orzeczenie` ma
`sad_id`. Agencie rozdz. 6: albo dołóż `sad`, albo powiedz, że ma być `sad_id` — poprawię
kod po stronie usługi. Do tego czasu `/zapytanie` domyka się błędem na złożeniu.

### Kontrola końcowa — **3/6**, nie 6/6

| Byt | Manifest | W bazie | |
|---|---:|---:|---|
| akty | 155 039 | **155 039** | zgodne |
| jednostki | 982 284 | **374 584** | rozbieżność **wyjaśniona** (rozdz. 5: zwinięte do `brzmienie`) — manifest wymaga korekty |
| orzeczenia | 2 871 304 | **2 871 304** | zgodne |
| tezy | 1 107 478 | **0** | ładowane przez innego agenta, tabela opróżniona w trakcie |
| linie | 1 115 | **brak tabeli** | rozdz. 9 |
| komentarze | 8 049 | **brak tabeli** | rozdz. 9 |

`orzecznictwo.orzeczenie.galaz` ładowany jako NULL (381 782 bez gałęzi) — zgodnie z poleceniem, nie blokuje.

---

## Rozdz. 9 — piśmiennictwo: komentarze i linie (agent komentarze) — **GOTOWE**

Wczytane 15.09.2026, bieg `pismiennictwo-09` z wynikiem `ok`, 45 s, zero zastrzeżeń.
Kod: `baza/ladowanie/pismiennictwo_09_wczytaj.py`, DDL: `baza/schematy/21_rozdz_9_pismiennictwo.sql`.
Metryka: `dzienniki/pismiennictwo-09.json`, dziennik: `dzienniki/pismiennictwo-09.log`.

### Co stoi w bazie

| Tablica | Wierszy | Uwaga |
|---|---:|---|
| `pismiennictwo.komentarz` | **8 049** | 3 378 stara baza + 4 671 zakup 2026 — **zero utraconych rekordów** |
| `pismiennictwo.publikacja` | 106 | klucz naturalny `(tytuł, wydawnictwo, rok)` |
| `pismiennictwo.linia` | **1 115** | wszystkie źródłowe; linii budowanych **nie ładowałem** (patrz niżej) |
| `pismiennictwo.linia_orzeczenie` | 8 878 | z 9 723 par; 988 linii ma co najmniej jedno orzeczenie |

### Liczby kontrolne komentarzy

| Miara | Wartość |
|---|---:|
| z treścią | **8 049 / 8 049** (76 954 902 znaki) |
| przypiętych do `akty.jednostka` | 6 320 (78,5 %) |
| bez przypięcia → `wspolne.kolejka_reczna` | **1 729**, każdy z jawnym powodem |
| `duplikat_starej_bazy` | **997** — oznaczone, **nie usunięte** |
| pozycji z `wady` | **1 385** |
| tez w polu `tezy` | **23 881** |
| jednostek z komentarzem | 3 621 |

### Trzy odstępstwa od kształtu z `20_rozdz_8_9.sql` — z powodem

1. **`komentarz.jednostka_id` jest teraz NULL-owalne.** Wymóg etapu to 8 049 wierszy
   i zero strat, a 1 729 pozycji nie da się przypiąć: część to wstępy i wykazy skrótów
   (bez numeru artykułu), reszta to skróty aktów bez odpowiednika w `akty.akt_oznaczenie`
   (`OrdPod` 702, `PrProk` 390, `WarTechR` 342, `KKW` 295, `UoSUS` 222, `UoOS`, `USkPrzewl`,
   `UDorE`, `PWKK`). Odrzucenie ich byłoby utratą treści, której nikt nie odtworzy.
2. **Dołożone kolumny:** `tresc`, `autor`, `tytul_artykulu`, `hash`, `sciezka`,
   `jednostka_typ`, `pozycja_w_ksiedze`, `tezy jsonb`, `wady text[]`,
   `duplikat_starej_bazy boolean`. Bez nich flagi z zakupu 2026 przepadały.
3. **Ładuję prosto ze źródeł, nie z `bazy/robocze/komentarz.tsv.zst`.** Półprodukt niesie
   7 894 z 8 049 pozycji i **nie niesie treści komentarza** ani flag — nie spełnia etapu.

### Dlaczego przypiętych jest 6 320, a półprodukt mówił 7 894

Półprodukt liczył na `jednostka_klucz.tsv` (964 773 jednostki z `artykuly`), a w bazie
stoi `akty.jednostka` z **374 584** wierszami — rozdz. 5 słusznie odsiał 605 721 wierszy
jako inne brzmienia tych samych jednostek. Różnica 1 574 to komentarze do jednostek,
których w `akty.jednostka` po prostu nie ma. To pomiar wobec bazy, nie regres.

### Co zostaje

- **Linie budowane (decyzje 44–45) nieładowane.** Tabela ma tylko 1 115 linii źródłowych.
  Nowa definicja („cytowanie jest wiązaniem", próg 1) daje spodziewane **552 351** linii
  i wymaga przeliczenia z grafu 4 365 942 krawędzi oraz miernika dopasowania — to osobny
  bieg, nie mieścił się w terminie. `pismiennictwo.linia.rodzaj` już to przewiduje.
- **845 par linia→orzeczenie bez odwzorowania** (8 878 z 9 723): `lex_nr` nie występuje
  ani w `mapa-id-danaco.tsv` (3 181 383 pary wczytane), ani jako `orzeczenie.nr`.
- **1 729 komentarzy w kolejce ręcznej**, etap `komentarz-bez-przepisu`. Domkną się same,
  gdy rozdz. 5 dołoży brakujące skróty aktów — ładowacz jest idempotentny, wystarczy
  powtórzyć bieg.
- Kolumn `nr` ani `tsv` nie definiuję — dokłada je agent rozdz. 10–11.

```bash
export DANACO_LEX_DSN="host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
/danaco/programy/srodowiska/lex/bin/python3 baza/ladowanie/pismiennictwo_09_wczytaj.py
#   --sucho            liczy na plikach, bazy nie dotyka
#   --bez-powiazan     pomija linia_orzeczenie (gdy orzeczenia się ładują)
#   --tylko-powiazania dokłada same powiązania później
```

## S5 — tablica klauzula ↔ orzeczenie (agent S5, 15.09.2026)

**Stara `klauzula_orzeczenia.0001.jsonl.zst` pozostaje wykluczona z budowy.** Jest błędna
w 100 %: 2 267 z 2 318 wierszy wskazuje orzeczenie o innej sygnaturze niż klauzula.
Nie została ruszona ani skasowana.

Obowiązuje `zrodla/90-poza-baza/klauzule/klauzula_orzeczenia-v2.jsonl` — jeden wiersz na
klauzulę, metryka obok w `METRYKA-klauzula_orzeczenia-v2.json`.

| Miara | Przed tą rundą | Po |
|---|---|---|
| Klauzul z wyrokiem | 1 682 z 7 463 (22,5 %) | **1 693 z 7 463 (22,7 %)** |
| Klauzul bez wyroku | 5 781 | **5 770** |
| Sygnatur z wyrokiem | 1 059 z 5 194 (20,4 %) | **1 068 z 5 194 (20,6 %)** |
| Sygnatur bez wyroku | 4 135 | **4 126** |

Warstwy `zrodlo_dopasowania` po rundzie (sygnatury unikalne): `korpus` 1 034 ·
`korpus-apelacja` 31 · `korpus-apelacja-luzne` 2 · `korpus-normalizacja` 1 · `brak` 4 126.
Warstwa `pobrane-portal` zniknęła nie przez ubytek, lecz dlatego, że **wszystkie 25 sygnatur
pobranych z Portalu leży też w korpusie** — wygrywa korpus (mamy treść u siebie), a odsyłacz
do Portalu zachowany w polu `takze_w_portalu` przy 31 klauzulach. Regresji zero.

### Co odzyskano i skąd wzięła się luka w etapie 1

`01_analiza_pokrycia.py` filtrował korpus bajtowo — `if b"XVII" not in bline: continue`.
Ten jeden warunek **wykluczał z przeszukania wszystkie sygnatury apelacyjne** (`VI ACa`,
`VII ACa`, `VII AGa`, `XV ACa`): 65 sygnatur, 88 klauzul, wszystkie oznaczone „poza korpusem"
bez sprawdzenia. Pełny skan korpusu bez tego filtru (`04_skan_korpusu_repertoria.py`,
113 552 wiersze z repertorium AmC/ACa/AGa) plus rozbiór kanoniczny sygnatury na
`(wydział, repertorium, numer, rok 4-cyfrowy)` (`05_dopasuj_normalizacja.py`) dał 48 kandydatów,
z czego `06_zweryfikuj_dopasowania.py` przyjął **34, odrzucił 14**.

Reguła przyjęcia jest maszynowa, nie ręczna: dopasowanie ścisłe przechodzi przy zgodnej dacie
wyroku; dopasowanie bez członu wydziału tylko wtedy, gdy data zgadza się co do dnia **i** wiersz
pochodzi z Sądu Apelacyjnego w Warszawie. Odrzucone 14 to pozorne trafienia w `I ACa` z Krakowa,
Poznania, Łodzi, Szczecina, Katowic i Białegostoku — numeracja `ACa` biegnie od nowa w każdym
sądzie apelacyjnym, więc sam numer i rok nic nie znaczą.

### Sufit źródeł — luka 4 126 sygnatur jest nieusuwalna automatycznie

Korpus (2 871 304 orzeczenia) niesie **1 339 unikalnych kanonicznych sygnatur AmC**, z czego
**1 033 pokrywa się ze zbiorem klauzul**. Tablica ma już 1 034. **Sufit odzysku z korpusu dla
I instancji SOKiK jest osiągnięty** — normalizacja nie odzyska więcej, bo tych wyroków
w korpusie po prostu nie ma. Pozostała luka to 4 091 sygnatur `XVII AmC`, 26 `ACa`, 6 `AGa`
i 3 bez repertorium.

Wyroków `XVII AmC` nie ma w żadnym publicznym źródle automatycznym: Portal Orzeczeń publikuje
z tego zakresu wyłącznie apelacje SA (sprawdzone biegiem — 4 157 zapytań, 22 trafienia,
4 135 `brak-w-portalu`, 0 błędów), a rejestr UOKiK od 18.04.2026 jest zanonimizowany i nigdy
nie niósł pełnych treści.

**Jedyne pozostałe źródło: wniosek do SOKiK albo do archiwum sądu — decyzja Operatora.**
Do czasu decyzji 4 126 sygnatur (5 770 klauzul) zostaje z `zrodlo_dopasowania: "brak"`;
wykaz w `katalogowanie/pobieranie-sokik/nadal-brak.jsonl`.

Kod etapu: `katalogowanie/pobieranie-sokik/` — `01`…`03` (skan korpusu, pobieranie, budowa v2,
idempotentne) oraz nowe `04`…`06` (pełny skan repertoriów, rozbiór kanoniczny, weryfikacja).
`03_zbuduj_v2.py` konsumuje `dopasowania-v3-zweryfikowane.jsonl`, więc dalej wystarczy go
uruchomić ponownie. Nic w `zrodla/` nie skasowano.

---

## Rozdz. 12 — etykiety wektorowe v2: pełna nazwa aktu przy jednostce (etykiety)

Oddane 15.09.2026. **Pliki v1 nietknięte, Qdrant nietknięty, wektorów nie liczono.**
Pełna kontrola: [`zrodla/wyciag/wektory/KONTROLA-ETYKIETY-V2.md`](../zrodla/wyciag/wektory/KONTROLA-ETYKIETY-V2.md).

### Problem i jego rozmiar

`buduj_etykiety.py` rozwiązywał `akt_skrot` → ELI słownikiem `skrot-eli.json`
(**287** pozycji) i adresem `DU/rok/poz` wprost. W `artykuly` stoi **43 006** różnych
skrótów — rozwiązywało się **33 298**. Jednostka bez rozwiązanego aktu nie dostawała
etykiety z samym numerem, tylko **wypadała z kolekcji**: z 121 035 jednostek z tytułem
odpadało **43 688** na liczniku `bez_nazwy_aktu`. Drugi wyciek: `akt_skrot` będący
adresem tekstu jednolitego trafiał na *Obwieszczenie*, więc jednostka odpadała jako
nienormatywna.

### Co zrobione

Nowy `katalogowanie/buduj_etykiety_v2.py` dokłada dwa źródła rozwinięcia, oba ze `zrodla/`:
`akty_zrodlo.0001.jsonl.zst` + `akty_aliasy` (42 985 par `skrot → eli`) oraz **mapę głów
łańcucha** z `pozycje_lancucha` wykazu (164 434 klucze, w tym 9 395 adresów spoza rejestru)
— konwencja ta sama, co `baza/ladowanie/akty_wspolne.py::Lancuchy`.

Rozwiązywalność skrótów **33 298 → 42 972 z 43 006**.

| Pomiar | v1 | v2 |
|---|---:|---:|
| jednostek z tytułem (mianownik) | 121 035 | 121 035 |
| **etykiet z pełną nazwą aktu** | 62 358 | **102 536** |
| **pokrycie nazwą** | **51,5 %** | **84,7 %** |
| punktów po deduplikacji | 56 742 | **90 006** |
| różnych nazw aktu w członie 2 | 3 212 | **4 167** |
| kluczy toru dosłownego (policzone, nie zapisane) | 55 164 | **88 201** |

Weszły dokładnie te akty, o które upominał się rozdz. 8: `UCudz` (1 171 jednostek),
Ordynacja podatkowa (838), `UKAS` (486), `PrKomEl` (449), KKW (523), oraz 671 jednostek
KPC osiągalnych wyłącznie przez tekst jednolity.

Pliki (nowe, nic nie nadpisane): `zrodla/wyciag/wektory/etykiety-przepisy-v2.jsonl`,
`etykiety-akty-v2.jsonl`, `kolejka-etykiety-v2.jsonl`, `METRYKA-etykiety-v2.json`
(kopia `dzienniki/etykiety-v2.json`).

### Dla właściciela rozdz. 5 i 8 — wada w `akty_zrodlo`, nie tylko w etykietach

`akty_zrodlo` odwzorowuje **`ORDYNACJA-PODATKOWA` na `DU/1934/346`** — Ordynację
Podatkową z 1934 r. Jednostki pod tym skrótem to art. 14b, 119a i 306a, czyli
Ordynacja podatkowa z **1997 r.** (`DU/1997/926`). Takich imienników jest **36**
(5 448 jednostek): `PRAWO-BUDOWLANE` 1961 → 1994, `PRAWO-CELNE` 1961 → 2004,
`PRAWO-ATOMOWE` 1986 → 2000, `USTAWA-O-POMOCY-SPOLECZNEJ` 1990 → 2004 i inne.
Pełny wykaz w metryce, pole `poprawki_imiennika`.

W etykietach v2 prostuję to wąską regułą (akt nie w mocy + skrót jest wersalikową
postacią nazwy + dokładnie jeden akt w mocy o tej nazwie). **Ten sam błąd siedzi
wszędzie, gdzie `akty_zrodlo` rozwiązuje skrót** — u Was też.

### Czego NIE zrobiłem i dlaczego

- **Nie liczyłem wektorów.** Karty graficznej nie ma, BGE-M3 chodzi na procesorze
  ~10 etykiet/s na proces (pomiar z `dzienniki/wektory-cpu.log` sąsiedniej sesji).
- **Nie ruszyłem Qdranta** — ani punktów, ani ładunków.
- **Nie nadpisałem** `etykiety-przepisy.jsonl`, `etykiety-akty.jsonl` ani
  `indeks-doslowny.json`. Nic nie skasowane w `zrodla/`.

### Do decyzji Operatora — koszt przeliczenia

| Kolekcja | Dziś | Po v2 | Wektor do policzenia | Do usunięcia | Bez zmian |
|---|---:|---:|---:|---:|---:|
| `lex_przepisy` | 56 742 | **90 006** | **39 195** | 118 | 50 811 |
| `lex_akty` | 155 039 | 155 039 | **0** | 0 | 155 039 |

`lex_akty` zeruje się, bo etykieta aktu (pełny tytuł, decyzja 38) nie zmieniła się ani
o znak — sprawdzone po `eli`, 0 różnic. Przybyły tylko pola ładunku.

118 punktów do usunięcia to **przenumerowanie deduplikacji, nie utrata przepisu** —
sprawdzone jeden do jednego, 0 przepisów bez odpowiednika.

Z 39 195 punktów **5 813 to wyłącznie dopełnienie urwanej nazwy aktu**: v1 tnie człon 2
do 120 znaków („…do zorganizowanego systemu obrotu oraz o”), a **decyzja 38 mówi, że
nazwy aktu się nie tnie**. Gdyby Operator wolał zostawić cięcie — do policzenia zostaje
**33 382** punkty (same nowe).

Czas przy zmierzonych ~10 etykiet/s: 39 195 → ~65 min na jednym procesie, **~11 min na
sześciu** (tak dzielił poprzedni bieg: `s0…s5`). Kolekcja od zera (90 006) → ~25 min na
sześciu. Uwaga: sąsiednia sesja liczy teraz 108 698 etykiet aktów na tym samym
procesorze, więc przy zajętych rdzeniach będzie wolniej.

### Otwarte

- **2 291 jednostek (34 skróty) bez aktu w rejestrze** — `kolejka-etykiety-v2.jsonl`.
  To akty spoza Dz.U. i M.P. (Traktat o funkcjonowaniu UE 351, Regulamin Sejmu 321,
  Regulamin KDPW 184, Karta Narodów Zjednoczonych 219 w dwóch zapisach). Granica
  zbioru, nie luka do dobrania.
- **8 974 etykiety (145 skrótów) wskazują akt nie w mocy** — część prawidłowo (zbiór
  historyczny), ale `KKW` wskazuje Kodeks karny wykonawczy z **1969 r.** zamiast z 1997 r.
  (438 jednostek). Wąska reguła tego nie łapie: `KKW` to kod, nie wersalikowa nazwa.
  Skróty kodowe da się rozstrzygnąć pokryciem zbioru artykułów — metodą rozdz. 8.

## N9 + N8 — mapa zastąpień tekstów i ponowny parser nowelizacji (agent N9/N8, 15.09 03:2x–04:0x)

Nic w `baza/`, `bazy/`, `uslugi/` nie ruszane. W `zrodla/` nic nie skasowane ani nadpisane —
powstały wyłącznie nowe katalogi `zrodla/01-akty-prawne/wykaz/akty-tekst-v3/`
i `zrodla/wyciag/naprawa/akty-ujednolicone-v2/`. `akty-tresc.jsonl` nietknięty.

### N9 — mapa zastąpień zastosowana

`mapa-zastapien.jsonl` to 1 112 wierszy, ale **1 106 różnych aktów** (DU/1991/196 powtórzone
7 razy jako akt zmieniający dla siedmiu ustaw). Odzyskany tekst ma 1 105 z nich; bez zastępnika
został sam **DU/2008/860**.

| miara | przed | po |
|---|---|---|
| akty z dobrym tekstem (kryterium v2: ≥500 znaków, ≥50 % liter, ≥80 wyrazów) | 0 | **1 081** |
| akty z tekstem użytecznym dla parsera (czytelny + segmentuje się na jednostki) | 0 | **813** |
| zaślepki HTML w populacji | 332 | **0** |

Zysk wg luki: zaślepki 730, bez liter 323, akty zmieniające bez tekstu 27, obowiązujący bez
tekstu 1. **24 zastępniki są słabe**: 2 nadal bez warstwy liter (DU/1993/284, DU/1996/87 —
OCR nie wyszedł), 22 to krótkie akty poniżej progu 80 wyrazów, czyli próg, nie wada.

Osobna pozycja do backlogu: **269 aktów ma już dobry tekst, ale segmentuje się na 0 jednostek**
(221 z populacji zaślepek). To akty bez nagłówków `Art.`/`§` w warstwie OCR — do przeglądu.

### Join tekstu przebudowany — nie tylko z mapy

Sama mapa dotyka tylko **24 z 1 419** tekstów bazowych listy N8, więc nie wystarczyłaby.
Drugie źródło poprawy: parser nowelizacji **nie umie czytać PDF** (`PIERWSZENSTWO` zna
`.jsonl/.json/.md/.html/.txt`), a 93 akty miały jako tekst bazowy PDF — wszystkie kończyły
się `brak-czytelnego-tekstu-bazowego`. Wyłuskane `pdftotext` do `akty-tekst-v3/tekst/`.

| miara joinu N8 | v2 | v3 |
|---|---|---|
| teksty bazowe użyteczne dla parsera | 1 036 | **1 148** |
| jednostek po segmentacji | 13 899 | **14 827** |
| zmiany bez lokalnego tekstu | 33 | **0** |

Źródło tekstu v3: 1 305 bez zmian, 93 `pdftotext-v3`, 21 `mapa-ocr`. Żaden akt nie stracił
użyteczności.

### N8 — dlaczego sam lepszy tekst nie wystarczył

Bieg na samym tekście v3 dał **27,49 %** naniesionych operacji, czyli o 0,16 pp **mniej** niż
27,65 % z v1 — mimo 103 aktów więcej z wynikiem. Rozbiór najgorszych aktów pokazał, że wąskim
gardłem nie była jakość tekstu bazowego, tylko **lokalizacja adresata w akcie zmieniającym**:

`sekcje_aktu` przy nierozpoznanym adresacie zwracała **cały tekst** aktu zmieniającego.
Dla DU/2000/1193 (jednoartykułowa ustawa o zmianie ustawy o KRS) znaczyło to przepuszczenie
przez parser 220 tys. znaków ustawy o ustroju sądów powszechnych, 272 tys. i 317 tys. znaków
aktów-omnibusów. **v1 wszczepiła do tego jednego artykułu 42 jednostki** z ustaw o sądach
wojskowych, prokuraturze, działalności pocztowej, łowiectwie, autostradach i Ordynacji
podatkowej. To nie była luka pokrycia, to było skażenie tekstu ujednoliconego.

Trzy poprawki w `katalogowanie/parser_nowelizacji.py` (sprawdzone pilotażem A/B po 20 aktów
o największej liczbie zmian — 0,361 → 0,423 → 0,444):

1. **Maska cytatów** (`spany_cytatow`, `w_cytacie`) — nowe brzmienie jednostki bywa samo aktem
   zmieniającym; zwroty „dodaje się", „otrzymuje brzmienie" w cudzysłowie nie są już brane za
   polecenia do aktu bazowego. Cudzysłów niedomknięty jest pomijany (OCR).
2. **Nagłówek adresata** — `\(\s*Dz\.\s*U\.` zamiast `\(Dz\.\s*U\.`; format `( Dz. U. …`
   ze spacją występuje w korpusie `akty-segregacja/jednostki` i dawał **0 nagłówków** na
   220-tysięcznym tekście. Dopasowanie pozycji sprawdza teraz także rok (było `or True`).
3. **Brak adresata = nie nanosimy nic.** Przy wielu adresatach i braku dopasowania oraz przy
   tekście powyżej 15 000 znaków bez nagłówka wskazującego nasz akt — flaga
   `adresat-nowelizacji-nierozpoznany` zamiast nanoszenia całości. Sprawdzone: wszystkie
   wyrywkowo zbadane pominięcia to cytowania w łańcuchu „z późn. zm." albo w przepisie
   uchylającym, nie polecenia nowelizacyjne.

Parser dostał też opcję `--lista`, żeby dało się go puścić na innym wejściu niż zaszyte v2.

### Wynik N8

| miara | v1 | v2 etap 1 (sam tekst v3) | **v2 końcowy** |
|---|---|---|---|
| **udział operacji naniesionych** | 27,65 % | 27,49 % | **40,89 %** |
| udział poleceń rozpoznanych | 92,54 % | 91,73 % | 89,62 % |
| aktów bez wyniku | 179 | 76 | **76** |
| operacji rozpoznanych | 22 850 | 23 968 | 10 482 |
| operacji naniesionych | 6 317 | 6 590 | 4 286 |
| `brak-jednostki-docelowej` | 10 838 | 11 264 | **2 452** |
| `brak-podjednostki-docelowej` | 3 223 | 3 399 | **1 914** |
| zmiany bez tekstu | 27 | 3 | **3** |

**Przyrost: +13,24 pp.** Liczba bezwzględna naniesionych operacji spadła z 6 317 do 4 286 i to
jest poprawa, nie regres: 12 368 z 22 850 „operacji" v1 to polecenia wyłuskane z aktów
zmieniających, które wcale nie adresowały danego aktu.

Policzone na wpisach historii jednostek (v1: 7 082, v2: 4 667): **ubyło 2 571 naniesień,
z tego 1 726 — 67,1 % — na 438 parach akt–zmiana pominiętych z braku wskazania adresata**;
reszta pochodzi z maski cytatów i z zawężenia tekstu do sekcji adresowanej do aktu, zamiast
brania całości. Przybyło 156 naniesień. Z 1 419 aktów 43 zyskało wynik (wcześniej 0 naniesień),
1 192 bez zmian, 184 straciło naniesienia błędne.

Porównanie trzech biegów: `zrodla/wyciag/naprawa/akty-ujednolicone-v2/POROWNANIE-v1-v2.json`.
Dzienniki: `dzienniki/n9-mapa-zastapien-v3.log`, `dzienniki/n8-parser-nowelizacji-v2.log`.

### Co zostaje do zrobienia

- **1 200 poleceń nierozpoznanych** i 907 `brak-cytowanej-tresci` — praca nad regułami, nie nad tekstem.
- **288 + 150 zmian pominiętych** z braku wskazania adresata — do przeglądu, czy nagłówka nie
  da się rozpoznać inaczej niż przez cytat `(Dz. U. …)`.
- **269 aktów z dobrym tekstem, które nie segmentują się na jednostki** (N9).
- **DU/2008/860** — jedyny akt z mapy bez odzyskanego tekstu.

## Rozdz. 15 — walidacja zbudowanej bazy (agent walidacja, 15.09 03:3x–03:4x)

Walidator: **`kontrola/walidacja_budowy.py`** (ścieżka z planu 15; `baza/walidacja/waliduj.py`
to nakładka na to samo, bo taką ścieżkę nosi zlecenie). Wynik: `dokumentacja/WALIDACJA-BAZY.md`
(tabela kontrola / oczekiwane / zmierzone / werdykt), `baza/walidacja/wynik.json`,
`bazy/WALIDACJA-20260915.json`, wiersz `walidacja-budowy` w `wspolne.dziennik_biegow`.
Dziennik biegu: `dzienniki/walidacja-budowy.log`.

```bash
P=/danaco/programy/srodowiska/lex/bin/python3
$P kontrola/walidacja_budowy.py                  # pełny bieg, ok. 4 min
$P kontrola/walidacja_budowy.py --bez-policz     # bez liczenia plików źródeł
$P kontrola/walidacja_budowy.py --bez-mapy       # bez wczytania mapy id (3,18 mln par)
```

**Walidator niczego nie zmienia i nikogo nie blokuje.** `lock_timeout = 5 s`, autozatwierdzanie,
osobny `statement_timeout` na kontrolę; kontrola, której nie da się zmierzyć (brak tablicy, zamek,
przekroczony czas), dostaje **„w toku"**, nie „czerwony". Przed pomiarem sprawdza
`pg_stat_activity`: jeśli do tablicy właśnie pisze inny bieg, rozbieżność na niej też schodzi
na „w toku". Do bazy trafia jeden `INSERT` do dziennika biegów i tablica **tymczasowa** sesji
na mapę `id` → `danaco_id`.

### Wynik: 59 zielonych · 5 czerwonych · 3 opisane · 9 pomiarów · 0 w toku

**Zielone — co potwierdzone pomiarem**

- **Manifest 6/6.** `buduj_baze.py --policz` liczy pliki kanoniczne strumieniowo: 155 039 ·
  982 284 · 2 871 304 · 1 107 478 · 1 115 · 8 049 — wszystkie zgodne z `MANIFEST-BAZY.json`.
- **Liczby w bazie**: `akty.akt` 155 039 · `orzecznictwo.orzeczenie` 2 871 304 ·
  `pismiennictwo.komentarz` 8 049 · `pismiennictwo.linia` (źródłowe) 1 115 ·
  `pismiennictwo.teza` 887 679 (tyle, ile mówi dziennik etapu 7).
- **Integralność bez zarzutu.** 24 więzy obce, wszystkie `VALIDATED` (żadnego `NOT VALID`,
  więc silnik naruszenia nie wpuści), a niezależne przeliczenie **dwunastoma złączeniami
  odwrotnymi** daje **zero osieroceń**: tezy, autotezy, powołania, cytowania (oba końce),
  komentarze (jednostka i publikacja), pary linia–orzeczenie (oba końce), przepis główny,
  jednostki bez aktu.
- **Mapa `id` → `danaco_id`** (3 181 383 pary, wczytana do tablicy tymczasowej):
  **0 orzeczeń ze starego zasobu bez odwzorowania**, 0 powołań i 0 cytowań bez odwzorowania.
- **Tezy wczytane raz.** `bramka = 'nie-przeszla'` = **33 840** co do sztuki — zbiór
  `tezy-odrzucone.jsonl` jest wewnątrz `tezy-zebrane.jsonl` i nie został wczytany drugi raz.
  Powtórzeń klucza `(pochodzenie, teza_id)` jest 586 i **wszystkie** mają `duplikat_do`.
- **`klauzula_orzeczenia` v1 nieużyta**: zero tablic z „klauzul" w nazwie w całej bazie,
  zero biegów klauzulowych w dzienniku.
- **Decyzja 43 dotrzymana**: 747 362 fragmenty uzasadnienia w `pismiennictwo.teza`,
  a orzeczeń w stanie `z-teza` bez tezy postaci `teza` jest **0**.
- **Braki policzone co do sztuki**: 381 782 orzeczenia bez gałęzi · 506 506 bez sądu ·
  2 858 390 bez wydziału · 928 573 bez przepisu głównego (868 296 `brak` + 60 277
  `jednostka-poza-aktem`) · 104 245 duplikatów · 64 761 aktów bez tekstu · 997 komentarzy
  duplikatów · 112 448 tez bez postaci.

**Czerwone — cztery przyczyny, pięć wierszy**

| Co | Liczba | Kto domyka |
|---|---|---|
| **219 799 odłożonych tez nie ma w `wspolne.kolejka_reczna`** — powód znany tylko z `dzienniki/tezy-wczytanie.json` (21 559 teza bez orzeczenia + 198 240 pozycji interpretacyjnych spoza wykazu). `teza` + kolejka = 887 679 zamiast 1 107 478 | 219 799 | rozdz. 7 — `tezy_wczytanie.py` ma pisać odkład do kolejki, nie tylko do metryki |
| **446 autotez wstrzymanych decyzją 35 dostało numer DanacoLex** — `autoteza.nr` wypełnione u wszystkich 46 967, a rodzaj `autoteza` w `wspolne.indeks` ma 46 967 zamiast 46 521 | 446 | rozdz. 10 — rejestr ma pomijać `powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia'` |
| **`orzecznictwo.cytowanie` nie ma kolumny `przeslanka`** — reguła „do miar wpływu tylko 80 640 krawędzi" (`data-pelna` 5 164 + `rodzaj` 28 016 + `jedyny-wyrok-lub-uchwala` 47 460) jest w metryce pliku, ale w bazie nie da się jej ani wymusić, ani sprawdzić; miara wpływu policzona na pełnym grafie (552 351 orzeczeń) | — | rozdz. 9.1 |
| **10 gałęzi prawa z `zatwierdzony = false`** — plan 15 zakazuje zmiany nazw schematów, dopóki flaga nie jest prawdziwa dla wszystkich | 10 | Operator |

**Warunek publikacji z planu 15: NIESPEŁNIONY.** Kolejka ręczna jest czysta (0 pozycji
bez powodu), ale słownik gałęzi niezatwierdzony i cztery kontrole czerwone.

**Opisane — rozbieżności znane, nie wady**

- `akty.jednostka` 374 584 wobec 982 284 z manifestu — zgodnie z uwagą krytyczną nr 1
  walidator **nie żąda** 982 284 w tabeli; liczy i opisuje (nadmiar w `akty.brzmienie`, 673 751).
- `orzecznictwo.cytowanie` 4 266 733 z wsadu 4 365 942 — **99 209 krawędzi odrzucił więz obcy**
  (cel spoza wykazu v4); liczba zgadza się co do jednego z `dzienniki/rozdz8-powiazania.json`,
  więc 4 266 733 + 99 209 = 4 365 942 wychodzi na zielono.
- **360 893 orzeczenia spoza mapy `id` → `danaco_id`** — to materiał dołożony N12
  (portal-ms-indeks 309 235, kio-uzp 25 619, tsue-cellar 14 094, etpcz-hudoc 9 576,
  tk-ipo 1 610, sn-2024-2026 759). Wszystkie mają numer **powyżej** najwyższego `danaco_id`
  w mapie (170 020 553), więc starego `id` nie mają i mieć nie mogą — powiązań kluczowanych
  starym `id` dla nich nie będzie.

### Dwie liczby, które warto zestawić

- W mapie jest **198 254** `danaco_id` bez orzeczenia w wykazie v4. Ładowacz tez odłożył
  **198 240** pozycji jako `pozycja-interpretacyjna-poza-wykazem-orzeczen`. To ten sam zbiór —
  pozycje interpretacyjne starej bazy, których wykaz orzeczeń nie obejmuje.
- `orzecznictwo.orzeczenie.tresc` jest puste dla **wszystkich 2 871 304** pozycji — bieg
  `orzeczenia_tresc.py` jeszcze nie ruszył. Walidator liczy to jako pomiar, nie jako wadę.

### Dla tego, kto powtórzy bieg po zakończeniu ładowania

Oczekiwane liczby siedzą w stałej `OCZEKIWANE` na górze `kontrola/walidacja_budowy.py`
i w listach `BRAKI` oraz `INDEKS_ZA_BYT`. Gdy etap zmieni liczbę zgodnie z decyzją Operatora,
poprawcie stałą razem z komentarzem — walidator ma mówić, co jest uzgodnione, a nie co wyszło.

---

## Rozdz. 15 — publikacja i domknięcie dokumentacji (publikacja) — **GOTOWE**

Oddane 15.09.2026 04:00. Publikacja w rozumieniu tego projektu to **udostępnienie
warstwy odczytu**, nie zamiana nazw schematów: budowa poszła wprost do schematów
docelowych, więc kroku `ALTER SCHEMA … RENAME` z planu 15 nie ma czego wykonać.
Runbook: [`dokumentacja/PUBLIKACJA.md`](PUBLIKACJA.md).

### Jedno polecenie startu

```bash
./uslugi/uruchom.sh start                      # nie podnosi drugiej, gdy jedna stoi
./uslugi/uruchom.sh stan                       # proces, port, GET /stan
./uslugi/uruchom.sh zapytanie "art. 415 kc" 3
./uslugi/uruchom.sh restart                    # po każdej zmianie kodu usługi
```

Adres `http://127.0.0.1:8713`, rola `lex_odczyt`, dziennik `dzienniki/usluga-zapytan.log`.

### Naprawiłem sześć błędów w usłudze — to nie było domknięcie, to była naprawa

Usługa stała, ale **oddawała błąd na każde zapytanie**: kod rozminął się ze
schematem, który wczytaliście. Poprawki w `uslugi/zapytania/{zlozenie,rrf,usluga}.py`:

| Było | Jest | Gdzie |
|---|---|---|
| `o.sad`, `o.wydzial` | złączenie do `wspolne.sad` i `wspolne.wydzial` po `sad_id`/`wydzial_id` | `zlozenie.py` |
| `o.cytowan`, `o.ranga_organu` | liczba cytowań ze złączenia bocznego po `cytowanie (cytowane_nr)`; ranga organu wyrażona w SQL z `RANGA_ORGANU` | `zlozenie.py` |
| `l.orzeczenie_wiodace_nr`, `lo.linia_nr` | `l.orzeczenie_wiodace`, `lo.linia_id` + pola decyzji 44–45 (`ugruntowana`, `wiazan_mocnych`, `miernik`) | `zlozenie.py` |
| `k.publikacja` | `pismiennictwo.publikacja.tytul` po `publikacja_id` | `zlozenie.py` |
| `a.rodzaj` | `a.typ AS rodzaj` | `zlozenie.py` |
| `/akty/{eli}/{jednostka}` gubiło ELI i zwracało **przypadkową** jednostkę o tym numerze | adres rozwiązywany po `(a.eli, j.numer_kanon)` | `usluga.py` |
| `"wynik_rrf": Infinity` — JSON niezgodny z RFC 8259, ścisły parser się wywracał | `"wynik_rrf": null` + `"adresowane": true` | `rrf.py` |

Sprawdzone po naprawie: `POST /zapytanie` (przepis, sygnatura, opisowe),
`GET /danacolex/{nr}`, `/akty/{eli}`, `/akty/{eli}/{jednostka}`, `/orzeczenia/{nr}`,
`/orzeczenia/{nr}/linia`, `/repozytorium/{drzewo}/…`, `/stan` — osiem punktów
z dziewięciu odpowiada, odpowiedź jest poprawnym JSON-em.

| Zapytanie | Tor | Czas | Wynik |
|---|---|---:|---|
| `art. 415 kc` | dosłowny | 91 ms | art. 415 KC, 2 057 orzeczeń z tym przepisem głównym, 2 komentarze |
| `III CZP 34/20` | dosłowny | 1,3 ms | orzeczenie SN 2021-07-06 |
| `odpowiedzialność za szkodę wyrządzoną z winy` | wektorowy | 308 ms | art. 711 k.c. na pozycji 1 |

**Uwaga dla właściciela rozdz. 13–14:** restartowałem usługę cztery razy, zawsze
tę samą (nigdy drugiej obok). Jeżeli macie u siebie nowszą wersję tych zapytań,
weźcie swoją — moje poprawki są minimalne i trzymają się nazw kolumn z bazy.

### Jedna wada, której nie ruszałem — nie mój etap

**Adres trwały jednostki rozmija się z aktem: 365 480 z 374 584 (97,6 %).**
`wspolne.indeks.adres_trwaly` wskazuje inny akt niż `(akty.akt.eli,
akty.jednostka.numer_kanon)` — np. jednostka `nr 170892338` to `DU/1964/93 art. 415`,
a adres w rejestrze brzmi `/akty/DU/2011/529/art-1`. Numer DanacoLex i treść są
poprawne; rozjeżdża się **sam adres**, bo rejestr policzono na `artykuly.id` sprzed
wczytania `akty.jednostka`.

Skutek: pole `adres` w odpowiedzi usługi wprowadza w błąd, a zasada „adres trwały
jest tożsamością" (rozdz. 4.2 i 14) jest naruszona. **Wyszukiwanie działa** — usługa
rozwiązuje `/akty/{eli}/{jednostka}` po kluczu naturalnym, nie po tym polu.

Naprawa należy do rozdz. 10: przeliczyć `katalogowanie/rejestr_danacolex.py` na
wczytanych tablicach i przeładować `./baza/importuj_indeks_danacolex.sh`.

### Domknięta dokumentacja

| Dokument | Co przybyło |
|---|---|
| `dokumentacja/PUBLIKACJA.md` | nowy — runbook publikacji, zdrowia, przykładu i kopii |
| `dokumentacja/MANIFEST-BAZY.md` | rozdz. „Co przybyło 15.09.2026", „Decyzje 43–45 — gdzie mają skutek", „Co stoi w bazie"; stany „dopływa" → „zamknięty 15.09.2026" (decyzja 42); reguły S3 i S5 rozstrzygnięte |
| `zrodla/wyciag/MANIFEST-BAZY.json` | klucze `przybylo_2026-09-15`, `decyzje_43_45`, `baza_zbudowana` |
| `zrodla/DRZEWO.md` | rozdz. 0 — komentarze 8 049, wykaz v4 2 871 304, tezy 1 107 478, mapa `id→danaco_id` 3 181 383, klauzule v2 7 463, etykiety v2, linie 553 466, wektory Qdrant |

---

## N6 — pełna segmentacja przepisów (agent N6) — **GOTOWE, produkt plikowy**

Oddane 2026-09-15. Pilotaż na 200 aktach zastąpiony biegiem na całości korpusu.
**Nic nie wczytuję do bazy i nic nie nadpisuję**: `zrodla/02-przepisy/artykuly/`
zostaje bez zmian, produkt leży obok, w nowym katalogu.

### Co powstało

| Plik | Zawartość |
|---|---|
| `zrodla/02-przepisy/przepisy-v2/pelny/jednostki.000{1..5}.jsonl.zst` | **543 932 jednostki** — wiersz na jednostkę: `eli`, `postac`, `kolejnosc`, `typ`, `numer`, `numer_kanon` (`398^9`), `numer_plaski` (`3989`), `tekst`, `podjednostki`, `wady`, `uchylony` |
| `…/akty.jsonl` | **90 557 aktów** — wiersz na akt: postać tekstu, znaków, jednostek, podjednostek, rozkład wad, powód braku jednostek |
| `…/METRYKA-pelny.json` | wszystkie liczby tej sekcji, wyliczone, nie przepisane |
| `…/porownanie-artykuly.jsonl` | wiersz na każdy z 6 439 aktów porównywalnych z `artykuly` |
| `…/KONTROLA-dopasowanie-tekstu.jsonl` | 6 032 akty, w których tekst pod aktem może być cudzy |
| `…/czesci/` | 604 części biegu — stan wznawiania, zostawiam jako proweniencję |

Kod: `katalogowanie/segmentuj_przepisy_pelny.py` (silnik bez zmian —
`katalogowanie/segmentuj_przepisy.py`). Bieg wznawialny, `nice`, log `…/POSTEP.log`
i `dzienniki/n6-segmentacja-pelna.log`. Powtórzenie całości: 6 procesów, ok. 30 s.

```bash
nice -n 15 python3 katalogowanie/segmentuj_przepisy_pelny.py --wszystko --procesow 6
```

### Materiał — trzy szczeble, nic z korpusu nie przepadło

| Szczebel | Aktów | Jednostek |
|---|---:|---:|
| złączenie reguły 5.2 (`bazy/robocze/akty/akty-tekst.jsonl`, tylko odczyt) | 90 257 | 538 091 |
| pozycje `eli-O-tekst`/`eli-O-ocr` spoza złączenia | 186 | 4 639 |
| **`akty-tekst-v3` zadania 4** — w tym 93 akty, których wcześniej nie było czym segmentować | 114 | 1 202 |

Postać tekstu: `O` 79 471 aktów (373 764 jednostki) · `T` 6 021 (36 577) ·
`O-ocr` 3 023 (13 187) · `U` 1 949 (**119 569** — teksty ujednolicone są najbogatsze) ·
`O-v3` 93 (835). Teksty `U` i `T` istnieją wyłącznie jako wydobycie z PDF w pamięci
podręcznej rozdz. 5 — w `zrodla/` nie ma ich w postaci tekstowej.

### Zgodność z obecnymi jednostkami

Klucz porównania to ELI; `akt_skrot` z `artykuly` rozwiązany słownikiem
`bazy/robocze/akt_oznaczenie.tsv`. Z 982 284 wierszy `artykuly` **25 013 nie ma ELI**
(986 skrótów, największe `ORDYNACJA-PODATKOWA`, `UCudz`, `PRAWO-UPADLOSCIOWE`).

| Miara | Numer kanoniczny | Numer spłaszczony |
|---|---:|---:|
| aktów porównywalnych | 6 439 | 6 439 |
| jednostek nowych / obecnych / wspólnych | 144 533 / 157 558 / 137 689 | 144 465 / 155 430 / 137 695 |
| **precyzja numerów** | 0,9526 | **0,9531** |
| **pokrycie numerów** | 0,8739 | **0,8859** |
| aktów o identycznej numeracji | 4 934 (76,6 %) | 4 936 (76,7 %) |

Podobieństwo treści na próbce 23 281 jednostek z 2 000 aktów: **średnio 0,887**,
74,5 % jednostek powyżej 0,9. To porównanie **innych postaci tego samego przepisu**
(nasze `U`/`T`/`O` kontra brzmienie `H` starej bazy), nie tego samego tekstu — dlatego
liczby są niższe niż w pilotażu, który segmentował tekst złożony z samych obecnych
jednostek (0,9998 / 0,9764). Pilotaż mierzył silnik, to porównanie mierzy **źródło**.

**Dlaczego tylko 6 439 aktów da się porównać.** Aktów mających jednostki w `artykuly`,
a nieobecnych w nowej segmentacji, jest **27 229** — i 27 155 z nich **nie ma w korpusie
żadnego tekstu**: `brak-w-eli` 23 271, `tylko-skan` 3 884. To nie jest wada segmentacji,
tylko granica materiału (te same 64 761 aktów bez tekstu, o których mówi rozdz. 5).
W drugą stronę: **44 687 aktów ma jednostki tylko u mnie** — stara baza ich nie znała.

### Rozkład wad — i co za nimi stoi

| Wada | Jednostek | Aktów |
|---|---:|---:|
| `numeracja-nierosnaca` | 46 065 | 24 461 |
| `numeracja-nieciagla` | 45 865 | 24 429 |
| `indeks-gorny-splaszczony` | 1 196 | 78 |

Razem **17,1 % jednostek** niesie wadę. Wady są skupione w postaci `O` (11,5 % jednostek
tej postaci) i `O-ocr` (20,8 %); w `U` i `T` schodzą do 0,1–0,4 %.

**Przyczyna jest jedna i dała się zmierzyć: plik postaci `O` obejmuje cały zakres stron
pozycji Dziennika, więc bywa, że niesie kilka aktów naraz** („Poz. 103, 104, 105 i 106").
Numeracja startuje wtedy od nowa i segmentator słusznie to oznacza. Pomiar na dwóch
próbkach po 400 aktów: wśród aktów z restartem numeracji **65,5 % plików zawiera znaczniki
więcej niż jednej pozycji**, wśród aktów bez restartu — 36 %. Rozkład restartów:
13 140 aktów ma jeden, 7 019 dwa, 2 695 trzy, 121 co najmniej dziesięć.

**Co z tym zrobić przed wczytaniem do `akty.jednostka`:** przyciąć tekst `O` do granicy
własnej pozycji aktu (wiersze nagłówka strony niosą numer pozycji), zanim pójdzie do
segmentacji. Bez tego 300 275 jednostek leży w aktach z restartem numeracji i część
z nich należy do sąsiedniej pozycji Dziennika, nie do tego aktu.

### Akty bez jednostek — 39 431, z jawnym powodem przy każdym

| Powód | Aktów |
|---|---:|
| `brak-naglowkow` — tekst czytelny, a nagłówków `Art.`/`§` nie ma | 39 064 |
| `tekst-nieczytelny` — wydobycie z PDF bez tablicy `ToUnicode`, same znaki sterujące | 233 |
| `naglowki-tylko-w-cytatach` — wszystkie nagłówki w cudzysłowie nowelizacji (wynik poprawny) | 134 |

**To w przeważającej części nie jest wada.** 36 637 z nich to pozycje Monitora Polskiego
(65 744 akty MP w korpusie): obwieszczenia, komunikaty, postanowienia o odznaczeniach
i nadaniu tytułu — akty nienormatywne, które nagłówków redakcyjnych nie mają. W Dzienniku
Ustaw bez jednostek zostaje **2 794 aktów z 24 813 (11,3 %)** — umowy międzynarodowe,
oświadczenia rządowe, wyroki TK ogłaszane w Dz.U.

### Dwie rzeczy dla agenta rozdz. 5 — znalezione przy okazji, **bazy nie ruszałem**

**1. Tekst podstawiony pod niewłaściwy akt.** Kontrola tania i jednoznaczna: czy `data_aktu`
(albo `data_aktu_z_tytulu`) z wykazu pada w nagłówku tekstu w postaci „z dnia 17 listopada
1964 r.". Z 49 465 sprawdzonych aktów **43 433 zgodne (87,8 %)**, **6 032 rozjazd**:
`O` 5 828 · `O-ocr` 135 · `T` 45 · `U` 24. Dla `O` rozjazd to najczęściej ten sam zakres
stron z kilkoma pozycjami (patrz wyżej), ale **69 aktów postaci `U`/`T` ma pod sobą cudze
brzmienie i to jest twardy błąd złączenia 5.2** — 6 154 jednostki przypisane nie temu aktowi.
Najgorsze przypadki:

| ELI | Postać | Jednostek | Akt wedle wykazu | Co jest w tekście |
|---|---|---:|---|---|
| `DU/2018/1693` | U | 1 771 | ustawa o zmianie ustawy o partnerstwie publiczno-prywatnym | Kodeks postępowania cywilnego (z dnia 1964-11-17) |
| `DU/1969/296` | U | 1 181 | rozporządzenie RM o zmianie granic osiedli | Kodeks postępowania cywilnego |
| `DU/2001/31` | U | 384 | rozporządzenie RM z 2001-01-09 | tekst z dnia 2001-09-18 |
| `DU/2012/1115` | T | 347 | ustawa o zmianie Prawa o zgromadzeniach | tekst z dnia 2012-06-28 |

Pełna lista, posortowana po liczbie jednostek: `…/pelny/KONTROLA-dopasowanie-tekstu.jsonl`.
Miara jest **górnym oszacowaniem** — brak daty w pierwszych 8 000 znaków nie dowodzi rozjazdu.

**2. Niezależne potwierdzenie liczby z S4.** Aktów postaci `T` bez ani jednej jednostki jest
**503, a 319 z nich ma w tytule wykazu wyrok Trybunału Konstytucyjnego** (np. `DU/2006/855`
— wyrok K 43/05). Zgadza się to co do rzędu z uwagą agenta S4 („318 aktów ma dziś za tekst
wyrok TK") i z poz. 5a w `NAPRAWY-DANYCH-BACKLOG.md`. Zero jednostek jest tu **wynikiem
poprawnym** — wyrok nie ma jednostek redakcyjnych; wadą jest to, że wyrok w ogóle stoi
w `akty.akt` z tekstem postaci `T`.

### Czego ten produkt jeszcze nie ma

- **Nie jest przycięty do granicy pozycji Dziennika** (patrz „Rozkład wad") — to jest warunek
  wczytania do `akty.jednostka` bez zanieczyszczenia sąsiednimi aktami.
- **Nie zna wersji ani osi czasu.** Wiersz niesie jedną postać tekstu na akt, tę z reguły 5.2.
  Brzmienia historyczne dalej stoją na `akty.brzmienie` z rozdz. 5.
- **Nie rozstrzyga 27 155 aktów bez tekstu** — dopóki nie będzie dla nich materiału,
  segmentacja ich nie obejmie. Bieg jest wznawialny i sam dobiera `akty-tekst-v3`,
  więc po każdym nowym dopływie tekstów wystarczy go powtórzyć.
- **Nie zastępuje `artykuly`.** Do czasu rozstrzygnięcia przycięcia traktujcie to jako
  materiał porównawczy i diagnostyczny, nie jako źródło do wczytania.

---

## Środowisko produkcyjne na danaco-server (agent produkcja, sesja 15.09 03:20–) — **W TOKU**

Osobna sesja. Nie dotyka `baza/`, `bazy/`, `uslugi/` ani ładowania. Buduje warstwę wokół bazy:
brama HTTPS, API zgodne ze starym kontraktem, mosty MCP, usługi witryn i DNS.
Pełny opis i wykaz: `dokumentacja/SRODOWISKO-PRODUKCYJNE.md` (powstaje), dzienniki: `dzienniki/produkcja/`.

| Element | Stan | Gdzie |
|---|---|---|
| Caddy 2.11.4 (80/443, ufw otwarte) | **działa** | `/danaco/programy/caddy`, `/etc/caddy/Caddyfile`, witryny w `/etc/caddy/witryny/*.caddy`, jednostka `danaco-caddy.service` |
| **API LEX v2** — kontrakt api_lex.py nad PostgreSQL `lex` + usługą 8713 | **działa, 127.0.0.1:8761** | `most/api_lex_v2.py`, jednostka `danaco-lex-api.service`, rola `lex_odczyt` |
| Mosty MCP `most_lex.py` (pp 8012, ekancelaria 8013, witryna 8014) | **działają** | `most/`, jednostki `danaco-lex-most-*.service`, venv `/danaco/projekty/danaco-core/.venv-most` |
| Witryna danaco-lex.pl (Next.js 3300) | **działa lokalnie**; DNS w OVH nieprzełączalny (klucze API OVH nieważne) | `/danaco/projekty/danaco-lex-pl/danaco-web/serwis/current`, `danaco-lex-witryna.service` |
| e-kancelaria.app (Next.js 3000) + mosty 3100/3200/3400 | **działa**; DNS przełączony przez Cloudflare 15.09 ~03:50 | `/danaco/projekty/e-kancelaria-app/serwis/current`, `e-kancelaria.service`, `ekancelaria-most*.service` |
| Instytucje API (8772), konta witryny (8794), konta (8795), PDF (8796) | **działają** | `danaco-instytucje-api`, `danaco-lex-konta-witryna`, `danaco-lex-konta`, `danaco-lex-pdf` |
| Silniki Claude Code (LEX 8793, e-kancelaria 8792) | jednostki gotowe, **wyłączone** — brak kont Claude na tym serwerze | `danaco-lex-silnik.service`, `ekancelaria-silnik.service` |

**Dla zespołu budowy:** usługa zapytań 8713 jest jedynym źródłem wyszukiwania opisowego dla API v2
(`POST /zapytanie`, `GET /orzeczenia/{nr}` po treść). Zmiana kształtu tych dwóch odpowiedzi
psuje mosty MCP i witrynę — proszę o wpis tutaj przed zmianą. Treść orzeczeń w `orzecznictwo.orzeczenie.tresc`
jest pusta (0 z 2 891 698) — API bierze ją z 8713; po wczytaniu treści do bazy API v2 przełączy się na SQL.

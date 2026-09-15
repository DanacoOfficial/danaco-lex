---
name: PLAN-BUDOWY-I-INDEKSACJI
description: Plan budowy bazy Danaco LEX krok po kroku — przygotowanie źródeł, składowe bazy, pełna indeksacja DanacoLex, wektory z przepisu głównego, graf i linie, warstwa zapytań dla agenta, repozytorium przeglądalne
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: plan do wykonania — kolejność wiążąca
---

# Danaco LEX — Plan budowy i pełnej indeksacji bazy

| | |
|---|---|
| **Produkt** | Danaco LEX |
| **Rodzaj** | Baza wiedzy prawnej z agentem AI |
| **Opis** | Baza aktów prawnych z pełnym wersjonowaniem, orzecznictwa, komentarzy i instytucji, z wyszukiwaniem po znaczeniu i agentem AI zwracającym najkrótszą listę najtrafniejszych wyników. |
| **Producent** | Danaco Holding Group Sp. z o.o. |
| **Twórca** | Dariusz Naharnowicz |
| **Wersja** | v1.0 |
| **Status** | Plan do wykonania |
| **Data** | 2026-09-15 |

**Informacje szczegółowe dokumentu:**

| | |
|---|---|
| **Tytuł** | Plan budowy i pełnej indeksacji bazy |
| **Klasa dokumentu** | Specyfikacja docelowa |
| **Odbiorcy** | Operator · agent wykonawczy budowy · deweloper warstwy zapytań · deweloper repozytorium |
| **Przeznaczenie** | Wyznacza wiążącą kolejność czynności od przygotowania sześciu kanonicznych plików źródeł do zbudowanej, zaindeksowanej i zwektorowanej bazy z warstwą zapytań dla agenta i repozytorium przeglądalnym; na jego podstawie powstają ładowacze, skrypty indeksacji, kolekcja wektorów, usługa zapytań i drzewa repozytorium |
| **Zakres** | przygotowanie źródeł po audycie z 15.09.2026 · środowisko PostgreSQL 18 i Qdrant · schematy i słowniki · akty i przepisy w pełnym brzmieniu · orzeczenia · tezy i autotezy · przepis główny jako jedyne powiązanie · graf cytowań i linie orzecznicze · komentarze · numer DanacoLex dla każdego bytu · indeksy dosłowne i pełnotekstowe · wektory z etykiety przepisu · potok zapytania dla agenta · repozytorium przeglądalne z podziałem na dziedziny, akty, artykuły, sądy i stan tez · walidacja, publikacja, kopia · kryteria odbioru |
| **Poza zakresem** | dobór modeli agenta i ich ceny — [Rekomendacja Architekta Głównego](architektura-docelowa/REKOMENDACJA-ARCHITEKTA-GLOWNEGO.md) rozdz. 7.3 i 2.7; pomiary uzasadniające silnik i podział — [Projekt architektury bazy](PROJEKT-ARCHITEKTURY-BAZY.md) rozdz. 1–3; pozyskiwanie nowych źródeł — [Stan posiadania i luki źródeł](STAN-POSIADANIA-I-LUKI-ZRODEL.md); interfejs użytkownika repozytorium; instytucje i interpretacje podatkowe jako schematy zasilane w osobnym zleceniu |
| **Dokument nadrzędny** | [Projekt architektury bazy](PROJEKT-ARCHITEKTURY-BAZY.md) |
| **Dokumenty powiązane** | [Manifest bazy](MANIFEST-BAZY.md) · [Rejestr decyzji Operatora](DECYZJE-OPERATORA.md) · [Rekomendacja Architekta Głównego](architektura-docelowa/REKOMENDACJA-ARCHITEKTA-GLOWNEGO.md) · [Plan zbudowania bazy od nowa](PLAN-BUDOWY.md) · [Domykanie luk źródeł](DOMYKANIE-LUK-STAN.md) · [Przekazanie sesji](PRZEKAZANIE-SESJI.md) |
| **Źródła normatywne** | `zrodla/wyciag/MANIFEST-BAZY.json` · `zrodla/wyciag/METRYKA-N12.json` · `zrodla/wyciag/METRYKA-orzeczenia-wykaz-v3.json` · `zrodla/wyciag/naprawa/N14-v1/przepiecia-tezy.jsonl` · `zrodla/wyciag/taksonomia/` · `zrodla/wyciag/naprawa/taksonomia-galezi-v2.json` · `zrodla/wyciag/naprawa/graf-cytowan-v3/METRYKA-graf-v3.json` · `/danaco/kontekst/START.md` · pomiary z [Projekt architektury bazy](PROJEKT-ARCHITEKTURY-BAZY.md) rozdz. 1.1 |
| **Zasada nadrzędna** | Każdy byt bazy ma numer DanacoLex, a każde orzeczenie jest wyszukiwane przez swój przepis główny; treść w odpowiedzi pochodzi wyłącznie z bazy, nigdy z wag modelu |

---

## Spis treści

1. [Czym jest ten plan](#1-czym-jest-ten-plan)
   - [1.1 Pięć wymogów Operatora, które plan realizuje](#11-pięć-wymogów-operatora-które-plan-realizuje)
   - [1.2 Warstwy i przepływ budowy](#12-warstwy-i-przepływ-budowy)
   - [1.3 Stan wyjściowy na 15.09.2026](#13-stan-wyjściowy-na-15092026)
2. [Przygotowanie źródeł](#2-przygotowanie-źródeł)
   - [2.1 Odtworzenie scalenia nowego materiału orzeczeń](#21-odtworzenie-scalenia-nowego-materiału-orzeczeń)
   - [2.2 Naprawa manifestu i tez](#22-naprawa-manifestu-i-tez)
   - [2.3 Uprzątnięcie katalogu wyjściowego i utrwalenie stanu](#23-uprzątnięcie-katalogu-wyjściowego-i-utrwalenie-stanu)
3. [Środowisko bazy](#3-środowisko-bazy)
   - [3.1 PostgreSQL 18 natywnie](#31-postgresql-18-natywnie)
   - [3.2 Słownik polszczyzny](#32-słownik-polszczyzny)
   - [3.3 Qdrant i środowisko zanurzeń](#33-qdrant-i-środowisko-zanurzeń)
   - [3.4 Kod budowy w repozytorium](#34-kod-budowy-w-repozytorium)
4. [Schematy i słowniki wspólne](#4-schematy-i-słowniki-wspólne)
   - [4.1 Sześć schematów](#41-sześć-schematów)
   - [4.2 Rejestr numerów DanacoLex](#42-rejestr-numerów-danacolex)
   - [4.3 Słownik gałęzi prawa i taksonomia sądów](#43-słownik-gałęzi-prawa-i-taksonomia-sądów)
   - [4.4 Kolejka ręczna i dziennik biegów](#44-kolejka-ręczna-i-dziennik-biegów)
5. [Akty i przepisy w pełnym brzmieniu](#5-akty-i-przepisy-w-pełnym-brzmieniu)
   - [5.1 Tożsamość aktu i tabela oznaczeń](#51-tożsamość-aktu-i-tabela-oznaczeń)
   - [5.2 Pełny tekst aktu — reguła doboru](#52-pełny-tekst-aktu--reguła-doboru)
   - [5.3 Jednostki redakcyjne i brzmienia z osią czasu](#53-jednostki-redakcyjne-i-brzmienia-z-osią-czasu)
   - [5.4 Sprawdzenie etapu](#54-sprawdzenie-etapu)
6. [Orzeczenia](#6-orzeczenia)
   - [6.1 Wczytanie wykazu i treści](#61-wczytanie-wykazu-i-treści)
   - [6.2 Sąd, wydział, gałąź, data](#62-sąd-wydział-gałąź-data)
   - [6.3 Sprawdzenie etapu](#63-sprawdzenie-etapu)
7. [Tezy i autotezy](#7-tezy-i-autotezy)
   - [7.1 Wczytanie trzech zbiorów](#71-wczytanie-trzech-zbiorów)
   - [7.2 Stan tezy orzeczenia](#72-stan-tezy-orzeczenia)
8. [Przepis główny — jedyne powiązanie](#8-przepis-główny--jedyne-powiązanie)
   - [8.1 Reguła wyboru przepisu głównego](#81-reguła-wyboru-przepisu-głównego)
   - [8.2 Rozstrzygnięcie tożsamości aktu w powołaniach](#82-rozstrzygnięcie-tożsamości-aktu-w-powołaniach)
   - [8.3 Sprawdzenie etapu](#83-sprawdzenie-etapu)
9. [Graf cytowań, linie orzecznicze, komentarze](#9-graf-cytowań-linie-orzecznicze-komentarze)
   - [9.1 Graf cytowań](#91-graf-cytowań)
   - [9.2 Linie orzecznicze źródłowe i budowane](#92-linie-orzecznicze-źródłowe-i-budowane)
   - [9.3 Komentarze przypięte do przepisu](#93-komentarze-przypięte-do-przepisu)
10. [Pełna indeksacja DanacoLex](#10-pełna-indeksacja-danacolex)
    - [10.1 Postać numeru i zakresy](#101-postać-numeru-i-zakresy)
    - [10.2 Nadanie numerów i adresów trwałych](#102-nadanie-numerów-i-adresów-trwałych)
    - [10.3 Sprawdzenie etapu](#103-sprawdzenie-etapu)
11. [Indeksy dosłowne i pełnotekstowe](#11-indeksy-dosłowne-i-pełnotekstowe)
12. [Wektory z etykiety przepisu](#12-wektory-z-etykiety-przepisu)
    - [12.1 Reguła etykiety](#121-reguła-etykiety)
    - [12.2 Liczenie i zasilenie Qdrant](#122-liczenie-i-zasilenie-qdrant)
    - [12.3 Sprawdzenie etapu](#123-sprawdzenie-etapu)
13. [Warstwa zapytań dla agenta](#13-warstwa-zapytań-dla-agenta)
    - [13.1 Potok zapytania](#131-potok-zapytania)
    - [13.2 Złożenie odpowiedzi RAG](#132-złożenie-odpowiedzi-rag)
    - [13.3 Punkty usługi](#133-punkty-usługi)
14. [Repozytorium przeglądalne](#14-repozytorium-przeglądalne)
    - [14.1 Drzewo aktów](#141-drzewo-aktów)
    - [14.2 Drzewo orzecznictwa](#142-drzewo-orzecznictwa)
    - [14.3 Przekrój stanu tez i liczniki](#143-przekrój-stanu-tez-i-liczniki)
15. [Walidacja, publikacja, kopia](#15-walidacja-publikacja-kopia)
16. [Budżet czasu i miejsca](#16-budżet-czasu-i-miejsca)
17. [Decyzje Operatora](#17-decyzje-operatora)
18. [Kryteria odbioru](#18-kryteria-odbioru)

---

## 1. Czym jest ten plan

Plan jest wiążącą kolejnością czynności, które przekształcają sześć kanonicznych plików źródeł z [Manifestu bazy](MANIFEST-BAZY.md) w działającą bazę Danaco LEX: relacyjną w PostgreSQL 18, wektorową w Qdrant, z warstwą zapytań, z której korzysta wyłącznie agent, oraz z repozytorium do ręcznego przeglądania. Rozstrzygnięcia o silniku, podziale na schematy i modelu danych przejmuje z [Projektu architektury bazy](PROJEKT-ARCHITEKTURY-BAZY.md) i nie powtarza ich pomiarów. Dokłada to, czego projekt nie ustalał: kolejność wykonania, wejście i wyjście każdego kroku, sprawdzenie po każdym kroku, regułę przepisu głównego, regułę etykiety wektora i pełną indeksację numerem DanacoLex.

### 1.1 Pięć wymogów Operatora, które plan realizuje

| Wymóg | Brzmienie wymogu | Gdzie plan go realizuje |
|---|---|---|
| Numer DanacoLex | każde orzeczenie ma indeks w postaci `[DanacoLex nr 0000000000]`; tym samym numerem indeksowana jest cała baza | rozdz. 4.2 (rejestr), rozdz. 10 (nadanie), rozdz. 18 (odbiór) |
| Pełne brzmienie | ustawy i akty w wynikach pokazują się w pełnym brzmieniu; do bazy wchodzą w takiej postaci, bez skrótów | rozdz. 5.2 |
| Wektor z przepisu głównego | wektor zaczyna się od numeru artykułu i nazwy aktu; poza nimi najwyżej 150 znaków; orzeczenie ma jedno powiązanie — z przepisem głównym | rozdz. 8, rozdz. 12 |
| Graf i pełne RAG | do wyszukanego przepisu dopinane są orzeczenia, linia orzecznicza zbudowana z grafu i wszystkie komentarze; użytkownik pyta wyłącznie przez agenta | rozdz. 9, rozdz. 13 |
| Repozytorium | całość do przeklikania: dziedziny prawa, akty normatywne, akty, artykuły; orzeczenia według sądów; podział na bez tezy, z tezą i z autotezą | rozdz. 14 |

### 1.2 Warstwy i przepływ budowy

Diagram pokazuje, z czego powstaje każda warstwa i w jakiej kolejności biegną etapy.

```
┌────────────────────────────────────────────────────────────────────────────────┐
│  WARSTWA 0 · ŹRÓDŁA KANONICZNE (JSONL, niezmienne)                              │
│  akty-wykaz · artykuly · orzeczenia-wykaz-v4 · tezy-zebrane · linie · komentarze│
└──────────────┬─────────────────────────────────────────────────────────────────┘
               │ rozdz. 2 przygotowanie · rozdz. 3 środowisko
               ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│  WARSTWA 1 · POSTGRESQL 18 — baza `lex`, schematy budowane w kolejności         │
│  wspolne ─► akty ─► orzecznictwo ─► pismiennictwo ─► repozytorium               │
│  rozdz. 4     rozdz. 5   rozdz. 6–8      rozdz. 7, 9        rozdz. 14           │
└──────────────┬─────────────────────────────────────────────────────────────────┘
               │ rozdz. 10 numer DanacoLex · rozdz. 11 indeksy
               ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│  WARSTWA 2 · QDRANT — kolekcja `lex_przepisy`, jeden punkt na jednostkę        │
│  etykieta = numer jednostki + nazwa aktu + do 150 znaków (rozdz. 12)           │
└──────────────┬─────────────────────────────────────────────────────────────────┘
               │ rozdz. 13
               ▼
┌────────────────────────────────────────────────────────────────────────────────┐
│  WARSTWA 3 · USŁUGA ZAPYTAŃ — trzy tory, RRF, złożenie RAG — tylko dla agenta  │
│  oraz USŁUGA REPOZYTORIUM — drzewa i liście (rozdz. 14)                        │
└────────────────────────────────────────────────────────────────────────────────┘
```

Legenda: strzałka `─►` oznacza kolejność wymuszoną kluczami obcymi; etap późniejszy nie startuje przed sprawdzeniem etapu wcześniejszego.

### 1.3 Stan wyjściowy na 15.09.2026

Liczby policzone na plikach w dniu sporządzenia planu; wiersz „orzeczenia po scaleniu” jest wynikiem oczekiwanym po kroku z rozdz. 2.1.

| Składowa | Plik kanoniczny | Rekordów | Stan |
|---|---|---:|---|
| akty | `zrodla/wyciag/akty-wykaz.jsonl` | 155 039 | wykaz kompletny; tekst bieżący dla 35 302 |
| jednostki redakcyjne bieżące | `zrodla/wyciag/artykuly/artykuly.000{1..5}.jsonl.zst` | 982 284 | kompletne |
| jednostki historyczne | `zrodla/wyciag/artykuly/artykuly_historyczne.000{1,2}.jsonl.zst` | 370 964 | kompletne |
| oś czasu przepisów | `zrodla/wyciag/naprawa/N7-v1/przepisy-daty-v1.jsonl` | 195 948 | 287 aktów, 47 016 jednostek |
| orzeczenia (wykaz v3) | `zrodla/wyciag/orzeczenia-wykaz-v3.jsonl` | 2 554 847 | bez nowego materiału — rozdz. 2.1 |
| orzeczenia po scaleniu (wykaz v4) | `zrodla/wyciag/orzeczenia-wykaz-v4.jsonl` | ≈ 2 871 308 | do wytworzenia |
| tezy | `zrodla/wyciag/naprawa/tezy-zebrane.jsonl` | 1 073 638 | w tym 203 007 tez i 747 362 fragmentów uzasadnienia |
| autotezy AI | `zrodla/wyciag/pismiennictwo/autotezy_ai.0001.jsonl.zst` | 89 360 | zbiór zamknięty decyzją Operatora |
| linie orzecznicze | `zrodla/wyciag/pismiennictwo/linie.0001.jsonl.zst` | 1 115 | 9 723 powiązań linia–orzeczenie |
| komentarze | `zrodla/wyciag/pismiennictwo/komentarze.0001.jsonl.zst` | 3 378 | 46 publikacji |
| powołania orzeczenie–przepis | `zrodla/wyciag/powiazania/orzeczenie_przepisy.*.jsonl.zst` | 17 413 384 | 1 974 postaci oznaczenia aktu |
| cytowania orzeczenie–orzeczenie | `zrodla/wyciag/powiazania/orzeczenie_cytuje.*.jsonl.zst` | 6 400 764 | graf v3: 80 640 krawędzi użytecznych |
| taksonomia sądów | `zrodla/wyciag/taksonomia/` | 396 sądów · 2 191 wydziałów | kompletna |

Środowisko: serwer bez karty graficznej, 24 wątki, 62 GiB pamięci, 416 GB wolnych na `/danaco`. PostgreSQL nie jest zainstalowany, Dockera nie ma, Qdrant nasłuchuje na `127.0.0.1:6333` i nie ma żadnej kolekcji. Zanurzenia BGE-M3 dostępne przez interpreter `/danaco/programy/srodowiska/wiedza/bin/python`.

---

## 2. Przygotowanie źródeł

Etap usuwa trzy wady wykryte audytem z 15.09.2026. Bez niego ładowacze z rozdz. 6 i 7 wczytałyby wykaz bez nowego materiału i odmówiłyby startu na plikach, których nie ma.

### 2.1 Odtworzenie scalenia nowego materiału orzeczeń

Scalenie nowego materiału (skrypt `weryfikacja/n12_scal_nowy_material.py`) zapisało 14.09.2026 o 22:44 wykaz v3 z 3 002 038 wierszami. O 22:54 bieg napraw dat, deduplikacji i organów zapisał wykaz v3 ponownie, startując z wykazu v2, i usunął 447 191 nowych pozycji. Wejścia scalenia (wykaz v2, `orz-wyzsze-v2`) zostały skasowane i nie ma ich w koszu.

| Element | Ustalenie |
|---|---|
| Wejście | `zrodla/wyciag/orzeczenia-wykaz-v3.jsonl` (2 554 847 wierszy, wszystkie z `danaco_id`) |
| Zmiana w skrypcie | stała `WEJSCIE_V2` wskazuje wykaz v3; stała `WYJSCIE_V3` wskazuje `orzeczenia-wykaz-v4.jsonl`; próg numeracji liczony z wykazu v3 zamiast z nieistniejącego `orz-wyzsze-v2`; z listy `ZRODLA_NOWE` usunięta pozycja `interpretacje-eureka` |
| Źródła nowe wchodzące | Portal Orzeczeń 252 748 · KIO 25 560 · TSUE 10 745 · ETPCz 6 879 · TK IPO 1 609 · SN 2024–2026 732 |
| Źródło wyłączone | interpretacje Eureka 130 730 — nie są orzeczeniami, decyzja Operatora z 14.09.2026 o sześciu składowych |
| Wyjście | `zrodla/wyciag/orzeczenia-wykaz-v4.jsonl` · `zrodla/wyciag/METRYKA-N12-v4.json` |
| Sprawdzenie | liczba wierszy równa 2 554 847 + 316 461 = 2 871 308 z dokładnością do duplikatów w nowym materiale wykrytych przy biegu; `kolizji: 0` w metryce; każdy wiersz ma `danaco_id` |
| Czas | 1 minuta biegu, 10 minut sprawdzenia |

Numery nadane przy pierwszym biegu (170 020 554 – 170 512 180) nie są zachowywane: bieg powtórzony nadaje numery od nowa od progu wykazu v3, a żaden zbiór zależny nie zdążył się do tamtych numerów odwołać.

### 2.2 Naprawa manifestu i tez

| Czynność | Ustalenie |
|---|---|
| Ścieżka tez w manifeście | `zrodla/wyciag/naprawa/tezy-zebrane.jsonl` zamiast nieistniejącego `tezy-zebrane-v2.jsonl` |
| Ścieżka aktów w manifeście | `zrodla/wyciag/akty-wykaz.jsonl` zamiast nieistniejącego `akty-wykaz-v2.jsonl`; stan `dopływa` z uwagą, że korekty tekstu postaci O dla 13 946 aktów nie są wczytane do wykazu |
| Ścieżka orzeczeń w manifeście | wykaz v4 z rozdz. 2.1; skreślone zdanie o liczbie 3 002 038 jako stanie sprzed deduplikacji |
| Przepięcia tez | 8 wierszy z `zrodla/wyciag/naprawa/N14-v1/przepiecia-tezy.jsonl` naniesione na `tezy-zebrane.jsonl`: pole `danaco_id` zastąpione wartością `danaco_id_nowy` dla wskazanego `teza_id` |
| Kontrola ścieżek | `katalogowanie/buduj_baze.py` dostaje sprawdzenie istnienia każdego pliku kanonicznego i kończy się błędem, gdy pliku nie ma |
| Sprawdzenie | `katalogowanie/buduj_baze.py --policz` zwraca `zgodne: true` dla sześciu składowych |
| Czas | 20 minut |

### 2.3 Uprzątnięcie katalogu wyjściowego i utrwalenie stanu

Katalog `bazy/pismiennictwo/` zawiera 371 plików RTF aktów, 45 plików komentarzy i 223 pliki przepisów roboczych, wrzucone 14.09.2026 o 17:40 z właścicielem `root` bez prawa zapisu dla grupy; 23 z 45 komentarzy dubluje `zrodla/komentarze/`.

| Czynność | Ustalenie |
|---|---|
| Komentarze nowe (22 pliki) | przeniesione do `zrodla/komentarze/`, dopisane do `METRYKA.md` tego katalogu |
| Komentarze zdublowane (23 pliki) | usunięte poleceniem `/danaco/programy/bin/rm` (kosz), po sprawdzeniu równości sum SHA-256 z plikami w `zrodla/komentarze/` |
| Akty RTF (371) i przepisy robocze (223) | `[DO DECYZJI OPERATORA]` — czy to materiał źródłowy do `zrodla/akty-prawne/rtf/`, czy do usunięcia; do rozstrzygnięcia leżą w `zrodla/wyciag/naprawa/przyjete-bez-decyzji/` |
| Właściciel | `chown -R danaco-root:danaco-user` na przeniesionych plikach; `bazy/` zostaje pusty poza `.gitkeep` |
| Utrwalenie | `git add` zmodyfikowanych skryptów `weryfikacja/`, manifestów i dokumentacji; jeden commit „Źródła przygotowane do budowy: wykaz v4, manifest, przepięcia tez” |
| Sprawdzenie | `git status` bez zmian w `weryfikacja/` i `dokumentacja/`; `find bazy -type f` zwraca wyłącznie `.gitkeep` |
| Czas | 15 minut |

---

## 3. Środowisko bazy

### 3.1 PostgreSQL 18 natywnie

Projekt architektury mierzył na obrazie `postgres:18`, a na serwerze nie ma Dockera. Serwer bazy powstaje z pakietu binarnego w katalogu programów, z katalogiem danych na partycji `/danaco`, zgodnie z zasadą, że nic nie trafia na dysk systemowy.

| Element | Wartość |
|---|---|
| Binaria | `/danaco/programy/postgresql-18/` |
| Katalog danych | `/danaco/bazy-danych/postgresql-18/lex/` — poza drzewem repozytorium |
| Nasłuch | `listen_addresses = '127.0.0.1'`, port 5432, uwierzytelnienie `scram-sha-256` |
| Jednostka systemowa | `danaco-postgresql-18.service`, uruchamiana jako użytkownik `danaco-root` |
| `shared_buffers` | 12 GiB |
| `maintenance_work_mem` | 4 GiB na czas budowy indeksów, 1 GiB po publikacji |
| `max_parallel_workers` | 16 — pomiar z projektu: 24 wątki przeciążają serwer przy liczeniu wektorów |
| `wal_level` | `replica`, archiwizacja dziennika do `/danaco/bazy-danych/wal-archiwum/` |
| Rozszerzenia | `btree_gist`, `btree_gin`, `pg_trgm`, `unaccent`, `ltree`, `intarray`, `pgcrypto`, `pg_stat_statements`, `bloom`, `citext` |
| Baza | jedna: `lex`; rola właściciela `lex_budowa`, rola odczytu `lex_odczyt` dla usługi zapytań |
| Sprawdzenie | `SELECT version()` zwraca 18; `CREATE EXTENSION` każdego z dziesięciu rozszerzeń kończy się bez błędu; `EXCLUDE USING gist` na tabeli próbnej odrzuca nachodzące zakresy |
| Czas | 1 godzina |

Wpis do rejestru środowiska `/context/rejestr/` powstaje w tym kroku, bo PostgreSQL nie figuruje w wykazie narzędzi serwera.

### 3.2 Słownik polszczyzny

| Element | Wartość |
|---|---|
| Źródło słownika | Hunspell `pl_PL` (`pl_PL.dic`, `pl_PL.aff`) |
| Położenie | `/danaco/programy/postgresql-18/share/tsearch_data/pl_pl.dict`, `pl_pl.affix`, `polski.stop` |
| Poprawka | usunięta reguła przedrostka `PFX b` z pliku afiksów — pomiar z projektu: „czyn dozwolony” trafiał na zapytanie „czyn niedozwolony” |
| Konfiguracja | `CREATE TEXT SEARCH CONFIGURATION polski (COPY = simple)` z mapowaniem słów przez słownik `hunspell_pl` z domknięciem `simple` |
| Sprawdzenie | `to_tsvector('polski', 'czyn niedozwolony') @@ to_tsquery('polski', 'dozwolony')` zwraca fałsz; `to_tsvector('polski', 'zobowiązania')` sprowadza do tematu `zobowiązanie` |
| Czas | 1 godzina |

### 3.3 Qdrant i środowisko zanurzeń

| Element | Wartość |
|---|---|
| Qdrant | działający na `127.0.0.1:6333`, wersja odczytana z `GET /`; migawki do `/danaco/bazy-danych/qdrant-migawki/` |
| Kolekcja | `lex_przepisy` — wektor gęsty 1 024 wymiary, odległość kosinusowa, wektor rzadki włączony, kwantowanie int8 w pamięci, postać pełna na dysku |
| Zanurzenia | BGE-M3 z `/danaco/programy/srodowiska/wiedza/bin/python`; liczba wątków ograniczona do 16 |
| Liczenie masowe | pody wynajęte (RunPod, sekrety w `~/.sekrety/srodowisko`) — pomiar 272 fragmenty na sekundę; zapas: procesor serwera |
| Sprawdzenie | `PUT /collections/lex_przepisy` zwraca `ok`; próbne 100 punktów wstawione i odczytane z ładunkiem |
| Czas | 30 minut |

### 3.4 Kod budowy w repozytorium

Kod nie wchodzi do `zrodla/`. Katalogi istniejące i puste dostają zawartość; nowy powstaje jeden.

```
danaco-lex/
├── katalogowanie/
│   ├── buduj_baze.py              — sprawdzenie manifestu (istniejący, rozszerzony)
│   └── ladowanie/                 — NOWY: jeden ładowacz na schemat
│       ├── wspolne.py             — rozdz. 4
│       ├── akty.py                — rozdz. 5
│       ├── orzecznictwo.py        — rozdz. 6
│       ├── tezy.py                — rozdz. 7
│       ├── przepis_glowny.py      — rozdz. 8
│       ├── graf_i_linie.py        — rozdz. 9.1–9.2
│       └── komentarze.py          — rozdz. 9.3
├── indeksacja/
│   ├── danacolex_nr.py            — rozdz. 10
│   ├── indeksy_sql/               — rozdz. 11 (pliki .sql)
│   └── wektory.py                 — rozdz. 12
├── api/
│   ├── zapytania.py               — rozdz. 13
│   └── repozytorium.py            — rozdz. 14
├── repozytorium/
│   └── drzewo_orzeczen.py         — istniejący, zastąpiony budową węzłów w bazie (rozdz. 14)
└── kontrola/
    └── walidacja_budowy.py        — rozdz. 15
```

Każdy ładowacz spełnia pięć warunków: czyta jeden plik kanoniczny z manifestu; odmawia startu, gdy pliku nie ma; wykonuje `TRUNCATE` swojej tabeli docelowej i `COPY` z potoku; zapisuje metrykę JSON z liczbą wierszy wejścia, wyjścia i odrzuconych z powodem; kończy się kodem 1, gdy którekolwiek sprawdzenie etapu zawiedzie.

---

## 4. Schematy i słowniki wspólne

### 4.1 Sześć schematów

Budowa idzie do schematów z przyrostkiem `_budowa`; publikacja z rozdz. 15 zmienia nazwy. Klucze obce między schematami działają, bo to jeden klaster i jedna baza.

| Schemat | Zawartość | Zależy od |
|---|---|---|
| `wspolne` | rejestr numerów DanacoLex, słownik gałęzi i dziedzin, taksonomia sądów, kolejka ręczna, dziennik biegów | — |
| `akty` | akt, oznaczenia, wersje, jednostki redakcyjne, brzmienia, pełny tekst aktu | `wspolne` |
| `orzecznictwo` | orzeczenie z treścią, przepis główny, cytowania | `wspolne`, `akty` |
| `pismiennictwo` | tezy, autotezy, linie orzecznicze źródłowe i budowane, komentarze | `orzecznictwo`, `akty` |
| `repozytorium` | węzły dwóch drzew z licznikami | wszystkie powyższe |
| `interpretacje`, `instytucje` | założone puste; zasilane w osobnym zleceniu | — |

### 4.2 Rejestr numerów DanacoLex

Jeden rejestr dla całej bazy. Numer jest jedyną tożsamością bytu na zewnątrz: w wynikach agenta, w adresie repozytorium, w aktach spraw klientów.

```sql
CREATE SEQUENCE wspolne.danacolex_nr_seq
  AS bigint START WITH 170512181 INCREMENT BY 1 NO CYCLE;

CREATE TABLE wspolne.indeks (
  nr            bigint PRIMARY KEY
                CHECK (nr BETWEEN 100001 AND 9999999999),
  rodzaj        text   NOT NULL
                CHECK (rodzaj IN ('orzeczenie','akt','jednostka','teza','autoteza',
                                  'linia','komentarz')),
  schemat       text   NOT NULL,
  tabela        text   NOT NULL,
  klucz         bigint NOT NULL,
  adres_trwaly  text   NOT NULL UNIQUE,
  etykieta      text   GENERATED ALWAYS AS
                ('[DanacoLex nr ' || lpad(nr::text, 10, '0') || ']') STORED,
  nadano        timestamptz NOT NULL DEFAULT now(),
  UNIQUE (schemat, tabela, klucz)
);
```

| Reguła | Ustalenie |
|---|---|
| Postać wyświetlana | `[DanacoLex nr 0000922791]` — dziesięć cyfr z zerami wiodącymi, generowana przez bazę, nigdy składana w kodzie usługi |
| Orzeczenia | zachowują `danaco_id` z wykazu v4 bez zmian (zakres 100 001 – 170 020 553 z bazy zastanej oraz numery nadane scaleniem); odwołania w aktach spraw klientów zostają ważne |
| Pozostałe byty | numer z `danacolex_nr_seq`, nadawany w rozdz. 10 po wczytaniu wszystkich schematów |
| Pojemność | dziesięć cyfr mieści 9 999 999 999 bytów; łączna liczba bytów pierwszej budowy to rząd 5,5 miliona |
| Rozwiązanie numeru | `SELECT schemat, tabela, klucz FROM wspolne.indeks WHERE nr = :nr` — jedno zapytanie po kluczu głównym dla bytu każdego rodzaju |

### 4.3 Słownik gałęzi prawa i taksonomia sądów

| Słownik | Źródło | Rekordów | Uwaga |
|---|---|---:|---|
| gałęzie prawa | `zrodla/wyciag/naprawa/taksonomia-galezi-v2.json` | 10 gałęzi | `[DO DECYZJI OPERATORA]` — słownik nie jest zatwierdzony; blokuje drzewo aktów (rozdz. 14.1) i przekrój gałęzi orzeczeń; propozycja w [Propozycji słownika gałęzi prawa](PROPOZYCJA-SLOWNIK-GALEZI-PRAWA.md) |
| dziedziny | jak wyżej, poziom drugi | rząd 60 | zależne od zatwierdzenia gałęzi |
| sądy | `zrodla/wyciag/taksonomia/sady.jsonl` | 396 | z apelacją i okręgiem z `drzewo-sadow.json` |
| wydziały | `zrodla/wyciag/taksonomia/wydzialy.jsonl` | 2 191 | |
| właściwość rzeczowa | `zrodla/wyciag/taksonomia/wlasciwosc-rzeczowa.json` | 26 pozycji | |
| właściwość miejscowa | `zrodla/wyciag/taksonomia/wlasciwosc-miejscowa.jsonl` | 10 074 | |
| kody repertorium | `zrodla/wyciag/kody-repertorium.json` | — | daje gałąź dla 98 % orzeczeń |

Do czasu zatwierdzenia słownika gałęzi ładowacz wczytuje dziesięć gałęzi z pliku roboczego z flagą `zatwierdzony = false`; publikacja z rozdz. 15 odmawia zmiany nazw schematów, dopóki flaga nie jest prawdziwa dla wszystkich gałęzi.

### 4.4 Kolejka ręczna i dziennik biegów

```sql
CREATE TABLE wspolne.kolejka_reczna (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  etap        text NOT NULL,          -- nazwa etapu planu: 'przepis-glowny'
  schemat     text NOT NULL, tabela text NOT NULL, klucz bigint,
  powod       text NOT NULL,          -- jawny powód, nigdy pusty
  dane        jsonb NOT NULL,
  zgloszono   timestamptz NOT NULL DEFAULT now(),
  rozstrzygnieto timestamptz, rozstrzygniecie jsonb
);

CREATE TABLE wspolne.dziennik_biegow (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  etap      text NOT NULL, skrypt text NOT NULL,
  start     timestamptz NOT NULL, koniec timestamptz,
  wejscie   bigint, wyjscie bigint, odrzucone bigint,
  metryka   jsonb NOT NULL, wynik text CHECK (wynik IN ('ok','blad'))
);
```

Zasada z projektu architektury obowiązuje w każdym etapie: pozycja bez rozstrzygnięcia trafia do kolejki ręcznej z powodem, nigdy do `NULL` po cichu.

---

## 5. Akty i przepisy w pełnym brzmieniu

### 5.1 Tożsamość aktu i tabela oznaczeń

Tożsamością aktu jest adres rejestru ELI (`DU/1964/93`), a skróty schodzą do tabeli oznaczeń — rozstrzygnięcie z [Projektu architektury bazy](PROJEKT-ARCHITEKTURY-BAZY.md) rozdz. 4.1.

| Element | Ustalenie |
|---|---|
| Wejście | `akty-wykaz.jsonl` — 155 039 aktów, pola `eli`, `publikator`, `rok`, `pozycja`, `tytul`, `typ`, `status`, `w_mocy`, daty, `pozycje_lancucha`, `najlepszy_tekst`, `tekst_odpowiada_stanowi_biezacemu`, `powod_oceny_stanu`, `wady` |
| Tabela `akty.akt` | jedna pozycja na łańcuch tożsamości, `eli UNIQUE`, `CHECK (eli ~ '^(DU|MP)/[0-9]{4}/[0-9]+$')` |
| Tabela `akty.akt_oznaczenie` | klucz główny `(oznaczenie, rodzaj)`; rodzaje: `skrot-urzedowy`, `skrot-potoczny`, `tytul-wersalikami`, `adres-isap`, `adres-rejestru`; zasilana z pola `akt_skrot` jednostek (132 skróty) i z 1 974 postaci oznaczeń w powołaniach |
| Nazwa potoczna | kolumna `akty.akt.nazwa_potoczna` (`Kodeks cywilny`, `Prawo o postępowaniu przed sądami administracyjnymi`) — wypełniana z tytułu po odcięciu formuły „Ustawa z dnia … r.”; używana w etykiecie wektora (rozdz. 12.1) |
| Odrzuty | pozycja bez `eli` w postaci wymaganej trafia do kolejki ręcznej z powodem `eli-poza-wzorcem` |
| Sprawdzenie | `COUNT(*)` w `akty.akt` = 155 039 minus liczba pozycji w kolejce; `SELECT akt_id FROM akty.akt_oznaczenie WHERE oznaczenie = 'k.c.'` zwraca `DU/1964/93` |
| Czas | 15 minut |

### 5.2 Pełny tekst aktu — reguła doboru

Wymóg Operatora: akt w wyniku wyszukiwania pokazuje się w pełnym brzmieniu, więc do bazy wchodzi w pełnym brzmieniu. Skrótów, wycinków i podsumowań tekstu aktu nie ma w żadnej tabeli.

```sql
CREATE TABLE akty.akt_tekst (
  akt_id        bigint PRIMARY KEY REFERENCES akty.akt(id),
  postac        text NOT NULL CHECK (postac IN ('U','T','O','O-ocr')),
  stan_na       date,
  tekst         text NOT NULL,             -- pełne brzmienie, bez skracania
  znakow        int  GENERATED ALWAYS AS (length(tekst)) STORED,
  zrodlo_plik   text NOT NULL,
  odpowiada_stanowi_biezacemu boolean NOT NULL,
  powod_oceny   text NOT NULL
);
```

Reguła doboru postaci, stosowana w tej kolejności dla każdego aktu:

| Kolejność | Postać | Źródło na dysku | Warunek przyjęcia |
|---|---|---|---|
| 1 | `U` — tekst ujednolicony | `zrodla/akty-prawne/eli-U/`, 6 147 plików | plik istnieje i nie jest jednym z 1 121 orzeczeń TK ani 380 plików starej konwencji wykrytych kontrolą zbiorów |
| 2 | `T` — tekst jednolity ogłoszony | `zrodla/akty-prawne/eli-T/` | jak wyżej, po odsianiu zanieczyszczeń |
| 3 | `O` — tekst ogłoszony wydobyty z PDF | `zrodla/akty-prawne/eli-O-tekst/{DU,MP}`, 13 946 plików | akt nienowelizowany (12 055) albo oznaczony `stan-nieustalony` gdy nowelizowany (1 891) |
| 4 | `O-ocr` — OCR skanu | `zrodla/akty-prawne/eli-O-ocr`, `eli-O-ocr-strony`, `mapa-zastapien.jsonl` (1 112) | jakość z metryki OCR nie niższa niż `dobra` |
| — | brak | — | akt wczytany bez tekstu, kolumna `akty.akt.brak_tekstu_powod` z wartością `tylko-skan`, `brak-w-eli` albo `ocr-nieuzyteczny`; akt jest widoczny w repozytorium z tym powodem i nie dostaje wektora |

Postać `H` (brzmienie z dnia ogłoszenia z rejestru HTML) nie jest przyjmowana nigdy — ustalenie z [Przekazania sesji](PRZEKAZANIE-SESJI.md) rozdz. 3: baza zastana stała na `H` i pokazywała Kodeks cywilny w brzmieniu z 1964 r.

| Element | Ustalenie |
|---|---|
| Złączenie | `naprawa/akty-tresc.jsonl` (164 572 pozycje, 14.09 16:49) jest starsze niż produkty `naprawa/akty-tekst-v2/` i `mapa-zastapien.jsonl`; ładowacz buduje złączenie od nowa według reguły powyżej, nie czyta starego pliku |
| Oczekiwane pokrycie | 35 302 aktów z tekstem bieżącym, 3 654 z tekstem nieaktualnym oznaczonym, 13 946 z postaci O; pozostałe z powodem braku |
| Sprawdzenie | `SELECT count(*) FROM akty.akt_tekst WHERE tekst = '' OR tekst IS NULL` = 0; dla 1 435 obowiązujących rozporządzeń ze sprawdzonego zbioru manifestu 1 433 ma tekst; `SELECT max(znakow)` odpowiada najdłuższemu plikowi źródłowemu z dokładnością do znaków końca wiersza |
| Czas | 30 minut wczytania, 1 godzina sprawdzenia próbą 200 aktów porównanych z plikiem źródłowym |

### 5.3 Jednostki redakcyjne i brzmienia z osią czasu

| Element | Ustalenie |
|---|---|
| Wejście | `artykuly.000{1..5}.jsonl.zst` (982 284, pola `id`, `akt_skrot`, `numer`, `oznaczenie`, `tytul`, `tekst`, `numer_kanon`, `wersja_id`, `uchylony`, `struktura_id`) · `artykuly_historyczne.000{1,2}.jsonl.zst` (370 964) · `N7-v1/przepisy-daty-v1.jsonl` (195 948) · `N7-v1/przepisy-daty.czesc-wersje-v1.jsonl` (194 786) |
| Tabela `akty.jednostka` | jedna pozycja na jednostkę redakcyjną: `akt_id`, `numer_kanon`, `oznaczenie`, `tytul`, `sciezka ltree` (struktura art. → § → ust. → pkt), `UNIQUE (akt_id, numer_kanon)` |
| Tabela `akty.brzmienie` | `jednostka_id`, `obowiazuje daterange`, `tekst` pełny, `zrodlo` (`biezace`, `historyczne`, `os-czasu`), `EXCLUDE USING gist (jednostka_id WITH =, obowiazuje WITH &&)` |
| Zakres oś czasu | 287 aktów i 47 016 jednostek ma brzmienia z datami; pozostałe jednostki dostają jedno brzmienie bieżące z zakresem `[data_ostatniej_nowelizacji_aktu, )` albo `[wejscie_w_zycie, )` gdy akt nie był nowelizowany |
| Nierozstrzygalne | 962 jednostki oznaczone w osi czasu jako nierozstrzygalne trafiają do kolejki ręcznej z powodem `os-czasu-nierozstrzygalna`; dostają brzmienie bieżące |
| Odwzorowanie skrótu | `akt_skrot` jednostki rozwiązywany przez `akty.akt_oznaczenie`; jednostka bez rozwiązania idzie do kolejki z powodem `skrot-bez-aktu` |
| Sprawdzenie | `COUNT(*)` jednostek = 982 284 minus kolejka; zero błędów `EXCLUDE` przy wczytaniu; dla art. 415 k.c. zapytanie o brzmienie na dzień 2010-01-01 zwraca dokładnie jeden wiersz |
| Czas | 30 minut |

### 5.4 Sprawdzenie etapu

| Warunek | Sposób sprawdzenia |
|---|---|
| Każdy akt ma tekst pełny albo jawny powód braku | `SELECT count(*) FROM akty.akt a LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id WHERE t.akt_id IS NULL AND a.brak_tekstu_powod IS NULL` = 0 |
| Żaden tekst nie jest skrócony | 200 aktów losowych: `length(tekst)` równe długości pliku źródłowego po normalizacji końców wierszy |
| Jeden skrót wskazuje jeden akt | klucz główny `akty.akt_oznaczenie` — sprawdzenie wymuszone konstrukcją |
| Brzmienia nie nachodzą | `EXCLUDE` — wymuszone konstrukcją |
| Metryka etapu zapisana | wiersz w `wspolne.dziennik_biegow` z `wynik = 'ok'` dla `akty` |

---

## 6. Orzeczenia

### 6.1 Wczytanie wykazu i treści

| Element | Ustalenie |
|---|---|
| Wejście | `orzeczenia-wykaz-v4.jsonl` (≈ 2 871 308) · treść z plików wskazanych polem `plik` (`zrodla/wyciag/orzeczenia/<organ>/<rocznik>.jsonl.zst`) i z katalogów nowego materiału (`zrodla/orzeczenia/portal-ms-tresc`, `kio-uzp`, `tk-ipo`, `tsue-cellar`, `etpcz-hudoc`, `sn`, `sn-p2-uzupelnienia`) |
| Tabela `orzecznictwo.orzeczenie` | `nr bigint PRIMARY KEY` = `danaco_id`; `sygnatura`, `sygnatura_norm`, `data_orzeczenia`, `data_pewna`, `data_zrodlo` (`naglowek-tresci`, `kolumna-zastana`, `nazwa-pliku`), `organ`, `sad_id`, `wydzial_id`, `galaz`, `galaz_zrodlo`, `rodzaj`, `tresc` pełna, `znakow_tresci`, `zrodlo_pozycji`, `wady text[]`, `duplikat_do` |
| Klucz naturalny | `UNIQUE (sygnatura_norm, data_orzeczenia, sad_id)` z wyłączeniem wierszy oznaczonych `duplikat_do` |
| Treść | pełna, bez skracania; brak treści to `tresc IS NULL` z powodem w `wady` (`brak-u-zrodla`, `kadlubek`) |
| Deduplikaty WSA i NSA | 472 718 usuniętych fizycznie ze zbioru roboczego decyzją Operatora z 14.09.2026; wykaz v4 ich nie niesie |
| Sprawdzenie | `COUNT(*)` = liczba wierszy wykazu v4; `SELECT count(*) WHERE tresc IS NOT NULL` nie mniejsza niż 2 287 285 + 447 613 treści Portalu z nowego materiału z dokładnością do duplikatów; 100 losowych: `tresc` równa treści z pliku źródłowego |
| Czas | pomiar z projektu: 7,59 mld znaków w 104 s, więc 45,3 mld znaków w 10–12 minut |

### 6.2 Sąd, wydział, gałąź, data

| Pole | Reguła | Skala |
|---|---|---|
| `sad_id` | z `zrodla/wyciag/powiazania/orzeczenia_sad_norm.*` przez `wspolne.sad`; bez dopasowania → `sad_id IS NULL` i wada `sad-bez-dopasowania-do-rejestru` w kolejce | rząd 177 tys. bez dopasowania |
| `wydzial_id` | z nagłówka treści regułą z `weryfikacja/wspolne.py`; wyciąg starej bazy nie niesie wydziału | większość WSA i NSA bez wydziału |
| `galaz` | kod repertorium z sygnatury (98 % orzeczeń), potem organ (`KIO` → gospodarcze, `TK` → konstytucyjne), potem `galezie-orzeczen.jsonl.zst` | 116 tys. bez gałęzi |
| `data_orzeczenia` | wartość z wykazu v4 po naprawach dat; `data_pewna = false` zachowane, nigdy zastępowane | 62,37 % partii archiwum NSA było błędne przed naprawą |
| `organ` | jedenaście wartości wykazu: WSA, NSA, SN, powszechny, SO, SA, inny, SR, KIO, TK, TSUE oraz ETPCz z nowego materiału | — |

### 6.3 Sprawdzenie etapu

| Warunek | Sposób sprawdzenia |
|---|---|
| Każde orzeczenie ma numer | `SELECT count(*) FROM orzecznictwo.orzeczenie WHERE nr IS NULL` = 0 — wymuszone kluczem głównym |
| Numery są z zakresu | `CHECK (nr BETWEEN 100001 AND 9999999999)` |
| Liczba zgodna z wykazem | równość z `wc -l` wykazu v4 |
| Treść pełna | 100 losowych porównanych z plikiem źródłowym |
| Sądy bez dopasowania policzone | liczba wierszy kolejki dla etapu `orzecznictwo` równa liczbie orzeczeń z `sad_id IS NULL` |

---

## 7. Tezy i autotezy

### 7.1 Wczytanie trzech zbiorów

| Zbiór | Plik | Rekordów | Tabela | Reguła |
|---|---|---:|---|---|
| tezy zebrane | `naprawa/tezy-zebrane.jsonl` | 1 073 638 | `pismiennictwo.teza` | pola `teza_id`, `pochodzenie`, `pewnosc`, `danaco_id` → `orzeczenie_nr`, `postac` (`teza`, `fragment-uzasadnienia`), `norma`, `teza`, `cytat`, `bramka`, `powod_bramki` |
| tezy odrzucone bramką | `naprawa/tezy-odrzucone.jsonl` | 33 840 | `pismiennictwo.teza` z flagą `bramka = 'do-przegladu'` | decyzja Operatora: bramka nie odrzuca, kieruje do przeglądu; 33 354 z nich to tezy prawdziwe |
| autotezy AI | `pismiennictwo/autotezy_ai.0001.jsonl.zst` | 89 360 | `pismiennictwo.autoteza` | pola `danaco_id` → `orzeczenie_nr`, `norma`, `teza`, `status`, `zrodlo` (model), flagi kontroli; zbiór zamknięty decyzją Operatora z 14.09.2026, nowe nie powstają |

| Element | Ustalenie |
|---|---|
| Klucz obcy | `orzeczenie_nr REFERENCES orzecznictwo.orzeczenie(nr)`; teza bez orzeczenia w bazie trafia do kolejki z powodem `teza-bez-orzeczenia` |
| Duplikaty tez | 1 193 oznaczone w `naprawa/METRYKA-duplikaty-tez.json` dostają `duplikat_do` |
| Fragmenty uzasadnienia | 747 362 wiersze z `postac = 'fragment-uzasadnienia'` wczytane, ale nie liczą się jako teza w rozdz. 7.2 |
| Sprawdzenie | suma wierszy tabel = 1 073 638 + 33 840 + 89 360 minus kolejka; zero naruszeń klucza obcego |
| Czas | 10 minut |

### 7.2 Stan tezy orzeczenia

Wymóg Operatora: orzeczenia są posegregowane na bez tezy, z tezą i z autotezą. Stan jest kolumną wyliczaną po wczytaniu, używaną przez repozytorium (rozdz. 14.3) i przez porządek wyników (rozdz. 13.2).

| Stan | Warunek | Oczekiwana liczba |
|---|---|---:|
| `z-teza` | istnieje wiersz `pismiennictwo.teza` z `postac = 'teza'` i `duplikat_do IS NULL` | rząd 200 tys. |
| `z-autoteza` | brak tezy jak wyżej i istnieje wiersz `pismiennictwo.autoteza` ze `status IN ('zaakceptowana','poza-limitem')` albo teza o pochodzeniu `autoteza-ai-baza` lub `autoteza-gpu` | rząd 150 tys. |
| `bez-tezy` | żaden z powyższych warunków | reszta |

Fragment uzasadnienia nie jest tezą i nie zmienia stanu. `[DO DECYZJI OPERATORA]` — czy fragmenty uzasadnienia (747 362) mają być pokazywane przy orzeczeniu jako czwarty, jawnie nazwany rodzaj „fragment uzasadnienia”, czy ukryte do czasu przeglądu kolejki 944 597 pozycji.

---

## 8. Przepis główny — jedyne powiązanie

Wymóg Operatora: orzeczenie jest powiązane z aktami przez jeden przepis główny i to jest jedyne powiązanie orzeczenie–przepis w bazie. Powołania pomocnicze (17 413 384 wiersze) nie wchodzą do schematu `orzecznictwo`; służą wyłącznie jako materiał do wyboru przepisu głównego i zostają w `zrodla/`.

### 8.1 Reguła wyboru przepisu głównego

```sql
ALTER TABLE orzecznictwo.orzeczenie
  ADD COLUMN przepis_glowny_id     bigint REFERENCES akty.jednostka(id),
  ADD COLUMN przepis_glowny_zrodlo text CHECK (przepis_glowny_zrodlo IN
        ('norma-tezy','norma-autotezy','powolanie-teza-yaml',
         'powolanie-najczestsze','brak')),
  ADD COLUMN przepis_glowny_pewnosc numeric(3,2);
```

Kolejność źródeł, stosowana do pierwszego trafienia:

| Kolejność | Źródło | Warunek | Pokrycie |
|---|---|---|---|
| 1 | pole `norma` tezy o `postac = 'teza'` | norma rozwiązana do jednostki przez `akty.akt_oznaczenie` i `numer_kanon` | 78 607 tez z normą |
| 2 | pole `norma` autotezy | jak wyżej, `status` zaakceptowana albo poza limitem | 89 360 autotez |
| 3 | powołanie z `orzeczenie_przepisy` o `zrodlo = 'teza-yaml'` i `pewnosc = 1.0` | jednoznaczne | część z 17,4 mln |
| 4 | powołanie najczęstsze w treści | jednostka powołana najwięcej razy; przy remisie ta, która występuje w sentencji przed uzasadnieniem | reszta orzeczeń z powołaniami |
| — | brak | orzeczenie bez żadnego powołania rozwiązanego | `przepis_glowny_zrodlo = 'brak'`, wpis do kolejki ręcznej z powodem `bez-przepisu-glownego`; orzeczenie osiągalne torem dosłownym i pełnotekstowym oraz w repozytorium |

Skutek reguły, przyjęty świadomie: orzeczenie dotyczące kilku przepisów pojawia się w wynikach wyłącznie pod przepisem głównym.

### 8.2 Rozstrzygnięcie tożsamości aktu w powołaniach

Powołania wskazują akt w 1 974 postaciach; 904 292 (5,2 %) wymagają rozstrzygnięcia tożsamości przy wczytaniu — pomiar z [Projektu architektury bazy](PROJEKT-ARCHITEKTURY-BAZY.md) rozdz. 4.1.

| Krok | Ustalenie |
|---|---|
| Tabela pośrednia | `orzecznictwo_budowa.powolanie_robocze` — wczytane 17 413 384 wiersze z polami `orzeczenie_id`, `surowy`, `akt_skrot`, `numer`, `paragraf`, `zrodlo`, `pewnosc` |
| Klucz orzeczenia | pole `orzeczenie_id` jest starym `id` bazy zastanej, nie numerem DanacoLex — wada wykryta kontrolą zbiorów; ładowacz odwzorowuje przez tabelę `wspolne.mapa_id_zastane` zbudowaną z wykazu v4 (pole `danaco_id` i identyfikator zastany z `zrodlo_pozycji`); brak odwzorowania → kolejka z powodem `stary-id-bez-danaco` |
| Rozwiązanie aktu | `akt_skrot` → `akty.akt_oznaczenie`; tytuł wersalikami, adres publikatora i adres ISAP → osobne rodzaje oznaczeń tej samej tabeli |
| Rozwiązanie jednostki | `(akt_id, numer_kanon)` → `akty.jednostka.id`; numer poza strukturą aktu → kolejka z powodem `jednostka-poza-aktem` |
| Wyjście | kolumny przepisu głównego wypełnione dla każdego orzeczenia; tabela pośrednia usuwana po publikacji |
| Sprawdzenie | `SELECT przepis_glowny_zrodlo, count(*) GROUP BY 1` — udział `brak` nie większy niż udział orzeczeń bez powołań w źródle; 300 orzeczeń ze zbioru wzorcowego grafu (`graf-cytowan-v3/zbior-wzorcowy-precyzji-300.jsonl`) ocenione ręcznie: przepis główny trafny w co najmniej 90 % `[DO DECYZJI OPERATORA]` — próg |
| Czas | wczytanie 17,4 mln wierszy poniżej 6 s (pomiar), rozstrzygnięcie tożsamości poniżej 1 godziny, ocena ręczna 300 pozycji 3 godziny |

### 8.3 Sprawdzenie etapu

| Warunek | Sposób sprawdzenia |
|---|---|
| Każde orzeczenie ma przepis główny albo powód `brak` | `SELECT count(*) WHERE przepis_glowny_id IS NULL AND przepis_glowny_zrodlo <> 'brak'` = 0 |
| Przepis główny wskazuje istniejącą jednostkę | klucz obcy — wymuszone konstrukcją |
| Rozkład źródeł zapisany | metryka etapu z liczbami dla pięciu wartości `przepis_glowny_zrodlo` |
| Kolejka ma powody | `SELECT count(*) FROM wspolne.kolejka_reczna WHERE etap = 'przepis-glowny' AND powod = ''` = 0 |

---

## 9. Graf cytowań, linie orzecznicze, komentarze

### 9.1 Graf cytowań

Graf orzeczenie–orzeczenie jest potrzebny do budowy linii (rozdz. 9.2) i do porządku wyników (orzeczenie częściej cytowane wyżej).

| Element | Ustalenie |
|---|---|
| Wejście | `naprawa/graf-cytowan-v3/krawedzie-v3-rozstrzygniecia.jsonl.zst` — 80 640 krawędzi użytecznych, precyzja zmierzona ~78 %; `powiazania/orzeczenie_cytuje.*` — 6 400 764 cytowań surowych, z czego 676 390 bez celu |
| Tabela `orzecznictwo.cytowanie` | `cytujace_nr`, `cytowane_nr`, `pewnosc`, `zrodlo` (`graf-v3`, `surowe`), `PRIMARY KEY (cytujace_nr, cytowane_nr)`; oba klucze obce do `orzecznictwo.orzeczenie(nr)` |
| Klucz | jak w rozdz. 8.2 — stare `id` odwzorowane przez `wspolne.mapa_id_zastane` |
| Cytowania bez celu | 676 390 nie wchodzą do tabeli; liczba zapisana w metryce etapu |
| Do decyzji | 800 par identycznych i 5 965 znaczników do oceny treścią z metryki grafu — `[DO DECYZJI OPERATORA]`, do czasu decyzji wchodzą z `pewnosc = 0.5` |
| Sprawdzenie | zero sierot (wymuszone kluczami obcymi); liczba krawędzi `graf-v3` = 80 640 minus odrzuty z powodem |
| Czas | 5 minut |

### 9.2 Linie orzecznicze źródłowe i budowane

| Rodzaj | Źródło | Reguła |
|---|---|---|
| źródłowa | `pismiennictwo/linie.0001.jsonl.zst` (1 115) + `linia_orzeczenia.0001.jsonl.zst` (9 723 par `linia_id`, `sygnatura`, `lex_nr`) + teksty `zrodla/linie-orzecznicze/*.md` (1 116) | tabela `pismiennictwo.linia` z pełną treścią; tabela `pismiennictwo.linia_orzeczenie` po odwzorowaniu `lex_nr` i `sygnatura` na `orzeczenie_nr`; para bez odwzorowania → kolejka `linia-orzeczenie-bez-dopasowania` |
| budowana | graf z rozdz. 9.1 i przepis główny z rozdz. 8 | dla każdej jednostki z co najmniej 3 orzeczeniami o tym przepisie głównym, połączonymi cytowaniami w jedną składową spójną, powstaje wiersz `pismiennictwo.linia` z `rodzaj = 'budowana'`, `jednostka_id`, orzeczeniem wiodącym (najczęściej cytowane w składowej) i orzeczeniami uporządkowanymi po dacie; próg 3 — `[DO DECYZJI OPERATORA]` |
| przypięcie do przepisu | obie | `pismiennictwo.linia.jednostka_id` — dla źródłowej wyznaczany jako przepis główny orzeczenia wiodącego, gdy 60 % orzeczeń linii ma ten sam przepis główny; inaczej kolejka `linia-bez-przepisu` |

Linia budowana jest wynikiem zapytania zapisanym w tabeli, nie tekstem generowanym: niesie wyłącznie numery DanacoLex orzeczeń, daty i krawędzie. Opis słowny linii budowanej nie powstaje w tej budowie.

| Element | Ustalenie |
|---|---|
| Sprawdzenie | każda linia źródłowa ma co najmniej jedno orzeczenie odwzorowane albo wpis w kolejce; liczba linii budowanych zapisana w metryce; dla art. 415 k.c. istnieje co najmniej jedna linia budowana |
| Czas | 20 minut |

### 9.3 Komentarze przypięte do przepisu

| Element | Ustalenie |
|---|---|
| Wejście | `pismiennictwo/komentarze.0001.jsonl.zst` — 3 378 pozycji z polami `kodeks`, `numer_artykulu`, `tytul_artykulu`, `autor`, `publikacja`, `rok_wydania`, `stan_prawny`, `kompletnosc`, `tresc`, `licencja`; pliki źródłowe `zrodla/komentarze/` (4 619 + 22 z rozdz. 2.3) |
| Tabela `pismiennictwo.komentarz` | `jednostka_id REFERENCES akty.jednostka(id)`, `publikacja_id`, `tresc` pełna, `stan_prawny`, `licencja` |
| Odwzorowanie | `kodeks` → `akty.akt_oznaczenie` (rodzaj skrót), `numer_artykulu` → `numer_kanon`; brak → kolejka `komentarz-bez-przepisu` |
| Nowe 22 pliki | wczytane po podziale na artykuły tym samym skryptem, który wytworzył plik kanoniczny (`weryfikacja/` — skrypt piśmiennictwa); plik kanoniczny odtworzony, manifest zaktualizowany |
| Sprawdzenie | `COUNT(*)` = 3 378 + nowe minus kolejka; dla art. 415 k.c. zapytanie zwraca komentarze z co najmniej dwóch publikacji |
| Czas | 10 minut |

---

## 10. Pełna indeksacja DanacoLex

### 10.1 Postać numeru i zakresy

| Rodzaj bytu | Skąd numer | Zakres |
|---|---|---|
| orzeczenie | `danaco_id` z wykazu v4, bez zmian | 100 001 – 170 020 553 (baza zastana) i numery scalenia od 170 020 554 |
| akt | `wspolne.danacolex_nr_seq` | od 170 512 181 wzwyż |
| jednostka redakcyjna | jak wyżej | jak wyżej |
| teza, autoteza | jak wyżej | jak wyżej |
| linia orzecznicza | jak wyżej | jak wyżej |
| komentarz | jak wyżej | jak wyżej |

Numer jest jeden dla całej bazy: po numerze nie da się odczytać rodzaju bytu, rodzaj daje `wspolne.indeks`. Postać zewnętrzna jest zawsze dziesięciocyfrowa: `[DanacoLex nr 0000922791]`, `[DanacoLex nr 0170512181]`.

### 10.2 Nadanie numerów i adresów trwałych

| Krok | Ustalenie |
|---|---|
| Orzeczenia | `INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly) SELECT nr, 'orzeczenie', 'orzecznictwo', 'orzeczenie', nr, '/orzeczenia/' || nr FROM orzecznictwo.orzeczenie` |
| Akty | numer z sekwencji, adres `/akty/DU/1964/93` z `eli` |
| Jednostki | numer z sekwencji, adres `/akty/DU/1964/93/art-415` z `eli` i `numer_kanon` |
| Tezy i autotezy | numer z sekwencji, adres `/tezy/<nr>` |
| Linie | numer z sekwencji, adres `/linie/<nr>` |
| Komentarze | numer z sekwencji, adres `/komentarze/<nr>` |
| Kolumna zwrotna | każda z sześciu tabel dostaje kolumnę `nr bigint NOT NULL UNIQUE REFERENCES wspolne.indeks(nr)`; dla orzeczeń jest to klucz główny |
| Kolejność nadawania | akty według `eli`, jednostki według `(eli, pozycja w akcie)`, tezy według `orzeczenie_nr`, linie według `id` źródłowego, komentarze według `(jednostka_id, publikacja)` — kolejność powtarzalna, więc ponowna budowa od zera nadaje te same numery |
| Sprawdzenie | patrz rozdz. 10.3 |
| Czas | 15 minut |

### 10.3 Sprawdzenie etapu

| Warunek | Sposób sprawdzenia |
|---|---|
| Każde orzeczenie ma numer | `SELECT count(*) FROM orzecznictwo.orzeczenie o LEFT JOIN wspolne.indeks i ON i.nr = o.nr WHERE i.nr IS NULL` = 0 |
| Każdy byt pozostałych pięciu rodzajów ma numer | to samo zapytanie dla `akty.akt`, `akty.jednostka`, `pismiennictwo.teza`, `pismiennictwo.autoteza`, `pismiennictwo.linia`, `pismiennictwo.komentarz` — każde = 0 |
| Numer jest jednoznaczny | klucz główny `wspolne.indeks` |
| Adres trwały jest jednoznaczny | `UNIQUE (adres_trwaly)` |
| Postać zewnętrzna | `SELECT etykieta FROM wspolne.indeks WHERE nr = 922791` = `[DanacoLex nr 0000922791]` |
| Rozwiązanie w obie strony | dla 1 000 losowych numerów: `wspolne.indeks` → tabela → wiersz istnieje; wiersz → `nr` → ten sam numer |
| Powtarzalność | druga budowa na tych samych źródłach daje identyczny zrzut `wspolne.indeks` (porównanie sum SHA-256 plików `COPY TO`) |

---

## 11. Indeksy dosłowne i pełnotekstowe

Indeksy powstają po wczytaniu wszystkich schematów i po nadaniu numerów, nigdy wcześniej — budowa indeksu na pustej tabeli i dopisywanie do niego jest wielokrotnie wolniejsze od budowy na tabeli pełnej.

| Tor | Tabela i kolumny | Konstrukcja | Zmierzony koszt zapytania |
|---|---|---|---|
| dosłowny — numer | `wspolne.indeks(nr)` | klucz główny btree | poniżej 1 ms |
| dosłowny — przepis | `akty.jednostka(akt_id, numer_kanon)`, `akty.akt_oznaczenie(oznaczenie, rodzaj)` | `UNIQUE` btree | 0,548 ms (pomiar) |
| dosłowny — sygnatura | `orzecznictwo.orzeczenie(sygnatura_norm, data_orzeczenia)` | btree | poniżej 1 ms |
| dosłowny — ELI | `akty.akt(eli)` | `UNIQUE` btree | poniżej 1 ms |
| przepis główny → orzeczenia | `orzecznictwo.orzeczenie(przepis_glowny_id, data_orzeczenia DESC)` | btree | rząd 10 ms dla „komplet orzecznictwa do art. 415 k.c.” |
| repozytorium — liście | `orzecznictwo.orzeczenie(sad_id, data_orzeczenia DESC, sygnatura)`, `(wydzial_id, data_orzeczenia DESC, sygnatura)`, `(galaz, organ, data_orzeczenia DESC)`, `(stan_tezy, sad_id, data_orzeczenia DESC)` | btree | pojedyncze ms na stronę |
| pełnotekstowy — orzeczenia | `orzecznictwo.orzeczenie` kolumna `tsv tsvector GENERATED ALWAYS AS (to_tsvector('polski', tresc)) STORED` | GIN | budowa: 781 tys. znaków na sekundę na połączenie, 16 zakresów równolegle → rząd 60 minut |
| pełnotekstowy — brzmienia | `akty.brzmienie(tsv)` | GIN | rząd 5 minut |
| pełnotekstowy — tezy, komentarze, linie | kolumny `tsv` | GIN | rząd 5 minut |
| podobieństwo trigramowe | `akty.akt(tytul)`, `wspolne.sad(nazwa)` | GIN `gin_trgm_ops` | rząd 1 ms |

| Element | Ustalenie |
|---|---|
| Kolejność | najpierw btree (minuty), potem GIN orzeczeń w 16 zakresach po `nr`, na końcu pozostałe GIN |
| `maintenance_work_mem` | 4 GiB na czas etapu |
| Sprawdzenie | `EXPLAIN ANALYZE` trzech zapytań wzorcowych (numer, art. 415 k.c., sygnatura III CZP 34/20) pokazuje użycie indeksu i czas poniżej 5 ms; zapytanie pełnotekstowe „odpowiedzialność za zwierzęta” zwraca wyniki w czasie poniżej 200 ms |
| Czas | rząd 75 minut |

---

## 12. Wektory z etykiety przepisu

Wymóg Operatora: wektor zaczyna się od numeru artykułu i nazwy aktu; poza nimi najwyżej 150 znaków; rozwijanie etykiety nie jest potrzebne. Skutek konstrukcyjny: wektor rozstrzyga przepis, a orzeczenia, linia i komentarze dochodzą po przepisie głównym złączeniem. Jeden punkt w Qdrant przypada na jednostkę redakcyjną, nie na orzeczenie.

### 12.1 Reguła etykiety

```
etykieta = człon 1 · człon 2 · człon 3

człon 1  numer jednostki      `art. 415`  ·  `art. 415 § 1`  ·  `§ 12 ust. 2`
człon 2  nazwa aktu           nazwa potoczna z akty.akt.nazwa_potoczna,
                              a gdy pusta — tytuł aktu bez formuły „Ustawa z dnia … r.”
człon 3  rozwinięcie ≤ 150 zn. tytuł jednostki z akty.jednostka.tytul,
                              a gdy pusty — początek brzmienia bieżącego ucięty
                              na granicy wyrazu przed 150. znakiem
```

Przykład etykiety dla art. 415 Kodeksu cywilnego:

```
art. 415 · Kodeks cywilny · Kto z winy swej wyrządził drugiemu szkodę, obowiązany jest do jej naprawienia.
```

| Reguła | Ustalenie |
|---|---|
| Człon 3 pochodzi wyłącznie z bazy | tytuł jednostki albo brzmienie; żadne zdanie nie jest generowane modelem |
| Długość członu 3 | najwyżej 150 znaków, licząc znaki, nie żetony; ucięcie na granicy wyrazu |
| Człon 2 potoczny albo dosłowny | potoczny gdy istnieje w tabeli oznaczeń z `rodzaj = 'skrot-potoczny'` rozwinięty do nazwy; dosłowny tytuł w pozostałych przypadkach |
| Jednostka bez brzmienia | nie dostaje punktu; osiągalna torem dosłownym |
| Zapis | kolumna `akty.jednostka.etykieta_wektora text` wypełniona zapytaniem SQL, zanim cokolwiek zostanie policzone |
| Rozbieżność z rejestrem decyzji | wpis 28 rejestru mówi o 100 znakach rozwinięcia tytułu aktu; wymóg Operatora z 15.09.2026 ustala 150 znaków poza numerem i nazwą aktu — `[DO DECYZJI OPERATORA]` wpis 34 rejestru zastępujący wpis 28 |

### 12.2 Liczenie i zasilenie Qdrant

| Element | Ustalenie |
|---|---|
| Punkty | jednostki z brzmieniem bieżącym: do 982 284; identyfikator punktu = numer DanacoLex jednostki |
| Model | BGE-M3, wektor gęsty 1 024 wymiary i wektor rzadki, z etykiety w całości |
| Ładunek punktu | `nr`, `akt_nr`, `eli`, `numer_kanon`, `galaz`, `dziedzina`, `orzeczen` (liczba orzeczeń z tym przepisem głównym), `z_teza`, `z_autoteza`, `linii`, `komentarzy` |
| Liczenie | pody wynajęte: 272 punkty na sekundę → rząd 60 minut; zapas na procesorze serwera przy 16 wątkach: rząd 20 godzin |
| Zasilenie | HTTP wsadami po 256 punktów: 1 596–2 828 punktów na sekundę (pomiar) → rząd 10 minut |
| Wektor zapytania | liczony na serwerze, 73,7 ms przy 16 wątkach; przy 24 wątkach 1 728 ms — ograniczenie wątków jest wiążące |
| Miejsce | 982 284 × 1 024 B int8 w pamięci = 1,0 GiB; na dysku postać pełna rząd 6 GB |
| Czas | rząd 2 godzin z podami |

### 12.3 Sprawdzenie etapu

| Warunek | Sposób sprawdzenia |
|---|---|
| Liczba punktów | `GET /collections/lex_przepisy` zwraca `points_count` równe liczbie jednostek z etykietą |
| Trafienie adresowane | zapytanie „art. 415 kc” zwraca punkt art. 415 Kodeksu cywilnego na pozycji 1 |
| Trafienie opisowe | zbiór kontrolny 100 zapytań opisowych z rozstrzygniętym przepisem (`[DO DECYZJI OPERATORA]` — kto sporządza zbiór); pomiar zespołów A, B i weryfikatora dla etykiety w tej postaci: przepis trafiany w 0,1–1,25 % przypadków; wynik zapisany w metryce, bez deklarowania progu |
| Rozjazd z PostgreSQL | dla 1 000 losowych punktów ładunek `nr` istnieje w `wspolne.indeks` |

---

## 13. Warstwa zapytań dla agenta

Usługa nie ma interfejsu dla człowieka. Odbiorcą jest agent, który rozbiera intencję, wywołuje usługę i składa odpowiedź. Role, modele i granice agenta ustala [Rekomendacja Architekta Głównego](architektura-docelowa/REKOMENDACJA-ARCHITEKTA-GLOWNEGO.md) rozdz. 7.3; obowiązuje jej zasada, że treść prawa w odpowiedzi pochodzi wyłącznie z bazy.

### 13.1 Potok zapytania

```
agent ──► zapytanie
             │
   ┌─────────┴──────────┐  rozbiór bez modelu: numer DanacoLex? artykuł + akt? sygnatura? ELI?
   │  ROZBIÓR           │  < 1 ms
   └─────────┬──────────┘
      ┌──────┼───────────────────────┐
      ▼      ▼                       ▼
 TOR DOSŁOWNY   TOR PEŁNOTEKSTOWY   TOR WEKTOROWY
 wspolne.indeks GIN + polski        etykieta → Qdrant lex_przepisy
 akty.jednostka orzeczenia,         → jednostka
 sygnatura_norm brzmienia, tezy     74 ms + Qdrant
 0,5 ms
      │            │                       │
      │            └──────────┬────────────┘
      │                       ▼
      │            ┌────────────────────┐
      │            │  ZŁĄCZENIE RRF     │  2,2 ms (pomiar)
      │            └──────────┬─────────┘
      │  trafienie adresowane │
      └── idzie na pozycję 1 ─┴─────────► lista jednostek (przepisów) z wynikiem
                                                  │
                                                  ▼
                                   ZŁOŻENIE RAG dla każdej jednostki (rozdz. 13.2)
```

Legenda: RRF — złączenie list wyników wzajemnymi rangami; trafienie adresowane zwiera obwód, wektor nie jest liczony.

| Krok | Reguła |
|---|---|
| Rozbiór | wyrażenia regularne: `\[DanacoLex nr (\d{10})\]`, `art\. ?(\d+[a-z]?)(?: ?§ ?(\d+))?(?: ?ust\. ?(\d+))? ([^,;]+)`, sygnatura według `sygnatura_norm`, `ELI (DU|MP)/\d{4}/\d+` |
| Trafienie adresowane | numer, przepis albo sygnatura rozpoznane → wynik z toru dosłownego na pozycji 1, tor wektorowy pominięty |
| Zapytanie opisowe | tor pełnotekstowy i wektorowy równolegle, RRF z wagą 1,0 dla obu, wynik: do 10 jednostek `[DO DECYZJI OPERATORA]` — liczba |
| Budżet czasu | trafienie adresowane rząd 10 ms; opisowe rząd 90–120 ms bez złożenia; złożenie RAG dodaje rząd 20 ms na jednostkę |

### 13.2 Złożenie odpowiedzi RAG

Dla każdej jednostki z listy usługa zwraca jeden obiekt o stałym kształcie. Wszystkie pola pochodzą z bazy.

```json
{
  "przepis": {
    "nr": "[DanacoLex nr 0170512999]",
    "adres": "/akty/DU/1964/93/art-415",
    "akt": {"nr": "[DanacoLex nr 0170512181]", "eli": "DU/1964/93",
            "tytul": "Ustawa z dnia 23 kwietnia 1964 r. — Kodeks cywilny",
            "nazwa_potoczna": "Kodeks cywilny"},
    "numer_kanon": "art. 415",
    "brzmienie": "pełny tekst jednostki na dzień zapytania",
    "obowiazuje": "[1964-09-18,)",
    "brzmienia_historyczne": 0
  },
  "orzeczenia": [
    {"nr": "[DanacoLex nr 0000922791]", "sygnatura": "III CZP 34/20",
     "sad": "Sąd Najwyższy", "data": "2020-11-25", "stan_tezy": "z-teza",
     "tezy": ["treść tezy z pismiennictwo.teza"], "cytowan": 41}
  ],
  "linie": [
    {"nr": "[DanacoLex nr 0170600001]", "rodzaj": "zrodlowa", "tytul": "…",
     "orzeczen": 12, "orzeczenie_wiodace": "[DanacoLex nr 0000922791]"}
  ],
  "komentarze": [
    {"nr": "[DanacoLex nr 0170700001]", "publikacja": "…", "autor": "…",
     "stan_prawny": "2025-01-01", "tresc": "pełna treść komentarza do jednostki"}
  ],
  "kolejka": {"orzeczen_bez_przepisu_glownego_w_akcie": 0}
}
```

| Element | Reguła |
|---|---|
| Porządek orzeczeń | stan tezy (`z-teza`, `z-autoteza`, `bez-tezy`), potem ranga organu (TK, SN, NSA, TSUE, SA, WSA, SO, SR, KIO, inny, powszechny), potem liczba cytowań malejąco, potem data malejąco |
| Liczba orzeczeń w odpowiedzi | pierwsza strona 20, stronicowanie po `nr`; łączna liczba zawsze podana |
| Brzmienie na dzień | parametr `stan_na` (data); brak parametru = brzmienie bieżące; brzmienia historyczne dostępne osobnym wywołaniem |
| Akt w pełnym brzmieniu | osobne wywołanie zwracające `akty.akt_tekst.tekst` w całości; usługa nigdy nie skraca tekstu aktu |
| Komentarze | wszystkie przypięte do jednostki, w pełnej treści, porządek: stan prawny malejąco |

### 13.3 Punkty usługi

| Punkt | Wejście | Wyjście |
|---|---|---|
| `POST /zapytanie` | `{"tekst": "…", "stan_na": "RRRR-MM-DD", "limit": 10}` | lista obiektów z rozdz. 13.2 z wynikiem RRF |
| `GET /danacolex/{nr}` | numer dziesięciocyfrowy | byt dowolnego rodzaju rozwiązany przez `wspolne.indeks`, w pełnej treści |
| `GET /akty/{eli}` | adres ELI | akt z pełnym tekstem, wersjami i jednostkami |
| `GET /akty/{eli}/{jednostka}` | adres trwały | obiekt z rozdz. 13.2 |
| `GET /akty/{eli}/{jednostka}/brzmienia` | adres trwały | wszystkie brzmienia z zakresami dat |
| `GET /orzeczenia/{nr}` | numer | orzeczenie z treścią, tezami, przepisem głównym, cytowaniami |
| `GET /orzeczenia/{nr}/linia` | numer | linie, do których należy orzeczenie |
| `GET /repozytorium/{drzewo}/{sciezka}` | rozdz. 14 | dzieci węzła z licznikami albo liście stronicowane |
| `GET /stan` | — | liczby z `wspolne.dziennik_biegow` ostatniego biegu; nigdy nie liczy na żywo |

Usługa działa z rolą `lex_odczyt`, nasłuchuje na `127.0.0.1`, kod w `api/zapytania.py`; próg czasu odpowiedzi z projektu: 10 ms adresowane, 120 ms opisowe, mierzony `pg_stat_statements` i dziennikiem usługi.

---

## 14. Repozytorium przeglądalne

Rozstrzygnięcie z [Projektu architektury bazy](PROJEKT-ARCHITEKTURY-BAZY.md) rozdz. 8 obowiązuje: drzewo jest widokiem, adres trwały jest tożsamością; węzły gałęziowe leżą w `repozytorium.wezel` (rząd 120 tysięcy), liście powstają zapytaniem po indeksie; liczniki są policzone raz po biegu, nie przy odsłonie. Skrypt `repozytorium/drzewo_orzeczen.py` budujący pliki JSON jest zastępowany budową węzłów w bazie.

### 14.1 Drzewo aktów

```
dziedzina prawa ─► akty normatywne (rodzaj) ─► akt ─► wersja (od–do) ─► jednostka
   10 gałęzi         ustawa · rozporządzenie   155 039    rząd 50 000    982 284
   ~60 dziedzin      kodeks · dekret · umowa
                     międzynarodowa · obwieszczenie
```

| Poziom | Źródło etykiety | Adres trwały liścia |
|---|---|---|
| gałąź i dziedzina | `wspolne.galaz`, `wspolne.dziedzina` — słownik z rozdz. 4.3 | — |
| rodzaj aktu | `akty.akt.rodzaj` | — |
| akt | tytuł i nazwa potoczna, `[DanacoLex nr …]` | `/akty/DU/1964/93` |
| wersja | zakres dat z `akty.brzmienie` zagregowany na akt | `/akty/DU/1964/93?stan_na=RRRR-MM-DD` |
| jednostka | `numer_kanon` i tytuł, `[DanacoLex nr …]` | `/akty/DU/1964/93/art-415` |

Akt bez tekstu jest w drzewie z etykietą powodu braku (`tylko skan`, `brak w ELI`, `OCR nieużyteczny`), żeby przeglądający widział, że akt istnieje, a nie że go pominięto. Akt bez gałęzi jest w węźle „bez przypisanej gałęzi” z licznikiem.

### 14.2 Drzewo orzecznictwa

```
rodzaj organu ─► apelacja ─► okręg ─► sąd ─► wydział ─► rocznik ─► orzeczenie
 TK · SN · NSA      11          47     396     2 191      ~35       ≈ 2 871 308
 WSA · SA · SO
 SR · KIO · TSUE
 ETPCz · inny
```

| Poziom | Źródło | Uwaga |
|---|---|---|
| rodzaj organu | `orzecznictwo.orzeczenie.organ` | dwanaście wartości |
| apelacja, okręg, sąd, wydział | `wspolne.sad`, `wspolne.wydzial` z `drzewo-sadow.json` | orzeczenie z `sad_id IS NULL` w węźle „sąd nieustalony” pod rodzajem organu |
| rocznik | rok z `data_orzeczenia`; `data_pewna = false` w węźle „data niepewna” | — |
| orzeczenie | liść: sygnatura, data, `[DanacoLex nr …]`, stan tezy | `/orzeczenia/<nr>` |

### 14.3 Przekrój stanu tez i liczniki

Wymóg Operatora: orzeczenia posegregowane na bez tezy, z tezą i z autotezą. Przekrój jest dostępny na każdym węźle drzewa orzecznictwa i na każdej jednostce drzewa aktów.

```sql
ALTER TABLE repozytorium.wezel
  ADD COLUMN pozycji_z_teza     bigint NOT NULL DEFAULT 0,
  ADD COLUMN pozycji_z_autoteza bigint NOT NULL DEFAULT 0,
  ADD COLUMN pozycji_bez_tezy   bigint NOT NULL DEFAULT 0;
```

| Element | Ustalenie |
|---|---|
| Parametr liścia | `?stan_tezy=z-teza` · `z-autoteza` · `bez-tezy`; brak parametru = wszystkie |
| Indeks | `(stan_tezy, sad_id, data_orzeczenia DESC)` z rozdz. 11 |
| Liczniki | jedno zapytanie po biegu wypełnia cztery kolumny każdego węzła; czas rząd 5 minut dla 120 tysięcy węzłów |
| Przekrój na jednostce | dla jednostki drzewa aktów: liczba orzeczeń z tym przepisem głównym w trzech stanach, z ładunku Qdrant i z tabeli `akty.jednostka` (kolumny `orzeczen_z_teza`, `orzeczen_z_autoteza`, `orzeczen_bez_tezy`) |
| Sprawdzenie | suma trzech liczników węzła korzenia = liczba orzeczeń; suma liczników dzieci = licznik rodzica dla 100 losowych węzłów |
| Czas | 30 minut budowy węzłów i liczników |

---

## 15. Walidacja, publikacja, kopia

| Krok | Ustalenie |
|---|---|
| Walidacja | `kontrola/walidacja_budowy.py` uruchamia wszystkie sprawdzenia etapów z rozdz. 5.4, 6.3, 8.3, 10.3, 12.3 i 14.3 oraz porównuje liczby z `MANIFEST-BAZY.json`; wynik do `wspolne.dziennik_biegow` i do `bazy/WALIDACJA-<data>.json` w repozytorium kodu |
| Warunek publikacji | wszystkie sprawdzenia `ok`; słownik gałęzi zatwierdzony; kolejka ręczna ma zero wierszy bez powodu |
| Publikacja | w jednej transakcji: `ALTER SCHEMA akty RENAME TO akty_poprzednie` (gdy istnieje), `ALTER SCHEMA akty_budowa RENAME TO akty`; tak samo dla pozostałych schematów; usługa zapytań widzi nowe schematy przy następnym połączeniu |
| Wycofanie | odwrotna zamiana nazw; schematy `_poprzednie` trzymane do następnej udanej publikacji |
| Kopia | `pg_basebackup` do `/danaco/bazy-danych/kopie/` po publikacji, rząd 15 minut dla 39 GB; migawka Qdrant do `/danaco/bazy-danych/qdrant-migawki/` |
| Sprawdzenie kopii | odtworzenie do katalogu tymczasowego i `SELECT count(*)` z trzech tabel zgodne z produkcją |
| Metryka końcowa | `bazy/METRYKA-BUDOWY-<data>.json`: liczby wszystkich tabel, rozkład źródeł przepisu głównego, rozkład stanu tez, liczba punktów Qdrant, czasy etapów |
| Czas | 1 godzina |

Bieg tygodniowy aktualizacji powtarza rozdz. 2–15 na przyrostach; jego konstrukcję (wykrycie zmiany, wersja bez psucia starej, przeliczenie tylko zmienionego, wycofanie) ustala [Projekt architektury bazy](PROJEKT-ARCHITEKTURY-BAZY.md) rozdz. 7.

---

## 16. Budżet czasu i miejsca

Czas liczony z pomiarów projektu architektury; kolumna „praca ciągła” to czas maszyny, kolumna „decyzje” to praca Operatora poza maszyną.

| Rozdział | Etap | Praca ciągła | Decyzje i ocena ręczna |
|---|---|---:|---:|
| 2 | przygotowanie źródeł | 1 h | los plików RTF |
| 3 | środowisko | 3 h | — |
| 4 | schematy i słowniki | 1 h | słownik gałęzi |
| 5 | akty i przepisy | 2,5 h | — |
| 6 | orzeczenia | 1 h | — |
| 7 | tezy i autotezy | 0,5 h | fragmenty uzasadnienia |
| 8 | przepis główny | 1,5 h | 3 h oceny 300 pozycji |
| 9 | graf, linie, komentarze | 1 h | próg linii, 800 par grafu |
| 10 | indeksacja DanacoLex | 0,5 h | — |
| 11 | indeksy | 1,5 h | — |
| 12 | wektory | 2 h z podami | zbiór 100 zapytań |
| 13 | warstwa zapytań | 8 h kodu | liczba wyników |
| 14 | repozytorium | 6 h kodu + 0,5 h biegu | — |
| 15 | walidacja i publikacja | 1 h | — |
| **razem** | | **rząd 31 h**, z czego 14 h kodu usług | rząd 1 dnia roboczego Operatora |

| Zasób | Wartość | Zapas |
|---|---:|---|
| PostgreSQL po budowie | rząd 37 GB — 39 GB z projektu pomniejszone o 1,3 GB powołań pomocniczych, które nie wchodzą | — |
| indeks GIN treści | 7,6 GB (w powyższym) | — |
| Qdrant | rząd 6 GB na dysku, 1,0 GiB int8 w pamięci | projekt zakładał 70 GB dla dwóch warstw; warstwa treści nie powstaje w tej budowie |
| kopia podstawowa | 39 GB na pokolenie, 2 pokolenia | 78 GB |
| dziennik zapisu | 14 dni | rząd 10 GB |
| **razem** | **rząd 135 GB** | 416 GB wolnych → 281 GB zapasu |
| pamięć | 12 GiB bufory + 4 GiB budowa indeksów + 2,5 GiB model + 1 GiB Qdrant | 42 GiB na bufor systemu z 62 GiB |

---

## 17. Decyzje Operatora

Wykaz punktów, których plan nie przesądza. Do rozstrzygnięcia każdy dostaje wartość roboczą podaną w kolumnie „do czasu decyzji”, żeby budowa mogła biec.

| Rozdział | Pytanie | Do czasu decyzji |
|---|---|---|
| 2.3 | 371 plików RTF aktów i 223 pliki przepisów roboczych z `bazy/pismiennictwo/` — materiał źródłowy czy do usunięcia? | przeniesione do `zrodla/wyciag/naprawa/przyjete-bez-decyzji/`, nie wchodzą do bazy |
| 4.3 | zatwierdzenie słownika dziesięciu gałęzi prawa z `taksonomia-galezi-v2.json` | wczytany z flagą niezatwierdzony; publikacja zablokowana |
| 7.2 | fragmenty uzasadnienia (747 362): pokazywać jako czwarty rodzaj czy ukryć do przeglądu? | ukryte w wynikach agenta, widoczne w repozytorium przy orzeczeniu jako „fragment uzasadnienia” |
| 8.2 | próg trafności przepisu głównego na zbiorze 300 pozycji | 90 % |
| 9.1 | 800 par identycznych i 5 965 znaczników grafu | wchodzą z pewnością 0,5 |
| 9.2 | próg liczby orzeczeń dla linii budowanej | 3 |
| 12.1 | wpis 34 rejestru decyzji: rozwinięcie etykiety do 150 znaków poza numerem i nazwą aktu, zastępujący wpis 28 | plan stosuje 150 znaków |
| 12.3 | kto sporządza zbiór kontrolny 100 zapytań opisowych z rozstrzygniętym przepisem | zbiór nie powstaje, metryka bez pomiaru opisowego |
| 13.1 | liczba jednostek zwracanych dla zapytania opisowego | 10 |

---

## 18. Kryteria odbioru

Baza jest odebrana, gdy każdy warunek poniżej daje wynik zgodny z kolumną „oczekiwane”, a wynik jest zapisany w `bazy/WALIDACJA-<data>.json`.

| Warunek | Sposób sprawdzenia | Oczekiwane |
|---|---|---|
| Każde orzeczenie ma numer DanacoLex | zapytanie z rozdz. 10.3 | 0 braków |
| Każdy akt, jednostka, teza, autoteza, linia i komentarz ma numer DanacoLex | zapytanie z rozdz. 10.3 dla sześciu tabel | 0 braków |
| Postać numeru | `SELECT etykieta FROM wspolne.indeks WHERE nr = 922791` | `[DanacoLex nr 0000922791]` |
| Numer rozwiązuje się do bytu w obie strony | 1 000 losowych numerów | 1 000 trafień |
| Akt w pełnym brzmieniu | 200 losowych aktów z tekstem: długość w bazie równa długości pliku źródłowego | 200 równości |
| Akt bez tekstu ma powód | zapytanie z rozdz. 5.4 | 0 aktów bez powodu |
| Brzmienia nie nachodzą | `EXCLUDE USING gist` na `akty.brzmienie` | ograniczenie istnieje i jest ważne (`convalidated`) |
| Liczby zgodne z manifestem | `buduj_baze.py --policz` i `walidacja_budowy.py` | sześć składowych `zgodne: true` |
| Orzeczenia z nowego materiału obecne | `SELECT count(*) WHERE zrodlo_pozycji = 'kio-uzp'` | co najmniej 25 560 minus duplikaty |
| Przepis główny | zapytanie z rozdz. 8.3 | 0 orzeczeń bez przepisu i bez powodu |
| Jedyne powiązanie | brak tabeli powołań pomocniczych w schematach opublikowanych | `orzecznictwo.powolanie_robocze` nie istnieje |
| Graf bez sierot | klucze obce `orzecznictwo.cytowanie` | ważne |
| Linie przypięte | każda linia ma `jednostka_id` albo wpis w kolejce | 0 linii bez jednego i drugiego |
| Komentarze przypięte | każdy komentarz ma `jednostka_id` albo wpis w kolejce | 0 bez jednego i drugiego |
| Stan tezy | `SELECT stan_tezy, count(*) GROUP BY 1` | trzy wartości, suma równa liczbie orzeczeń |
| Punkty Qdrant | `points_count` | równe liczbie jednostek z etykietą |
| Trafienie adresowane | `POST /zapytanie` z „art. 415 kc” | pozycja 1 = art. 415 Kodeksu cywilnego, czas poniżej 10 ms |
| Złożenie RAG | `GET /akty/DU/1964/93/art-415` | brzmienie pełne, orzeczenia uporządkowane według rozdz. 13.2, co najmniej jedna linia, komentarze z co najmniej dwóch publikacji |
| Repozytorium | suma liczników trzech stanów w korzeniu drzewa orzecznictwa | równa liczbie orzeczeń |
| Repozytorium — spójność | 100 losowych węzłów: suma liczników dzieci = licznik rodzica | 100 równości |
| Odsłona węzła | `GET /repozytorium/orzecznictwo/SN` | poniżej 5 ms, liczby z kolumn, nie liczone na żywo |
| Kolejka ręczna | `SELECT count(*) WHERE powod = ''` | 0 |
| Kopia odtwarzalna | odtworzenie do katalogu tymczasowego | liczby trzech tabel zgodne |
| Powtarzalność | druga budowa na tych samych źródłach | identyczny zrzut `wspolne.indeks` |

---

*Koniec dokumentu. Plan budowy i pełnej indeksacji bazy — Specyfikacja docelowa, wersja 1.0, 2026-09-15.*

---
*Danaco LEX — Baza wiedzy prawnej z agentem AI · v1.0 · status Plan do wykonania*
*© 2026 Danaco Holding Group Sp. z o.o. Wszelkie prawa zastrzeżone — Dariusz Naharnowicz.*
*Warunki korzystania: [Licencja produktu](../LICENSE). Kontakt: support@danaco-group.pl*

Danaco Core CRS v1.1.0 / © Danaco Holding Group

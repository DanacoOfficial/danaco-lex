---
name: PROJEKT-ARCHITEKTURY-BAZY
description: Architektura nowej bazy Danaco LEX — silnik, podział, model danych, warstwa wyszukiwania, etykiety, aktualizacja, kopie
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: projekt do wykonania
---

# Projekt architektury bazy Danaco LEX

Dokument rozstrzyga osiem rzeczy wymienionych w zleceniu: silnik przechowywania, podział
na bazy składowe, model danych, warstwę wyszukiwania, warstwę etykiet, bieg aktualizacji,
repozytorium przeglądalne oraz kopie i odtwarzanie. Każde rozstrzygnięcie stoi na
pomiarze wykonanym na tym sprzęcie i na tym materiale, nie na ocenie ogólnej. Pomiary
wykonane na potrzeby tego dokumentu zebrane są w rozdziale 1.1; przy każdej tezie
w korpusie stoi liczba albo odsyłacz do pomiaru, który ją niesie.

Kolejność wykonania krok po kroku, regułę przepisu głównego, regułę etykiety wektora i pełną indeksację numerem DanacoLex ustala dokument wykonawczy [Plan budowy i pełnej indeksacji bazy](PLAN-BUDOWY-I-INDEKSACJI.md).

---

## Spis treści

- [1. Podstawa pomiarowa](#1-podstawa-pomiarowa)
- [2. Silnik przechowywania](#2-silnik-przechowywania)
- [3. Podział na bazy składowe](#3-podział-na-bazy-składowe)
- [4. Model danych](#4-model-danych)
- [5. Warstwa wyszukiwania](#5-warstwa-wyszukiwania)
- [6. Warstwa etykiet](#6-warstwa-etykiet)
- [7. Aktualizacja](#7-aktualizacja)
- [8. Repozytorium przeglądalne](#8-repozytorium-przeglądalne)
- [9. Kopie i odtwarzanie](#9-kopie-i-odtwarzanie)
- [10. Budżet miejsca i czasu](#10-budżet-miejsca-i-czasu)
- [11. Gdzie ten projekt może zawieść](#11-gdzie-ten-projekt-może-zawieść)
- [12. Kolejność wykonania](#12-kolejność-wykonania)
- [13. Co pozostaje do rozstrzygnięcia przez Operatora](#13-co-pozostaje-do-rozstrzygnięcia-przez-operatora)

---

## 1. Podstawa pomiarowa

### 1.1 Pomiary wykonane na potrzeby tego projektu

Wszystkie poniższe liczby zmierzono 14.09.2026 na `danaco-server`, na materiale
z `zrodla/wyciag/`. Kontener PostgreSQL uruchomiono na czas pomiaru na pętli zwrotnej,
z katalogiem danych na partycji danych, i usunięto po zakończeniu.

| Pomiar | Wynik |
|---|---|
| Przepustowość partycji danych | zapis **1,7 GB/s**, odczyt **3,8 GB/s** (`dd`, 2 GiB, `O_DIRECT`) |
| Wczytanie 17 413 384 powiązań do PostgreSQL | `COPY` **4,29 s** |
| Budowa dwóch indeksów na powiązaniach | **11,27 s** |
| Powiązania w PostgreSQL — miejsce | tabela **1 031 MB**, indeksy **289 MB**, razem **1 320 MB** |
| Powiązania w Parquet (DuckDB, zstd) | **48,8 MB** |
| Wczytanie 17,4 mln powiązań z JSONL.zst przez DuckDB | **0,80 s** |
| Zapytanie „ile orzeczeń powołuje art. 415 KC” | PostgreSQL **13,1 ms** · DuckDB **18 ms** |
| Zapytanie „przepisy powołane w orzeczeniu” (klucz główny) | **0,548 ms** |
| `COPY` 641 499 orzeczeń z pełną treścią (7,59 mld znaków, 8,05 GB CSV) | **104,0 s** |
| Te same orzeczenia jako tabela PostgreSQL | **4 041 MB** (kompresja TOAST 1,9×) |
| Ograniczenie wykluczające nakładanie się wersji | **działa** — wstawienie zakresu nachodzącego odrzucone przez bazę |
| Zapytanie „jak brzmiał przepis 14 marca 2019” | rozstrzygnięte operatorem `daterange @>`, indeks GiST |
| Złączenie masowe przez granicę bazy (`postgres_fdw`) | **7 665 ms** wobec **4 702 ms** miejscowo (+63 %) |
| Klucz obcy na tabelę po drugiej stronie granicy bazy | **niemożliwy** — `referenced relation is not a table` |
| Wyszukanie po sygnaturze `III CZP 34/20` | **0,066 ms** wykonania, 0,806 ms całości |
| Qdrant, 1 mln punktów — gęsty, pierwsze 100 | **2,0 ms** (p95 2,3 ms) |
| Qdrant, 1 mln punktów — hybryda RRF gęsty i rzadki | **2,2 ms** (p95 2,4 ms) |
| Qdrant — zasilenie przez HTTP, wsad 500 punktów | **1 501 punktu/s**; indeksowanie domknięte 70 s po zasileniu |
| Qdrant — miejsce po optymalizacji segmentów | **5,8 GB na 1 mln punktów** |
| BGE-M3 — wektor zapytania, 16 wątków | **73,7 ms** (p90 90,2 ms) |
| BGE-M3 — wektor zapytania, 24 wątki | **1 728,0 ms** — dwudziestotrzykrotnie gorzej |
| BGE-M3 na procesorze — etykieta 200 znaków | **26,3–36,9 tekstu/s** |
| BGE-M3 na procesorze — fragment 1 800 znaków | **3,0 tekstu/s** |
| `bge-reranker-v2-m3` — kandydat 1 800 znaków | **1 313 ms/kandydat** |
| `bge-reranker-v2-m3` — kandydat 200 znaków | **106–186 ms/kandydat** |
| Sprowadzanie do tematu słownikiem Hunspell | **781 tys. znaków/s** w jednym połączeniu (40 000 orzeczeń, 0,48 mld znaków, 614,5 s) |
| Indeks GIN nad `tsvector` — objętość | **0,1684 B na znak treści** (77 MB na 0,48 mld znaków) |
| Zapytanie pełnotekstowe po indeksie GIN | **0,06–0,20 ms** wykonania |
| Wada słownika: „czyn dozwolony” wobec zapytania „czyn niedozwolony” | **trafia** przed naprawą, **nie trafia** po |
| Orzeczenia — długość treści | mediana **8 904** znaki, średnia **14 266**, p90 **33 293**, razem **45,3 mld** znaków |
| Jednostki redakcyjne — długość treści | mediana **575** znaków, średnia **1 199**, razem **1,18 mld** znaków |
| Jednostki redakcyjne z tytułem | **121 035 z 982 284 (12,3 %)**, tytuł w 100 % krótszy niż 200 znaków |
| Oznaczenia aktu w powiązaniach | **1 974 różne**, w czterech niezgodnych postaciach |
| Powiązania wymagające rozstrzygnięcia tożsamości | **904 292 (5,2 %)** |
| Różnych jednostek redakcyjnych powołanych w orzecznictwie | **46 776 z 982 284 (4,8 %)** |
| Orzeczenia z tytułem tematycznym | **4 645 (0,1 %)**; z tytułem będącym metryką portalu **1 944 733 (61,1 %)** |
| Orzeczenia z tezą | **950 369 (29,9 %)**, z czego **739 899 wyprowadzonych z treści** |
| Słownik polski Hunspell — jednoznaczność odtworzenia diakrytyki | **98,88 %** kluczy |

### 1.2 Sprzęt jako ograniczenie wiążące

```
┌──────────────────────────────────────────────────────────────────────┐
│  danaco-server — co wolno, a czego nie                               │
├───────────────────────┬──────────────────────────────────────────────┤
│  24 wątki, AVX-512    │  liczenie wektorów na procesorze JEST możliwe │
│  z bf16 i vnni        │  — ale 36,9 etykiety/s, nie tysiące           │
├───────────────────────┼──────────────────────────────────────────────┤
│  62 GiB RAM           │  mieści indeks wektorowy int8 do ~12 mln      │
│                       │  punktów obok PostgreSQL z 12 GiB bufora      │
├───────────────────────┼──────────────────────────────────────────────┤
│  709 GB wolnego       │  mieści komplet: baza 46 GB + wektory 50 GB   │
│  na partycji danych   │  + kopie 3 pokolenia + materiał źródłowy      │
├───────────────────────┼──────────────────────────────────────────────┤
│  BRAK karty graficznej│  generacja etykiet dla 3,18 mln orzeczeń      │
│                       │  NIE wykona się tutaj — pody wynajęte         │
├───────────────────────┼──────────────────────────────────────────────┤
│  publiczny adres      │  każda usługa wyłącznie na 127.0.0.1          │
│  bez zapory           │  — bez wyjątku, także na czas pomiaru         │
├───────────────────────┼──────────────────────────────────────────────┤
│  dysk systemowy 9,6 GB│  katalog danych bazy, obraz kontenera i bufor │
│  zajęty w 54 %        │  budowy idą na /danaco, nigdy na /            │
└───────────────────────┴──────────────────────────────────────────────┘
```

### 1.3 Trzy liczby, które zmieniają obraz zadania

**Pierwsza — powiązań jest dużo, ale są małe.** 17 413 384 powiązania orzeczenie–przepis
mieszczą się w **48,8 MB** Parquetu i w **1 320 MB** PostgreSQL wraz z indeksami.
Wczytanie zajmuje 4,29 s, pełny przegląd z grupowaniem 8–28 ms. Liczba 17,4 mln brzmi
groźnie i nie jest groźna — to jest tabela wąska, sześciokolumnowa, która w całości
mieści się w buforze. **Rozcinanie baz składowych z powodu rozmiaru powiązań nie ma
podstawy pomiarowej.**

**Druga — orzeczenia są krótsze, niż zakładano.** Zlecenie podaje 25–46 tys. znaków na
orzeczenie i 60–100 GB tekstu. Pomiar na 3 176 154 orzeczeniach daje **medianę 8 904
znaki** i **45,3 mld znaków razem**, czyli około 52 GB w UTF-8, a po kompresji TOAST
w PostgreSQL **24 GB**. Przedział 25–46 tys. znaków to pas między p85 a p96, nie
typowa wielkość. Konsekwencja jest praktyczna: **połowa orzeczeń mieści się w całości
w oknie 8 194 żetonów modelu BGE-M3** i nie wymaga dzielenia na fragmenty.

**Trzecia — okno modelu zmienia rachunek fragmentów.** Baza zastana miała **38 619 584
fragmenty**, bo model `e5-small` przyjmował 512 żetonów. Przy oknie 8 194 żetonów
i cięciu co 8 000 znaków ten sam korpus daje **7 459 129 fragmentów** — pięciokrotnie
mniej. To jest różnica między indeksem wektorowym, który nie mieści się w pamięci,
a takim, który się mieści.

| Okno cięcia | Fragmentów | Wektory int8 w pamięci |
|---:|---:|---:|
| 1 200 znaków (stan zastany) | 39 354 808 | 40,3 GB |
| 2 000 znaków | 24 312 516 | 24,9 GB |
| 4 000 znaków | 13 012 330 | 13,3 GB |
| **8 000 znaków (projekt)** | **7 459 129** | **7,6 GB** |
| 12 000 znaków | 5 677 031 | 5,8 GB |

---

## 2. Silnik przechowywania

### 2.1 Rozstrzygnięcie

**PostgreSQL 18**, jeden klaster, katalog danych na partycji danych, nasłuch wyłącznie
na `127.0.0.1`. Warstwa wektorowa zostaje poza nim, w **Qdrant 1.19.1**, który już
działa. **DuckDB** wchodzi jako przystawka analityczna nad wywozem Parquet, nie jako
baza podstawowa.

### 2.2 Dowód rozstrzygający — wersjonowanie wymuszane przez bazę

Zlecenie stawia wymóg: nakładanie się wersji ma być **wymuszone**, nie sprawdzane
audytem. Baza zastana pilnowała tego audytem i wynik jest znany — `wersja_do`
wypełniona przy **12 aktach z 43 004**, czyli 0,03 %.

PostgreSQL ma na to konstrukcję wprost: typ zakresu dat i ograniczenie wykluczające
oparte na indeksie GiST. Poniższy przebieg wykonano na żywym silniku:

```sql
CREATE TABLE brzmienie (
  jednostka_id bigint NOT NULL,
  obowiazuje   daterange NOT NULL,
  tekst        text NOT NULL,
  EXCLUDE USING gist (jednostka_id WITH =, obowiazuje WITH &&)
);
INSERT INTO brzmienie VALUES (1,'[1965-01-01,)','Kto z winy swej wyrządził…');  -- przyjęte
INSERT INTO brzmienie VALUES (1,'[1990-01-01,2000-01-01)','tekst kolidujący');  -- ODRZUCONE
```

Odpowiedź silnika:

```
ERROR:  conflicting key value violates exclusion constraint
DETAIL:  Key (jednostka_id, obowiazuje)=(1, [1990-01-01,2000-01-01))
         conflicts with existing key (jednostka_id, obowiazuje)=(1, [1965-01-01,)).
```

Zapytanie „jak brzmiał ten przepis 14 marca 2019 roku” sprowadza się do jednego
operatora i trafia w indeks:

```sql
SELECT tekst FROM brzmienie WHERE jednostka_id = :id AND obowiazuje @> DATE '2019-03-14';
```

Data spoza wszystkich zakresów zwraca pustkę, a nie przypadkowy wiersz — sprawdzone
zapytaniem o 1950-01-01 na przepisie obowiązującym od 1965-01-01.

**Ani SQLite, ani DuckDB nie mają typu zakresu ani ograniczenia wykluczającego.**
W obu wymóg zlecenia da się spełnić wyłącznie wyzwalaczem albo kontrolą zewnętrzną,
czyli dokładnie tym, co w bazie zastanej zawiodło. To jest argument rozstrzygający,
nie preferencyjny.

### 2.3 Dowód wydajnościowy — 17,4 mln powiązań

Pomiar wykonany na komplecie 17 413 384 powiązań z `zrodla/wyciag/powiazania/`:

| Czynność | PostgreSQL 18 | DuckDB 1.5.5 |
|---|---:|---:|
| Wczytanie kompletu | 4,29 s (tabela nietrwała) · 5,63 s (trwała) | 0,80 s |
| Budowa indeksu `(akt_skrot, numer)` | 8,00 s | — (bez indeksu) |
| Budowa indeksu `(orzeczenie_id)` | 1,99 s | — |
| Miejsce: dane | 1 031 MB | 48,8 MB (Parquet zstd) |
| Miejsce: indeksy | 289 MB | — |
| „ile orzeczeń powołuje art. 415 KC” | 13,1 ms | 18 ms |
| „przepisy powołane w orzeczeniu” | 0,548 ms | — |
| grupowanie po całości tabeli | 4 702 ms | 8 ms |

Wniosek dwustronny i uczciwy: **DuckDB jest szybszy w przeglądzie całości i dwadzieścia
jeden razy oszczędniejszy na dysku**, PostgreSQL wygrywa tam, gdzie liczy się dostęp
punktowy, zapis współbieżny i ograniczenia. Skala 17,4 mln nie jest problemem dla
żadnego z nich — komplet powiązań mieści się w buforze i nie wymusza niczego.

### 2.4 Czego PostgreSQL nie ma i co trzeba dołożyć

Obraz `postgres:18` sprawdzono. Dostępne rozszerzenia, wszystkie potrzebne:
`btree_gist`, `btree_gin`, `pg_trgm`, `unaccent`, `ltree`, `postgres_fdw`, `dblink`,
`intarray`, `pgcrypto`, `pg_stat_statements`, `bloom`, `citext`.

Brakują dwie rzeczy i obie mają rozstrzygnięcie:

| Brak | Skala | Rozstrzygnięcie |
|---|---|---|
| **Konfiguracji wyszukiwania pełnotekstowego dla polszczyzny** — `pg_ts_config` niesie trzydzieści języków, polszczyzny wśród nich nie ma | dotyczy 100 % wyszukiwania dosłownego | słownik Hunspell `pl_PL` wgrany do `tsearch_data` jako warstwa obrazu; **sprawdzone, działa** |
| **Rozszerzenia wektorowego `pgvector`** | — | niepotrzebne; wektory idą do Qdrant, który już stoi i jest sprawdzony |

Dodatkowo kontener nie ma wyjścia do sieci — sprawdzone próbą rozwiązania nazwy
i połączenia na porcie 80. Słownik musi więc zostać **zamontowany albo wbudowany
w obraz**, nie doinstalowany poleceniem pakietowym w działającym kontenerze.

### 2.5 Polszczyzna w wyszukiwaniu pełnotekstowym — pomiar

Wgrano słownik Hunspell `pl_PL` (**343 070 haseł**, plik reguł 283 kB, plik haseł
5,4 MB, przekodowany z ISO-8859-2 na UTF-8) i zbudowano konfigurację `polski`.

Przygotowanie plików słownika — odtwarzalne w czterech poleceniach, wykonywane raz,
przy budowie warstwy obrazu:

```bash
curl -sL -o pl_PL.aff https://raw.githubusercontent.com/LibreOffice/dictionaries/master/pl_PL/pl_PL.aff
curl -sL -o pl_PL.dic https://raw.githubusercontent.com/LibreOffice/dictionaries/master/pl_PL/pl_PL.dic
iconv -f ISO8859-2 -t UTF-8 pl_PL.aff | sed 's/^SET ISO8859-2/SET UTF-8/' \
  | grep -v '^PFX b ' > polski.affix          # usunięcie reguły „nie” — rozdz. 5.4
iconv -f ISO8859-2 -t UTF-8 pl_PL.dic > polski.dict
```

Pliki `polski.affix`, `polski.dict` i `polski.stop` trafiają do
`$(pg_config --sharedir)/tsearch_data/`. Lista stopu jest opracowaniem własnym —
osiemdziesiąt form gramatycznych polszczyzny, bez terminów prawniczych, bo w tym
korpusie „prawo”, „sąd” i „ustawa” niosą znaczenie i nie wolno ich odrzucać.

Budowa konfiguracji:

```sql
CREATE TEXT SEARCH DICTIONARY polski_hunspell
  (TEMPLATE = ispell, DictFile = polski, AffFile = polski, StopWords = polski);
CREATE TEXT SEARCH CONFIGURATION polski (COPY = simple);
ALTER TEXT SEARCH CONFIGURATION polski
  ALTER MAPPING FOR word, asciiword, hword, hword_part, asciihword
  WITH polski_hunspell, polski_prosty;
```

Sprowadzanie do tematu działa: „odpowiedzialności” → `odpowiedzialność`,
„wyrządzone” → `wyrządzić`, „roszczeń” → `roszczenie`. Wynik czterech prób dopasowania
przy pełnej diakrytyce w zapytaniu — **cztery trafienia na cztery**.

**Słabe miejsce zmierzone.** Zapytanie bez diakrytyki nie trafia: „przedawnienia
roszczenia majatkowego” wobec tekstu „przedawnienie roszczeń majątkowych” daje
**fałsz**, bo hasła „majatkowego” w słowniku nie ma i sprowadzenie do tematu nie
zachodzi. Ustawienie filtru `unaccent` przed słownikiem sprawy nie rozwiązuje — psuje
wyszukanie hasła po obu stronach naraz.

**Podparcie, zmierzone.** Odtworzenie diakrytyki w zapytaniu jest jednoznaczne.
Na 343 070 haseł słownika **137 773 (40,2 %)** niesie diakrytykę; po zdjęciu ogonków
powstaje **339 172** różnych kluczy, z czego wieloznacznych — mających więcej niż jedno
odtworzenie — jest **3 806, czyli 1,12 %**. Odtworzenie jest więc jednoznaczne dla
**98,88 %** słownictwa. Warstwa zapytań odtwarza diakrytykę przed zbudowaniem
zapytania pełnotekstowego, a przy kluczu wieloznacznym buduje alternatywę ze wszystkich
odtworzeń. Koszt: jedno przeszukanie tablicy w pamięci, poniżej milisekundy.

### 2.6 Dlaczego nie SQLite i nie DuckDB

| Kryterium | SQLite z podziałem | DuckDB | PostgreSQL 18 |
|---|---|---|---|
| Wymuszenie braku nakładania wersji | brak konstrukcji — wyzwalacz | brak konstrukcji | **`EXCLUDE USING gist`, sprawdzone** |
| Typ zakresu dat | brak | brak | **`daterange` z operatorem `@>`** |
| Wielu czytelników przy pisarzu | tak w trybie WAL | **jeden proces na plik** | **pełne MVCC** |
| Wielu pisarzy | **jeden na plik** | **jeden proces** | **tak** |
| Klucz obcy przez granicę bazy | brak | brak | brak — patrz rozdz. 3 |
| Wyszukiwanie pełnotekstowe po polsku | FTS5 bez sprowadzania do tematu | brak | **Hunspell, sprawdzone** |
| Hierarchia drzewiasta | ścieżka tekstowa | ścieżka tekstowa | **`ltree` z indeksem GiST** |
| Kopia gorąca z punktem w czasie | brak | brak | **`pg_basebackup` + dziennik zapisu** |
| Klasyfikacja wielokrotna z jedną wiodącą | wyzwalacz | brak | **indeks częściowy `WHERE wiodaca`** |
| Zajętość dla 17,4 mln powiązań | rząd 1 GB | **48,8 MB** | 1 320 MB |

Rozstrzyga pierwszy i ostatni wiersz naraz: **wymogów zlecenia dotyczących
wersjonowania i klasyfikacji nie da się w SQLite ani DuckDB wymusić konstrukcją bazy**,
a cena, jaką PostgreSQL każe za to zapłacić — dwadzieścia jeden razy więcej miejsca na
tabeli powiązań — wynosi w liczbach bezwzględnych **982 MB na dysku, na którym wolne
jest 709 GB**. Jest to cena nieistotna.

Jeden plik SQLite o rozmiarze 106 GiB z jednym pisarzem był ponadto bezpośrednią
przyczyną dziennika napraw liczącego **1 745 565 wpisów**: skoro nie dało się pisać
równolegle, normalizacja nazwy sądu szła wstecznie, partiami, przez dwa miesiące.
PostgreSQL usuwa tę przyczynę, bo normalizacja mieści się w transakcji wczytania.

### 2.7 DuckDB jako przystawka analityczna

DuckDB nie znika z projektu — dostaje rolę, w której jest bezkonkurencyjny.

| Zastosowanie | Czemu DuckDB | Pomiar |
|---|---|---|
| Wywóz nocny do Parquet i sprawozdania przekrojowe | 21× mniejsze pliki, grupowanie w milisekundach | 17,4 mln powiązań → 48,8 MB, grupowanie 8 ms |
| Kontrola kompletności wobec materiału źródłowego | czyta `jsonl.zst` wprost, bez wczytywania do bazy | komplet powiązań odczytany w 0,80 s |
| Przygotowanie wsadów do liczenia wektorów | wywóz kolumnowy bez obciążania bazy zapytaniami | — |

Reguła rozgraniczająca jest jedna i wiążąca: **DuckDB czyta, nigdy nie jest źródłem
prawdy.** Każdy plik Parquet powstaje z PostgreSQL i daje się odtworzyć ponownym
wywozem.

---

## 3. Podział na bazy składowe

### 3.1 Trzy warianty i co się dzieje z 17,4 mln powiązań

Operator chce osobno akty, osobno orzecznictwo, osobno piśmiennictwo. Poniższe trzy
warianty realizują to żądanie na trzy różne sposoby. Każdy zbadano pomiarem na żywym
silniku, na komplecie 17 413 384 powiązań i 46 776 rzeczywiście powołanych jednostkach
redakcyjnych.

```
      WARIANT A                  WARIANT B                  WARIANT C
   osobne pliki baz          osobne bazy w klastrze      jeden klaster,
   (SQLite, DuckDB)          (postgres_fdw)              osobne schematy
  ┌──────┐  ┌──────┐         ┌──────┐  ┌──────┐         ┌───────────────────┐
  │ akty │  │ orz. │         │ akty │←→│ orz. │         │ akty │ orz. │ piś.│
  └──────┘  └──────┘         └──────┘fdw└──────┘         └───────────────────┘
      ╎        ╎                 ╎        ╎                    ╰─ FK ─╯
      ╰─ ??? ──╯                 ╰─ FK: NIE ─╯              klucz obcy DZIAŁA
   brak jakiegokolwiek        złączenie wolniejsze       złączenie najszybsze
   sprawdzenia                o 63 %, FK niemożliwy      sierota niemożliwa
```

### 3.2 Pomiar rozstrzygający — klucz obcy przez granicę bazy

Założono drugą bazę w tym samym klastrze, wystawiono tabelę jednostek przez
`postgres_fdw` i wykonano na niej te same zapytania, co na tabeli miejscowej.

| Sprawdzenie | Wariant C (schematy) | Wariant B (`postgres_fdw`) |
|---|---:|---:|
| Złączenie masowe 17,4 mln × 46 776 z grupowaniem | **4 702 ms** | **7 665 ms** (+63 %) |
| „komplet orzecznictwa do art. 415 KC” | 11,5 ms | 6,8 ms |
| **Klucz obcy na tabelę po drugiej stronie** | **działa** | **niemożliwy** |

Odpowiedź silnika na próbę założenia klucza obcego na tabelę obcą:

```
ERROR:  referenced relation "jedn_zdalne" is not a table
```

To jest cała odpowiedź na pytanie zlecenia „co się stanie z 17,4 mln powiązań przy
każdym z wariantów”:

| Wariant | Co się dzieje z powiązaniami |
|---|---|
| **A — osobne pliki baz** | integralność nie istnieje w ogóle; sierota powstaje bezgłośnie, wykrywalna wyłącznie przeglądem. To jest dokładnie stan zastany: **506 402 powiązania do przepięcia** wykryte po fakcie, przy 308 pozycjach rejestru pod wieloma skrótami |
| **B — osobne bazy, `postgres_fdw`** | integralności **nie da się wymusić** — klucz obcy na tabelę obcą jest niemożliwy konstrukcyjnie; dodatkowo każde złączenie masowe kosztuje o 63 % więcej |
| **C — jeden klaster, osobne schematy** | klucz obcy działa; usunięcie jednostki redakcyjnej, do której istnieje powiązanie, jest **odrzucane przez bazę**; sierota nie powstaje |

### 3.3 Rozstrzygnięcie

**Wariant C: jeden klaster PostgreSQL, pięć schematów.** Wymóg Operatora „osobno akty,
osobno orzecznictwo, osobno piśmiennictwo” jest spełniony w całości — na poziomie
przestrzeni nazw, uprawnień, kopii i kolejności budowy — bez utraty integralności.

| Schemat | Zawartość | Wierszy docelowo |
|---|---|---:|
| `akty` | akty, oznaczenia, wersje, jednostki redakcyjne, brzmienia | 35 446 aktów · 982 284 jednostki · 370 964 brzmienia |
| `orzecznictwo` | orzeczenia, powiązania z przepisami, cytowania, publikacje | 2 983 129 orzeczeń · 17 413 384 powiązania · 6 400 764 cytowania |
| `interpretacje` | interpretacje podatkowe Dyrektora KIS — **osobny zbiór, nie orzeczenia** | 198 254 |
| `pismiennictwo` | komentarze przypięte do przepisów, linie orzecznicze, tezy | 3 378 komentarzy · 1 115 linii |
| `instytucje` | sądy, wydziały, właściwość rzeczowa i miejscowa, prokuratury, komornicy | 396 sądów · 2 191 wydziałów · 10 074 wpisy właściwości |
| `wspolne` | słowniki gałęzi i dziedzin, klasyfikacja, kolejka ręczna, dziennik biegów | — |

### 3.4 Co Operator dostaje z rozdzielenia mimo jednego klastra

Rozdzielenie na schematy nie jest rozdzieleniem pozornym. Daje wszystko, po co
rozdzielenie się robi:

| Żądanie | Jak spełnione w wariancie C |
|---|---|
| Osobna kopia każdej składowej | `pg_dump --schema=akty` — kopia jednego schematu, niezależna od pozostałych |
| Osobne uprawnienia | `GRANT` na schemat; usługa orzecznictwa nie pisze po aktach |
| Osobna kolejność budowy | schematy zakładane i zasilane niezależnie, w kolejności aktów przed orzecznictwem |
| Osobne odtworzenie | `pg_restore --schema=orzecznictwo` bez ruszania aktów |
| Osobna metryka i sprawozdawczość | `pg_stat_user_tables` z filtrem po `schemaname` |
| Widoczna granica w nazwie | każda tabela adresowana `orzecznictwo.orzeczenie`, nigdy samym `orzeczenie` |

Czego **nie** daje i czego mieć nie może: osobnego procesu serwera i osobnego pliku.
Cena tego to jedno — awaria klastra zabiera wszystkie schematy naraz. Zabezpiecza
to rozdział 9: kopia podstawowa co dobę, dziennik zapisu archiwizowany ciągle,
odtworzenie do punktu w czasie.

---

## 4. Model danych

### 4.1 Tożsamość aktu — przyczyna 506 402 powiązań do przepięcia

Baza zastana identyfikowała akt **skrótem** (`KC`, `KPC`, `PPSA`). Skrót nie jest
identyfikatorem: nadaje go wydawca, bywa dwuznaczny, zmienia się. Skutek zmierzono —
308 pozycji rejestru pod wieloma skrótami i 506 402 powiązania do przepięcia.

Pomiar na komplecie powiązań pokazuje skalę rozszczepienia wprost. Na 17 413 384
powiązania akt jest wskazany w **czterech niezgodnych postaciach**:

| Postać oznaczenia aktu | Różnych | Powiązań |
|---|---:|---:|
| skrót urzędowy albo potoczny (`KC`, `KPC`, `PPSA`) | 132 | 16 509 092 |
| tytuł wersalikami (`USTAWA-O-PODATKU-OD-TOWAROW-I-USLUG`) | 204 | 539 482 |
| adres publikatora (`DU/1997/483`) | 889 | 144 160 |
| adres ISAP (`WDU19640160093`) | 746 | 139 568 |
| brak wartości | 1 | 69 667 |
| postać nierozpoznana (`Konst. RP`, `PRAWO-CZEKOWE`) | 2 | 11 415 |
| **razem** | **1 974** | **17 413 384** |

**904 292 powiązania, czyli 5,2 %, wymagają rozstrzygnięcia tożsamości przy wczytaniu.**

Rozstrzygnięcie modelu: **tożsamością aktu jest adres rejestru ELI** — `DU/1964/93` —
bo nadaje go państwo, jest trwały i jest jednoznaczny. Skrót schodzi do tabeli oznaczeń,
gdzie może być ich wiele.

```sql
CREATE TABLE akty.akt (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  eli        text NOT NULL UNIQUE,
  publikator text NOT NULL, rok int NOT NULL, pozycja int NOT NULL,
  tytul      text NOT NULL,
  rodzaj     text NOT NULL,
  data_aktu date, ogloszono date, wejscie_w_zycie date,
  UNIQUE (publikator, rok, pozycja),
  CHECK (eli ~ '^(DU|MP)/[0-9]{4}/[0-9]+$')
);

CREATE TABLE akty.akt_oznaczenie (
  akt_id     bigint NOT NULL REFERENCES akty.akt(id) ON DELETE CASCADE,
  oznaczenie text NOT NULL,
  rodzaj     text NOT NULL,   -- skrót urzędowy · skrót potoczny · adres ISAP · adres rejestru
  urzedowe   boolean NOT NULL DEFAULT false,
  PRIMARY KEY (oznaczenie, rodzaj)
);
```

Klucz główny na `(oznaczenie, rodzaj)` sprawia, że **jeden skrót nie może wskazywać
dwóch aktów**. Rozszczepienie tożsamości przestaje być możliwe, a nie tylko wykrywalne.
Sprawdzone na żywym silniku: zapytanie o skrót `k.c.` zwraca `DU/1964/93` wraz z pełnym
tytułem, przechodząc przez tabelę oznaczeń.

Powiązania wskazują `jednostka_id`, nigdy skrótu. Przeliczenie 1 974 postaci oznaczeń
na identyfikatory aktów jest jednorazową czynnością wczytania, a pozycja nierozstrzygnięta
trafia do `wspolne.kolejka_reczna` z zapisanym powodem — nie do `NULL` po cichu.

### 4.2 Tożsamość orzeczenia

Orzeczenie identyfikują dwie rzeczy naraz i żadna z osobna nie wystarcza:

| Składnik | Dlaczego sam nie wystarcza |
|---|---|
| Sygnatura | **~40 000 rekordów** niesie sygnaturę pierwszej instancji zamiast własnej |
| Data orzeczenia | kolumna `data_wyroku` **kłamie w 66,6 %** próby archiwum sądów administracyjnych |

Rozstrzygnięcie: tożsamością jest **numer ewidencyjny `DanacoLex{numer}`**, przeniesiony
bez zmian z bazy zastanej (3 172 321 pozycji, zakres `DanacoLex100001` –
`DanacoLex170020553`, ciągłość pełna), żeby nie zerwać odwołań w aktach spraw klientów.
Obok niego stoi klucz naturalny `(sygnatura_norm, data_orzeczenia)` jako ograniczenie
jednoznaczności, przy czym **obie składowe ustala się z nagłówka w treści**, nie
z kolumny — metoda rozstrzygnięta pomiarem 100 na 100.

Kolumna `data_zrodlo` zapisuje, skąd data pochodzi: `naglowek-tresci`, `kolumna-zastana`,
`nazwa-pliku`. Pozycja, której daty nie dało się ustalić z treści, jest **oznaczona**,
a nie wypełniona wartością z kolumny, o której wiadomo, że kłamie.

### 4.3 Wersjonowanie czasowe — dwa poziomy

Wersjonowanie stoi na dwóch poziomach, bo oba pytania padają w praktyce: „jak wyglądał
cały akt 14 marca 2019” oraz „jak brzmiał ten jeden przepis 14 marca 2019”.

```
akt (DU/1964/93 — Kodeks cywilny)
 ├── akt_wersja  [1965-01-01, 1990-10-01)  stan_konca = zmieniony
 ├── akt_wersja  [1990-10-01, 2003-09-25)  stan_konca = zmieniony
 └── akt_wersja  [2003-09-25, )            stan_konca = obowiazuje
      │
      └── jednostka (ksiega_3.tytul_6.art_415)
           ├── brzmienie  [1965-01-01, 1996-12-28)  stan_konca = zmieniony
           └── brzmienie  [1996-12-28, )            stan_konca = obowiazuje
```

Trzy rozstrzygnięcia konstrukcyjne, każde odpowiadające na zmierzoną wadę:

| Wada zastana | Konstrukcja, która ją usuwa |
|---|---|
| `wersja_do` wypełniona przy **12 aktach z 43 004** | `daterange` z ograniczeniem `EXCLUDE USING gist` — nakładanie się odrzuca baza |
| Brak daty końca nieodróżnialny od braku danych | zakres otwarty `[od,)` **znaczy** „obowiązuje nadal”; ograniczenie `CHECK` wiąże otwartość zakresu ze stanem `obowiazuje` |
| Tekst jednolity jako **osobny akt** — 7 558 pozycji zdublowanych | tekst jednolity jest **wersją**, nie aktem; łańcuch tekstów jednolitych (11 326 powiązań) rozwiązuje się przy wczytaniu w jeden akt z wieloma wersjami |

Ograniczenie wiążące otwartość zakresu ze stanem, sprawdzone na żywym silniku:

```sql
CHECK ( upper_inf(obowiazuje) = (stan_konca = 'obowiazuje') )
```

Wersja, która się skończyła, **musi** powiedzieć dlaczego: `zmieniony`, `uchylony`
albo `wygasl`. Wersja bez daty końca **musi** mieć stan `obowiazuje`. Trzeciej
możliwości baza nie przyjmie.

Do tego kolumna `tekst_ustalony boolean`: mówi, czy brzmienie odczytano ze źródła
(tekst jednolity ELI), czy wyprowadzono z aktu zmieniającego. **To jest jawne
oznaczenie stopnia pewności, nie luka.** Rozdział 11.3 wyjaśnia, dlaczego jest
konieczne.

### 4.4 Hierarchia jednostek redakcyjnych

Baza zastana miała **3 014 wierszy struktury na 43 004 akty** — drzewa nie było.
Nowy model stawia ścieżkę na typie `ltree` z indeksem GiST:

```sql
CREATE TABLE akty.jednostka (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id      bigint NOT NULL REFERENCES akty.akt(id) ON DELETE CASCADE,
  sciezka     ltree NOT NULL,      -- ksiega_3.tytul_6.dzial_1.art_415.par_1
  oznaczenie  text  NOT NULL,      -- „art. 415 § 1” — postać do wyświetlenia
  numer_kanon text  NOT NULL,      -- „415§1” — postać do wyszukania dosłownego
  poziom      text  NOT NULL,      -- ksiega · tytul · dzial · rozdzial · artykul · paragraf
  pozycja     int   NOT NULL,
  UNIQUE (akt_id, sciezka)
);
CREATE INDEX jednostka_sciezka ON akty.jednostka USING gist (sciezka);
CREATE INDEX jednostka_numer   ON akty.jednostka (akt_id, numer_kanon);
```

Trzy oznaczenia obok siebie nie są powtórzeniem — każde służy do czegoś innego:
`sciezka` do wędrowania po drzewie, `numer_kanon` do trafienia zapytaniem „art. 415 KC”,
`oznaczenie` do pokazania prawnikowi. Sprawdzone na żywym silniku: zapytanie
o poddrzewo `sciezka <@ 'ksiega_3.tytul_6'` zwraca komplet jednostek gałęzi.

### 4.5 Powiązania

```sql
CREATE TABLE orzecznictwo.orzeczenie_przepis (
  orzeczenie_id bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id) ON DELETE CASCADE,
  jednostka_id  bigint NOT NULL REFERENCES akty.jednostka(id)          ON DELETE RESTRICT,
  surowy  text,                 -- „art. 6 k.c.” — postać, jaką znaleziono w treści
  zrodlo  text NOT NULL,        -- skąd powiązanie pochodzi
  pewnosc real NOT NULL,
  PRIMARY KEY (orzeczenie_id, jednostka_id, zrodlo)
);
```

Klucz obcy do `akty.jednostka` z regułą `ON DELETE RESTRICT` sprawia, że **jednostki
powiązanej z orzecznictwem nie da się usunąć**. To jest właśnie ta konstrukcja, której
wariant A i wariant B z rozdziału 3 nie mają — i której brak dał w bazie zastanej
506 402 powiązania do przepięcia, wykryte przeglądem po fakcie.

Pomiar pochodzenia powiązań rozstrzyga, które są warte zaufania:

| Źródło powiązania | Powiązań | Uwaga |
|---|---:|---|
| `tekst` — skanowanie treści po naszej stronie | 15 180 582 | pewność zmienna, wymaga progu |
| `portalms-xlexlink` — znacznik Portalu Orzeczeń MS | **1 300 517** | **źródło pierwsze — identyfikator nadany przez sąd** |
| `eureka-przepisy` | 515 792 | import jednorazowy |
| `przypisanie-sekcja` | 334 188 | |
| `przypisanie` | 78 689 | |
| `teza-yaml` | 3 616 | |

Klucz główny obejmuje `zrodlo`, więc to samo powiązanie znalezione dwiema drogami
zostaje jako dwa wiersze o różnej pewności, a warstwa zapytań bierze najwyższą. Nie ma
cichego nadpisania powiązania pewnego przez niepewne — to jest wada, której baza
zastana nie umiała wykluczyć.

**Ustalenie uboczne z pomiaru:** różnych powołanych jednostek redakcyjnych jest
**46 776**, a jednostek w bazie 982 284. Orzecznictwo dotyka **4,8 %** przepisów.
Ma to wprost znaczenie dla rozdziału 6: przepis powoływany tysiące razy zasługuje
na etykietę opracowaną, przepis niepowoływany ani razu — na wyprowadzoną.

### 4.6 Klasyfikacja wielokrotna z pewnością przypisania

```sql
CREATE TABLE wspolne.klasyfikacja (
  rodzaj_bytu wspolne.rodzaj_bytu NOT NULL,   -- akt · jednostka · orzeczenie · …
  byt_id      bigint NOT NULL,
  galaz       text NOT NULL,
  dziedzina   text NOT NULL DEFAULT '',
  wiodaca     boolean NOT NULL DEFAULT false,
  zrodlo      text NOT NULL,
  pewnosc     real NOT NULL CHECK (pewnosc BETWEEN 0 AND 1),
  ustalono    timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (rodzaj_bytu, byt_id, galaz, dziedzina)
);
CREATE UNIQUE INDEX klasyfikacja_wiodaca
  ON wspolne.klasyfikacja (rodzaj_bytu, byt_id) WHERE wiodaca;
```

Indeks częściowy `WHERE wiodaca` wymusza **dokładnie jedną gałąź wiodącą na byt**,
pozostawiając dowolnie wiele gałęzi pobocznych. Sprawdzone na żywym silniku — próba
wpisania drugiej gałęzi wiodącej odrzucona:

```
ERROR:  duplicate key value violates unique constraint "klasyfikacja_wiodaca"
DETAIL:  Key (rodzaj_bytu, byt_id)=(akt, 1) already exists.
```

Baza zastana miała jedną kolumnę tekstową i została pusta przy 86 % aktów oraz 66 %
orzeczeń — między innymi dlatego, że przy pozycji granicznej nie było czego w niej
wpisać. Tutaj ustawa o podatku od spadków i darowizn dostaje gałąź wiodącą
`finansowe i podatkowe` i poboczną `cywilne`, obie z zapisanym źródłem i pewnością.

Pozycja bez przypisania **nie dostaje wiersza w tej tabeli** — trafia do
`wspolne.kolejka_reczna` z powodem. Cicha pustka jest konstrukcyjnie niemożliwa,
bo brak wiersza znaczy „nieprzypisane”, a nie „przypisane do niczego”.

---

## 5. Warstwa wyszukiwania

### 5.1 Trzy tory i co w którym leży

```
                        zapytanie prawnika
                                │
                    ┌───────────┴───────────┐
                    │   rozbiór zapytania   │   < 1 ms, bez modelu
                    └───────────┬───────────┘
          ┌─────────────────────┼─────────────────────┐
          ▼                     ▼                     ▼
  ┌───────────────┐     ┌───────────────┐     ┌───────────────┐
  │ TOR DOSŁOWNY  │     │ TOR PEŁNO-    │     │ TOR WEKTOROWY │
  │ identyfikator │     │ TEKSTOWY      │     │ etykieta      │
  │ art. 415 KC   │     │ GIN + hunspell│     │ + treść zapas.│
  │ III CZP 34/20 │     │ polszczyzna   │     │ Qdrant        │
  └───────┬───────┘     └───────┬───────┘     └───────┬───────┘
          │ 0,5 ms              │                     │ 74 ms + Qdrant
          │                     ▼                     ▼
          │             ┌───────────────────────────────┐
          │             │  złączenie RRF + wzmocnienia  │
          │             └───────────────┬───────────────┘
          │                             │
          └──── TRAFIENIE ADRESOWANE ───┴──► wynik
                IDZIE NA POZYCJĘ 1
                i zwiera obwód: wektor NIE jest liczony
```

| Tor | Co indeksuje | Konstrukcja | Zmierzony koszt |
|---|---|---|---|
| dosłowny | `numer_kanon`, `sygnatura_norm`, `eli`, `oznaczenie` | btree, `UNIQUE` | **0,548 ms** |
| pełnotekstowy | całość treści brzmień i orzeczeń | GIN nad `tsvector`, konfiguracja `polski` | patrz 5.3 |
| wektorowy | etykieta 200 znaków · fragment 8 000 znaków | Qdrant HNSW, gęsty 1024 + rzadki | patrz 5.5 |

### 5.2 Tor dosłowny — tu i tylko tu mieszka trafność bliska pewności

Zlecenie stawia cel trafności 100 % i wskazuje przykłady: „art. 415 KC”,
„III CZP 34/20”. Obie te postaci to **adresy, nie opisy**. Odpowiedź na nie nie jest
wynikiem porządkowania przybliżonego, tylko odczytem z indeksu — i dlatego trafność
100 % jest tu osiągalna konstrukcyjnie, a nie przez strojenie.

Rozbiór zapytania rozpoznaje sześć postaci adresu, wszystkie wyrażeniem regularnym,
bez modelu:

| Postać w zapytaniu | Przykład | Rozstrzygana przez |
|---|---|---|
| przepis ze skrótem aktu | `art. 415 KC`, `art. 233 § 1 k.p.c.` | `akt_oznaczenie` → `jednostka (akt_id, numer_kanon)` |
| sygnatura orzeczenia | `III CZP 34/20`, `II SA/Wr 847/18` | `orzeczenie.sygnatura_norm` |
| adres publikatora | `Dz.U. 2024 poz. 1984` | `akt (publikator, rok, pozycja)` |
| adres rejestru | `DU/1964/93` | `akt.eli` |
| adres ISAP | `WDU19640160093` | `akt_oznaczenie` |
| numer ewidencyjny | `DanacoLex170020553` | `orzeczenie.numer_ewidencyjny` |

Trzy reguły, bez których ten tor nie da pewności:

1. **Normalizacja przy wczytaniu, nie wstecznie.** Baza zastana uzupełniała
   `sad_norm` i `sygnatura_norm` po fakcie — **1 469 246 i 239 517 wpisów dziennika
   napraw** przez dwa miesiące. Tutaj obie postaci powstają w tej samej transakcji,
   co wiersz, i są `NOT NULL`.
2. **Zwarcie obwodu.** Trafienie adresowane idzie na pozycję pierwszą i **wektor
   zapytania nie jest liczony w ogóle**. Oszczędza to 74 ms na każdym takim zapytaniu
   i — co ważniejsze — usuwa możliwość, żeby porządkowanie przybliżone zepchnęło
   właściwy przepis z pierwszego miejsca.
3. **Rozpoznanie niejednoznaczne jest jawne.** `art. 7` bez wskazania aktu pasuje do
   wielu aktów; wynik pokazuje wtedy listę aktów do wyboru, a nie zgadnięty jeden.

### 5.3 Tor pełnotekstowy — polszczyzna

Konstrukcja opisana w rozdziale 2.5. Indeksowana jest **całość treści**, nie fragment:
kolumna `tsvector` wyliczana automatycznie i indeks GIN.

```sql
tsv tsvector GENERATED ALWAYS AS
    (to_tsvector('polski', coalesce(tytul,'') || ' ' || tekst)) STORED
```

Kolumna generowana rozstrzyga rzecz, którą baza zastana miała rozwiązaną źle:
**nie da się zapisać treści bez przeliczenia indeksu**. Rozjazd treści i indeksu jest
konstrukcyjnie niemożliwy.

**Zastrzeżenie wykonawcze wynikające z pomiaru.** Sprowadzanie do tematu słownikiem
Hunspell kosztuje **781 tysięcy znaków na sekundę w jednym połączeniu** — zmierzone na
próbie 40 000 orzeczeń o łącznej długości 0,48 mld znaków, przerobionej w 614,5 s. Dla
całości korpusu (45,3 mld znaków) daje to **16,1 godziny w jednym wątku**. Stąd dwie
reguły wiążące dla zasilenia pierwszego:

1. Kolumna generowana **nie może istnieć w czasie wczytywania masowego** — wczytanie
   3,18 mln orzeczeń zapłaciłoby ten koszt szeregowo. Kolumnę dodaje się **po** `COPY`.
2. Pierwsze wypełnienie idzie **szesnastoma połączeniami po rozłącznych zakresach
   klucza głównego**, co sprowadza koszt do **rzędu godziny**. Dopiero potem kolumnę
   przestawia się na postać generowaną i buduje indeks GIN.

Dla biegu dobowego zastrzeżenie nie ma znaczenia: rząd 2 000 nowych orzeczeń o medianie
8 904 znaków to **rząd dwudziestu sekund**.

Do tego dwa indeksy pomocnicze:

| Indeks | Na czym | Po co |
|---|---|---|
| `gin (tsv)` | brzmienia, orzeczenia, komentarze, tezy | wyszukiwanie po słowach ze sprowadzeniem do tematu; **zmierzone 0,06–0,20 ms**, objętość 0,1684 B na znak |
| `gin (sygnatura_norm gin_trgm_ops)` | orzeczenia | sygnatura wpisana z błędem albo niepełna |

**Odtworzenie diakrytyki** wchodzi przed zbudowaniem zapytania — mechanizm i pomiar
jednoznaczności (98,88 %) w rozdziale 2.5. Bez niego zapytanie „zasiedzenia
nieruchomosci” nie trafia w tekst „zasiedzenie nieruchomości”, co sprawdzono.

Ma to drugie zastosowanie, ważne dla tego materiału: baza zastana niesie **14 312
artykułów ze złą diakrytyką z czcionki `Univers-PL`**, gdzie `∏` stoi zamiast `ł`
w 208 604 wystąpieniach. Ta sama tablica odtwarzania służy do naprawy treści przy
wczytaniu.

### 5.4 Wada polszczyzny wykryta pomiarem — przedrostek „nie”

Plan zapytania ujawnił rzecz, której nie widać przy oglądzie słownika. Zapytanie
o czyn **nie**dozwolony rozwija się na trzy tematy:

```sql
SELECT plainto_tsquery('polski','niedozwolony');
--  'niedozwolony' | 'dozwolony' | 'dozwolić'
```

Słownik Hunspell traktuje `nie` jako przedrostek słowotwórczy (reguła `PFX b`) i zdejmuje
go przy sprowadzaniu do tematu. Skutek w tekście prawniczym jest poważny i **zmierzony**:

```sql
SELECT to_tsvector('polski','czyn dozwolony')
       @@ plainto_tsquery('polski','czyn niedozwolony');
--  t   ← dokument o zachowaniu DOZWOLONYM trafia na zapytanie o czyn NIEDOZWOLONY
```

„Czyn niedozwolony” jest podstawą odpowiedzialności deliktowej z art. 415 KC; „czyn
dozwolony” jest jej przeciwieństwem. Wyszukiwarka, która myli te dwa pojęcia, jest
dla prawnika gorsza niż brak wyszukiwarki.

**Naprawa: usunięcie dwóch wierszy reguły `PFX b` z pliku reguł.** Flagę tę nosi
**52 287 haseł** słownika. Po naprawie:

| Sprawdzenie | Przed | Po |
|---|---|---|
| `plainto_tsquery('niedozwolony')` | `'niedozwolony' \| 'dozwolony' \| 'dozwolić'` | `'niedozwolony'` |
| „czyn dozwolony” wobec zapytania „czyn niedozwolony” | **trafia** | **nie trafia** |
| „przedawnienia roszczenia majątkowego” wobec „przedawnienie roszczeń majątkowych” | trafia | **trafia** |
| „zasiedzenia nieruchomości” wobec „zasiedzenie nieruchomości w dobrej wierze” | trafia | **trafia** |

Sprowadzanie do tematu po naprawie działa bez zmian — naprawa usuwa wyłącznie
słowotwórstwo, nie odmianę; dwa ostatnie wiersze tabeli to właśnie ta kontrola.
Naprawa jest już wpisana w przepis przygotowania słownika z rozdz. 2.5 — to tam stoi
`grep -v '^PFX b '`. Wersja pliku reguł jest zapisana w `wspolne.konfiguracja`, bo
**każda zmiana słownika unieważnia indeks GIN** i wymusza jego przebudowę.

Wada ta nie jest jedyną tego rodzaju; jest jedyną, którą ten pomiar wychwycił. Przed
odbiorem trzeba przejrzeć zapytania zestawu kontrolnego pod kątem rozwinięć
`plainto_tsquery`, bo tylko tam widać, co słownik robi z terminem prawniczym.
Przegląd wykonuje się jednym zapytaniem po liście haseł zestawu kontrolnego i jest
czynnością obowiązkową etapu 15.

### 5.5 Tor wektorowy — dwie warstwy w Qdrant

Pomiar wykonano na kolekcji o **1 000 000 punktów** zbudowanej dokładnie w postaci
projektowanej: wektor gęsty 1024 wymiary na dysku, kwantowanie int8 trzymane w pamięci,
wektor rzadki leksykalny, cztery pola ładunku z indeksami, HNSW `m = 16`,
`ef_construct = 100`.

```
kolekcja „etykiety”                      kolekcja „tresc”
 4 534 631 punktów                        7 459 129 punktów
 ┌────────────────────────┐               ┌────────────────────────┐
 │ wektor „etykieta”      │  gęsty 1024   │ wektor „fragment”      │
 │ wektor „leksyka”       │  rzadki       │ wektor „leksyka”       │
 │ ładunek: galaz · organ │  z indeksami  │ ładunek: jw. + pozycja │
 │          rok · akt     │               │          fragmentu     │
 └────────────────────────┘               └────────────────────────┘
   rozstrzyga porządek                      ratuje zupełność
```

Zmierzone opóźnienia wyszukiwania na 1 mln punktów:

| Zapytanie | Mediana | p95 |
|---|---:|---:|
| gęsty, pierwsze 10 | **2,8 ms** | 5,7 ms |
| gęsty, pierwsze 100 | **2,0 ms** | 2,3 ms |
| gęsty, pierwsze 100 z filtrem po gałęzi i roku | **1,8 ms** | 2,1 ms |
| rzadki leksykalny, pierwsze 100 | **1,0 ms** | 1,1 ms |
| **hybryda RRF: gęsty i rzadki naraz** | **2,2 ms** | **2,4 ms** |

Zmierzone koszty zasilenia i miejsca:

| Miara | Wynik |
|---|---|
| Zasilenie przez HTTP, wsad 500 punktów | **1 501 punktu/s** |
| Domknięcie indeksowania po zakończeniu zasilenia | **70 s** |
| Miejsce na dysku po optymalizacji segmentów | **5,8 GB na 1 mln punktów** |
| Ograniczenie ładunku żądania | **32 MiB** — wsad powyżej 1 000 punktów po 1024 wymiary zostaje odrzucony |

Trzy rozstrzygnięcia wynikające wprost z tych liczb:

1. **Filtr nie kosztuje — przyspiesza.** Zapytanie z filtrem po gałęzi i roku było
   szybsze od zapytania bez filtru. Filtrowanie po metryce jest więc drogą pierwszego
   wyboru, a nie ostatecznością. To jest dokładnie odwrotność wzorca z bazy zastanej,
   gdzie metrykę wpychano do wektora.
2. **Hybryda jest darmowa.** Złączenie RRF wektora gęstego i rzadkiego kosztuje
   2,2 ms wobec 2,0 ms samego gęstego. Nie ma powodu, żeby z niej rezygnować —
   a BGE-M3 wystawia obie postaci naraz, jednym przebiegiem modelu.
3. **Wsad zasilania nie może przekroczyć 1 000 punktów.** Ograniczenie ładunku żądania
   32 MiB jest twarde i przy 1024 wymiarach wypada około tej wielkości; wsad 2 000
   punktów został odrzucony w pomiarze.

### 5.6 Łączenie wyników

Złączenie idzie odwrotną rangą (RRF), bo trzy tory zwracają wielkości nieporównywalne:
podobieństwo kosinusowe, wagę `ts_rank_cd` i dopasowanie dosłowne.

```
wynik(dokument) = Σ   waga(tor) / (60 + ranga(dokument, tor))
                 tory
                 + wzmocnienia wyprowadzone z danych
```

| Tor | Waga wyjściowa | Uzasadnienie |
|---|---:|---|
| etykieta — gęsty | 1,00 | rozstrzygnięcie Operatora: porządek rozstrzyga warstwa etykiet |
| etykieta — rzadki leksykalny | 0,60 | ratuje nazwy własne i terminy spoza słownika modelu |
| pełnotekstowy | 0,50 | ratuje zapytania cytatowe |
| treść — gęsty (warstwa zapasowa) | 0,40 | wchodzi wyłącznie na warunek z rozdz. 6.5 |

Wzmocnienia są **wyprowadzone z danych, nie ustawione ręcznie**:

| Wzmocnienie | Podstawa w danych | Działanie |
|---|---|---|
| trafienie adresowane | tor dosłowny | **pozycja 1, bez udziału RRF** |
| ranga organu | szczebel sądu z taksonomii | uchwała SN przed wyrokiem SR |
| liczba powołań | `orzeczenie_cytuje` — 6 400 764 cytowania | orzeczenie cytowane częściej wyżej |
| aktualność brzmienia | `brzmienie.obowiazuje @> CURRENT_DATE` | brzmienie obowiązujące przed uchylonym, **oba widoczne** |
| zgodność gałęzi | `wspolne.klasyfikacja` | trafienie w gałęzi zapytania wyżej |

Wagi i stała RRF leżą w `wspolne.konfiguracja`, nie w kodzie, i są strojone na zestawie
kontrolnym. Wartości w tabeli są punktem wyjścia do strojenia, nie rozstrzygnięciem.

### 5.7 Budżet czasu odpowiedzi

Wszystkie składniki zmierzone na tym sprzęcie.

| Składnik | Zapytanie adresowane | Zapytanie opisowe |
|---|---:|---:|
| Rozbiór zapytania i odtworzenie diakrytyki | < 1 ms | < 1 ms |
| Tor dosłowny po indeksie | **0,07 ms** (zmierzone: `III CZP 34/20`) | pominięty |
| Wektor zapytania z BGE-M3, 16 wątków | **pominięty — obwód zwarty** | **73,7 ms** (p90 90,2 ms) |
| Qdrant, hybryda RRF | pominięty | **2,2 ms** (p95 2,4 ms) |
| Tor pełnotekstowy po GIN | pominięty | **0,06–0,20 ms** (zmierzone) |
| Złączenie i wzmocnienia | < 2 ms | < 2 ms |
| Pobranie treści wyników z PostgreSQL | rząd 5 ms | rząd 5 ms |
| **Razem** | **rząd 10 ms** | **rząd 90–120 ms** |
| **Stan zastany** | **4,0–6,5 s** | **4,0–6,5 s** |

Zapytanie opisowe jest zdominowane przez liczenie wektora zapytania — **73,7 ms
z rzędu 120 ms**. Trzy rzeczy z tego wynikają i wszystkie są wiążące:

1. **Model musi być wczytany na stałe w procesie usługi.** Samo wczytanie kosztuje
   1,2 s, czyli dziesięciokrotność całego budżetu. Wczytywanie na żądanie jest wykluczone.
2. **Proces usługi ma `OMP_NUM_THREADS = 16`.** Przy 24 wątkach ten sam pomiar dał
   **1 728 ms** — dwudziestotrzykrotnie gorzej. Rozdz. 11.8.
3. **Bufor wektorów zapytań.** Zapytania prawników powtarzają się; bufor na tysiąc
   ostatnich zapytań usuwa 73,7 ms z powtórzeń. Miejsce: 1 000 × 4 kB = 4 MB.

Odsłona `/stan`, która w bazie zastanej trwała **91,8 s**, schodzi do odczytu gotowych
liczników z `repozytorium.wezel` — rozdz. 8.3.

---

## 6. Warstwa etykiet

### 6.1 Rozstrzygnięcie Operatora i co trzeba zrobić, żeby zadziałało

Rozstrzygnięcie brzmi: wektor liczy się z etykiety tematycznej do 200 znaków w postaci

```
numer aktu prawnego · skrót kodeksu lub ustawy · potoczne określenie tematu
```

Kierunek jest słuszny i pomiar bazy zastanej to potwierdza: **99,6 % fragmentów**
zaczynało się metryką portalu doklejaną przed policzeniem wektora, a model nie był
przyczyną — BGE-M3 wobec `e5-small` dał różnice o przeciwnych znakach rzędu jednego
punktu. Wektor był zatruty, nie za słaby.

Etykieta ma trzy człony i **każdy ma inny koszt wytworzenia**. To jest sedno całego
rozdziału:

| Człon | Skąd pochodzi | Pokrycie | Koszt |
|---|---|---:|---|
| numer aktu prawnego | rejestr ELI, klucz główny aktu | **100 %** | zerowy |
| skrót kodeksu lub ustawy | `akty.akt_oznaczenie` | **100 %** | zerowy |
| **potoczne określenie tematu** | **materiał, którego w większości nie ma** | **patrz 6.2** | **cały koszt tego rozdziału leży tutaj** |

### 6.2 Inwentarz materiału na trzeci człon — pomiar

Przejrzano komplet 3 181 383 orzeczeń i 982 284 jednostek redakcyjnych.

**Orzeczenia:**

| Materiał | Pozycji | Udział | Przydatność |
|---|---:|---:|---|
| tytuł tematyczny | **4 645** | **0,1 %** | gotowy; 90,8 % krótszy niż 200 znaków, mediana 62 |
| tytuł będący metryką portalu | 1 944 733 | 61,1 % | **żadna** — to jest dokładnie ta metryka, która zatruła wektor |
| teza urzędowa | 210 470 | 6,6 % | wymaga skrócenia; mediana **619** znaków |
| teza wyprowadzona z treści (`teza_pochodna = 1`) | 739 899 | 23,3 % | wymaga skrócenia i bramki |
| teza interpretacji podatkowej | 198 240 | 100 % zbioru interpretacji | gotowa co do treści, wymaga skrócenia |
| **bez jakiegokolwiek materiału tematycznego** | **2 226 369** | **70,0 %** | **wymaga generacji** |

Rozkład materiału po organach pokazuje, gdzie luka jest największa:

| Organ | Orzeczeń | Tytuł tematyczny | Z tezą | Udział z materiałem |
|---|---:|---:|---:|---:|
| WSA | 1 802 498 | 3 | 550 086 | 30,5 % |
| NSA | 445 968 | 515 | 134 526 | 30,2 % |
| SN | 203 454 | 2 296 | 11 945 | 6,9 % |
| SO | 160 855 | 1 | 30 792 | 19,1 % |
| powszechny | 144 503 | 0 | 6 | **0,0 %** |
| SA | 94 238 | 1 821 | 20 206 | 23,3 % |
| SR | 37 105 | 0 | 3 683 | 9,9 % |
| KIO | 22 094 | 0 | 0 | **0,0 %** |
| TK | 10 374 | 0 | 1 | **0,0 %** |
| TSUE | 3 925 | 0 | 397 | 10,1 % |

**Jednostki redakcyjne:**

| Materiał | Pozycji | Udział | Przydatność |
|---|---:|---:|---|
| tytuł jednostki („Przedmiot regulacji; zakres stosowania…”) | **121 035** | **12,3 %** | gotowy; **100 %** krótszy niż 200 znaków, mediana 57 |
| bez tytułu | 861 249 | 87,7 % | wymaga generacji albo wyprowadzenia z treści |

**Ustalenie uboczne, rozstrzygające wątpliwość ze zlecenia.** Zlecenie odnotowuje
950 371 tez „o niejasnym pochodzeniu”. Pomiar daje **950 369** i rozstrzyga pochodzenie
w samych danych: **739 899 z nich, czyli 77,9 %, ma znacznik `teza_pochodna = 1`**,
czyli jest wyciągiem z treści zrobionym maszynowo, a nie tezą urzędową. Tez urzędowych
jest **210 470**. Niejasności nie ma — jest kolumna, której nie odczytano.

### 6.3 Cztery drogi wytworzenia etykiety, w kolejności bezpieczeństwa

```
┌─ DROGA 1 ─ wyprowadzenie bez modelu ──────────────────── pokrycie 100 % ──┐
│  człon 1 i 2 etykiety: „art. 415 KC”, „III CZP 34/20 · SN”                │
│  koszt: zapytanie SQL. ryzyko: żadne.                                     │
└───────────────────────────────────────────────────────────────────────────┘
┌─ DROGA 2 ─ przepisanie gotowego tytułu ────── 4 645 orz. · 121 035 jedn. ─┐
│  tytuł tematyczny orzeczenia, tytuł jednostki redakcyjnej                 │
│  koszt: kopiowanie. ryzyko: żadne. warunek: odrzucić wzorzec metryki.     │
└───────────────────────────────────────────────────────────────────────────┘
┌─ DROGA 3 ─ skrócenie tezy ─────────────────────────── 950 369 orzeczeń ───┐
│  z mediany 619 znaków do ≤200. wyciąg zdaniowy, nie parafraza.            │
│  koszt: mały model albo reguły. ryzyko: umiarkowane — bramka obowiązkowa. │
└───────────────────────────────────────────────────────────────────────────┘
┌─ DROGA 4 ─ generacja z treści ───────── 2 226 369 orz. · 861 249 jedn. ───┐
│  koszt: pody wynajęte. ryzyko: POTWIERDZONE HALUCYNACJE — kontrola z 06.09│
│  wykazała tezy ze zdaniami, których w orzeczeniu nie ma; wpięcie cofnięto.│
└───────────────────────────────────────────────────────────────────────────┘
```

Reguła rozstrzygająca kolejność: **droga niższa wchodzi wyłącznie tam, gdzie wyższa nie
pokrywa.** Etykieta wyprowadzona nigdy nie jest nadpisywana etykietą generowaną.

### 6.4 Bramka jakości

Każda etykieta z drogi 3 i 4 przechodzi bramkę przed wpisaniem do bazy. Bramka jest
**maszynowa i rozstrzygająca**, nie doradcza.

| Kontrola | Próg | Co odrzuca |
|---|---|---|
| **Pokrycie cytatem** | udział n‑gramów etykiety obecnych w treści źródłowej nie niższy niż **0,22** | zdanie, którego w orzeczeniu nie ma — narzędzie istnieje, na drugiej redakcji przepuściło 2 734 z 2 995 |
| **Długość** | 40–200 znaków | etykieta pusta i etykieta będąca streszczeniem |
| **Wzorzec metryki** | odrzucenie dopasowania `^(Wyrok\|Postanowienie\|Uzasadnienie\|Uchwała) z dnia \d{4}-\d{2}-\d{2} sygn` | **1 944 733 tytuły**, które są metryką portalu — ta sama trucizna, co w bazie zastanej |
| **Powtarzalność** | ta sama etykieta na więcej niż 500 pozycjach trafia do przeglądu | etykieta zdegenerowana do rodzaju sprawy |
| **Obecność liczby aktu** | człon 1 i 2 muszą zgadzać się z powiązaniami pozycji | etykieta przypięta do złego aktu |

Pozycja odrzucona przez bramkę **nie zostaje bez etykiety** — dostaje etykietę z drogi 1,
czyli sam adres i rodzaj sprawy, oraz wpis w `wspolne.kolejka_reczna`. Wymóg „każda
pozycja ma etykietę” jest więc spełniony zawsze, a stopień opracowania jest jawny
w kolumnie `zrodlo_etykiety`.

### 6.5 Gdzie etykieta krótka zawodzi i czym to podeprzeć

To jest miejsce, w którym dokument mówi Operatorowi rzecz niewygodną.

**Etykieta krótka podnosi precyzję i obniża zupełność.** Mechanizm jest prosty:
200 znaków niesie od pięciu do piętnastu pojęć. Zapytanie sformułowane pojęciem, które
do etykiety nie weszło, nie trafi — i to nie jest wada wykonania, tylko właściwość
konstrukcji. Baza zastana miała **20,7–28,5 % zapytań bez trafienia nawet w pierwszej
setce** przy wektorze z pełnej treści. Wektor z samej etykiety ten udział **podniesie**
dla zapytań opisowych, choć jednocześnie zdecydowanie poprawi porządek wyników dla
zapytań tematycznych.

**Odpowiedź na pytanie zlecenia brzmi: warstwa zapasowa jest konieczna.** Nie jako
zabezpieczenie na wszelki wypadek, lecz jako warunek, żeby cel „każde orzeczenie
osiągalne” dało się w ogóle utrzymać.

| Warstwa | Co niesie | Punktów | Rola |
|---|---|---:|---|
| **etykiety** | 200 znaków: adres · skrót · temat | 4 534 631 | **rozstrzyga porządek wyników** |
| **treści** | fragment do 8 000 znaków | 7 459 129 | **ratuje zupełność**; wchodzi, gdy warstwa etykiet zwraca mało albo słabo |
| pełnotekstowa | całość treści, indeks GIN | — | filtry dosłowne: sygnatura, numer przepisu, nazwa własna |

Warunek wpięcia warstwy zapasowej, żeby nie powtórzyć błędu bazy zastanej: **fragment
treści idzie do modelu bez metryki portalu.** Nagłówek `WYROK | Sąd | sygnatura | data`
zostaje w bazie jako opis wyniku i jako filtr, i nigdy nie jest doklejany przed
policzeniem wektora. To jest jedyna rzecz, która w bazie zastanej naprawdę zawiodła.

Reguła włączenia warstwy zapasowej, rozstrzygnięta liczbowo: warstwa treści wchodzi,
gdy po złączeniu wyników warstwa etykiet zwraca mniej niż **20 trafień** powyżej progu
podobieństwa **0,55**. Oba progi wymagają dostrojenia na zestawie kontrolnym i są
zapisane w `wspolne.konfiguracja`, nie w kodzie.

### 6.6 Budżet wytworzenia warstwy etykiet

Liczenie wektorów na procesorze zmierzono: **26,3–36,9 etykiety na sekundę** przy
22–24 wątkach. Dla 4 534 631 etykiet daje to **34–48 godzin** pracy ciągłej.

| Etap | Na tym serwerze | Na podach wynajętych |
|---|---:|---:|
| Wektory warstwy etykiet (4 534 631) | **34–48 h** | **4,6 h** przy 272 fragm./s, około 3–5 USD |
| Wektory warstwy treści (7 459 129) | **~123 dni** — niewykonalne | **7,6 h**, około 8–10 USD |
| Generacja etykiet z drogi 4 (3 087 618 pozycji) | niewykonalne | **rząd 9 h**, koszt do uzgodnienia |

Rozstrzygnięcie: **liczenie masowe idzie na pody wynajęte, procesor serwera obsługuje
wyłącznie bieg dobowy i zapytania.** Bieg dobowy to rząd tysiąca pozycji — 30 sekund
pracy procesora, nie godziny. Wąskim gardłem podów jest trasa HTTP, nie karta:
**osiem klientów równolegle dało 272 fragmenty na sekundę wobec 14 przy jednym**, więc
zasilanie musi iść wieloma połączeniami naraz.

---

## 7. Aktualizacja

### 7.1 Wykrycie zmiany — akty

Rejestr ELI Sejmu niesie przy każdej pozycji znacznik `changeDate`. Sprawdzono
odczytem: wykaz roczny `api.sejm.gov.pl/eli/acts/DU/2026` zwraca **komplet 1 202
pozycji w jednym żądaniu**, każda z polami `changeDate`, `status`, `textHTML`,
`textPDF`, `promulgation`. Wykrycie zmiany nie wymaga więc odpytywania aktu po akcie.

| Krok biegu dobowego | Żądań | Co robi |
|---|---:|---|
| wykazy roczników bieżących (Dz.U. i M.P.) | **2** | pobranie kompletu pozycji z `changeDate` |
| porównanie z `akty.rejestr_migawka` | 0 | różnica zbiorów po `(eli, changeDate)` |
| przemiatanie roczników starszych, po jednym na dobę | **1** | wychwycenie zmiany w akcie archiwalnym |
| pobranie metryki zmienionych pozycji | tyle, ile zmian | zwykle rząd kilkunastu |
| pobranie treści zmienionych pozycji | tyle, ile zmian treści | HTML, a od rocznika 2025 **wyłącznie PDF** |

Metryka pojedynczego aktu niesie ponadto pola, których baza zastana nie wykorzystywała:

| Pole ELI | Co daje |
|---|---|
| `references` | powiązania nadane urzędowo — dla Kodeksu cywilnego: **223 akty wykonawcze, 113 aktów zmieniających, 11 informacji o tekście jednolitym, 25 orzeczeń TK, 1 przepisy wprowadzające** |
| `keywords` | hasła przedmiotowe nadane przez wydawcę — materiał do klasyfikacji i do trzeciego członu etykiety |
| `inForce`, `validFrom`, `entryIntoForce` | oś czasu obowiązywania |
| `texts` | wykaz postaci tekstu: `H` (HTML), `O` (oryginał), `U` (tekst ujednolicony) |

**`references` jest kluczem do wersjonowania.** Lista aktów zmieniających wraz z ich
datami wejścia w życie wyznacza granice wersji; lista informacji o tekście jednolitym
wyznacza punkty, w których treść jest znana ze źródła.

### 7.2 Wprowadzenie nowej wersji bez psucia starej

Zmiana przepisu **nigdy nie jest zapisem po istniejącym wierszu**. Przebieg jest
zawsze ten sam i wykonuje się w jednej transakcji:

```sql
BEGIN;
-- 1. zamknięcie brzmienia dotychczasowego — data wejścia w życie nowelizacji
UPDATE akty.brzmienie
   SET obowiazuje = daterange(lower(obowiazuje), :data_zmiany, '[)'),
       stan_konca = 'zmieniony'
 WHERE jednostka_id = :jednostka AND upper_inf(obowiazuje);
-- 2. wpisanie brzmienia nowego — zakres otwarty
INSERT INTO akty.brzmienie (jednostka_id, obowiazuje, stan_konca, tekst, zrodlo, ustalone)
VALUES (:jednostka, daterange(:data_zmiany, NULL, '[)'), 'obowiazuje', :tekst, :zrodlo, true);
COMMIT;
```

Gdyby krok pierwszy został pominięty, **krok drugi zostanie odrzucony przez
ograniczenie wykluczające**. Nie ma przebiegu, w którym powstają dwa nakładające się
brzmienia — nie dlatego, że procedura jest poprawna, tylko dlatego, że baza nie przyjmie
niepoprawnej. To jest odpowiedź na wymóg „wymusić, a nie sprawdzać audytem”.

Przepis uchylony dostaje `stan_konca = 'uchylony'` i **nie dostaje następcy**. Zostaje
w bazie na równi z obowiązującym, osiągalny pod swoim adresem i w drzewie, oznaczony
jako nieobowiązujący. Wymóg zlecenia „akty uchylone i nieaktualne na równi
z obowiązującymi” jest spełniony przez to, że usuwania nie ma w ogóle.

### 7.3 Przeliczenie tylko tego, co się zmieniło

Każdy byt podlegający wektorowaniu niesie skrót treści i skrót etykiety:

```sql
ALTER TABLE akty.brzmienie ADD COLUMN skrot_tresci  bytea
  GENERATED ALWAYS AS (sha256(convert_to(tekst,'UTF8'))) STORED;
```

Kolejka przeliczenia powstaje z porównania skrótów, nie z domysłu:

```
zmiana treści  ──► skrót treści inny ──► przelicz etykietę ──► przelicz wektor
zmiana etykiety ─────────────────────────────────────────────► przelicz wektor
zmiana metryki (status, klasyfikacja) ──► zaktualizuj ładunek w Qdrant, BEZ wektora
```

Trzeci wiersz jest ważny liczbowo: zmiana statusu aktu albo przypisania gałęzi **nie
wymaga liczenia wektora**, tylko podmiany ładunku punktu. Qdrant przyjmuje to jednym
żądaniem `set_payload` i kosztuje to milisekundy zamiast sekund.

Skala biegu dobowego, oszacowana z rejestru: Dz.U. i M.P. przyjmują razem rząd
**164 434 pozycji na przestrzeni wszystkich roczników**, przy czym rocznik bieżący
Dz.U. liczy 1 202 pozycje na dziewięć miesięcy, czyli **rząd pięciu pozycji na dobę**.
Nawet przy stukrotnym zapasie bieg dobowy to rząd tysiąca wektorów, czyli **30 sekund
pracy procesora** przy zmierzonych 36,9 etykiety na sekundę. Pody wynajęte są potrzebne
do zasilenia pierwszego, nie do utrzymania.

### 7.4 Wycofanie nieudanego biegu

Każdy bieg dostaje numer i wpis w dzienniku, a **każdy wiersz zmieniony przez bieg
niesie ten numer**.

```sql
CREATE TABLE wspolne.bieg (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  rodzaj      text NOT NULL,            -- eli-dobowy · portal-ms · przeliczenie-etykiet
  zaczeto     timestamptz NOT NULL DEFAULT now(),
  zakonczono  timestamptz,
  stan        text NOT NULL DEFAULT 'w toku',   -- w toku · przyjety · wycofany
  pozycji     int, przyjetych int, odrzuconych int,
  uwagi       text
);
```

Wycofanie stoi na trzech filarach, w tej kolejności:

| Filar | Zakres | Czas odtworzenia |
|---|---|---|
| **Transakcja** | jeden akt wraz z jednostkami, brzmieniami, klasyfikacją | natychmiast — `ROLLBACK` |
| **Numer biegu w wierszu** | cały bieg dobowy | zapytanie `DELETE … WHERE bieg_id = :n` plus przywrócenie zamkniętych zakresów z `wspolne.bieg_cofniecie` |
| **Punkt w czasie z dziennika zapisu** | cały klaster | rozdz. 9 — minuty |

Reguła wiążąca: **bieg nie zatwierdza się częściowo**. Pozycja, której nie dało się
przetworzyć, trafia do `wspolne.kolejka_reczna` z powodem, a bieg idzie dalej; ale
bieg, w którym udział odrzuconych przekracza **5 %**, zatrzymuje się i czeka na
rozstrzygnięcie. Baza zastana nie miała tego progu i dlatego dziennik napraw urósł do
1 745 565 wpisów — każdy nieudany przebieg zostawiał ślad do sprzątnięcia zamiast się
zatrzymać.

Warstwa wektorowa wycofuje się osobno i inaczej: punkty Qdrant niosą w ładunku
`bieg_id`, a wycofanie to usunięcie po filtrze plus ponowne wstawienie ze stanu
poprzedniego. Qdrant nie ma transakcji, więc **kolejność jest wiążąca: najpierw
zatwierdzenie w PostgreSQL, potem zasilenie Qdrant.** Rozjazd między nimi jest wtedy
zawsze w jedną stronę — Qdrant jest co najwyżej opóźniony, nigdy wyprzedzający —
i naprawia go ponowne przeliczenie z kolejki.

### 7.5 Orzecznictwo — czym różni się bieg

| Źródło | Droga wykrycia zmiany | Stan drogi |
|---|---|---|
| Portal Orzeczeń MS (SO, SA, SR) | wykaz po sądzie i dacie publikacji | czynne; niesie znaczniki `xLexLink` z identyfikatorem ISAP, czyli **gotowe powiązania z przepisami** — 1 300 517 powiązań już tą drogą |
| Sąd Najwyższy | wykaz na `index.php` | czynne; `robots.txt` zabrania `/api/`, nie zabrania `index.php` |
| Trybunał Konstytucyjny | wykaz serii A i B | czynne |
| TSUE i EUR-Lex | kanał do zbudowania | **osobne źródło i osobny model danych** |
| CBOSA — NSA i WSA | **brak dopuszczonej drogi** — `robots.txt` zabrania wszystkim robotom | dotyczy **2 248 466 orzeczeń**; zostaje materiał zastany, zapisany jawnie w metryce |

Orzeczenie, w odróżnieniu od aktu, **nie zmienia treści po wydaniu**. Bieg dobowy
orzecznictwa dopisuje nowe pozycje i uzupełnia metrykę, nie wersjonuje. Tabela
`orzeczenia_wersje` w bazie zastanej miała **zero wierszy** i to była prawidłowa
obserwacja rzeczywistości, nie brak zasilenia — w nowym modelu jej nie ma.

---

## 8. Repozytorium przeglądalne

### 8.1 Zasada rozstrzygająca — drzewo jest widokiem, adres jest tożsamością

Pokusa przy tym wymogu jest jedna i trzeba ją nazwać: wygenerować drzewo katalogów
z plikiem na każdy dokument. Dałoby to **3,96 mln plików** i dwie wady nie do naprawienia
— powielenie treści, która już jest w bazie, oraz zerwanie wszystkich odnośników
przy każdej zmianie klasyfikacji.

Rozstrzygnięcie idzie w drugą stronę i opiera się na rozdzieleniu dwóch rzeczy, które
w bazie zastanej były jednym:

| Byt | Czym jest | Czy się zmienia |
|---|---|---|
| **adres trwały** | wywiedziony z tożsamości: `/akty/DU/1964/93/art-415` | **nigdy** |
| **ścieżka w drzewie** | wywiedziona z klasyfikacji: `cywilne / zobowiązania / Dz.U. / 1964 / …` | przy przeklasyfikowaniu |

Drzewo **odsyła do adresów trwałych**. Przeklasyfikowanie aktu przestawia go w drzewie
i nie unieważnia ani jednego odnośnika.

### 8.2 Dwa drzewa

```
AKTY
gałąź prawa ─► dziedzina ─► publikator ─► rok ─► akt ─► wersja (od–do) ─► jednostka
   10            ~60           2          ~110   35 446    ~50 000        982 284

ORZECZNICTWO
rodzaj organu ─► apelacja ─► okręg ─► sąd ─► wydział ─► gałąź ─► rocznik ─► orzeczenie
     12            11          47     396     2 191      10       ~35      2 983 129

WŁAŚCIWOŚĆ (przekrój osobny)
rzeczowa: 26 pozycji słownika · miejscowa: 10 074 wpisy obszarów
```

### 8.3 Jak to zbudować bez milionów plików

Węzłów **gałęziowych** — takich, które mają dzieci będące węzłami, a nie dokumentami —
jest rząd **stu dwudziestu tysięcy**, nie milionów. Liście, czyli same dokumenty, nie
dostają wiersza; powstają zapytaniem po indeksie.

```sql
CREATE TABLE repozytorium.wezel (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  drzewo        text  NOT NULL,          -- akty · orzecznictwo · wlasciwosc
  sciezka       ltree NOT NULL,
  rodzic_id     bigint REFERENCES repozytorium.wezel(id),
  rodzaj        text  NOT NULL,          -- galaz · dziedzina · rok · sad · wydzial · …
  etykieta      text  NOT NULL,
  adres_trwaly  text,                    -- wypełniony dla węzłów będących bytem (akt, sąd)
  pozycji       bigint NOT NULL DEFAULT 0,   -- policzone, nie liczone przy odsłonie
  pozycji_wprost bigint NOT NULL DEFAULT 0,
  UNIQUE (drzewo, sciezka)
);
CREATE INDEX wezel_sciezka ON repozytorium.wezel USING gist (sciezka);
```

Kolumna `pozycji` jest odpowiedzią na zmierzoną wadę: w bazie zastanej odsłona `/stan`
trwała **91,8 s**, bo liczyła wszystko przy każdym żądaniu. Tutaj liczniki wylicza
**jedno zapytanie nocne** po zakończeniu biegu dobowego, a odsłona węzła czyta gotową
liczbę. Zapytanie o dzieci węzła wraz z licznikami to odczyt kilkudziesięciu wierszy po
indeksie — rząd **pojedynczych milisekund**.

| Czynność | Baza zastana | Projekt |
|---|---:|---:|
| Odsłona węzła z licznikami | 91,8 s (`/stan`) | odczyt po indeksie, rząd 1–5 ms |
| Przeliczenie liczników | brak — liczone przy odsłonie | jedno zapytanie nocne po 120 tys. węzłów |
| Powielenie treści | — | **zero** — węzeł niesie odsyłacz, nie tekst |
| Plików na dysku | — | **zero** |

### 8.4 Liście — jak wygląda spis dokumentów w węźle

Spis dokumentów węzła jest zapytaniem z warunkiem po kolumnach indeksowanych i jednym
`LIMIT`. Dla węzła „Sąd Okręgowy w Białymstoku / Wydział III Cywilny Odwoławczy / 2019”:

```sql
SELECT numer_ewidencyjny, sygnatura, data_orzeczenia, etykieta
  FROM orzecznictwo.orzeczenie
 WHERE wydzial_id = :wydzial
   AND data_orzeczenia >= DATE '2019-01-01' AND data_orzeczenia < DATE '2020-01-01'
 ORDER BY data_orzeczenia DESC, sygnatura
 LIMIT 50 OFFSET :przesuniecie;
```

Indeks `(wydzial_id, data_orzeczenia DESC, sygnatura)` obsługuje i warunek, i porządek,
i stronicowanie. Największy węzeł, jaki w tym materiale wystąpi, to rocznik WSA —
rząd stu tysięcy pozycji; stronicowanie po indeksie nie zależy od wielkości węzła.

### 8.5 Wersja aktu w drzewie

Węzeł aktu ma dzieci będące **wersjami**, każda z zakresem obowiązywania w etykiecie:

```
/akty/DU/1964/93/                      Kodeks cywilny
   ├── wersja/1965-01-01               obowiązywała do 1990-10-01   [zmieniony]
   ├── wersja/1990-10-01               obowiązywała do 2003-09-25   [zmieniony]
   └── wersja/2003-09-25               obowiązuje                   [obowiazuje]
        └── ksiega-3/tytul-6/art-415   Kto z winy swej wyrządził…
```

Adres `/akty/DU/1964/93/art-415` bez wskazania wersji rozstrzyga się na brzmienie
**obowiązujące dziś**; adres `/akty/DU/1964/93/art-415?na=2019-03-14` na brzmienie z tej
daty. Oba sprowadzają się do tego samego operatora `obowiazuje @> :data`.

---

## 9. Kopie i odtwarzanie

### 9.1 Czego kopia dotyczy

Materiał dzieli się na trzy klasy o różnym koszcie odtworzenia i różnej częstotliwości
kopiowania. Kopiowanie wszystkiego jednakowo byłoby marnotrawstwem — baza zastana
kopii **nie robiła w ogóle od 07.09.2026**.

| Klasa | Co obejmuje | Wielkość | Kopia | Odtworzenie bez kopii |
|---|---|---:|---|---|
| **A — nieodtwarzalne** | klaster PostgreSQL: treść, wersje, klasyfikacja, powiązania, kolejki, dziennik biegów | ~39 GB | **kopia podstawowa co dobę + dziennik zapisu ciągle** | niemożliwe |
| **B — odtwarzalne kosztownie** | wektory i indeksy Qdrant | ~70 GB | **migawka tygodniowo** | przeliczenie: 4,6 h na podach, koszt 3–5 USD |
| **C — odtwarzalne tanio** | indeksy GIN i GiST, liczniki węzłów, wywozy Parquet | ~10 GB | **bez kopii** | przebudowa z treści, rozdz. 10 |

### 9.2 Jak

```
PostgreSQL ──► pg_basebackup co dobę o 03:00      ──► /danaco/kopie/lex/podstawowa/
           └─► archiwizacja dziennika zapisu      ──► /danaco/kopie/lex/dziennik/
                (archive_command, ciągła)              odtworzenie do dowolnej minuty

Qdrant     ──► POST /collections/{nazwa}/snapshots ──► /danaco/kopie/lex/qdrant/
                co tydzień, po biegu przeliczenia

Materiał źródłowy ── niezmienny, kopii nie wymaga — 64 GB w zrodla/, poza git
```

Trzy pokolenia kopii podstawowej i dziennik zapisu za czternaście dni. Zajętość:
**3 × 39 GB + dziennik**, czyli rząd **140 GB** przy 709 GB wolnych.

### 9.3 Ile trwa odtworzenie

| Sytuacja | Postępowanie | Czas |
|---|---|---|
| Nieudany bieg dobowy | wycofanie po numerze biegu (rozdz. 7.4) | sekundy |
| Błędny zapis wykryty po godzinie | odtworzenie do punktu w czasie sprzed zapisu | **rząd 15 min** — 39 GB przy odczycie 3,8 GB/s plus odtworzenie dziennika |
| Utrata klastra | kopia podstawowa + dziennik | **rząd 20 min** |
| Utrata Qdrant | migawka tygodniowa + przeliczenie przyrostu z kolejki | **rząd 30 min** |
| Utrata Qdrant bez migawki | pełne przeliczenie na podach | **4,6 h + 7,6 h**, 11–15 USD |

Rachunek czasu odtworzenia klastra: 39 GB przy zmierzonym odczycie 3,8 GB/s to 10 s
samego przeniesienia; resztę zajmuje odtworzenie dziennika i rozgrzanie buforów.
Piętnaście minut jest oszacowaniem z zapasem, nie odczytem.

### 9.4 Sprawdzenie kopii

Kopia niesprawdzona nie jest kopią. Raz w tygodniu, po migawce Qdrant, bieg kontrolny
odtwarza **ostatnią kopię podstawową do osobnego katalogu** i wykonuje na niej trzy
zapytania kontrolne: liczbę aktów, liczbę orzeczeń i brzmienie art. 415 KC na dzień
14 marca 2019. Niezgodność zatrzymuje bieg i zapisuje się w dzienniku. Odtworzenie
kontrolne idzie na porcie osobnym, również na pętli zwrotnej, i katalog jest kasowany
po sprawdzeniu.

---

## 10. Budżet miejsca i czasu

### 10.1 Miejsce

Rachunek oparty na pomiarach, nie na oszacowaniu. Podstawą przeliczenia jest zmierzona
próba: **641 499 orzeczeń o łącznej długości 7,59 mld znaków zajęło w PostgreSQL
4 041 MB**, czyli kompresja TOAST dała współczynnik 1,9 wobec surowego UTF-8.

| Składnik | Podstawa rachunku | Miejsce |
|---|---|---:|
| `orzecznictwo.orzeczenie` — treść | 45,3 mld znaków × zmierzony współczynnik | **24 GB** |
| `interpretacje` — treść | 198 254 pozycje, wydzielone z powyższego | w powyższym |
| `akty.brzmienie` — treść bieżąca | 1,18 mld znaków, 982 284 wiersze | **1,8 GB** |
| `akty.brzmienie` — brzmienia historyczne | 370 964 wiersze | **0,5 GB** |
| `orzeczenie_przepis` — 17 413 384 | **zmierzone**: 1 031 MB + 289 MB indeksów | **1,3 GB** |
| `orzeczenie_cytuje` — 6 400 764 | przeliczenie proporcjonalne z powyższego | **0,5 GB** |
| Indeksy metryki orzeczeń i aktów | btree po sygnaturze, dacie, wydziale, ELI | **1,5 GB** |
| Indeks GIN po treści (polszczyzna) | **zmierzone**: 0,1684 B na znak treści × 45,3 mld | **7,6 GB** |
| `repozytorium.wezel` — rząd 120 tys. węzłów | — | **0,1 GB** |
| **PostgreSQL razem** | | **~39 GB** |
| Qdrant — warstwa etykiet, 4 534 631 punktów | **zmierzone**: 5,8 GB na 1 mln punktów po optymalizacji segmentów | **26 GB** |
| Qdrant — warstwa treści, 7 459 129 fragmentów | jw. | **43 GB** |
| **Qdrant razem** | | **~70 GB** |
| Kopie: 3 pokolenia podstawowej + dziennik 14 dni | 3 × 39 GB + dziennik | **~140 GB** |
| Migawki Qdrant, 1 pokolenie | | **~70 GB** |
| Wywozy Parquet do przystawki analitycznej | **zmierzone**: powiązania 48,8 MB | **~2 GB** |
| **RAZEM** | | **~325 GB** |

Wolne na partycji danych: **709 GB**. Zapas po zbudowaniu kompletu: **384 GB**, czyli
54 %. Materiał źródłowy (64 GB w `zrodla/`) mieści się w tym zapasie.

### 10.2 Pamięć operacyjna

To jest zasób ciaśniejszy niż dysk i wymaga rozdzielenia wprost.

| Odbiorca | Przydział | Uzasadnienie |
|---|---:|---|
| PostgreSQL `shared_buffers` | **12 GiB** | mieści komplet powiązań, indeksy metryki i część gorącą treści |
| PostgreSQL `maintenance_work_mem` | **4 GiB** | budowa indeksu GIN; wartość podnoszona na czas etapu 13 |
| Qdrant — wektory int8 warstwy etykiet | **4,6 GiB** | 4 534 631 × 1 024 B |
| Qdrant — wektory int8 warstwy treści | **7,6 GiB** | 7 459 129 × 1 024 B |
| Qdrant — graf HNSW obu warstw | **1,5 GiB** | m = 16 |
| Qdrant — wektory rzadkie | **1,1 GiB** | rząd 30 wartości niezerowych na punkt |
| Model BGE-M3 w procesie zapytań | **2,5 GiB** | wagi w postaci zmiennoprzecinkowej |
| Bufor systemu plików | reszta | odczyt treści spoza bufora bazy |
| **Suma przydzielona** | **~34 GiB z 62 GiB** | zapas 28 GiB na bufor systemu i szczyt |

Rozstrzygnięcie o kwantowaniu wynika z tego rachunku: **wektory gęste leżą na dysku
w postaci pełnej, a w pamięci w postaci int8**. Bez kwantowania warstwa treści sama
zajęłaby 30,5 GiB i rachunek by się nie domknął. Qdrant przechowuje postać pełną na
dysku i używa jej do przeliczenia wyniku dla czołówki, więc utrata dokładności dotyczy
wstępnego wyboru kandydatów, nie końcowego porządku.

### 10.3 Czas budowy pierwszej

| Etap | Podstawa | Czas |
|---|---|---:|
| Klaster, schematy, słowniki, taksonomia | — | **< 1 h** |
| Wczytanie aktów, jednostek, brzmień | 982 284 wiersze, krótkie | **< 1 h** |
| Wczytanie orzeczeń z treścią | **zmierzone**: 7,59 mld znaków w 104 s → 45,3 mld | **~10 min** |
| Wczytanie powiązań i cytowań | **zmierzone**: 17,4 mln w 4,3–5,6 s + indeksy 10 s | **< 5 min** |
| Rozstrzygnięcie tożsamości 904 292 powiązań | zapytania po tabeli pośredniej | **< 1 h** |
| Klasyfikacja czterema drogami | 98 % orzeczeń z kodu repertorium, reszta regułami | **< 2 h** |
| Etykiety z dróg 1 i 2 | zapytania SQL | **< 1 h** |
| **Etykiety z dróg 3 i 4 — pody wynajęte** | 3 087 618 pozycji | **rząd 9 h** |
| **Wektory warstwy etykiet — pody** | **zmierzone**: 272 fragm./s → 4 534 631 | **4,6 h** |
| **Wektory warstwy treści — pody** | 7 459 129 fragmentów | **7,6 h** |
| Zasilenie Qdrant | **zmierzone**: 1 596–2 828 pkt/s przez HTTP | **~2 h** dla 12 mln punktów |
| **Indeks pełnotekstowy — 16 zakresów równolegle** | **zmierzone**: 781 tys. znaków/s w jednym połączeniu | **~60 min** |
| Liczniki repozytorium | jedno zapytanie po 120 tys. węzłów | **< 5 min** |
| Kopia podstawowa i jej sprawdzenie | 39 GB przy 1,7 GB/s zapisu | **< 15 min** |
| **Razem, praca ciągła** | | **rząd 29 h**, z czego **21 h na podach** |

Koszt podów wynajętych, przeliczony z biegu odniesienia (16 mln fragmentów w 2 h 55 min
za około 3 USD): **rząd 25–35 USD za komplet zasilenia pierwszego.**

### 10.4 Czas biegu dobowego

| Czynność | Skala dobowa | Czas |
|---|---|---:|
| Wykaz roczników bieżących z ELI | 3 żądania | **< 10 s** |
| Pobranie i wczytanie zmienionych aktów | rząd 5 pozycji | **< 1 min** |
| Pobranie nowych orzeczeń z Portalu MS i SN | rząd 500–2 000 pozycji | **rząd 10 min** |
| Etykiety dla nowych pozycji | rząd 2 000 | **< 5 min** na podach, **1 min** na procesorze |
| Wektory dla nowych pozycji | rząd 2 000 | **~1 min** na procesorze przy 36,9/s |
| Przeliczenie liczników repozytorium | 120 tys. węzłów | **< 5 min** |
| Kopia podstawowa | 39 GB | **< 15 min** |
| **Razem** | | **rząd 35 min, w nocy** |

Rozstrzygnięcie wynikające z tych liczb: **bieg dobowy nie potrzebuje podów wynajętych.**
Pody są potrzebne wyłącznie do zasilenia pierwszego i do ewentualnego przeliczenia
całości po zmianie modelu.

---

## 11. Gdzie ten projekt może zawieść

Rozdział wymienia wyłącznie miejsca, w których **projekt** może zawieść, nie miejsca,
w których może zawieść wykonanie. Przy każdym stoi to, co je zabezpiecza, i to, po czym
poznać, że zabezpieczenie nie zadziałało.

### 11.1 Trzeci człon etykiety nie powstanie w jakości użytkowej

**To jest największe ryzyko tego projektu i leży w rozstrzygnięciu Operatora, nie
w konstrukcji bazy.** Pomiar: materiału tematycznego nie ma dla **2 226 369 orzeczeń
(70,0 %)** i **861 249 jednostek redakcyjnych (87,7 %)**. Etykieta wyprowadzona
z samego adresu — „art. 415 KC” — jest poprawna i bezużyteczna dla zapytania
opisowego, bo nie niesie ani jednego pojęcia, którym prawnik może to zapytanie
sformułować.

| Zabezpieczenie | Po czym poznać, że zawiodło |
|---|---|
| Warstwa treści jako droga zapasowa (rozdz. 6.5) | udział zapytań, które trafiają wyłącznie przez warstwę treści, przekracza 50 % |
| Bramka pokrycia cytatem przy generacji | `recall@10` na zestawie kontrolnym nie rośnie powyżej zastanych **0,528–0,613** |
| Kolumna `zrodlo_etykiety` — jawny stopień opracowania | udział etykiet ze źródłem „adres” przekracza 60 % po zakończeniu generacji |

**Czego ten projekt nie obiecuje:** że etykieta wyprowadzona z adresu podniesie trafność
zapytań opisowych. Nie podniesie. Podnosi ją wyłącznie trzeci człon, a trzeci człon
trzeba wytworzyć dla trzech milionów pozycji.

### 11.2 Generacja etykiet wprowadzi zdania, których w źródle nie ma

Ryzyko potwierdzone, nie hipotetyczne: kontrola z 06.09.2026 wykazała tezy zawierające
zdania nieobecne w orzeczeniu, a wpięcie cofnięto tego samego dnia. Materiał
`autotezy-gpu` (19 657 pozycji) jest w projekcie oznaczony jako **surowiec, nie treść**.

| Zabezpieczenie | Próg |
|---|---|
| Bramka pokrycia cytatem przed zapisem | 0,22 — na drugiej redakcji przepuściła 2 734 z 2 995 |
| Odrzucenie wzorca metryki portalu | odrzuca 1 944 733 tytuły, które nie są tematem |
| Kontrola powtarzalności | ta sama etykieta na ponad 500 pozycjach idzie do przeglądu |
| Odrzucone nie zostaje bez etykiety | spada do drogi 1 i do kolejki ręcznej |

Po czym poznać, że zawiodło: pozycja, której etykieta niesie pojęcie nieobecne
w powiązaniach ani w treści. Kontrola wyrywkowa **stu pozycji na każde sto tysięcy**
wchodzi do biegu przeliczenia jako czynność obowiązkowa.

### 11.3 Pełnego wersjonowania nie da się odtworzyć dla wszystkich brzmień

Rejestr ELI **nie wystawia brzmienia na dowolny dzień**. Wystawia tekst ujednolicony
w punktach, w których go ogłoszono, oraz listę aktów zmieniających. Dla Kodeksu
cywilnego to **11 informacji o tekście jednolitym wobec 113 aktów zmieniających**.
Między dwoma tekstami jednolitymi brzmienie trzeba **wyprowadzić** przez zastosowanie
nowelizacji, a to jest czynność zawodna.

Zabezpieczenie jest jedno i polega na powiedzeniu prawdy w danych:

```sql
ustalone boolean NOT NULL DEFAULT false   -- true: odczytane z tekstu jednolitego
                                          -- false: wyprowadzone z aktu zmieniającego
```

Brzmienie wyprowadzone jest **oznaczone jako wyprowadzone** i tak pokazywane
prawnikowi. Zakres czasowy jest pewny zawsze — daty wejścia w życie pochodzą z rejestru
— niepewna bywa treść. **Rozdzielenie pewności zakresu od pewności treści jest
konstrukcyjnym warunkiem uczciwości tej bazy**, bo prawnik pisze pismo na podstawie
brzmienia i musi wiedzieć, czy patrzy na tekst urzędowy, czy na rekonstrukcję.

Po czym poznać, że zawiodło: udział brzmień z `ustalone = false` w aktach powoływanych
w orzecznictwie przekracza 30 %.

### 11.4 Reranker nie mieści się w budżecie czasu odpowiedzi

Pomiar czysty, na niezajętej maszynie: `bge-reranker-v2-m3` kosztuje **106–107 ms na
kandydata** przy etykiecie 200 znaków i **1 313 ms** przy fragmencie 1 800 znaków.

| Głębokość porządkowania wtórnego | Koszt zmierzony |
|---:|---:|
| 16 kandydatów (etykiety) | 3 140 ms |
| 32 kandydatów (etykiety) | 3 397 ms |
| 64 kandydatów (etykiety) | 6 855 ms |
| 100 kandydatów (etykiety) | 18 580 ms |
| 50 kandydatów (fragmenty treści) | 58 400 ms |

Wobec celu „nie gorzej niż dzisiejsze 6,3 s”, a w tym projekcie poniżej sekundy,
**reranker nie mieści się na drodze zapytania przy żadnej użytecznej głębokości.**
To jest ograniczenie sprzętu — brak karty graficznej — a nie wybór projektowy, i tego
nie da się obejść strojeniem.

Rozstrzygnięcie: **reranker zostaje poza drogą zapytania.** Jego trzy miejsca:

| Gdzie | Głębokość | Kiedy |
|---|---|---|
| Zestaw kontrolny trafności | 100 kandydatów | przy każdym biegu odbiorczym, poza godzinami pracy |
| Bramka jakości etykiet | pary etykieta–treść | przy generacji, na podach wynajętych |
| Pogłębienie na żądanie prawnika | **32 kandydatów, koszt 3,4 s, zapowiedziany w interfejsie** | wyłącznie po jawnym wskazaniu |

Zastępuje go na drodze zapytania złączenie RRF trzech torów wraz ze wzmocnieniami
wyprowadzonymi z danych — to jest tańsze o trzy rzędy wielkości i nie wymaga karty.

### 11.5 Jeden klaster — awaria zabiera wszystkie schematy naraz

Cena wariantu C z rozdziału 3. Zabezpiecza ją rozdział 9: kopia podstawowa co dobę,
dziennik zapisu archiwizowany ciągle, odtworzenie do punktu w czasie rzędu piętnastu
minut, cotygodniowe **sprawdzenie kopii przez odtworzenie**. Baza zastana nie robiła
kopii od 07.09.2026 i to jest dokładnie ta wada, której nie wolno powtórzyć.

Po czym poznać, że zawiodło: bieg kontrolny odtworzenia nie wykonał się w ostatnich
ośmiu dniach.

### 11.6 Qdrant nie ma transakcji — rozjazd z PostgreSQL

Zabezpieczenie trzystopniowe:

1. **Kolejność wiążąca** — najpierw `COMMIT` w PostgreSQL, potem zasilenie Qdrant.
   Rozjazd jest wtedy zawsze jednostronny: Qdrant opóźniony, nigdy wyprzedzający.
2. **Skrót treści i skrót etykiety w obu miejscach** — porównanie wykrywa rozjazd
   bez przeglądania treści.
3. **Kolejka przeliczenia** — pozycja rozjechana wraca do kolejki, nie wymaga
   pełnego przebiegu.

Po czym poznać, że zawiodło: liczba punktów w kolekcji różni się od liczby wierszy
kwalifikujących się do wektorowania o więcej niż 0,1 %. Sprawdzenie wchodzi do biegu
dobowego.

### 11.7 Brak karty graficznej — zależność od dostawcy zewnętrznego

Zasilenie pierwsze warstwy wektorowej wymaga podów wynajętych. Gdyby dostawca był
niedostępny:

| Warstwa | Na procesorze serwera | Wykonalne |
|---|---:|---|
| etykiety (4 534 631) | **34–48 h** | **tak** — jednorazowo, w tle |
| treść (7 459 129 fragmentów) | **~123 dni** | **nie** |
| generacja trzeciego członu (3 087 618) | poza zasięgiem | **nie** |

Wniosek uczciwy: **warstwa etykiet da się zbudować bez karty, warstwa zapasowa nie.**
Gdyby pody były niedostępne trwale, projekt schodzi do warstwy etykiet i indeksu
pełnotekstowego, a zupełność opiera się na torze pełnotekstowym z hunspellem, nie na
wektorze treści. Jest to gorsze i wykonalne.

### 11.8 Przeciążenie wątkami psuje opóźnienie dwudziestotrzykrotnie

Pomiar niespodziewany i wiążący operacyjnie. Liczenie wektora zapytania:

| Wątków | Mediana | p90 |
|---:|---:|---:|
| 1 | 162,8 ms | 210,6 ms |
| 8 | 79,3 ms | 1 936,1 ms |
| **16** | **73,7 ms** | **90,2 ms** |
| 24 | **1 728,0 ms** | 1 807,0 ms |

Ustawienie modelu na wszystkie 24 wątki przy jakimkolwiek innym obciążeniu maszyny daje
opóźnienie **dwudziestotrzykrotnie gorsze** niż ustawienie na 16. Mechanizm to
oczekiwanie aktywne wątków biblioteki na rdzeniach zajętych przez inny proces.

Zabezpieczenie: proces odpowiadający na zapytania ma **`OMP_NUM_THREADS = 16`, wpisane
w jednostkę usługi**, nigdy wartość domyślną. Proces liczenia masowego ma osobne
ustawienie i nie działa jednocześnie z obsługą zapytań.

### 11.9 904 292 powiązania mogą nie znaleźć swojej jednostki

Klucz obcy z regułą `ON DELETE RESTRICT` chroni przed sierotą, ale przy wczytaniu
działa w drugą stronę: powiązanie wskazujące jednostkę, której nie ma, **nie wejdzie
do bazy**. Dotyczy to 5,2 % powiązań o oznaczeniu w postaci innej niż skrót, a także
69 667 powiązań bez wartości i 131 359 bez numeru przepisu.

Zabezpieczenie: wczytanie idzie przez tabelę pośrednią w schemacie `wspolne`, gdzie
powiązanie leży w postaci surowej. Rozstrzygnięcie tożsamości jest osobnym krokiem,
a pozycja nierozstrzygnięta zostaje w tabeli pośredniej z powodem — **nie jest
odrzucana i nie jest wpychana na siłę**. Liczba pozycji nierozstrzygniętych jest
miarą odbioru, jawną w metryce.

### 11.10 Słownik polszczyzny jest składnikiem obcym

Konfiguracja wyszukiwania pełnotekstowego stoi na pliku Hunspell `pl_PL` pochodzącym
spoza projektu. Trzy następstwa:

| Następstwo | Zabezpieczenie |
|---|---|
| Licencja słownika wiąże wdrożenie | **[DO ROZSTRZYGNIĘCIA OPERATORA]** — warunki licencyjne zestawu `pl_PL` wymagają sprawdzenia przed wdrożeniem produkcyjnym |
| Kontener nie ma wyjścia do sieci — sprawdzone | słownik wbudowany w warstwę obrazu, wersja przypięta, plik w repozytorium wdrożeniowym |
| Zmiana słownika unieważnia indeks | przebudowa `tsvector` przy każdej zmianie wersji słownika; wersja zapisana w `wspolne.konfiguracja` |

### 11.11 Serwer stoi na publicznym adresie bez zapory

Nie jest to ryzyko projektu bazy, lecz warunek, w którym baza ma działać, i projekt
musi się do niego zastosować bez wyjątku.

| Wymóg | Postać wiążąca |
|---|---|
| Nasłuch | wyłącznie `127.0.0.1` — PostgreSQL na 5432, Qdrant na 6333 i 6334, usługa zapytań na porcie własnym |
| Odsłonięcie portu kontenera | wyłącznie postać `-p 127.0.0.1:port:port`, nigdy `-p port:port` |
| Dostęp z zewnątrz | wyłącznie przez tunel SSH, nigdy przez wystawienie portu |
| Katalog danych | na partycji danych; dysk systemowy ma 4,3 GB wolnego i nie przyjmie ani bazy, ani wektorów |

Ryzyko zastane, wykraczające poza ten projekt i wymagające rozstrzygnięcia Operatora:
**`/etc/systemd/system` ma tryb 0777**, więc konto pozbawione uprawnień
administracyjnych może tą drogą uzyskać uprawnienia pełne. Baza nasłuchująca na pętli
zwrotnej jest wtedy chroniona pozornie.

### 11.12 Dwa i ćwierć miliona orzeczeń zostaje bez kanału zasilania

CBOSA zabrania dostępu wszystkim robotom, co dotyczy **2 248 466 orzeczeń NSA i WSA**,
czyli 70,7 % zbioru. Materiał zastany zostaje, nowych pozycji nie przybędzie.

Zabezpieczenie jest wyłącznie ewidencyjne i na tym polega jego wartość: kolumna
`orzeczenie.zrodlo_kanal` oraz metryka zbioru mówią wprost, **do kiedy dany organ jest
pokryty**. Prawnik widzi, że orzecznictwo WSA kończy się na dacie zasilenia, zamiast
zakładać, że jest bieżące. Baza zastana miała ewidencję aktualności wypełnioną
w **0,2 %**, czyli nie miała jej wcale.

---

## 12. Kolejność wykonania

Kolejność wynika z zależności, nie z wygody. Każdy etap ma warunek przejścia dalej,
sprawdzalny maszynowo.

| Etap | Co powstaje | Warunek przejścia dalej |
|---|---|---|
| **1. Klaster** | PostgreSQL 18 na pętli zwrotnej, katalog danych na partycji danych, obraz z wbudowanym słownikiem `pl_PL` | `to_tsvector('polski', …)` zwraca tematy; kopia podstawowa wykonana i odtworzona kontrolnie |
| **2. Schematy i słowniki** | pięć schematów, słownik gałęzi i dziedzin, taksonomia sądownictwa z `instytucje.db` | 396 sądów, 2 191 wydziałów, 10 074 wpisy właściwości wczytane; słownik gałęzi **rozstrzygnięty przez Operatora** |
| **3. Akty — tożsamość** | `akt`, `akt_oznaczenie` z rejestru ELI | 164 434 pozycje rejestru wczytane; zero oznaczeń wskazujących dwa akty |
| **4. Akty — treść i struktura** | `jednostka` ze ścieżką `ltree`, `brzmienie` bieżące | 982 284 jednostki; drzewo struktury niepuste dla każdego aktu z treścią |
| **5. Akty — wersje** | `akt_wersja`, `brzmienie` historyczne z `references` ELI | zero nakładających się zakresów — **wymuszone, więc spełnione z definicji**; udział `ustalone = true` zapisany w metryce |
| **6. Orzecznictwo — tożsamość i treść** | `orzeczenie` z numerem ewidencyjnym, datą z nagłówka treści | 3 181 383 pozycje; `data_zrodlo` wypełnione przy każdej |
| **7. Rozdzielenie interpretacji** | schemat `interpretacje` | 198 254 pozycje poza `orzecznictwo`; zero interpretacji w wynikach wyszukiwania orzeczeń |
| **8. Powiązania** | `orzeczenie_przepis`, `orzeczenie_cytuje` przez tabelę pośrednią | 17 413 384 i 6 400 764 wczytane albo w tabeli pośredniej z powodem; **zero sierot — wymuszone kluczem obcym** |
| **9. Klasyfikacja** | `wspolne.klasyfikacja` czterema drogami z rozdz. 4.6 | 100 % pozycji ma gałąź albo wpis w kolejce ręcznej; dziś 14 % i 34 % |
| **10. Etykiety — drogi 1 i 2** | etykieta wyprowadzona i przepisana | 100 % pozycji ma etykietę; `zrodlo_etykiety` wypełnione |
| **11. Etykiety — drogi 3 i 4** | etykieta skrócona i generowana, na podach | bramka z rozdz. 6.4 przechodzi; kontrola wyrywkowa 100 na 100 000 |
| **12. Wektory** | kolekcje Qdrant: etykiety i treść | liczba punktów zgodna z liczbą wierszy z dokładnością 0,1 % |
| **13. Indeksy pełnotekstowe** | `tsvector` i GIN, **budowane równolegle w zakresach** | zapytania kontrolne trafiają |
| **14. Repozytorium** | `repozytorium.wezel` z licznikami | każdy węzeł osiągalny, każdy liść pod adresem trwałym |
| **15. Odbiór** | `zloty_test.py` na zestawie kontrolnym | `recall@10` powyżej zastanych **0,528–0,613**; czas odpowiedzi poniżej zastanych 4,0–6,5 s |

Dwie uwagi o kolejności, obie wynikające z pomiaru:

**Etap 9 musi poprzedzać etap 10**, bo etykieta niesie gałąź, a gałąź dla aktów
pochodnych dziedziczy się po macierzystym. Pomiar: 9 658 aktów bez dziedziny ma
wskazanego macierzystego, ale **tylko 478 z nich ma macierzystego, który sam dziedzinę
posiada**. Odwrócenie kolejności daje dziedziczenie pustki.

**Etap 13 buduje się równolegle**, nie jednym poleceniem. Pomiar na próbie 40 000
orzeczeń o łącznej długości 0,48 mld znaków: pojedyncze połączenie przerabia
`to_tsvector` ze słownikiem Hunspell w tempie **781 tysięcy znaków na sekundę**, co dla
45,3 mld znaków daje **16,1 godziny w jednym wątku**. Podzielone na szesnaście
rozłącznych zakresów klucza głównego schodzi do **rzędu godziny**. Szczegół wykonawczy —
kolumna generowana zakładana po wczytaniu, nie przed — w rozdz. 5.3.

---

## 13. Co pozostaje do rozstrzygnięcia przez Operatora

Dokument nie rozstrzyga za Operatora rzeczy, które są jego rozstrzygnięciem. Poniższe
pięć pozycji blokuje wskazane etapy i nie da się ich wyprowadzić z materiału.

| Do rozstrzygnięcia | Blokuje | Co jest przygotowane |
|---|---|---|
| **Słownik gałęzi prawa** — czy dziesięć gałęzi z propozycji, czy inny podział | etap 2, a przez to 9, 10 i 14 | propozycja dziesięciu gałęzi zakotwiczona w trzech zbiorach urzędowych, w osobnym opracowaniu |
| **Próg pewności dla przypisania automatycznego** — od jakiej wartości przypisanie wchodzi bez przeglądu człowieka | etap 9 | kolumna `pewnosc` i źródło przy każdym przypisaniu; próg jest jedną wartością w `wspolne.konfiguracja` |
| **Licencja słownika Hunspell `pl_PL`** dla wdrożenia produkcyjnego | etap 1 | słownik sprawdzony technicznie, działa; warunki licencyjne niesprawdzone |
| **Zakres generacji trzeciego członu etykiety** — czy 3 087 618 pozycji, czy tylko orzecznictwo powoływane | etap 11 | rachunek kosztu i czasu w rozdz. 6.6; pomiar pokazuje, że orzecznictwo dotyka **4,8 %** przepisów, więc zawężenie jest możliwe |
| **Czy prawo europejskie jest gałęzią, czy przekrojem** | etap 2 | argument za przekrojem: dyrektywa o ochronie konsumentów jest materialnie cywilna |

Jedna rzecz wymaga nie rozstrzygnięcia, lecz czynności: **materiał komentarzy**.
Brakuje komentarzy do Kodeksu cywilnego art. 1–699, Kodeksu postępowania cywilnego
art. 1–729, Kodeksu spółek handlowych, Kodeksu rodzinnego i opiekuńczego oraz tomu II
Kodeksu postępowania karnego. Nie jest to wada importu — jest to brak materiału, który
może dostarczyć wyłącznie Operator. Schemat `pismiennictwo` przyjmuje go bez zmian
konstrukcyjnych, gdy się pojawi.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group

# KOPIA ZAPASOWA — Danaco LEX

| Pole | Wartość |
|---|---|
| Dokument | opis kopii zapasowej bazy `lex`, kolekcji wektorowych i materiału źródłowego |
| Podstawa | `dokumentacja/PLAN-BUDOWY-I-INDEKSACJI.md` rozdz. 15 („Walidacja, publikacja, kopia”) — część **kopia**; części **walidacja** i **publikacja** prowadzi `dokumentacja/WALIDACJA-BAZY.md` |
| Pokolenie | `20260915T0330Z` |
| Korzeń kopii | `/danaco/kopie/danaco-lex/20260915T0330Z/` |
| Sporządził | agent rozdz. 15, 15.09.2026 |
| Skrypt | `baza/kopia/kopia_zapasowa.sh` (etapy: `przygotuj`, `manifesty`, `kod`, `qdrant`, `zrodla`, `baza`, `sumy`, `wszystko`) |
| Dziennik biegu | `dzienniki/kopia-zapasowa.log` |
| Metryka maszynowa | `/danaco/kopie/danaco-lex/20260915T0330Z/KOPIA.json` |
| Sumy kontrolne | `/danaco/kopie/danaco-lex/20260915T0330Z/SUMY.sha256` |
| Sprawdzenie archiwów | `/danaco/kopie/danaco-lex/20260915T0330Z/SPRAWDZENIE-ARCHIWOW.txt` |
| Sprawdzenie odtworzenia | `/danaco/kopie/danaco-lex/20260915T0330Z/baza/SPRAWDZENIE-ODTWORZENIA.txt` (skrypt `baza/kopia/sprawdz_odtworzenie.sh`) |
| Usterki biegu | `/danaco/kopie/danaco-lex/20260915T0330Z/BLEDY.txt` — **pliku nie ma, bieg przeszedł bez usterek** |
| Objętość | **20,37 GiB w 61 plikach** |

> **Zrzut bazy jest migawką w trakcie budowy.** W chwili sporządzania kopii trwało
> ładowanie rozdz. 8–9 (powołania, przepis główny, graf, linie). Zrzut jest
> **transakcyjnie spójny** — `pg_dump` czyta jedną migawkę MVCC — ale **nie jest
> stanem odebranej bazy**: część tabel była w połowie napełniania. Do czego służy,
> a do czego nie, mówi rozdz. „Status zrzutu” niżej.

## 1. Co jest objęte

| # | Składnik | Plik w kopii | Skąd wzięte |
|---|---|---|---|
| 1 | Baza `lex` w całości | `baza/lex-dump/` (katalogowy `pg_dump`) | PostgreSQL 18, `127.0.0.1:5432/lex` |
| 2 | Role i uprawnienia klastra | `baza/role-klastra.sql` | `pg_dumpall --globals-only` |
| 3 | Kolekcja wektorów przepisów | `qdrant/lex_przepisy-*.snapshot` | Qdrant `127.0.0.1:6333` |
| 4 | Kolekcja wektorów aktów | `qdrant/lex_akty-*.snapshot` | Qdrant `127.0.0.1:6333` |
| 5 | Kod, dokumentacja, dzienniki, historia gita | `kod-i-dokumentacja.tar.zst` | całe repozytorium bez `zrodla/`, `bazy/robocze/`, `uslugi/indeksy/` |
| 6 | Manifesty i metryki osobno | `manifesty-i-metryki.tar.zst` + `manifesty-lista.txt` | `MANIFEST*`, `METRYKA*`, `USTALENIA*`, `POKRYCIE*`, `DRZEWO.md` ze `zrodla/` |
| 7 | Materiał nieodtwarzalny | `zrodla-nieodtwarzalne/01…08-*.tar.zst` | wskazany w rozdz. 2 |

Rozmiary i sumy kontrolne każdego pliku: `KOPIA.json` i `SUMY.sha256` w korzeniu pokolenia.

### Rozmiary pokolenia `20260915T0330Z`

Razem **20,37 GiB w 61 plikach** (stan `KOPIA.json` z 03:47:52Z, rewizja gita `71a806c2`).

| Składnik | Rozmiar | Uwaga |
|---|---:|---|
| `zrodla-nieodtwarzalne/01-ze-starej-bazy.tar.zst` | 9 800 MiB | 142 102 pozycje |
| `zrodla-nieodtwarzalne/02-archiwa-danaco.tar.zst` | 2 897 MiB | 1 537 pozycji |
| `zrodla-nieodtwarzalne/06-poza-baza-i-wyciag.tar.zst` | 1 666 MiB | 73 643 pozycje |
| `kod-i-dokumentacja.tar.zst` | 1 071 MiB | 29 258 pozycji, z historią gita |
| `zrodla-nieodtwarzalne/05-naprawy-i-wykazy.tar.zst` | 874 MiB | 107 452 pozycje |
| `zrodla-nieodtwarzalne/07-produkty-posrednie-budowy.tar.zst` | 827 MiB | 91 135 pozycji |
| `qdrant/lex_akty-…snapshot` | 723 MiB | 155 039 punktów |
| `zrodla-nieodtwarzalne/09-dopelnienie.tar.zst` | 702 MiB | 4 045 plików dryfu |
| `zrodla-nieodtwarzalne/08-uzupelnienie.tar.zst` | 567 MiB | — |
| `qdrant/lex_przepisy-…snapshot` | 297 MiB | 56 742 punkty |
| `zrodla-nieodtwarzalne/04-komentarze-i-linie.tar.zst` | 248 MiB | 5 868 pozycji |
| `zrodla-nieodtwarzalne/03-tezy-i-autotezy.tar.zst` | 204 MiB | 135 227 pozycji |
| **`baza/lex-dump/`** | **980 MiB** | 32 tabele, 401 pozycji spisu |
| `manifesty-i-metryki.tar.zst` | 0,1 MiB | 103 pliki |

Każde archiwo przeszło `zstd -t` i `tar --list` — wynik w `SPRAWDZENIE-ARCHIWOW.txt`;
liczby pozycji w archiwach zgadzają się z liczbą plików w źródle.

## 2. Materiał nieodtwarzalny — co i dlaczego

Kryterium doboru: **czego nie da się pobrać ponownie**. Pobrania z ISAP/ELI, Portalu
Orzeczeń MS, SN, KIO, TSUE, HUDOC i dzienników wojewódzkich są odtwarzalne — kosztują
czas łącza, nie utratę. Poniższe nie są.

| Archiwum | Zawartość | Dlaczego nieodtwarzalne |
|---|---|---|
| `01-ze-starej-bazy.tar.zst` | `03-orzecznictwo/korpus/` (409 plików, 12 organów), `03-orzecznictwo/bez-pliku-zrodlowego/` (131 661 orzeczeń z 47 organów), `03-orzecznictwo/standardyprawa-z-bazy/`, `02-przepisy/` (kanoniczne `artykuly` 982 284 + historyczne 370 964, oś czasu N7), `01-akty-prawne/wykaz/akty/` (7 tabel aktów) | **Wyciąg z bazy `lex.db`, którą usunięto nieodwracalnie (decyzja 34).** Nie ma dokąd wrócić po te treści. `bez-pliku-zrodlowego` to z definicji orzeczenia, których plik źródłowy nie istnieje. |
| `02-archiwa-danaco.tar.zst` | `03-orzecznictwo/archiwum-rtf-danaco/` (27 paczek), `01-akty-prawne/archiwum-rtf/`, `01-akty-prawne/rtf-import-20260914/` (371 plików), `01-akty-prawne/przepisane/` (506 pozycji, 1 129 plików) | Archiwum własne Danaco i akty przepisane ręcznie albo z OCR — **nigdzie w sieci tego nie ma**. |
| `03-tezy-i-autotezy.tar.zst` | całe `04-tezy/`: `tezy-zebrane.jsonl` (1 107 478), `autotezy-komplet-20260915.jsonl` (46 967), `autotezy/` (41 264 pliki), `autotezy-gpu/` (5 biegów), `tezy-urzedowe/` (14 zbiorów) | Wynik biegu na podach L40S (decyzja 39). **Na tym serwerze nie ma karty GPU**, a decyzja 33 zamyka generowanie autotez — powtórka oznacza ponowny najem podów albo nie oznacza nic. `tezy-zebrane` niesie ponadto naprawy N14 i zdjęcie bramki cytatu. |
| `04-komentarze-i-linie.tar.zst` | `06-komentarze/` (8 049 jednostek, pliki źródłowe 4 619, w tym **12 zakupionych ksiąg** — 14 epub + 110 pdf), `05-linie-orzecznicze/` (1 115 linii + 1 116 tekstów md) | Księgi **kupione**. Odtworzenie = ponowny zakup. Linie orzecznicze pochodzą ze starej bazy. |
| `05-naprawy-i-wykazy.tar.zst` | `03-orzecznictwo/naprawy/` (N4, N14 z `powiazania-v2/`, N15, `mapa-przepiec-duplikaty-WSA-NSA.jsonl` 472 718), `03-orzecznictwo/wykaz/` (kanoniczny v4 = 2 871 304 + v3 awaryjny), `graf-cytowan/`, `pomocnicze/` (taksonomie, indeks sądów, gałęzie), `mapa-id-danaco.tsv` (3 181 384 pary), `01-akty-prawne/wykaz/` (kanoniczny `akty-wykaz.jsonl` 155 039), `wersje-tekstow/`, `eli-O-tekst/`, `eli-O-ocr/`, `eli-O-ocr-strony/` | **Godziny pracy napraw, nie pobranie.** Mapa `id → danaco_id` jest jedynym mostem między starymi kluczami w powiązaniach i grafie a numeracją DanacoLex (reguła S3). Teksty `eli-O-tekst` i OCR to wyciąg z 75 GB PDF-ów — formalnie odtwarzalne, praktycznie kilkanaście godzin CPU bez GPU. |
| `06-poza-baza-i-wyciag.tar.zst` | `90-poza-baza/` (interpretacje, klauzule SOKiK, instytucje, weryfikacja S3–S5, segregacje, repozytorium), `wyciag/wektory/` (etykiety przepisów i aktów, indeks dosłowny), `wyciag/indeks-danacolex.tsv` (345 MB), `MANIFEST-BAZY.json`, `HORYZONT-KOMPLETNOSCI.json`, `baza-finalna/WIDOK-KANONICZNY.json`, `DRZEWO.md` | Materiał poza sześcioma komponentami, którego też nie ma skąd wziąć (część ze starej bazy, część z weryfikacji ręcznych), oraz wsad warstwy wyszukiwania. |
| `07-produkty-posrednie-budowy.tar.zst` | całe `bazy/robocze/`: `przepis_glowny.tsv.zst`, `cytowanie.tsv.zst`, `linia.tsv.zst`, `komentarz.tsv.zst`, `akt_oznaczenie.tsv`, `jednostka_klucz.tsv`, `powolania/`, `powolania-v2/`, metryki | Formalnie odtwarzalne biegiem ładowaczy, ale to **bezpośredni wsad rozdz. 8–9** i najkrótsza droga do powtórzenia ładowania bez przeliczania 17,4 mln powołań od zera. |
| `08-uzupelnienie.tar.zst` | `03-orzecznictwo/powiazania/` (`orzeczenia_publikacje` i pokrewne), `03-orzecznictwo/tk-eli-t/` (orzeczenia TK odsiane z `eli-T` regułą S4), `03-orzecznictwo/sokik-klauzule/`, `01-akty-prawne/eli-T-stara-konwencja/`, obie `METRYKA.md` pobrań | Dobrane po przejściu **całej** listy katalogów źródłowych: `powiazania/` to kolejny wyciąg ze starej bazy (DRZEWO.md go nie wymienia — powstał później), `tk-eli-t` i `eli-T-stara-konwencja` to wynik rozdzielenia `eli-T` regułą S4, którego nie chce się robić drugi raz. |
| `09-dopelnienie.tar.zst` | 4 045 plików, które inni agenci zapisali **w trakcie** pakowania kopii (spis: `dopelnienie-lista.txt`): pełna segmentacja N6 `02-przepisy/przepisy-v2/pelny/`, teksty ujednolicone v2 `wyciag/naprawa/akty-ujednolicone-v2/`, słownik gałęzi v3, klauzule v2, klasyfikacja `eli-T` (S4), odświeżony `MANIFEST-BAZY.json` i `DRZEWO.md` | Kopia powstawała przy pracujących równolegle agentach, więc drzewo źródeł zmieniało się pod ręką. Dopełnienie domyka dryf — **ale te zbiory były w połowie biegu**, więc ich zawartość jest cząstkowa; komplet weźmie drugie pokolenie. |

## 3. Czego świadomie NIE objęto

| Co | Rozmiar | Dlaczego nie |
|---|---:|---|
| `zrodla/01-akty-prawne/` — pobrania surowe (`eli-O`, `eli-T`, `eli-U`, `eli-W`, `eli-rejestr`, `eli-sejm-html`, `eli-sejm-pdf`, `eli-O-przed2002`, `lokalne`, `nalegalu-cc0`, `hf-poland-laws`) | **ok. 411 GB** | Pobrania odtwarzalne z ISAP/ELI, serwisu Sejmu, dzienników wojewódzkich, HF i nalegalu. Samo `lokalne/` (prawo miejscowe) to 302 GB / 165 483 pliki. **Nie zmieściłyby się** — na `/danaco` jest ok. 300 GB wolnego, a kopia dwóch pokoleń takiego materiału to 800 GB. Kopiujemy z nich **wyciągnięty tekst** (`eli-O-tekst`, 1,1 GB) i OCR, bo to one są wsadem budowy. |
| `zrodla/03-orzecznictwo/` — pobrania surowe (`portal-ms-tresc` 16 GB, `sn` + `sn-p2-uzupelnienia` 2,8 GB, `kio-uzp` 1,8 GB, `tsue-cellar` 1,9 GB, `etpcz-hudoc` 588 MB, `standardyprawa` 2,1 GB, `tk-ipo`, `hf-parquet`, `portal-ms-indeks`, `portal-ms-brakujace`) | **ok. 26 GB** | Odtwarzalne z orzeczenia.ms.gov.pl, sn.pl, uzp.gov.pl, CELLAR, HUDOC, ipo.trybunal.gov.pl. Skrypty pobrania są w `katalogowanie/pobieranie-*` i wchodzą do kopii kodu. Treść potrzebna budowie siedzi w wykazie v4 i w korpusie — obie rzeczy skopiowane. `sn-p2-uzupelnienia` dodatkowo jest **w trakcie rsync** z 4 VPS, więc kopia i tak byłaby urwana. |
| `uslugi/indeksy/lex.sqlite` (+ `-wal`) | 3,8 GB | Indeks toru dosłownego usługi zapytań, **przebudowywany z bazy** przez `katalogowanie/tor_doslowny.py`. W chwili kopii był aktywnie zapisywany — kopia pliku SQLite w trakcie zapisu jest bezwartościowa. |
| `/danaco/bazy-danych/postgresql-18/lex` — katalog danych | 24 GB | Kopia logiczna (`pg_dump`) zastępuje fizyczną i jest odporna na zmianę wersji serwera. Kopia fizyczna (`pg_basebackup`) — patrz rozdz. 6. |
| `/danaco/bazy-danych/wal-archiwum` | 51 GB | **Bezużyteczny bez kopii bazowej, która by go kotwiczył** — patrz rozdz. 6 „Ryzyko miejsca”. |
| Katalogi `__pycache__`, `.ruff_cache`, `.mypy_cache`, `.pytest_cache` | — | Wytwór narzędzi. |
| `zrodla/wyciag/*` poza wymienionymi | — | To **dowiązania symboliczne** do nowego drzewa `01-…06-`/`90-` (decyzja 36). Pakowane bez rozwijania — inaczej każdy plik wszedłby dwa razy. |

**Razem pominięte świadomie: ok. 437 GB z 463 GB drzewa źródeł.** Wszystko to jest
odtwarzalne pobraniem, a przy 300 GB wolnego miejsca kopia tego materiału fizycznie
się nie mieści i nie miałaby sensu.

## 4. Status zrzutu bazy

| Pole | Wartość |
|---|---|
| Znacznik | `baza/W-TRAKCIE-BUDOWY.txt` — `tak` = migawka w trakcie ładowania, `nie` = zrzut po ciszy |
| Postać | katalogowa (`--format=directory`), kompresja `zstd:3`, `--jobs 8` |
| Spis zawartości | `baza/SPIS-ZRZUTU.txt` (`pg_restore --list`) — sprawdzenie, że zrzut jest czytelny |
| Liczby produkcji | `baza/LICZBY-PRODUKCJI.tsv` — tabela, szacunek wierszy, rozmiar; do porównania po odtworzeniu |
| Dziennik `pg_dump` | `baza/pg_dump-proba-N.log` |

Skrypt sam czeka na ciszę: `pg_dump` startuje dopiero, gdy przez zadany czas
w `pg_stat_activity` nie ma czynnego zapytania spoza usługi odczytu **i** nie biegnie
żaden proces `baza/ladowanie/*.py` ani `wstaw_89.py`. Po upływie `CZEKAJ_MAX` zrzut
powstaje mimo wszystko i jest oznaczony jako migawka w trakcie budowy. Żadnego cudzego
procesu skrypt nie zatrzymuje i żadnego nie omija.

**W tym pokoleniu cisza nie nadeszła.** Między 03:32 a 03:43 najdłuższe okno ciszy
trwało 40 sekund: równolegle pracowali agenci rozdz. 10–11 (`wspolne.indeks`),
walidacji rozdz. 15, segmentacji N6 i klasyfikacji `eli-T`. Czekanie do skutku nie
miało widoków na powodzenie, więc zrzut sporządzono świadomie jako **migawkę w trakcie
budowy** (`baza/W-TRAKCIE-BUDOWY.txt` = `tak`).

**Sam zrzut wyszedł czysto.** Trwał 6 sekund (dane były w pamięci podręcznej),
`pg_restore --list` czyta 401 pozycji, wszystkie **32 tabele** mają blok `TABLE DATA`,
a liczby wierszy w plikach zrzutu zgadzają się **co do sztuki** z produkcją — sprawdzone
na ośmiu tabelach od 106 do 12,6 mln wierszy:

| Tabela | Wierszy w zrzucie | Wierszy w produkcji |
|---|---:|---:|
| `wspolne.sad` | 396 | 396 |
| `pismiennictwo.publikacja` | 106 | 106 |
| `akty.akt` | 155 039 | 155 039 |
| `pismiennictwo.teza` | 887 679 | 887 679 |
| `orzecznictwo.orzeczenie` | 2 871 304 | 2 871 304 |
| `pismiennictwo.linia_orzeczenie` | 4 842 045 | 4 842 045 |
| `wspolne.indeks` | 4 897 088 | 4 897 088 |
| `orzecznictwo.powolanie` | 12 661 002 | 12 661 002 |

(Licząc wiersze wprost z pliku `<nr>.dat.zst` dodaj poprawkę −3: plik COPY ma nagłówek
i terminator `\.`.) 980 MB przy 24 GB katalogu danych to nie brak danych — katalog
danych to w większości indeksy i rozdęcie po `TRUNCATE`/`INSERT`, a `zstd:3` na tym
materiale daje kilkunastokrotny zysk.

**Do czego taki zrzut służy:** do odtworzenia stanu prac, gdyby klaster padł — schematy,
dane już wczytane, słowniki, rejestr numerów. **Do czego nie służy:** nie jest bazą
odebraną wedle rozdz. 18 planu i nie wolno go publikować jako produktu. Zrzut jest
spójny sam w sobie, ale **budowa się na nim nie kończy** — rozdz. 10–11 dopisywały
numery i indeksy w trakcie, więc kolejne etapy dołożą wierszy, których w zrzucie nie ma.

**Drugie pokolenie jest obowiązkowe** — po zakończeniu ładowania i po zielonej
walidacji (`dokumentacja/WALIDACJA-BAZY.md`):

```bash
cd /danaco/projekty/danaco-lex
nohup ./baza/kopia/kopia_zapasowa.sh wszystko > dzienniki/kopia-zapasowa-2.log 2>&1 &
```

**Zanim ktokolwiek uruchomi zrzut, niech uprzedzi zespół.** Na czas `pg_dump`
zakładany jest `ACCESS SHARE` na wszystkich tabelach: `INSERT`, `UPDATE`, `DELETE`
i `CREATE INDEX` idą swoim trybem, ale `ALTER TABLE`, `DROP` i `TRUNCATE` **czekają
w kolejce do końca zrzutu**, a za nimi ustawia się wszystko inne.

## 5. Jak odtworzyć — krok po kroku

### 5.1 Przygotowanie

```bash
POKOLENIE=/danaco/kopie/danaco-lex/20260915T0330Z
cd "$POKOLENIE" && sha256sum --check SUMY.sha256 | grep -v ': OK$'   # ma nic nie wypisać
. /danaco/programy/postgresql-18/srodowisko.sh
```

### 5.2 Baza `lex`

```bash
# 1. Role klastra — tylko na świeżym klastrze. Kanoniczną drogą jest skrypt z repozytorium
#    (baza/zaloz_baze.sh → baza/schematy/00_baza_i_role.sql), bo on nadaje hasło lex_odczyt.
#    baza/role-klastra.sql jest zapisem stanu do wglądu (rola lex_budowa jest superużytkownikiem,
#    więc zrzut jest pełny, z hasłami w postaci SCRAM) — sprawdź baza/role-klastra.err.
psql -h 127.0.0.1 -U postgres -f "$POKOLENIE/baza/role-klastra.sql"

# 2. Pusta baza docelowa. NIE odtwarzaj na działającą bazę `lex` — użyj nowej nazwy.
createdb -h 127.0.0.1 -U postgres -O lex_budowa lex_odtworzona

# 3. Odtworzenie równoległe. Dodaj --no-owner --no-privileges, gdy role nazywają się inaczej.
#    Dziennik idzie na partycję danych, nie na dysk systemowy (decyzja 18).
pg_restore -h 127.0.0.1 -U lex_budowa -d lex_odtworzona --jobs 8 --verbose \
  "$POKOLENIE/baza/lex-dump" \
  2> "/danaco/kopie/danaco-lex/odtworzenie-$(date -u +%Y%m%dT%H%M%SZ).log"
```

Rozszerzenia (`pg_trgm`, `unaccent`, słownik polszczyzny) są w zrzucie jako
`CREATE EXTENSION`; muszą być dostępne w klastrze docelowym — instaluje je
`baza/schematy/01_rozszerzenia.sql` i `baza/przygotuj_slownik_polski.sh`
(oba w `kod-i-dokumentacja.tar.zst`).

### 5.3 Sprawdzenie odtworzenia

Plan rozdz. 15 wymaga „odtworzenia do katalogu tymczasowego i `SELECT count(*)` z trzech
tabel zgodnych z produkcją”. Robi to jeden skrypt — odtwarza **cały schemat** (dowód, że
DDL zrzutu jest kompletny) oraz **dane trzech tabel kontrolnych**, porównuje liczby
z produkcją i kasuje bazę tymczasową:

```bash
./baza/kopia/sprawdz_odtworzenie.sh /danaco/kopie/danaco-lex/20260915T0330Z
# wynik: <pokolenie>/baza/SPRAWDZENIE-ODTWORZENIA.txt
# ZOSTAW=1 zostawia bazę lex_kopia_test do obejrzenia
# TABLICE="akty.akt akty.jednostka orzecznictwo.orzeczenie" zmienia zestaw kontrolny
```

**Wynik dla tego pokolenia (15.09.2026 03:45):** schemat odtworzył się w całości —
**32 tabele, zero ostrzeżeń i błędów**; dane trzech tabel kontrolnych zgodne z produkcją
co do wiersza:

| Tabela | Z kopii | Z produkcji | |
|---|---:|---:|---|
| `akty.akt` | 155 039 | 155 039 | zgodne |
| `wspolne.sad` | 396 | 396 | zgodne |
| `pismiennictwo.publikacja` | 106 | 106 | zgodne |

Przy migawce w trakcie budowy rozbieżność liczb wobec produkcji byłaby dopuszczalna
(produkcja rośnie po zrzucie) — tu jej nie było, bo te trzy tabele były już domknięte.
Skrypt odtwarza dane z `--disable-triggers`: pojedyncza tabela ma klucze obce do tabel,
których przy sprawdzeniu nie odtwarzamy. Poniżej to samo ręcznie:

```bash
# Liczby z odtworzonej bazy zestaw z LICZBY-PRODUKCJI.tsv z chwili kopii.
psql -h 127.0.0.1 -U lex_budowa -d lex_odtworzona -X -A -F$'\t' -t -c "
  select n.nspname||'.'||c.relname, c.reltuples::bigint
    from pg_class c join pg_namespace n on n.oid = c.relnamespace
   where c.relkind = 'r' and n.nspname not in ('pg_catalog','information_schema')
   order by 1" > /danaco/kopie/danaco-lex/liczby-odtworzone.tsv

# Trzy tabele kontrolne wedle rozdz. 15 planu — liczby dokładne, nie szacunek.
psql -h 127.0.0.1 -U lex_budowa -d lex_odtworzona -X -c "
  select 'akty.akt', count(*) from akty.akt
  union all select 'akty.jednostka', count(*) from akty.jednostka
  union all select 'orzecznictwo.orzeczenie', count(*) from orzecznictwo.orzeczenie"
```

### 5.4 Kolekcje Qdrant

```bash
Q=http://127.0.0.1:6333
for K in lex_przepisy lex_akty; do
  PLIK=$(ls "$POKOLENIE"/qdrant/$K-*.snapshot)
  curl -X POST "$Q/collections/$K/snapshots/upload?priority=snapshot" \
       -H 'Content-Type:multipart/form-data' -F "snapshot=@$PLIK"
done
curl -s "$Q/collections/lex_przepisy" | python3 -m json.tool | grep points_count   # 56 742
curl -s "$Q/collections/lex_akty"     | python3 -m json.tool | grep points_count   # 155 039
```

Odtworzenie kolekcji o istniejącej nazwie **nadpisuje** ją. Gdy kolekcja ma zostać
obok, użyj nazwy docelowej w URL-u (`/collections/<nowa>/snapshots/upload`).
Opis kolekcji z chwili kopii leży w `qdrant/<nazwa>-opis.json`.

### 5.5 Kod, dokumentacja, źródła

```bash
mkdir -p /danaco/odtworzenie && cd /danaco/odtworzenie
tar --extract --zstd --file "$POKOLENIE/kod-i-dokumentacja.tar.zst"        # repozytorium z historią gita
for A in "$POKOLENIE"/zrodla-nieodtwarzalne/*.tar.zst; do
  tar --extract --zstd --file "$A"                                        # ścieżki względne: zrodla/…, bazy/robocze/…
done
```

Archiwa niosą ścieżki **względne wobec korzenia projektu**, więc rozpakowane w katalogu
projektu odtwarzają drzewo w miejscu. Dowiązania zgodności ze starych ścieżek
`zrodla/wyciag/...` odtwarza `katalogowanie/czyszczenie/drzewo-przeniesienia.log`
(w kopii kodu) — albo można je pominąć, bo kanoniczne są ścieżki `01-…06-`/`90-`.

### 5.6 Czego po odtworzeniu brakuje i skąd to dobrać

| Brak | Skąd |
|---|---|
| Pobrania surowe aktów (411 GB) | `katalogowanie/pobieranie-akty-lokalne/`, ELI/ISAP `api.sejm.gov.pl`, dzienniki wojewódzkie |
| Pobrania surowe orzeczeń (26 GB) | `katalogowanie/pobieranie-sn-p2/`, `pobieranie-sokik/`, `pobieranie-mp/`, `pobieranie-etpcz/`, `pobieranie-interpretacje-2022/` |
| `uslugi/indeksy/lex.sqlite` | `katalogowanie/tor_doslowny.py` — przebudowa z odtworzonej bazy |
| Indeksy GIN/GiST bazy | są w zrzucie; `pg_restore --jobs` odbudowuje je przy odtwarzaniu |

## 6. Ryzyko miejsca i archiwum WAL

| Pole | Stan na 15.09.2026 03:30 |
|---|---|
| `/danaco` | 937 GB całości, ok. 300 GB wolnego po kopii |
| `zrodla/` | 463 GB (w tym 414 GB akty, z czego 302 GB prawo miejscowe) |
| Katalog danych PostgreSQL | 24 GB |
| **`/danaco/bazy-danych/wal-archiwum`** | **36 GB o 03:05 → 50 GB o 03:29 → 55 GB o 03:35; przyrost rzędu 30 GB/h przy ładowaniu, 3 183 segmenty po 16 MB** |

`archive_mode` jest włączony (`archive_command` kopiuje segmenty do
`/danaco/bazy-danych/wal-archiwum`), ale:

1. **Nie ma kopii bazowej, która kotwiczyłaby to archiwum.** Bez `pg_basebackup`
   sprzed najstarszego zachowanego segmentu odtworzenie do punktu w czasie jest
   niewykonalne — archiwum w obecnej postaci nie daje nic.
2. **Nic go nie sprząta.** Przy dzisiejszym tempie ładowania archiwum zjada rzędu
   30 GB na godzinę i przy 300 GB wolnego wyczerpuje dysk w kilkanaście godzin
   ciągłej pracy. Gdy `archive_command` przestanie się udawać z braku miejsca,
   PostgreSQL **wstrzyma zapis** — ładowanie stanie.

**Do rozstrzygnięcia przez Operatora (nie robię tego sam — to nie mój etap i trwa
cudze ładowanie):** albo (a) `pg_basebackup` do `/danaco/bazy-danych/kopie/` i po nim
przycięcie archiwum do segmentów nowszych niż kopia, albo (b) wyłączenie
`archive_mode` na czas budowy i włączenie go dopiero po publikacji. Wariant (b) jest
tańszy: w trakcie budowy PITR i tak nie ma sensu, bo stan bazy jest tymczasowy,
a kopia logiczna z tego dokumentu zabezpiecza to, co trzeba.

## 7. Pokolenia i powtórzenie biegu

Plan przewiduje **dwa pokolenia** kopii (rozdz. 16: 39 GB na pokolenie, 78 GB razem).
Pokolenie to katalog `/danaco/kopie/danaco-lex/<stempel UTC>/`; starszego nie kasuje
się automatycznie — usuwa je Operator po sprawdzeniu nowszego.

```bash
cd /danaco/projekty/danaco-lex
nohup ./baza/kopia/kopia_zapasowa.sh wszystko > dzienniki/kopia-zapasowa.log 2>&1 &

# Pojedynczy etap w istniejącym pokoleniu:
KOPIA_STEMPEL=20260915T0330Z ./baza/kopia/kopia_zapasowa.sh baza
```

| Zmienna | Domyślnie | Do czego |
|---|---|---|
| `KOPIA_KORZEN` | `/danaco/kopie/danaco-lex` | korzeń pokoleń |
| `KOPIA_STEMPEL` | bieżący czas UTC | dopisanie etapu do istniejącego pokolenia |
| `MIN_WOLNE_GB` | `80` | próg, poniżej którego etap się nie zaczyna (kod wyjścia 3) |
| `CZEKAJ_MAX` / `CISZA_SEK` | `14400` / `300` | oczekiwanie na ciszę ładowania przed `pg_dump` |
| `PG_ZADAN` | `8` | równoległość `pg_dump` i `pg_restore` |
| `ZSTD_POZIOM` / `ZSTD_WATKI` | `3` / `6` | kompresja archiwów |

Każdy etap sprawdza wolne miejsce **przed startem** i przerywa z kodem 3, gdy go brakuje
(decyzja 18: nic nie trafia na dysk systemowy — korzeń kopii leży na partycji danych).
Błędy lądują w `BLEDY.txt` w korzeniu pokolenia; pusty plik znaczy bieg bez usterek.

---
name: DRZEWO-PROJEKTU
description: Układ katalogów repozytorium DanacoLex — przeznaczenie każdego katalogu i zasady zapisu
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: obowiązujący
---

# Układ katalogów

Repozytorium mieszka w `/danaco/projekty/danaco-lex` na serwerze `danaco-server`.
Zdalna kopia: `git@github.com:DanacoGroup/DanacoLex.git`, gałąź `main`.

## Zasada nadrzędna

**Nic nie trafia na dysk systemowy.** Partycja `/` ma 9,6 GB i jest w 72 % zajęta.
Cały materiał, wszystkie wytwory, bufory budowy i katalogi danych usług idą na partycję
danych — do `/danaco/programy` albo tutaj, do katalogu projektu.

## Katalogi

| Katalog | Przeznaczenie | W repozytorium |
|---|---|---|
| `dokumentacja/` | opracowania, metryki, decyzje projektowe | tak |
| `zrodla/` | materiał źródłowy: akty, orzeczenia, komentarze, tezy, linie, wzory, instytucje | **nie** — 64 GB, 2,3 mln plików |
| `pozyskiwanie/` | pobieracze źródeł, jeden katalog na źródło | tak |
| `katalogowanie/` | taksonomia, przypisanie gałęzi prawa, rozstrzyganie tożsamości | tak |
| `weryfikacja/` | kontrola treści, dat, sygnatur i kompletności | tak |
| `indeksacja/` | etykiety tematyczne, fragmentowanie, wektory | tak |
| `bazy/` | schematy i migracje baz składowych; **pliki baz nie wchodzą do repozytorium** | kod tak, dane nie |
| `api/` | usługa zapytań | tak |
| `repozytorium/` | drzewa nawigacji do ręcznego przeglądania | tak |
| `kontrola/` | zestaw kontrolny trafności, bramki jakości | tak |

## `zrodla/` — układ materiału

```
zrodla/
  akty-prawne/
    eli-sejm-html/        API ELI Sejmu, HTML — 39 109 plików, 7,1 GB
    eli-sejm-pdf/         API ELI Sejmu, PDF z tekstem i metadanymi — 57 837 plików, 14 GB
    eli-rejestr/          wykaz pozycji rejestru
    archiwum-rtf/         archiwum RTF Danaco — 371 aktów
    wersje-tekstow/       wersje tekstów jednolitych — 2 145 plików
    przepisane/           akty przepisane ze skanów — 1 129 plików
  orzeczenia/
    standardyprawa/            1 944 379 orzeczeń
    archiwum-rtf-danaco/       800 237 orzeczeń, 27 paczek
    portal-ms-brakujace/       35 321 orzeczeń — jeszcze nie w bazie
    sn-biuletyny/              biuletyny Sądu Najwyższego, PDF
    bez-pliku-zrodlowego/      432 475 wypisów treści z bazy, układ rok/miesiąc
    standardyprawa-z-bazy/     1 773 379 wypisów treści z bazy
  komentarze/             legalis · dostawy-lex · inne · z-bazy
  tezy-urzedowe/
  linie-orzecznicze/
  wzory-pism/
  instytucje/             instytucje.db · wykazy · dane-zrodlowe
  autotezy-gpu/           13 160 orzeczeń — surowiec do bramki pokrycia cytatem
  autotezy/               tezy z biegów wcześniejszych
  baza-lex/               lex.db 106 GiB — baza produkcyjna jako materiał wyjściowy
```

## `zrodla/baza-lex/` — baza produkcyjna jako materiał

Migawka `lex.db` z `danaco-data`, pobrana 14.09.2026: **114 168 696 832 B**, rozmiar
zgodny ze źródłem co do bajta. Plik źródłowy nie był zapisywany od 02:33 tego dnia —
rygiel przebudowy zatrzymał pisarzy — więc migawka jest spójna. Kontrola liczb wobec
produkcji: 43 004 akty, 982 284 artykuły, 3 181 383 orzeczenia, 3 378 komentarzy,
1 115 linii orzeczniczych — wszystkie zgodne. Struktura: 101 tabel i widoków, 67 indeksów.

Baza jest tu **materiałem wyjściowym, nie podstawą nowej bazy**. Dwa katalogi wypisów
(`standardyprawa-z-bazy`, `bez-pliku-zrodlowego` — razem 2,07 mln plików) powstały
wcześniej właśnie z niej i odtwarzamy je u siebie zamiast ciągnąć przez wolumen sieciowy,
który oddaje 48 MB/s wobec 754 MB/s dysku, na którym leży baza.

## Czego tu nie ma

Ze starego drzewa `danaco-data` **nie przenosimy kodu**: ani modułów, ani skryptów,
ani luster repozytoriów, ani kryteriów odbioru. Przenoszony jest wyłącznie materiał
źródłowy — treść aktów, orzeczeń, komentarzy, tez i wykazów instytucji. Stary kod
niesie stary model danych i wady, które ta przebudowa ma usunąć.

## Zasady zapisu

1. Materiał źródłowy jest **niezmienny**. Poprawki powstają jako osobne wytwory, nigdy
   przez nadpisanie pliku źródłowego.
2. Pliki baz, indeksy i wektory nie wchodzą do repozytorium — wyklucza je `.gitignore`.
3. Sekrety trzymane są w `~/.sekrety`, nigdy w katalogu projektu.
4. Kasowanie wewnątrz `/danaco/projekty` przechodzi przez kosz projektu
   (`/danaco/kosz/danaco-lex`), opróżniany po 30 dniach.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

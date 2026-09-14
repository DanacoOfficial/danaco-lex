# DanacoLex

Baza prawa polskiego budowana od nowa: akty prawne z pełnym wersjonowaniem, orzecznictwo
z podziałem na sądy i gałęzie prawa, komentarze i linie orzecznicze — działająca zarazem
jako wyszukiwarka i jako repozytorium do ręcznego przeglądania.

## Stan na 14.09.2026

| Warstwa | Stan |
|---|---|
| Materiał źródłowy | **447 581 plików, 51,4 GB** — akty, orzeczenia, komentarze, tezy, instytucje |
| Wyciąg z bazy zastanej | **34 919 331 wierszy** w 584 plikach JSONL |
| Orzeczenia | **3 181 383 pełne teksty**, podzielone na 12 organów i roczniki |
| Gałąź prawa przy orzeczeniach | przypisana dla **97 %** (baza zastana miała 34 %) |
| Konkretny sąd przy orzeczeniu | **88 %** przypięte do jednostki z rejestru instytucji |
| Akty | **43 006 plików treści**, 982 284 jednostki redakcyjne |
| Taksonomia sądownictwa | 396 sądów, 2 191 wydziałów, 10 074 obszary właściwości |

## Układ katalogów

| Katalog | Zawartość |
|---|---|
| `zrodla/` | materiał źródłowy, poza repozytorium — w każdym podkatalogu `METRYKA.md` z aktualnymi liczbami |
| `stara-baza/` | migawka bazy zastanej i paczki przenosin — materiał odniesienia, poza repozytorium |
| `dokumentacja/` | ustalenia z pomiarów, badania źródeł, plan budowy |
| `pozyskiwanie/` | pobieracze źródeł, po katalogu na źródło |
| `katalogowanie/` | taksonomia, przypisanie gałęzi prawa, segregacja |
| `weryfikacja/` | kontrola treści, dat, sygnatur, kompletności |
| `indeksacja/` | etykiety tematyczne, fragmentowanie, wektory |
| `bazy/` | schematy baz składowych |
| `repozytorium/` | drzewa nawigacji |
| `kontrola/` | bramki jakości |

## Zasada nadrzędna

**Nic nie trafia na dysk systemowy.** Partycja główna ma 9,6 GB i jest w 72 % zajęta.
Cały materiał, wytwory i katalogi danych usług idą na partycję danych.

## Gdzie zacząć czytanie

1. `dokumentacja/PLAN-BUDOWY.md` — plan i kolejność prac
2. `dokumentacja/STAN-ZEBRANEGO-MATERIALU.md` — co zebrano i co ustalono
3. `dokumentacja/WYNIKI-SEGREGACJI.md` — co powstało z rozebrania bazy zastanej
4. `dokumentacja/DRZEWO-PROJEKTU.md` — układ katalogów i zasady zapisu

Danaco Core CRS v1.1.0 / © Danaco Holding Group

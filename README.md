# DanacoLex

Baza prawa polskiego: akty prawne z pełnym wersjonowaniem, orzecznictwo z podziałem na sądy
i gałęzie prawa, komentarze i linie orzecznicze — działająca zarazem jako wyszukiwarka
i jako repozytorium do ręcznego przeglądania.

Połączenia: PostgreSQL `127.0.0.1:5432` (baza `lex`), Qdrant `127.0.0.1:6333`,
usługa zapytań `127.0.0.1:8713`.

## Układ katalogów

W katalogu projektu stoją wyłącznie cztery rzeczy: źródła bazy (z ich ewidencją), to, co bazę buduje,
to, co bazę utrzymuje na produkcji, i to, co bazę obsługuje. Nic poza tym.

| Katalog | Zawartość |
|---|---|
| `zrodla/` | **jedyne miejsce materiału źródłowego**, wyłącznie `.txt`: `akty`, `orzeczenia`, `komentarze`, `linie-orzecznicze`, `interpretacje-podatkowe`, `wzory-pism`, `pismiennictwo`, `kwarantanna`; spis w `ewidencja/DRZEWO.md` |
| `ewidencja/` | wykazy, metryki i dzienniki pochodzenia składu — wszystko, co opisuje `zrodla/`, a nie jest dokumentem |
| `pozyskiwanie/` | pobieracze źródeł, po katalogu na źródło — odtwarzają `zrodla/` |
| `baza/` | **budowa bazy**: `schematy/`, `ladowanie/`, `segmentacja/`, `wektory/`, `indeksy/`, `naprawy/`, `walidacja/`, `kopia/`, `konfiguracja/` |
| `bazy-danych/` | **dane produkcyjne**: klaster PostgreSQL, skład Qdranta, archiwum WAL, migawki, kopie, sekrety |
| `produkcja/` | utrzymanie produkcji: `silniki/` (obieg aktualizacji), `jednostki/` (odpisy systemd), `konfiguracja/`, `aktualizacje/` |
| `uslugi/` | **komponenty obsługujące bazę**: `zapytania/` (usługa :8713), `repozytorium/` (drzewa nawigacji, PDF), `indeksy/` (indeks toru dosłownego) |
| `most/` | most API nad bazą — ścieżka wkompilowana w jednostki systemd, nie przenosić |
| `dokumentacja/` | aktualna dokumentacja bazy i wyniki pomiarów architektury |
| `dzienniki/` | cel zapisu dzienników biegów — zawartość poza repozytorium |

### Co powstaje przy budowie

`baza/dane-posrednie/` to wejście silnika segmentacji i ładowarek — TSV i JSONL
liczone z bazy i ze źródeł. **Katalog jest dziś pusty**: 2,1 GB wyników sprzątnięto
18.09.2026, bo w całości odtwarza się z `zrodla/` i z bazy. Ręcznie ułożone warstwy
poprawek do tego nie należą i leżą w repozytorium (`baza/segmentacja/skroty/`).

## Wejście na produkcję

Układ obowiązujący: robocze → przedsionek → produkcja. Zmiana nigdy nie idzie wprost
na produkcję; wejście to przestawienie wskaźnika (przemianowanie schematu, alias kolekcji),
nie przepisanie danych. Pełne brzmienie w `CLAUDE.md`.

## Zasada nadrzędna

**Nic nie trafia na dysk systemowy.** Cały materiał, wytwory i katalogi danych usług
leżą na partycji danych, w katalogu projektu.

## Gdzie zacząć czytanie

1. `CLAUDE.md` — zasady pracy nad bazą i wejścia na produkcję
2. `dokumentacja/PLAN-DOMKNIECIA-LEX-v3.md` — plan i kolejność prac
3. `dokumentacja/REJESTR-LUK.md` — co w bazie jest niedomknięte
4. `dokumentacja/WALIDACJA-BAZY.md` — stan sprawdzeń
5. `ewidencja/DRZEWO.md` — spis materiału źródłowego

Danaco Core CRS v1.1.0 / © Danaco Holding Group

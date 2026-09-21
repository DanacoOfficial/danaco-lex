# DanacoLex

Baza prawa polskiego: akty prawne z pełnym wersjonowaniem, orzecznictwo z podziałem na sądy
i gałęzie prawa, komentarze i linie orzecznicze — działająca zarazem jako wyszukiwarka
i jako repozytorium do ręcznego przeglądania.

Połączenia: PostgreSQL `127.0.0.1:5432` (baza `lex`), Qdrant `127.0.0.1:6333`,
usługa zapytań `127.0.0.1:8713`.

## Układ katalogów

W katalogu projektu stoją wyłącznie cztery rzeczy: biblioteka źródeł, to, co bazę buduje,
to, co bazę utrzymuje na produkcji, i to, co bazę obsługuje. Nic poza tym — wyniki biegów
idą poza projekt, a ślad zmian trzyma git i `CHANGELOG.md`.

| Katalog | Zawartość |
|---|---|
| `zrodla_biblioteka/` | **jedyne miejsce materiału źródłowego**, wyłącznie `.txt`, jeden dokument = jeden plik: `akty`, `orzeczenia`, `interpretacje-podatkowe`, `komentarze`, `linie-orzecznicze`, `wzory-pism`, `pismiennictwo`. Zasady, układ i spis braków: `zrodla_biblioteka/README.md` |
| `baza/` | **budowa bazy**: `schematy/`, `segmentacja/`, `normy/`, `biblioteka/`, `wektory/`, `indeksy/`, `czyszczenie/`, `walidacja/`, `kopia/`, `konfiguracja/`, `narzedzia-tekstu/`, `naprawy/` |
| `bazy-danych/` | **dane produkcyjne**: klaster PostgreSQL, skład Qdranta, archiwum WAL, kopia bazy, sekrety |
| `produkcja/` | utrzymanie produkcji: `silniki/` (obieg aktualizacji), `bramka/` (wskaźnik trafień — warunek wejścia), `jednostki/` (odpisy systemd), `konfiguracja/`, `aktualizacje/` |
| `uslugi/` | usługa zapytań na :8713 (`zapytania/`) |
| `most/` | most API nad bazą — ścieżka wkompilowana w jednostki systemd, nie przenosić |
| `kontrola/` | pomiary: umowa biblioteki, skład aktów, drzewo, zgodność z bazą, oznaczenia jednostek, rozjazd organu, strażnik źródeł, rejestr luk |
| `dokumentacja/` | reguły obowiązujące, projekt docelowy i wiedza o materiale |

### Co powstaje przy budowie

Ładowarki i silnik segmentacji liczą pliki pośrednie (TSV, JSONL) w katalogu roboczym
poza projektem — ścieżkę podaje `baza/miejsca.py`. W całości odtwarzają się z biblioteki
i z bazy. Ręcznie ułożone warstwy poprawek do tego nie należą i leżą w repozytorium
(`baza/segmentacja/skroty/`).

### Odwołania do napraw w opisach

Opisy w `dokumentacja/` powołują się na biegi naprawcze (`baza/naprawy/<nr>_*.py`).
Katalogu `baza/naprawy` w projekcie nie ma: naprawa jest jednorazowa — po wykonaniu
schodzi, a jej kod zostaje w historii gita, razem z opisem w `CHANGELOG.md`. Powołanie
w opisie znaczy więc „tak to zrobiono", nie „to można uruchomić".

    git log --diff-filter=D --name-only -- 'baza/naprawy/*'   # kiedy i co zdjęto
    git show <commit>:baza/naprawy/<plik>                     # treść biegu

## Wejście na produkcję

Układ obowiązujący: robocze → przedsionek → produkcja. Zmiana nigdy nie idzie wprost
na produkcję; wejście to przestawienie wskaźnika (przemianowanie schematu, alias kolekcji),
nie przepisanie danych. Pełne brzmienie w `CLAUDE.md`.

## Zasada nadrzędna

**Nic nie trafia na dysk systemowy.** Cały materiał, wytwory i katalogi danych usług
leżą na partycji danych, w katalogu projektu.

## Gdzie zacząć czytanie

1. `CLAUDE.md` — zasady pracy nad bazą i wejścia na produkcję
2. `zrodla_biblioteka/README.md` — zasady biblioteki, układ gałęzi i spis braków
3. `CHANGELOG.md` — co zrobiono i kiedy
4. `dokumentacja/ZRODLA-ZAMKNIECIE-I-UKLAD.md` — stan źródeł i czego brakuje
5. `dokumentacja/REJESTR-LUK.md` — co w bazie jest niedomknięte
6. `dokumentacja/DRZEWO-BIBLIOTEKI.md` — spis materiału źródłowego

Danaco Core CRS v1.1.0 / © Danaco Holding Group

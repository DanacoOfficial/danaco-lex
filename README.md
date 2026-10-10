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
| `zrodla_biblioteka/` | **jedyne miejsce materiału źródłowego**, wyłącznie `.txt`, jeden dokument = jeden plik: `akty`, `orzeczenia`, `interpretacje-podatkowe`, `komentarze`, `linie-orzecznicze`, `wzory-pism`, `pismiennictwo`. Zasady, układ i spis braków: `zrodla_biblioteka/README.md`. Zawartość zarządzana przez biegi biblioteki (agenci projektu). |
| `baza/` | **budowa bazy**: `schematy/`, `segmentacja/`, `normy/`, `biblioteka/`, `wektory/`, `indeksy/`, `czyszczenie/`, `walidacja/`, `kopia/`, `konfiguracja/`, `narzedzia-tekstu/`, `naprawy/`. Zawartość zarządzana przez git (repozytorium projektu). |
| `bazy-danych/` | **dane produkcyjne**: klaster PostgreSQL, skład Qdranta, archiwum WAL, kopia bazy, sekrety |
| `produkcja/` | utrzymanie produkcji: `silniki/` (obieg aktualizacji), `bramka/` (wskaźnik trafień — warunek wejścia), `jednostki/` (odpisy systemd), `konfiguracja/`, `aktualizacje/`. Zawartość zarządzana przez git (repozytorium projektu). |
| `uslugi/` | usługa zapytań na :8713 (`zapytania/`). Zawartość zarządzana przez git (repozytorium projektu). |
| `most/` | most API nad bazą — ścieżka wkompilowana w jednostki systemd, nie przenosić. Zawartość zarządzana przez git (repozytorium projektu). |
| `kontrola/` | pomiary: umowa biblioteki, skład aktów, drzewo, zgodność z bazą, oznaczenia jednostek, rozjazd organu, strażnik źródeł, rejestr luk |
| `dokumentacja/` | reguły obowiązujące, projekt docelowy i wiedza o materiale. Zawartość zarządzana przez git (repozytorium projektu). |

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

## Cel
Projekt bazy prawa DanacoLex: biblioteka źródeł, budowa i utrzymanie bazy (PostgreSQL, Qdrant) oraz usługi, które ją obsługują. Szczegóły układu wyżej, w rozdziale „Układ katalogów”.

## Kto korzysta
Usługi `danaco-lex-zapytania`, `danaco-lex-api`, `danaco-lex-asystent`, `danaco-lex-repo`, mosty LEX, `danaco-postgresql-18`, kontener `qdrant`; właściciel i agenci prowadzący budowę bazy.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis | admin | tak |
| `CLAUDE.md` | zasady pracy agentów w projekcie, stan zabezpieczeń bazy | admin | tak |
| `CHANGELOG.md` | dziennik zmian bazy i napraw (historia) | agenci projektu | tak |
| `LICENSE` | licencja kodu projektu | admin | tak |
| `.git/` | repozytorium kodu projektu (GitHub DanacoGroup/danaco-lex). Zawartość zarządzana przez git. | admin | tak |
| `.gitignore` | wykluczenia repozytorium: biblioteka, dane, biegi, środowiska | admin | tak |
| `.github/` | przepływy GitHub Actions (`workflows/claude.yml`). Zawartość zarządzana przez git. | admin | tak |
| `.claude/` | ustawienia projektu dla Claude Code (`settings.json`, `settings.local.json`, blokada zadań). Zawartość zarządzana przez Claude Code. | Claude Code | nie |
| `.danaco/` | stan pracy agentów: `zadanie-w-toku.json`, `skrzynka.pozycja`, `.klucz` (klucz skrzynki, sekret). Zawartość zarządzana przez agentów projektu. | agenci projektu | nie |
| `.venv-lex/` | środowisko Pythona skryptów budowy bazy (`baza/segmentacja`) i obiegu aktualizacji (`produkcja/jednostki/danaco-lex-aktualizacja.service`, `produkcja/silniki`). Zawartość zarządzana przez venv. | przeprowadzka | tak |
| `zrodla_biblioteka/` | biblioteka źródeł `.txt` (jedyne miejsce materiału źródłowego); opis w `zrodla_biblioteka/README.md`. Zawartość zarządzana przez biegi biblioteki (agenci projektu). | agenci projektu | tak |
| `zrodla-surowe/`, `zrodla-uzupelnienie-z-archiwum-vps-2026-09/`, `zrodla-oryginaly-sprzed-napraw-2026-09/` | materiał surowy, uzupełnienia z archiwum VPS i kopie plików biblioteki sprzed napraw (droga cofnięcia napraw — nie czyścić); opisy w ich `README.md`. Zawartość zarządzana przez agentów projektu (materiał źródłowy). | agenci projektu | tak |
| `autotezy-gpu/` | tezy wygenerowane na maszynach GPU we wrześniu 2026 (`AUTOTEZY-GPU.md`). Zawartość zarządzana przez agentów projektu (materiał źródłowy). | agenci projektu | tak |
| `baza/` | budowa bazy: schematy, segmentacja, normy, wektory, indeksy, walidacja, kopia, konfiguracja. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `bazy-danych/` | dane produkcyjne: klaster PostgreSQL, skład Qdranta, sekrety, archiwum WAL, kopie. Zawartość zarządzana przez PostgreSQL i Qdrant. | przeprowadzka | tak |
| `kopie-bazy-lex/` | kopie bazy LEX do zachowania; opis w `kopie-bazy-lex/README.md`. Zawartość zarządzana przez administratora (kopie bazy). | admin | tak |
| `produkcja/` | utrzymanie produkcji: silniki aktualizacji, bramka, odpisy jednostek, aktualizacje. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `uslugi/` | usługa zapytań (`zapytania/`, 127.0.0.1:8713) i moduły wspólne. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `most/` | API LEX v2 (127.0.0.1:8761), repozytorium prawa (127.0.0.1:8015), mosty MCP; ścieżka w jednostkach systemd. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `lex-zapytania/` | środowisko Pythona (`srodowisko/`) i modele (`modele/`) usługi `danaco-lex-zapytania`. Zawartość zarządzana przez venv i pobieranie modeli. | przeprowadzka | tak |
| `environments/` | dane środowiska produkcyjnego usług LEX (`production/asystent`, `production/embedder`). Zawartość zarządzana przez usługi LEX. | przeprowadzka | tak |
| `lustra-repozytoriow/` | lustra bare repozytoriów bazy LEX i instytucji (`REPOZYTORIA.md`). Zawartość zarządzana przez git. | admin | tak |
| `biegi/` | wyniki biegów ładowarek, segmentacji i pomiarów poza gitem (`$DANACO_LEX_ROBOCZE`). Zawartość zarządzana przez biegi projektu. | agenci projektu | nie |
| `dokumentacja/` | reguły, decyzje Operatora, projekt docelowy. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |

## Sprzątanie
Wyniki biegów (`biegi/`) odtwarzają się z biblioteki i bazy, poza kopiami sprzed napraw. Kopie bazy i lustra kasuje się wyłącznie decyzją właściciela, przez kosz.

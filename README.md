<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.png">
  <img src=".github/assets/banner.png" alt="Danaco LEX" width="100%">
</picture>
</p>

> **About.** Danaco LEX: Polish law database — versioned legal acts, case law and commentaries as a RAG search engine. Part of [Danaco Official](https://github.com/DanacoOfficial), owned by Danaco Holding Group sp. z o.o. The documentation below is written in Polish.

# DanacoLex

Baza prawa polskiego: akty prawne z pełnym wersjonowaniem, orzecznictwo z podziałem na sądy
i gałęzie prawa, komentarze i linie orzecznicze — działająca zarazem jako wyszukiwarka
i jako repozytorium do ręcznego przeglądania.

Połączenia: PostgreSQL `127.0.0.1:5432` (baza `lex`), Qdrant `127.0.0.1:6333`,
usługa zapytań `127.0.0.1:8713`, API LEX `127.0.0.1:8761`, repozytorium prawa `127.0.0.1:8015`.

## Układ monorepo (P11, 14.10.2026)

Jedno repozytorium projektu `danaco-lex` (LEX i wchłonięty LEX.pl, wariant W1). Kod LEX leży w `services/lex/` z
dotychczasowym układem wewnętrznym (`baza/`, `most/`, `uslugi/`, `produkcja/`, `assistant/`) — ścieżki względne
(`KORZEN = parents[N]`) i pakiety Pythona działają bez zmian; w opisach niżej `baza/…` znaczy `services/lex/baza/…`.

| Katalog | Zawartość | Skąd |
|---|---|---|
| `services/lex/` | baza, API LEX v2 i mosty MCP (`most/`), usługa zapytań (`uslugi/`), silniki produkcji, asystent | dawny korzeń repozytorium; asystent z `environments/production/asystent/app` |
| `services/lex-pl/{accounts,accounts-site,search-service}` | usługi danaco-lex.pl | repozytorium `danaco-lex-pl/repositories/konta` (historia scalona) |
| `apps/lex-pl/site/` | witryna danaco-lex.pl (Next.js) | `danaco-lex-pl/repositories/witryna/budowa/witryna` (historia scalona) |
| `tools/lex-pl/site/` | kontrola języka witryny | `danaco-lex-pl/repositories/witryna/budowa` |
| `docs/lex/`, `docs/lex-pl/` | dokumentacja LEX, materiały projektowe witryny, opisy dawnego projektu danaco-lex-pl | `dokumentacja/`, `witryna/budowa/danaco-lex`, korzeń `danaco-lex-pl` |
| `deploy/` | przepis wydania (`release.conf`, `steps/`, `systemd/` — jednostki instaluje `deploy/steps/activate`) | P11 |

Wydanie: `sudo danaco-managed-deploy --project /danaco-server/danaco-projects/danaco-lex --stage staging --ref <gałąź>`,
potem `--stage production --release <data>-<skrót>`. Usługi działają z `environments/production/current` (wydanie
tylko do odczytu); dane w `environments/production/{data,databases}`; środowiska Pythona w
`/danaco-server/danaco-services/runtimes/{venv-lex,venv-lex-query,venv-lex-updates}` (S-7 B). Gałęzie dawnych
repozytoriów LEX.pl: `archive/lex-pl-*/*`.

## Stan

- Biblioteka źródeł (5 453 127 plików `.txt`) jest w naprawie — zgodność plików ze źródłami
  wydawców nie jest jeszcze potwierdzona.
- Baza powstaje od nowa z biblioteki. Do tego czasu usługi pracują na niepełnej bazie i ich
  wyników nie należy traktować jako miarodajnych (`uslugi/UWAGA-NIEPELNA-BAZA.md`).
- Kopii bazy nie ma, archiwizacja WAL jest wyłączona — `CLAUDE.md`, rozdział „Stan zabezpieczeń”.

## Układ katalogów

W katalogu projektu stoją wyłącznie cztery rzeczy: biblioteka źródeł, to, co bazę buduje,
to, co bazę utrzymuje na produkcji, i to, co bazę obsługuje. Wyniki biegów idą poza projekt,
a ślad zmian trzyma git i `CHANGELOG.md`.

- `zrodla_biblioteka/` — **jedyne miejsce materiału źródłowego**, wyłącznie `.txt`, jeden dokument
  = jeden plik: `akty`, `orzeczenia`, `interpretacje-podatkowe`, `komentarze`, `linie-orzecznicze`,
  `wzory-pism`, `pismiennictwo`. Zasady, układ i spis braków: `zrodla_biblioteka/README.md`.
  Treść biblioteki jest poza gitem (`.gitignore`); w repozytorium stoi tylko jej opis.
- `baza/` — **budowa bazy**:
  - `schematy/` — tabele i schematy PostgreSQL, zakładane przez `zaloz_baze.sh`,
  - `segmentacja/` — rozbiór aktów na jednostki redakcyjne, rozwiązywanie skrótów, tor dosłowny,
  - `normy/` — rozbiór normy tezy do jednostek aktu,
  - `wektory/` — wektory BGE-M3 (ONNX), kolekcje Qdranta i ich kontrola,
  - `indeksy/` — numery DanacoLex i indeksy btree,
  - `walidacja/` — sprawdzenia po założeniu bazy,
  - `kopia/` — kopia zapasowa, sprawdzenie odtworzenia, przycinanie archiwum WAL,
  - `konfiguracja/` — nastawy serwera i dostęp do klastra,
  - pliki: `zaloz_baze.sh` (założenie bazy), `nazwy_galezi.py` (skrót publikatora → katalog biblioteki),
    `skladanie_tekstu_jednolitego.py`, `POLACZENIE.md` (jak połączyć się z bazą).
- `environments/production/databases/` projektu (poza repozytorium) — **dane produkcyjne**: klaster PostgreSQL
  (`postgresql-18/{lex,socket}`), skład Qdranta (`qdrant/`), archiwum WAL (`wal-archive/`) i kopie (`backups/`);
  sekrety w `/etc/danaco/secrets/danaco-lex/` (P11, O62).
- `produkcja/` — utrzymanie produkcji: `silniki/` (obieg aktualizacji z drogą odwrotu),
  `bramka/` (wskaźnik trafień — warunek wejścia), `jednostki/` (odpisy jednostek systemd),
  `aktualizacje/`.
- `uslugi/` — usługa zapytań na :8713 (`zapytania/`).
- `most/` — API LEX v2 (:8761), repozytorium prawa dla e-kancelarii (:8015) i mosty MCP;
  ścieżka wkompilowana w jednostki systemd — nie przenosić.
- `dokumentacja/` — reguły obowiązujące, decyzje Operatora, projekt docelowy i wiedza o materiale.

### Wyniki biegów

Ładowarki, segmentacja i pomiary piszą wykazy (TSV, JSONL) poza gitem, w katalogu biegów
`biegi/` projektu (`/danaco-server/danaco-projects/danaco-lex/biegi`, od przeprowadzki katalogów 05.10.2026;
inną ścieżkę podaje zmienna `$DANACO_LEX_WORK_DIR`, `baza/miejsca.py`). W całości odtwarzają się
z biblioteki i z bazy. Wyjątek: w tym samym katalogu leżą kopie plików biblioteki sprzed każdej
zmiany (`zdjete/<data>-<powód>/`; od 07.10.2026 dotychczasowe kopie w `zrodla-oryginaly-sprzed-napraw-2026-09/`) — to jedyna droga cofnięcia napraw biblioteki,
tego katalogu nie czyścić. Ręcznie ułożone warstwy poprawek leżą w repozytorium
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
leżą na partycji danych (`/danaco-server/danaco-projects`) — w katalogu projektu albo w katalogu biegów.

## Gdzie zacząć czytanie

1. `CLAUDE.md` — zasady pracy nad bazą i wejścia na produkcję
2. `zrodla_biblioteka/README.md` — zasady biblioteki, układ gałęzi i spis braków
3. `CHANGELOG.md` — co zrobiono i kiedy
4. `dokumentacja/DECYZJE-OPERATORA.md` — rejestr decyzji Operatora
5. `dokumentacja/ZRODLA-ZAMKNIECIE-I-UKLAD.md` — stan źródeł i czego brakuje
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
| `/danaco-server/danaco-services/runtimes/venv-lex-updates/app` | środowisko Pythona skryptów budowy bazy (`services/lex/baza/segmentacja`) i obiegu aktualizacji (`services/lex/produkcja/jednostki/danaco-lex-aktualizacja.service`, `services/lex/produkcja/silniki`); S-7 B. Zawartość zarządzana przez venv. | P11 | tak |
| `zrodla_biblioteka/` | biblioteka źródeł `.txt` (jedyne miejsce materiału źródłowego); opis w `zrodla_biblioteka/README.md`. Zawartość zarządzana przez biegi biblioteki (agenci projektu). | agenci projektu | tak |
| `zrodla-surowe/`, `zrodla-uzupelnienie-z-archiwum-vps-2026-09/`, `zrodla-oryginaly-sprzed-napraw-2026-09/` | materiał surowy, uzupełnienia z archiwum VPS i kopie plików biblioteki sprzed napraw (droga cofnięcia napraw — nie czyścić); opisy w ich `README.md`. Zawartość zarządzana przez agentów projektu (materiał źródłowy). | agenci projektu | tak |
| `autotezy-gpu/` | tezy wygenerowane na maszynach GPU we wrześniu 2026 (`AUTOTEZY-GPU.md`). Zawartość zarządzana przez agentów projektu (materiał źródłowy). | agenci projektu | tak |
| `baza/` | budowa bazy: schematy, segmentacja, normy, wektory, indeksy, walidacja, kopia, konfiguracja. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `environments/production/databases/` (projekt) | dane produkcyjne: klaster PostgreSQL, skład Qdranta, archiwum WAL, kopie; sekrety w `/etc/danaco/secrets/danaco-lex/`. Zawartość zarządzana przez PostgreSQL i Qdrant. | P11 | tak |
| `kopie-bazy-lex/` | kopie bazy LEX do zachowania; opis w `kopie-bazy-lex/README.md`. Zawartość zarządzana przez administratora (kopie bazy). | admin | tak |
| `produkcja/` | utrzymanie produkcji: silniki aktualizacji, bramka, odpisy jednostek, aktualizacje. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `uslugi/` | usługa zapytań (`zapytania/`, 127.0.0.1:8713) i moduły wspólne. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `most/` | API LEX v2 (127.0.0.1:8761), repozytorium prawa (127.0.0.1:8015), mosty MCP; ścieżka w jednostkach systemd. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |
| `lex-zapytania/` | środowisko Pythona (`srodowisko/`) i modele (`modele/`) usługi `danaco-lex-zapytania`. Zawartość zarządzana przez venv i pobieranie modeli. | przeprowadzka | tak |
| `environments/` | dane środowiska produkcyjnego usług LEX (`production/asystent`, `production/embedder`). Zawartość zarządzana przez usługi LEX. | przeprowadzka | tak |
| `lustra-repozytoriow/` | lustra bare repozytoriów bazy LEX i instytucji (`REPOZYTORIA.md`). Zawartość zarządzana przez git. | admin | tak |
| `biegi/` | wyniki biegów ładowarek, segmentacji i pomiarów poza gitem (`$DANACO_LEX_WORK_DIR`). Zawartość zarządzana przez biegi projektu. | agenci projektu | nie |
| `dokumentacja/` | reguły, decyzje Operatora, projekt docelowy. Zawartość zarządzana przez git (repozytorium projektu). | agenci projektu | tak |

## Sprzątanie
Wyniki biegów (`biegi/`) odtwarzają się z biblioteki i bazy, poza kopiami sprzed napraw. Kopie bazy i lustra kasuje się wyłącznie decyzją właściciela, przez kosz.

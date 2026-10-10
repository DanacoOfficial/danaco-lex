# danaco-lex

## Gdzie co leży

Wszystko, co należy do danaco-lex, leży pod `/danaco-server/danaco-projects/danaco-lex`. Poza projektem nie
zakładaj katalogów tego projektu — Operator kasuje to, co nie stoi u swojego właściciela.

| Zasób | Ścieżka |
|---|---|
| Biblioteka źródeł — majątek, **wyłącznie `.txt`**, jeden dokument = jeden plik | `zrodla_biblioteka/` (opis: jej `README.md`) |
| Ślad zmian | git i `CHANGELOG.md` — katalogu z rejestrami nie ma (21.09.2026) |
| Klaster PostgreSQL (baza `lex`) | `bazy-danych/postgresql-18` |
| Skład wektorowy Qdranta | `bazy-danych/qdrant/storage` |
| Archiwum WAL | `bazy-danych/wal-archiwum` |
| Kopie zapasowe (cel skryptu) | `bazy-danych/kopie` |
| Hasła i tokeny | `bazy-danych/sekrety` |
| Obieg aktualizacji | `produkcja/aktualizacje` |
| Odpisy jednostek systemd | `produkcja/jednostki` |

Układ biblioteki (ustalony 19.09.2026, katalogi publikatorów pełnymi nazwami od 21.09):
`akty/<publikator>/<rok>/<publikator>_<rok>_<pozycja>.txt` jak repozytorium wydawcy, bez zer
wiodących; `orzeczenia/<instancja>/<rok>/<sygnatura>_<data>_<DanacoLex>.txt` z metryczką,
`Teza:`, `Autoteza:`, `Treść:`; dalej `interpretacje-podatkowe/<rok>/`, `komentarze/<akt>/`,
`linie-orzecznicze/<dziedzina>/`, `wzory-pism/<zbiór>/`, `pismiennictwo/`. Podział wedle
dziedzin prawa niesie baza na usłudze, nie katalog. Pliku nie nadpisuje się w miejscu.
Przełożenie skrótu publikatora na nazwę katalogu: `baza/nazwy_galezi.py`. Zasady i spis
braków: `zrodla_biblioteka/README.md`.

Wyniki biegów (wykazy plik po pliku) nie leżą w projekcie — ścieżkę podaje `baza/miejsca.py`.
Kwarantanny ani katalogu z rejestrami nie ma: ślad zmian trzyma git i `CHANGELOG.md`.

Poza projektem zostają tylko rzeczy, których przenieść się nie da: prawdziwe jednostki systemd
w `/etc/systemd/system` (w projekcie są ich odpisy) oraz obraz Qdranta w składzie dockera.

Połączenia: PostgreSQL `127.0.0.1:5432`, Qdrant `127.0.0.1:6333`, usługa zapytań `:8713`.

## Wejście na produkcję

**Zmiana nigdy nie idzie wprost na produkcję.** Obowiązuje układ: robocze → przedsionek → produkcja,
z poprzednim pokoleniem stojącym obok jako droga odwrotu.

1. **Buduj obok, nie w miejscu.** W PostgreSQL w schemacie z przyrostkiem `_budowa` (mechanizm
   `DANACO_LEX_SCHEMATY`, sprawdzian: `baza/indeksy/testy/test_podmiana_schematow.py`).
   W Qdrancie w kolekcji z przyrostkiem wersji.
2. **Sprawdź w przedsionku**, zanim cokolwiek zobaczy produkcja. Warunek wejścia mierzy
   `produkcja/bramka/wskaznik_trafien.py` na zbiorze `produkcja/bramka/zapytania-D.jsonl`
   (149 zapytań z rozstrzygniętą odpowiedzią) — wskaźnik nowej warstwy nie może być gorszy.
3. **Wejście to przestawienie wskaźnika, nie przepisanie danych** — przemianowanie schematu
   w PostgreSQL, alias kolekcji w Qdrancie. Operacja ma być atomowa i odwracalna w sekundy.
4. **Nie kasuj poprzedniego pokolenia** zaraz po podmianie. Dopóki stoi, cofnięcie jest natychmiastowe.

Zakazane na żywej bazie: `ALTER TABLE ... GENERATED` i inne przepisania tabeli (zamykają ją na
kilkadziesiąt minut), `DROP`/`TRUNCATE` bez kopii, indeksy bez `CONCURRENTLY`.

## Stan zabezpieczeń

**Kopii bazy nie ma** (stan na 24.09.2026). Na polecenie Operatora z 24.09 kopia fizyczna
z 18.09 i archiwum WAL zeszły do kosza serwera, a archiwizacja WAL jest wyłączona
(`archive_command = '/bin/true'` w `bazy-danych/postgresql-18/lex/danaco-lex.conf`, przypomnienie
w komentarzu). Baza powstaje od nowa z biblioteki; archiwizację przywraca się razem z pierwszą
kopią nowej bazy (`baza/kopia/kopia_zapasowa.sh`). Kopii biblioteki źródeł nie robi się, dopóki
Operator nie zdecyduje po jej domknięciu. Żywa baza produkcyjna nie ma więc żadnej drogi
odwrotu — nie ruszaj jej zapisami.

**Migawek Qdranta nie ma.** Skasowano je 21.09.2026: obejmowały dwie kolekcje z siedmiu
i były sprzed przebudowy. Warstwa wektorowa idzie do policzenia od nowa (krótkie wektory),
więc migawka starej postaci niczego nie ratuje. Nową robi się przez
`POST /collections/<nazwa>/snapshots`, gdy kolekcja jest już warta zachowania.

## Praca równoległa

Nad tą bazą bywa naraz kilka sesji. Przed dłuższym biegiem sprawdź `pg_stat_activity`, a zmiany
schematu uzgodnij — dwie równoległe podmiany tego samego schematu kończą się stanem pośrednim.


## ⛔ Usługi wyszukiwania pracują na niepełnej bazie

`uslugi/` i `most/` stoją na materiale sprzed domknięcia źródeł (18.09.2026):
wektory pokrywają 5 % przepisów i 0 % orzecznictwa, indeksy pełnotekstowe GIN
skasowane. **Wyników tych usług nie traktować jako miarodajnych.** Po przebudowie
bazy oba silniki idą do napisania od nowa — wedle architektury Operatora: krótkie
wektory (numer artykułu, nazwa aktu, tytuł znaczeniowy osobno) i numer DanacoLex,
bez toru pełnotekstowego. Szczegóły: `uslugi/UWAGA-NIEPELNA-BAZA.md`.

**Tor pełnotekstowy jest zdjęty i nie wraca.** 18.09.2026 usunięto indeksy GIN,
skrypty toru, klasę `TorPelnotekstowy`, kolumnę `akty.brzmienie.tsv` i wyzwalacz
`brzmienie_tsv_odswiez`. Usługi odpowiadają torem wektorowym i dosłownym — zwracają
mniej niż przed zmianą i **tak ma być**. Zgłoszenie „czegoś brakuje, usługa działa
gorzej" nie jest podstawą do przywracania; podstawą byłby wyłącznie nowy pomiar na
`produkcja/bramka/zapytania-D.jsonl`. Liczby i pełne uzasadnienie:
`dokumentacja/WYSZUKIWANIE-ZALOZENIA-OPERATORA.md`, rozdział „Tor pełnotekstowy zdjęty".

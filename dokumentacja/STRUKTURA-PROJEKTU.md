# Struktura projektu danaco-lex

Mapa katalogów najwyższego poziomu: co w nich leży, kto je zapisuje, czy wchodzą
do repozytorium i czy da się je odtworzyć, gdyby przepadły.

Stan: 16.09.2026. Dokument opisowy — przy zmianie układu katalogów popraw go.

> **21.09.2026: ten opis jest częściowo nieaktualny.** Katalogi `pozyskiwanie/`,
> `katalogowanie/` i `weryfikacja/` zdjęto 18.09 po domknięciu źródeł. Dzisiejszy
> stan katalogów, odpowiedź na pytanie, gdzie czego szukać, oraz układ docelowy
> wzorowany na danaco-lex-instytucje: `dokumentacja/ZRODLA-ZAMKNIECIE-I-UKLAD.md`.
> Pomiar zamknięcia źródeł: `kontrola/zamkniecie_zrodel.py`, wynik
> `ewidencja/ZAMKNIECIE-ZRODEL.md`.

## Jak czytać tabelę

- **Majątek trwały** — gdyby przepadł, odtworzenie kosztuje tygodnie pracy albo
  jest niemożliwe. Wymaga kopii zapasowej.
- **Wytwór odtwarzalny** — powstaje z majątku trwałego biegiem kodu z repozytorium.
  Kopii nie wymaga; wymaga tego, żeby kod, który go wytworzył, był w gicie.

| Katalog | Co w nim jest | Kto zapisuje | W gicie | Charakter |
|---|---|---|---|---|
| `zrodla/` | Skład źródłowy, wyłącznie `.txt`: akty, orzeczenia, komentarze, linie, interpretacje, wzory | pozyskiwanie i katalogowanie | nie (ignorowany) | **majątek trwały** |
| `bazy-danych/` | Klaster PostgreSQL, skład Qdranta, migawki, archiwum WAL, kopie, sekrety. 60 GB | serwery baz danych | nie (ignorowany) | **majątek trwały** (dane) / wytwór (indeksy) |
| `baza/` | Kod budowy bazy: schematy SQL, ładowarki, segmentacja, naprawy, walidacja. Pod spodem `dane-posrednie/` — 5 GB TSV/JSONL | człowiek i agenci | kod tak, `dane-posrednie/` nie | kod: **trwały**; dane pośrednie: odtwarzalne |
| `pozyskiwanie/` | Pobieraczki źródeł: ELI Sejmu, TK, ETPCz, EurLex, akty lokalne, SN | człowiek i agenci | kod tak, bufory postępu nie | kod: **trwały** |
| `katalogowanie/` | Kod porządkowania i wzbogacania materiału: autotezy, deduplikacja, OCR aktów, korekty dat. Obok kodu 368 MB wyników biegów | agenci | kod i notatki tak, wyniki nie | kod: **trwały**; wyniki: odtwarzalne |
| `weryfikacja/` | Skrypty sprawdzające kompletność i zgodność wczytanego materiału | agenci | kod tak, wyniki biegów nie | kod: **trwały** |
| `kontrola/` | Pomiary jakości bazy: rejestr luk, wskaźnik trafień, normy tez | agenci | kod i opracowania tak, pomiary nie | kod: **trwały** |
| `uslugi/` | Usługa zapytań (:8713), repozytorium drzew i PDF, indeksy toru dosłownego (3,8 GB) | człowiek | kod tak, `indeksy/` nie | kod: **trwały**; indeksy: odtwarzalne |
| `produkcja/` | Warstwa produkcyjna: silniki aktualizacji, skrypty wdrożeniowe, **odpisy jednostek systemd**, odpisy konfiguracji serwerów | człowiek | tak (od 16.09.2026) | **trwały** — jedyny opis tego, co stoi na produkcji |
| `most/` | Klienty i mosty do API LEX używane przez inne projekty Danaco | człowiek | tak | **trwały** |
| `dokumentacja/` | Plany, decyzje Operatora, architektura docelowa, ten dokument | człowiek | tak | **trwały** |
| `ewidencja/` | Wykazy, metryki i dzienniki pochodzenia składu `zrodla/` (TSV, MD) | narzędzia składu | nie | **trwały** — opis majątku |
| `dzienniki/` | Dzienniki biegów i metryki uruchomień. 295 MB | wszystko, co biegnie | nie (poza `.gitkeep`) | artefakt uruchomieniowy |
| `.narzedzia/` | Lokalne środowiska i binaria pomocnicze (mamba, OCR) | instalacja | nie | odtwarzalny |

## Skład źródłowy: `zrodla/`

Majątek źródłowy projektu (ustalenia Operatora z 19.09.2026): **wyłącznie pliki `.txt`,
jeden dokument = jeden plik w jednym miejscu**. Z tego składu da się odtworzyć bazę od zera;
każda dana w bazie ma w nim swój pierwowzór.

| Katalog | Zawartość | Nazwa pliku |
|---|---|---|
| `akty/<publikator>/<rok>/` | akty prawne — gałęzie `DzU`, `MP`, `DzUrzWoj/<województwo>`, `DzUrzUE`, `DzUrzMin`, `DzUrzCentr`, `SamorzadZaw` | `DzU_1997_553.txt`, `DzUrzWoj-zachodniopomorskie_2025_1853.txt`, `DzUrzUE_2016_32016R0679.txt` |
| `orzeczenia/<instancja>/<rok>/` | orzeczenia z uzasadnieniem, tezami i autotezami; instancje: SN, SA, SO, SR, WSA, NSA, TK, KIO, TSUE, ETPCz, inne, szczebel nieustalony | `<sygnatura>_<data>_<DanacoLex>.txt` |
| `komentarze/<akt>/` | komentarze do przepisów | `art-<nr>_<autor>_<DanacoLex>.txt` |
| `linie-orzecznicze/<dziedzina>/` | linie orzecznicze redakcji | `<tytuł>_<DanacoLex>.txt` |
| `interpretacje-podatkowe/<rok>/` | interpretacje podatkowe i pisma Ministerstwa Finansów (1982–2016 z eureki, 2022–2026 z KIS) | `<sygnatura>_<data>_<DanacoLex>.txt`; eureka bez numeru DanacoLex — nadaje go wczytanie do bazy |
| `wzory-pism/` | wzory pism | `<nr>_<tytuł>.txt` |
| `pismiennictwo/` | pozostałe piśmiennictwo | — |
| `kwarantanna/` | pliki odłożone: wadliwe, zastąpione, cudze pod numerem pozycji | — |

Nazwa aktu to oznaczenie publikacyjne nadane przez wydawcę — nigdy nasze, bez zer wiodących.
Wykazy, metryki i dzienniki pochodzenia leżą poza składem, w `ewidencja/`
(np. `ewidencja/akty/POCHODZENIE-v2.tsv`, `ewidencja/DRZEWO.md`, `ewidencja/METRYKA-BAZY.md`).
Reguł składu aktów pilnuje `kontrola/kontrola_skladu.py`, drzewo opisuje
`kontrola/drzewo_zrodel.py`. Pełny opis: `dokumentacja/REPOZYTORIUM-PRAWA.md`.

Wszystko w `baza/` i `bazy-danych/` jest wytworem odtwarzalnym z tego składu.
Katalog `zrodla/poza-baza/` to materiał zastany kanałów pobierania, wycofywany po przeniesieniu
do składu (`ewidencja/PRZENIESIENIA-kanaly.tsv`).

## Zasada rozdziału kodu i danych

Do repozytorium wchodzą **kod, schematy, testy i dokumentacja**. Nie wchodzą wyniki
biegów: JSONL z tezami, TSV z wykazami, wyciągi OCR, bufory postępu, dzienniki.
Reguły spisane są w `.gitignore`; przy zakładaniu nowego katalogu roboczego dopisz
tam jego wytwory od razu, zanim urosną.

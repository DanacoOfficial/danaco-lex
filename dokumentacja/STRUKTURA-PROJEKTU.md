# Struktura projektu danaco-lex

Mapa katalogów najwyższego poziomu: co w nich leży, kto je zapisuje, czy wchodzą
do repozytorium i czy da się je odtworzyć, gdyby przepadły.

Stan: 16.09.2026. Dokument opisowy — przy zmianie układu katalogów popraw go.

## Jak czytać tabelę

- **Majątek trwały** — gdyby przepadł, odtworzenie kosztuje tygodnie pracy albo
  jest niemożliwe. Wymaga kopii zapasowej.
- **Wytwór odtwarzalny** — powstaje z majątku trwałego biegiem kodu z repozytorium.
  Kopii nie wymaga; wymaga tego, żeby kod, który go wytworzył, był w gicie.

| Katalog | Co w nim jest | Kto zapisuje | W gicie | Charakter |
|---|---|---|---|---|
| `zrodla/` | Materiał źródłowy: teksty aktów, orzecznictwo, tezy, komentarze. 568 GB | pozyskiwanie i katalogowanie | nie (ignorowany) | **majątek trwały** |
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
| `dzienniki/` | Dzienniki biegów i metryki uruchomień. 295 MB | wszystko, co biegnie | nie (poza `.gitkeep`) | artefakt uruchomieniowy |
| `.narzedzia/` | Lokalne środowiska i binaria pomocnicze (mamba, OCR) | instalacja | nie | odtwarzalny |

## Nowy skład źródłowy: `zrodla/00-tekst-jednolity/`

Powstaje docelowy skład materiału źródłowego: **jednolite pliki tekstowe aktów,
jeden akt = jeden plik**, ułożone po dziennikach publikacyjnych (`DU`, `DUW`, `MP`).
Obok leżą `POCHODZENIE.tsv` — skąd wzięto każdy plik — i `KWARANTANNA-DUW.tsv`,
wykaz pozycji odłożonych do rozstrzygnięcia.

Docelowo ma to być **jedyny majątek źródłowy**, na którym opiera się baza: wszystko
w `baza/` i `bazy-danych/` staje się wtedy wytworem odtwarzalnym z tego składu.
Pozostałe podkatalogi `zrodla/` (`akty-prawne/`, `orzeczenia/`, `wyciag/` i starsze
nazwy) to materiał zastany, z którego ten skład jest budowany — po domknięciu
przejścia podlegają wycofaniu.

## Zasada rozdziału kodu i danych

Do repozytorium wchodzą **kod, schematy, testy i dokumentacja**. Nie wchodzą wyniki
biegów: JSONL z tezami, TSV z wykazami, wyciągi OCR, bufory postępu, dzienniki.
Reguły spisane są w `.gitignore`; przy zakładaniu nowego katalogu roboczego dopisz
tam jego wytwory od razu, zanim urosną.

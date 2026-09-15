---
name: CZYSZCZENIE-DYSKU
description: Zweryfikowana lista kandydatow do usuniecia dla odzyskania miejsca na dysku /danaco
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: weryfikacja bez kasowania — kasuje Operator
---

# Czyszczenie dysku — lista zweryfikowana

Stan dysku `/danaco`: **937 GiB pojemnosci, 228 GiB wolnego (76% zajete)**. Projekt
`danaco-lex` zajmuje **~597 GiB**, z czego same zrodla `zrodla/` — **479 GiB**.

**Nic nie zostalo usuniete.** Ten dokument i plik
`katalogowanie/czyszczenie/lista-do-usuniecia.tsv` sa wylacznie propozycja. Decyzje
i kasowanie podejmuje Operator.

Zasada nadrzedna zachowana: **nie zaproponowano do usuniecia zadnego jedynego
egzemplarza zrodla** (skanow, tresci orzeczen, tekstow aktow) z `zrodla/`. Pozycje
lezace pod `zrodla/wyciag/naprawa/` to warstwa robocza/naprawcza (pochodna z `lex.db`),
nie material zrodlowy — mimo to oznaczono je wylacznie jako „do-decyzji" i opatrzono
ostrzezeniem.

## 1. Podsumowanie odzysku

| Poziom pewnosci | Liczba pozycji | Odzysk (GiB) | Odzysk (GB dziesietne) |
|---|---:|---:|---:|
| **pewne** | 16 | **0,16** | 0,17 |
| **do-decyzji** | 16 | **118,1** | 126,8 |
| **razem** | 32 | **118,3** | 127,0 |

Rozbicie „do-decyzji": migawka `lex.db` to **106,4 GiB** z tej sumy. Pozostale
pozycje „do-decyzji" bez migawki: **11,7 GiB**.

Dodatkowo (poza lista .tsv, bo wymaga rozstrzygniecia): niespojnie wersjonowane pary
w `zrodla/wyciag/naprawa/` daja **~3–4 GiB** mozliwego odzysku po ustaleniu, ktora
wersja jest biezaca (pkt 5).

## 2. Pewne — bezpieczne do usuniecia

Cache i pliki tymczasowe, w calosci odtwarzalne, poza sciezka wynikow.

| Sciezka | Rozmiar | Odtwarzalne | Powod |
|---|---:|---|---|
| `katalogowanie/ocr-akty/agent-05/formy.pkl` | 68,3 MiB | tak | cache slownika form OCR |
| `katalogowanie/ocr-akty/agent-10/formy.pkl` | 68,3 MiB | tak | cache slownika form OCR (inny sha niz 05, tez cache) |
| `katalogowanie/ocr-akty/luka-g5-strony/tmp` | 1,1 MiB | tak | osierocone strony PNG (ZASADY.md: kasowac po OCR) |
| `katalogowanie/ocr-akty/agent-0{2..8},10/tmp` | 0 | tak | puste katalogi tymczasowe (7 szt.) |
| `weryfikacja/akty-tresc/wynik/konwersja-biurowa/_profile` | 1,3 MiB | tak | jednorazowy profil LibreOffice |
| `weryfikacja/akty-tresc/wynik/konwersja-biurowa/_robocze` | 0 | tak | pusty katalog roboczy |
| `**/__pycache__` + `**/.ruff_cache` (208 kat.) | 21,8 MiB | tak | cache bajtkodu Pythona i ruff |
| `.narzedzia/**/_sysconfigdata*.py.orig` (2 szt.) | 0,2 MiB | tak | kopie .orig srodowisk Pythona |

**Razem pewne: ~0,16 GiB.** Odzysk jest maly — realne miejsce lezy w pozycjach
„do-decyzji".

## 3. Do-decyzji — duze pozycje odniesienia (stara-baza)

| Sciezka | Rozmiar | Odtwarzalne | Powod / uwaga |
|---|---:|---|---|
| `stara-baza/baza-lex-migawka-20260914/` (`lex.db`) | 106,4 GiB | nie w praktyce | Migawka lex.db z dnia przenosin. Tresc wyciagnieto do `zrodla/wyciag/`, ale `CZYM-TO-JEST.md` mowi „nie usuwac bez potrzeby": jedyny zapis stanu zastanego, uzywany do odtworzenia orzeczen bez pliku i tabel pominietych przez wyciag. **Najwiekszy pojedynczy odzysk — decyzja Operatora.** |
| `stara-baza/paczki-przenosin/` | 3,75 GiB | tak | Archiwum `zrodla.tar.zst.00/.01`. `UWAGA.md`: tresc **identyczna** z `zrodla/` (liczby plikow co do sztuki, sha256 zgodne na probie 11 plikow). Redundantne; zostaje tylko jako uporzadkowana paczka Operatora z sumami. |
| `stara-baza/warstwa-wektorowa/` | 2,56 GiB | tak (kosztownie) | Pochodny indeks faiss ivfpq + osadzenia npz + `lex_autorytet.db`. Przeliczalne z tresci, ale na CPU (brak GPU) drogie czasowo. |

`stara-baza/kod-konfiguracja/` (31 MiB, archiwum kodu i konfiguracji) — **zostawic**,
maly i unikalny.

## 4. Do-decyzji — dane robocze i posrednie

| Sciezka | Rozmiar | Odtwarzalne | Powod |
|---|---:|---|---|
| `weryfikacja/wynik/etap1-wyzsze/` | 2,52 GiB | tak | Posrednie wyniki etapu 1 skanu organow wyzszych (jsonl per sad x rok). Etapy dalsze zapisane, metryka dopieta do `naprawa/`. Odtwarzalne ponownym skanem. |
| `zrodla/wyciag/naprawa/weryfikacja-S3-S5/robocze/` | 0,91 GiB | czesciowo | Katalog roboczy weryfikacji S3–S5. Oryginaly poza nim (`RAPORT.md`). Pod `zrodla/` — potwierdzic. |
| `zrodla/wyciag/naprawa/N4-v1/` | 0,65 GiB | ? | Starsza iteracja naprawy N4 (patrz pkt 5 — ostrzezenie o wersjach). |
| `zrodla/wyciag/naprawa/N14-v1/` | 0,32 GiB | ? | Starsza iteracja naprawy N14. |
| `zrodla/wyciag/naprawa/N7-v1/` | 0,24 GiB | ? | Starsza iteracja naprawy N7. |
| `zrodla/wyciag/naprawa/akty-ujednolicone-v1/` | 0,16 GiB | ? | Starsza iteracja aktow ujednoliconych. |
| `zrodla/wyciag/naprawa/N15-v1/` | 0,12 GiB | ? | Starsza iteracja naprawy N15 (zawiera `robocze/`). |
| `zrodla/wyciag/naprawa/przepisy-daty.przed-poprawka-20260914.jsonl` | 0,12 GiB | tak | Kopia sprzed poprawki 14.09, zastapiona przez `przepisy-daty.jsonl`. Punkt cofniecia. |
| `zrodla/wyciag/naprawa/przepisy-daty.czesc-wersje.przed-poprawka-20260914.jsonl` | 0,11 GiB | tak | Jw., kopia sprzed poprawki. |
| `katalogowanie/autotezy/wyniki/` | 0,10 GiB | tak | Surowe wyniki autotez (613 plikow) zastapione przez `wyniki-poprawione/` (584). Surowe wg polecenia odtwarzalne (koszt: ponowna generacja modelem). |
| `katalogowanie/ocr-akty/agent-07/slowa.txt` | 60 MiB | tak | Posredni zrzut slow OCR; wynik wlasciwy w `zrodla/akty-prawne/eli-O-ocr`. |
| `katalogowanie/ocr-akty/agent-08/slowa.txt` | 51 MiB | tak | Jw. |
| `weryfikacja/akty-tresc/wynik/konwersja-biurowa/` (bez `_profile`/`_robocze`) | 64 MiB | tak | Tekst z konwersji LibreOffice, spozytkowany do `indeks-plikow.jsonl`. |

## 5. OSTRZEZENIE — niejednoznaczne wersje w `naprawa/` (poza lista .tsv)

W `zrodla/wyciag/naprawa/` naprzemiennie wystepuja pliki bazowe i wersjonowane, a
znaczniki czasu **przecza intuicji nazw**:

- `orzeczenia-wyzsze.jsonl` (2,0 GiB, 17:02) vs `orz-wyzsze-v2/orzeczenia-wyzsze.jsonl` (1,7 GiB, 20:19) — „v2" jest **nowsze** od pliku bazowego.
- `tezy-zebrane.jsonl` (1,2 GiB, 22:38) vs `tezy-zebrane-v2.jsonl` (1,2 GiB, 23:07) — „v2" nowsze.
- katalogi `-v1` (N4/N7/N14/N15/akty-ujednolicone) maja daty **z tego wieczora** (22:49–22:55), pozniejsze niz niektore „v2".

Wniosek: **nie da sie automatycznie rozstrzygnac, ktora wersja jest bieżąca.** Tych par
celowo **nie umieszczono** w `lista-do-usuniecia.tsv`. Po potwierdzeniu przez Operatora,
ktora strona kazdej pary jest martwa, mozliwy dodatkowy odzysk **~3–4 GiB**.

## 6. Czego swiadomie nie ruszano

- **`zrodla/akty-prawne/lokalne/` (323 GiB)** — skany aktow lokalnych wg wojewodztw; material zrodlowy, jedyny egzemplarz. Dominujacy konsument miejsca, ale swiety.
- **`zrodla/akty-prawne/eli-O/` (80 GiB), `eli-O-przed2002/` (1,6 GiB)** — skany PDF aktow O. Polecenie wskazywalo mozliwe duplikaty PDF (sha256) miedzy `eli-O` a `eli-O-przed2002`. Wg `ocr-akty/ZASADY.md` `eli-O-przed2002` to docelowy katalog pobran agentow OCR (akty sprzed 2002), a nie kopia `eli-O`; pełne porownanie sha256 na ~80 GiB nie zmiescilo sie w limicie czasu. **Rekomendacja: osobne zadanie deduplikacji sha256** — kasowac tylko przy pewnym trafieniu i tylko drugi egzemplarz.
- **`zrodla/orzeczenia/`, `zrodla/wyciag/` (poza `naprawa/`)** — tresci orzeczen i wyciag z bazy; zrodlo.
- Wielkie logi > 100 MiB — **nie znaleziono zadnego** (najwiekszy dziennik to KB).

## 7. Sposob weryfikacji

Rozmiary zmierzono `du -sb`/`du -sh`; wzorce znaleziono `find` (`*.bak *~ *.part *.tmp
*.partial *.pkl *.orig`, katalogi `kosz*/trash*/backup*/robocze/naprawa/tmp/*-v1`).
Kontekst przeczytano z `CZYM-TO-JEST.md`, `UWAGA.md`, `ZRODLA.md`, `ocr-akty/ZASADY.md`,
`weryfikacja-S3-S5/RAPORT.md` oraz dziennikow `weryfikacja/dziennik/`. Identycznosc
`formy.pkl` sprawdzono `sha256sum` (rozne — kazdy agent ma wlasny cache).

Danaco Core CRS v1.1.0 / © Danaco Holding Group

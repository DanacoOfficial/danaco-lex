---
name: STAN-ZEBRANEGO-MATERIALU
description: Co zebrano jako źródła do nowej bazy i co ustalono pomiarem — stan na 14.09.2026
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: stan bieżący
---

# Stan zebranego materiału i ustaleń

## 1. Materiał zebrany

### 1.1 Migawka bazy zastanej

`zrodla/baza-lex/lex.db` — **106 GiB**, pobrana z `danaco-data` w 7 min 56 s, rozmiar
zgodny co do bajta. Plik źródłowy nie był zapisywany od 02:33 tego dnia, więc migawka
jest spójna. Liczby zgodne z produkcją we wszystkich pięciu tabelach treści:

| Zasób | Liczba |
|---|---:|
| akty prawne | 43 004 |
| jednostki redakcyjne | 982 284 |
| orzeczenia | 3 181 383 |
| komentarze | 3 378 |
| linie orzecznicze | 1 115 |

Obok: `lex_autorytet.db` (rangi orzeczeń), `lex_linie_bufor.db`, dziennik WAL.

### 1.2 Materiał plikowy z `danaco-data`

**382 142 pliki, około 29 GB.** Pobieranie zakończone, kompletność sprawdzona wobec
spisu archiwum — zgodność co do pliku.

| Grupa | Plików | Rozmiar | Uwaga |
|---|---:|---|---|
| akty prawne | 102 363 | 20,6 GB | ELI HTML 39 109, ELI PDF 57 837, rejestr 2 142, wersje tekstów 2 145, przepisane ze skanów 1 129 |
| orzeczenia | 140 418 | 8,3 GB | w tym paczki: 462 pliki JSONL standardyprawa, 27 archiwów RTF, Portal MS podzielony po sądach i latach |
| komentarze | 4 618 | 154 MB | Legalis 1 210, dostawy LEX, treść z bazy |
| tezy urzędowe | 73 483 | 53 MB | |
| autotezy | 41 263 | 46 MB | |
| autotezy z maszyn GPU | 19 657 | 57 MB | **surowiec z potwierdzonymi halucynacjami** |
| linie orzecznicze | 1 115 | 14 MB | dokładnie tyle, ile wierszy w bazie |
| instytucje | 330 | 20 MB | baza sądów, prokuratur, komorników |
| wzory pism | 1 | 1,1 MB | |

### 1.3 Wyciąg z bazy — treść rozebrana na pliki

`zrodla/wyciag/` — **34 919 331 wierszy w 584 plikach JSONL, 11 GB**. Wszystkie liczby
zgodne z bazą źródłową.

| Grupa | Zawartość |
|---|---|
| `orzeczenia/` | **podzielone na 12 rodzajów organu, w każdym plik na rocznik** — 9,5 GB |
| `akty/` | akty, źródła, wersje, teksty jednolite, aliasy, struktura |
| `artykuly/` | 982 284 jednostki redakcyjne + 370 964 brzmienia historyczne |
| `powiazania/` | 17,4 mln powiązań orzeczenie–przepis, 6,4 mln cytowań, rangi, nazwy sądów |
| `pismiennictwo/` | komentarze, linie, powiązania linii, 89 360 autotez |
| `klauzule/` | 7 463 klauzule niedozwolone i ich powiązania |
| `taksonomia/` | drzewo sądownictwa i słowniki właściwości |

Podział orzeczeń, który już istnieje:

| Organ | Orzeczeń |
|---|---:|
| WSA | 1 802 498 |
| NSA | 445 968 |
| SN | 203 454 |
| **interpretacja** | **198 254** |
| SO | 160 855 |
| powszechny | 144 503 |
| SA | 94 238 |
| inny | 58 115 |
| SR | 37 105 |
| KIO | 22 094 |
| TK | 10 374 |
| TSUE | 3 925 |

### 1.4 Taksonomia sądownictwa

Z bazy instytucji, gotowa: **396 sądów** w 14 korzeniach drzewa (11 apelacyjnych,
47 okręgowych, 319 rejonowych, 16 wojewódzkich, 2 najwyższe), **2 191 wydziałów**
z właściwością rzeczową według słownika **26 pozycji**, **10 074 wpisy właściwości
miejscowej**, 416 prokuratur, 2 481 kancelarii komorniczych.

## 2. Co ustalono pomiarem

### 2.1 Orzeczenia dają się sklasyfikować — wbrew stanowi bazy

**Kod repertorium odczytuje się z sygnatury dla 98 % orzeczeń** (3 113 117 z 3 181 383,
603 różne kody). Baza zastana ma gałąź prawa przy 34 %. Pusta kolumna nie była brakiem
danych, tylko brakiem ich odczytania.

### 2.2 Wśród orzeczeń leży 198 254 pozycji, które orzeczeniami nie są

Kody `IPPB`, `IBPP`, `ILPB`, `IPPP`, `ILPP` mają organ `interpretacja` w 100 %
przypadków — to **interpretacje podatkowe Dyrektora KIS**. W nowej bazie muszą być
osobnym zbiorem.

### 2.3 Wersjonowania aktów w tej bazie praktycznie nie ma

| Miara | Wartość |
|---|---:|
| `wersja_do` wypełniona | **12 aktów z 43 004** |
| akty z historią brzmień jednostek | **287** (same kodeksy) |
| akty z jakimkolwiek śladem wersjonowania | 11 463 (26 %) |

Wymogu pełnego wersjonowania **nie da się spełnić z tej bazy** — trzeba je zbudować
z rejestru ELI Sejmu.

### 2.4 Liczba aktów jest zawyżona

Scalenie łańcuchów tekstów jednolitych: **43 004 pozycje to 35 446 rzeczywistych aktów**.
7 558 pozycji to kolejne brzmienia tego samego aktu leżące obok siebie jako osobne byty.
2 977 łańcuchów ma więcej niż jedną pozycję, najdłuższy ma 18.

### 2.5 Gałąź prawa przy aktach — cztery drogi wyprowadzenia

86 % aktów (37 030) nie ma gałęzi. Zmierzone drogi: dziedziczenie po akcie macierzystym,
łańcuchy tekstów jednolitych (9 672 pozycje), organ wydający rozporządzenie
(około 17 000 rozporządzeń resortowych), akt nowelizowany wydobyty z tytułu
(3 133 ustawy nowelizujące).

### 2.6 Kanały hurtowego pozyskania aktów

Zbadane i zmierzone. Najlepsze: **`nalegalu`** — 20 278 aktów w czystym Markdownie,
licencja CC0, pobranie 227 MB w 13 sekund. Uzupełniająco zrzut Parquet z 39 298 aktami,
ale **42,6 % jego treści pochodzi z OCR skanów i dla rocznika 2000 jest śmieciowa
w 98,9 %** — wchodzi więc jako warstwa metryki, nie treści.

**Żaden kanał hurtowy nie niesie historii wersji.** Jedyna droga to ELI, po akcie.

## 3. Czego jeszcze nie ma

- Słownika gałęzi prawa — propozycja dziesięciu gałęzi leży w osobnym dokumencie,
  wymaga rozstrzygnięcia.
- Wyników badania źródeł orzecznictwa polskiego i europejskiego — badanie w toku.
- Warstwy etykiet tematycznych i wektorów — to etap po ustaleniu słownika.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

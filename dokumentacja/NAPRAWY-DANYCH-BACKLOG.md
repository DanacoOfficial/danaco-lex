---
name: NAPRAWY-DANYCH-BACKLOG
description: Zaległe naprawy danych źródeł Danaco LEX — status, blokada, właściciel i gotowe polecenie dla każdej; kolejność względem trwającej budowy bazy
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: backlog — pozycje dla następnego przebiegu budowy, część czeka na decyzję Operatora
---

# Naprawy danych — backlog

Budowa bazy trwa (6 agentów, load ~13, PostgreSQL ładuje orzeczenia i piśmiennictwo). **Ciężkich
napraw nie uruchamiam w trakcie budowy** — konkurowałyby o I/O i CPU z ładowaniem i mogłyby je
zdestabilizować. Poniższe naprawy dają **lepszy następny przebieg**; każda ma gotowe polecenie i
odpala się po zakończeniu bieżącej budowy. Trzy pozycje czekają na decyzję Operatora.

| # | Naprawa | Stan | Blokada / właściciel | Gotowe działanie |
|---|---|---|---|---|
| 1 | Orzeczenia bez gałęzi prawa — **realnie 381 782** w v4 (13,3 %), nie 116 019 | **słownik NIE zatwierdzony (kontrola 15.09)** | `taksonomia-galezi-v2.json` to dobra taksonomia/metodyka, ale nie słownik wykonawczy: pokrywa ~16 % luki, ma 57 z 465 kodów repertorium, **brak mapy organ→gałąź** (organ = 62 % sygnału przypisania), metryki z innej migawki | dopracować słownik: (a) pełna mapa kod-repertorium→gałąź (465 kodów), (b) mapa organ→gałąź, (c) reguły wiodąca/poboczna + pole na gałęzie poboczne w wykazie, (d) metryki na v4. Potem przypisanie. Decyzja Operatora |
| 2 | Pełna segmentacja przepisów (był pilotaż 200) | **gotowe do biegu, po budowie** | I/O — koliduje z ładowaniem; wejście lepsze po #4 | `segmentuj_przepisy.py` na całości → `zrodla/02-przepisy/przepisy-v2/pelny/`; 982 284 jednostki |
| 3 | Parser nowelizacji nanosi 27,7 % | **zależne od #4 i #2** | wąskie gardło = jakość tekstu bazowego + segmentacja | po #4 (lepszy tekst) i #2 (lepsza segmentacja) ponowić `parser_nowelizacji.py` → `akty-ujednolicone-v2/` |
| 4 | Mapa zastąpień z 1 110 tekstów niezastosowana | **gotowe do biegu, po budowie** | odblokowuje #2 i #3 | zastosować `eli-uzupelnienia-2026-09-14/mapa-zastapien.jsonl` → nowy `akty-tekst-v3/` (bez nadpisywania) |
| 5 | eli-T: orzeczenia TK w tekstach jednolitych | **WYDZIELONE (15.09 03:34)** | pozostał jeden dług: filtr ładowacza aktów nie zna 320 z nich | Metoda rozstrzygnięta — **rejestr ELI (organ wydający + tytuł pozycji)**, nie sufiks nazwy i nie postać ELI (`texts[].type` = `T` dla wszystkich 13 444 plików). Ostatecznie: **1 725 orzeczeń TK, 93 pliki starej konwencji, 11 626 tekstów ujednoliconych**. Obie wcześniejsze liczby były błędne: S4 (1 121/380) liczyło 276 plików `*TK.doc` jako starą konwencję, bo jej wyrażenie nazwy ELI wymagało `.pdf`; klasyfikacja po sufiksie (1 397/118) nie widziała 320 orzeczeń TK pod sufiksem `L` ani 8 pod nazwą starej konwencji. Sprawdzone treścią 27 plików (Tika), zgodność 27/27. Przeniesione `mv` + dowiązania: TK → `zrodla/03-orzecznictwo/tk-eli-t/`, stara konwencja → `zrodla/01-akty-prawne/eli-T-stara-konwencja/`; log `katalogowanie/czyszczenie/s4-eli-t-przeniesienia.log` (1 818 ruchów, 0 błędów). Lista `S4-eli-t-klasyfikacja.jsonl` = wiersz na każdy z 13 444 plików, metryka `dzienniki/s4-eli-t-wydzielenie.json` |
| 5a | **318 aktów w bazie ma za tekst wyrok TK** | **DO NAPRAWY — dotyka bazy** | wymaga zgody agenta rozdz. 5; nie ruszam bazy | `baza/ladowanie/akty_tekst.py::wczytaj_filtr_s4` odsiewa 1 501 plików po `S4-wady-plikow.jsonl` i **nie zna 320 orzeczeń TK o sufiksie `L`** — 318 z nich weszło jako `postac='T'` do `bazy/robocze/akty/akty-tekst.jsonl`. Odwrotnie: filtr błędnie odsiewa 3 akty (`D20042533.zal.pdf`, `D20052104L.doc` — ustawa o finansach publicznych 2005, `M20050556L.doc`); te akurat dostały tekst z innej postaci, więc bez szkody. Poprawka: czytać `S4-eli-t-klasyfikacja.jsonl` (`do_wydzielenia == true`) zamiast wad S4, potem przeliczyć te 318 aktów. Ścieżka zapasowa po nazwach plików też jest zła — docstring twierdzi „te same 1 501”, daje 1 515 |
| 6 | Tablica klauzula–orzeczenie | **ZAMKNIĘTE technicznie (15.09) — osiągnięty sufit źródeł** | Korpus niesie 1 339 unikalnych sygnatur AmC, z czego 1 033 pokrywa się ze zbiorem klauzul — tablica ma 1 034. Dalsza normalizacja nic nie da: tych wyroków w korpusie nie ma. Portal publikuje z tego zakresu tylko apelacje SA (4 157 zapytań → 22 trafienia); UOKiK od 18.04.2026 zanonimizowany, nigdy bez pełnych treści | `klauzula_orzeczenia-v2.jsonl` (7 463): **z wyrokiem 1 693 klauzule (22,7 %) / 1 068 sygnatur**, bez wyroku 5 770 / 4 126. Budowa idempotentna, regresji 0. Naprawiono wadę etapu 1 (filtr bajtowy `XVII` wykluczał apelacje bez sprawdzenia). **Pozostała luka 4 126 tylko wnioskiem do SOKiK/archiwum — decyzja Operatora** |
| 7 | 446 autotez z błędem gałęzi bez zakotwiczenia | **wstrzymane (decyzja 35)** | regeneracja wymaga poda — decyzja 33 (koniec autotez) | paczka korekcyjna gotowa `autotezy/paczka-korekcyjna-galezi/`; oznaczone `do_ponownej_ekstrakcji`, poza publikacją |

## Kolejność po zakończeniu budowy
1. #4 (mapa zastąpień → `akty-tekst-v3`) — najpierw, bo lifuje #2 i #3.
2. #2 (pełna segmentacja) na tekstach po #4.
3. #3 (parser nowelizacji) na segmentacji po #2.
4. #5 (wydzielenie TK z eli-T) — niezależne, kiedykolwiek po budowie.

## Do rozstrzygnięcia przez Operatora
- **Słownik gałęzi prawa** (#1) — zatwierdzić `taksonomia-galezi-v2.json` albo wskazać własny.
- **Wyroki SOKiK/SA do klauzul** (#6) — zgoda na pobranie (77,4 % brakuje w korpusie).
- **Regeneracja 446 autotez** (#7) — wymaga uchylenia decyzji 33 i jednego poda (~kilka minut).

Danaco Core CRS v1.1.0 / © Danaco Holding Group

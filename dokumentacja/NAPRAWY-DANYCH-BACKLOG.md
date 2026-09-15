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
| 5 | eli-T: orzeczenia TK w tekstach jednolitych | **lista gotowa (15.09)** | fizyczne wydzielenie po budowie (loader aktów czyta eli-T) | lista: `90-poza-baza/weryfikacja-S3-S5/S4-eli-t-klasyfikacja.jsonl` — po sufiksie nazwy: **1 397 TK + 118 stara konwencja** (11 929 L). Rozbieżność z S4 (1 121 TK / 380 stara) — S4 parsował pełny ELI; przed `mv` uzgodnić metodę (sufiks vs ELI). Po budowie `mv` TK → `03-orzecznictwo/tk-eli-t/` + dowiązanie. Budowa i tak filtruje eli-T regułą z tablicy |
| 6 | Tablica klauzula–orzeczenie do przebudowy | **v2 zbudowana (15.09), częściowa** | XVII AmC (I instancja SOKiK) **niedostępne z publicznych źródeł** — Portal ma tylko apelacje SA (VI ACa), UOKiK od 18.04.2026 zanonimizowany bez treści | `klauzula_orzeczenia-v2.jsonl` (7 463; dopasowane po sygnaturze: korpus 1 034 + portal ~25, brak ~4 135). Dalej: **wniosek do SOKiK/archiwum** — decyzja Operatora. v1 (błędna) wykluczona z budowy |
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

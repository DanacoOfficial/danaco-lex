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
| 1 | Orzeczenia bez gałęzi prawa (381 782 w v4) | **ZAMKNIĘTE — słownik v3 ZATWIERDZONY (decyzja 46)** | — | `pomocnicze/slownik-galezi-v3.json` + `orzeczenia-galezie-v3.jsonl`: przypisane **321 211 = 84,13 %** luki, wykaz z gałęzią **97,89 %**, kolizji 0, trafność na próbie kontrolnej 0,99998. Zostaje 60 571: 58 938 to ~25 kodów spoza starej bazy (izby SN, SOKiK `AME`/`AMC`/`AMA`, `S`) — **~25 wierszy od eksperta domyka ok. 10 pkt proc.**; 516 NSA bez sygnatury (kod nieodtwarzalny). Wczytanie do bazy: agent rozdz. 6–7 po `danaco_id` |
| 2 | Pełna segmentacja przepisów (był pilotaż 200) | **BIEG WYKONANY 15.09 03:48 — wynik NIE jest wczytany. Wczytanie musi być SCALENIEM, nie podmianą** | decyzja Operatora + rozdz. 5 (`odmow_gdy_ktos_wisi`: 3 FK na `akty.akt`, 5 na `akty.jednostka`) | patrz analiza niżej |
| 3 | Parser nowelizacji nanosi 27,7 % | **zależne od #4 i #2** | wąskie gardło = jakość tekstu bazowego + segmentacja | po #4 (lepszy tekst) i #2 (lepsza segmentacja) ponowić `parser_nowelizacji.py` → `akty-ujednolicone-v2/` |
| 4 | Mapa zastąpień z 1 110 tekstów niezastosowana | **ZAMKNIĘTE 15.09 13:10 — była już zastosowana, wpis był nieaktualny** | — | Sprawdzone w bazie po `zrodlo_plik`: z 1 106 ELI mapy w bazie stoi 1 076, z czego **1 009 ma tekst wprost z `eli-uzupelnienia-2026-09-14`**, 66 z lepszego źródła (tekst jednolity ELI), **1 bez tekstu**. Podzbiór `N9-zaslepka` (752) — 752/752 z uzupełnień, mediana 4 329 znaków, zaślepek nie ma. Tekst wszedł biegiem poz. 5a (`akty_tekst_naprawa.py`, +956 aktów), a nie osobnym `akty-tekst-v3/`. **#2 i #3 są odblokowane** |
| 5 | eli-T: orzeczenia TK w tekstach jednolitych | **WYDZIELONE (15.09 03:34)** | pozostał jeden dług: filtr ładowacza aktów nie zna 320 z nich | Metoda rozstrzygnięta — **rejestr ELI (organ wydający + tytuł pozycji)**, nie sufiks nazwy i nie postać ELI (`texts[].type` = `T` dla wszystkich 13 444 plików). Ostatecznie: **1 725 orzeczeń TK, 93 pliki starej konwencji, 11 626 tekstów ujednoliconych**. Obie wcześniejsze liczby były błędne: S4 (1 121/380) liczyło 276 plików `*TK.doc` jako starą konwencję, bo jej wyrażenie nazwy ELI wymagało `.pdf`; klasyfikacja po sufiksie (1 397/118) nie widziała 320 orzeczeń TK pod sufiksem `L` ani 8 pod nazwą starej konwencji. Sprawdzone treścią 27 plików (Tika), zgodność 27/27. Przeniesione `mv` + dowiązania: TK → `zrodla/03-orzecznictwo/tk-eli-t/`, stara konwencja → `zrodla/01-akty-prawne/eli-T-stara-konwencja/`; log `katalogowanie/czyszczenie/s4-eli-t-przeniesienia.log` (1 818 ruchów, 0 błędów). Lista `S4-eli-t-klasyfikacja.jsonl` = wiersz na każdy z 13 444 plików, metryka `dzienniki/s4-eli-t-wydzielenie.json` |
| 5a | Filtr `eli-T` ładowacza aktów nie zna 320 orzeczeń TK o sufiksie `L` | **ZAMKNIĘTE 15.09 04:30 — poprawione i naniesione na bazę** | — | **Przesłanka „318 aktów ma za tekst CUDZY wyrok TK” okazała się nieprawdziwa** — sprawdzone treścią wszystkich 318: plik stoi pod adresem **tej samej pozycji**, którą ogłasza (318/318 zgodnych `D<rok><poz>` z adresem aktu), a 229 niesie własne „poz. N” w nagłówku. To orzeczenia TK ogłoszone w Dzienniku Ustaw, czyli **pozycje wykazu, których treścią jest właśnie to orzeczenie** (`DU/1990/158` = „Uchwała TK z 4 kwietnia 1990 r.”, `DU/1997/981` = „Wyrok TK z 25 listopada 1997 r. sygn. U 6/97”). Odsianie ich zabrałoby 318 aktom **poprawny** tekst. Poprawka poszła więc w drugą stronę: `wczytaj_filtr_eli_t()` czyta `S4-eli-t-klasyfikacja.jsonl` (`do_wydzielenia`, 1 818 plików), ale plik będący **własnym tekstem swojej pozycji** zostaje i dostaje wadę `tekst-z-eli-T-nie-tekst-jednolity` (1 318 aktów). Skutek: **+956 aktów, które dotąd nie miały żadnego tekstu**, i 44 akty z tekstem pełnym zamiast uciętego `O`. Trzy błędnie odsiewane pozycje przywrócone (bez skutku dla danych — każda ma bliźniaka `.pdf` albo tekst z innej postaci). Ścieżka zapasowa po nazwach plików usunięta (dawała 1 515, nie „te same 1 501”), docstring poprawiony |
| 6 | Tablica klauzula–orzeczenie | **ZAMKNIĘTE technicznie (15.09) — osiągnięty sufit źródeł** | Korpus niesie 1 339 unikalnych sygnatur AmC, z czego 1 033 pokrywa się ze zbiorem klauzul — tablica ma 1 034. Dalsza normalizacja nic nie da: tych wyroków w korpusie nie ma. Portal publikuje z tego zakresu tylko apelacje SA (4 157 zapytań → 22 trafienia); UOKiK od 18.04.2026 zanonimizowany, nigdy bez pełnych treści | `klauzula_orzeczenia-v2.jsonl` (7 463): **z wyrokiem 1 693 klauzule (22,7 %) / 1 068 sygnatur**, bez wyroku 5 770 / 4 126. Budowa idempotentna, regresji 0. Naprawiono wadę etapu 1 (filtr bajtowy `XVII` wykluczał apelacje bez sprawdzenia). **Pozostała luka 4 126 tylko wnioskiem do SOKiK/archiwum — decyzja Operatora** |
| 7 | 446 autotez z błędem gałęzi bez zakotwiczenia | **wstrzymane (decyzja 35)** | regeneracja wymaga poda — decyzja 33 (koniec autotez) | paczka korekcyjna gotowa `autotezy/paczka-korekcyjna-galezi/`; oznaczone `do_ponownej_ekstrakcji`, poza publikacją |
| 8 | Imienniki: 7 645 jednostek wisi pod aktem-imiennikiem w `akty.jednostka` | **CZĘŚCIOWO — tor wektorowy naprawiony, dosłowny nie** | Zwykły `UPDATE akt_id` **nie przejdzie**: 7 480 z 7 645 (97,8 %) ma już odpowiednik o tym samym `numer_kanon` pod aktem właściwym i złamałoby `UNIQUE (akt_id, numer_kanon)`; bez odpowiednika jest 165 | Naprawa przez **powtórzenie ładowaczy rozdz. 5** (warstwa poprawki `bazy/robocze/skroty-v3/poprawka-skrotow.jsonl` jest już wpięta w `akty_wspolne.py::wczytaj_skroty`), które scalają brzmienia. **Do tego czasu tor dosłowny po PostgreSQL podaje dla tych jednostek imiennika** — etykiety i tor wektorowy są poprawne (90 043 punkty, 0 niezgodnych `eli`). Reguła: `katalogowanie/rozwiazywanie_skrotow_v3.py`, 55 skrótów, decyzje z przesłankami w `bazy/robocze/skroty-v3/decyzje-skrotow.jsonl` |

## #2 — analiza przed wczytaniem (15.09 13:20)

Wynik biegu: `zrodla/02-przepisy/przepisy-v2/pelny/` — 90 557 aktów, 604/604 części,
0 błędów odczytu, **543 932 jednostki** (`par` 378 894 · `art` 165 038) +
**2 673 647 podjednostek**. Baza ma dziś 404 571 jednostek i **0** podjednostek.

**To nie jest nadzbiór bazy.** Zestawienie po kluczu (ELI, `numer_kanon`):

| | Jednostki | Akty |
|---|---:|---:|
| w segmentacji | 543 932 | 51 126 |
| w bazie | 404 571 | 41 072 |
| **wspólne** | **171 790** | **13 152** |
| tylko w segmentacji (zysk) | **372 142** | 37 974 |
| tylko w bazie (do stracenia przy podmianie) | **233 171** | 27 920 |

Pokrycie wspólne to zaledwie 13 152 aktów — segmentacja i baza opisują w dużej mierze
**inne** akty, a nie te same akty dokładniej.

**Podmiana jest wykluczona.** Sprawdzone, co wisi na 233 171 jednostkach „tylko w bazie":

- **brzmienie: 233 171 z 233 171** — każda z nich ma tekst. To nie są puste atrapy
  (myliło to, że ich akty nie mają wpisu w `akty.akt_tekst` — tylko 81 z 27 920 go ma;
  tekst siedzi w `akty.brzmienie`, nie w tekście całego aktu);
- powołania orzeczeń: 2 947 jednostek;
- komentarze: 436; linie orzecznicze: 398.

Każda z nich ma też numer DanacoLex w `wspolne.indeks`, a numer jest adresem trwałym.

**Wniosek: wczytanie ma być scaleniem.** Dołożyć 372 142 nowe jednostki i 2 673 647
podjednostek, zachować 233 171 istniejących wraz z numerami, a 171 790 wspólnych
uzgodnić (segmentacja niesie dla nich podjednostki, których baza nie ma).

**Drugi warunek:** kontrola dopasowania tekstu do wykazu daje zgodność **87,8 %**,
a rozjazd daty dotyka **6 032 aktów = 64 011 jednostek** — tekst spod innej edycji aktu
niż wpis w wykazie. Odsiać albo wczytać z wadą; po cichu nie wpuszczać, bo psuje oś czasu.

Liczba **982 284** z wcześniejszych notatek to wiersze **starej** tabeli `artykuly` —
punkt odniesienia, nie cel segmentacji.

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

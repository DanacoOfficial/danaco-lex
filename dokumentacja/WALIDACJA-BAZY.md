---
name: WALIDACJA-BAZY
description: Walidacja zbudowanej bazy lex wobec manifestu, więzów integralności i reguł wiążących — rozdz. 15 planu budowy
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: dokument wynikowy — liczby zmierzone, nie przepisane
---

# Danaco LEX — walidacja zbudowanej bazy

| | |
|---|---|
| **Produkt** | Danaco LEX |
| **Rodzaj** | Raport walidacji bazy (rozdz. 15 planu budowy) |
| **Opis** | Cztery grupy kontroli: liczby wobec manifestu, integralność, reguły wiążące, braki policzone jawnie. |
| **Producent** | Danaco Holding Group Sp. z o.o. |
| **Status** | 5 kontroli czerwonych — publikacja wstrzymana |
| **Data** | 2026-09-15 03:43 |
| **Wytworzył** | `kontrola/walidacja_budowy.py` |

> **Ładowanie bazy trwa równolegle.** Kontrola, której nie dało się zmierzyć (brak tablicy, zamek, przekroczony czas), ma werdykt *w toku* — nie *czerwony*. Walidator niczego nie poprawia.

## 1. Wynik zbiorczy

| Werdykt | Kontroli |
|---|---:|
| **zielony** | 59 |
| **CZERWONY** | 5 |
| *opisany* | 3 |
| pomiar | 9 |
| **razem** | **76** |

**Warunek publikacji z planu 15:** NIESPEŁNIONY — 5 kontroli czerwonych

## 2. A. Liczby wobec manifestu

| Kontrola | Oczekiwane | Zmierzone | Werdykt | Uwaga |
|---|---:|---:|---|---|
| plik kanoniczny [1] Akty prawne (z tekstem) | 155 039 | 155 039 | **zielony** |  |
| plik kanoniczny [2] Przepisy (jednostki + oś czasu) | 982 284 | 982 284 | **zielony** |  |
| plik kanoniczny [3] Orzeczenia (wykaz v4) | 2 871 304 | 2 871 304 | **zielony** |  |
| plik kanoniczny [4] Tezy | 1 107 478 | 1 107 478 | **zielony** |  |
| plik kanoniczny [5] Linie orzecznicze | 1 115 | 1 115 | **zielony** |  |
| plik kanoniczny [6] Komentarze | 8 049 | 8 049 | **zielony** |  |
| manifest — komponentów zgodnych | 6 | 6 | **zielony** | liczenie strumieniowe kanonicznych plików źródeł |
| `akty.akt` | 155 039 | 155 039 | **zielony** |  |
| `akty.jednostka` wobec 982 284 artykułów | 982 284 | 374 584 | *opisany* | rozbieżność opisana w STAN-BUDOWY rozdz. 5: 982 284 wiersze `artykuly` to jednostki powtórzone w każdym tekście jednolitym; nadmiar poszedł do `akty.brzmienie` (673751), bo w `akty.jednostka` łamałby `UNIQUE (akt_id, numer_kanon)` |
| `orzecznictwo.orzeczenie` | 2 871 304 | 2 871 304 | **zielony** |  |
| `pismiennictwo.teza` — wczytane wg dziennika etapu 7 | 887 679 | 887 679 | **zielony** |  |
| `pismiennictwo.teza` + kolejka ręczna = 1 107 478 | 1 107 478 | 887 679 | **CZERWONY** | w tablicy 887679, w kolejce ręcznej 0; dziennik etapu (`dzienniki/tezy-wczytanie.json`) zna 219799 odłożonych (21 559 teza bez orzeczenia + 198 240 pozycji interpretacyjnych spoza wykazu), ale ładowacz nie zapisał ich do `wspolne.kolejka_reczna` |
| `pismiennictwo.linia` rodzaj `zrodlowa` | 1 115 | 1 115 | **zielony** |  |
| `pismiennictwo.komentarz` | 8 049 | 8 049 | **zielony** |  |
| `orzecznictwo.cytowanie` + krawędzie bez orzeczenia = wsad grafu | 4 365 942 | 4 365 942 | **zielony** | w tablicy 4266733; 99209 krawędzi odrzucił więz obcy — cel cytowania jest spoza wykazu v4 (`dzienniki/rozdz8-powiazania.json`) |
| `orzecznictwo.cytowanie` — krawędzi w tablicy | 4 365 942 | 4 266 733 | *opisany* | 99209 krawędzi z wsadu nie ma celu w `orzecznictwo.orzeczenie`; ładowacz ich nie wpuścił, liczba jest w metryce etapu 8 |
| `orzecznictwo.powolanie` wobec metryki ładowacza etapu 8 | 12 661 002 | 12 661 002 | **zielony** | z 15156326 rozwiązanych powołań odpadło 741813 (orzeczenie spoza wykazu v4) i 3545 (jednostki nie ma w bazie); reszta to zwinięcie powtórzeń pary `(orzeczenie, jednostka)` do kolumny `powolan` |

## 3. B. Integralność

| Kontrola | Oczekiwane | Zmierzone | Werdykt | Uwaga |
|---|---:|---:|---|---|
| więzy obce `NOT VALID` (naruszenia niesprawdzone) | 0 | 0 | **zielony** | wszystkie klucze obce zwalidowane — silnik nie wpuści naruszenia |
| tezy bez orzeczenia | 0 | 0 | **zielony** |  |
| autotezy bez orzeczenia | 0 | 0 | **zielony** |  |
| powołania bez orzeczenia | 0 | 0 | **zielony** |  |
| powołania bez jednostki | 0 | 0 | **zielony** |  |
| cytowania bez orzeczenia cytującego | 0 | 0 | **zielony** |  |
| cytowania bez orzeczenia cytowanego | 0 | 0 | **zielony** |  |
| komentarze z jednostką spoza `akty.jednostka` | 0 | 0 | **zielony** |  |
| komentarze bez publikacji | 0 | 0 | **zielony** |  |
| pary linia–orzeczenie bez linii | 0 | 0 | **zielony** |  |
| pary linia–orzeczenie bez orzeczenia | 0 | 0 | **zielony** |  |
| orzeczenia z przepisem głównym spoza `akty.jednostka` | 0 | 0 | **zielony** |  |
| jednostki bez aktu | 0 | 0 | **zielony** |  |
| mapa `id` → `danaco_id` — par w pliku | 3 181 383 | 3 181 383 | **zielony** |  |
| orzeczenia ze starego zasobu bez odwzorowania w mapie | 0 | 0 | **zielony** | stary zasób to numery do 170 020 553 włącznie |
| orzeczenia spoza mapy `id` → `danaco_id` (materiał dołożony N12) | materiał nowy, bez starego `id` | 360 893 | *opisany* | portal-ms-indeks: 309235, kio-uzp: 25619, tsue-cellar: 14094, etpcz-hudoc: 9576, tk-ipo: 1610, sn-2024-2026: 759 — te pozycje nie mogą mieć powiązań kluczowanych starym `id` |
| `danaco_id` w mapie bez orzeczenia w wykazie v4 | — | 198 254 | pomiar | zgadza się z 198 240 pozycjami interpretacyjnymi odłożonymi przez ładowacz tez jako `poza-wykazem-orzeczen` |
| powołania bez odwzorowania w mapie | 0 | 0 | **zielony** |  |
| cytowania bez odwzorowania w mapie | 0 | 0 | **zielony** |  |

## 4. C. Reguły wiążące (decyzje Operatora)

| Kontrola | Oczekiwane | Zmierzone | Werdykt | Uwaga |
|---|---:|---:|---|---|
| tezy z bramki cytatu (`bramka = 'nie-przeszla'`) — raz, nie dwa | 33 840 | 33 840 | **zielony** | `tezy-odrzucone.jsonl` to proweniencja; wczytany osobno podwoiłby te wiersze |
| dublety tez — każdy powtórzony klucz jest oznaczony | 0 nieoznaczonych | 0 | **zielony** | powtórzeń klucza `(pochodzenie, teza_id)`: 586; oznaczonych `duplikat_do`: 586 |
| autotezy wstrzymane decyzją 35 (`do_ponownej_ekstrakcji`) | 446 | 446 | **zielony** |  |
| autotezy wstrzymane, a mimo to `do_publikacji` | 0 | 0 | **zielony** | decyzja 35 — zostają w komplecie, oznaczone, poza publikacją |
| autotezy wstrzymane z nadanym numerem DanacoLex | 0 | 446 | **CZERWONY** | decyzja 35 — numeru nie dostają; kolumna zwrotna `pismiennictwo.autoteza.nr` ma zostać pusta |
| `klauzula_orzeczenia` v1 nieużyta w budowie — tablice w bazie | 0 | 0 | **zielony** | błędna w 100 % (kontrola S5); materiał leży w `zrodla/90-poza-baza/klauzule` |
| biegi ładujące klauzule w `wspolne.dziennik_biegow` | 0 | 0 | **zielony** |  |
| fragmenty uzasadnienia w `pismiennictwo.teza` | 747 362 | 747 362 | **zielony** | liczone osobno, nie podnoszą stanu tezy (decyzja 43) |
| orzeczenia w stanie `z-teza` bez tezy postaci `teza` | 0 | 0 | **zielony** | decyzja 43: sam fragment uzasadnienia nie daje stanu `z-teza` |
| graf — krawędzi ze źródła `surowe` | 4 203 185 | 4 203 185 | **zielony** | wobec metryki ładowacza etapu 8 (`dzienniki/rozdz8-powiazania.json`) |
| graf — krawędzi ze źródła `graf-v3` | 63 548 | 63 548 | **zielony** | wobec metryki ładowacza etapu 8 (`dzienniki/rozdz8-powiazania.json`) |
| graf — krawędzi o mocnej przesłance wg metryki etapu 9.1 | 80 640 | 80 640 | **zielony** | `data-pelna` + `rodzaj` + `jedyny-wyrok-lub-uchwala` |
| graf — przesłanka krawędzi zapisana w bazie | kolumna `przeslanka` w `orzecznictwo.cytowanie` | brak kolumny | **CZERWONY** | reguły „do miar wpływu tylko 80 640 krawędzi" nie da się sprawdzić ani wymusić na bazie: tablica niesie `zrodlo` i `pewnosc`, nie przesłankę. Miara wpływu z `bazy/robocze/graf-wplyw.tsv` policzona na pełnym grafie (552351 orzeczeń cytowanych) |
| gałęzie prawa niezatwierdzone (warunek publikacji z planu 15) | 0 | 10 | **CZERWONY** | publikacja odmawia zmiany nazw schematów, dopóki flaga `zatwierdzony` nie jest prawdziwa dla wszystkich gałęzi |
| numer DanacoLex — rodzaj `akt` | 155 039 | 155 039 | **zielony** |  |
| numer DanacoLex — rodzaj `jednostka` | 374 584 | 374 584 | **zielony** |  |
| numer DanacoLex — rodzaj `orzeczenie` | 2 871 304 | 2 871 304 | **zielony** |  |
| numer DanacoLex — rodzaj `teza` | 887 679 | 887 679 | **zielony** |  |
| numer DanacoLex — rodzaj `autoteza` | 46 521 | 46 967 | **CZERWONY** | nadmiar 446 numerów |
| numer DanacoLex — rodzaj `linia` | 553 466 | 553 466 | **zielony** |  |
| numer DanacoLex — rodzaj `komentarz` | 8 049 | 8 049 | **zielony** |  |
| pozycje kolejki ręcznej bez powodu (warunek publikacji) | 0 | 0 | **zielony** |  |

## 5. D. Braki policzone jawnie

| Kontrola | Oczekiwane | Zmierzone | Werdykt | Uwaga |
|---|---:|---:|---|---|
| orzeczenia bez gałęzi prawa (`galaz IS NULL`) | 381 782 | 381 782 | **zielony** | naprawa N5 — gałąź przypisana tylko tam, gdzie da się ją wyprowadzić z kodu repertorium |
| orzeczenia bez sądu (`sad_id IS NULL`) | 506 506 | 506 506 | **zielony** | każda pozycja ma wiersz w `wspolne.kolejka_reczna` |
| orzeczenia bez wydziału (`wydzial_id IS NULL`) | 2 858 390 | 2 858 390 | **zielony** | wykaz v4 nie niesie wydziału |
| orzeczenia bez treści (`tresc IS NULL`) | — | 2 871 304 | pomiar | ładowanie treści z korpusów to osobny bieg `orzeczenia_tresc.py` |
| orzeczenia bez przepisu głównego | 928 573 | 928 573 | **zielony** | 868 296 ze źródłem `brak` (863 409 nie ma w źródle żadnego powołania, 5 231 ma powołanie nierozwiązywalne) + 60 277 `jednostka-poza-aktem`, czyli przepis wskazany, ale jednostki nie ma w `akty.jednostka` |
| orzeczenia ze źródłem przepisu głównego `brak` | 868 296 | 868 296 | **zielony** | zgodne z metryką etapu 8.1 |
| orzeczenia bez źródła przepisu głównego (`jednostka-poza-aktem`) | 60 277 | 60 277 | **zielony** | każda pozycja ma wiersz w `wspolne.kolejka_reczna`, etap `przepis-glowny` |
| orzeczenia oznaczone jako duplikat | 104 245 | 104 245 | **zielony** | oznaczone, nie skasowane |
| akty bez tekstu | 64 761 | 64 761 | **zielony** | 39 126 tylko skan · 25 550 brak w ELI · 85 OCR nieużyteczny |
| akty bez gałęzi/dziedziny w drzewie | — | 154 075 | pomiar | dziedzina jest tylko przy aktach z treścią (rozdz. 4.3 / 5) |
| jednostki bez brzmienia | — | 0 | pomiar |  |
| komentarze bez jednostki (`jednostka_id IS NULL`) | — | 1 729 | pomiar | 927 skrótów aktów nie ma jeszcze odpowiednika w `akty.akt_oznaczenie`; komentarz zostaje z powodem w kolejce |
| komentarze oznaczone jako duplikat starej bazy | 997 | 997 | **zielony** | oznaczone, nie usuwane (decyzja Operatora) |
| linie bez przypiętej jednostki | — | 75 231 | pomiar | decyzja 44 zdejmuje wymóg wspólnego przepisu głównego |
| tezy bez klasyfikacji postaci (`postac IS NULL`) | 112 448 | 112 448 | **zielony** | autotezy w tablicy `teza` — do rozstrzygnięcia przez agenta rozdz. 7 |
| kolejka ręczna — pozycje z powodem (40 największych grup) | — | 1 489 882 | pomiar | przepis-glowny/bez-przepisu-glownego: 868296; orzecznictwo/sad-bez-dopasowania-do-rejestru: 506506; przepis-glowny/jednostka-poza-aktem: 60277; orzecznictwo/klucz-naturalny-powtorzony: 51955; akty/os-czasu-nierozstrzygalna: 790; komentarz-bez-przepisu/skrót aktu 'OrdPod' bez jednoznacznego oznaczenia w akty.akt_oznaczenie: 701 |
| rozkład stanu tezy | suma = 2 871 304 | 2 871 304 | pomiar | bez-tezy: 2754439; z-autoteza: 89582; z-teza: 27283 |
| klauzule niedozwolone bez wyroku (materiał poza bazą) | — | 5 770 | pomiar | 7463 klauzul w v2, 4126 sygnatur nadal bez odwzorowania; v1 wykluczona z budowy jako błędna w 100 % |

## 6. Co blokuje publikację

| Kontrola | Oczekiwane | Zmierzone | Kto domyka |
|---|---:|---:|---|
| `pismiennictwo.teza` + kolejka ręczna = 1 107 478 | 1 107 478 | 887 679 | rozdz. 7 — `baza/ladowanie/tezy_wczytanie.py` ma zapisywać odkład do `wspolne.kolejka_reczna`, a nie tylko do metryki pliku |
| autotezy wstrzymane z nadanym numerem DanacoLex | 0 | 446 | rozdz. 10 — rejestr DanacoLex pomija autotezy z `powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia'` (decyzja 35) |
| graf — przesłanka krawędzi zapisana w bazie | kolumna `przeslanka` w `orzecznictwo.cytowanie` | brak kolumny | rozdz. 9.1 — dołożyć kolumnę `przeslanka` do `orzecznictwo.cytowanie`, inaczej reguły 80 640 krawędzi nie da się wymusić w bazie ani sprawdzić |
| gałęzie prawa niezatwierdzone (warunek publikacji z planu 15) | 0 | 10 | Operator — zatwierdzenie słownika gałęzi v3; do tego czasu plan 15 zakazuje zmiany nazw schematów |
| numer DanacoLex — rodzaj `autoteza` | 46 521 | 46 967 | rozdz. 10 — ta sama przyczyna co wyżej: 446 numerów nadanych wbrew decyzji 35 |

## 7. Czego jeszcze nie da się zmierzyć

- Nic z listy kontroli. Każda pozycja została zmierzona.

---

Pełne liczby maszynowo: `baza/walidacja/wynik.json` i `bazy/WALIDACJA-20260915.json`. Powtórzenie biegu:

```bash
P=/danaco/programy/srodowiska/lex/bin/python3
$P kontrola/walidacja_budowy.py
```

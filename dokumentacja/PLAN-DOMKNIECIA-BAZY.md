---
name: PLAN-DOMKNIECIA-BAZY
description: Plan wykonawczy domknięcia błędów, braków i luk bazy Danaco LEX — etapy, miary, bramki akceptacji
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: w realizacji
---

# Plan domknięcia bazy `lex`

| Pole | Wartość |
|---|---|
| Dokument | plan wykonawczy domknięcia wad bazy `lex` przed budową warstwy silników |
| Podstawa faktyczna | `kontrola/luki/REJESTR-LUK.json` — pomiar 15.09.2026 |
| Narzędzie pomiaru | `kontrola/rejestr_luk.py` |
| Stan wyjściowy | 18 pozycji rejestru, 7 otwartych po naprawie skrótów |
| Warunek przejścia dalej | wszystkie pozycje o wadze **krytyczna** i **wysoka** domknięte albo świadomie odroczone decyzją Operatora |

## Spis treści

1. [Po co ten plan](#1-po-co-ten-plan)
2. [Stan wyjściowy — co zmierzono](#2-stan-wyjściowy--co-zmierzono)
3. [Etapy domknięcia](#3-etapy-domknięcia)
4. [Bramki akceptacji](#4-bramki-akceptacji)
5. [Kolejność i zależności](#5-kolejność-i-zależności)
6. [Ryzyka i drogi odwrotu](#6-ryzyka-i-drogi-odwrotu)

## 1. Po co ten plan

Baza `lex` stoi na produkcji i obsługuje zapytania, ale niesie wady z budowy:
część materiału jest pobrana i nierozebrana, część rozebrana i niepowiązana,
część powiązana wadliwie. Dopóki te wady są otwarte, każdy silnik zbudowany nad
bazą — aktualizacja, wyszukiwanie, generowanie — powiela je dalej i utrwala.

Plan zamyka wady w kolejności ich wpływu na odpowiedź dawaną prawnikowi, a nie
w kolejności łatwości naprawy. Każdy etap ma miarę w rejestrze luk, wartość
graniczną i bramkę, której nie wolno obejść.

Zasada nadrzędna: **naprawa idzie do przodu, nie przez cofanie danych.** Kopia
cofnięcia jest warunkiem rozpoczęcia etapu, nie jego celem.

## 2. Stan wyjściowy — co zmierzono

Pomiar z 15.09.2026, po domknięciu regresji adresowania (commit `0de847a`).

| Waga | Luka | Zmierzone | Granica |
|---|---|---:|---:|
| krytyczna | Akty w mocy z tekstem, bez rozbioru na jednostki | 43 120 | 0 |
| krytyczna | Tezy z normą bez rozbioru w `norma_tezy` | 112 435 | 0 |
| wysoka | Akty w mocy bez pobranego tekstu | 25 312 | 0 |
| wysoka | Orzeczenia, których treść jest u źródła i nie pobrano | 23 670 | 0 |
| wysoka | Orzeczenia bez znormalizowanej sygnatury | 651 | 0 |
| wysoka | Jednostki bez ani jednego brzmienia | 73 | 0 |
| średnia | Akty z tekstem oznaczonym jako wadliwy | 987 | 0 |

Pozycje mierzone informacyjnie, bez granicy — ich zakres rozstrzyga Operator:
orzeczenia bez treści (2 871 304, z czego 2 711 702 z adnotacją `brak-u-zrodla`),
orzeczenia bez sądu (506 506), orzeczenia bez daty (15 358), brak poziomu
ustępu w hierarchii jednostek (0 wierszy `poziom = 'ust'`).

Ustalenie osobne: **korpus orzecznictwa nie ma treści orzeczeń.** Kolumna
`orzecznictwo.orzeczenie.tresc` jest pusta dla wszystkich 2,87 mln pozycji, a
`znakow_tresci` wynosi zero. Wyszukiwanie w orzecznictwie opiera się dziś
wyłącznie na 908 464 tezach i 46 967 autotezach. To nie jest wada jednego biegu,
tylko granica korpusu — i musi być tak nazwana zamiast pozostawać domysłem.

## 3. Etapy domknięcia

### E1. Adresowanie przepisu — domknięte

Regresja po przepięciu UPOL nie brała się z braku skrótów, lecz z tego, że
rozbiór podaje słownikowi frazę w przypadku zależnym. Warstwa rdzeni w
`uslugi/zapytania/skroty.py` sprowadza odmienione słowa do mianownika i do
trzonu; spór imienników rozstrzyga moc obowiązująca. Skróty robocze 31 aktów
zastąpiono postacią prawniczą (`baza/naprawy/14_skroty_robocze.py`).

Bramka: `uslugi/zapytania/test_skroty.py` — 21 prób, zero błędów. **Przeszła.**

### E2. Rozbiór aktów w mocy na jednostki

43 120 aktów obowiązujących ma pobrany tekst i nie ma ani jednej jednostki.
Dopóki tak jest, tor adresowy tych aktów nie zna, a tor wektorowy zna je tylko
z tytułu. Większość to postanowienia, obwieszczenia i komunikaty o niskiej
wartości orzeczniczej, ale w zbiorze jest 3 272 rozporządzeń, które prawnik
powołuje wprost.

Sposób: bieg segmentacji na istniejącym rozbiorze tekstu, partiami po typie
aktu, zaczynając od rozporządzeń i ustaw. Zero podmiany istniejących jednostek.

Bramka: precyzja rozbioru ≥ 98 % na próbie 300 aktów sprawdzonych ręcznie;
pozycja `akt-w-mocy-z-tekstem-bez-jednostek` w rejestrze luk zeruje się.

### E3. Poziom ustępu w hierarchii jednostek

Hierarchia ma dziś artykuł, paragraf i punkt. Ustępu nie ma wcale, mimo że w
ustawach polskich to podstawowa jednostka redakcyjna po artykule — „art. 6 ust. 2"
jest adresem, którego baza nie umie wskazać.

Sposób: cięcie brzmień po znaczniku ustępu, tą samą metodą, którą wstawiono
135 313 punktów (`baza/naprawy/13_podjednostki_z_brzmien.py`).

Bramka: precyzja ≥ 98 % na próbie ręcznej; zapytanie „art. 6 ust. 2 ustawy
o VAT" wraca torem dosłownym na właściwy ustęp.

### E4. Rozbiór normy tezy — dokończenie biegu

Bieg rozbioru stanął na 20 000 norm z 158 634 tez z normą. 112 435 tez z normą
nie ma rozbioru. Bez tego wymaganie Operatora — „na zapytanie o artykuł mają
przyjść orzeczenia, których norma tezy wskazuje ten artykuł" — działa na
ósmej części materiału.

Sposób: dokończenie biegu na instancji próbnej, w partiach, z pomiarem skuteczności
rozbioru po każdej partii. Tezy z `bramka = 'nie-przeszla'` wchodzą do warstwy 1
zgodnie z decyzją Operatora z commitu `b62b709`.

Bramka: pozycja `teza-bez-normy-rozebranej` zeruje się; skuteczność rozbioru
nie spada poniżej wartości z commitu `c19e2f7` (Portal 90,8 %, gpu 93,5 %).

### E5. Pobranie brakujących tekstów aktów

25 312 aktów w mocy nie ma pobranego tekstu. Źródłem jest API ELI Sejmu — to
samo, z którego pochodzi 39 109 plików HTML i 57 837 plików PDF w `zrodla/`.

Sposób: bieg pobrania po ELI, z ograniczeniem tempa, do `zrodla/akty-prawne/`,
następnie ścieżką wczytania `baza/ladowanie/akty_tekst.py`.

Bramka: pozycja `akt-w-mocy-bez-tekstu` zeruje się albo pozostałość ma nazwany
powód w kolumnie `brak_tekstu_powod`.

### E6. Treść orzeczeń — 23 670 pozycji do pobrania

Orzeczenia z adnotacją `tresc-jeszcze-niepobrana` mają treść u źródła. Osobno:
35 321 orzeczeń Portalu Orzeczeń MS leży w `zrodla/orzeczenia/portal-ms-brakujace`
i czeka na włączenie do bazy.

Bramka: pozycja `orzeczenie-tresc-do-pobrania` zeruje się; wczytane orzeczenia
mają niezerowe `znakow_tresci`.

### E7. Naprawa tekstów wadliwych

987 aktów ma tekst oznaczony jako zaślepka HTML, bełkot OCR albo tekst ze złą
diakrytyką. Tekst wadliwy jest gorszy od braku tekstu: wchodzi do wyszukiwania
i do wektorów jako materiał pozornie poprawny.

Sposób: ponowne pobranie z innego toru źródłowego (PDF zamiast HTML), a dla
pozostałości — oznaczenie `brak_tekstu_powod` i wycofanie tekstu z indeksu.

Bramka: pozycja `tekst-aktu-wadliwy` zeruje się.

### E8. Sygnatury i jednostki bez brzmienia

651 orzeczeń bez znormalizowanej sygnatury i 73 jednostki bez brzmienia to
pozostałość ilościowo drobna, ale każda z nich jest bytem niedostępnym dla
któregoś toru. Domykane biegiem `kontrola/sprawdzian_sygnatur.py` i ponownym
cięciem tekstu aktu macierzystego.

### E9. Postać wektora przepisu

Pomiar z 15.09 wskazuje, że rozdzielenie etykiety na osobny wektor numeru, aktu
i tytułu działa tak samo lub lepiej niż jedna długa etykieta (fraza @5: 72,5 %
wobec 69,8 %; tytuł dosłownie 94,7 % wobec 91,3 %). Decyzja o postaci
produkcyjnej należy do Operatora. Po decyzji: przeliczenie 90 043 wektorów,
podmiana kolekcji `lex_przepisy` i skasowanie kolekcji testowych
`lex_przepisy_rozczl` i `lex_przepisy_trzy`.

## 4. Bramki akceptacji

Bramka jest sprawdzalna maszynowo albo jej nie ma. Etap uznaje się za domknięty,
gdy spełnione są łącznie trzy warunki:

1. pozycja rejestru luk osiąga wartość graniczną (`kontrola/rejestr_luk.py`),
2. wskaźnik trafień nie spada w żadnym zestawie o więcej niż punkt procentowy
   wobec pomiaru z 15.09 (`kontrola/wskaznik_trafien.py`),
3. walidacja budowy nie zgłasza nowego werdyktu czerwonego
   (`kontrola/walidacja_budowy.py`).

Warunek drugi jest bramką odwrotu: etap, który domyka lukę i psuje wyszukiwanie,
jest cofany, a nie tłumaczony.

## 5. Kolejność i zależności

| Kolejność | Etap | Zależy od | Dlaczego |
|---|---|---|---|
| 1 | E1 adresowanie | — | domknięte, warunek sensowności pozostałych pomiarów |
| 2 | E4 norma tezy | E1 | rozbiór normy rozwiązuje adres tym samym słownikiem |
| 3 | E3 ustęp | E1 | adres „art. 6 ust. 2" wymaga i poziomu, i rozwiązania skrótu |
| 4 | E2 rozbiór aktów | E3 | jeden bieg segmentacji, dwa poziomy naraz |
| 5 | E5 teksty aktów | — | niezależny, ograniczony tempem źródła |
| 6 | E6 treść orzeczeń | — | niezależny, ograniczony tempem źródła |
| 7 | E7 teksty wadliwe | E5 | ten sam tor pobrania |
| 8 | E8 pozostałości | E2, E5 | mierzalne dopiero po biegach głównych |
| 9 | E9 wektory | E2, E3 | przeliczanie wektorów przed rozbiorem byłoby pracą do powtórzenia |

## 6. Ryzyka i drogi odwrotu

| Ryzyko | Skutek | Droga odwrotu |
|---|---|---|
| Bieg masowy zamyka tabelę na produkcji | usługa zapytań stoi | zmiany partiami i `CREATE INDEX CONCURRENTLY`; nigdy `ALTER … GENERATED` na tabeli w użyciu |
| Segmentacja wstawia jednostki błędnie | fałszywe adresy w wynikach | próg precyzji 98 % przed wczytaniem; kopia cofnięcia w schemacie `naprawy` |
| Pobranie ze źródła obciąża API | odcięcie dostępu | ograniczenie tempa, bieg w oknie nocnym |
| Domknięcie luki psuje wskaźnik trafień | gorsza odpowiedź mimo pełniejszych danych | bramka druga z rozdz. 4 — etap cofany |
| Kolekcje testowe Qdrant zostają na stałe | mylące źródło przy późniejszej diagnozie | skasowanie w E9, po decyzji o postaci wektora |

Danaco Core CRS v1.1.0 / © Danaco Holding Group

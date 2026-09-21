---
name: PLAN-DOMKNIECIA-LEX-v3
description: Plan domknięcia produktu Danaco LEX od A do Z — weryfikacja wydania drugiego, źródła najpierw, potem sprzątanie, obróbka, wektory, produkcja i odbiór; praca w orkiestracji agentów z limitami
product: Danaco LEX
version: 3.1.0
date: 15.09.2026
mark: plan wykonawczy — zastępuje PLAN-DOMKNIECIA-BAZY 2.0.0 i PLAN-PRAC-15-09; 3.1.0 wpina zalecenia Operatora z sesji 15.09 (rozdz. 1.5) i nazywa sprzeczności (rozdz. 1.6)
---

# Plan domknięcia Danaco LEX — wydanie trzecie

| Pole | Wartość |
|---|---|
| Dokument | plan wykonawczy domknięcia bazy `lex` jako produktu: źródła, porządek, obróbka, wektory, produkcja, odbiór |
| Podstawa faktyczna | pomiar bazy, Qdranta, dysku i dzienników z 15.09.2026, godz. 19:20–19:45 (rozdz. 1) |
| Poprzednie wydania | `PLAN-DOMKNIECIA-BAZY.md` 2.0.0 — skasowany 18.09; `PLAN-PRAC-15-09.md` (rozdz. 1-3 i 9-10 nadal obowiązują), `DRZEWO-AKTOW-PRAWNYCH.md` |
| Kolejność nadrzędna (zlecenie Operatora) | **1. źródła domknięte** (akty i orzecznictwo dociągnięte z sieci) → **2. sprzątanie** (źródła przy źródłach, nic rozrzucone po serwerze) → 3. obróbka → 4. wektory → 5. produkcja → 6. odbiór |
| Limit orkiestracji | najwyżej **3 orkiestracje równolegle**, w każdej najwyżej **5 agentów równolegle**; koordynator pracuje równolegle z nimi |
| Limit modelu agenta | najwyżej **Opus 4.8** (rozdz. 2.2) |
| Warunek odbioru | lista kontrolna rozdz. 11 — każda pozycja zielona albo nazwana granica materiału z decyzją Operatora |

## Spis treści

1. [Weryfikacja wydania drugiego — co domknięte, co nie](#1-weryfikacja-wydania-drugiego--co-domknięte-co-nie)
2. [Zasady pracy w orkiestracji](#2-zasady-pracy-w-orkiestracji)
3. [Mapa faz i obsada orkiestracji](#3-mapa-faz-i-obsada-orkiestracji)
4. [Etap 0 — Zabezpieczenie stanu](#4-etap-0--zabezpieczenie-stanu)
5. [Etap 1 — Źródła: akty prawne](#5-etap-1--źródła-akty-prawne)
6. [Etap 2 — Źródła: orzecznictwo](#6-etap-2--źródła-orzecznictwo)
7. [Etap 3 — Sprzątanie i porządek źródeł](#7-etap-3--sprzątanie-i-porządek-źródeł)
8. [Etap 4 — Obróbka: rozbiór, drzewo aktów, naprawy](#8-etap-4--obróbka-rozbiór-drzewo-aktów-naprawy)
9. [Etap 5 — Wektory](#9-etap-5--wektory)
10. [Etap 6 — Produkcja i świeżość źródeł](#10-etap-6--produkcja-i-świeżość-źródeł)
11. [Etap 7 — Odbiór od A do Z](#11-etap-7--odbiór-od-a-do-z)
12. [Decyzje Operatora](#12-decyzje-operatora)
13. [Ryzyka i drogi odwrotu](#13-ryzyka-i-drogi-odwrotu)

## 1. Weryfikacja wydania drugiego — co domknięte, co nie

Pomiar wykonany zapytaniami do bazy `lex`, API Qdranta, API ELI Sejmu, dziennikami
`dzienniki/*` i odczytem dysku. Rejestr luk (`kontrola/luki/REJESTR-LUK.json`) pochodzi
z 17:11 i **nie obejmuje biegów wykonanych po nim** — liczby poniżej są świeższe.

Stan procesów w chwili pomiaru: **żaden bieg roboczy nie pracuje.** Agenci z orkiestracji
15.09 zakończyli pracę albo zostali przerwani wraz z sesją; w `pg_stat_activity` brak
aktywnych zapytań. Obciążenie serwera 0,3.

### 1.1 Etapy wydania drugiego

| Etap v2 | Deklaracja v2 | Stan zmierzony 15.09 19:30 | Werdykt |
|---|---|---|---|
| E1 adresowanie przepisu | domknięte | pozycje `skrot-aktu-docelowego`, `skrot-roboczy` = 0 | **domknięte** |
| E3 poziom ustępu | domknięte | `akty.jednostka` poziom `ust` = 106 578 | **domknięte** |
| E4 rozbiór normy tezy | domknięte | `teza-bez-normy-rozebranej` = 0; `norma-bez-jednostki` = 7 965 (informacyjna) | **domknięte** |
| E2 rozbiór aktów na jednostki | w realizacji | jednostki: art 207 378, par 194 019, pkt 135 313, ust 106 578, **lit 38 687** (nowe); segmentacja scalona (482 pewne, 590 cofniętych MP/OCR); **2 682 ustaw i rozporządzeń w mocy ma tekst i zero jednostek**; 13 aktów czeka na ponowny rozbiór po poprawie typu | **w toku** |
| E2 orzeczenia TK w tabeli aktów | wyprowadzić | `typ='Orzeczenie'` w `akty.akt` = **1 865** (miara rozszerzona z 1 564) | **nie ruszone** |
| E5 teksty aktów w mocy | narzędzie gotowe, czeka na migawkę | `akty.akt_tekst` = **91 309** — stan sprzed biegu; ostatni bieg `akty_tekst.py` 16:45 w trybie **na sucho**; `nie-wczytano` = 19 840 (w mocy: 12 499) | **nie wykonane** |
| E5 662 brakujące pliki HTML | do pobrania | brak śladu pobrania | **nie wykonane** |
| E5/E7 OCR aktów obrazowych | decyzja Operatora | `tylko-skan` = 39 126 (w mocy **10 384**); tor OCR sprzed 2002 ma 18 786 stron | **nie wykonane** |
| E6 treść orzeczeń | krok 4, po migawce | **2 506 120 z 2 871 304 ma treść (87,3 %)**; bieg 59 przeszedł wyłącznie tor `korpus` (177 partii, koniec 18:55); tory `portal`, `sn`, `plikowe` nieuruchomione | **w toku — stoi** |
| E6 bramka < 150 000 bez treści | — | bez treści **365 184**: powszechny (`portal-ms-indeks`) 309 235, KIO 25 619, TSUE 14 094, ETPCz 9 576, SN 3 219, SA 1 830, TK 1 610 | **niespełniona** |
| E6 migawka przed biegiem | warunek | migawka `bazy-danych/lex-migawka` z **17:25** — zdjęta przed wczytaniem 2,5 mln treści; baza urosła z 20 do **37 GB** | **migawka nieaktualna** |
| E7 teksty wadliwe | 90 aktów | bez zmian | **nie ruszone** |
| E8 sygnatury i jednostki bez brzmienia | 651 granica, 73 do cięcia | 651 opisane jako granica materiału; 73 bez zmian | **częściowo** |
| E9 postać wektora przepisu | decyzja Operatora | **rozstrzygnięte**: jeden punkt, wektory nazwane — proceduralny 0, merytoryczny z nagłówkiem 3, bez nagłówka 2; kolekcja `lex_przepisy_v2` ma **60 928** punktów (bieg niedokończony); testowe `lex_przepisy_rozczl` i `lex_przepisy_trzy` (180 086) nadal stoją | **w toku** |
| E10 wektory jednostek | 2,2 h | `jednostka-bez-wektora` = 362 731; alias `przepisy` wskazuje nadal `lex_przepisy` (90 043) | **nie wykonane** |
| E11 wektory tez | 11,6 h | `lex_tezy_v1` = **0 punktów**; policzone 55 296 z 894 268 w `zrodla/wyciag/wektory/wektory-tezy-v2.f32`, bieg przerwany 16:51 | **w toku — stoi** |
| E12 wektory orzeczeń | po E6 i decyzji | brak kolekcji `lex_orzeczenia`; postać etykiety nierozstrzygnięta | **nie ruszone** |

### 1.2 Zadania dopisane w `PLAN-PRAC-15-09` i `DRZEWO-AKTOW-PRAWNYCH`

| Zadanie | Stan zmierzony | Werdykt |
|---|---|---|
| Słownik aliasów skrótów | `wspolne.alias_skrotu` = 522 warianty, 201 aktów | **gotowe**; wpięcie w `uslugi/zapytania/skroty.py` przez przedsionek **nie wykonane** |
| Drzewo aktów — klasyfikacja | 77 269 aktów w mocy: 41 686 macierzystych, 35 583 satelity (100 % w mocy) | **gotowe** |
| Drzewo aktów — powiązania | `akty.powiazanie_aktu` = **13 287** (`zmienia` 10 425, `wydany-na-podstawie` 2 862) na 35 583 satelity; roli „tekst jednolity” brak mimo 7 010 obwieszczeń | **w toku, ≤ 37 %** |
| Drzewo aktów — dziedzina | przypisana 760 z 41 686 macierzystych i 2 482 z 35 583 satelitów | **nie wykonane** |
| Drzewo aktów — ranking i repozytorium | brak | **nie ruszone** |
| Podjednostki ust/pkt/lit | lit 38 687 wstawione (bieg `lit-20260915T185107`) | **gotowe; bez sprawdzianu precyzji po wstawieniu** |
| Naprawa kodowania MacCE | wykonany wyłącznie skan: 8 915 tekstów aktów i 25 297 brzmień naprawialnych | **nie wykonane** |
| Naprawa typu aktu | 15 poprawek, kopia `naprawy.typ_aktu_przed_20260915`, 4 w kolejce ręcznej | **gotowe** |
| Dociąganie CBOSA WSA/NSA 2021–2026 | zatrzymane: `robots.txt` zakazuje trasy wyszukiwania; w bazie NSA 2021–2026 = 745 orzeczeń | **zablokowane — decyzja D2** |
| Paczki tez 1000×100 | wykaz w `zrodla/wyciag/tezy-paczki/` | **gotowe; generowanie czeka (D9)** |
| Karty RunPod | brak zgody na wydatek | **czeka (D5)** |

### 1.3 Źródła — świeżość i kompletność

| Źródło | Baza | Źródło w sieci | Różnica |
|---|---:|---:|---|
| Dziennik Ustaw 2026 | 832 akty | ELI: **1 209** | **377 do wyjaśnienia** |
| Dziennik Ustaw 2025 | 1 312 aktów | ELI: **1 900** | **588 do wyjaśnienia** |
| Monitor Polski 2026 | 897 | ELI: 911 | 14 |
| Rejestr ELI na dysku | 164 434 akty z 14.09 | — | nieodświeżany od 14.09 |
| Portal MS (`portal-ms-brakujace`) | nic nie wczytane | 16 763 nowe + 18 558 do podniesienia, stan z 11.09 | 35 321 + przyrost od 11.09 |
| NSA/WSA | do 2020 pełno, 2021–2026 szczątkowo | CBOSA ~543 tys. | zablokowane kanałem |
| ETPCz | 9 576 wierszy, 0 z treścią | 6 217 tekstów na dysku | 3 359 do pobrania |
| TSUE | 14 094 bez treści | 14 094 pliki CELLAR na dysku | tylko wczytać |

Różnica dla Dziennika Ustaw może wynikać z filtra kanonicznego wykazu (155 039 aktów
wobec 164 434 w rejestrze), a nie z braku — **to trzeba zmierzyć, nie przyjąć**
(krok 1.A1). W `akty.akt` są też daty aktu z roku 2206 — wada daty.

### 1.4 Porządek — stan zastany

| Obszar | Stan zmierzony |
|---|---|
| Git | **192 zmiany niezacommitowane** na gałęzi `naprawa/16-scalenie-segmentacji`; **33 dokumenty skasowane z dysku** i obecne tylko w `HEAD` (m.in. `PLAN-SILNIKOW-LEX.md`, `MANIFEST-BAZY.md`, `KOPIA-ZAPASOWA.md`); 23 pliki `katalogowanie/instytucje-*` skasowane |
| Kopia zapasowa | jedyna kopia na tym samym dysku; **brak kopii poza serwerem**; migawka sprzed wczytania treści |
| `zrodla/` | 469 GB; kanoniczne drzewo `01`–`06`, `90`; obok **9 starych nazw** (puste katalogi i dowiązania); **117 dowiązań**; `ZRODLA.md` opisuje stan z 14.09 (64 GB), `DRZEWO.md` stan z 03:34, `METRYKA.md` stan z 14.09 |
| Wytwory w `zrodla/` | `zrodla/wyciag` 4 GB (wektory 3,5 GB, w tym pliki `*-porzucone.f32`, `*-zbedne-*.f32`), `.ruff_cache` w drzewie źródeł |
| Wytwory poza `zrodla/` | `bazy/robocze` 5,1 GB; `uslugi/indeksy` 3,8 GB; puste `bazy/{akty,instytucje,orzecznictwo,pismiennictwo}` |
| Kod pomieszany z danymi | `katalogowanie/` 448 MB: kod, `pobieranie-*`, wyniki agentów OCR (`ocr-akty/agent-NN`), `dedup-WSA-NSA`; `baza/naprawa` obok `baza/naprawy`; `baza/napraw_adresy_jednostek.py` luzem; `err18.log` w korzeniu |
| Dzienniki | `dzienniki/` 295 MB, ponad 150 plików płasko, `commit.log`, `commit2.log`, `commit3.log` |
| Narzędzia | `.narzedzia/` 1,2 GB w projekcie (środowisko OCR) |
| Poza projektem | sesyjne katalogi robocze `/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/*` — **602 MB wytworów**, m.in. `etykiety-przepisy-v2.jsonl`, `etykiety-przepisy-trzy.jsonl`, `kandydaci.tsv`, `klucze-*.tsv`, słownik `pl_PL.dic`, **na który wskazuje `katalogowanie/ocr-akty/ZASADY.md`**; `danaco-core/baza-lex` (serwer PDF LEX) |
| Ścieżki w kodzie | **ponad 40 skryptów** odwołuje się do starych nazw (`zrodla/akty-prawne`, `zrodla/orzeczenia/`), do katalogów sesyjnych albo do `/danaco/aktualizacje`, `/danaco/kopie` — po skasowaniu dowiązań lub katalogów sesyjnych przestaną działać |

**Wniosek z weryfikacji.** Z trzynastu etapów wydania drugiego domknięte są trzy (E1, E3, E4).
Dwa największe biegi (E6 treść orzeczeń, E11 wektory tez) stoją w połowie, bo przerwano je
razem z sesją. E5 ma gotowe narzędzie, ale nie wykonano zapisu. Źródła nie są świeże
(rejestr ELI z 14.09, Portal z 11.09) i nie są opisane tak, żeby dało się z nich odbudować bazę.

### 1.5 Zalecenia Operatora — wiążące dla każdego etapu

Zebrane z `DECYZJE-OPERATORA.md`, `PLAN-PRAC-15-09.md`, `DRZEWO-AKTOW-PRAWNYCH.md` i wiadomości
Operatora z sesji 15.09. Karta zlecenia każdego agenta (rozdz. 2.4) cytuje zalecenia swojego zakresu.
Krok, który je narusza, nie przechodzi bramki.

**Wektory i wyszukiwarka**

| Nr | Zalecenie | Źródło | Gdzie w planie |
|---|---|---|---|
| Z1 | Wektor jest krótki — słowa kluczowe, nigdy pełne zdanie ani fragment treści; im dłuższy tekst, tym większy śmietnik | dec. 28, 37; sesja 15.09 | 5.2, 5.5 |
| Z2 | Przepis merytoryczny **z nagłówkiem artykułu**: 3 wektory — numer (`art. 415`), rodzaj aktu (`kodeks cywilny`), tytuł. Działają jak trzy kolejne filtry: numer → rodzaj aktu → tytuł; po trzech filtrach wynik ma być jeden | sesja 15.09; PLAN-PRAC §1 | 5.2, 5.3 |
| Z3 | Przepis merytoryczny **bez nagłówka** (większość ustaw): 2 wektory — numer i nazwa aktu. Pełnoprawny przepis, nie odłączany od wektorów; bez sztucznego trzeciego wektora i bez urywanych zdań | sesja 15.09; PLAN-PRAC §1 | 5.2 |
| Z4 | Przepis **proceduralny** (wchodzi w życie, traci moc, „wprowadza się zmiany”, przejściowy, vacatio legis): **0 wektorów**. Zostaje w bazie; osiągalny przez repozytorium i drzewo aktów, nie przez wektory | sesja 15.09; dec. 38 | 5.2, 4.B |
| Z5 | Proceduralny od merytorycznego rozdziela treść jednostki, nie nagłówek i nie wzmianka gdzieś w akcie; próg substancji 300 liter (zmierzony w dolinie rozkładu) | uzgodnienie sesji 15.09 | bramka 5.2 |
| Z6 | Wektory jednego przepisu to **jeden punkt z wektorami nazwanymi** i ważoną kombinacją — nie trzy osobne punkty, nie OR ani max; klucz punktu `jednostka.nr` (ten sam co `norma_tezy`), tezy — numer tezy | PLAN-PRAC §1 | 5.3 |
| Z7 | Aliasy skrótów: `KC` = `k.c.` = `k. c.` = `kodeks cywilny` = „kodeksu cywilnego” → ten sam akt. Rozwiązuje je słownik `wspolne.alias_skrotu` przy rozbiorze zapytania, zanim zapytanie trafi do wektora aktu — każdy wariant ma dać ten sam wynik | sesja 15.09; PLAN-PRAC §3 | 4.B5 |
| Z8 | Wektor aktu to **pełna formuła aktu, niecięta**; limit 150 znaków dotyczy wyłącznie rozwinięcia | dec. 38 | 5.7 |
| Z9 | Dwa poziomy: `lex_przepisy` (jednostki aktów normatywnych) i `lex_akty` (jeden punkt na akt); akty nienormatywne nie konkurują w wyszukiwaniu przepisowym | dec. 37, 38 | 5.3, 5.7 |
| Z10 | Zapytanie „art. 300 k.k.” daje: **1.** kodeks karny, **2.** ten artykuł, **3.** orzecznictwo powołujące art. 300 k.k. — bez setek dokumentów o wejściu w życie i vacatio legis | sesja 15.09 | 4.B3, 11 |
| Z11 | Orzeczenia szuka się jak przepisy — **po normie tezy** (artykuł i akt przed tezą); norma i sygnatura stoją na pierwszym miejscu wyników | ustalenie 15.09 | 4.C3, 6.C1 |
| Z12 | Sygnatura: 100 % trafień; do wektora idzie **sama sygnatura, bez nazwy sądu**; sąd rozstrzyga między orzeczeniami tylko wtedy, gdy prawnik go wpisze | ustalenie 15.09 | 5.5 |
| Z13 | W wynikach **pełne tezy**, nie fragmenty uzasadnienia | dec. 43 | 4.C, 6.C1 |
| Z14 | Usługa czyta kolekcje **przez alias**; przełączenie usługi na alias osobno i przed zmianą zawartości; warunek przestawienia: wskaźnik trafień nowej kolekcji ≥ starej | PLAN-PRAC §10 | 5.4 |
| Z15 | Rozdzielenie wektorów przyjęte — kolekcje testowe `lex_przepisy_rozczl`, `lex_przepisy_trzy` do skasowania | sesja 15.09 | 5.4 |

**Drzewo aktów i dokumenty „bez tytułu”**

| Nr | Zalecenie | Źródło | Gdzie w planie |
|---|---|---|---|
| Z16 | Dokument „bez tytułu” zawsze się do czegoś odnosi. Zmiana ustawy, nowelizacja, rozporządzenie, obwieszczenie mają być **przyczepione pod ustawą, której dotyczą** — ustalić, w którym miejscu dokumentu stoi odwołanie („W ustawie z dnia … wprowadza się zmiany”, „Na podstawie art. X ustawy …”, „ogłasza się jednolity tekst …”), i po nim powiązać | sesja 15.09; DRZEWO | 4.B1 |
| Z17 | Repozytorium: dziedzina prawa → ustawa macierzysta → pod nią zwinięte nowelizacje, zmiany, rozporządzenia; **żadnego śmietnika** | sesja 15.09; dec. 4 | 4.B2, 4.B4 |
| Z18 | Wyszukiwarka „Prawo przewozowe”: na 1. miejscu ustawa, niżej (pozycje 6, 7 …) jej nowelizacje i rozporządzenia — obecne, ale nie na czele | sesja 15.09 | 4.B3 |
| Z19 | Parser powiązań ≥ 95 % na próbce z prawdą ręczną **przed** zapisem masowym; pierwszy człon adresu wieloczłonowego to akt pierwotny; cytat w środku zdania odsiany | DRZEWO | 4.B1 |

**Orzecznictwo i tezy**

| Nr | Zalecenie | Źródło | Gdzie w planie |
|---|---|---|---|
| Z20 | Treść orzeczeń to podstawa — wczytanie przed wszystkim, co z niej korzysta | sesja 15.09 | 2.K1 |
| Z21 | Cel **co najmniej 3,2 mln orzeczeń**: dociągnąć ok. 400 tys. nowych **z pełną treścią uzasadnień**, bez duplikatów, z naciskiem na SR, SO, SA i SN; nowe przechodzą indeksowanie, wektory i wczytanie | sesja 15.09; dec. 6, 10 | 2.B6 — zob. S2 |
| Z22 | CBOSA: `robots.txt` nie obchodzimy; tylko legalny kanał | PLAN-PRAC §5 | 2.B5 |
| Z23 | Tezy dla orzeczeń bez tezy: paczki 1 000 × 100, miks czterech szczebli w każdej paczce i w każdej połowie po 50, „najwyższy” = SN + NSA; generowanie na RunPod **mocniejszym modelem niż Pan Paragraf** (tamte tezy były słabe); rozważane 4 × H100 | sesja 15.09; PLAN-PRAC §6 | 4.C4 — zob. S4 |
| Z24 | Linia orzecznicza: jedno cytowanie tworzy linię; 6–10 najlepiej dopasowanych wiązań = linia ugruntowana; miernik zapisany przy wiązaniu | dec. 44, 45 | 4.C6 |
| Z25 | Orzeczenie nie traci ważności; przy każdym źródle zapisany horyzont kompletności | dec. 24, 25 | 3.C3, 11 |

**Środowisko i sposób pracy**

| Nr | Zalecenie | Źródło | Gdzie w planie |
|---|---|---|---|
| Z26 | Wszystko od LEX pod `/danaco/projekty/danaco-lex`; nic do sąsiednich projektów; baza instytucji to osobny projekt | sesja 15.09; dec. 18 | Etap 3 |
| Z27 | Robocze → przedsionek → produkcja; wejście przestawieniem wskaźnika; poprzednie pokolenie obok jako szybka podmiana | sesja 15.09; CLAUDE.md | 2.3, Etap 6 |
| Z28 | Masowe liczenie (wektory, tezy) **na podach RunPod**, nie na serwerze; poza serwer wychodzą wyłącznie etykiety; jedno ujście do Qdranta po stronie serwera; pliki przez SSH | dec. 17, 39; PLAN-PRAC §8 | 2.1, Etap 5 |
| Z29 | Pracować agentami, żeby przyspieszyć — w limitach z rozdz. 2.1 | sesja 15.09 | rozdz. 2 |
| Z30 | Reguły jakości miary: miara pyta bazę o byt, nie o adnotację; bramka porównuje kierunek, nie odległość; poprawka, po której miara nie drgnęła, jest podejrzana; liczba z rozkładem po typie bytu; zestaw kontrolny o znanym wyniku; liczba policzona dwa razy niezależnie | PLAN-PRAC §9 | 2.5 |

### 1.6 Sprzeczności do rozstrzygnięcia

Zlecenie z 15.09 wieczorem („domknąć wszystkie źródła, wszystko dociągnięte z internetu”)
stoi wobec wcześniejszych decyzji. Plan niczego tu nie przesądza sam.

| Kod | Sprzeczność | Co robi plan do rozstrzygnięcia |
|---|---|---|
| S1 | Pobieranie skanów i OCR aktów (1.A3, 1.A4) wobec dec. 7 („skanów nie pobieramy”), 41 („OCR zamknięty na 18 787 stronach”) i 42 („pozyskiwanie zamknięte”) | kroki 1.A3 i 1.A4 **nie ruszają** bez potwierdzenia; reszta Etapu 1 idzie |
| S2 | Cel 3,2 mln (Z21) wobec pomiaru z 15.09: sądy powszechne w Portalu MS są wyczerpane (~208 nowych), a jedyna duża luka to NSA/WSA 2021–2026 (~543 tys.) zablokowana `robots.txt` | 2.B6 najpierw mierzy wszystkie legalne kanały dla SR/SO/SA/SN; jeśli nie dadzą 400 tys., cel zależy od D2 |
| S3 | Prawo miejscowe — dec. 40 („nie”) | **rozstrzygnięte**: poza zakresem; wydanie 3.0.0 błędnie wystawiło to jako decyzję |
| S4 | Tezy — dec. 33 („koniec autotez”) wobec późniejszego polecenia tezowania paczek mocniejszym modelem | plan przyjmuje polecenie późniejsze; model i koszt w D9 |
| S5 | Jednostki aktów nowelizujących (53 193) w wektorach | zgodnie z Z4 — nie dokładać; czeka na potwierdzenie (D14) |
| S6 | Podjednostki ust/pkt/lit w wektorach | czeka (D11) |

## 2. Zasady pracy w orkiestracji

### 2.1 Limity

| Limit | Wartość | Jak pilnować |
|---|---|---|
| Orkiestracje równolegle | **≤ 3** (oznaczenia A, B, C) | koordynator nie uruchamia czwartej, dopóki jedna z trzech nie zwróci wyniku |
| Agenci w orkiestracji równolegle | **≤ 5** | skrypt workflow: `parallel` najwyżej po 5 wywołań; kolejne kroki tej samej orkiestracji dopiero po zwolnieniu miejsca |
| Agenci łącznie w jednej chwili | ≤ 15 | wynika z dwóch wierszy wyżej |
| Koordynator | 1 — sesja główna | pracuje równolegle z orkiestracjami; nie liczy się do limitu agentów |
| Liczenie masowe (wektory, tezy) | **pody RunPod**; jedno ujście do Qdranta po stronie serwera (Z28) | na serwerze wyłącznie awaryjnie: 1 proces, 8 wątków — trzy procesy dają +13 % za cenę 23 rdzeni |
| Procesy OCR | ≤ 8 łącznie na serwerze | 24 rdzenie bez GPU; reszta dla usługi zapytań i agentów |
| Zapisujący do produkcyjnego klastra | **1 naraz — koordynator** | przed biegiem `pg_stat_activity`; zapis masowy wyłącznie po migawce |

### 2.2 Modele agentów

| Rola | Model | Kiedy |
|---|---|---|
| analiza, parser, bramka, rozstrzygnięcie zakresu, dokument | `claude-opus-4-8` | zadania wymagające osądu i pomiaru na próbce z prawdą ręczną |
| pobieranie, sprawdzanie plików, liczenie, przenosiny wg listy | `claude-haiku-4-5-20251001` | zadania mechaniczne z gotową kartą zlecenia |
| **zakazane** | aliasy `opus` i `fable` oraz `claude-opus-5`, `claude-fable-5-1` | alias `opus` wskazuje dziś Opus 5 — wyższy niż dopuszczony |

W wywołaniu agenta model podaje się **jawnym identyfikatorem**. Jeżeli narzędzie
orkiestracji przyjmie wyłącznie alias, zadanie analityczne wykonuje koordynator,
a agentom zostają zadania mechaniczne na `haiku`.

### 2.3 Podział odpowiedzialności

| Kto | Wolno | Nie wolno |
|---|---|---|
| Agent | pobierać do właściwego katalogu `zrodla/`; pracować na sucho; budować w schemacie `*_budowa` albo w kolekcji z przyrostkiem wersji; pisać kod i test; mierzyć | pisać do tabel produkcyjnych; przestawiać aliasów i schematów; kasować; commitować na `main`; obchodzić `robots.txt` i regulaminów |
| Koordynator | migawka; zapis na produkcję partiami; przestawienie wskaźnika; rejestr luk; wskaźnik trafień; commit; decyzja o cofnięciu | uruchomić zapis bez migawki; uznać etap bez bramki |

### 2.4 Karta zlecenia agenta — wzór obowiązkowy

Każdy agent dostaje kartę o tych polach; bez nich zlecenie nie wychodzi.

| Pole | Treść |
|---|---|
| Cel | jedno zdanie z liczbą, np. „pobrać 3 359 dokumentów ETPCz wskazanych w wykazie” |
| Wejście | ścieżki plików i zapytań — pełne, pod `/danaco/projekty/danaco-lex` |
| Wynik | katalog docelowy, nazwa metryki `dzienniki/metryki/METRYKA-<zadanie>.json`, log `dzienniki/agenci/AGENT-<zadanie>.log` |
| Zakazy | z tabeli 2.3 oraz: nic poza katalogiem projektu, nic w katalogu sesyjnym |
| Bramka | liczba sprawdzalna maszynowo i próbka ręczna z wynikiem |
| Raport | liczby, rozkład po typie bytu, przykłady dobre i złe, błędy z powodami, czas |

### 2.5 Bramka etapu

Etap jest domknięty, gdy łącznie:

1. pozycja rejestru luk osiąga granicę albo każdy pozostały byt ma nazwany powód;
2. zapytanie mierzące pozycję sprawdzono na znanym przypadku;
3. wskaźnik trafień (`kontrola/wskaznik_trafien.py`) nie spada o więcej niż 1 pp w żadnym zestawie;
4. `baza/walidacja/walidacja_budowy.py` nie zgłasza nowego werdyktu czerwonego;
5. **nowe albo zmienione źródło ma wpis w manifeście źródeł z sumą kontrolną i skryptem pobrania** — warunek dopisany w tym wydaniu;
6. pomiar spełnia reguły jakości Z30, a wynik nie narusza żadnego zalecenia z rozdz. 1.5.

## 3. Mapa faz i obsada orkiestracji

```mermaid
flowchart LR
  F0[Faza I<br/>Etap 0<br/>zabezpieczenie] --> F1[Faza II<br/>Etap 1 i 2<br/>źródła]
  F1 --> B1{bramki<br/>źródeł}
  B1 --> F2[Faza III<br/>Etap 3<br/>sprzątanie]
  F2 --> B2{test<br/>odtwarzalności}
  B2 --> F3[Faza IV<br/>Etap 4<br/>obróbka]
  F3 --> F4[Faza V<br/>Etap 5 i 6<br/>wektory, produkcja]
  F4 --> F5[Faza VI<br/>Etap 7<br/>odbiór]
```

| Faza | Orkiestracja A (≤ 5) | Orkiestracja B (≤ 5) | Orkiestracja C (≤ 5) | Koordynator |
|---|---|---|---|---|
| I — Etap 0 | — | — | — | commit, migawka, rejestr luk, stan bazy |
| II — Etap 1–2 | **akty prawne**: świeżość ELI, pobranie tekstów, OCR | **orzecznictwo**: Portal, SN, KIO, TSUE, ETPCz, TK, kanał NSA/WSA | **spis porządku** — tylko odczyt: rozproszenie, ścieżki w kodzie, manifest źródeł, klasyfikacja katalogów, git | dokończenie wczytania treści orzeczeń; wczytania z A i B po bramkach |
| III — Etap 3 | **przenosiny źródeł i wytworów** | **ścieżki w kodzie i dowiązania** | **dokumentacja, manifest, git** | kopia przed przenosinami; test odtwarzalności |
| IV — Etap 4 | **rozbiór aktów i naprawy tekstu** | **drzewo aktów** | **metadane i podpięcie orzecznictwa** | wczytania przez schemat `_budowa` i podmianę |
| V — Etap 5–6 | **etykiety i kontrola wektorów** | **silniki aktualizacji** | **przedsionek i wskaźnik trafień** | jeden bieg liczenia wektorów; przestawienie aliasów |
| VI — Etap 7 | **odbiór** — 5 agentów kontrolnych | — | — | werdykt, raport, PR |

Faza II jest jedyną, w której orkiestracja C pracuje nad sprzątaniem przed domknięciem
źródeł — **wyłącznie spisuje, niczego nie przenosi**. Dzięki temu Faza III rusza z gotową
listą przeniesień, a kolejność „źródła, potem sprzątanie” zostaje zachowana.

## 4. Etap 0 — Zabezpieczenie stanu

Wykonawca: koordynator, bez agentów. Nic w tym etapie nie zmienia danych.

| Krok | Czynność | Wynik | Bramka |
|---|---|---|---|
| 0.1 | `pg_stat_activity`, `ps`, jednostki systemd — czy żadna inna sesja nie pisze do `lex` | wpis w dzienniku | brak obcych zapisów |
| 0.2 | commit 192 zmian kodu na gałęzi roboczej, podzielony na obszary (ładowanie, naprawy, katalogowanie, kontrola, usługi); `gitleaks` przed commitem | commity na gałęzi | `gitleaks` czysty |
| 0.3 | 33 skasowane dokumenty: `git show HEAD:<plik>` do `dokumentacja/archiwum/` — nic nie ginie przed decyzją D10 | archiwum dokumentów | 33 pliki odtworzone |
| 0.4 | **nowa migawka** `produkcja/silniki/migawka.py` (baza 37 GB, stara z 17:25 nie obejmuje treści orzeczeń) i migawki Qdranta wszystkich kolekcji | `bazy-danych/lex-migawka`, `qdrant-migawki` | `baza/kopia/sprawdz_odtworzenie.sh` — werdykt „odtwarzalna i zgodna” |
| 0.5 | przeniesienie słownika `pl_PL.dic` z katalogu sesyjnego do `.narzedzia/ocr/` i poprawka `katalogowanie/ocr-akty/ZASADY.md` | tor OCR niezależny od sesji | brak ścieżki sesyjnej w `ZASADY.md` |
| 0.6 | `kontrola/rejestr_luk.py` — pełny pomiar po biegach wieczornych | `REJESTR-LUK.json` | pozycje zgodne z rozdz. 1 |
| 0.7 | `kontrola/wskaznik_trafien.py pomiar` — punkt odniesienia dla bramek | `kontrola/wskaznik/WSKAZNIK-<czas>.json` | pomiar zapisany |
| 0.8 | wolne miejsce: `df` (dziś 348 GB wolne) i przycinanie WAL (`danaco-lex-przycinaj-wal.service`) | wpis w dzienniku | ≥ 150 GB wolnego |

Czas: około 2 h, w tym migawka z odtworzeniem.

## 5. Etap 1 — Źródła: akty prawne

Orkiestracja **A**, pięciu agentów. Cel etapu: każdy akt z rejestru ELI ma w `zrodla/akty-prawne`
najlepszą dostępną postać tekstu albo nazwany powód, dlaczego jej nie ma, a baza ma to wczytane.

| Krok | Agent i model | Zadanie | Wejście | Wynik | Bramka |
|---|---|---|---|---|---|
| 1.A1 | A1 `opus-4-8` | **Świeżość rejestru ELI.** Pobrać świeży rejestr metadanych DU i MP (13 s wg `ZRODLA-AKTY-ELI-SEJM.md`); porównać z `akty.akt` i z wykazem kanonicznym; rozstrzygnąć różnice DU 2026 (832/1 209), DU 2025 (1 312/1 900), MP 2026 (897/911): filtr wykazu czy brak; wykaz aktów nowych, zmian statusu mocy, nowych postaci `U`/`T` od 14.09; wykaz dat spoza zakresu (rok 2206) | API ELI, `eli-rejestr-2026/rejestr-164434-aktow.json` | `eli-rejestr-2026/rejestr-<data>.json`, `wykaz/DELTA-<data>.jsonl` | każda różnica ma powód; próbka 50 ręcznie zgodna |
| 1.A2 | A2 `haiku` | **Pobranie postaci tekstowych**: wszystkie `U`, `T`, `H` z delty 1.A1; 662 brakujące HTML; 12 plików poniżej 2 kB; 127 aktów z lepszą postacią. Zapis atomowy, dostępność mierzona rozmiarem treści, nie kodem HTTP | delta 1.A1 | `eli-U/`, `eli-T/`, `eli-sejm-html/` | 0 plików pustych; liczba pobranych = liczba z wykazu |
| 1.A3 | A3 `haiku` | **Warunkowo — sprzeczność S1.** **Pobranie skanów `O`** dla aktów `tylko-skan` bez pliku lokalnego — najpierw 10 384 w mocy, potem pozostałe; sprawdzenie nagłówka `%PDF`; P ≤ 32 | `akty.akt` gdzie `brak_tekstu_powod='tylko-skan'` | `eli-O/` | każdy akt: plik albo powód |
| 1.A4 | A4 `opus-4-8` | **Warunkowo — sprzeczność S1.** **OCR aktów obrazowych w mocy** wg `katalogowanie/ocr-akty/ZASADY.md`: warstwa tekstowa, gdy ≥ 80 % wyrazów poprawnych, inaczej Tesseract `pol`; kontrola udziałem słownika; kolejność: ustawy, rozporządzenia (4 339), konwencje i umowy, oświadczenia rządowe (4 645) na końcu; ≤ 8 procesów. **Najpierw pomiar tempa na 100 aktach**, potem harmonogram | skany z 1.A3 | `eli-O-ocr/`, wykaz jakości | mediana udziału słownika ≥ 85 %; akty poniżej 70 % z powodem `ocr-nieuzyteczny` |
| 1.A5 | A5 `opus-4-8` | **Karty decyzji zakresu** (bez pobierania): 2 488 aktów nowelizowanych wyłącznie z postacią `H`; EUR-Lex CELLAR — 556 720 ekspresji polskich, poza bazą; licencja i koszt każdej opcji, liczby | dokumenty `ZRODLA-*`, rejestr | `dokumentacja/decyzje/KARTA-D3-D4.md` | każda opcja z liczbą i kosztem czasu |
| 1.K | koordynator | po bramkach 1.A1–1.A2: migawka → `baza/ladowanie/akty_tekst.py --tryb wstaw` (na sucho: 19 146 aktów z `H`, 0 nowelizowanych, `akt_tekst` 91 309 → 110 362); po 1.A4 wczytanie postaci `O-ocr`; nowe akty z delty do wykazu przez schemat `_budowa` | wyniki A1–A4 | baza | rejestr luk, wskaźnik trafień |

**Bramka Etapu 1**

| Pozycja | Granica |
|---|---|
| `akt-w-mocy-tekst-nie-wczytany` | 0 |
| różnica rejestr ELI z dnia pomiaru ↔ `akty.akt` | 0 albo każdy akt z powodem |
| `akt-w-mocy-tylko-skan` | wyłącznie akty, dla których OCR dał wynik poniżej progu, z powodem |
| `akt-w-mocy-bez-tekstu` | ≤ 32 + `ocr-nieuzyteczny` + `tylko-brzmienie-oglaszane` (do decyzji D4) |
| żaden akt nowelizowany nie ma tekstu postaci `H` | 0 |
| manifest źródeł | wpis dla każdego nowego katalogu i pliku rejestru |

Czas zmierzony dla pobrań: zestaw roboczy ELI (U, T, W, H) 22 min, komplet `O` 2 h 20 min.
Czas OCR — z pomiaru w 1.A4.

## 6. Etap 2 — Źródła: orzecznictwo

Orkiestracja **B**, pięciu agentów. Równolegle z Etapem 1. Cel: każde orzeczenie w bazie ma
treść albo nazwany powód, a przyrost od ostatniego pobrania każdego kanału jest pobrany.

| Krok | Agent i model | Zadanie | Wejście | Wynik | Bramka |
|---|---|---|---|---|---|
| 2.K1 | koordynator | **Dokończenie biegu treści** — natychmiast po migawce z 0.4: `baza/ladowanie/orzeczenia_tresc_partiami.py --tryb wstaw --tory portal,sn,plikowe` (bieg 59 przeszedł tylko `korpus`); dziennik `dzienniki/orzeczenia-tresc-partiami.jsonl` | źródła na dysku | treść w bazie | liczba bez treści maleje po każdym torze |
| 2.B1 | B1 `opus-4-8` | **Rozpoznanie 309 235 orzeczeń powszechnych** z `portal-ms-indeks` bez treści: ile ma plik w `portal-ms-tresc`, ile to sama sentencja albo zapowiedź, ile trzeba pobrać; wynik liczbą z rozkładem po sądzie i roku | baza, `portal-ms-indeks`, `portal-ms-tresc` | `wykaz/BRAKI-PORTAL-<data>.jsonl` | suma grup = 309 235 |
| 2.B2 | B2 `haiku` | **Portal MS**: pobranie treści z 2.B1 przez `apiorzeczenia.wroclaw.sa.gov.pl/ncourt-api` (P = 32), przyrost od 11.09, przygotowanie do wczytania `portal-ms-brakujace` (16 763 nowe, 18 558 do podniesienia; 9 681 wątpliwych do kolejki ręcznej) | wykaz 2.B1 | `portal-ms-tresc/`, `portal-ms-brakujace/` | liczba pobranych = wykaz; 0 plików pustych |
| 2.B3 | B3 `haiku` | **Trybunały i SN**: ETPCz — 3 359 dokumentów z HUDOC i wczytanie 6 217 z dysku; TSUE — przyrost CELLAR 2025–2026 i 14 094 pliki z dysku do toru `plikowe`; TK — 1 610 z `ipo.trybunal.gov.pl` (P = 6); SN — 3 219 bez treści i przyrost 2026 przez proxy `sn.pl` (P = 8) | wykazy braków z bazy | `etpcz-hudoc/`, `tsue-cellar/`, `tk-ipo/`, `sn/` | każdy wiersz: plik albo powód |
| 2.B4 | B4 `haiku` | **KIO**: 25 619 bez treści — PDF z `orzeczenia.uzp.gov.pl` (1,21 PDF/s przy P = 6, około 6 h), wydobycie tekstu, przyrost 2026 | wykaz braków | `kio-uzp/` | każdy wiersz: plik albo powód |
| 2.B5 | B5 `opus-4-8` | **Kanał NSA/WSA 2021–2026** (~543 tys.) — **bez pobierania**: projekt wniosku o udostępnienie danych w trybie ustawy o otwartych danych i ponownym wykorzystywaniu informacji sektora publicznego; ocena zawartości i legalności `JuDDGES/pl-nsa` (brak licencji) wyłącznie jako materiału do decyzji | `ZRODLA-ORZECZNICTWO-POLSKIE.md`, `AGENT-cbosa.log` | `dokumentacja/decyzje/KARTA-D2-NSA-WSA.md`, projekt wniosku | gotowe do podpisu Operatora |
| 2.B6 | B1 `opus-4-8` po zwolnieniu miejsca | **Cel Operatora ≥ 3,2 mln orzeczeń (Z21)**: pomiar wszystkich legalnych kanałów dla SR, SO, SA, SN (Portal MS `ncourt-api`, proxy `sn.pl`, zbiory otwarte z licencją) — ile orzeczeń **nowych, z pełną treścią, bez duplikatów** (porównanie po `sygnatura_norm` + data + organ); potem pobranie przez B2–B4, indeksowanie, etykiety i wczytanie przez `orzecznictwo_budowa` | kanały z `ZRODLA-ORZECZNICTWO-POLSKIE.md`, baza | `wykaz/NOWE-ORZECZENIA-<data>.jsonl`, karta S2 | liczba nowych z rozkładem po sądzie i roku; 0 duplikatów w próbce 500 |
| 2.K2 | koordynator | wczytanie wyników 2.B2–2.B4 torem `plikowe` i `orzeczenia_tresc_partiami.py`; nowe orzeczenia z przyrostu przez wykaz v4 w schemacie `orzecznictwo_budowa` | wyniki B2–B4 | baza | rejestr luk, wskaźnik trafień |

**Bramka Etapu 2**

| Pozycja | Granica |
|---|---|
| `orzeczenie-bez-tresci` | każdy wiersz z powodem: `brak-w-zrodle`, `sama-sentencja`, `kanal-zablokowany` |
| `orzeczenie-tresc-poza-baza` | 0 |
| przyrost od ostatniego pobrania każdego kanału (Portal, SN, KIO, TSUE, ETPCz, TK) | pobrany i wczytany |
| wczytane orzeczenia mają `znakow_tresci > 0` | 100 % |
| NSA/WSA 2021–2026 | karta D2 złożona u Operatora; luka nazwana w rejestrze |

## 7. Etap 3 — Sprzątanie i porządek źródeł

Rusza **dopiero po bramkach Etapu 1 i 2**. Cel Operatora: źródła leżą przy źródłach,
nic nie jest rozrzucone po serwerze, a za dwa tygodnie da się z nich odbudować bazę.

### 7.1 Przygotowanie — orkiestracja C w Fazie II (tylko odczyt)

| Krok | Agent i model | Zadanie | Wynik |
|---|---|---|---|
| 3.C1 | C1 `opus-4-8` | **Spis rozproszenia poza projektem**: katalogi sesyjne `/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/*` (602 MB), `/danaco/uzytkownik/root/tmp`, `danaco-core/baza-lex`, `danaco-core/baza-lex-data`, `danaco-core/wspolne-data`; dla każdego pliku: czy należy do LEX, czy odwołuje się do niego kod, czy da się go odtworzyć, miejsce docelowe | `dokumentacja/porzadek/ROZPROSZENIE.json` |
| 3.C2 | C2 `opus-4-8` | **Spis ścieżek w kodzie**: każde odwołanie do starych nazw w `zrodla/`, do katalogów sesyjnych, do `/danaco/aktualizacje`, `/danaco/kopie`, `/danaco/bazy-danych`, `/danaco/qdrant`; mapa stara → kanoniczna | `dokumentacja/porzadek/SCIEZKI.json` |
| 3.C3 | C3 `opus-4-8` | **Manifest źródeł**: dla każdego katalogu `zrodla/`: skąd, kiedy pobrano, skrypt pobrania z `pozyskiwanie/` albo `katalogowanie/`, licencja, liczba plików i rekordów, suma kontrolna drzewa, czy wczytane i którym ładowaczem | `zrodla/MANIFEST-ZRODEL.json` (projekt) |
| 3.C4 | C4 `haiku` | **Klasyfikacja katalogów projektu**: źródło, wytwór odtwarzalny, wytwór nieodtwarzalny, kod, dziennik, zbędne — dla `zrodla/wyciag`, `zrodla/poza-baza`, `bazy/robocze`, pustych `bazy/*`, `uslugi/indeksy`, `.narzedzia`, `dzienniki`, `katalogowanie`, `baza/naprawa`, `err18.log`, 117 dowiązań i 9 starych nazw w `zrodla/` | `dokumentacja/porzadek/KLASYFIKACJA.json` |
| 3.C5 | C5 `opus-4-8` | **Git**: podział pozostałych zmian na commity, stan 33 dokumentów i 23 plików `instytucje-*` (czy należą do `danaco-lex-instytucje`), `.gitignore` dla wytworów, `gitleaks` na historii | `dokumentacja/porzadek/GIT.md` |

### 7.2 Układ docelowy

| Katalog | Zawiera | Nie zawiera |
|---|---|---|
| `zrodla/akty-prawne` … `komentarze`, `poza-baza` | wyłącznie materiał pobrany ze świata, w postaci surowej, z `README.md` i wpisem w manifeście | wytworów, wektorów, pamięci podręcznych, starych nazw |
| `zrodla/MANIFEST-ZRODEL.json`, `zrodla/ZRODLA.md` | jedyny opis źródeł, generowany skryptem `katalogowanie/metryki_katalogow.py` | ręcznie przepisanych liczb |
| `bazy/wytwory/` | wykazy, etykiety, pliki `.f32`, TSV do wczytania — wszystko, co da się odtworzyć z `zrodla/` i kodu | źródeł |
| `bazy-danych/` | klaster, Qdrant, migawki, WAL, sekrety | bez zmian |
| `pozyskiwanie/` | cały kod pobierania, także dziś w `katalogowanie/pobieranie-*` | danych |
| `baza/`, `katalogowanie/`, `kontrola/`, `uslugi/` | kod | wyników agentów, danych |
| `dzienniki/{agenci,biegi,metryki}/` | logi i metryki, podział po rodzaju | plików luzem w korzeniu |
| `dokumentacja/`, `dokumentacja/archiwum/` | dokumenty obowiązujące i zarchiwizowane | kopii roboczych |

### 7.3 Wykonanie — Faza III

| Krok | Wykonawca | Czynność | Bramka |
|---|---|---|---|
| 3.0 | koordynator | migawka; lista przeniesień z 3.C1–3.C4 zatwierdzona; zasada: `mv` w obrębie jednego systemu plików (zachowuje dowiązania twarde — `ZRODLA.md` ostrzega, że materiał z dysku kopii jest wpięty dowiązaniami twardymi); kasowanie wyłącznie przez `/danaco/programy/bin/rm` (kosz) | lista w `dokumentacja/porzadek/PRZENIESIENIA.tsv` |
| 3.A1 | A1 `haiku` | **ratunek z katalogów sesyjnych**: pliki LEX z 3.C1 do `zrodla/` albo `bazy/wytwory/` | 0 odwołań kodu do katalogów sesyjnych |
| 3.A2 | A2 `haiku` | **wytwory z `zrodla/`** do `bazy/wytwory/`: `zrodla/wyciag/wektory`, `wyciag/naprawa`, `wyciag/tezy-paczki`; pliki `*-porzucone.f32` i `*-zbedne-*.f32` do kosza | `zrodla/` bez wytworów wg 3.C4 |
| 3.A3 | A3 `haiku` | **scalenie starych nazw w `zrodla/`**: 9 starych nazw i 117 dowiązań — dopiero po 3.B2 | 0 dowiązań w `zrodla/` |
| 3.A4 | A4 `haiku` | **wyniki agentów w kodzie**: `katalogowanie/ocr-akty/agent-*` (wyniki do `zrodla/akty-prawne/eli-O-ocr`, logi do `dzienniki/agenci`), `katalogowanie/dedup-WSA-NSA`, `katalogowanie/pobieranie-*` → `pozyskiwanie/` | `katalogowanie/` zawiera wyłącznie kod |
| 3.A5 | A5 `haiku` | **dzienniki i korzeń**: `dzienniki/` na trzy podkatalogi, `err18.log`, `commit*.log`, `baza/naprawa` ↔ `baza/naprawy`, puste `bazy/*` | korzeń projektu bez plików roboczych |
| 3.B1 | B1 `opus-4-8` | **jeden moduł ścieżek**: stałe `KORZEN`, `ZRODLA_*`, `WYTWORY`, `DZIENNIKI` w jednym pliku wspólnym dla `baza/`, `katalogowanie/`, `kontrola/`, `uslugi/`, `pozyskiwanie/` | test importu wszystkich modułów |
| 3.B2 | B2 `opus-4-8` | **przepięcie ponad 40 skryptów** na moduł ścieżek wg mapy 3.C2 | `rg` — 0 odwołań do starych ścieżek i katalogów sesyjnych |
| 3.B3 | B3 `opus-4-8` | **uruchomienie na sucho** każdego ładowacza i sprawdzianu po przepięciu (`pytest` dla `*_test.py`, tryby `na-sucho`) | wszystkie przechodzą |
| 3.B4 | B4 `opus-4-8` | **`.narzedzia/` (1,2 GB)** do `/danaco/programy` z wpisem w `/context/rejestr` — po decyzji D8; `uslugi/indeksy` (3,8 GB) — do `bazy/wytwory/indeksy` z przepięciem usługi przez przedsionek | usługa zapytań działa po przeładowaniu |
| 3.C6 | C1 `opus-4-8` | **dokumentacja źródeł**: `ZRODLA.md`, `DRZEWO.md`, `METRYKA.md` każdego komponentu wygenerowane z manifestu; `README.md` w każdym katalogu źródłowym | dokumenty zgodne z dyskiem |
| 3.C7 | C2 `opus-4-8` | **dokumentacja projektu**: jeden indeks `dokumentacja/README.md`, plany zastąpione do `archiwum/`, `CLAUDE.md` projektu uzupełniony o układ z 7.2 | brak dwóch dokumentów o tym samym przedmiocie |
| 3.C8 | C3 `opus-4-8` | **git**: commity po obszarach, `.gitignore` dla `bazy/wytwory`, `gitleaks`, PR gałęzi roboczej do `main` | PR otwarty, `gitleaks` czysty |
| 3.K | koordynator | **test odtwarzalności** (rozdz. 7.4) | werdykt zielony |

### 7.4 Test odtwarzalności — dowód, że ze źródeł da się zbudować bazę

To jest bramka całego sprzątania i odpowiedź na obawę „za dwa tygodnie z tych źródeł nic nie zbudujesz”.

1. Świeży klon repozytorium w katalogu tymczasowym projektu; **żadnego pliku spoza `zrodla/` i gita**.
2. Budowa w schematach `*_budowa` próbki: 1 000 aktów (w tym 100 z OCR), 10 000 orzeczeń ze wszystkich organów, 5 000 tez z normą, jednostki tych aktów.
3. Porównanie z produkcją: liczby, sumy kontrolne tekstów, jednostki, powiązania.
4. Na sucho pełne biegi ładowaczy wykazu aktów i orzeczeń na całych źródłach.

Bramka: zgodność próbki 100 %; pełne biegi na sucho kończą się bez błędu brakującego pliku.

## 8. Etap 4 — Obróbka: rozbiór, drzewo aktów, naprawy

Wszystkie zapisy przez schemat `_budowa` i podmianę (CLAUDE.md projektu, „Wejście na produkcję”).

### 8.1 Orkiestracja A — rozbiór aktów i naprawy tekstu

| Krok | Agent i model | Zadanie | Bramka |
|---|---|---|---|
| 4.A1 | A1 `opus-4-8` | segmentacja nowych tekstów z Etapu 1 i 2 682 ustaw i rozporządzeń w mocy bez jednostek (`baza/naprawy/16_segmentacja_aktow_w_mocy.py`); 13 aktów po poprawie typu | precyzja ≥ 98 % na próbie ręcznej |
| 4.A2 | A2 `opus-4-8` | 800 sygnałów N6 i 201 odrzutów `w-tekscie-inny-akt` | każdy akt: jednostki albo powód |
| 4.A3 | A3 `opus-4-8` | naprawa kodowania MacCE: 8 915 tekstów aktów i 25 297 brzmień, z kopią cofnięcia | próbka 200 bez znaków `˝`, `´` |
| 4.A4 | A4 `haiku` | 73 jednostki bez brzmienia; 90 tekstów wadliwych; daty aktu spoza zakresu | pozycje rejestru = 0 albo powód |
| 4.A5 | A5 `opus-4-8` | sprawdzian precyzji podjednostek (lit 38 687, pkt 135 313, ust 106 578) na próbie ręcznej | precyzja ≥ 98 % |

### 8.2 Orkiestracja B — drzewo aktów

| Krok | Agent i model | Zadanie | Bramka |
|---|---|---|---|
| 4.B1 | B1 `opus-4-8` | parser odnośników satelita → macierzysty: dziś 13 287 krawędzi na 35 583 satelity; rola „tekst jednolity” dla 7 010 obwieszczeń; pierwszy człon adresu wieloczłonowego jako akt pierwotny; odsiew cytatu w środku zdania | ≥ 95 % na próbce z prawdą ręczną **przed** zapisem masowym |
| 4.B2 | B2 `opus-4-8` | przypisanie dziedziny ustawom macierzystym (dziś 760 z 41 686) z 60 dziedzin `wspolne.dziedzina`; dziedziczenie przez satelity | ≥ 95 % na próbce; każdy macierzysty w mocy z dziedziną albo powodem |
| 4.B3 | B3 `opus-4-8` | ranking wg Z10 i Z18: macierzysty na pozycji 1, jego satelity niżej (od pozycji 6); przy zapytaniu o artykuł kolejno akt, artykuł, orzecznictwo po normie tezy; dokumenty proceduralne poza wynikami wektorowymi | zestawy kontrolne: „Prawo przewozowe” i 20 podobnych — ustawa na 1; „art. 300 k.k.” i 20 podobnych — kodeks, artykuł, orzeczenia z normą tego artykułu, 0 dokumentów proceduralnych w pierwszej dziesiątce |
| 4.B4 | B4 `opus-4-8` | widok repozytorium dziedzina → ustawa → satelity (`uslugi/repozytorium`) | zrzut i test odpowiedzi API |
| 4.B5 | B5 `haiku` | wpięcie `wspolne.alias_skrotu` w `uslugi/zapytania/skroty.py` przez przedsionek (Z7): każdy wariant skrótu sprowadzony do jednego aktu przed torem wektorowym; `uslugi/zapytania/test_skroty.py` | 0 błędów; „art. 415 KC”, „art. 415 k.c.”, „art. 415 k. c.”, „art. 415 kodeksu cywilnego” — identyczny wynik; wskaźnik trafień nie spada |

### 8.3 Orkiestracja C — orzecznictwo: metadane, podpięcie, tezy

| Krok | Agent i model | Zadanie | Bramka |
|---|---|---|---|
| 4.C1 | C1 `opus-4-8` | 1 865 orzeczeń TK z `akty.akt` do `orzecznictwo` z zachowaniem powiązań — po decyzji D6 | 0 wierszy `typ='Orzeczenie'` w aktach |
| 4.C2 | C2 `opus-4-8` | metadane: bez sądu 506 506, bez gałęzi 381 782, bez daty 15 358 — reguły na sucho, zakres po decyzji D7; duplikaty 104 245 | próbka ≥ 95 % |
| 4.C3 | C3 `opus-4-8` | podpięcie orzecznictwa do jednostek po nowym rozbiorze (dziś powołania wskazują 4 % jednostek; 928 573 orzeczeń bez przepisu głównego); `norma-bez-jednostki` 7 965 | wzrost pokrycia; próbka ≥ 95 % |
| 4.C4 | C4 `opus-4-8` | tezy dla orzeczeń bez tezy (Z23): paczki z `zrodla/wyciag/tezy-paczki/` (1 000 × 100, miks czterech szczebli, połowy po 50); próba jednej paczki na RunPod **mocniejszym modelem niż Pan Paragraf**, porównanie z tezami Pana Paragrafa i ocena prawnika; koszt dla 4 × H100 — do decyzji D9; bieg masowy po zgodzie, po wczytaniu treści | karta decyzji z oceną jakości i kosztem |
| 4.C6 | C1 `opus-4-8` po 4.C1 | linie orzecznicze wg Z24 po wczytaniu treści i nowych orzeczeń: przeliczenie wiązań i miernika, status ugruntowanej | próbka 100 wiązań ≥ 95 % |
| 4.C5 | C5 `haiku` | kontrola spójności kluczy po zmianach (stare `id` ↔ `danaco_id`, `teza.id` ↔ `teza.nr`) | 0 osieroconych kluczy |

## 9. Etap 5 — Wektory

Liczenie: **pody RunPod** (Z28, dec. 17 i 39 — 6 × L40S, 3 126 wektorów/s); poza serwer
wychodzą wyłącznie etykiety, wektory wracają plikami przez SSH, do Qdranta pisze jedno ujście
po stronie serwera. Na serwerze wyłącznie awaryjnie — jeden proces, osiem wątków. Agenci
przygotowują etykiety i kontrolę. Etykiety budowane ściśle wg Z1–Z9 i Z12.

| Krok | Wykonawca | Zadanie | Czas zmierzony | Bramka |
|---|---|---|---|---|
| 5.1 | koordynator | **wektory tez**: etykiety `etykiety-tezy-v2.jsonl` (894 268; norma tezy na początku etykiety — Z11) na podach, zasilenie `lex_tezy_v1` z kluczem = numer tezy; tezy nie zależą od Etapu 4, więc bieg może ruszyć już w Fazie III | pody: minuty; awaryjnie CPU od pozycji 55 296 ≈ **10,9 h** | `katalogowanie/kontrola_wektorow.py`; 894 268 punktów |
| 5.2 | A1 `opus-4-8` | etykiety przepisów po rozbiorze z Etapu 4 (`katalogowanie/buduj_etykiety_przepisy_final.py`): merytoryczny z nagłówkiem — `numer`, `akt`, `tytul` (Z2); bez nagłówka — `numer`, `akt` (Z3); proceduralny — brak punktu (Z4); rozdział po treści jednostki z progiem 300 liter (Z5); `akt` = pełna nazwa aktu | minuty | zestawy kontrolne: proceduralnych 0 punktów; bez nagłówka 2 wektory, bez urwanych zdań; z nagłówkiem 3 |
| 5.3 | koordynator | `lex_przepisy_v2` — przeliczenie dla jednostek w mocy (dziś 479 817 z podjednostkami; zakres podjednostek — decyzja D11) | ≈ 2–3 h przy 45,5/s | wskaźnik trafień `lex_przepisy_v2` ≥ `lex_przepisy` |
| 5.4a | koordynator przez przedsionek | **najpierw osobno**: przełączenie `uslugi/zapytania/tory.py` z nazwy `lex_przepisy` na alias `przepisy` razem z poprawką porównania rodzaju do `lex_akty` — dziś bez skutku, bo alias wskazuje tę samą kolekcję (Z14) | sekundy | odpowiedzi identyczne przed i po |
| 5.4 | koordynator | przestawienie aliasu `przepisy` na `lex_przepisy_v2` (wektory nazwane, ważona kombinacja — Z6); `lex_przepisy` zostaje jako droga odwrotu; kolekcje `lex_przepisy_rozczl`, `lex_przepisy_trzy` do skasowania po tygodniu (Z15) | sekundy | wskaźnik trafień nowej ≥ starej; zapytania kontrolne na żywo |
| 5.5 | A2 `opus-4-8` | postać etykiety orzeczenia **w granicach Z1 i Z12**: krótka, bez fragmentów uzasadnienia; sygnatura bez nazwy sądu jako tor sygnaturowy; norma tezy jako klucz powiązania z przepisem — pomiar trafności na 5 000 orzeczeń — do decyzji D5 | godziny | karta decyzji z trafnością i kosztem |
| 5.6 | koordynator | `lex_orzeczenia` po decyzji | ≥ 36 h CPU albo około 30 min na kartach | kontrola wektorów, wskaźnik trafień |
| 5.7 | koordynator | wektory aktów `lex_akty` — przeliczenie dla aktów nowych z Etapu 1 i wg drzewa (satelity proceduralne bez własnego wektora opisowego) | minuty | zapytanie „Prawo przewozowe” |

## 10. Etap 6 — Produkcja i świeżość źródeł

| Krok | Wykonawca | Zadanie | Bramka |
|---|---|---|---|
| 6.B1 | B1 `opus-4-8` | **silnik aktualizacji różnicowej** dla każdego kanału z Etapu 1–2 (ELI, Portal MS, SN, KIO, TSUE, ETPCz, TK): pobranie do `zrodla/`, wpis w manifeście, wczytanie do `lex_robocza` | bieg na sucho z tygodniowym przyrostem |
| 6.B2 | B2 `opus-4-8` | przygotowanie: rozbiór, drzewo, etykiety i wektory dla przyrostu (`produkcja/silniki/obieg.py`) | przyrost przechodzi cały obieg na sucho |
| 6.B3 | B3 `opus-4-8` | test i synchronizacja: `test_aktualizacji.py`, `synchronizacja.py` z blokadą doradczą, migawką jako twardą bramką, retencją jednego pokolenia | werdykt zielony na próbie |
| 6.B4 | B4 `haiku` | jednostki systemd i timer (niedziela 24:00–6:00), odpisy w `produkcja/jednostki`, powiadomienie e-mail, wyłącznik `produkcja/aktualizacje/STOP` | pierwszy bieg nocny zakończony zielonym werdyktem |
| 6.C1 | C1 `opus-4-8` | przedsionek: usługa zapytań na aliasach i schematach podmienianych jedną transakcją; porównanie wskaźnika trafień przedsionek ↔ produkcja | ≥ produkcja w każdym zestawie |
| 6.K | koordynator | **kopia poza serwerem** wg decyzji D1: zrzut bazy, migawki Qdranta, manifest źródeł i sam materiał źródłowy nieodtwarzalny z sieci | odtworzenie próbne z kopii zewnętrznej |

## 11. Etap 7 — Odbiór od A do Z

Jedna orkiestracja, pięciu agentów kontrolnych `opus-4-8`, każdy sprawdza inny obszar i nie
naprawia — zgłasza. Koordynator wydaje werdykt.

| Obszar | Agent | Lista kontrolna |
|---|---|---|
| Źródła | O1 | rejestr ELI z dnia odbioru ↔ baza = 0 albo powód; każdy kanał orzecznictwa z przyrostem ≤ 7 dni; manifest z sumami zgodny z dyskiem; 0 plików LEX poza projektem |
| Porządek | O2 | 0 dowiązań i starych nazw w `zrodla/`; 0 wytworów w `zrodla/`; 0 odwołań kodu do katalogów sesyjnych; `git status` czysty; PR scalony |
| Dane | O3 | wszystkie pozycje `REJESTR-LUK.json` zielone albo z nazwaną granicą; `walidacja_budowy.py` zielona; test odtwarzalności zielony |
| Wyszukiwanie | O4 | każde zalecenie Z1–Z19 sprawdzone zestawem kontrolnym („art. 415 KC” w czterech wariantach skrótu, „art. 300 k.k.”, „Prawo przewozowe”, przepis bez nagłówka, przepis proceduralny, sygnatura bez sądu); wskaźnik trafień ≥ pomiar 15.09 w każdym zestawie; kolekcje `lex_przepisy_v2`, `lex_tezy_v1`, `lex_orzeczenia`, `lex_akty` z liczbą punktów równą liczbie bytów; aliasy; zapytania kontrolne drzewa |
| Eksploatacja | O5 | migawka świeża i odtwarzalna; kopia poza serwerem odtworzona próbnie; tygodniowy obieg aktualizacji przeszedł zielono; dokumentacja zgodna ze stanem |

## 12. Decyzje Operatora

Plan nie stoi na tych decyzjach w całości — każda blokuje wyłącznie wskazany krok.

| Kod | Sprawa | Blokuje | Rekomendacja planu |
|---|---|---|---|
| D1 | **kopia poza serwerem** — dziś jedyna kopia leży na tym samym dysku co baza | 6.K, odbiór | uruchomić jak najwcześniej, najpóźniej po Etapie 2 |
| D2 | kanał NSA/WSA 2021–2026 (~543 tys.) — wniosek o udostępnienie danych | kompletność orzecznictwa administracyjnego | podpisać wniosek z karty 2.B5; do czasu odpowiedzi — luka nazwana |
| D3 | akty UE (CELLAR) — czy w zakresie produktu; prawo miejscowe rozstrzygnięte dec. 40 („nie”) | zakres Etapu 1 i odbioru | rozstrzygnąć na karcie 1.A5 |
| D12 | pobieranie skanów i OCR aktów wbrew dec. 7, 41, 42 (S1) | 1.A3, 1.A4 | potwierdzić albo skreślić |
| D13 | cel 3,2 mln orzeczeń, gdy legalne kanały SR/SO/SA/SN nie dadzą 400 tys. (S2) | 2.B6 | decyzja po pomiarze 2.B6, razem z D2 |
| D14 | 53 193 jednostki aktów nowelizujących poza wektorami (S5) | 5.2 | nie dokładać — zgodnie z Z4 |
| D4 | 2 488 aktów nowelizowanych wyłącznie z postacią `H` | `akt-w-mocy-bez-tekstu` | nie brać `H`; sprawdzić, czy ELI wystawiło od 14.09 postać `U` albo `T` |
| D5 | postać etykiety orzeczenia; karty RunPod | 5.6 | decyzja po pomiarze 5.5 |
| D6 | 1 865 orzeczeń TK w tabeli aktów | 4.C1 | wyprowadzić do orzecznictwa |
| D7 | zakres orzeczeń bez sądu i bez gałęzi | 4.C2 | reguły na sucho, zapis po decyzji |
| D8 | `.narzedzia/` do `/danaco/programy` | 3.B4 | przenieść, zgodnie z zasadą serwera |
| D9 | generowanie tez dla orzeczeń bez tezy — koszt i metoda | 4.C4 | decyzja po próbie jednej paczki |
| D10 | 33 dokumenty skasowane z dysku | 3.C7 | zachować w `dokumentacja/archiwum/` |
| D11 | podjednostki ust/pkt/lit w wektorach | 5.3 | decyzja po pomiarze wskaźnika trafień |

## 13. Ryzyka i drogi odwrotu

| Ryzyko | Skutek | Droga odwrotu |
|---|---|---|
| bieg przerwany razem z sesją (tak stanęły E6 i E11) | połowa pracy, miara w stanie pośrednim | biegi przez `nohup` albo jednostkę systemd, z dziennikiem partii i wznowieniem od pozycji; nie w procesie sesji |
| dwie sesje piszą do `lex` | stan pośredni | koordynator jedynym zapisującym; `pg_stat_activity` przed biegiem |
| pobieranie obciąża serwis publiczny | odcięcie dostępu | równoległość z pomiarów `ZRODLA-*`, okno nocne, `robots.txt` i regulamin bez obejść |
| przenosiny psują ścieżki | ładowacze przestają działać | kolejność 3.B1 → 3.B2 → 3.B3 → dopiero 3.A3; `mv` w obrębie systemu plików; kosz zamiast kasowania |
| kasowanie źródła wpiętego dowiązaniem twardym | miejsce się nie zwalnia albo ginie oryginał | spis dowiązań twardych w 3.C4 przed ruchem |
| wczytanie psuje wyszukiwanie | gorsza odpowiedź | bramka wskaźnika trafień; podmiana schematu i aliasu cofana w sekundy |
| OCR daje bełkot | fałszywy tekst prawa | próg udziału słownika; poniżej — `ocr-nieuzyteczny`, bez rozbioru |
| przyrost bazy (dziś 37 GB) wydłuża kopie | dłuższe okno migawki | przycinanie WAL; pomiar czasu migawki w 0.4 jako punkt odniesienia |

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group

---
name: PROPOZYCJA-ARCHITEKTURY
description: Architektura docelowa bazy wiedzy prawnej Danaco LEX z agentem AI — propozycja niezależnego zespołu projektowego B
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: propozycja do oceny weryfikatora
---

# Danaco LEX — Propozycja architektury docelowej bazy wiedzy prawnej

| | |
|---|---|
| **Produkt** | Danaco LEX |
| **Rodzaj** | Baza wiedzy prawnej z agentem AI |
| **Opis** | Baza aktów prawnych z pełnym wersjonowaniem, orzecznictwa, komentarzy i instytucji, z wyszukiwaniem po znaczeniu i agentem AI zwracającym najkrótszą listę najtrafniejszych wyników. |
| **Producent** | Danaco Holding Group Sp. z o.o. |
| **Twórca** | Dariusz Naharnowicz |
| **Wersja** | v1.0 |
| **Status** | Projekt do oceny |
| **Data** | 2026-09-14 |

**Informacje szczegółowe dokumentu:**

| | |
|---|---|
| **Tytuł** | Propozycja architektury docelowej bazy wiedzy prawnej — zespół projektowy B |
| **Klasa dokumentu** | Specyfikacja docelowa |
| **Odbiorcy** | Operator · weryfikator propozycji · architekt wykonawczy · deweloper potoku aktualizacji |
| **Przeznaczenie** | Rozstrzyga architekturę, technologie, schematy baz, indeksowanie, wyszukiwanie z agentem, proces aktualizacji, model linii orzeczniczych i definicję progu 99 %; na jego podstawie powstaje plan budowy |
| **Zakres** | osiem punktów formatu z pkt 7 zlecenia · dwanaście pytań z pkt 5 · skutki reguły wektorowania z pkt 6 · definicja i pomiar progu 99 % · założenia sprzętowe · ryzyka · plan etapów |
| **Poza zakresem** | repozytorium przeglądalne drzewa katalogów — [Projekt architektury bazy](/danaco/projekty/danaco-lex/dokumentacja/PROJEKT-ARCHITEKTURY-BAZY.md) rozdz. 8; interfejs użytkownika; kod potoków; rozpoznanie źródeł aktów lokalnych |
| **Dokument nadrzędny** | [Zlecenie: architektura docelowa bazy wiedzy prawnej](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/wejscie-wspolne/ZLECENIE-ARCHITEKTURA-DOCELOWA.md) |
| **Dokumenty powiązane** | [Projekt architektury bazy](/danaco/projekty/danaco-lex/dokumentacja/PROJEKT-ARCHITEKTURY-BAZY.md) · [Rejestr decyzji Operatora](/danaco/projekty/danaco-lex/dokumentacja/DECYZJE-OPERATORA.md) · [Propozycja słownika gałęzi prawa](/danaco/projekty/danaco-lex/dokumentacja/PROPOZYCJA-SLOWNIK-GALEZI-PRAWA.md) · [Źródła — ELI Sejm](/danaco/projekty/danaco-lex/dokumentacja/ZRODLA-AKTY-ELI-SEJM.md) · [Źródła — orzecznictwo polskie](/danaco/projekty/danaco-lex/dokumentacja/ZRODLA-ORZECZNICTWO-POLSKIE.md) · [Źródła — orzecznictwo europejskie i tezy](/danaco/projekty/danaco-lex/dokumentacja/ZRODLA-ORZECZNICTWO-EUROPEJSKIE-I-TEZY.md) |
| **Źródła normatywne** | zlecenie z 14.09.2026 · `dokumentacja/DECYZJE-OPERATORA.md` · raporty kontroli w `wejscie-wspolne/raporty-kontroli/` · metryki `zrodla/wyciag/METRYKA*.json` i `zrodla/wyciag/naprawa/METRYKA-*.json` · pomiary własne w `zespol-qm3/pomiary/wyniki/` · `/context/rejestr/modele-ai.yaml` |
| **Zasada nadrzędna** | Wektor zgodny z regułą Operatora jest kluczem przepisu, a nie nośnikiem znaczenia; znaczenie zapytania i treści niosą kroki przed wektorem i po nim, a każda deklaracja trafności wymaga pomiaru z przedziałem ufności |

Standard redakcyjny Danaco zastosowano z dostosowaniem metryki produktowej do produktu Danaco LEX;
wiersze metryki produktowej standardu dotyczą zbioru Danaco Console.

---

## Spis treści

1. [Czym jest ta propozycja](#1-czym-jest-ta-propozycja)
   - [1.1 Rozstrzygnięcia w skrócie](#11-rozstrzygnięcia-w-skrócie)
   - [1.2 Stosunek do projektu wcześniejszego](#12-stosunek-do-projektu-wcześniejszego)
   - [1.3 Mapa formatu zlecenia](#13-mapa-formatu-zlecenia)
2. [Podstawa pomiarowa](#2-podstawa-pomiarowa)
   - [2.1 Oznaczenia pochodzenia liczb](#21-oznaczenia-pochodzenia-liczb)
   - [2.2 Pomiary własne zespołu](#22-pomiary-własne-zespołu)
   - [2.3 Liczby przejęte z materiału wejściowego](#23-liczby-przejęte-z-materiału-wejściowego)
3. [Skutki reguły wektorowania](#3-skutki-reguły-wektorowania)
   - [3.1 Reguła i jej tekst wejściowy](#31-reguła-i-jej-tekst-wejściowy)
   - [3.2 Identyczny tekst wejściowy — co to znaczy liczbowo](#32-identyczny-tekst-wejściowy--co-to-znaczy-liczbowo)
   - [3.3 Czego wektor z 150 znaków nie rozróżnia — pomiar modelem](#33-czego-wektor-z-150-znaków-nie-rozróżnia--pomiar-modelem)
   - [3.4 Tytuł aktu w 100 znakach](#34-tytuł-aktu-w-100-znakach)
   - [3.5 Dokumenty bez wektora](#35-dokumenty-bez-wektora)
   - [3.6 Czas, numeracja i indeks górny](#36-czas-numeracja-i-indeks-górny)
   - [3.7 Jak architektura obsługuje skutki bez łamania reguły](#37-jak-architektura-obsługuje-skutki-bez-łamania-reguły)
   - [3.8 Granice interpretacji reguły](#38-granice-interpretacji-reguły)
4. [Proponowana architektura](#4-proponowana-architektura)
   - [4.1 Warstwy i przepływ danych](#41-warstwy-i-przepływ-danych)
   - [4.2 Bazy składowe i reguła zależności](#42-bazy-składowe-i-reguła-zależności)
   - [4.3 Usługi i ich granice](#43-usługi-i-ich-granice)
   - [4.4 Tryby pracy: pełny z agentem i lokalny](#44-tryby-pracy-pełny-z-agentem-i-lokalny)
5. [Uzasadnienie wyboru technologii](#5-uzasadnienie-wyboru-technologii)
   - [5.1 Magazyn podstawowy — PostgreSQL 18](#51-magazyn-podstawowy--postgresql-18)
   - [5.2 Indeks leksykalny — OpenSearch z analizą polszczyzny](#52-indeks-leksykalny--opensearch-z-analizą-polszczyzny)
   - [5.3 Indeks wektorowy — Qdrant](#53-indeks-wektorowy--qdrant)
   - [5.4 Graf cytowań — PostgreSQL i obliczenia wsadowe](#54-graf-cytowań--postgresql-i-obliczenia-wsadowe)
   - [5.5 Modele językowe — Claude przez API i model otwarty na vGPU](#55-modele-językowe--claude-przez-api-i-model-otwarty-na-vgpu)
   - [5.6 Magazyn plików źródłowych i orkiestracja potoku](#56-magazyn-plików-źródłowych-i-orkiestracja-potoku)
   - [5.7 Czego projekt nie wprowadza](#57-czego-projekt-nie-wprowadza)
6. [Struktura baz danych](#6-struktura-baz-danych)
   - [6.1 Klaster, bazy i schematy](#61-klaster-bazy-i-schematy)
   - [6.2 Rejestr tożsamości](#62-rejestr-tożsamości)
   - [6.3 Baza składowa aktów prawnych](#63-baza-składowa-aktów-prawnych)
   - [6.4 Baza składowa orzecznictwa](#64-baza-składowa-orzecznictwa)
   - [6.5 Baza składowa komentarzy](#65-baza-składowa-komentarzy)
   - [6.6 Baza składowa instytucji](#66-baza-składowa-instytucji)
   - [6.7 Linie orzecznicze](#67-linie-orzecznicze)
   - [6.8 Schemat wspólny i wydania](#68-schemat-wspólny-i-wydania)
   - [6.9 Schemat wyszukiwania — klucze wektorów](#69-schemat-wyszukiwania--klucze-wektorów)
   - [6.10 Schemat encji i relacji](#610-schemat-encji-i-relacji)
7. [Architektura indeksowania](#7-architektura-indeksowania)
   - [7.1 Wykaz indeksów](#71-wykaz-indeksów)
   - [7.2 Indeks leksykalny](#72-indeks-leksykalny)
   - [7.3 Indeks wektorowy przepisów](#73-indeks-wektorowy-przepisów)
   - [7.4 Indeksy czasowe, grafowe i fasetowe](#74-indeksy-czasowe-grafowe-i-fasetowe)
   - [7.5 Budżet miejsca](#75-budżet-miejsca)
8. [Architektura wyszukiwania semantycznego](#8-architektura-wyszukiwania-semantycznego)
   - [8.1 Potok zapytania](#81-potok-zapytania)
   - [8.2 Przed wektorem](#82-przed-wektorem)
   - [8.3 Wektor jako rozstrzygnięcie przepisu](#83-wektor-jako-rozstrzygnięcie-przepisu)
   - [8.4 Po wektorze — rozwinięcie i ranking](#84-po-wektorze--rozwinięcie-i-ranking)
   - [8.5 Agent AI — role, narzędzia, granice](#85-agent-ai--role-narzędzia-granice)
   - [8.6 Ranking trafności](#86-ranking-trafności)
   - [8.7 Budżet czasu i kosztu zapytania](#87-budżet-czasu-i-kosztu-zapytania)
   - [8.8 Poufność zapytań](#88-poufność-zapytań)
9. [Proces aktualizacji danych](#9-proces-aktualizacji-danych)
   - [9.1 Cykl tygodniowy](#91-cykl-tygodniowy)
   - [9.2 Pobranie i repozytorium robocze](#92-pobranie-i-repozytorium-robocze)
   - [9.3 Walidacja automatyczna — reguły](#93-walidacja-automatyczna--reguły)
   - [9.4 Walidacja ręczna — plan próbkowania](#94-walidacja-ręczna--plan-próbkowania)
   - [9.5 Weryfikacja powiązań](#95-weryfikacja-powiązań)
   - [9.6 Wersjonowanie aktów w cyklu aktualizacji](#96-wersjonowanie-aktów-w-cyklu-aktualizacji)
   - [9.7 Publikacja i wycofanie](#97-publikacja-i-wycofanie)
   - [9.8 Auto-Tezy w cyklu i zaległość](#98-auto-tezy-w-cyklu-i-zaległość)
   - [9.9 Klasyfikacja tematyczna i streszczenia eksperckie](#99-klasyfikacja-tematyczna-i-streszczenia-eksperckie)
10. [Model budowy linii orzeczniczych](#10-model-budowy-linii-orzeczniczych)
   - [10.1 Graf i jego pomiar](#101-graf-i-jego-pomiar)
   - [10.2 Charakter cytowania](#102-charakter-cytowania)
   - [10.3 Wyznaczanie linii](#103-wyznaczanie-linii)
   - [10.4 Hierarchia wewnątrz linii](#104-hierarchia-wewnątrz-linii)
   - [10.5 Widok orzeczenia](#105-widok-orzeczenia)
   - [10.6 Stabilność linii między wydaniami](#106-stabilność-linii-między-wydaniami)
11. [Próg trafności 99 %](#11-próg-trafności-99-)
   - [11.1 Definicja](#111-definicja)
   - [11.2 Poziomy i miary towarzyszące](#112-poziomy-i-miary-towarzyszące)
   - [11.3 Zbiór kontrolny](#113-zbiór-kontrolny)
   - [11.4 Ocena i sędziowie](#114-ocena-i-sędziowie)
   - [11.5 Rachunek liczebności](#115-rachunek-liczebności)
   - [11.6 Czy próg jest osiągalny](#116-czy-próg-jest-osiągalny)
12. [Odpowiedzi na pytania technologiczne](#12-odpowiedzi-na-pytania-technologiczne)
13. [Założenia sprzętowe](#13-założenia-sprzętowe)
   - [13.1 Pilotaż na danaco-server](#131-pilotaż-na-danaco-server)
   - [13.2 Produkcja docelowa](#132-produkcja-docelowa)
   - [13.3 Rachunek Auto-Tez na vGPU](#133-rachunek-auto-tez-na-vgpu)
14. [Analiza zalet i wad](#14-analiza-zalet-i-wad)
15. [Ryzyka](#15-ryzyka)
16. [Plan wdrożenia etapami](#16-plan-wdrożenia-etapami)
17. [Rozstrzygnięcia do decyzji Operatora](#17-rozstrzygnięcia-do-decyzji-operatora)
18. [Kryteria odbioru](#18-kryteria-odbioru)

---

## 1. Czym jest ta propozycja

Dokument jest propozycją architektury docelowej bazy wiedzy prawnej Danaco LEX, przygotowaną
przez niezależny zespół projektowy „B” na zlecenie Operatora z 14.09.2026. Odpowiada na osiem
punktów formatu z pkt 7 zlecenia, na dwanaście pytań technologicznych z pkt 5, definiuje próg
trafności 99 % wraz z metodą pomiaru, podaje założenia sprzętowe, ryzyka i plan wdrożenia.
Każda liczba ma oznaczenie pochodzenia; pomiary własne zespołu wykonano 14.09.2026 na
`danaco-server`, na materiale z dysku, skryptami z katalogu
[pomiary](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary).

### 1.1 Rozstrzygnięcia w skrócie

| Zagadnienie | Rozstrzygnięcie | Podstawa |
|---|---|---|
| Magazyn podstawowy | PostgreSQL 18, jeden klaster, baza produkcyjna `lex` i robocza `lex_roboczy` | wersjonowanie wymuszane ograniczeniem `EXCLUDE` [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Bazy składowe | osiem schematów w `lex`: akty, orzecznictwo, interpretacje, komentarze, instytucje, linie, wspólny, wyszukiwanie; rejestr tożsamości łączy je kluczami obcymi bez sprzęgania przebudów | rozdz. 6.2 |
| Wyszukiwanie po znaczeniu | agent AI przed wektorem i po nim; wektor zgodny z regułą Operatora pełni rolę klucza przepisu, a nie nośnika treści | pomiar rozróżnialności wektora, rozdz. 3.3 |
| Wyszukiwanie dosłowne | OpenSearch z analizą polszczyzny nad treścią, tezami, brzmieniami i komentarzami | BM25 nad treścią artykułów: hit@10 81,9 % bez żadnego modelu [pomiar własny: 03_rozroznialnosc_wektora.py] |
| Wektory | Qdrant, jeden punkt na niepowtarzalny tekst wejściowy (numer artykułu, ELI, tytuł aktu); rząd 46 tys. punktów powołanych, do 1 mln wszystkich przepisów | 45 987 kluczy przepisów powołanych w orzecznictwie [pomiar własny: 01_koszyki_przepisow.py] |
| Ranking | model rankingowy uczony na części rozwojowej zbioru kontrolnego nad cechami: dopasowanie leksykalne, rzadkość wspólnego przepisu, autorytet w grafie, ranga organu, zgodność brzmienia w czasie; klasyfikacja końcowa modelem językowym | rozdz. 8.6 |
| Linie orzecznicze | graf 4,93 mln rozstrzygniętych cytowań, charakter cytowania klasyfikowany modelem, wpływ liczony PageRank w podgrafie przepisu i zagadnienia | PageRank całego grafu w 1,82 s [pomiar własny: 04_graf_cytowan.py] |
| Aktualizacja | ELT tygodniowy z wydaniem numerowanym, walidacja 19 regułami z raportów kontroli, publikacja jedną transakcją i przełączeniem aliasów, wycofanie trzystopniowe | rozdz. 9 |
| Próg 99 % | precyzja listy wyników zwróconych przez agenta, oceniona przez prawników, z dolną granicą 95 % przedziału Wilsona ≥ 0,99; osobno trafność adresowa ≥ 99,9 % i wierność odpowiedzi | rozdz. 11 |
| Modele AI | Claude Sonnet 5 jako agent, Claude Haiku 4.5 do klasyfikacji kandydatów, Claude Opus 5 do trudnych przypadków; Auto-Tezy modelem otwartym na vGPU | ceny [źródło zewnętrzne: Anthropic — Pricing](https://platform.claude.com/docs/en/about-claude/pricing) |

### 1.2 Stosunek do projektu wcześniejszego

Opracowanie [Projekt architektury bazy](/danaco/projekty/danaco-lex/dokumentacja/PROJEKT-ARCHITEKTURY-BAZY.md)
jest materiałem wejściowym. Zespół przyjmuje część rozstrzygnięć, część zmienia, część odrzuca.

| Rozstrzygnięcie projektu wcześniejszego | Stanowisko | Uzasadnienie |
|---|---|---|
| PostgreSQL 18 jako magazyn podstawowy | przyjęte | ograniczenie wykluczające nakładanie zakresów sprawdzone na żywym silniku; SQLite i DuckDB go nie mają |
| schematy zamiast osobnych baz | przyjęte ze zmianą | klucz obcy przez `postgres_fdw` jest niemożliwy; zmiana: klucze obce wskazują rejestr tożsamości tylko do dopisywania, a nie tabele brzmień, co pozwala przebudować moduł bez naruszania 17,4 mln powiązań |
| tożsamość aktu = adres ELI | przyjęte | adres nadaje państwo, jest trwały |
| typ `ltree` dla struktury aktu | przyjęte | poddrzewo zwracane operatorem `<@` |
| wyszukiwanie pełnotekstowe w PostgreSQL z Hunspell | zmienione | PostgreSQL ocenia każdy pasujący wiersz przed wyborem czołówki, a BM25 z pomijaniem bloków nie [źródło zewnętrzne: ParadeDB — benchmark Postgres FTS](https://www.paradedb.com/blog/benchmarker-iteration); indeks leksykalny przechodzi do OpenSearch; słownik Hunspell z usuniętą regułą `PFX b` przechodzi razem z nim jako jeden z trzech wariantów analizy |
| warstwa etykiet do 200 znaków z trzecim członem tematycznym | zastąpione | reguła wektorowania z pkt 6 zlecenia wyklucza człon tematyczny |
| warstwa wektorów treści (7,46 mln fragmentów) | odrzucone | reguła wektorowania wyklucza wektor z treści; utrata trafności zmierzona w rozdz. 3.3 |
| porządkowanie wtórne `bge-reranker-v2-m3` poza drogą zapytania | przyjęte | 106–186 ms na kandydata na procesorze [pomiar: PROJEKT-ARCHITEKTURY-BAZY]; klasyfikację kandydatów przejmuje model językowy przez API |
| bieg dobowy | zmienione na cykl tygodniowy | pkt 3 zlecenia |
| repozytorium przeglądalne jako węzły z licznikami | przyjęte | poza zakresem tego zlecenia; model nie koliduje z niniejszym |
| kopie: kopia podstawowa co dobę i archiwum dziennika zapisu | przyjęte | czas odtworzenia rzędu 15–20 min |

### 1.3 Mapa formatu zlecenia

| Wymóg z pkt 7 zlecenia | Rozdział |
|---|---|
| proponowana architektura | [4. Proponowana architektura](#4-proponowana-architektura) |
| uzasadnienie wyboru technologii | [5. Uzasadnienie wyboru technologii](#5-uzasadnienie-wyboru-technologii) |
| struktura baz danych | [6. Struktura baz danych](#6-struktura-baz-danych) |
| architektura indeksowania | [7. Architektura indeksowania](#7-architektura-indeksowania) |
| architektura wyszukiwania semantycznego z agentem i potokiem zapytania | [8. Architektura wyszukiwania semantycznego](#8-architektura-wyszukiwania-semantycznego) |
| proces aktualizacji danych | [9. Proces aktualizacji danych](#9-proces-aktualizacji-danych) |
| model budowy linii orzeczniczych | [10. Model budowy linii orzeczniczych](#10-model-budowy-linii-orzeczniczych) |
| analiza zalet i wad | [14. Analiza zalet i wad](#14-analiza-zalet-i-wad) |
| odpowiedzi na 12 pytań z pkt 5 | [12. Odpowiedzi na pytania technologiczne](#12-odpowiedzi-na-pytania-technologiczne) |
| skutki reguły wektorowania z pkt 6 | [3. Skutki reguły wektorowania](#3-skutki-reguły-wektorowania) |
| definicja i metoda pomiaru progu 99 % | [11. Próg trafności 99 %](#11-próg-trafności-99-) |
| założenia sprzętowe | [13. Założenia sprzętowe](#13-założenia-sprzętowe) |
| ryzyka | [15. Ryzyka](#15-ryzyka) |
| plan wdrożenia etapami | [16. Plan wdrożenia etapami](#16-plan-wdrożenia-etapami) |

---

## 2. Podstawa pomiarowa

### 2.1 Oznaczenia pochodzenia liczb

| Oznaczenie | Znaczenie |
|---|---|
| `[pomiar własny: plik.py]` | zmierzone przez zespół B 14.09.2026 skryptem wskazanym nazwą; wynik w `pomiary/wyniki/` |
| `[pomiar: PROJEKT-ARCHITEKTURY-BAZY]` | zmierzone w projekcie wcześniejszym i przejęte bez powtórzenia |
| `[dane z dysku: plik]` | liczba odczytana z metryki, raportu albo opracowania na dysku |
| `[źródło zewnętrzne: odnośnik]` | publikacja albo dokumentacja dostępna publicznie |
| `[szacunek]` | rachunek zespołu z jawnymi założeniami; bez pomiaru |

### 2.2 Pomiary własne zespołu

Wszystkie pomiary: najwyżej 6 wątków, najdłuższy bieg 698,6 s, odczyt wyłącznie z
`zrodla/wyciag/`, bez dotykania katalogów objętych pobieraniem.

| Skrypt | Co mierzy | Czas biegu |
|---|---|---:|
| [01_koszyki_przepisow.py](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary/01_koszyki_przepisow.py) | ile orzeczeń dzieli ten sam tekst wejściowy wektora; pokrycie powiązaniami wg organu | 77,3 s |
| [02_tytuly_i_tozsamosc_aktow.py](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary/02_tytuly_i_tozsamosc_aktow.py) | długość tytułów aktów wobec limitu 100 znaków; przekład oznaczeń aktu na ELI | 33,3 s |
| [03_rozroznialnosc_wektora.py](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary/03_rozroznialnosc_wektora.py) | czy wektor zgodny z regułą wskazuje docelowy artykuł; porównanie z BM25 i z kontrfaktycznym wektorem treści; opóźnienia | 698,6 s |
| [04_graf_cytowan.py](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary/04_graf_cytowan.py) | rozmiar i rozstrzygalność grafu cytowań, rozkład stopni, czas PageRank | 13,2 s |
| [05_liczebnosc_zbioru_kontrolnego.py](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary/05_liczebnosc_zbioru_kontrolnego.py) | liczebność ocen potrzebna do wykazania progu 99 % | < 1 s |
| [06_znaki_na_token.py](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary/06_znaki_na_token.py) | znaki na token w treści orzeczeń (tokenizer zastępczy) | nie mierzono |
| [07_wektor_jako_rozstrzygacz_przepisu.py](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary/07_wektor_jako_rozstrzygacz_przepisu.py) | czy wektor zgodny z regułą rozstrzyga nieformalnie zapisane odwołanie do przepisu | 171,0 s |
| [08_kierunek_czasu_cytowan.py](/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/zespol-qm3/pomiary/08_kierunek_czasu_cytowan.py) | udział cytowań wskazujących orzeczenie o dacie późniejszej niż cytujące | 13,3 s |

Wyniki liczbowe, na których stoją rozstrzygnięcia:

| Pomiar | Wynik |
|---|---|
| Populacja orzeczeń unikalnych z treścią (bez interpretacji, bez duplikatów) | **2 682 396** [pomiar własny: 01_koszyki_przepisow.py] |
| Orzeczenia tej populacji z co najmniej jednym przepisem | **2 122 929**; bez przepisu **559 467 (20,9 %)** [pomiar własny: 01_koszyki_przepisow.py] |
| Różnych kluczy przepisu (akt, numer) użytych w populacji | **45 987** [pomiar własny: 01_koszyki_przepisow.py] |
| Niepowtarzalnych par przepis–orzeczenie | **13 287 412** [pomiar własny: 01_koszyki_przepisow.py] |
| Orzeczeń na przepis: mediana, p90, p99, maksimum | **3 · 126 · 4 700 · 249 613** (art. 145 PPSA) [pomiar własny: 01_koszyki_przepisow.py] |
| Udział par przepis–orzeczenie w przepisach powołanych w ponad 1 000 / 10 000 orzeczeń | **88,0 % / 61,6 %** [pomiar własny: 01_koszyki_przepisow.py] |
| Udział orzeczeń, których najrzadszy powołany przepis ma ponad 1 000 / 10 000 innych orzeczeń | **70,9 % / 38,6 %** [pomiar własny: 01_koszyki_przepisow.py] |
| Udział orzeczeń dzielących identyczny zbiór przepisów z co najmniej 1 / ponad 1 000 innymi | **63,3 % / 22,6 %**; największa grupa **57 064** [pomiar własny: 01_koszyki_przepisow.py] |
| Wektor zgodny z regułą — trafienie docelowego artykułu w pierwszej dziesiątce (zapytania z nagłówków artykułów / komentarzy) | **0,6 % / 0,14 %**; losowy wybór w obrębie docelowego aktu **1,06 %** [pomiar własny: 03_rozroznialnosc_wektora.py] |
| BM25 nad treścią artykułu — trafienie w pierwszej dziesiątce | **81,9 % / 60,8 %**; 0,21–0,37 ms na zapytanie [pomiar własny: 03_rozroznialnosc_wektora.py] |
| Kontrfaktyczny wektor treści artykułu (niezgodny z regułą, wyłącznie miara utraty) | **91,3 % / 72,5 %** [pomiar własny: 03_rozroznialnosc_wektora.py] |
| Złączenie RRF: BM25 z wektorem zgodnym z regułą | **63,4 % / 48,5 %** — gorzej niż sam BM25 [pomiar własny: 03_rozroznialnosc_wektora.py] |
| Kosinus wektorów: różne artykuły tego samego aktu / różne akty | mediana **0,836 / 0,557** [pomiar własny: 03_rozroznialnosc_wektora.py] |
| Wektor jako rozstrzygacz odwołania „art. N k.c.” / „art. N kodeksu cywilnego” / „N KC” | hit@1 **46,1 % / 76,6 % / 60,6 %**; hit@5 **88,4 % / 98,6 % / 90,5 %**; rozbiór regułowy **100 %** [pomiar własny: 07_wektor_jako_rozstrzygacz_przepisu.py] |
| Wektor zapytania dla tekstu ~150 znaków, 6 wątków | mediana **60,5 ms**, p90 62,6 ms [pomiar własny: 03_rozroznialnosc_wektora.py] |
| Kodowanie tekstów wejściowych reguły, 6 wątków | **35,7 tekstu/s** [pomiar własny: 03_rozroznialnosc_wektora.py] |
| Przeszukanie siłowe 100 tys. / 1 mln wektorów 1024, 6 wątków | **11,6 ms / 117,3 ms** [pomiar własny: 03_rozroznialnosc_wektora.py] |
| Tytuł aktu w mocy (ustawy i rozporządzenia) dłuższy niż 100 znaków: pełny / sam przedmiot | **91,2 % / 43,8 %** [pomiar własny: 02_tytuly_i_tozsamosc_aktow.py] |
| Graf cytowań: krawędzi / z celem w bazie / węzłów | **6 400 764 / 4 928 528 (77,0 %) / 1 633 818** [pomiar własny: 04_graf_cytowan.py] |
| PageRank całego grafu, 100 iteracji; korelacja rang z liczbą cytowań | **1,82 s**; Spearman **0,663** [pomiar własny: 04_graf_cytowan.py] |
| Cytowania wskazujące orzeczenie o dacie późniejszej niż cytujące / z tą samą datą | **92 872 (1,88 %) / 101 625 (2,06 %)** [pomiar własny: 08_kierunek_czasu_cytowan.py] |
| Znaki na token treści orzeczeń, tokenizer XLM-R | **3,83** [pomiar własny: 06_znaki_na_token.py] |
| Ocen potrzebnych, by dolna granica Wilsona przekroczyła 0,99 przy precyzji 0,995 / 0,997 | **1 574 / 878** [pomiar własny: 05_liczebnosc_zbioru_kontrolnego.py] |

### 2.3 Liczby przejęte z materiału wejściowego

| Liczba | Wartość | Pochodzenie |
|---|---|---|
| Qdrant: wyszukiwanie hybrydowe na 1 mln punktów | 2,2 ms (p95 2,4 ms) | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Qdrant: miejsce po optymalizacji segmentów | 5,8 GB na 1 mln punktów | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Wektor zapytania BGE-M3 przy 16 / 24 wątkach | 73,7 ms / 1 728 ms | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Treść orzeczeń: mediana, razem | 8 904 znaki; 45,3 mld znaków | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Treść orzeczeń w PostgreSQL po kompresji | 24 GB | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| `COPY` 17,4 mln powiązań | 4,29 s | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Punkt odniesienia trafności systemu zastanego | recall@10 0,528–0,613 | [dane z dysku: zlecenie, pkt 2] |
| Wyszukiwarka zastana: czas odpowiedzi | 4,0–6,5 s | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |

---

## 3. Skutki reguły wektorowania

### 3.1 Reguła i jej tekst wejściowy

Reguła z pkt 6 zlecenia jest założeniem projektowym nienaruszalnym: każdy wektor składa się
wyłącznie z numeru artykułu, numeru aktu prawnego i najwyżej 100 znaków rozwinięcia tytułu aktu.
Projekt ustala szablon tekstu wejściowego, bo reguła określa składniki, a nie ich zapis:

```
art. {numer_artykulu} | {ELI aktu} | {rozwiniecie_tytulu, ≤ 100 znaków}

art. 415 | DU/1964/93 | Ustawa z dnia 23 kwietnia 1964 r. - Kodeks cywilny
art. 22^1 | DU/1964/93 | Ustawa z dnia 23 kwietnia 1964 r. - Kodeks cywilny
art. 145 | DU/2002/1270 | Ustawa z dnia 30 sierpnia 2002 r. Prawo o postępowaniu przed sądami administracyjnymi
```

Długość zmierzona na 5 740 artykułach sześciu kodeksów: mediana **86 znaków**, maksimum
**97 znaków** [pomiar własny: 03_rozroznialnosc_wektora.py]. Szablon jest wersjonowany
(`wersja_szablonu` w rozdz. 6.9), bo każda jego zmiana przelicza wszystkie wektory.

### 3.2 Identyczny tekst wejściowy — co to znaczy liczbowo

Wszystkie dokumenty przypięte do tego samego przepisu otrzymują ten sam tekst wejściowy, więc
ten sam wektor. Wektor nie może więc uporządkować dokumentów w obrębie przepisu — dla wektora
są one nieodróżnialne. Pomiar na 2 682 396 orzeczeniach unikalnych pokazuje, że nie jest to
przypadek brzegowy, lecz stan większości korpusu.

Wykres pokazuje rozkład par przepis–orzeczenie według wielkości „koszyka”, czyli liczby orzeczeń
dzielących ten sam przepis [pomiar własny: 01_koszyki_przepisow.py].

```
Udział 13 287 412 par przepis–orzeczenie w koszykach większych niż próg

  > 1         ████████████████████████████████████████████████████  99,9 %
  > 10        ███████████████████████████████████████████████████▋  99,4 %
  > 100       ██████████████████████████████████████████████████▌   97,2 %
  > 1 000     ██████████████████████████████████████████████▏       88,0 %
  > 10 000    ████████████████████████████████▎                     61,6 %
  > 100 000   ██████████▍                                           20,0 %
```

Legenda: pełna szerokość paska odpowiada 100 %.

Trzy konsekwencje, każda policzona:

| Konsekwencja | Liczba | Co z niej wynika dla architektury |
|---|---|---|
| Nawet najrzadszy przepis powołany w orzeczeniu nie wyróżnia go spośród tysiąca innych | **70,9 %** orzeczeń ma najrzadszy przepis powołany w ponad 1 000 orzeczeniach; **38,6 %** — w ponad 10 000 | kolejność dokumentów w obrębie przepisu musi pochodzić spoza wektora |
| Wektorowa „sygnatura” orzeczenia — zbiór jego przepisów — też się powtarza | **63,3 %** orzeczeń dzieli identyczny zbiór przepisów z co najmniej jednym innym; **22,6 %** z ponad 1 000; największa grupa **57 064** | nawet komplet wektorów orzeczenia nie odróżnia 63,3 % orzeczeń od innego orzeczenia, a 22,6 % — od ponad tysiąca innych |
| Indeks wektorowy jest mały | **45 987** niepowtarzalnych kluczy w miejsce milionów punktów | przeszukanie siłowe 100 tys. wektorów trwa 11,6 ms; indeks HNSW nie jest warunkiem [pomiar własny: 03_rozroznialnosc_wektora.py] |

Czwarta konsekwencja jest techniczna: gdyby punktem indeksu było orzeczenie, indeks niósłby
13,3 mln wektorów w 46 tys. identycznych skupiskach — graf HNSW z milionami identycznych punktów
nie ma porządku między remisami. Projekt przyjmuje więc punkt indeksu = niepowtarzalny tekst
wejściowy, a przejście do dokumentów idzie przez tabele powiązań (rozdz. 6.9).

### 3.3 Czego wektor z 150 znaków nie rozróżnia — pomiar modelem

Tekst wejściowy niesie znaczenie wyłącznie w tytule aktu. Numer artykułu jest dla modelu ciągiem
cyfr bez treści. Pomiar sprawdził to wprost modelem BGE-M3 na 5 740 artykułach KC, KPC, KK, KPK,
KKW i KPA, dwoma zbiorami zapytań opisowych: 1 500 nagłówkami artykułów („Negocjacje —
postępowanie”, „Pełnomocnik strony”) i 721 nagłówkami komentarzy („Oględziny ciała”,
„Zasada prawdy materialnej”) [pomiar własny: 03_rozroznialnosc_wektora.py].

| Wariant | Trafienie artykułu w pierwszej dziesiątce — nagłówki artykułów | Trafienie — nagłówki komentarzy | Mediana rangi docelowego artykułu | Zgodny z regułą |
|---|---:|---:|---:|---|
| wektor zgodny z regułą | **0,6 %** | **0,14 %** | 1 873 z 5 740 | tak |
| losowy wybór artykułu w obrębie docelowego aktu | 1,06 % | — | — | — |
| BM25 nad treścią artykułu, rdzeń 6 znaków, bez modelu | **81,9 %** | **60,8 %** | 2 | tak (nie jest wektorem) |
| złączenie RRF: BM25 z wektorem zgodnym z regułą | 63,4 % | 48,5 % | — | tak |
| wektor treści artykułu (miara kontrfaktyczna) | 91,3 % | 72,5 % | 1 | **nie** |

Pomiar niesie cztery ustalenia, które przesądzają o architekturze wyszukiwania:

- **Wektor zgodny z regułą nie wskazuje artykułu po znaczeniu zapytania.** Wynik 0,6 % jest
  niższy od losowania w obrębie docelowego aktu (1,06 %). Artykuły tego samego aktu mają wektory
  prawie jednakowe — mediana kosinusa **0,836** — a wektory różnych aktów różnią się wyraźnie
  (mediana **0,557**).
- **Wektor rozpoznaje akt, nie przepis.** Docelowy akt stał na pozycji pierwszej w **38,7 %**
  zapytań z nagłówków artykułów i w **27,2 %** zapytań z nagłówków komentarzy, przy sześciu
  aktach w indeksie.
- **Złączenie wektora zgodnego z regułą z rankingiem leksykalnym pogarsza wynik** — z 81,9 % do
  63,4 %. Wektor nie może więc wchodzić do fuzji rang zapytań opisowych jako głos równorzędny.
- **Utrata wobec wektora treści jest mierzalna i duża**: 91,3 % wobec 81,9 % najlepszej drogi
  zgodnej z regułą, czyli 9,4 punktu procentowego na nagłówkach artykułów i 11,8 punktu na
  nagłówkach komentarzy. Architektura próbuje odrobić tę różnicę agentem językowym (rozdz. 8);
  skuteczność tej drogi nie jest zmierzona i jest przedmiotem etapu trzeciego (rozdz. 16).

Granice ważności pomiaru: sześć kodeksów zamiast całego zbioru aktów, zapytania z nagłówków
redakcyjnych zamiast zapytań prawników, BM25 z najprostszym rdzeniem sześciu znaków bez słownika.
Pomiar nie przeczy założeniu Operatora, że reguła daje najwyższą trafność: dotyczy zadania
wskazania przepisu po opisie problemu, a nie zapytań zawierających odwołanie do przepisu, dla
których rolę wektora opisuje pomiar następny.

Drugi pomiar sprawdził rolę, w której wektor zgodny z regułą ma sens: rozstrzyganie odwołania do
przepisu zapisanego nieformalnie [pomiar własny: 07_wektor_jako_rozstrzygacz_przepisu.py].

| Zapis odwołania w zapytaniu | Wektor: hit@1 | Wektor: hit@5 | Błąd: inny akt | Błąd: inny numer tego aktu | Rozbiór regułowy: hit@1 |
|---|---:|---:|---:|---:|---:|
| „art. 415 k.c.” | 46,1 % | 88,4 % | 424 z 800 | 7 z 800 | 100 % |
| „art. 415 kodeksu cywilnego” | 76,6 % | 98,6 % | 182 z 800 | 5 z 800 | 100 % |
| „415 KC” | 60,6 % | 90,5 % | 295 z 800 | 20 z 800 | 100 % |

Wektor trafia numer, a myli akt, gdy nazwa aktu w zapytaniu nie przypomina tytułu. Rozbiór
regułowy z tablicą oznaczeń aktu jest dokładny, ale zamknięty na postaci, które zna. Stąd rola
wektora w potoku: **generator kandydatów przepisu dla postaci nieznanych rozbiorowi**, zawsze
z weryfikacją numeru i aktu przed użyciem kandydata.

### 3.4 Tytuł aktu w 100 znakach

| Zbiór aktów | Pełny tytuł > 100 znaków | Tytuł bez daty > 100 | Sam przedmiot > 100 |
|---|---:|---:|---:|
| wszystkie 155 039 | 85,4 % | 72,4 % | 39,0 % |
| w mocy, 77 290 | 78,2 % | 63,8 % | 35,8 % |
| w mocy, ustawy i rozporządzenia, 27 257 | **91,2 %** | **81,2 %** | **43,8 %** |

Źródło: [pomiar własny: 02_tytuly_i_tozsamosc_aktow.py]. Obcięcie pełnego tytułu do 100 znaków
odcina przedmiot regulacji w dziewięciu aktach na dziesięć, bo przedmiot stoi na końcu
(„Rozporządzenie Ministra … z dnia … w sprawie …”). Projekt ustala więc **regułę rozwinięcia
tytułu** jako funkcję deterministyczną, zgodną z limitem Operatora:

| Kolejność | Postać | Warunek użycia |
|---|---|---|
| pierwsza | nazwa powszechna aktu z tablicy `akt_oznaczenie` o rodzaju `skrot_urzedowy` rozwiniętym („Kodeks cywilny”) | akt ma taką nazwę |
| druga | rodzaj aktu + przedmiot bez daty i organu („Rozporządzenie w sprawie warunków technicznych…”) | postać mieści się w 100 znakach |
| trzecia | przedmiot obcięty na granicy wyrazu do 100 znaków | pozostałe akty, 43,8 % aktów w mocy |

Reguła jest zapisana jako `wersja_reguly_tytulu` w `akty.akt`. Jej wybór jest propozycją
zespołu: **[DO DECYZJI OPERATORA]** — czy „rozwinięcie tytułu” oznacza pełny tytuł obcięty do
100 znaków, czy postać skróconą według tabeli powyżej. Pomiar pokazuje, że wariant pierwszy
traci przedmiot regulacji w 91,2 % ustaw i rozporządzeń w mocy.

### 3.5 Dokumenty bez wektora

Orzeczenie bez powiązania z przepisem nie ma żadnego tekstu wejściowego, więc nie ma wektora.

| Organ | Orzeczeń unikalnych | Z co najmniej jednym przepisem | Udział |
|---|---:|---:|---:|
| WSA | 1 573 952 | 1 188 904 | 75,5 % |
| NSA | 387 233 | 350 986 | 90,6 % |
| SN | 202 839 | 157 795 | 77,8 % |
| SO | 152 369 | 124 932 | 82,0 % |
| powszechny (bez szczebla) | 143 121 | 126 353 | 88,3 % |
| SA | 92 219 | 85 547 | 92,8 % |
| inny | 57 911 | 49 959 | 86,3 % |
| SR | 36 401 | 26 619 | 73,1 % |
| KIO | 22 094 | 5 997 | **27,1 %** |
| TK | 10 374 | 5 318 | **51,3 %** |
| TSUE | 3 883 | 519 | **13,4 %** |
| **razem** | **2 682 396** | **2 122 929** | **79,1 %** |

Źródło: [pomiar własny: 01_koszyki_przepisow.py]. Luka jest największa tam, gdzie powołuje się
przepisy spoza polskiego rejestru ELI (TSUE — traktaty i dyrektywy) albo gdzie ekstrakcja
zastana zawiodła (KIO — ustawa Prawo zamówień publicznych). Architektura obsługuje ją dwiema
drogami, obie zgodne z regułą:

| Droga | Działanie | Wpływ na regułę |
|---|---|---|
| rozszerzenie ekstrakcji powiązań | rozpoznawanie odwołań do aktów UE (numer CELEX jako numer aktu), Konstytucji, ustawy Pzp i aktów przedwojennych (KH, KZ) | tekst wejściowy nadal: artykuł, numer aktu, tytuł |
| droga leksykalna i grafowa | orzeczenie bez przepisu jest osiągalne przez indeks leksykalny, cytowania i agenta | brak wektora nie wyklucza dokumentu z wyników |

### 3.6 Czas, numeracja i indeks górny

Tekst wejściowy nie niesie daty ani wersji. Z tego wynikają trzy skutki uboczne.

| Skutek | Przykład | Obsługa w architekturze |
|---|---|---|
| ten sam wektor dla przepisu w brzmieniach różnych w czasie | `art. 45` sprzed nowelizacji i po niej | brzmienie wybiera filtr po dacie stanu faktycznego albo dacie orzeczenia (`obowiazuje @> data`) po wektorze |
| ten sam numer dla dwóch różnych przepisów po przenumerowaniu | uchylony `art. 10` i nowy `art. 10` o innej treści | `tozsamosc.przepis_nastepstwo` i data powiązania; wektor wskazuje numer, relacja wskazuje normę |
| sklejenie indeksu górnego | `art. 22¹` i `art. 221` KC zapisane jako „221” | `numer_kanon` z jawnym zapisem `22^1`; w próbie 5 740 artykułów zmierzono **61** kolizji klucza i **122** identyczne teksty wejściowe dla różnych artykułów [pomiar własny: 03_rozroznialnosc_wektora.py] |

### 3.7 Jak architektura obsługuje skutki bez łamania reguły

Diagram pokazuje, co dzieje się przed wektorem i po nim. Wektor wchodzi do potoku wyłącznie
z tekstem w szablonie reguły — nigdy z surowym zapytaniem użytkownika.

```
 zapytanie użytkownika
        │
        ▼
┌─────────────────────────── PRZED WEKTOREM ───────────────────────────┐
│ rozbiór adresowy (regułowy)                                          ├──── trafienie adresowe ─┐
│ analiza intencji agentem: typ zapytania, data stanu, gałąź,          │                         │
│   hipotezy przepisów w postaci (ELI, numer), terminy i negacje       │                         │
│ wyszukiwanie leksykalne w brzmieniach: przepisy, których agent       │                         │
│   nie wymienił, a których treść odpowiada zapytaniu                  │                         │
└──────────────────────────────────┬───────────────────────────────────┘                         │
                                   │ hipotezy zapisane w szablonie                               │
                                   ▼ „art. N | ELI | tytuł”                                      │
┌────────────────────────────────── WEKTOR ────────────────────────────┐                         │
│ Qdrant: najbliższe teksty wejściowe = kandydaci przepisu             │                         │
│ weryfikacja: numer i akt zgodne z tożsamością → przepis przyjęty     │                         │
└──────────────────────────────────┬───────────────────────────────────┘                         │
                                   │ przyjęte przepisy                                           │
                                   ▼                                                             ▼
┌────────────────────────────── PO WEKTORZE ──────────────────────────────────────────────────────┐
│ brzmienie na datę stanu faktycznego                                                             │
│ rozwinięcie przez powiązania: orzeczenia, komentarze, linie                                     │
│ + wyszukiwanie leksykalne w tezach i treści (także dokumenty bez przepisu)                      │
│ ranking bez modelu językowego: dopasowanie leksykalne, rzadkość przepisu, autorytet w grafie,   │
│   ranga organu, zgodność w czasie                                                               │
│ klasyfikacja i odrzucanie agentem, weryfikacja cytatów                                          │
│ najkrótsza lista najtrafniejszych wyników                                                       │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

| Skutek reguły | Gdzie obsłużony | Mechanizm |
|---|---|---|
| wektor nie wyróżnia dokumentów w obrębie przepisu | po wektorze | ranking cechami spoza wektora i klasyfikacja agentem |
| wektor nie wskazuje artykułu po znaczeniu zapytania | przed wektorem | hipotezy przepisów z analizy agenta i z wyszukiwania leksykalnego w brzmieniach |
| wektor myli akt przy nazwie potocznej | przed wektorem i w wektorze | rozbiór regułowy najpierw; wektor jako generator kandydatów z weryfikacją numeru i aktu |
| fuzja wektora z BM25 obniża trafność | ranking | wektor nie jest cechą rankingu zapytań opisowych; jest filtrem przepisu |
| 20,9 % orzeczeń bez wektora | po wektorze i w cyklu aktualizacji | droga leksykalna i grafowa; rozszerzenie ekstrakcji powiązań |
| brak czasu w wektorze | po wektorze | filtr brzmienia po dacie |
| tytuł dłuższy niż 100 znaków | budowa tekstu wejściowego | reguła rozwinięcia tytułu z rozdz. 3.4 |

### 3.8 Granice interpretacji reguły

Projekt przyjmuje pięć interpretacji. Każda jest oznaczona, bo reguła jej wprost nie rozstrzyga.

| Interpretacja przyjęta w projekcie | Alternatywa | Skutek alternatywy | Stan |
|---|---|---|---|
| indeks odwrócony BM25 nie jest „wektorem” w rozumieniu reguły | indeks leksykalny też zakazany | trafność zapytań opisowych spada z 81,9 % do poziomu wektora zgodnego z regułą (0,6 %) | **[DO DECYZJI OPERATORA]** |
| model językowy i model krzyżowy oceniający parę zapytanie–dokument nie tworzą wektorów przechowywanych w indeksie | zakaz także dla nich | brak klasyfikacji kandydatów; precyzja 99 % nieosiągalna | **[DO DECYZJI OPERATORA]** |
| po stronie zapytania do indeksu wektorów wchodzi tekst w szablonie reguły, nie surowe zapytanie | wektor surowego zapytania | kosinus zapytania do wektora docelowego przepisu mediana 0,386, wyniki bliskie losowym [pomiar własny: 03_rozroznialnosc_wektora.py] | przyjęte |
| powiązanie z aktem bez numeru artykułu (131 359 powiązań [pomiar własny: 01_koszyki_przepisow.py]) dostaje tekst „art. — \| ELI \| tytuł” | brak wektora dla takiego powiązania | 131 359 powiązań poza drogą wektorową | **[DO DECYZJI OPERATORA]** |
| akt UE ma „numer aktu” w postaci CELEX | akty UE poza regułą | 86,6 % orzeczeń TSUE bez wektora | **[DO DECYZJI OPERATORA]** |

---

## 4. Proponowana architektura

### 4.1 Warstwy i przepływ danych

Architektura ma pięć warstw. Źródłem prawdy jest wyłącznie warstwa magazynu podstawowego;
warstwa indeksów jest z niej odtwarzalna w całości, a warstwa plików źródłowych jest niezmienna.

Diagram warstw pokazuje przepływ danych od źródeł do użytkownika i kierunek zależności.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ WARSTWA DOSTĘPU                                                                      │
│  interfejs prawnika · API · widok przepisu w czasie · widok linii orzeczniczej       │
└───────────────────────────────────────────┬──────────────────────────────────────────┘
                                            │ HTTP, wyłącznie przez usługę zapytań
┌───────────────────────────────────────────▼──────────────────────────────────────────┐
│ WARSTWA WYSZUKIWANIA I AGENTA                                                        │
│  usługa zapytań: rozbiór adresowy · koder wektora (BGE-M3) · ranking bez modelu      │
│  agent AI: analiza intencji · weryfikacja przepisów · klasyfikacja · odpowiedź       │
│  bramka poufności: pseudonimizacja zapytań przed wysłaniem do API modeli             │
└───────────────┬──────────────────────────┬───────────────────────────┬───────────────┘
                │ odczyt                   │ odczyt                    │ odczyt
┌───────────────▼───────────┐ ┌────────────▼────────────┐ ┌────────────▼──────────────┐
│ WARSTWA INDEKSÓW          │ │                         │ │                           │
│ OpenSearch: treść, tezy,  │ │ Qdrant: teksty wejściowe│ │ PostgreSQL: indeksy btree,│
│ brzmienia, komentarze     │ │ reguły (klucze przepisu)│ │ GiST czasu, graf cytowań  │
└───────────────▲───────────┘ └────────────▲────────────┘ └────────────▲──────────────┘
                │ budowa po publikacji     │                           │
┌───────────────┴──────────────────────────┴───────────────────────────┴───────────────┐
│ WARSTWA MAGAZYNU PODSTAWOWEGO — PostgreSQL 18, baza lex                              │
│  tozsamosc · akty · orzecznictwo · interpretacje · komentarze · instytucje · linie   │
│  wspolne · wyszukiwanie                                                              │
└───────────────────────────────────────────▲──────────────────────────────────────────┘
                                            │ wydanie tygodniowe (jedna transakcja)
┌───────────────────────────────────────────┴──────────────────────────────────────────┐
│ WARSTWA POZYSKANIA — potok aktualizacji                                              │
│  pobieracze źródeł → magazyn plików źródłowych (skrót treści) → baza lex_roboczy     │
│  → rozbiór → tożsamość → walidacja → przegląd ręczny → wydanie                       │
│  obliczenia wsadowe: Auto-Tezy (vGPU) · graf i linie · wektory nowych przepisów      │
└──────────────────────────────────────────────────────────────────────────────────────┘
      ▲            ▲             ▲             ▲              ▲             ▲
   API ELI   Portal Orzeczeń   sn.pl      CELLAR (TSUE)    IPO (TK)    wykazy instytucji
```

Legenda: strzałka w górę oznacza przepływ danych; warstwa wyższa zależy wyłącznie od warstwy
bezpośrednio niższej, z jednym wyjątkiem — usługa zapytań czyta PostgreSQL wprost po treść
i brzmienia.

### 4.2 Bazy składowe i reguła zależności

Operator wymaga architektury z odrębnych modułów łatwych w modernizacji [dane z dysku:
DECYZJE-OPERATORA — baza dzieli się na bazy składowe]. Moduł to schemat bazy `lex` wraz z własnym
potokiem pobierania, własnymi regułami walidacji i własnym indeksem w OpenSearch.

| Moduł | Właściciel danych dla | Wystawia innym | Wymaga od innych |
|---|---|---|---|
| rejestr tożsamości | identyfikator aktu, przepisu, orzeczenia | klucze `tozsamosc.*.id` | nic |
| akty prawne | wersje aktów, brzmienia, zmiany, oznaczenia aktów | widok `akty.brzmienie_na_dzien`, tablica oznaczeń | rejestr tożsamości |
| orzecznictwo | metryka, treść, tezy, streszczenia, powiązania z przepisami, cytowania | widoki metryki i tez | rejestr tożsamości, instytucje (podmiot i wydział) |
| interpretacje | interpretacje podatkowe | widok metryki | rejestr tożsamości (przepisy) |
| komentarze | publikacje i komentarze | widok komentarzy przy przepisie | rejestr tożsamości |
| instytucje | podmioty, właściwość | widok właściwości na dzień | rejestr tożsamości (akty — podstawa właściwości) |
| linie orzecznicze | linie, członkostwo, miary wpływu | widok linii przy orzeczeniu i przepisie | orzecznictwo (cytowania, powiązania), rejestr tożsamości |
| wyszukiwanie | teksty wejściowe wektorów | tablica `przepis_wejscie` | akty (rozwinięcie tytułu), rejestr tożsamości |
| wspólny | słowniki, klasyfikacja, źródła, wydania, kolejka przeglądu | słowniki i numer wydania | nic |

**Reguła zależności.** Moduł czyta dane innego modułu wyłącznie przez widoki tego modułu albo
przez klucze rejestru tożsamości. Zapis do schematu innego modułu jest zakazany uprawnieniami:
każdy potok ma rolę bazodanową z `INSERT`/`UPDATE` wyłącznie na własnym schemacie. Cykl
zależności jest niedopuszczalny; graf zależności z tabeli jest acykliczny, co sprawdza test
w potoku budowy (zapytanie do `pg_depend` po widokach i kluczach obcych).

### 4.3 Usługi i ich granice

| Usługa | Odpowiedzialność | Interfejs | Stan |
|---|---|---|---|
| usługa zapytań | rozbiór adresowy, koder wektora, wyszukiwanie w trzech indeksach, ranking, wywołania agenta, bramka poufności | HTTP JSON na `127.0.0.1` | bezstanowa; model BGE-M3 wczytany na stałe, `OMP_NUM_THREADS = 16` [pomiar: PROJEKT-ARCHITEKTURY-BAZY — 73,7 ms przy 16 wątkach, 1 728 ms przy 24] |
| potok aktualizacji | pobieranie, rozbiór, walidacja, wydanie, budowa indeksów | uruchamiany jednostką `systemd.timer`; stan w `wspolne.wydanie` i `walidacja.wynik` | stan w PostgreSQL |
| obliczenia wsadowe | Auto-Tezy, klasyfikacja charakteru cytowań, linie orzecznicze, wektory nowych przepisów | zadania czytające eksport z `lex_roboczy` i zapisujące wynik z powrotem | bez stanu własnego |
| panel przeglądu | kolejka przeglądu, próby walidacji ręcznej | HTTP; zapis wyłącznie do `wspolne.kolejka_przegladu` w `lex_roboczy` | stan w PostgreSQL |

Każda usługa nasłuchuje wyłącznie na pętli zwrotnej; dostęp z zewnątrz przez tunel SSH albo
odwrotne pośrednictwo z uwierzytelnieniem [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY — serwer
na publicznym adresie].

### 4.4 Tryby pracy: pełny z agentem i lokalny

| Tryb | Co działa | Co wychodzi poza serwer | Czas odpowiedzi | Zastosowanie |
|---|---|---|---|---|
| **pełny** | cały potok z rozdz. 8.1, agent przez API | zapytanie po pseudonimizacji, fragmenty dokumentów publicznych | rząd 5–12 s [szacunek z rozdz. 8.7] | domyślny |
| **lokalny** | rozbiór adresowy, BM25, wektor przepisów, ranking bez modelu, graf | nic | rząd 150–300 ms [szacunek z rozdz. 8.7] | klient zakazujący przekazywania zapytań, awaria API, podgląd natychmiastowy przed odpowiedzią agenta |

Tryb pełny wyświetla wynik trybu lokalnego natychmiast i zastępuje go listą agenta po jej
nadejściu. Szybkość i trafność nie wykluczają się w interfejsie: prawnik dostaje wynik po
ułamku sekundy i wynik dokładny po kilku sekundach.

---

## 5. Uzasadnienie wyboru technologii

Każde rozstrzygnięcie ma postać zapisu decyzji: kontekst, warianty, decyzja, konsekwencje.

### 5.1 Magazyn podstawowy — PostgreSQL 18

**Kontekst.** Wersjonowanie aktów wymaga, by nakładanie się brzmień było niemożliwe, a nie
wykrywane audytem; baza zastana miała `wersja_do` przy 12 aktach z 43 004 [dane z dysku:
USTALENIA-WERSJONOWANIE-AKTOW]. Instytucje mają właściwość zmienną w czasie. Dane są relacyjne:
17,4 mln powiązań, 6,4 mln cytowań.

| Wariant | Zalety | Wady | Ocena |
|---|---|---|---|
| PostgreSQL 18 | `daterange` z `EXCLUDE USING gist`, `ltree`, pełne MVCC, kopia z punktem w czasie, klucze obce przez schematy | wymaga instalacji; wyszukiwanie pełnotekstowe bez BM25 | **wybrany** |
| SQLite z podziałem na pliki | brak serwera, stan zastany | jeden pisarz na plik; brak typu zakresu i ograniczenia wykluczającego; brak kluczy obcych przez pliki | odrzucony |
| DuckDB | 21 razy mniejszy zapis powiązań, grupowanie w milisekundach [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | jeden proces zapisujący; brak ograniczeń wykluczających | przystawka analityczna, nie magazyn |
| baza grafowa (Neo4j) | natywne przejścia po grafie | wersjonowanie czasowe bez ograniczeń bazy; drugi magazyn prawdy | odrzucony — PageRank całego grafu liczy się wsadowo w 1,82 s [pomiar własny: 04_graf_cytowan.py] |

**Decyzja.** PostgreSQL 18. **Konsekwencje.** Wymaga zgody Operatora na instalację
[dane z dysku: DECYZJE-OPERATORA — nie pobieramy niczego bez konsultacji]; PostgreSQL nie jest
zainstalowany [dane z dysku: zlecenie, pkt 8].

### 5.2 Indeks leksykalny — OpenSearch z analizą polszczyzny

**Kontekst.** Pomiar z rozdz. 3.3 pokazał, że drogą niosącą znaczenie treści w zgodzie z regułą
jest indeks leksykalny: BM25 nad treścią dał 81,9 % wobec 0,6 % wektora. Korpus to 45,3 mld znaków
treści [pomiar: PROJEKT-ARCHITEKTURY-BAZY]. Zapytania prawników zawierają terminy częste
(„umowa”, „podatek”), dla których dopasowań są setki tysięcy.

| Wariant | Zalety | Wady | Ocena |
|---|---|---|---|
| PostgreSQL FTS z Hunspell `pl_PL` | jeden silnik; słownik sprawdzony, wada „nie” naprawiona usunięciem `PFX b` [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | ranking ocenia każdy pasujący wiersz przed wyborem czołówki; przy czterdziestu zmiennych terminach różnica przepustowości 29-krotna wobec BM25 z pomijaniem bloków [źródło zewnętrzne: ParadeDB — Same Query, Three Results](https://www.paradedb.com/blog/benchmarker-iteration) | droga zapasowa |
| ParadeDB `pg_search` (Tantivy) | BM25 w PostgreSQL | brak analizy morfologicznej polszczyzny w Tantivy; rozszerzenie spoza dystrybucji | odrzucony |
| OpenSearch | BM25 z WAND, analiza polska `analysis-stempel` jako wtyczka urzędowa [źródło zewnętrzne: OpenSearch — Polish analyzer](https://docs.opensearch.org/latest/analyzers/language-analyzers/polish/), filtr Hunspell, wtyczka Morfologik [źródło zewnętrzne: opensearch-analysis-morfologik](https://github.com/Ksawierek/opensearch-analysis-morfologik), aliasy przełączane atomowo, licencja Apache 2.0 | drugi silnik do utrzymania; pamięć sterty JVM | **wybrany** |
| Elasticsearch | to samo co OpenSearch, wtyczka Morfologik utrzymywana przez Allegro [źródło zewnętrzne: allegro/elasticsearch-analysis-morfologik](https://github.com/allegro/elasticsearch-analysis-morfologik) | licencja inna niż Apache 2.0 | równorzędny technicznie; **[DO DECYZJI OPERATORA]** przy wyborze licencji |

**Decyzja.** OpenSearch, z analizą polszczyzny wybraną pomiarem na liście przeciwstawnych par
terminów w etapie pierwszym wdrożenia (rozdz. 16): trzy warianty — Hunspell `pl_PL` bez reguły
`PFX b`, Stempel, Morfologik. Kryterium: zero trafień „czyn dozwolony” na zapytanie „czyn
niedozwolony” oraz trafienie form odmienionych w co najmniej 98 % par kontrolnych.
**Konsekwencje.** Indeks jest odtwarzalny z `lex`, więc nie wchodzi do kopii nieodtwarzalnych.

### 5.3 Indeks wektorowy — Qdrant

**Kontekst.** Indeks wektorowy przepisów liczy rząd 46 tys. punktów powołanych, do 1 mln wszystkich
przepisów. Przeszukanie siłowe 100 tys. wektorów trwa 11,6 ms, a 1 mln — 117,3 ms na 6 wątkach
[pomiar własny: 03_rozroznialnosc_wektora.py]. Qdrant już działa na serwerze [dane z dysku:
zlecenie, pkt 8].

| Wariant | Zalety | Wady | Ocena |
|---|---|---|---|
| Qdrant | działa; 2,2 ms na 1 mln punktów [pomiar: PROJEKT-ARCHITEKTURY-BAZY]; filtr po ładunku; aliasy kolekcji | osobny proces | **wybrany** |
| `pgvector` w PostgreSQL | jeden magazyn | rozszerzenie spoza obrazu; wektory w kopii bazy | odrzucony |
| przeszukanie siłowe w pamięci usługi | zero infrastruktury | 117 ms przy 1 mln punktów przekracza budżet | droga awaryjna przy awarii Qdrant |

**Decyzja.** Qdrant, kolekcja `przepisy`, wektor gęsty 1024 wymiary, bez kwantowania (1 mln punktów
× 4 KB = rząd 4 GB [szacunek]). **Konsekwencje.** Liczenie wektorów nie wymaga vGPU: 982 284
przepisy przy 35,7 tekstu/s na 6 wątkach to 7,6 h jednorazowo [pomiar własny:
03_rozroznialnosc_wektora.py], a przyrost tygodniowy to minuty.

### 5.4 Graf cytowań — PostgreSQL i obliczenia wsadowe

**Kontekst.** Graf ma 1,63 mln węzłów i 4,93 mln krawędzi z celem w bazie [pomiar własny:
04_graf_cytowan.py]. Linie orzecznicze wymagają PageRank, współcytowania i wykrywania skupisk.

**Decyzja.** Krawędzie w `orzecznictwo.cytowanie`, obliczenia wsadowe w Pythonie na macierzy
rzadkiej raz na wydanie, wynik w `linie.*`. PageRank całego grafu: 1,82 s; macierz współcytowania
tysiąca najczęściej cytowanych: 0,06 s [pomiar własny: 04_graf_cytowan.py]. Baza grafowa nie jest
potrzebna. **Konsekwencje.** Przejścia interaktywne po grafie (cytujące, cytowane, najsilniej
powiązane) są odczytem gotowych tabel, nie przejściem rekurencyjnym w czasie zapytania.

### 5.5 Modele językowe — Claude przez API i model otwarty na vGPU

**Kontekst.** Na serwerze nie ma dużego modelu językowego ani karty GPU [dane z dysku:
/context — czego na tym serwerze nie ma]. Agent potrzebuje rozumienia polszczyzny prawniczej
i wywołań narzędzi. Auto-Tezy to przetwarzanie wsadowe milionów dokumentów.

| Zadanie | Model | Cena za 1 mln tokenów wejście / wyjście | Uzasadnienie |
|---|---|---|---|
| analiza intencji, odpowiedź końcowa | Claude Sonnet 5 `claude-sonnet-5` | 2 / 10 USD | stosunek jakości do ceny; okno 1 mln tokenów |
| klasyfikacja kandydatów, weryfikacja przepisów | Claude Haiku 4.5 `claude-haiku-4-5-20251001` | 1 / 5 USD | wiele równoległych wywołań krótkich |
| zapytania oznaczone jako trudne, spór klasyfikacji, ocena wstępna zbioru kontrolnego | Claude Opus 5 `claude-opus-5` | 5 / 25 USD | najwyższa jakość rozumowania w cenie o połowę niższej niż Fable 5.1 |
| — | Claude Fable 5.1 `claude-fable-5-1` | 10 / 50 USD | **nie rekomendowany** dla ruchu produkcyjnego: dwukrotność ceny Opus 5 i wymóg 30-dniowej retencji danych, bez zerowej retencji |
| Auto-Tezy wsadowo | model otwarty na vGPU, kandydat Bielik 11B v2 (Apache 2.0) [źródło zewnętrzne: speakleash/Bielik-11B-v2](https://huggingface.co/speakleash/Bielik-11B-v2) | koszt karty 1,99–2,89 USD/h [źródło zewnętrzne: Runpod H100 pricing 2026](https://www.spheron.network/blog/runpod-h100-pricing-2026/) | decyzja Operatora o vGPU; 7–20 razy taniej niż Claude w trybie wsadowym [szacunek z rozdz. 13.3] |

Ceny i warunki: [źródło zewnętrzne: Anthropic — Pricing](https://platform.claude.com/docs/en/about-claude/pricing);
tryb wsadowy obniża cenę o 50 %, odczyt z bufora podręcznego kosztuje 0,1 ceny wejścia, a przetwarzanie
wyłącznie w USA podnosi cenę 1,1 raza. Wymóg retencji Fable 5.1: [źródło zewnętrzne: dokumentacja
modeli Claude, umiejętność `claude-api`, stan 2026-06-24].

**Decyzja.** Agent na Sonnet 5 z klasyfikacją na Haiku 4.5 i eskalacją do Opus 5; Auto-Tezy
na vGPU po pilotażu. **Konsekwencje.** Poufność zapytań wymaga bramki pseudonimizacji i umowy
o przetwarzaniu (rozdz. 8.8); tryb lokalny działa bez API.

### 5.6 Magazyn plików źródłowych i orkiestracja potoku

| Rzecz | Rozstrzygnięcie | Odrzucona alternatywa | Powód |
|---|---|---|---|
| magazyn plików | system plików na partycji danych, ścieżka wyznaczona skrótem SHA-256, wpis w `rob_*.pobranie` | obiektowy magazyn S3 | jeden serwer; 64 GB materiału [dane z dysku: DRZEWO-PROJEKTU] nie uzasadnia usługi obiektowej |
| orkiestracja | potok w Pythonie, kroki idempotentne, stan w `wspolne.wydanie`, uruchomienie `systemd.timer` | Airflow, Dagster | jeden cykl tygodniowy o kilkunastu krokach; stan i tak musi być w bazie, żeby wycofanie było transakcyjne |
| obliczenia wsadowe na vGPU | kontener z modelem uruchamiany na czas zadania; wejście i wyjście jako pliki JSONL ze skrótem | stała maszyna z kartą | decyzja Operatora o vGPU; przyrost tygodniowy nie uzasadnia stałej karty |

### 5.7 Czego projekt nie wprowadza

| Nie wprowadza | Dlaczego |
|---|---|
| wektorów treści, tez, tytułów orzeczeń ani komentarzy | reguła z pkt 6 zlecenia |
| osobnego procesu bazy dla każdej bazy składowej | klucz obcy przez granicę bazy jest niemożliwy [pomiar: PROJEKT-ARCHITEKTURY-BAZY]; rozdzielenie osiągają schematy, role i potoki |
| bazy grafowej | graf mieści się w macierzy rzadkiej; PageRank 1,82 s |
| porządkowania wtórnego modelem krzyżowym na procesorze w drodze zapytania | 106–186 ms na kandydata [pomiar: PROJEKT-ARCHITEKTURY-BAZY]; 50 kandydatów to rząd 5–9 s |
| kolejki komunikatów | potok jest wsadowy i tygodniowy; kolejka nie ma odbiorcy |

---

## 6. Struktura baz danych

### 6.1 Klaster, bazy i schematy

Magazyn podstawowy to jeden klaster PostgreSQL 18 z dwiema bazami. Baza `lex` jest produkcyjna
i niesie opublikowane wydania. Baza `lex_roboczy` jest repozytorium roboczym (staging): przyjmuje
surowy materiał tygodniowy, przetwarza go i waliduje, nie obsługuje zapytań użytkowników.
Rozdzielenie na dwie bazy, a nie na dwa schematy, wynika z jednego powodu: przebieg walidacji
potrafi trwać godzinami i blokować tabele, a baza produkcyjna nie może tego odczuć. Klucz obcy
między bazami nie jest potrzebny, bo publikacja przenosi wiersze, a nie odsyłacze
[pomiar: PROJEKT-ARCHITEKTURY-BAZY — klucz obcy przez granicę bazy jest niemożliwy].

Diagram pokazuje położenie baz składowych i silników pochodnych.

```
┌──────────────────────────── klaster PostgreSQL 18 ─────────────────────────────┐
│                                                                                │
│  baza lex_roboczy (repozytorium robocze)     baza lex (produkcja)              │
│  ┌──────────────────────────────┐            ┌───────────────────────────────┐ │
│  │ rob_eli      rob_portal      │  wydanie   │ tozsamosc    rejestr tożsamości│ │
│  │ rob_sn       rob_cellar      │ ─────────► │ akty         baza aktów        │ │
│  │ rob_tk       rob_instytucje  │  (delta w  │ orzecznictwo baza orzecznictwa │ │
│  │ rob_komentarze               │  jednej    │ interpretacje zbiór odrębny    │ │
│  │ walidacja    przeglad        │  transakcji│ komentarze   baza komentarzy   │ │
│  └──────────────────────────────┘  )         │ instytucje   baza instytucji   │ │
│                                              │ linie        linie orzecznicze │ │
│                                              │ wspolne      słowniki, wydania │ │
│                                              │ wyszukiwanie klucze wektorów   │ │
│                                              └───────────────┬───────────────┘ │
└──────────────────────────────────────────────────────────────┼─────────────────┘
                                                               │ budowa po publikacji
                         ┌─────────────────────────────────────┼──────────────────┐
                         ▼                                     ▼                  ▼
                ┌──────────────────┐                 ┌──────────────────┐ ┌──────────────┐
                │ OpenSearch       │                 │ Qdrant           │ │ magazyn plików│
                │ indeks leksykalny│                 │ wektory przepisów│ │ źródłowych    │
                │ (odtwarzalny)    │                 │ (odtwarzalny)    │ │ (niezmienny)  │
                └──────────────────┘                 └──────────────────┘ └──────────────┘
```

Legenda: strzałka „wydanie” oznacza publikację różnicy tygodniowej w jednej transakcji bazy
`lex`; silniki pochodne przebudowuje się z `lex` i nie są źródłem prawdy.

| Schemat bazy `lex` | Baza składowa z pkt 4 zlecenia | Zawartość | Wierszy na start |
|---|---|---|---:|
| `tozsamosc` | wspólny rejestr | trwałe identyfikatory aktów, przepisów i orzeczeń; tylko dopisywanie | 155 039 aktów [dane z dysku: akty-wykaz.jsonl] · 982 284 przepisów [dane z dysku: METRYKA.json] · 3 027 565 pozycji wykazu orzeczeń, w tym 2 726 832 bez duplikatów [dane z dysku: METRYKA-orzeczenia-wykaz.json] |
| `akty` | Baza 1 — Akty prawne | wersje aktów, brzmienia przepisów, zmiany, kotwice tekstów jednolitych | 222 774 wersji aktów [dane z dysku: METRYKA-akty-wersje] |
| `orzecznictwo` | Baza 2 — Orzecznictwo | metryka, treść, tezy, streszczenia, powiązania z przepisami, cytowania | 17 413 384 powiązań · 6 400 764 cytowań [dane z dysku: METRYKA.json] |
| `interpretacje` | poza bazami 1–4 | interpretacje podatkowe — nie są orzeczeniami | 198 254 [dane z dysku: METRYKA-orzeczenia-wykaz.json] |
| `komentarze` | Baza 3 — Komentarze | publikacje, komentarze, przypięcia do przepisów i orzeczeń | 3 378 z 47 publikacji [dane z dysku: WYNIKI-SEGREGACJI] |
| `instytucje` | Baza 4 — Instytucje | podmioty, identyfikatory, właściwość rzeczowa i miejscowa w czasie | 396 sądów · 2 191 wydziałów · 416 prokuratur · 2 481 kancelarii komorniczych [dane z dysku: STAN-ZEBRANEGO-MATERIALU] |
| `linie` | linie orzecznicze | linie, członkostwo, miary wpływu, powiązania najsilniejsze | wyliczane |
| `wspolne` | wspólny | słowniki gałęzi i dziedzin, klasyfikacja, źródła i horyzonty, wydania, kolejka przeglądu | — |
| `wyszukiwanie` | wspólny | teksty wejściowe wektorów i ich przypisanie do przepisów | wyliczane |

### 6.2 Rejestr tożsamości

Rejestr tożsamości rozwiązuje sprzeczność, której projekt wcześniejszy nie domknął: klucz obcy
wymusza integralność, ale wiąże cykl życia modułów — tabeli brzmień nie da się przebudować, jeśli
17,4 mln powiązań wskazuje jej wiersze z regułą `ON DELETE RESTRICT`. Tutaj powiązania wskazują
**tożsamość** przepisu, a nie jego brzmienie. Tożsamość nigdy nie jest usuwana, więc klucz obcy
działa przez granicę schematów bez sprzęgania przebudów.

```sql
CREATE SCHEMA tozsamosc;

CREATE TABLE tozsamosc.akt (
  id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  eli             text NOT NULL UNIQUE,
  publikator      text NOT NULL CHECK (publikator IN ('DU','MP','EU','LOK')),
  rok             int  NOT NULL,
  pozycja         text NOT NULL,
  utworzono_w_wydaniu bigint NOT NULL,
  CHECK (eli ~ '^(DU|MP)/[0-9]{4}/[0-9]+$' OR publikator IN ('EU','LOK'))
);

CREATE TABLE tozsamosc.przepis (
  id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id          bigint NOT NULL REFERENCES tozsamosc.akt(id),
  numer_artykulu  text   NOT NULL,          -- '22¹', '415', '' dla powiązania z aktem jako całością
  numer_kanon     text   NOT NULL,          -- '22^1', '415' — indeks górny zapisany jawnie
  sciezka         ltree  NOT NULL,          -- ksiega_1.tytul_2.art_22^1
  utworzono_w_wydaniu bigint NOT NULL,
  UNIQUE (akt_id, numer_kanon)
);

CREATE TABLE tozsamosc.orzeczenie (
  id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  numer_ewidencyjny text NOT NULL UNIQUE CHECK (numer_ewidencyjny ~ '^DanacoLex[0-9]+$'),
  utworzono_w_wydaniu bigint NOT NULL
);

-- Tylko dopisywanie: rola aplikacji nie ma DELETE ani UPDATE kolumn tożsamości.
REVOKE DELETE, UPDATE ON ALL TABLES IN SCHEMA tozsamosc FROM lex_zapis;
GRANT  INSERT, SELECT ON ALL TABLES IN SCHEMA tozsamosc TO lex_zapis;
```

Kolumna `numer_kanon` zapisuje indeks górny jawnie (`22^1`). Kontrola gałęzi wersjonowania
wykazała **1 072 jednostki**, w których `art. 22¹` i `art. 221` KC sklejono w jeden klucz
[dane z dysku: raporty-kontroli/kontrola-akty-wersje.md]. Ograniczenie `UNIQUE (akt_id,
numer_kanon)` wraz z regułą walidacji z rozdz. 9.3 czyni to sklejenie wykrywalnym przy
wczytaniu, a nie po fakcie. To samo pole jest podstawą tekstu wejściowego wektora (rozdz. 3.6).

Przepis przenumerowany albo przeniesiony nie zmienia tożsamości starego numeru; zapisuje się
następstwo:

```sql
CREATE TABLE tozsamosc.przepis_nastepstwo (
  przepis_id          bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  przepis_nastepca_id bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  data_zmiany         date   NOT NULL,
  akt_zmieniajacy_id  bigint REFERENCES tozsamosc.akt(id),
  PRIMARY KEY (przepis_id, przepis_nastepca_id),
  CHECK (przepis_id <> przepis_nastepca_id)
);
```

### 6.3 Baza składowa aktów prawnych

Wersjonowanie jest dwupoziomowe: wersja aktu i brzmienie przepisu. Konstrukcję wykluczającą
nakładanie zakresów projekt przejmuje z opracowania wcześniejszego, gdzie sprawdzono ją na żywym
silniku [pomiar: PROJEKT-ARCHITEKTURY-BAZY — wstawienie zakresu nachodzącego odrzucone przez
bazę]. Nowe są trzy rzeczy: rozdzielenie pewności zakresu od pewności treści na pięć stopni,
tabela zmian z datą stosowania odrębną od daty wejścia w życie oraz tabela kotwic tekstów
jednolitych, na której opiera się sprawdzenie rekonstrukcji.

```sql
CREATE SCHEMA akty;
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TYPE akty.pewnosc_tresci AS ENUM (
  'tekst_ujednolicony_sejm',       -- plik U z ELI
  'tekst_jednolity_ogloszony',     -- plik T z obwieszczenia
  'tekst_ogloszony_bez_zmian',     -- H albo O, akt nienowelizowany
  'rekonstrukcja_zgodna_z_kotwica',-- nałożenie nowelizacji dało tekst jednolity z roku B
  'rekonstrukcja_bez_kotwicy'      -- nałożenie nowelizacji bez sprawdzenia; pokazywana z ostrzeżeniem
);
CREATE TYPE akty.stan_konca AS ENUM ('obowiazuje','zmieniony','uchylony','wygasl','utracil_moc_wyrokiem_tk');

CREATE TABLE akty.akt (
  akt_id            bigint PRIMARY KEY REFERENCES tozsamosc.akt(id),
  adres_publikacyjny text NOT NULL,
  rodzaj            text NOT NULL,
  organ_wydajacy    text,
  tytul             text NOT NULL,
  rozwiniecie_tytulu varchar(100) NOT NULL,       -- wejście wektora, rozdz. 3.4
  wersja_reguly_tytulu smallint NOT NULL,
  data_aktu         date,
  wejscie_w_zycie   date,
  status_eli        text NOT NULL,
  w_mocy            boolean NOT NULL,
  wydanie_id        bigint NOT NULL
);

CREATE TABLE akty.akt_oznaczenie (
  oznaczenie  text   NOT NULL,     -- 'KC', 'k.c.', 'WDU19640160093', 'DU/1964/93'
  rodzaj      text   NOT NULL CHECK (rodzaj IN ('skrot_urzedowy','skrot_potoczny','isap','eli','tytul_wersalikami')),
  akt_id      bigint NOT NULL REFERENCES tozsamosc.akt(id),
  PRIMARY KEY (oznaczenie, rodzaj)
);

CREATE TABLE akty.wersja_aktu (
  akt_id       bigint    NOT NULL REFERENCES tozsamosc.akt(id),
  obowiazuje   daterange NOT NULL,
  stan_konca   akty.stan_konca NOT NULL,
  podstawa     text      NOT NULL,        -- 'entryIntoForce', 'tekst_jednolity', 'krawedz_uchylenia'
  pewnosc_zakresu text   NOT NULL CHECK (pewnosc_zakresu IN ('rejestr','wyprowadzona','sprzeczna_w_rejestrze')),
  EXCLUDE USING gist (akt_id WITH =, obowiazuje WITH &&),
  CHECK (upper_inf(obowiazuje) = (stan_konca = 'obowiazuje')),
  CHECK (lower(obowiazuje) IS NOT NULL)
);

CREATE TABLE akty.brzmienie (
  przepis_id      bigint    NOT NULL REFERENCES tozsamosc.przepis(id),
  obowiazuje      daterange NOT NULL,
  stan_konca      akty.stan_konca NOT NULL,
  tekst           text      NOT NULL,
  pewnosc_tresci  akty.pewnosc_tresci NOT NULL,
  akt_zmieniajacy_id bigint REFERENCES tozsamosc.akt(id),
  skrot_tresci    bytea GENERATED ALWAYS AS (sha256(convert_to(tekst,'UTF8'))) STORED,
  wydanie_id      bigint    NOT NULL,
  EXCLUDE USING gist (przepis_id WITH =, obowiazuje WITH &&),
  CHECK (upper_inf(obowiazuje) = (stan_konca = 'obowiazuje')),
  CHECK (isempty(obowiazuje) = false)
);

CREATE TABLE akty.zmiana (
  id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_zmieniany_id   bigint NOT NULL REFERENCES tozsamosc.akt(id),
  akt_zmieniajacy_id bigint REFERENCES tozsamosc.akt(id),
  przepis_id         bigint REFERENCES tozsamosc.przepis(id),   -- NULL: zmiana znana tylko na poziomie aktu
  rodzaj             text NOT NULL CHECK (rodzaj IN
                     ('nowe_brzmienie','dodanie','uchylenie','przenumerowanie','utrata_mocy_wyrokiem_tk','przywrocenie')),
  data_wejscia       date,
  data_stosowania    date,            -- odroczone stosowanie; raport kontroli: 101 rekordów je gubiło
  zastrzezenie       text,
  zrodlo             text NOT NULL,   -- 'eli_references', 'odnosnik_u', 'porownanie_tj', 'akt_zmieniajacy'
  pewnosc            text NOT NULL CHECK (pewnosc IN ('wysoka','srednia','niska')),
  powod_niepewnosci  text,
  CHECK (pewnosc = 'wysoka' OR powod_niepewnosci IS NOT NULL),
  CHECK (data_stosowania IS NULL OR data_wejscia IS NULL OR data_stosowania >= data_wejscia)
);

CREATE TABLE akty.kotwica_tekstu_jednolitego (
  akt_id            bigint NOT NULL REFERENCES tozsamosc.akt(id),
  stan_na           date   NOT NULL,
  eli_obwieszczenia text   NOT NULL,
  skrot_pliku       bytea  NOT NULL,
  PRIMARY KEY (akt_id, stan_na)
);

CREATE TABLE akty.powiazanie_aktow (
  akt_id           bigint NOT NULL REFERENCES tozsamosc.akt(id),
  akt_powiazany_id bigint NOT NULL REFERENCES tozsamosc.akt(id),
  rodzaj           text   NOT NULL,   -- rodzaje krawędzi references z API ELI
  data             date,
  PRIMARY KEY (akt_id, akt_powiazany_id, rodzaj)
);
```

Wymogi zlecenia wobec bazy aktów i konstrukcja, która je spełnia:

| Wymóg z pkt 4 zlecenia | Konstrukcja | Zapytanie |
|---|---|---|
| dostęp do każdej historycznej wersji przepisu | `akty.brzmienie` z zakresem `daterange` | `WHERE przepis_id = :p AND obowiazuje @> :data` |
| porównanie zmian między wersjami | dwa brzmienia tego samego `przepis_id`; różnica wyrazowa liczona przy odczycie i buforowana po parze `skrot_tresci` | `ORDER BY lower(obowiazuje)` + różnica w usłudze |
| przejście od pierwszej wersji do aktualnego brzmienia | łańcuch brzmień posortowany po początku zakresu, z przejściem przez `przepis_nastepstwo` przy przenumerowaniu | rekurencyjne `WITH RECURSIVE` po następstwie |
| powiązania aktu z orzecznictwem, komentarzami, liniami i instytucjami | klucze obce do `tozsamosc.przepis` w `orzecznictwo.orzeczenie_przepis`, `komentarze.komentarz_przepis`, `linie.linia`, `instytucje.podstawa_wlasciwosci` | złączenia po `przepis_id` |
| jawny stopień pewności treści | `pewnosc_tresci` z pięcioma wartościami | filtr i oznaczenie w odpowiedzi |

### 6.4 Baza składowa orzecznictwa

Orzeczenie nie ma wersji i nie traci ważności [dane z dysku: DECYZJE-OPERATORA — orzeczenie nie
traci ważności]. Metryka jest oddzielona od treści, bo treść to rząd 24 GB po kompresji
[pomiar: PROJEKT-ARCHITEKTURY-BAZY], a zapytania metryczne nie mają jej czytać.

```sql
CREATE SCHEMA orzecznictwo;

CREATE TABLE orzecznictwo.orzeczenie (
  orzeczenie_id     bigint PRIMARY KEY REFERENCES tozsamosc.orzeczenie(id),
  organ             text   NOT NULL,       -- SN, TK, NSA, WSA, SA, SO, SR, TSUE, ETPCz, KIO
  podmiot_id        bigint REFERENCES instytucje.podmiot(podmiot_id),
  powod_braku_podmiotu text,
  wydzial_id        bigint REFERENCES instytucje.jednostka_organizacyjna(jednostka_id),
  sygnatura         text   NOT NULL,
  sygnatura_norm    text   NOT NULL,
  kod_repertorium   text,
  data_orzeczenia   date,
  zrodlo_daty       text   NOT NULL CHECK (zrodlo_daty IN ('naglowek_tresci','portal','kolumna_zastana','brak')),
  pewnosc_daty      text   NOT NULL CHECK (pewnosc_daty IN ('pewna','prawdopodobna','sporna','brak')),
  rodzaj            text   NOT NULL,       -- wyrok, postanowienie, uchwała, uchwała 7 sędziów, zarządzenie
  rozstrzyga_sprawe boolean NOT NULL,      -- zarządzenia i wyciągi z protokołu: false
  ecli              text UNIQUE,
  celex             text UNIQUE,
  jezyk             text   NOT NULL DEFAULT 'pl',
  kanal_zrodlowy    text   NOT NULL,
  duplikat_do       bigint REFERENCES tozsamosc.orzeczenie(id),
  wydanie_id        bigint NOT NULL,
  CHECK (podmiot_id IS NOT NULL OR powod_braku_podmiotu IS NOT NULL),
  CHECK (duplikat_do IS NULL OR duplikat_do <> orzeczenie_id),
  CHECK (data_orzeczenia IS NOT NULL OR pewnosc_daty = 'brak')
);
CREATE UNIQUE INDEX orzeczenie_klucz_naturalny
  ON orzecznictwo.orzeczenie (organ, coalesce(podmiot_id,0), sygnatura_norm, data_orzeczenia, rodzaj)
  WHERE duplikat_do IS NULL AND pewnosc_daty IN ('pewna','prawdopodobna');

CREATE TABLE orzecznictwo.tresc (
  orzeczenie_id bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  organ         text   NOT NULL,           -- klucz partycji; partycje: WSA, NSA, SN, powszechne, TK, UE, pozostałe
  tekst         text   NOT NULL,
  znakow        int    GENERATED ALWAYS AS (char_length(tekst)) STORED,
  udzial_liter  real   NOT NULL CHECK (udzial_liter BETWEEN 0 AND 1),
  skrot_tresci  bytea  NOT NULL,
  plik_zrodlowy text   NOT NULL,
  PRIMARY KEY (orzeczenie_id, organ)
) PARTITION BY LIST (organ);

CREATE TABLE orzecznictwo.teza (
  teza_id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  orzeczenie_id  bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  tekst          text   NOT NULL,
  pochodzenie    text   NOT NULL CHECK (pochodzenie IN
                 ('portal_ms','zastana_redakcyjna','auto_teza','fragment_uzasadnienia')),
  model          text,                      -- dla auto_teza: nazwa i wersja modelu
  wersja_instrukcji text,
  stan_przegladu text   NOT NULL CHECK (stan_przegladu IN ('przyjeta','do_przegladu','odrzucona_przez_czlowieka')),
  powod_przegladu text,
  wydanie_id     bigint NOT NULL,
  CHECK (stan_przegladu <> 'do_przegladu' OR powod_przegladu IS NOT NULL),
  CHECK (pochodzenie <> 'auto_teza' OR model IS NOT NULL)
);

CREATE TABLE orzecznictwo.streszczenie (
  orzeczenie_id bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  rodzaj        text   NOT NULL CHECK (rodzaj IN ('eksperckie','automatyczne')),
  autor         text   NOT NULL,
  tekst         text   NOT NULL,
  PRIMARY KEY (orzeczenie_id, rodzaj, autor)
);

CREATE TABLE orzecznictwo.orzeczenie_przepis (
  orzeczenie_id  bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  przepis_id     bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  paragraf       text   NOT NULL DEFAULT '',
  surowy         text,
  zrodlo         text   NOT NULL,         -- tekst, portalms_xlexlink, eureka, teza, przypisanie
  pewnosc        real   NOT NULL CHECK (pewnosc BETWEEN 0 AND 1),
  PRIMARY KEY (orzeczenie_id, przepis_id, paragraf, zrodlo)
);

CREATE TABLE orzecznictwo.cytowanie (
  zrodlo_id      bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  cel_id         bigint REFERENCES tozsamosc.orzeczenie(id),
  sygnatura_celu text   NOT NULL,
  wystapien      int    NOT NULL CHECK (wystapien > 0),
  charakter      text   NOT NULL DEFAULT 'nieustalony' CHECK (charakter IN
                 ('aprobujacy','polemiczny','odrozniajacy','neutralny','nieustalony')),
  pewnosc        real   NOT NULL,
  PRIMARY KEY (zrodlo_id, sygnatura_celu),
  CHECK (cel_id IS NULL OR cel_id <> zrodlo_id)
);
```

Reguła `CHECK (stan_przegladu <> 'do_przegladu' OR powod_przegladu IS NOT NULL)` zapisuje
rozstrzygnięcie Operatora o bramce pokrycia cytatem: bramka kieruje do przeglądu, nie odrzuca
[dane z dysku: DECYZJE-OPERATORA — bramka pokrycia cytatem zdjęta]. Tabela `teza` przyjmuje
wartość `fragment_uzasadnienia` dla 747 362 pozycji bazy zastanej, które nie są tezami
[dane z dysku: raporty-kontroli/naprawa-pismiennictwo.md], i nie wpuszcza ich do indeksu tez.

### 6.5 Baza składowa komentarzy

```sql
CREATE SCHEMA komentarze;

CREATE TABLE komentarze.publikacja (
  publikacja_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tytul         text NOT NULL,
  autorzy       text[] NOT NULL,
  wydawca       text,
  rok_wydania   int,
  isbn          text,
  stan_prawny   date,
  licencja      text NOT NULL,     -- podstawa korzystania; bez licencji wiersz nie wchodzi do wydania
  zrodlo        text NOT NULL
);

CREATE TABLE komentarze.komentarz (
  komentarz_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  publikacja_id bigint NOT NULL REFERENCES komentarze.publikacja(publikacja_id),
  tytul         text,
  tekst         text NOT NULL,
  kompletnosc   text NOT NULL CHECK (kompletnosc IN ('pelny','fragment')),
  wydanie_id    bigint NOT NULL
);

CREATE TABLE komentarze.komentarz_przepis (
  komentarz_id  bigint NOT NULL REFERENCES komentarze.komentarz(komentarz_id),
  przepis_id    bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  stan_na       date,               -- brzmienie, którego komentarz dotyczy
  pewnosc       text NOT NULL CHECK (pewnosc IN ('wysoka','srednia','propozycja')),
  PRIMARY KEY (komentarz_id, przepis_id)
);

CREATE TABLE komentarze.komentarz_orzeczenie (
  komentarz_id  bigint NOT NULL REFERENCES komentarze.komentarz(komentarz_id),
  orzeczenie_id bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  PRIMARY KEY (komentarz_id, orzeczenie_id)
);
```

Kolumna `stan_na` rozwiązuje wadę wykrytą w kontroli piśmiennictwa: **34 komentarze** przypięte
do jednostek uchylonych z pewnością „wysoka” i bez adnotacji [dane z dysku:
raporty-kontroli/kontrola-pismiennictwo.md]. Przy odczycie komentarz stoi przy brzmieniu
z `stan_na`, a jeśli przepis w tym brzmieniu już nie obowiązuje, odpowiedź to mówi.

### 6.6 Baza składowa instytucji

Instytucje zmieniają się w czasie: sądy powstają i znikają, właściwość miejscowa jest zmieniana
rozporządzeniem. Model niesie więc zakresy obowiązywania i ten sam mechanizm wykluczania nakładek.

```sql
CREATE SCHEMA instytucje;

CREATE TABLE instytucje.podmiot (
  podmiot_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  rodzaj         text NOT NULL CHECK (rodzaj IN ('sad','trybunal','prokuratura','kancelaria_komornicza',
                 'urzad','organ_administracji','izba_odwolawcza','organ_ue')),
  nazwa          text NOT NULL,
  nadrzedny_id   bigint REFERENCES instytucje.podmiot(podmiot_id),
  obowiazuje     daterange NOT NULL,
  adres          jsonb,
  kontakt        jsonb,
  zrodlo         text NOT NULL,
  zweryfikowano  date NOT NULL
);

CREATE TABLE instytucje.identyfikator (
  podmiot_id bigint NOT NULL REFERENCES instytucje.podmiot(podmiot_id),
  system     text   NOT NULL CHECK (system IN ('regon','nip','krs','teryt','kod_portalu_ms','epuap')),
  wartosc    text   NOT NULL,
  PRIMARY KEY (system, wartosc)
);

CREATE TABLE instytucje.jednostka_organizacyjna (
  jednostka_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  podmiot_id   bigint NOT NULL REFERENCES instytucje.podmiot(podmiot_id),
  nazwa        text   NOT NULL,          -- „III Wydział Cywilny Odwoławczy”
  rodzaj_spraw text,                     -- słownik 26 właściwości rzeczowych
  powod_braku_rodzaju text,
  CHECK (rodzaj_spraw IS NOT NULL OR powod_braku_rodzaju IS NOT NULL)
);

CREATE TABLE instytucje.wlasciwosc_miejscowa (
  podmiot_id   bigint    NOT NULL REFERENCES instytucje.podmiot(podmiot_id),
  teryt_gminy  text      NOT NULL,
  rodzaj_spraw text      NOT NULL,
  obowiazuje   daterange NOT NULL,
  podstawa_akt_id bigint REFERENCES tozsamosc.akt(id),
  EXCLUDE USING gist (teryt_gminy WITH =, rodzaj_spraw WITH =, obowiazuje WITH &&)
);
```

Ograniczenie `CHECK (rodzaj_spraw IS NOT NULL OR powod_braku_rodzaju IS NOT NULL)` odpowiada na
**257 z 2 191 wydziałów** z pustym rodzajem spraw, których nikt nie odnotował [dane z dysku:
raporty-kontroli/kontrola-pismiennictwo.md]. Ograniczenie wykluczające na właściwości miejscowej
sprawia, że gmina nie może w tym samym dniu podlegać dwóm sądom tego samego rodzaju.

### 6.7 Linie orzecznicze

```sql
CREATE SCHEMA linie;

CREATE TABLE linie.linia (
  linia_id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  przepis_id        bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  zagadnienie       text   NOT NULL,       -- etykieta tekstowa z kontrolowanego słownika zagadnień przepisu
  nazwa             text   NOT NULL,
  stan              text   NOT NULL CHECK (stan IN ('kandydat','opublikowana','scalona','wygaszona')),
  scalona_do        bigint REFERENCES linie.linia(linia_id),
  wersja_algorytmu  text   NOT NULL,
  pierwsze_wydanie  bigint NOT NULL,
  ostatnie_wydanie  bigint NOT NULL,
  CHECK (stan <> 'scalona' OR scalona_do IS NOT NULL)
);

CREATE TABLE linie.czlonek (
  linia_id      bigint NOT NULL REFERENCES linie.linia(linia_id),
  orzeczenie_id bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  rola          text   NOT NULL CHECK (rola IN ('wiodace','utrwalajace','odmienne','odrozniajace')),
  wynik_wplywu  real   NOT NULL,
  pozycja       int    NOT NULL,
  PRIMARY KEY (linia_id, orzeczenie_id),
  UNIQUE (linia_id, pozycja)
);

CREATE TABLE linie.wplyw (
  orzeczenie_id         bigint PRIMARY KEY REFERENCES tozsamosc.orzeczenie(id),
  cytowan_bezposrednich int  NOT NULL,
  cytowan_wazonych      real NOT NULL,
  pagerank              double precision NOT NULL,
  wydanie_id            bigint NOT NULL
);

CREATE TABLE linie.powiazanie (
  orzeczenie_id           bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  orzeczenie_powiazane_id bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  wynik                   real   NOT NULL,
  skladowe                jsonb  NOT NULL,   -- cytowanie, współcytowanie, sprzężenie, wspólny przepis, zagadnienie
  PRIMARY KEY (orzeczenie_id, orzeczenie_powiazane_id),
  CHECK (orzeczenie_id <> orzeczenie_powiazane_id)
);
```

### 6.8 Schemat wspólny i wydania

```sql
CREATE SCHEMA wspolne;

CREATE TABLE wspolne.zrodlo (
  zrodlo_id           text PRIMARY KEY,     -- 'eli_sejm', 'portal_ms', 'sn', 'cellar', 'ipo_tk', 'cbosa', 'standardyprawa'
  stan                text NOT NULL CHECK (stan IN ('czynne','zamrozone','wygaszone','nierozpoznane')),
  horyzont_kompletnosci date,               -- decyzja Operatora: data przy gałęzi, nie znacznik przy dokumencie
  ostatnie_pobranie   timestamptz,
  uwagi               text
);

CREATE TABLE wspolne.wydanie (
  wydanie_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  stan          text NOT NULL CHECK (stan IN ('budowane','zwalidowane','opublikowane','wycofane','odrzucone')),
  rozpoczeto    timestamptz NOT NULL DEFAULT now(),
  opublikowano  timestamptz,
  wycofano      timestamptz,
  powod_wycofania text,
  wynik_testu_regresji jsonb,
  CHECK (stan <> 'opublikowane' OR (opublikowano IS NOT NULL AND wynik_testu_regresji IS NOT NULL)),
  CHECK (stan <> 'wycofane' OR powod_wycofania IS NOT NULL)
);
CREATE UNIQUE INDEX jedno_wydanie_w_budowie ON wspolne.wydanie ((true)) WHERE stan = 'budowane';

CREATE TABLE wspolne.zmiana_wydania (
  wydanie_id  bigint NOT NULL REFERENCES wspolne.wydanie(wydanie_id),
  tabela      regclass NOT NULL,
  klucz       jsonb    NOT NULL,
  operacja    text     NOT NULL CHECK (operacja IN ('wstawienie','zmiana','zamkniecie_zakresu')),
  obraz_przed jsonb,                         -- podstawa wycofania wydania bez odtwarzania klastra
  PRIMARY KEY (wydanie_id, tabela, klucz)
);

CREATE TABLE wspolne.klasyfikacja (
  rodzaj_bytu text   NOT NULL CHECK (rodzaj_bytu IN ('akt','przepis','orzeczenie','komentarz','linia')),
  byt_id      bigint NOT NULL,
  galaz       text   NOT NULL,
  dziedzina   text   NOT NULL DEFAULT '',
  wiodaca     boolean NOT NULL DEFAULT false,
  zrodlo      text   NOT NULL,
  pewnosc     text   NOT NULL CHECK (pewnosc IN ('wysoka','srednia','niska')),
  PRIMARY KEY (rodzaj_bytu, byt_id, galaz, dziedzina)
);
CREATE UNIQUE INDEX klasyfikacja_jedna_wiodaca ON wspolne.klasyfikacja (rodzaj_bytu, byt_id) WHERE wiodaca;

CREATE TABLE wspolne.kolejka_przegladu (
  pozycja_id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  wydanie_id   bigint REFERENCES wspolne.wydanie(wydanie_id),
  regula       text   NOT NULL,             -- nazwa reguły walidacji z rozdz. 9.3
  rodzaj_bytu  text   NOT NULL,
  klucz        jsonb  NOT NULL,
  powod        text   NOT NULL,
  blokuje_publikacje boolean NOT NULL,
  rozstrzygnieto timestamptz,
  rozstrzygnal   text,
  rozstrzygniecie text,
  CHECK ((rozstrzygnieto IS NULL) = (rozstrzygniecie IS NULL))
);
```

Indeks `jedno_wydanie_w_budowie` wymusza, że w danej chwili buduje się jedno wydanie. Tabela
`zmiana_wydania` przechowuje obraz sprzed zmiany i pozwala wycofać opublikowane wydanie bez
odtwarzania klastra z kopii (rozdz. 9.7).

### 6.9 Schemat wyszukiwania — klucze wektorów

To jest schemat, w którym reguła wektorowania z pkt 6 zlecenia staje się ograniczeniem bazy.
Tekst wejściowy wektora jest **wartością wyliczaną z tożsamości**, nie polem wypełnianym ręcznie,
i jest niepowtarzalny: identyczny tekst dostaje jeden wektor, niezależnie od liczby dokumentów.

```sql
CREATE SCHEMA wyszukiwanie;

CREATE TABLE wyszukiwanie.wejscie_wektora (
  wejscie_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  numer_artykulu   text NOT NULL,
  eli              text NOT NULL,
  rozwiniecie_tytulu varchar(100) NOT NULL,
  tekst            text GENERATED ALWAYS AS
                   ('art. ' || numer_artykulu || ' | ' || eli || ' | ' || rozwiniecie_tytulu) STORED,
  wersja_szablonu  smallint NOT NULL,
  model            text NOT NULL,          -- 'BGE-M3'
  punkt_qdrant     uuid NOT NULL UNIQUE,
  UNIQUE (numer_artykulu, eli, rozwiniecie_tytulu, wersja_szablonu, model),
  CHECK (char_length(numer_artykulu) <= 20),
  CHECK (char_length('art. ' || numer_artykulu || ' | ' || eli || ' | ' || rozwiniecie_tytulu) <= 150)
);

CREATE TABLE wyszukiwanie.przepis_wejscie (
  przepis_id  bigint PRIMARY KEY REFERENCES tozsamosc.przepis(id),
  wejscie_id  bigint NOT NULL REFERENCES wyszukiwanie.wejscie_wektora(wejscie_id)
);
```

Ograniczenie `CHECK (char_length(...) <= 150)` zamienia regułę Operatora w warunek, którego baza
nie przepuści. Brak kolumny z treścią przepisu, tezą albo tytułem orzeczenia jest celowy:
schemat nie ma gdzie przyjąć innego tekstu wejściowego.

### 6.10 Schemat encji i relacji

Diagram pokazuje encje kluczowe i kierunek kluczy obcych; strzałka wskazuje encję wskazywaną.

```
                         ┌───────────────────────────┐
                         │ tozsamosc.akt             │◄──────────────┐
                         └─────────────▲─────────────┘               │
                                       │ akt_id                      │ akt_zmieniajacy_id
┌──────────────────┐     ┌─────────────┴─────────────┐     ┌─────────┴─────────┐
│ akty.brzmienie   ├────►│ tozsamosc.przepis         │◄────┤ akty.zmiana       │
│ (zakres, treść)  │     └──▲────────▲────────▲──────┘     └───────────────────┘
└──────────────────┘        │        │        │
                            │        │        └──────────────────────┐
         ┌──────────────────┴──┐  ┌──┴──────────────────────┐  ┌─────┴──────────────────────┐
         │ orzecznictwo.       │  │ komentarze.             │  │ wyszukiwanie.              │
         │ orzeczenie_przepis  │  │ komentarz_przepis       │  │ przepis_wejscie ──► wejscie│
         └──────────┬──────────┘  └────────────┬────────────┘  │ _wektora (≤150 znaków)     │
                    │ orzeczenie_id            │ komentarz_id  └────────────────────────────┘
                    ▼                          ▼
         ┌─────────────────────┐    ┌─────────────────────┐    ┌──────────────────────────┐
         │ tozsamosc.orzeczenie│◄───┤ komentarze.komentarz│    │ linie.linia ──► przepis   │
         └──▲──────▲──────▲────┘    └─────────────────────┘    │ linie.czlonek ──► orzecz. │
            │      │      │                                    └──────────────────────────┘
   ┌────────┴──┐ ┌─┴──────┴──────────┐  ┌───────────────────────────────┐
   │ teza      │ │ cytowanie         │  │ orzecznictwo.orzeczenie ──►   │
   │ streszcz. │ │ (zrodlo_id,cel_id)│  │ instytucje.podmiot, wydział   │
   └───────────┘ └───────────────────┘  └───────────────────────────────┘
```

Legenda: „orzecz.” — `tozsamosc.orzeczenie`; „streszcz.” — `orzecznictwo.streszczenie`.

---

## 7. Architektura indeksowania

### 7.1 Wykaz indeksów

| Indeks | Silnik | Co indeksuje | Klucz dokumentu | Budowa pierwsza | Przyrost tygodniowy |
|---|---|---|---|---|---|
| identyfikatory | PostgreSQL btree | `eli`, `akt_oznaczenie.oznaczenie`, `numer_kanon`, `sygnatura_norm`, `numer_ewidencyjny`, `ecli`, `celex` | wiersz | minuty [pomiar: PROJEKT-ARCHITEKTURY-BAZY — dwa indeksy na 17,4 mln wierszy w 11,27 s] | w transakcji wydania |
| sygnatury z błędem | PostgreSQL GIN `gin_trgm_ops` | `sygnatura_norm` | wiersz | minuty [szacunek] | w transakcji wydania |
| czas | PostgreSQL GiST | `brzmienie.obowiazuje`, `wersja_aktu.obowiazuje`, `wlasciwosc_miejscowa.obowiazuje` | wiersz | minuty [szacunek] | w transakcji wydania |
| struktura aktu | PostgreSQL GiST `ltree` | `tozsamosc.przepis.sciezka` | przepis | minuty [szacunek] | w transakcji wydania |
| `lex_orzeczenia` | OpenSearch | treść orzeczeń w podziale na części, metryka jako pola filtrów | orzeczenie + część | godziny [szacunek z rozdz. 7.5] | rząd 1 000 dokumentów, minuty |
| `lex_tezy` | OpenSearch | tezy przyjęte i streszczenia; bez `fragment_uzasadnienia` | teza | minuty | przyrost Auto-Tez |
| `lex_brzmienia` | OpenSearch | brzmienia przepisów z zakresem obowiązywania i `pewnosc_tresci` | brzmienie | minuty | zmiany aktów tygodnia |
| `lex_komentarze` | OpenSearch | komentarze w podziale na części, przepis i stan prawny jako pola | komentarz + część | minuty | rzadko |
| `przepisy` | Qdrant | teksty wejściowe reguły, ładunek: `wejscie_id`, `eli`, `numer_kanon`, `galaz` | niepowtarzalny tekst wejściowy | 7,6 h dla 982 284 przepisów na 6 wątkach [pomiar własny: 03_rozroznialnosc_wektora.py] | nowe przepisy tygodnia, minuty |
| wpływ i powiązania | PostgreSQL tabele `linie.*` | PageRank, cytowania ważone, najsilniej powiązane | orzeczenie | rząd minut dla całego grafu [pomiar własny: 04_graf_cytowan.py — PageRank 1,82 s] | przeliczenie całości na wydanie |

### 7.2 Indeks leksykalny

Każdy indeks OpenSearch ma trzy pola tekstowe dla tej samej treści, bo trzy rodzaje dopasowania
służą różnym zapytaniom:

```json
{
  "settings": {
    "analysis": {
      "filter": {
        "polski_hunspell": { "type": "hunspell", "locale": "pl_PL", "dedup": true },
        "prawnicze_synonimy": { "type": "synonym_graph", "synonyms_path": "analysis/prawnicze.txt" },
        "bez_diakrytyki": { "type": "asciifolding", "preserve_original": false }
      },
      "analyzer": {
        "polski_rdzen":   { "tokenizer": "standard", "filter": ["lowercase", "polski_hunspell"] },
        "polski_zapytanie": { "tokenizer": "standard", "filter": ["lowercase", "prawnicze_synonimy", "polski_hunspell"] },
        "dokladny":       { "tokenizer": "standard", "filter": ["lowercase"] },
        "bez_ogonkow":    { "tokenizer": "standard", "filter": ["lowercase", "bez_diakrytyki"] }
      }
    }
  },
  "mappings": {
    "properties": {
      "tekst": {
        "type": "text", "analyzer": "polski_rdzen", "search_analyzer": "polski_zapytanie",
        "fields": {
          "dokladny":    { "type": "text", "analyzer": "dokladny", "index_options": "positions" },
          "bez_ogonkow": { "type": "text", "analyzer": "bez_ogonkow" }
        }
      },
      "przepisy":        { "type": "keyword" },
      "organ":           { "type": "keyword" },
      "galaz":           { "type": "keyword" },
      "data_orzeczenia": { "type": "date" },
      "rodzaj":          { "type": "keyword" },
      "rozstrzyga_sprawe": { "type": "boolean" },
      "wydanie_id":      { "type": "long" }
    }
  }
}
```

| Pole | Po co | Zapytanie typowe dla tego pola |
|---|---|---|
| `tekst` (rdzeń) | dopasowanie form odmienionych | „odpowiedzialność za szkodę wyrządzoną przez zwierzę” |
| `tekst.dokladny` | fraza w dokładnym brzmieniu, cytat z uzasadnienia | „w granicach swobodnej oceny dowodów” w cudzysłowie |
| `tekst.bez_ogonkow` | zapytanie wpisane bez polskich znaków | „zasiedzenie nieruchomosci” |
| `przepisy` | filtr i wzmocnienie po kluczu przepisu przyjętym po wektorze | `terms` po `przepis_id` |

Plik `prawnicze.txt` powstaje z tablicy oznaczeń aktów (skróty i nazwy potoczne) oraz słownika
zagadnień przepisów; nie zawiera par przeciwstawnych. Lista kontrolna par przeciwstawnych
(„dozwolony”–„niedozwolony”, „zawiniony”–„niezawiniony”, „ruchomość”–„nieruchomość”,
„umyślny”–„nieumyślny”) jest częścią testu regresji każdego wydania [pomiar: PROJEKT-ARCHITEKTURY-BAZY
— wada przedrostka „nie” w Hunspell].

**Podział treści na części.** Orzeczenie o medianie 8 904 znaków [pomiar: PROJEKT-ARCHITEKTURY-BAZY]
dzieli się na części strukturalne: nagłówek z metryką, sentencja, uzasadnienie w akapitach po
rząd 2 000 znaków. Podział służy wyłącznie trafności BM25 i wskazaniu fragmentu w odpowiedzi; nie
tworzy wektorów.

**Rozmiar podziału na fragmenty.** Treść 45,3 mld znaków to rząd 52 GB tekstu. Indeks
z pozycjami i przechowaniem źródła zajmuje rząd 35–60 GB na kopię podstawową [szacunek:
współczynnik 0,7–1,15 wobec surowego tekstu, do potwierdzenia pomiarem na próbie 100 tys.
orzeczeń w etapie pierwszym]. Zalecany rozmiar fragmentu indeksu dla obciążenia wyszukiwawczego to
10–30 GB [źródło zewnętrzne: AWS — Amazon OpenSearch Service 101: how many shards](https://aws.amazon.com/blogs/big-data/amazon-opensearch-service-101-how-many-shards-do-i-need/),
stąd `lex_orzeczenia` z trzema fragmentami podstawowymi i jedną repliką.

### 7.3 Indeks wektorowy przepisów

```json
{
  "collection": "przepisy_w3",
  "alias": "przepisy",
  "vectors": { "size": 1024, "distance": "Cosine", "on_disk": false },
  "hnsw_config": { "m": 16, "ef_construct": 100 },
  "payload_schema": {
    "wejscie_id": "integer",
    "eli": "keyword",
    "numer_kanon": "keyword",
    "galaz": "keyword",
    "w_mocy": "bool"
  }
}
```

| Własność | Wartość | Pochodzenie |
|---|---|---|
| punkt | jeden niepowtarzalny tekst wejściowy reguły | rozdz. 6.9 |
| punktów powołanych w orzecznictwie | 45 987 | [pomiar własny: 01_koszyki_przepisow.py] |
| punktów wszystkich przepisów z wyciągu | do 982 284, po scaleniu identycznych tekstów mniej | [dane z dysku: METRYKA.json]; 122 identyczne teksty na 5 740 artykułów [pomiar własny: 03_rozroznialnosc_wektora.py] |
| miejsce | rząd 5,7 GB dla 982 tys. punktów | [pomiar: PROJEKT-ARCHITEKTURY-BAZY — 5,8 GB na 1 mln punktów] |
| wektor zapytania | 60,5 ms na 6 wątkach | [pomiar własny: 03_rozroznialnosc_wektora.py] |
| wyszukanie | 2,0 ms dla 1 mln punktów | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| model | BGE-M3, wektor gęsty; wektor rzadki BGE-M3 z tego samego tekstu wejściowego nie jest używany | pomiar z rozdz. 3.3 — tekst wejściowy nie niesie słów zapytania opisowego |

Przejście od punktu do dokumentów:

```sql
SELECT op.orzeczenie_id, op.pewnosc, op.zrodlo
  FROM wyszukiwanie.przepis_wejscie pw
  JOIN orzecznictwo.orzeczenie_przepis op ON op.przepis_id = pw.przepis_id
 WHERE pw.wejscie_id = ANY(:wejscia_z_qdrant)
   AND op.pewnosc >= :prog_pewnosci_powiazania;
```

Dla przepisu powołanego w 249 613 orzeczeniach (art. 145 PPSA) zapytanie to zwraca ćwierć miliona
wierszy. Dlatego rozwinięcie do dokumentów nie jest listą wyników, lecz **filtrem** nałożonym na
zapytanie leksykalne (`terms` po `przepisy` w OpenSearch), a kolejność ustala ranking z rozdz. 8.6.

### 7.4 Indeksy czasowe, grafowe i fasetowe

| Pytanie użytkownika | Indeks | Operacja |
|---|---|---|
| jak brzmiał przepis w dniu X | GiST na `brzmienie.obowiazuje` | `obowiazuje @> DATE :x` |
| które przepisy zmieniła nowelizacja Y | btree na `zmiana.akt_zmieniajacy_id` | złączenie z `brzmienie` |
| który sąd miał właściwość miejscową dla gminy G w dniu X | GiST na `wlasciwosc_miejscowa` | `teryt_gminy = :g AND obowiazuje @> :x` |
| które orzeczenia cytują orzeczenie O i jak często | btree na `cytowanie.cel_id` | agregacja `wystapien` |
| najsilniej powiązane z O | PK `linie.powiazanie` | odczyt 20 wierszy posortowanych po `wynik` |
| orzeczenia gałęzi i organu w latach | pola `keyword` i `date` w OpenSearch | agregacje fasetowe |

### 7.5 Budżet miejsca

| Składnik | Miejsce | Pochodzenie |
|---|---:|---|
| PostgreSQL: treść orzeczeń | 24 GB | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| PostgreSQL: powiązania 17,4 mln z indeksami | 1,3 GB | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| PostgreSQL: brzmienia, wersje, zmiany, tezy, komentarze, instytucje, linie, metryka | rząd 10 GB | [szacunek: 982 284 brzmienia bieżące 1,8 GB z projektu wcześniejszego, tezy 1,07 mln × 600 znaków ≈ 0,7 GB, historia brzmień do 5 GB] |
| PostgreSQL: przyrost Portalu (96 384 nowych) i CELLAR (52 168) | rząd 8 GB | [szacunek: 17 GB Portalu i 3,5–4,6 GB CELLAR, dane z dysku: ZRODLA-*, po kompresji 1,9 raza] |
| **PostgreSQL razem, baza `lex`** | **rząd 45 GB** | [szacunek] |
| baza `lex_roboczy` z surowcem jednego cyklu | rząd 5 GB | [szacunek] |
| OpenSearch: cztery indeksy, kopia podstawowa + replika | rząd 80–130 GB | [szacunek z rozdz. 7.2] |
| Qdrant | rząd 6 GB | [pomiar: PROJEKT-ARCHITEKTURY-BAZY — 5,8 GB/1 mln punktów] |
| magazyn plików źródłowych | 64 GB + przyrost | [dane z dysku: DRZEWO-PROJEKTU] |
| kopie: 3 pokolenia PostgreSQL + dziennik zapisu 14 dni | rząd 160 GB | [szacunek: 3 × 45 GB + dziennik] |
| **Razem** | **rząd 320–370 GB** | [szacunek] |

Zapas na `/danaco`: 665 GB wolnego [dane z dysku: zlecenie, pkt 8].

---

## 8. Architektura wyszukiwania semantycznego

### 8.1 Potok zapytania

Diagram sekwencji pokazuje przebieg zapytania opisowego w trybie pełnym.

```
Prawnik     Usługa zapytań        Agent (API Claude)   OpenSearch     Qdrant     PostgreSQL
  │               │                      │                 │             │            │
  │ zapytanie     │                      │                 │             │            │
  ├──────────────►│ pseudonimizacja      │                 │             │            │
  │               │ rozbiór adresowy ────┼─────────────────┼─────────────┼───────────►│ trafienie?
  │               │ tryb lokalny ────────┼────────────────►│ BM25        │            │
  │ wynik wstępny │◄─────────────────────┼─────────────────┤             │            │
  │◄──────────────┤                      │                 │             │            │
  │               │ analiza intencji     │                 │             │            │
  │               ├─────────────────────►│ Sonnet 5        │             │            │
  │               │ hipotezy przepisów,  │                 │             │            │
  │               │ data stanu, terminy  │                 │             │            │
  │               │◄─────────────────────┤                 │             │            │
  │               │ BM25 w brzmieniach ──┼────────────────►│             │            │
  │               │ szablon reguły → wektor ───────────────┼────────────►│ kandydaci  │
  │               │ weryfikacja numeru i aktu, brzmienie na datę ─────────┼───────────►│
  │               │ weryfikacja przepisów│                 │             │            │
  │               ├─────────────────────►│ Haiku 4.5       │             │            │
  │               │◄─────────────────────┤ przyjęte        │             │            │
  │               │ BM25 z filtrem przepisów, tezy, treść ►│             │            │
  │               │ ranking bez modelu (cechy z PostgreSQL) ──────────────┼───────────►│
  │               │ klasyfikacja 50 kandydatów           │             │            │
  │               ├─────────────────────►│ Haiku 4.5 ×5    │             │            │
  │               │◄─────────────────────┤ oceny 0–3       │             │            │
  │               │ weryfikacja cytatów i identyfikatorów ────────────────┼───────────►│
  │               │ odpowiedź            │                 │             │            │
  │               ├─────────────────────►│ Sonnet 5        │             │            │
  │ lista końcowa │◄─────────────────────┤                 │             │            │
  │◄──────────────┤ + streszczenie z cytatami              │             │            │
```

Legenda: „×5” — pięć równoległych wywołań po dziesięciu kandydatów; „trafienie?” — zapytanie
adresowe kończy potok na rozbiorze i nie wywołuje agenta.

### 8.2 Przed wektorem

| Krok | Wejście | Wyjście | Bez modelu | Uzasadnienie pomiarem |
|---|---|---|---|---|
| pseudonimizacja | zapytanie | zapytanie z zastąpionymi danymi osobowymi, mapa odwrotna w pamięci usługi | tak | rozdz. 8.8 |
| rozbiór adresowy | zapytanie | identyfikatory: przepis ze skrótem, sygnatura, adres publikatora, ELI, ISAP, ECLI, CELEX, numer ewidencyjny | tak | rozbiór regułowy odwołań do przepisów: 100 % na trzech postaciach zapisu [pomiar własny: 07_wektor_jako_rozstrzygacz_przepisu.py] |
| analiza intencji | zapytanie | typ (adres, przepis w czasie, problem prawny, stan faktyczny, linia, instytucja), data stanu faktycznego, gałąź, hipotezy przepisów jako pary (ELI, numer), terminy kluczowe, negacje i wykluczenia | nie — Sonnet 5 | wektor nie wskazuje artykułu po znaczeniu (0,6 %) [pomiar własny: 03_rozroznialnosc_wektora.py] |
| wyszukiwanie w brzmieniach | terminy kluczowe | przepisy, których treść odpowiada zapytaniu, także niewymienione przez agenta | tak — BM25 | 81,9 % trafień w pierwszej dziesiątce [pomiar własny: 03_rozroznialnosc_wektora.py] |
| zapis hipotez w szablonie reguły | pary (ELI, numer) z agenta i z BM25 | teksty „art. N \| ELI \| tytuł” | tak | rozdz. 3.8 — wektor zapytania powstaje z tekstu w szablonie reguły |

Instrukcja analizy intencji wymusza wyjście w schemacie ścisłym (`strict: true`), bez swobodnego
tekstu:

```json
{
  "typ_zapytania": "problem_prawny",
  "data_stanu_faktycznego": "2019-03-14",
  "galezie": ["cywilne"],
  "hipotezy_przepisow": [
    { "eli": "DU/1964/93", "numer": "415", "uzasadnienie": "odpowiedzialność deliktowa na zasadzie winy" },
    { "eli": "DU/1964/93", "numer": "431", "uzasadnienie": "szkoda wyrządzona przez zwierzę" }
  ],
  "terminy": ["szkoda wyrządzona przez zwierzę", "chowający zwierzę", "posługujący się zwierzęciem"],
  "wykluczenia": [],
  "rodzaje_dokumentow": ["orzeczenie", "komentarz"]
}
```

### 8.3 Wektor jako rozstrzygnięcie przepisu

Wektor zgodny z regułą wchodzi do potoku w jednej roli: zamienia tekst w szablonie reguły na
kandydatów przepisu istniejącego w bazie. Każdy kandydat przechodzi weryfikację deterministyczną:

```
kandydat z Qdrant (wejscie_id)
      │
      ├─ numer_kanon kandydata == numer z hipotezy?  ── nie ──► odrzucony
      │                                    tak
      ├─ eli kandydata == eli hipotezy
      │  albo akt kandydata w tablicy oznaczeń hipotezy? ── nie ──► odrzucony
      │                                    tak
      ├─ brzmienie obowiązuje w dacie stanu faktycznego? ── nie ──► przyjęty z oznaczeniem
      │                                    tak                     „przepis nie obowiązywał”
      ▼
 przepis przyjęty do weryfikacji treścią (Haiku 4.5)
```

Po co wektor, skoro rozbiór regułowy trafia w 100 %: rozbiór zna wyłącznie postaci z tablicy
oznaczeń. Hipotezy agenta i zapis użytkownika zawierają postaci spoza niej („ustawa vatowska”,
„k.p.a.” pisane ze spacjami, akt po tytule bez numeru publikatora). Dla takich postaci wektor daje
kandydata docelowego w pierwszej piątce w 88,4–98,6 % przypadków [pomiar własny:
07_wektor_jako_rozstrzygacz_przepisu.py], a weryfikacja odrzuca kandydatów błędnych.

**Weryfikacja przepisów treścią.** Haiku 4.5 dostaje zapytanie i brzmienia przyjętych przepisów
na datę stanu faktycznego i dla każdego zwraca: `reguluje`, `pokrewny`, `nie_dotyczy`. Przepisy
`nie_dotyczy` wypadają przed rozwinięciem do dokumentów, co ogranicza koszyk dokumentów (rozdz.
3.2) do przepisów rzeczywiście związanych z zapytaniem.

### 8.4 Po wektorze — rozwinięcie i ranking

| Krok | Działanie | Rozmiar |
|---|---|---|
| rozwinięcie przez powiązania | `przepis_id` przyjętych przepisów jako filtr `terms` w OpenSearch | przepis ma od 1 do 249 613 orzeczeń [pomiar własny: 01_koszyki_przepisow.py] |
| wyszukiwanie leksykalne z filtrem | BM25 w `lex_tezy` i `lex_orzeczenia` z filtrem przepisów; drugie zapytanie bez filtru dla dokumentów bez przepisu (20,9 %) | pierwsze 200 z każdego |
| cechy rankingu | odczyt z PostgreSQL po identyfikatorach kandydatów | 400 kandydatów, jedno zapytanie |
| ranking bez modelu językowego | model z rozdz. 8.6 | 50 kandydatów do klasyfikacji |
| klasyfikacja i odrzucanie | Haiku 4.5, ocena 0–3 z krótkim uzasadnieniem i cytatem z tezy albo treści | odrzucone oceny 0–1 |
| weryfikacja cytatów | każdy cytat odnaleziony dosłownie w treści; każdy identyfikator istnieje w `tozsamosc` | cytat nieodnaleziony = pozycja odrzucona |
| odpowiedź | Sonnet 5: lista do 7 pozycji i streszczenie z cytatami; brak pozycji z oceną ≥ 2 = odpowiedź „brak wyniku spełniającego próg” | — |

### 8.5 Agent AI — role, narzędzia, granice

Agent jest przepływem pracy sterowanym kodem usługi, a nie swobodną pętlą narzędzi: kolejność
kroków jest stała, model decyduje o treści kroku, nie o jego kolejności. Wyjątek to tryb
pogłębienia na żądanie prawnika, w którym Sonnet 5 dostaje narzędzia i budżet.

| Narzędzie agenta w trybie pogłębienia | Działanie | Ograniczenie |
|---|---|---|
| `szukaj_leksykalnie` | zapytanie do OpenSearch z filtrami | 10 wywołań na zadanie |
| `rozstrzygnij_przepis` | szablon reguły → Qdrant → weryfikacja | 20 wywołań |
| `brzmienie_na_dzien` | brzmienie przepisu w dacie, ze stopniem pewności | bez limitu |
| `cytujace` / `cytowane` | odczyt grafu cytowań | 10 wywołań |
| `linia_orzecznicza` | linie przepisu i członkostwo orzeczenia | 5 wywołań |
| `wlasciwosc` | sąd mający właściwość dla gminy i rodzaju sprawy w dacie | 5 wywołań |

| Granica | Postać wiążąca |
|---|---|
| budżet zadania pogłębienia | `task_budget` 64 000 tokenów [źródło zewnętrzne: umiejętność `claude-api` — Task Budgets] |
| źródło twierdzeń | wyłącznie wyniki narzędzi z bieżącego zadania; odpowiedź bez identyfikatora z `tozsamosc` jest odrzucana przez weryfikację cytatów |
| horyzont kompletności | odpowiedź o orzecznictwie organu zamrożonego (NSA i WSA) podaje datę horyzontu z `wspolne.zrodlo` [dane z dysku: DECYZJE-OPERATORA] |
| odmowa modelu | obsługa `stop_reason = "refusal"` i przejście na model zapasowy [źródło zewnętrzne: umiejętność `claude-api`] |

### 8.6 Ranking trafności

Ranking ma dwa stopnie: model bez udziału modelu językowego nad cechami (milisekundy) i klasyfikację
modelem językowym czołówki (sekundy).

| Cecha | Źródło | Uzasadnienie |
|---|---|---|
| BM25 tezy | `lex_tezy` | teza streszcza rozstrzygnięcie problemu prawnego |
| BM25 treści, najlepsza część | `lex_orzeczenia` | dokumenty bez tezy: 29,9 % orzeczeń ma tezę [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| rzadkość wspólnego przepisu | `log(N / orzeczeń_przepisu)` dla przepisów przyjętych | przepis powołany 3 razy wyróżnia bardziej niż powołany 249 613 razy [pomiar własny: 01_koszyki_przepisow.py] |
| liczba przepisów przyjętych obecnych w dokumencie | `orzeczenie_przepis` | dokument dotyka całego problemu, nie jednego wątku |
| pewność powiązania | `orzeczenie_przepis.pewnosc`, `zrodlo` | powiązania `portalms_xlexlink` nadane przez sąd; `tekst` z progiem |
| PageRank w podgrafie przepisu | `linie.wplyw` | PageRank różni się od liczby cytowań (Spearman 0,663) [pomiar własny: 04_graf_cytowan.py]; miary sieciowe przewidują ocenę ekspertów lepiej niż liczba cytowań [źródło zewnętrzne: Fowler, Jeon — The Authority of Supreme Court Precedent](https://www.sciencedirect.com/science/article/abs/pii/S0378873307000378) |
| ranga organu i rodzaju | uchwała składu siedmiu sędziów SN > uchwała SN > wyrok SN > SA > SO > SR | hierarchia zlecenia: znaczenie, nie chronologia |
| rola w linii | `linie.czlonek.rola` | orzeczenie wiodące linii przed utrwalającym |
| zgodność brzmienia w czasie | brzmienie przepisu w dacie orzeczenia = brzmienie w dacie stanu faktycznego | wykładnia uchylonego brzmienia oznaczana; decyzja Operatora: orzeczenie nie traci ważności, więc cecha obniża pozycję, nie usuwa |
| dopasowanie gałęzi | `wspolne.klasyfikacja` | zapytanie cywilne nie wyciąga sprawy administracyjnej o tym samym przepisie KPA |

Model rankingowy: regresja logistyczna na parach (zapytanie, dokument) z części rozwojowej zbioru
kontrolnego, cechy znormalizowane; wagi w `wspolne.konfiguracja`, nie w kodzie. Wektor zgodny
z regułą **nie jest cechą rankingu** zapytań opisowych: złączenie z nim obniżyło trafność BM25
z 81,9 % do 63,4 % [pomiar własny: 03_rozroznialnosc_wektora.py]. Wynik wektora wpływa na ranking
wyłącznie przez to, które przepisy zostały przyjęte.

Wybór regresji logistycznej zamiast modelu drzew wzmacnianych wynika z liczebności: część
rozwojowa zbioru kontrolnego to rząd 360 zapytań i 9 tys. ocenionych par (rozdz. 11.3), a model
z dziesięcioma cechami ma na nich stabilne wagi. Model drzew wzmacnianych wchodzi po zebraniu
ocen z użycia produkcyjnego **[DO DECYZJI OPERATORA]** — wymaga zgody na zapis kliknięć i ocen
prawników.

### 8.7 Budżet czasu i kosztu zapytania

| Krok | Czas | Koszt na zapytanie | Pochodzenie |
|---|---:|---:|---|
| rozbiór adresowy | < 1 ms | 0 | [pomiar: PROJEKT-ARCHITEKTURY-BAZY — wyszukanie sygnatury 0,066 ms] |
| wynik trybu lokalnego (BM25 + ranking bez modelu) | rząd 150–300 ms | 0 | [szacunek: BM25 w OpenSearch rząd dziesiątek ms, cechy z PostgreSQL rząd 10 ms, bez wektora] |
| analiza intencji, Sonnet 5, 2 500 tokenów instrukcji z bufora + 500 zapytania, 800 wyjścia | rząd 1,5–3 s | 0,0095 USD | [szacunek: ceny z rozdz. 5.5, liczby tokenów założone] |
| wektory hipotez, do 8 tekstów | rząd 60–120 ms | 0 | [pomiar własny: 03_rozroznialnosc_wektora.py — 60,5 ms na tekst przy 6 wątkach; wsad 8 tekstów szacowany] |
| weryfikacja przepisów, Haiku 4.5, 4 200 wejścia, 400 wyjścia | rząd 1 s | 0,0062 USD | [szacunek] |
| klasyfikacja 50 kandydatów, Haiku 4.5, 5 wywołań po 4 000 wejścia i 600 wyjścia | rząd 1–2 s równolegle | 0,031 USD | [szacunek] |
| odpowiedź, Sonnet 5, 6 300 wejścia, 900 wyjścia | rząd 3–6 s strumieniowo | 0,020 USD | [szacunek] |
| **razem tryb pełny** | **rząd 5–12 s** | **rząd 0,07 USD** | [szacunek] |
| 1 000 zapytań dziennie w trybie pełnym | — | rząd 2 000 USD miesięcznie | [szacunek] |
| przetwarzanie wyłącznie w USA (`inference_geo`) | — | × 1,1 | [źródło zewnętrzne: Anthropic — Pricing](https://platform.claude.com/docs/en/about-claude/pricing) |

Liczby tokenów są założeniem, bo nowy tokenizer modeli Claude 4.7 i nowszych daje około 30 % więcej
tokenów niż poprzedni [źródło zewnętrzne: Anthropic — Pricing](https://platform.claude.com/docs/en/about-claude/pricing),
a gęstości tokenów polszczyzny prawniczej zespół nie mierzył na tokenizerze Claude. Pomiar
kosztu na 200 zapytaniach zbioru kontrolnego jest warunkiem etapu drugiego (rozdz. 16).

### 8.8 Poufność zapytań

Zapytanie prawnika może zawierać dane klienta. Materiał bazy jest publiczny; poufne jest wyłącznie
zapytanie i kontekst sprawy.

| Zabezpieczenie | Postać | Czego nie załatwia |
|---|---|---|
| pseudonimizacja przed wysłaniem | wyrażenia regularne dla PESEL, NIP, REGON, numeru księgi wieczystej, numeru dowodu, rachunku bankowego, adresu e-mail i telefonu; słownik imion i nazwisk z rejestru PESEL [źródło zewnętrzne: dane.gov.pl — imiona](https://dane.gov.pl/pl/dataset/1667,lista-imion-wystepujacych-w-rejestrze-pesel-osoby-zyjace), [nazwiska](https://dane.gov.pl/pl/dataset/1681,nazwiska-osob-zyjacych-wystepujace-w-rejestrze-pesel); zamiana na znaczniki `[OSOBA_1]`, mapa odwrotna w pamięci usługi, nie w dzienniku | nazw firm i opisów faktów identyfikujących bez danych formalnych |
| umowa o przetwarzaniu i retencja | umowa powierzenia przetwarzania z dostawcą; zerowa retencja danych jako warunek umowy **[DO DECYZJI OPERATORA]** — dostępność dla Sonnet 5, Haiku 4.5 i Opus 5 wymaga potwierdzenia u dostawcy; Fable 5.1 wyłączony, bo wymaga 30-dniowej retencji [źródło zewnętrzne: umiejętność `claude-api`, dokumentacja modeli, stan 2026-06-24] | wymogu przetwarzania na terenie EOG |
| przetwarzanie na terenie EOG | Claude przez Google Cloud Vertex AI z punktem wieloregionalnym UE (dopłata 10 % wobec punktu globalnego) [źródło zewnętrzne: Anthropic — Pricing, Cloud platform pricing](https://platform.claude.com/docs/en/about-claude/pricing) | dostępności wszystkich funkcji API na Vertex (tryb wsadowy niedostępny) |
| tryb lokalny | cały potok bez wywołań zewnętrznych | precyzji klasyfikacji modelem językowym |
| dziennik zapytań | zapisywany po pseudonimizacji; retencja 90 dni **[DO DECYZJI OPERATORA]** | — |

Wybór między API bezpośrednim a Vertex AI w UE jest **[DO DECYZJI OPERATORA]**: pierwszy daje
pełny zestaw funkcji i niższą cenę, drugi — przetwarzanie w UE.

---

## 9. Proces aktualizacji danych

### 9.1 Cykl tygodniowy

Zlecenie wyznacza pięć kroków: pobranie raz w tygodniu, import do repozytorium roboczego,
walidację automatyczną i ręczną, weryfikację powiązań i publikację po pozytywnej weryfikacji.
Projekt przyjmuje model **ELT z wydaniem**: surowiec wchodzi do repozytorium roboczego bez
przekształceń, przekształcenia i walidacja wykonują się w bazie `lex_roboczy`, a do produkcji
przechodzi jedna różnica tygodniowa jako wydanie o numerze, które da się wycofać.

Diagram pokazuje rozkład kroków w tygodniu i warunek przejścia między nimi.

```
 dzień        krok                          warunek przejścia do kroku następnego
┌──────────┐ ┌───────────────────────────┐
│ pon 01:00│ │ POBRANIE ze źródeł        │ ─► skrót pliku zapisany, horyzont źródła odnowiony
└──────────┘ └─────────────┬─────────────┘
┌──────────┐ ┌─────────────▼─────────────┐
│ wt       │ │ IMPORT I ROZBIÓR do rob_* │ ─► tożsamość i klucz naturalny ustalone
└──────────┘ └─────────────┬─────────────┘
┌──────────┐ ┌─────────────▼─────────────┐
│ śr       │ │ WALIDACJA AUTOMATYCZNA    │ ─► reguła blokująca bez naruszeń; inaczej stop
└──────────┘ └─────────────┬─────────────┘
┌──────────┐ ┌─────────────▼─────────────┐
│ czw      │ │ WALIDACJA RĘCZNA          │ ─► próba z rozdz. 9.4 przyjęta, kolejka blokująca
│          │ │ I WERYFIKACJA POWIĄZAŃ    │    pusta
└──────────┘ └─────────────┬─────────────┘
┌──────────┐ ┌─────────────▼─────────────┐
│ pt 02:00 │ │ PUBLIKACJA WYDANIA        │ ─► test regresji ≥ progu
└──────────┘ └─────────────┬─────────────┘
┌──────────┐ ┌─────────────▼─────────────┐
│ pt–pon   │ │ OBSERWACJA PO PUBLIKACJI  │ ─► spadek miary = wycofanie wydania
└──────────┘ └───────────────────────────┘
```

Legenda: „rob_*” — schematy repozytorium roboczego z rozdz. 6.1; test regresji wykonuje się
na zbiorze kontrolnym z rozdz. 11.3.

Skala tygodniowa wynika z tempa źródeł i jest mała wobec korpusu:

| Źródło | Przyrost tygodniowy | Podstawa |
|---|---:|---|
| API ELI — Dziennik Ustaw | rząd 33 pozycji | 1 202 pozycje rocznika 2026 w dziewięć miesięcy [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY] |
| Portal Orzeczeń MS (SA, SO, SR) | rząd 360 orzeczeń | 18 671 orzeczeń w roku 2024 [dane z dysku: ZRODLA-ORZECZNICTWO-POLSKIE] |
| sn.pl | rząd 370 orzeczeń | około 1 600 miesięcznie [dane z dysku: ZRODLA-ORZECZNICTWO-POLSKIE] |
| CELLAR (TSUE) | rząd 50–150 dokumentów | [szacunek] z 52 168 dokumentów polskojęzycznych wszystkich roczników |
| IPO (TK) | kilka pozycji | 25–176 pozycji rocznie po 2015 r. [dane z dysku: raporty-kontroli/naprawa-orz-wyzsze.md] |
| **Razem** | **rząd 800–1 000 dokumentów** | [szacunek] suma wierszy powyżej |

Wniosek liczbowy: tydzień to rząd 0,03 % korpusu orzeczeń. Cały cykl techniczny mieści się
w godzinach pracy procesora; tydzień jest potrzebny na walidację ręczną, nie na obliczenia.

### 9.2 Pobranie i repozytorium robocze

Każdy pobrany plik trafia do magazynu plików źródłowych pod ścieżką wyznaczoną skrótem treści
i nigdy nie jest nadpisywany [dane z dysku: DRZEWO-PROJEKTU — materiał źródłowy jest
niezmienny]. Wiersz repozytorium roboczego wskazuje plik skrótem, nie ścieżką.

```sql
CREATE TABLE rob_portal.pobranie (
  pobranie_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  wydanie_id     bigint NOT NULL,
  zrodlo_id      text   NOT NULL,
  adres          text   NOT NULL,
  pobrano        timestamptz NOT NULL,
  kod_http       int    NOT NULL,
  bajtow         bigint NOT NULL,
  skrot_pliku    bytea  NOT NULL,
  wynik          text   NOT NULL CHECK (wynik IN ('tresc','brak_tresci_404','odmowa_ukryta','zaslepka','blad')),
  surowy         jsonb,
  UNIQUE (zrodlo_id, adres, skrot_pliku)
);
```

Pułapki źródeł, które pobieracz obsługuje jawnie, a nie przez ponowienie w ciemno:

| Źródło | Pułapka | Obsługa w pobieraczu |
|---|---|---|
| API ELI | HTTP 200 z wyzwaniem JavaScript poniżej 10 kB; `text.html` zwraca 200 i zero bajtów; `limit` obcina do 5 000 [dane z dysku: ZRODLA-AKTY-ELI-SEJM] | klasyfikacja `odmowa_ukryta` i `zaslepka` po rozmiarze i sygnaturze treści; zapasowy host `eli.gov.pl`; stronicowanie po `offset` z kontrolą liczebności |
| Portal Orzeczeń MS | przesunięcie globalne spowalnia do 46,8 s; 1–5 % pozycji bez treści [dane z dysku: ZRODLA-ORZECZNICTWO-POLSKIE] | okna miesięczne; `brak_tresci_404` jako stan, nie błąd; ponowienie po tygodniu |
| sn.pl | Imperva, limit kubełkowy z trwałą karą, odmowa w HTTP 200 z `success: true` [dane z dysku: PRZEKAZANIE-SESJI] | jeden proces, odstęp między żądaniami, detektor pustej odpowiedzi, zatrzymanie przy pierwszej odmowie |
| CELLAR | treść ostatnich miesięcy zostaje w tyle za metryką [dane z dysku: ZRODLA-ORZECZNICTWO-EUROPEJSKIE-I-TEZY] | pozycja bez treści wraca do kolejki na cztery kolejne cykle |
| CBOSA, standardyprawa | brak dopuszczonej drogi, kanał wygaszany | brak pobierania; `wspolne.zrodlo.stan = 'zamrozone'`, horyzont kompletności wpisany jawnie |

### 9.3 Walidacja automatyczna — reguły

Reguły pochodzą z wad wykrytych w raportach kontroli pięciu gałęzi materiału. Każda reguła ma
nazwę, zapytanie, próg i skutek. Reguła **blokująca** zatrzymuje publikację, dopóki pozycje nie
zostaną rozstrzygnięte; reguła **kierująca** wpisuje pozycję do kolejki przeglądu i publikacji
nie zatrzymuje, a pozycja wchodzi do wydania z oznaczeniem.

| Reguła | Warunek wykrycia | Wada źródłowa | Skutek |
|---|---|---|---|
| nakladanie_brzmien | wstawienie odrzucone przez `EXCLUDE` | 12 593 rekordy „wysokiej pewności” z okresem nachodzącym [dane z dysku: kontrola-akty-wersje.md] | blokująca |
| koniec_przed_poczatkiem | `upper(obowiazuje) < lower(obowiazuje)` w danych wejściowych | 1 943 rekordy [dane z dysku: kontrola-akty-wersje.md] | blokująca; wartość nie jest zaciskana |
| sklejony_indeks_gorny | dwa różne teksty pod tą samą parą `(akt, numer_kanon)` w jednej wersji | 1 072 jednostki, 8 408 wierszy produktu [dane z dysku: kontrola-akty-wersje.md] | blokująca dla przepisu |
| obwieszczenie_zamiast_aktu | ELI z nazwy pliku wskazuje obwieszczenie albo akt o innym tytule niż treść PDF | 46 rekordów pod DU/1992/85, 538 rekordów pod ELI obwieszczeń [dane z dysku: kontrola-akty-wersje.md] | blokująca |
| odroczone_stosowanie | odnośnik zawiera zwrot o stosowaniu od późniejszej daty, a `data_stosowania` jest pusta | 101 rekordów [dane z dysku: kontrola-akty-wersje.md] | kierująca |
| przywrocenie_wyrokiem_tk | odnośnik zawiera „utraciło moc … na podstawie wyroku TK” przy uchyleniu | przypadek DU/1982/210 [dane z dysku: kontrola-akty-wersje.md] | kierująca |
| tekst_bez_liter | udział liter alfabetu polskiego w tekście poniżej 20 % niezależnie od liczby wyrazów | 93 akty z plikiem bez liter uznanym za najlepszy tekst [dane z dysku: kontrola-akty-tresc.md] | blokująca dla pliku |
| zla_diakrytyka | znaki zastępcze czcionki `Univers-PL` | 2 239 aktów w `eli-sejm-pdf` [dane z dysku: naprawa-akty-tresc.md] | naprawa tablicą odtwarzania + kierująca |
| data_sprzeczna_z_sygnatura | rocznik sygnatury późniejszy niż data orzeczenia | 3 350 dat oznaczonych `pewna` sprzecznych z sygnaturą [dane z dysku: kontrola-orz-powszechne.md] | kierująca; odebranie `pewna` |
| data_z_pisma_cytowanego | data z nagłówka różna od kolumny, partia `archiwum-danaco` | 35,3 % dat partii sprzecznych z treścią [dane z dysku: METRYKA-orzeczenia-wykaz.json] | rozstrzygnięcie czterema głosami: nagłówek, Portal, kolumna, rocznik sygnatury |
| przypiecie_do_innej_sygnatury | dopasowanie po rdzeniu sygnatury bez numeru wydziału | 959 rekordów przypiętych do pozycji o innej sygnaturze [dane z dysku: kontrola-orz-powszechne.md] | blokująca dla dopasowania |
| duplikat_miedzy_kanalami | ta sama sygnatura, sąd i data w dwóch kanałach; treść różna nagłówkiem | 239–877 tys. duplikatów WSA i NSA [dane z dysku: naprawa-orz-wyzsze.md] | `duplikat_do` + kierująca przy niepewności |
| teza_pusta_albo_rozstrzygniecie | treść tezy z listy „brak”, „nietezowane”, „bez tezy” albo krótsza niż 40 znaków | 3 592 i 13 385 pozycji Portalu [dane z dysku: kontrola-pismiennictwo.md] | teza nie wchodzi do indeksu tez; pozycja do Auto-Tez |
| teza_zduplikowana | powtórzony `teza_id` | 1 193 pozycje [dane z dysku: kontrola-pismiennictwo.md] | scalenie |
| kod_repertorium_kolizja | kod rozpoznany po sprowadzeniu do małych liter koliduje z innym kodem | 245 orzeczeń `Zs` przypisanych do gałęzi karnej [dane z dysku: kontrola-pismiennictwo.md] | kierująca |
| pozycja_nieorzecznicza | zarządzenie, wyciąg z protokołu, pismo urzędowe | 6 021 czynności nierozstrzygających i 132 pisma [dane z dysku: naprawa-orz-wyzsze.md] | `rozstrzyga_sprawe = false`, poza indeksem orzeczeń |
| cicha_pustka | wiersz bez wartości i bez kolumny powodu | 243 odnośniki i 3 rekordy bez powodu [dane z dysku: kontrola-akty-wersje.md] | blokująca — wymuszana ograniczeniami `CHECK` z rozdz. 6 |
| odchylenie_liczebnosci | liczba pozycji tygodnia poza przedziałem ±3 odchyleń od średniej 12 tygodni dla źródła | luka okna `2020-03` bez pliku [dane z dysku: naprawa-orz-powszechne.md] | blokująca dla źródła |
| dlugosc_wejscia_wektora | tekst wejściowy wektora dłuższy niż 150 znaków albo tytuł dłuższy niż 100 | reguła z pkt 6 zlecenia | blokująca, wymuszona `CHECK` |

Każdy przebieg walidacji zapisuje wynik w tabeli:

```sql
CREATE TABLE walidacja.wynik (
  wydanie_id  bigint NOT NULL,
  regula      text   NOT NULL,
  sprawdzono  bigint NOT NULL,
  naruszen    bigint NOT NULL,
  prog        numeric,
  blokuje     boolean NOT NULL,
  czas_ms     int    NOT NULL,
  PRIMARY KEY (wydanie_id, regula)
);
```

### 9.4 Walidacja ręczna — plan próbkowania

Walidacja ręczna nie ogląda wszystkiego. Ogląda trzy strumienie o jawnie policzonej liczebności:

| Strumień | Co przegląda człowiek | Liczebność tygodniowa | Kryterium przyjęcia |
|---|---|---:|---|
| kolejka reguł kierujących | pozycje oznaczone przez reguły z rozdz. 9.3 | wszystkie | każda pozycja rozstrzygnięta albo świadomie przeniesiona na wydanie następne |
| próba losowa nowych dokumentów | metryka (sygnatura, data, sąd, rodzaj), powiązania z przepisami, teza | 80 dokumentów [szacunek: próba dla partii 501–1 200 sztuk wg ISO 2859-1, poziom kontroli II] | co najwyżej 2 dokumenty z wadą istotną |
| próba zmian w aktach | brzmienie przed i po, data wejścia, data stosowania, akt zmieniający | wszystkie zmiany kodeksów i ustaw powołanych ponad 10 000 razy; pozostałe próba 20 | zero rozbieżności z tekstem aktu zmieniającego |

Liczebność 80 dla partii 501–1 200 sztuk odpowiada kodowi literowemu J normy
[ISO 2859-1](https://www.iso.org/standard/1141.html) przy poziomie kontroli II, a kryterium
„co najwyżej 2” — poziomowi AQL 1,0 [szacunek: odczyt tablic 1 i 2-A normy z opracowań
wtórnych; przed wdrożeniem wymaga potwierdzenia w egzemplarzu normy]. Przy tygodniu większym
niż 1 200 dokumentów próba rośnie do 125 sztuk i kryterium do 3.

### 9.5 Weryfikacja powiązań

Powiązania są oddzielnym krokiem, bo mają oddzielny rachunek błędów. Kontrola sprawdza pięć
własności:

| Własność | Sprawdzenie | Próg przejścia |
|---|---|---|
| powiązanie wskazuje istniejący przepis | klucz obcy do `tozsamosc.przepis` | 100 % — wymuszone |
| przepis w brzmieniu z daty orzeczenia istnieje | `EXISTS brzmienie WHERE obowiazuje @> data_orzeczenia` | pozycje bez brzmienia do kolejki z powodem |
| oznaczenie aktu rozstrzygnięte do ELI | tablica `akty.akt_oznaczenie` | 17 058 836 z 17 413 384 powiązań przez skrót z tabeli aktów [pomiar własny: 02_tytuly_i_tozsamosc_aktow.py]; 69 667 bez oznaczenia aktu i 1 153 nierozpoznane do kolejki |
| cytowanie rozstrzygnięte do orzeczenia | `cel_id IS NOT NULL` | udział rozstrzygniętych nie spada tydzień do tygodnia o więcej niż 1 punkt procentowy |
| nowe orzeczenie ma co najmniej jeden przepis albo jawny powód braku | złączenie z `orzeczenie_przepis` | udział bez przepisu w tygodniu nie wyższy niż udział w korpusie dla tego organu (rozdz. 3.5) |

### 9.6 Wersjonowanie aktów w cyklu aktualizacji

Brzmień „na dzień” nie ma w żadnym polskim źródle urzędowym [dane z dysku: ZRODLA-AKTY-ELI-SEJM].
Cykl tygodniowy odtwarza je nakładaniem nowelizacji i sprawdza trafieniem w kotwicę.

Maszyna stanów brzmienia pokazuje, jak brzmienie zmienia stopień pewności.

```
                   ┌──────────────────────────────┐
 plik U z ELI ────►│ tekst_ujednolicony_sejm      │─────────────┐
                   └──────────────────────────────┘             │
                   ┌──────────────────────────────┐             │ nowelizacja
 plik T ──────────►│ tekst_jednolity_ogloszony    │─────────────┤ wchodzi w życie
                   └──────────────────────────────┘             ▼
                   ┌──────────────────────────────┐    ┌───────────────────────────┐
 H/O bez zmian ───►│ tekst_ogloszony_bez_zmian    │───►│ rekonstrukcja_bez_kotwicy │
                   └──────────────────────────────┘    └────────────┬──────────────┘
                                                                    │ ogłoszono tekst jednolity
                                                      zgodny        │ z roku B
                              ┌─────────────────────────────────────┴───────┐
                              ▼                                             ▼ niezgodny
                   ┌──────────────────────────────┐          ┌──────────────────────────┐
                   │ rekonstrukcja_zgodna_z_kotwica│          │ kolejka przeglądu:        │
                   └──────────────────────────────┘          │ różnica wyrazowa + akt   │
                                                              │ zmieniający; brzmienie   │
                                                              │ pozostaje bez kotwicy    │
                                                              └──────────────────────────┘
```

Legenda: nazwy w ramkach to wartości typu `akty.pewnosc_tresci` z rozdz. 6.3.

Zasady, które cykl stosuje bez wyjątku:

- zmiana nigdy nie nadpisuje brzmienia; zamyka zakres dotychczasowego i otwiera nowy w jednej
  transakcji, a ograniczenie `EXCLUDE` odrzuca każdy inny przebieg;
- data wejścia w życie i data stosowania są osobnymi polami; brzmienie obowiązuje od daty
  wejścia, a odpowiedź na pytanie o stan faktyczny bierze pod uwagę datę stosowania;
- utrata mocy wyrokiem TK zamyka brzmienie ze stanem `utracil_moc_wyrokiem_tk`, a przywrócenie
  przepisu otwiera nowe brzmienie z pewnością nie wyższą niż `rekonstrukcja_bez_kotwicy`;
- 1 793 akty z tekstem ogłoszonym mimo nowelizacji [dane z dysku: METRYKA-akty-wykaz.json —
  wcześniejszy pomiar] dostają brzmienie bieżące ze stopniem `rekonstrukcja_bez_kotwicy`
  dopiero po zbudowaniu parsera nowelizacji; do tego czasu odpowiedź pokazuje tekst ogłoszony
  z ostrzeżeniem, że akt był zmieniany.

### 9.7 Publikacja i wycofanie

Publikacja przenosi różnicę z `lex_roboczy` do `lex` w jednej transakcji i dopiero po jej
zatwierdzeniu przebudowuje silniki pochodne. Kolejność jest wiążąca, bo OpenSearch i Qdrant
nie mają transakcji wspólnej z PostgreSQL.

Diagram sekwencji pokazuje publikację wydania.

```
Potok          lex_roboczy       lex (PostgreSQL)     OpenSearch        Qdrant
  │                 │                  │                  │                 │
  │ zwalidowane     │                  │                  │                 │
  ├────────────────►│                  │                  │                 │
  │                 │ różnica +        │                  │                 │
  │                 │ obrazy przed     │                  │                 │
  │                 ├─────────────────►│ BEGIN … COMMIT   │                 │
  │                 │                  │ opublikowane     │                 │
  │ indeksy w cieniu│                  │                  │                 │
  ├─────────────────┼──────────────────┼─────────────────►│ indeks wN+1     │
  ├─────────────────┼──────────────────┼──────────────────┼────────────────►│ kolekcja wN+1
  │ test regresji, usługa w trybie cienia                 │                 │
  │◄────────────────┼──────────────────┼──────────────────┤                 │
  │ przełączenie aliasów (atomowe)     │                  │                 │
  ├─────────────────┼──────────────────┼─────────────────►│ alias lex_*     │
  ├─────────────────┼──────────────────┼──────────────────┼────────────────►│ alias przepisy
  │                 │                  │                  │                 │
```

Legenda: „cień” — indeks zbudowany obok produkcyjnego i niewidoczny dla użytkowników do chwili
przełączenia aliasu; aliasy w OpenSearch i Qdrant przełączają się atomowo
([źródło zewnętrzne: OpenSearch — Index aliases](https://docs.opensearch.org/latest/im-plugin/index-alias/);
[źródło zewnętrzne: Qdrant — Collections, aliases](https://qdrant.tech/documentation/manage-data/collections/)).

Maszyna stanów wydania:

```
                      walidacja zakończona,
                      kolejka blokująca pusta
 budowane ──────────────────────────────────────► zwalidowane
    │                                                  │
    │ reguła blokująca                                 │ COMMIT różnicy
    │ nierozstrzygnięta                                │ + test regresji ≥ progu
    ▼ w terminie                                       ▼
 odrzucone                                        opublikowane
                                                       │
                                                       │ spadek miary po publikacji
                                                       │ albo zgłoszenie błędu
                                                       ▼
                                                    wycofane
```

Wycofanie ma trzy stopnie, od najtańszego:

| Stopień | Kiedy | Jak | Czas |
|---|---|---|---|
| przełączenie aliasów wstecz | błąd w indeksie, dane w PostgreSQL poprawne | alias wraca do `wN`; poprzedni indeks trzymany do publikacji `wN+2` | sekundy [szacunek] |
| wycofanie różnicy | błąd w danych wydania | odtworzenie z `wspolne.zmiana_wydania.obraz_przed` w jednej transakcji, stan `wycofane`, przebudowa indeksów z poprzedniego aliasu | minuty — tydzień to rząd 1 000 dokumentów [szacunek] |
| odtworzenie do punktu w czasie | uszkodzenie klastra | kopia podstawowa + archiwum dziennika zapisu | rząd 15–20 min dla 39 GB [pomiar: PROJEKT-ARCHITEKTURY-BAZY — rachunek z odczytu 3,8 GB/s] |

Test regresji po publikacji jest warunkiem utrzymania wydania, nie tylko jego przyjęcia. Miary
i progi: trafność adresowa z rozdz. 11.2 nie niższa niż 99,9 %; precyzja listy wyników na
części rozwojowej zbioru kontrolnego nie niższa o więcej niż 0,5 punktu procentowego od wydania
poprzedniego; czas odpowiedzi p95 trybu bez agenta nie dłuższy niż 300 ms.

### 9.8 Auto-Tezy w cyklu i zaległość

Operator przewiduje generowanie tez na wynajmowanym vGPU [dane z dysku: zlecenie, pkt 8].
Projekt rozdziela dwa zadania o różnej skali.

| Zadanie | Liczebność | Model i miejsce | Rachunek |
|---|---:|---|---|
| tezy Portalu do ponownego wytworzenia: „brak”/„nietezowane” i krótsze niż 40 znaków | 3 592 + 13 385 = 16 977 | model otwarty na vGPU | 1,5–3,0 godziny jednej karty klasy H100, 3–9 USD [szacunek z rozdz. 13.3] |
| orzeczenia z priorytetu Operatora (SN, TK, SA, SO, SR, TSUE) | rząd 500 tys. | model otwarty na vGPU | 44–88 godzin karty, 90–250 USD [szacunek z rozdz. 13.3] |
| pozostały korpus (NSA, WSA, powszechne bez szczebla) | rząd 2,2 mln | model otwarty na vGPU, po ocenie pilotażu | 195–390 godzin karty, 390–1 130 USD [szacunek z rozdz. 13.3] |
| przyrost tygodniowy | rząd 800 | wsad cotygodniowy na vGPU albo Claude Haiku 4.5 w trybie wsadowym | przy Haiku 4.5: rząd 3 USD na tydzień [szacunek: 800 orzeczeń × 5 555 tokenów wejścia i 300 wyjścia, ceny wsadowe z rozdz. 13.3] |

Przebieg każdej Auto-Tezy jest ten sam: generacja, bramka kierująca do przeglądu, zapis z modelem
i wersją instrukcji w `orzecznictwo.teza`. Bramka nie odrzuca [dane z dysku: DECYZJE-OPERATORA —
bramka pokrycia cytatem zdjęta]; kieruje do przeglądu tezę, która spełnia jeden z czterech
warunków: brak powołanego przepisu obecnego w powiązaniach orzeczenia, obecność imion stron,
długość poza przedziałem 60–800 znaków, zdanie rozstrzygające zamiast reguły („oddala
powództwo”). Pilotaż na 1 000 orzeczeniach z podwójną oceną prawników poprzedza każde
uruchomienie powyżej 20 000 pozycji; kryterium przejścia to co najwyżej 2 % tez ocenionych jako
sprzeczne z treścią orzeczenia [szacunek: próg do potwierdzenia przez Operatora].

### 9.9 Klasyfikacja tematyczna i streszczenia eksperckie

Zlecenie wymaga automatycznej klasyfikacji tematycznej orzeczeń. Klasyfikacja ma dwa poziomy
słownika gałęzi i dziedzin [dane z dysku: PROPOZYCJA-SLOWNIK-GALEZI-PRAWA] i cztery drogi,
stosowane w kolejności pewności. Droga niższa wchodzi wyłącznie tam, gdzie wyższa nie rozstrzyga.

| Droga | Poziom | Pokrycie | Pewność | Skutek w `wspolne.klasyfikacja` |
|---|---|---:|---|---|
| kod repertorium z sygnatury | gałąź | 98 % orzeczeń [dane z dysku: USTALENIA-KLASYFIKACJA-ORZECZEN] | wysoka | gałąź wiodąca bez przeglądu; kolizje kodów (245 orzeczeń `Zs` [dane z dysku: kontrola-pismiennictwo.md]) wyłączone regułą `kod_repertorium_kolizja` |
| wydział i jego właściwość rzeczowa | gałąź | sądy powszechne; 257 z 2 191 wydziałów bez rodzaju spraw [dane z dysku: kontrola-pismiennictwo.md] | wysoka | gałąź wiodąca albo potwierdzenie drogi pierwszej |
| powołane przepisy (akt i jego gałąź) | gałąź poboczna i dziedzina | 79,1 % orzeczeń unikalnych z przepisem [pomiar własny: 01_koszyki_przepisow.py] | średnia | ustawa podatkowa w sprawie WSA podnosi gałąź finansową do wiodącej [dane z dysku: naprawa-pismiennictwo.md]; przegląd wyrywkowy 1 na 100 |
| model językowy (Haiku 4.5, tryb wsadowy) na tezie albo początku uzasadnienia | dziedzina | pozostałe | zależna od oceny pilotażu | wynik z pewnością „niska” trafia do kolejki przeglądu |

Progi pewności przejęte z propozycji gałęzi naprawczej — wysoka: automat bez przeglądu, średnia:
automat z przeglądem wyrywkowym 1 na 100, niska: zawsze człowiek [dane z dysku:
raporty-kontroli/naprawa-pismiennictwo.md] — są **[DO DECYZJI OPERATORA]**, bo rejestr decyzji
wymienia próg pewności przypisania automatycznego jako otwarty.

Streszczenie eksperckie powstaje poza cyklem tygodniowym: redaktor zapisuje je w panelu przeglądu
do `orzecznictwo.streszczenie` z rodzajem `eksperckie` i autorem. W wynikach streszczenie
eksperckie ma pierwszeństwo przed tezą automatyczną, a indeks `lex_tezy` przyjmuje je z polem
rodzaju, żeby ranking mógł je wzmocnić. Priorytet redakcji wynika z grafu: orzeczenia wiodące linii
i orzeczenia cytowane ponad 100 razy — 7 525 pozycji [pomiar własny: 04_graf_cytowan.py].

---

## 10. Model budowy linii orzeczniczych

### 10.1 Graf i jego pomiar

Zlecenie wymaga linii budowanych automatycznie z liczby cytowań, częstotliwości cytowania
sygnatur, kierunku powiązań i siły wpływu, w hierarchii wynikającej ze znaczenia, nie
z chronologii. Materiał do tego istnieje i został zmierzony.

| Własność grafu cytowań | Wartość | Pochodzenie |
|---|---:|---|
| krawędzi w wyciągu | 6 400 764 | [pomiar własny: 04_graf_cytowan.py] |
| krawędzi z celem rozstrzygniętym do orzeczenia w bazie | 4 928 528 (77,0 %) | [pomiar własny: 04_graf_cytowan.py] |
| krawędzi bez celu; różnych sygnatur bez celu | 1 472 236; 373 897 | [pomiar własny: 04_graf_cytowan.py] |
| węzłów; orzeczeń cytowanych; cytujących | 1 633 818; 534 453; 1 463 264 | [pomiar własny: 04_graf_cytowan.py] |
| cytowań na orzeczenie cytowane: mediana, p90, p99, maksimum | 2 · 14 · 131 · 10 217 | [pomiar własny: 04_graf_cytowan.py] |
| orzeczeń cytowanych ponad 10 / 100 / 1 000 razy | 66 393 / 7 525 / 228 | [pomiar własny: 04_graf_cytowan.py] |
| składowych słabo spójnych; udział największej | 57 460; 90,6 % | [pomiar własny: 04_graf_cytowan.py] |
| czas PageRank całego grafu, 100 iteracji | 1,82 s | [pomiar własny: 04_graf_cytowan.py] |
| korelacja rang PageRank z liczbą cytowań (Spearman) | 0,663 | [pomiar własny: 04_graf_cytowan.py] |
| cytowań wskazujących orzeczenie późniejsze niż cytujące | 92 872 (1,88 %) | [pomiar własny: 08_kierunek_czasu_cytowan.py] |
| cytowań orzeczenia z tą samą datą | 101 625 (2,06 %) | [pomiar własny: 08_kierunek_czasu_cytowan.py] |
| linie zastane; z co najmniej jednym orzeczeniem | 1 115; 997 | [dane z dysku: raporty-kontroli/kontrola-pismiennictwo.md] |

Dwa ustalenia z pomiaru wchodzą do modelu wprost:

- **Liczba cytowań nie wystarcza jako miara wpływu.** Korelacja rang 0,663 oznacza, że PageRank
  przestawia kolejność istotnie; w pierwszej piątce PageRank stoi orzeczenie cytowane 119 razy
  przed orzeczeniem cytowanym 10 217 razy. Literatura potwierdza przewagę miar sieciowych nad
  liczbą cytowań w ocenie znaczenia precedensów [źródło zewnętrzne: Fowler, Johnson, Spriggs,
  Jeon, Wahlbeck — Network Analysis and the Law](https://www.cambridge.org/core/journals/political-analysis/article/abs/network-analysis-and-the-law-measuring-the-legal-importance-of-precedents-at-the-us-supreme-court/D9B2F13BE2594E1527780AAFDD6BF164).
- **Graf ma błędy rozstrzygnięcia celu.** 1,88 % krawędzi cytuje orzeczenie z przyszłości.
  W tej samej pierwszej piątce PageRank stoją dwa orzeczenia cytowane 2 i 3 razy — objaw pętli
  między duplikatami albo błędnego celu. Budowa linii poprzedza więc czyszczenie grafu (rozdz. 10.3).

Linie zastane nie są liniami w rozumieniu zlecenia: próbka pokazuje, że to opracowania
redakcyjne z tytułami komentarzy („Kodeks postępowania administracyjnego. Komentarz
aktualizowany”) [dane z dysku: zrodla/wyciag/pismiennictwo/linie.0001.jsonl.zst]. Projekt
używa ich jako zbioru odniesienia do oceny linii automatycznych, nie jako linii.

### 10.2 Charakter cytowania

Kierunek powiązania to nie tylko strzałka od cytującego do cytowanego, ale także stosunek:
orzeczenie cytuje, żeby się zgodzić, polemizować albo odróżnić stan faktyczny. Charakter ustala
Haiku 4.5 w trybie wsadowym z okna ±300 znaków wokół sygnatury w treści cytującego.

| Charakter | Znaczenie | Wpływ na linię |
|---|---|---|
| `aprobujacy` | cytujący przyjmuje pogląd cytowanego | wzmacnia wpływ cytowanego |
| `polemiczny` | cytujący odrzuca pogląd | krawędź do linii odmiennej |
| `odrozniajacy` | cytujący wskazuje inny stan faktyczny | nie wzmacnia, nie osłabia |
| `neutralny` | powołanie bez oceny (wyliczenie, historia sprawy) | waga 0,3 |
| `nieustalony` | okno nie rozstrzyga | waga 0,5 |

Koszt klasyfikacji wszystkich 4 928 528 krawędzi: rząd 1 050 USD w trybie wsadowym Haiku 4.5
[szacunek: 350 tokenów wejścia i 15 wyjścia na krawędź; ceny z rozdz. 5.5]. Pierwsza budowa
ogranicza się do krawędzi wskazujących orzeczenia cytowane ponad 10 razy — 66 393 cele
[pomiar własny: 04_graf_cytowan.py] — co obniża koszt proporcjonalnie do liczby tych krawędzi;
reszta wchodzi w cyklach tygodniowych.

### 10.3 Wyznaczanie linii

Diagram pokazuje przebieg wsadowy budowy linii w każdym wydaniu.

```
 orzecznictwo.cytowanie            orzecznictwo.orzeczenie_przepis
          │                                    │
          ▼                                    │
┌─────────────────────────────┐                │
│ CZYSZCZENIE GRAFU           │                │
│ scalenie duplikatów         │                │
│ (duplikat_do)               │                │
│ usunięcie krawędzi do       │                │
│ orzeczeń późniejszych       │                │
│ krawędź z tą samą datą:     │                │
│ waga 0,5                    │                │
└─────────────┬───────────────┘                │
              ▼                                ▼
┌───────────────────────────────────────────────────────────────┐
│ PODGRAF PRZEPISU: orzeczenia powołujące przepis P i krawędzie │
│ cytowań między nimi; przepisy z ponad 20 orzeczeniami         │
└─────────────┬─────────────────────────────────────────────────┘
              ▼
┌───────────────────────────────────────────────────────────────┐
│ GRAF PODOBIEŃSTWA W PODGRAFIE                                 │
│ waga(a,b) = cytowanie bezpośrednie × charakter                │
│           + współcytowanie (orzeczenia cytujące a i b)        │
│           + sprzężenie (orzeczenia cytowane przez a i b)      │
└─────────────┬─────────────────────────────────────────────────┘
              ▼
┌───────────────────────────────────────────────────────────────┐
│ SKUPISKA: algorytm Leiden, rozdzielczość strojona na liniach  │
│ zastanych; skupisko ≥ 3 orzeczeń = kandydat linii             │
└─────────────┬─────────────────────────────────────────────────┘
              ▼
┌───────────────────────────────────────────────────────────────┐
│ ZAGADNIENIE: Sonnet 5 czyta tezy pięciu orzeczeń o najwyższym │
│ wpływie i nadaje etykietę ze słownika zagadnień przepisu      │
│ (słownik z nagłówków komentarzy i brzmienia przepisu)         │
│ skupiska z tą samą etykietą i krawędziami aprobującymi = jedna│
│ linia; skupisko połączone krawędziami polemicznymi = linia    │
│ odmienna tego samego zagadnienia                              │
└─────────────┬─────────────────────────────────────────────────┘
              ▼
       linie.linia · linie.czlonek · linie.powiazanie
```

Legenda: algorytm Leiden gwarantuje spójność wyznaczonych skupisk [źródło zewnętrzne: Traag,
Waltman, van Eck — From Louvain to Leiden](https://www.nature.com/articles/s41598-019-41695-z);
biblioteka nie jest zainstalowana na serwerze i wymaga zgody Operatora.

Zgodność z regułą wektorowania: linia powstaje z grafu, powiązań z przepisami i etykiet tekstowych
nadanych modelem językowym. Żaden krok nie liczy wektorów tez ani treści.

### 10.4 Hierarchia wewnątrz linii

Wynik wpływu orzeczenia `o` w linii `L`:

```
wplyw(o, L) = PPR_L(o) × ranga_organu(o)
            × (1 + ln(1 + aprob_L(o)))
            × (1 − 0,5 × polem_L(o) / (1 + cyt_L(o)))

PPR_L(o)        PageRank spersonalizowany w podgrafie linii, start równomierny po członkach
ranga_organu(o) uchwała składu 7 sędziów SN 1,6 · uchwała SN 1,4 · SN, TK, TSUE 1,3 · NSA 1,2
                SA 1,1 · SO i WSA 1,0 · SR 0,9   [DO DECYZJI OPERATORA — wartości wyjściowe]
aprob_L(o)      liczba cytowań aprobujących z wnętrza linii
polem_L(o)      liczba cytowań polemicznych z wnętrza linii
cyt_L(o)        liczba wszystkich cytowań z wnętrza linii
```

| Rola | Warunek |
|---|---|
| `wiodace` | trzy orzeczenia o najwyższym `wplyw`; co najmniej jedno z nich jest pierwszym w linii cytowanym aprobująco przez inne orzeczenie linii |
| `utrwalajace` | pozostali członkowie z przewagą krawędzi aprobujących |
| `odmienne` | członkowie połączeni z orzeczeniami wiodącymi krawędzią polemiczną |
| `odrozniajace` | członkowie z przewagą krawędzi odróżniających |

Kolejność na liście linii to kolejność malejącego `wplyw`, a nie daty. Data jest widoczna i służy
jako filtr.

### 10.5 Widok orzeczenia

Po wybraniu orzeczenia użytkownik widzi trzy listy, każdą z tabel liczonych w wydaniu:

| Lista | Zawartość | Porządek | Źródło |
|---|---|---|---|
| cytujące | orzeczenia cytujące wybrane, liczba wystąpień, charakter cytowania | `wplyw` cytującego malejąco | `orzecznictwo.cytowanie` + `linie.wplyw` |
| cytowane | orzeczenia cytowane przez wybrane | jw. | jw. |
| najsilniej powiązane | 20 orzeczeń z najwyższym wynikiem powiązania i rozbiciem na składowe | `wynik` malejąco | `linie.powiazanie` |

Wynik powiązania:

```
wynik(a, b) = 0,35 × cytowanie(a,b)                -- 1, gdy a cytuje b lub b cytuje a; × charakter
            + 0,25 × współcytowanie(a,b) / max     -- orzeczenia cytujące oba
            + 0,15 × sprzężenie(a,b) / max         -- orzeczenia cytowane przez oba
            + 0,15 × Σ ln(N / n_p) po wspólnych przepisach p / max
            + 0,10 × [a i b w tej samej linii]
```

Wagi są wartościami wyjściowymi do strojenia na 7 009 powiązaniach linia–orzeczenie trafionych
w materiale zastanym [dane z dysku: raporty-kontroli/naprawa-pismiennictwo.md]; zapisuje się je
w `wspolne.konfiguracja`. Składnik przepisów używa rzadkości przepisu, bo 88,0 % par
przepis–orzeczenie leży w przepisach powołanych ponad 1 000 razy [pomiar własny:
01_koszyki_przepisow.py] — wspólny art. 145 PPSA nie świadczy o powiązaniu.

### 10.6 Stabilność linii między wydaniami

| Sytuacja | Reguła | Skutek w `linie.linia` |
|---|---|---|
| skupisko nowego wydania ma podobieństwo Jaccarda ≥ 0,5 do linii poprzedniej | ta sama linia | `linia_id` zachowane, `ostatnie_wydanie` przesunięte |
| dwie linie poprzednie mają ≥ 0,5 wspólnych członków z jednym skupiskiem | scalenie | starsza `stan = 'scalona'`, `scalona_do` wskazuje nowszą |
| linia poprzednia nie ma skupiska o podobieństwie ≥ 0,3 | wygaszenie | `stan = 'wygaszona'`; adres trwały linii odsyła do linii najbliższej |
| skupisko bez linii poprzedniej o podobieństwie ≥ 0,3 | nowa linia | `stan = 'kandydat'` do przeglądu, po przeglądzie `opublikowana` |

Kontrola jakości linii: próba 100 linii na wydanie kwartalne ocenianych przez prawnika (spójność
zagadnienia, poprawność roli wiodącej) oraz pokrycie linii zastanych — udział orzeczeń linii
zastanej obecnych w jednej linii automatycznej tego samego przepisu.

---

## 11. Próg trafności 99 %

### 11.1 Definicja

Zlecenie wymaga, by trafność przekraczała 99 %, i nakazuje zdefiniować metrykę, poziom, głębokość,
zbiór testowy i oceniającego. Definicja wiążąca w tym projekcie:

> **Próg 99 % jest spełniony, gdy precyzja listy wyników zwróconych przez agenta — odsetek pozycji
> ocenionych przez prawników jako istotne (ocena 2 albo 3 w skali 0–3) wśród wszystkich pozycji
> zwróconych na zapytania opisowe części testowej zbioru kontrolnego — ma dolną granicę 95 %
> przedziału ufności Wilsona nie niższą niż 0,99, przy jednoczesnym spełnieniu progów miar
> towarzyszących z rozdz. 11.2.**

| Element definicji | Rozstrzygnięcie |
|---|---|
| metryka | precyzja mikro: Σ pozycji istotnych / Σ pozycji zwróconych |
| poziom | lista końcowa agenta (orzeczenia, przepisy w brzmieniu, komentarze, linie); osobno raportowana dla każdego rodzaju dokumentu |
| głębokość | cała lista końcowa, najwyżej 7 pozycji; bez obcinania do k |
| zbiór testowy | część testowa zbioru kontrolnego, 840 zapytań warstw opisowych, przeciwstawnej i odniesień (rozdz. 11.3) |
| kto ocenia | dwóch prawników niezależnie, trzeci rozstrzyga rozbieżność; model językowy nie ocenia do progu |
| przedział | Wilson 95 %, bo rozkład normalny zawodzi przy proporcji bliskiej 1 |

Dlaczego precyzja, a nie recall: założenie strategiczne brzmi „jak najmniejsza liczba wyników
przy maksymalnej trafności” [dane z dysku: zlecenie, pkt 2]. Recall@10 na poziomie 99 % nie jest
osiągalny na tym korpusie: punkt odniesienia systemu zastanego to 0,528–0,613 [dane z dysku:
zlecenie, pkt 2], najlepsza drużyna konkursu COLIEE 2025 w wyszukiwaniu orzeczeń uzyskała F1
0,3353 [źródło zewnętrzne: UQLegalAI@COLIEE2025 — zestawienie wyników](https://arxiv.org/html/2505.20743),
a pomiar zespołu na zadaniu łatwiejszym — wskazanie artykułu kodeksu po nagłówku — dał 81,9 %
trafień w pierwszej dziesiątce najlepszą drogą zgodną z regułą [pomiar własny:
03_rozroznialnosc_wektora.py].

### 11.2 Poziomy i miary towarzyszące

Precyzja bez ograniczeń nagradza milczenie: agent zwracający pustą listę ma precyzję
nieokreśloną, a zwracający jedną pozycję pewną — bliską 100 %. Dlatego próg jest koniunkcją.

| Poziom | Miara | Próg | Ocenia | Zbiór |
|---|---|---|---|---|
| adresowy | trafność@1 rozstrzygnięcia identyfikatora (przepis ze skrótem, sygnatura, adres publikatora, ELI, ISAP, ECLI, CELEX, numer ewidencyjny, przepis w dacie) | ≥ 99,9 % | automat — złoty wynik znany z budowy | 20 000 zapytań generowanych z bazy, 9 postaci |
| **lista wyników** | **precyzja mikro, dolna granica Wilsona** | **≥ 0,99** | **prawnicy** | **840 zapytań testowych** |
| lista wyników | pokrycie: odsetek zapytań opisowych z niepustą listą | ≥ 90 % | automat | jw. |
| lista wyników | zupełność kluczowych: odsetek dokumentów z oceną 3 w puli, obecnych w liście końcowej albo w liście rozszerzonej 20 pozycji | ≥ 80 % | prawnicy (pula) | jw. |
| lista wyników | recall@10 listy rozszerzonej wobec puli | raportowany; porównanie z 0,528–0,613 | prawnicy (pula) | jw. |
| odpowiedź agenta | identyfikatory nieistniejące w `tozsamosc` | 0 | automat | wszystkie odpowiedzi |
| odpowiedź agenta | cytaty nieodnalezione dosłownie w treści | 0 | automat | wszystkie odpowiedzi |
| odpowiedź agenta | brzmienie przepisu z innej daty niż data stanu faktycznego | 0 | automat | zapytania z datą |
| odpowiedź agenta | twierdzenia streszczenia niepoparte wskazanym dokumentem | ≤ 1 %, dolna granica Wilsona dla poparcia ≥ 0,98 | prawnicy | próba 600 twierdzeń |

Zero błędów automatycznych na poziomie odpowiedzi jest osiągalne konstrukcyjnie, bo weryfikacja
cytatów i identyfikatorów jest krokiem potoku (rozdz. 8.4), a nie oceną po fakcie. Dla porównania:
w badaniu narzędzi komercyjnych Lexis+ AI udzielał odpowiedzi z halucynacją w około 17 % zapytań,
a Westlaw AI-Assisted Research w około 33 % [źródło zewnętrzne: Magesh i in. — Hallucination-Free?](https://arxiv.org/abs/2405.20362).

### 11.3 Zbiór kontrolny

| Warstwa | Zapytań | Jak powstaje | Złoty wynik |
|---|---:|---|---|
| adresowa | 20 000 | generowana z bazy: losowy przepis, sygnatura, ELI, ECLI w 9 postaciach zapisu, także z błędami literowymi i bez diakrytyki | znany z budowy |
| opisowa — problem prawny | 360 | pisana przez prawników praktyków, 36 na każdą z 10 gałęzi słownika [dane z dysku: PROPOZYCJA-SLOWNIK-GALEZI-PRAWA] | pula ocen |
| opisowa — stan faktyczny | 270 | jw., 27 na gałąź; opis faktów bez terminów ustawowych | pula ocen |
| przepis w czasie | 120 | jw.; zapytanie z datą stanu faktycznego sprzed ostatniej nowelizacji | pula ocen + brzmienie znane |
| linia orzecznicza | 90 | jw.; „jak orzekają sądy w sprawie …” | pula ocen |
| przeciwstawna | 150 | pary przeciwstawne („czyn niedozwolony”), przepisy uchylone, przenumerowania, skróty wieloznaczne („art. 7”), organy o zamrożonym horyzoncie (NSA, WSA) | pula ocen + reguła |
| odniesienia | 210 | tezy Portalu jako zapytanie → orzeczenie; linie zastane → ich orzeczenia; komentarze → orzeczenia cytowane | znany + pula |
| **razem opisowe i przeciwstawne** | **1 200** | | |

Podział: 30 % część rozwojowa (360 zapytań) do strojenia rankingu i instrukcji; 70 % część
testowa (840 zapytań) zamrożona, niedostępna zespołowi strojącemu, odświeżana w 20 % co kwartał.
Zapytania pisze zespół prawników niezwiązany ze strojeniem.

**Pula ocen.** Dla każdego zapytania ocenie podlega suma zbiorów: lista końcowa agenta, pierwsze
20 pozycji trybu lokalnego, pierwsze 20 pozycji wariantu bez klasyfikacji modelem, wyniki
ręcznego wyszukiwania prawnika w systemie komercyjnym, z którego korzysta kancelaria. Pula
zmniejsza stronniczość złotego wyniku wobec jednego systemu.

### 11.4 Ocena i sędziowie

| Element | Postać wiążąca |
|---|---|
| skala | 0 — nieistotny · 1 — styczny (ten sam przepis, inny problem) · 2 — istotny (dotyczy problemu, nadaje się do powołania w piśmie) · 3 — kluczowy (rozstrzyga problem wprost) |
| sędziowie | dwóch prawników z uprawnieniami zawodowymi albo aplikantów ostatniego roku, specjalizacja zgodna z gałęzią zapytania |
| niezależność | ocena ślepa: sędzia nie wie, który wariant zwrócił pozycję |
| rozbieżność | różnica przez granicę istotności (0–1 wobec 2–3) rozstrzyga trzeci, starszy prawnik |
| zgodność | kappa Cohena na granicy istotności ≥ 0,70 w każdej gałęzi; poniżej — rewizja instrukcji oceny i ponowna ocena gałęzi |
| stabilność | 10 % par oceniana ponownie po 30 dniach przez tego samego sędziego |
| rola modelu | Opus 5 ocenia wstępnie część rozwojową, żeby przyspieszyć strojenie; jego oceny nie wchodzą do wyniku progu |

Nakład pracy prawników: 990 zapytań opisowych i przeciwstawnych wymagających puli × rząd 25
pozycji w puli × 2 sędziów × 1,5 min = rząd 1 240 godzin, plus rozstrzygnięcia rozbieżności rząd
15 % [szacunek: liczebność puli i czas oceny założone].

### 11.5 Rachunek liczebności

Dolna granica Wilsona zależy od liczby ocenionych pozycji. Liczebność potrzebna, by wykazać próg,
przy danej obserwowanej precyzji [pomiar własny: 05_liczebnosc_zbioru_kontrolnego.py]:

| Obserwowana precyzja | Ocenionych pozycji zwróconych potrzebnych do dolnej granicy ≥ 0,99 |
|---:|---:|
| 1,000 | 381 |
| 0,999 | 563 |
| 0,997 | 878 |
| 0,995 | 1 574 |
| 0,992 | 9 612 |

Część testowa daje rząd 840 zapytań × do 7 pozycji. Przy średnio 5 pozycjach to 4 200 ocen —
wystarczy do wykazania progu przy obserwowanej precyzji 0,995 lub wyższej. Przy obserwowanej
precyzji 0,992 próg nie zostanie wykazany, choć punktowo przekracza 99 %: 1 000 ocen z 995
trafnymi daje dolną granicę 0,9883, a 5 000 ocen z 4 975 trafnymi — 0,9926 [pomiar własny:
05_liczebnosc_zbioru_kontrolnego.py]. Raport odbiorczy podaje zawsze wartość punktową, przedział
i liczebność — nigdy samą wartość punktową.

### 11.6 Czy próg jest osiągalny

| Poziom | Ocena osiągalności | Podstawa |
|---|---|---|
| adresowy ≥ 99,9 % | **osiągalny konstrukcyjnie** | rozbiór regułowy: 100 % na 2 400 zapytaniach trzech postaci [pomiar własny: 07_wektor_jako_rozstrzygacz_przepisu.py]; zapytanie adresowe to odczyt z indeksu |
| odpowiedź agenta: 0 identyfikatorów nieistniejących, 0 cytatów nieodnalezionych | **osiągalny konstrukcyjnie** | weryfikacja deterministyczna w potoku odrzuca pozycję przed wyświetleniem |
| precyzja listy ≥ 0,99 dla zapytań o przepis i problem prawny wąski | **osiągalny warunkowo** | klasyfikacja modelem i odrzucanie ocen 0–1 podnoszą precyzję kosztem pokrycia; brak pomiaru — do wykazania w etapie trzecim |
| precyzja listy ≥ 0,99 dla zapytań opisujących stan faktyczny | **niepewny** | zespół oczekuje pierwszego pomiaru w przedziale 0,85–0,95 [szacunek: ocena ekspercka bez podstawy pomiarowej; jedyną przesłanką zmierzoną jest spadek trafności BM25 z 81,9 % dla nagłówków artykułów do 60,8 % dla sformułowań autorów komentarzy, pomiar własny: 03_rozroznialnosc_wektora.py] |
| recall@10 ≥ 0,99 | **nieosiągalny** i nie jest definicją progu | punkt odniesienia 0,528–0,613; COLIEE 2025 F1 0,3353 |

Warunki, bez których precyzja 0,99 nie jest możliwa, każdy sprawdzalny:

- zgodność sędziów kappa ≥ 0,70 — przy słabszej zgodności złoty wynik sam ma błąd rzędu kilku
  procent i progu 99 % nie da się zmierzyć, niezależnie od jakości systemu;
- agent ma prawo zwrócić listę krótszą albo pustą — pokrycie ≥ 90 % jest progiem, nie 100 %;
- materiał nie wprowadza błędu do wyniku: data sprzeczna z treścią, sygnatura pierwszej instancji,
  duplikat — każda z tych wad zamienia pozycję trafną w nieistotną w ocenie prawnika; reguły
  z rozdz. 9.3 są więc warunkiem progu, nie higieną danych.

**Rozstrzygnięcie zespołu:** projekt nie deklaruje osiągnięcia progu. Deklaruje metodę jego
wykazania i warunki, w których wykazanie jest możliwe.

---

## 12. Odpowiedzi na pytania technologiczne

| Pytanie z pkt 5 zlecenia | Odpowiedź wprost | Rozwinięcie |
|---|---|---|
| Jaki silnik bazodanowy jest optymalny | PostgreSQL 18 jako magazyn podstawowy, bo tylko on wymusza konstrukcją brak nakładania brzmień (`EXCLUDE USING gist`); obok niego OpenSearch dla wyszukiwania leksykalnego i Qdrant dla wektorów przepisów — oba odtwarzalne z PostgreSQL. | rozdz. 5.1–5.3 |
| Jedna baza czy architektura wielu baz | Jeden klaster PostgreSQL z bazą produkcyjną i roboczą; bazy składowe to schematy z własnymi potokami, rolami i indeksami, połączone kluczami obcymi do rejestru tożsamości, bo klucz obcy przez granicę osobnych baz jest niemożliwy. | rozdz. 4.2, 6.1, 6.2 |
| Jak przechowywać relacje między aktami, orzeczeniami i komentarzami | W tabelach relacji wskazujących trwałą tożsamość przepisu i orzeczenia (`orzeczenie_przepis`, `komentarz_przepis`, `cytowanie`), z kolumnami źródła i pewności, a nie w dokumentach ani w grafie osobnego silnika. | rozdz. 6.3–6.5 |
| Jak realizować indeksowanie | Identyfikatory i czas w PostgreSQL (btree, GiST), treść w czterech indeksach OpenSearch z trzema analizami polszczyzny, wektory przepisów w Qdrant z punktem na niepowtarzalny tekst wejściowy; indeksy pochodne budowane obok produkcyjnych i przełączane aliasem. | rozdz. 7 |
| Jak realizować wyszukiwanie semantyczne | Znaczenie zapytania rozumie agent (Sonnet 5), który wyznacza hipotezy przepisów; wektor zgodny z regułą zamienia je na przepisy istniejące, a znaczenie treści dokumentów niesie indeks leksykalny i klasyfikacja modelem — bo sam wektor z 150 znaków trafia artykuł po znaczeniu w 0,6 % przypadków. | rozdz. 3.3, 8.2–8.4 |
| Jak realizować wyszukiwanie hybrydowe | Hybryda łączy trzy drogi w potoku, a nie w jednej fuzji rang: rozbiór adresowy zwiera obwód, wektor filtruje przepisy, BM25 porządkuje dokumenty; wektor nie wchodzi do fuzji RRF z BM25, bo obniżył trafność z 81,9 % do 63,4 %. | rozdz. 8.1, 8.6 |
| Jak realizować rankingi trafności | Dwustopniowo: regresja logistyczna nad dziesięcioma cechami (BM25 tezy i treści, rzadkość wspólnego przepisu, PageRank, ranga organu, rola w linii, zgodność brzmienia w czasie, gałąź), potem klasyfikacja 50 kandydatów modelem Haiku 4.5 z odrzuceniem ocen 0–1. | rozdz. 8.6 |
| Jak realizować wersjonowanie aktów prawnych | Tożsamość przepisu tylko do dopisywania, brzmienia jako zakresy `daterange` z ograniczeniem wykluczającym, pięciostopniowa pewność treści i odtwarzanie brzmień nakładaniem nowelizacji sprawdzane kotwicą tekstu jednolitego. | rozdz. 6.3, 9.6 |
| Jak realizować budowę linii orzeczniczych | Z grafu 4,93 mln cytowań oczyszczonego z krawędzi w przyszłość, w podgrafach przepisów, skupiskami Leiden nad cytowaniem, współcytowaniem i sprzężeniem, z charakterem cytowania i zagadnieniem nadanym modelem; hierarchia wynikiem wpływu z PageRank spersonalizowanego i rangi organu. | rozdz. 10 |
| Jak realizować aktualizacje tygodniowe | ELT do bazy roboczej, walidacja 19 regułami wyprowadzonymi z raportów kontroli, próba ręczna według ISO 2859-1, wydanie numerowane publikowane jedną transakcją i przełączeniem aliasów, wycofanie aliasem, obrazem sprzed zmiany albo odtworzeniem do punktu w czasie. | rozdz. 9 |
| Jak zapewnić skalowalność dla zbioru ponad 100 GB | Pionowe oddzielenie treści od metryki, partycje listowe treści po organie, fragmenty indeksu OpenSearch po 10–30 GB z replikami na osobnych węzłach, wektory przepisów stałe co do rzędu wielkości (do 1 mln punktów) niezależnie od liczby dokumentów. | rozdz. 7.2, 7.5, 13 |
| Jak zapewnić dalszą rozbudowę bez przebudowy całej architektury | Nowa baza składowa (akty lokalne, ETPCz) to nowy schemat, potok i indeks z kluczami do rejestru tożsamości; nowy model wektorów to nowa kolekcja pod tym samym aliasem; zmiana analizy polszczyzny to nowy indeks pod tym samym aliasem — żadna z tych zmian nie dotyka pozostałych modułów. | rozdz. 4.2, 7.3, 14 |

---

## 13. Założenia sprzętowe

### 13.1 Pilotaż na danaco-server

Serwer: 24 wątki, 62 GiB RAM, brak GPU, 665 GB wolnego na `/danaco` [dane z dysku: zlecenie, pkt 8].
Mieści komplet danych, ale nie komplet obciążeń jednocześnie.

| Odbiorca | Pamięć | Wątki | Podstawa |
|---|---:|---:|---|
| PostgreSQL `shared_buffers` | 12 GiB | — | [pomiar: PROJEKT-ARCHITEKTURY-BAZY — mieści powiązania, indeksy metryki i część gorącą] |
| OpenSearch, sterta JVM | 16 GiB | 8 | [szacunek: sterta ≤ 50 % pamięci węzła, reszta pamięci na bufor plików] |
| Qdrant | 6 GiB | 2 | [pomiar: PROJEKT-ARCHITEKTURY-BAZY — 5,8 GB/1 mln punktów] |
| usługa zapytań z BGE-M3 | 3 GiB | 8 | [pomiar własny: 03_rozroznialnosc_wektora.py — 60,5 ms na 6 wątkach] |
| bufor plików systemu | reszta, rząd 25 GiB | — | — |
| potok aktualizacji | poza godzinami pracy | 6 | ograniczenie ze zlecenia |

Ograniczenie pilotażu: rząd 5 użytkowników jednocześnie w trybie pełnym [szacunek: przy 8 wątkach
usługi zapytań i przeciążeniu wątkami zmierzonym w projekcie wcześniejszym — 1 728 ms przy 24
wątkach].

### 13.2 Produkcja docelowa

| Maszyna | Liczba | Rdzenie | RAM | Dysk | Rola | Podstawa |
|---|---:|---:|---:|---|---|---|
| baza | 1 + 1 replika strumieniowa | 16 | 128 GB | 2 × 2 TB NVMe RAID 1 | PostgreSQL `lex` i `lex_roboczy`, archiwum dziennika zapisu | baza 45 GB + robocza 5 GB + kopie 160 GB [szacunek z rozdz. 7.5]; bufor mieszczący metrykę i powiązania |
| wyszukiwanie | 3 | 16 | 64 GB | 1 TB NVMe | OpenSearch, sterta 31 GB | indeksy 80–130 GB z repliką rozłożone na 3 węzły [szacunek z rozdz. 7.5] |
| usługa zapytań | 2 | 32 | 32 GB | 200 GB | usługa zapytań, Qdrant, BGE-M3 z `OMP_NUM_THREADS = 16` | dwa procesy kodera po 16 wątków bez przeciążenia [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| kopie | 1 | 4 | 16 GB | 4 TB HDD | kopie podstawowe, archiwum dziennika, migawki indeksów | 3 pokolenia + 14 dni dziennika [szacunek] |
| vGPU wynajmowane | na czas zadania | — | — | — | Auto-Tezy, klasyfikacja charakteru cytowań | decyzja Operatora [dane z dysku: DECYZJE-OPERATORA] |

Karta graficzna w drodze zapytania nie jest potrzebna: wektor zapytania 60,5 ms na procesorze,
wyszukanie 2 ms, klasyfikacja przez API. Wektory wszystkich przepisów liczą się na procesorze
w 7,6 h jednorazowo [pomiar własny: 03_rozroznialnosc_wektora.py].

### 13.3 Rachunek Auto-Tez na vGPU

| Założenie | Wartość | Pochodzenie |
|---|---|---|
| treść orzeczenia: średnia | 14 266 znaków | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| znaki na token modelu otwartego | 3,0–3,83 | 3,83 dla tokenizera XLM-R [pomiar własny: 06_znaki_na_token.py]; 3,0 dla tokenizerów mniej sprawnych w polszczyźnie [szacunek] |
| tokenów wejścia na orzeczenie z instrukcją | rząd 4 650 | [szacunek: 3 725–4 755 treści + 400 instrukcji] |
| tokenów wyjścia (teza) | 250 | [szacunek] |
| przepustowość karty H100 dla modelu 11B w FP8 | wypełnianie kontekstu 10–20 tys. tokenów/s, generowanie zbiorcze 1,5–3 tys. tokenów/s | [szacunek: brak pomiaru; wymaga pilotażu na 1 000 orzeczeniach] |
| cena karty H100 | 1,99–2,89 USD/h | [źródło zewnętrzne: Runpod H100 pricing 2026](https://www.spheron.network/blog/runpod-h100-pricing-2026/) |
| czas na orzeczenie | 0,32–0,63 s karty | [szacunek: 4 650/20 000 + 250/3 000 oraz 4 650/10 000 + 250/1 500] |

| Zbiór | Orzeczeń | Godzin karty | Koszt karty | Claude Haiku 4.5, tryb wsadowy | Claude Sonnet 5, tryb wsadowy |
|---|---:|---:|---:|---:|---:|
| tezy Portalu do ponownego wytworzenia | 16 977 | 1,5–3,0 | 3–9 USD | rząd 60 USD | rząd 120 USD |
| priorytet Operatora | rząd 500 000 | 44–88 | 90–250 USD | rząd 1 760 USD | rząd 3 530 USD |
| cały korpus unikalny | 2 726 832 | 240–480 | 480–1 390 USD | rząd 9 600 USD | rząd 19 200 USD |

Kolumny Claude: [szacunek: 5 555 tokenów wejścia przy 3 znakach na token i 300 wyjścia; ceny
wsadowe 0,50/2,50 USD i 1/5 USD za 1 mln tokenów, źródło zewnętrzne: [Anthropic — Pricing](https://platform.claude.com/docs/en/about-claude/pricing)].
Wniosek: vGPU z modelem otwartym jest 7–20 razy tańszy od Haiku 4.5 w trybie wsadowym, pod
warunkiem, że pilotaż wykaże jakość tez nie gorszą niż kryterium z rozdz. 9.8. Do kosztu karty
dochodzi przegląd pilotażu: 1 000 orzeczeń × 2 prawników × 3 min = 100 godzin [szacunek].

---

## 14. Analiza zalet i wad

| Zaleta | Podstawa |
|---|---|
| wersjonowanie aktów i właściwości instytucji wymuszone konstrukcją bazy, nie audytem | `EXCLUDE USING gist` sprawdzone [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| reguła wektorowania zamieniona w ograniczenie bazy (`CHECK ≤ 150 znaków`, brak kolumny na inny tekst) | rozdz. 6.9 |
| indeks wektorowy mały i tani: rząd 46 tys.–1 mln punktów, liczony na procesorze | 45 987 kluczy powołanych, 35,7 tekstu/s [pomiar własny: 01_koszyki_przepisow.py, 03_rozroznialnosc_wektora.py] |
| odpowiedź natychmiastowa w trybie lokalnym i dokładna w trybie pełnym | rozdz. 4.4 |
| weryfikacja cytatów i identyfikatorów w potoku — zero identyfikatorów nieistniejących konstrukcyjnie | rozdz. 8.4 |
| moduły przebudowywane niezależnie dzięki rejestrowi tożsamości | rozdz. 6.2 |
| wydanie tygodniowe wycofywalne w trzech stopniach | rozdz. 9.7 |
| linie orzecznicze liczone w sekundach i odtwarzalne co wydanie | PageRank 1,82 s [pomiar własny: 04_graf_cytowan.py] |
| metoda wykazania progu 99 % z jawną liczebnością i przedziałem | rozdz. 11.5 |

| Wada | Skutek | Zabezpieczenie albo akceptacja |
|---|---|---|
| wektor zgodny z regułą nie niesie znaczenia treści | zrozumienie znaczenia zależy od modelu językowego i indeksu leksykalnego; utrata 9,4–11,8 punktu wobec wektora treści na zadaniu wskazania artykułu | agent przed wektorem i po nim; utrata opisana, nieusuwalna bez zmiany reguły |
| zależność trybu pełnego od zewnętrznego API modeli | koszt rzędu 0,07 USD na zapytanie; ryzyko poufności; ryzyko niedostępności | tryb lokalny, pseudonimizacja, wybór dostawcy w UE |
| trzy silniki zamiast jednego | utrzymanie OpenSearch i Qdrant obok PostgreSQL | oba odtwarzalne z `lex`; poza kopią nieodtwarzalną |
| czas odpowiedzi trybu pełnego rzędu 5–12 s | dłużej niż wyszukiwarka dosłowna | wynik lokalny wyświetlany po ułamku sekundy |
| brzmienia historyczne przepisów w większości rekonstruowane | część brzmień pokazywana ze stopniem `rekonstrukcja_bez_kotwicy` | jawny stopień pewności w odpowiedzi |
| zbiór kontrolny wymaga rzędu 1 240 godzin pracy prawników | koszt i czas etapu trzeciego | nie ma skrótu: bez ocen ludzi progu nie da się wykazać |
| NSA i WSA bez nowego zasilania | 1 961 185 orzeczeń unikalnych z horyzontem zamrożonym [pomiar własny: 01_koszyki_przepisow.py — 387 233 NSA + 1 573 952 WSA] | horyzont kompletności w każdej odpowiedzi o tych organach |

---

## 15. Ryzyka

| Ryzyko | Prawdopodobieństwo | Skutek | Zabezpieczenie | Sygnał, że zabezpieczenie zawiodło |
|---|---|---|---|---|
| **Trafność semantyczna niższa od oczekiwań, bo wektor zgodny z regułą nie niesie treści** | wysokie — zmierzone 0,6 % trafienia artykułu po znaczeniu | lista agenta zależy od jakości hipotez przepisów i BM25; precyzja listy poniżej progu | analiza intencji z hipotezami, BM25 w brzmieniach, klasyfikacja kandydatów, rozszerzenie ekstrakcji powiązań | precyzja listy na części rozwojowej < 0,95 po etapie trzecim |
| **Próg 99 % niewykazany** | wysokie dla zapytań o stan faktyczny [szacunek] | rozbieżność między założeniem strategicznym a wynikiem | definicja z przedziałem i miarami towarzyszącymi; raport per rodzaj zapytania | dolna granica Wilsona < 0,99 w dwóch kolejnych pomiarach kwartalnych |
| **Wady materiału przenoszą się do wyników** | wysokie — 35,3 % dat partii `archiwum-danaco` sprzecznych z treścią, 239–877 tys. duplikatów, 12 593 nakładki brzmień [dane z dysku: raporty kontroli] | pozycja trafna oceniona jako nieistotna; brzmienie z błędnej daty | 19 reguł walidacji, próba ręczna, blokada publikacji | naruszenia reguł blokujących w wydaniu opublikowanym > 0 |
| rekonstrukcja brzmień zawodna | średnie — 69 % plików U bez odnośnika nowelizacyjnego [dane z dysku: zlecenie, pkt 8] | błędne brzmienie historyczne | kotwica tekstu jednolitego, pięć stopni pewności | udział `rekonstrukcja_bez_kotwicy` w aktach powoływanych ponad 10 000 razy > 30 % |
| interpretacja reguły wektorowania inna niż przyjęta w rozdz. 3.8 | średnie | zakaz BM25 albo modelu językowego obniża trafność do poziomu wektora | pytania do Operatora przed etapem pierwszym | — |
| poufność zapytań w API | średnie | ujawnienie danych klienta | pseudonimizacja, umowa powierzenia, tryb lokalny, dostawca w UE | wykrycie danej osobowej w dzienniku wysłanych zapytań w kontroli miesięcznej |
| koszt API wyższy od rachunku | średnie — tokeny polszczyzny niezmierzone | koszt miesięczny > 2× szacunku | pomiar na 200 zapytaniach w etapie drugim; bufor instrukcji; effort `low` dla Haiku | koszt na zapytanie > 0,15 USD w miesiącu produkcyjnym |
| halucynacje Auto-Tez | średnie — potwierdzone w kontroli z 06.09.2026 [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY] | teza sprzeczna z orzeczeniem w indeksie tez | pilotaż z podwójną oceną, bramka kierująca do przeglądu, oznaczenie `auto_teza` | > 2 % tez sprzecznych w próbie kwartalnej |
| błędny graf cytowań | średnie — 1,88 % krawędzi w przyszłość [pomiar własny: 08_kierunek_czasu_cytowan.py] | fałszywe orzeczenia wiodące | czyszczenie grafu, scalenie duplikatów, przegląd 100 linii | orzeczenie wiodące linii z mniej niż 3 cytowaniami |
| przeciążenie wątkami usługi zapytań | średnie na pilotażu | opóźnienie ×23 [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | `OMP_NUM_THREADS` w jednostce usługi; potok poza godzinami pracy | p95 wektora zapytania > 200 ms |
| zależność od vGPU | niskie | opóźnienie Auto-Tez | Claude Haiku 4.5 w trybie wsadowym jako droga zastępcza, 7–20 razy droższa | — |
| licencje: słownik Hunspell, wtyczka Morfologik, komentarze | średnie | blokada wdrożenia komponentu | wybór analizy w etapie pierwszym z uwzględnieniem licencji; `komentarze.publikacja.licencja NOT NULL` | komponent bez rozstrzygniętej licencji w wydaniu |
| CBOSA i standardyprawa bez zasilania | pewne | NSA i WSA bez nowych orzeczeń | horyzont kompletności; wniosek do Prezesa NSA [dane z dysku: DECYZJE-OPERATORA] | — |

Trzy ryzyka wyróżnione pogrubieniem są największe: dotyczą trafności, progu i jakości materiału,
czyli trzech rzeczy, na których opiera się założenie strategiczne zlecenia.

---

## 16. Plan wdrożenia etapami

Diagram pokazuje zależności etapów; etap zaczyna się po spełnieniu warunku przejścia poprzedniego.

```
 ┌──────────────────────────────┐
 │ FUNDAMENT                    │  magazyn, tożsamość, akty, orzecznictwo
 └──────────────┬───────────────┘
 ┌──────────────▼───────────────┐
 │ WYSZUKIWANIE LOKALNE         │  BM25, wektory przepisów, rozbiór adresowy
 └──────────────┬───────────────┘
 ┌──────────────▼───────────────┐    ┌──────────────────────────────────────┐
 │ AGENT I ZBIÓR KONTROLNY      │◄───┤ zbiór kontrolny powstaje równolegle   │
 └──────────────┬───────────────┘    │ od etapu fundamentu                   │
 ┌──────────────▼───────────────┐    └──────────────────────────────────────┘
 │ LINIE I AUTO-TEZY            │  graf, pilotaż vGPU
 └──────────────┬───────────────┘
 ┌──────────────▼───────────────┐
 │ AKTUALIZACJA TYGODNIOWA      │  pełny cykl, wycofanie ćwiczone
 └──────────────┬───────────────┘
 ┌──────────────▼───────────────┐
 │ PRODUKCJA I PRÓG 99 %        │  pomiar kwartalny
 └──────────────────────────────┘
```

| Etap | Zakres | Czas | Warunek przejścia sprawdzalny |
|---|---|---|---|
| fundament | zgoda na instalację PostgreSQL 18; schematy z rozdz. 6; wczytanie tożsamości (155 039 aktów, 982 284 przepisy, 2 726 832 orzeczenia); brzmienia bieżące; powiązania; instytucje; rozstrzygnięcie słownika gałęzi | 4–6 tygodni [szacunek] | zero naruszeń reguł blokujących w wydaniu zerowym; co najmniej 17 342 548 powiązań z oznaczeniem aktu rozstrzygniętym do ELI, pozostałe 70 836 w kolejce z powodem [pomiar własny: 02_tytuly_i_tozsamosc_aktow.py]; kopia odtworzona kontrolnie |
| wyszukiwanie lokalne | OpenSearch z trzema wariantami analizy polszczyzny; wybór analizy na parach przeciwstawnych; kolekcja `przepisy` w Qdrant; rozbiór adresowy; ranking bez modelu | 3–4 tygodnie [szacunek] | trafność adresowa ≥ 99,9 % na 20 000 zapytań; zero trafień par przeciwstawnych; p95 trybu lokalnego ≤ 300 ms |
| agent i zbiór kontrolny | potok z rozdz. 8.1; pseudonimizacja; umowa z dostawcą; 1 200 zapytań i pula ocen; pomiar kosztu na 200 zapytaniach | 8–10 tygodni [szacunek; zbiór kontrolny zaczyna się w etapie fundamentu] | kappa ≥ 0,70 w każdej gałęzi; precyzja listy na części rozwojowej zmierzona; koszt na zapytanie zmierzony |
| linie i Auto-Tezy | czyszczenie grafu; klasyfikacja charakteru cytowań dla 66 393 celów; linie; pilotaż Auto-Tez na 1 000 orzeczeniach; tezy Portalu 16 977 | 4–6 tygodni [szacunek] | pilotaż ≤ 2 % tez sprzecznych; przegląd 100 linii bez linii o wiodącym z < 3 cytowaniami |
| aktualizacja tygodniowa | pobieracze pięciu źródeł; 19 reguł; panel przeglądu; publikacja aliasami; wycofanie ćwiczone | 4 tygodnie [szacunek] | trzy kolejne wydania opublikowane; jedno wycofanie ćwiczebne wykonane w czasie z rozdz. 9.7 |
| produkcja i próg | pomiar części testowej; raport progu z przedziałem; Auto-Tezy priorytetu Operatora | ciągły, pomiar kwartalny | raport odbiorczy z rozdz. 18 |

Łączny czas do pierwszego pomiaru progu: rząd 23–30 tygodni [szacunek: suma etapów z pracą
równoległą nad zbiorem kontrolnym].

---

## 17. Rozstrzygnięcia do decyzji Operatora

| Pytanie | Blokuje etap | Propozycja zespołu |
|---|---|---|
| **[DO DECYZJI OPERATORA]** Czy indeks odwrócony BM25 nad treścią jest dopuszczalny w świetle reguły wektorowania? | wyszukiwanie lokalne | tak — nie jest wektorem; bez niego trafność zapytań opisowych spada do poziomu 0,6 % |
| **[DO DECYZJI OPERATORA]** Czy model językowy i model krzyżowy oceniające parę zapytanie–dokument są dopuszczalne? | agent | tak — nie tworzą wektorów przechowywanych w indeksie |
| **[DO DECYZJI OPERATORA]** Czy „rozwinięcie tytułu” to pełny tytuł obcięty do 100 znaków, czy postać skrócona według reguły z rozdz. 3.4? | fundament | postać skrócona — pełny tytuł traci przedmiot w 91,2 % ustaw i rozporządzeń w mocy |
| **[DO DECYZJI OPERATORA]** Czy powiązanie z aktem bez numeru artykułu (131 359) dostaje wektor „art. —”? | wyszukiwanie lokalne | tak |
| **[DO DECYZJI OPERATORA]** Czy akt UE z numerem CELEX jest „aktem prawnym” reguły? | wyszukiwanie lokalne | tak — bez tego 86,6 % orzeczeń TSUE nie ma wektora |
| **[DO DECYZJI OPERATORA]** Zgoda na instalację PostgreSQL 18, OpenSearch, biblioteki Leiden | fundament | zgoda |
| **[DO DECYZJI OPERATORA]** OpenSearch (Apache 2.0) czy Elasticsearch | wyszukiwanie lokalne | OpenSearch |
| **[DO DECYZJI OPERATORA]** API Claude bezpośrednio czy przez Vertex AI w UE; zerowa retencja w umowie | agent | decyzja zależna od wymogów klientów kancelaryjnych |
| **[DO DECYZJI OPERATORA]** Wartości rang organów w rozdz. 10.4 | linie | wartości wyjściowe z tabeli, strojone na liniach zastanych |
| **[DO DECYZJI OPERATORA]** Kryterium pilotażu Auto-Tez: ≤ 2 % tez sprzecznych z treścią | linie i Auto-Tezy | 2 % |
| **[DO DECYZJI OPERATORA]** Budżet pracy prawników na zbiór kontrolny (rząd 1 240 godzin) | agent i zbiór kontrolny | bez tego budżetu próg 99 % nie może zostać wykazany |
| **[DO DECYZJI OPERATORA]** Retencja dziennika zapytań | agent | 90 dni po pseudonimizacji |
| **[DO DECYZJI OPERATORA]** Zapis kliknięć i ocen prawników do uczenia rankingu | produkcja | zgoda z pseudonimizacją |
| **[DO DECYZJI OPERATORA]** Akty lokalne — źródło nierozpoznane [dane z dysku: zlecenie, pkt 8] | poza planem | osobne rozpoznanie dzienników urzędowych przed włączeniem do planu |

---

## 18. Kryteria odbioru

| Warunek sprawdzalny | Sposób sprawdzenia |
|---|---|
| wstawienie brzmienia nachodzącego na istniejące jest odrzucane | test w bazie: `INSERT` zakresu nachodzącego kończy się błędem `conflicting key value violates exclusion constraint` |
| tekst wejściowy wektora dłuższy niż 150 znaków nie może zostać zapisany | test w bazie: `INSERT` do `wyszukiwanie.wejscie_wektora` z tytułem 101 znaków kończy się błędem `CHECK` |
| liczba punktów kolekcji `przepisy` równa liczbie wierszy `wyszukiwanie.wejscie_wektora` | zapytanie `count` w Qdrant i PostgreSQL po każdym wydaniu |
| brak kolumny z treścią, tezą albo tytułem orzeczenia w schemacie `wyszukiwanie` | zapytanie do `information_schema.columns` |
| moduł nie pisze do schematu innego modułu | test uprawnień ról potoków: `INSERT` do obcego schematu odrzucony |
| trafność adresowa ≥ 99,9 % | skrypt zbioru adresowego, 20 000 zapytań |
| zero trafień par przeciwstawnych w indeksie leksykalnym | lista kontrolna par w teście regresji |
| p95 czasu odpowiedzi trybu lokalnego ≤ 300 ms przy 5 użytkownikach jednocześnie | test obciążeniowy `k6` |
| odpowiedź agenta: 0 identyfikatorów nieistniejących i 0 cytatów nieodnalezionych | automat na wszystkich odpowiedziach części testowej |
| precyzja listy z dolną granicą Wilsona podana z liczebnością i przedziałem | raport kwartalny; wartość punktowa bez przedziału nie jest przyjmowana |
| kappa sędziów ≥ 0,70 w każdej gałęzi | raport zgodności ocen |
| wydanie z nierozstrzygniętą regułą blokującą nie może zostać opublikowane | test: próba zmiany stanu `wspolne.wydanie` na `opublikowane` z pozycją blokującą w kolejce odrzucona |
| wycofanie wydania przywraca stan poprzedni | ćwiczenie: publikacja wydania testowego, wycofanie, porównanie skrótów treści tabel |
| każde orzeczenie organu zamrożonego pokazuje horyzont kompletności | test interfejsu na 100 losowych orzeczeniach NSA i WSA |
| linia orzecznicza nie ma orzeczenia wiodącego z mniej niż 3 cytowaniami w linii | zapytanie do `linie.czlonek` i `linie.wplyw` |
| każda liczba w dokumentacji wdrożeniowej ma oznaczenie pochodzenia | przegląd redakcyjny |

---

*Koniec dokumentu. Propozycja architektury docelowej bazy wiedzy prawnej — Specyfikacja docelowa, wersja 1.0, 2026-09-14.*

---
*Danaco LEX — Baza wiedzy prawnej z agentem AI · v1.0 · status Projekt do oceny*
*© 2026 Danaco Holding Group Sp. z o.o. Wszelkie prawa zastrzeżone — Dariusz Naharnowicz.*
*Warunki korzystania: [Licencja produktu](/danaco/projekty/danaco-lex/LICENSE). Kontakt: support@danaco-group.pl*
*Danaco Core CRS v1.1.0 / © Danaco Holding Group*

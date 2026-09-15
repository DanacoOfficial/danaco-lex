---
name: PROPOZYCJA-ARCHITEKTURY
description: Architektura docelowa bazy wiedzy prawnej Danaco LEX — bazy składowe, indeksy, wyszukiwanie przy regule wektora przepisu, agent AI, wydania tygodniowe, linie orzecznicze, próg 99 %
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: propozycja zespołu projektowego do oceny weryfikatora
---

# Architektura docelowa bazy wiedzy prawnej Danaco LEX

**Informacje szczegółowe dokumentu:**

| | |
|---|---|
| **Tytuł** | Architektura docelowa bazy wiedzy prawnej Danaco LEX |
| **Klasa dokumentu** | Specyfikacja docelowa |
| **Odbiorcy** | Operator · weryfikator propozycji · architekt wykonawczy |
| **Przeznaczenie** | Rozstrzyga budowę bazy docelowej: silniki, bazy składowe, model danych, indeksy, potok zapytania z agentem AI, proces wydań tygodniowych, model linii orzeczniczych i metodę pomiaru progu 99 % |
| **Zakres** | Pełny format z punktu 7 zlecenia, odpowiedzi na 12 pytań z punktu 5, skutki reguły wektorowania z punktu 6, założenia sprzętowe, ryzyka, plan wdrożenia |
| **Poza zakresem** | Interfejs użytkownika, cennik produktu, umowy licencyjne z wydawcami komentarzy, pozyskanie aktów lokalnych (źródło nierozpoznane — rozdz. 17) |
| **Dokument nadrzędny** | [Zlecenie: architektura docelowa](../wejscie-wspolne/ZLECENIE-ARCHITEKTURA-DOCELOWA.md) |
| **Dokumenty powiązane** | [Projekt architektury bazy](/danaco/projekty/danaco-lex/dokumentacja/PROJEKT-ARCHITEKTURY-BAZY.md) · [Rejestr decyzji Operatora](/danaco/projekty/danaco-lex/dokumentacja/DECYZJE-OPERATORA.md) · [Źródła: ELI Sejmu](/danaco/projekty/danaco-lex/dokumentacja/ZRODLA-AKTY-ELI-SEJM.md) · [Źródła: orzecznictwo polskie](/danaco/projekty/danaco-lex/dokumentacja/ZRODLA-ORZECZNICTWO-POLSKIE.md) · [Propozycja słownika gałęzi](/danaco/projekty/danaco-lex/dokumentacja/PROPOZYCJA-SLOWNIK-GALEZI-PRAWA.md) |
| **Źródła normatywne** | `zrodla/wyciag/` (wyciąg bazy zastanej), `zrodla/wyciag/naprawa/` (produkty gałęzi naprawczych), raporty kontroli w `wejscie-wspolne/raporty-kontroli/`, pomiary własne w [pomiary/](pomiary/) |
| **Zasada nadrzędna** | Liczba bez pochodzenia nie jest argumentem; tam, gdzie pomiar nie istnieje, dokument pisze „[szacunek]” albo „[DO DECYZJI OPERATORA]”, a nie wartość pewną |

**Oznaczenia pochodzenia liczb.** `[pomiar własny]` — wykonany na potrzeby tej propozycji,
skrypt i wynik w katalogu `pomiary/`; `[pomiar: PROJEKT-ARCHITEKTURY-BAZY]` — pomiar
z wcześniejszego projektu; `[dane z dysku]` — liczba odczytana z metryki, wykazu albo
raportu kontroli na dysku; `[źródło zewnętrzne: odnośnik]`; `[szacunek]` — rachunek
z jawnymi założeniami. W tabelach pochodzenie stoi w osobnej kolumnie albo w nagłówku.

---

## Spis treści

1. [Czym jest proponowany system](#1-czym-jest-proponowany-system)
   - [1.1 Architektura w pięciu zdaniach](#11-architektura-w-pięciu-zdaniach)
   - [1.2 Rozstrzygnięcia kluczowe](#12-rozstrzygnięcia-kluczowe)
   - [1.3 Stosunek do projektu zastanego](#13-stosunek-do-projektu-zastanego)
2. [Podstawa pomiarowa](#2-podstawa-pomiarowa)
   - [2.1 Pomiary własne](#21-pomiary-własne)
   - [2.2 Liczby przejęte i ich status](#22-liczby-przejęte-i-ich-status)
3. [Reguła wektorowania — skutki i obsługa](#3-reguła-wektorowania--skutki-i-obsługa)
   - [3.1 Treść reguły i jej postać kanoniczna](#31-treść-reguły-i-jej-postać-kanoniczna)
   - [3.2 Skutek pierwszy — identyczne wejście dla tysięcy dokumentów](#32-skutek-pierwszy--identyczne-wejście-dla-tysięcy-dokumentów)
   - [3.3 Skutek drugi — wektor rozróżnia akty, nie artykuły](#33-skutek-drugi--wektor-rozróżnia-akty-nie-artykuły)
   - [3.4 Skutek trzeci — zapytanie opisowe nie trafia w klucz](#34-skutek-trzeci--zapytanie-opisowe-nie-trafia-w-klucz)
   - [3.5 Skutek czwarty — przepisy procesowe dominują przestrzeń](#35-skutek-czwarty--przepisy-procesowe-dominują-przestrzeń)
   - [3.6 Skutek piąty — dokumenty bez przepisu nie mają wektora](#36-skutek-piąty--dokumenty-bez-przepisu-nie-mają-wektora)
   - [3.7 Skutek szósty — tożsamość numeru i aktu staje się krytyczna](#37-skutek-szósty--tożsamość-numeru-i-aktu-staje-się-krytyczna)
   - [3.8 Co reguła daje](#38-co-reguła-daje)
   - [3.9 Jak architektura obsługuje skutki bez łamania reguły](#39-jak-architektura-obsługuje-skutki-bez-łamania-reguły)
4. [Proponowana architektura](#4-proponowana-architektura)
   - [4.1 Warstwy](#41-warstwy)
   - [4.2 Moduły i reguła zależności](#42-moduły-i-reguła-zależności)
   - [4.3 Przepływ danych](#43-przepływ-danych)
5. [Uzasadnienie wyboru technologii](#5-uzasadnienie-wyboru-technologii)
   - [5.1 System prawdy — PostgreSQL 18](#51-system-prawdy--postgresql-18)
   - [5.2 Wyszukiwarka leksykalna — OpenSearch](#52-wyszukiwarka-leksykalna--opensearch)
   - [5.3 Indeks kluczy wektora — Qdrant](#53-indeks-kluczy-wektora--qdrant)
   - [5.4 Graf cytowań — tabele relacyjne i obliczenie wsadowe](#54-graf-cytowań--tabele-relacyjne-i-obliczenie-wsadowe)
   - [5.5 Modele AI i poufność zapytań](#55-modele-ai-i-poufność-zapytań)
   - [5.6 Orkestracja procesu wydań](#56-orkestracja-procesu-wydań)
6. [Struktura baz danych](#6-struktura-baz-danych)
   - [6.1 Schematy i właścicielstwo](#61-schematy-i-właścicielstwo)
   - [6.2 Baza 1 — akty prawne](#62-baza-1--akty-prawne)
   - [6.3 Baza 2 — orzecznictwo](#63-baza-2--orzecznictwo)
   - [6.4 Baza 3 — komentarze](#64-baza-3--komentarze)
   - [6.5 Baza 4 — instytucje](#65-baza-4--instytucje)
   - [6.6 Powiązania, klucze wektora i linie](#66-powiązania-klucze-wektora-i-linie)
   - [6.7 Wydania, kontrole i horyzont kompletności](#67-wydania-kontrole-i-horyzont-kompletności)
   - [6.8 Ograniczenia a wady materiału](#68-ograniczenia-a-wady-materiału)
7. [Architektura indeksowania](#7-architektura-indeksowania)
   - [7.1 Katalog indeksów](#71-katalog-indeksów)
   - [7.2 Indeksy leksykalne i polszczyzna](#72-indeksy-leksykalne-i-polszczyzna)
   - [7.3 Kolekcja kluczy wektora](#73-kolekcja-kluczy-wektora)
   - [7.4 Znakowanie wydaniem i spójność indeksów](#74-znakowanie-wydaniem-i-spójność-indeksów)
8. [Architektura wyszukiwania semantycznego i agent AI](#8-architektura-wyszukiwania-semantycznego-i-agent-ai)
   - [8.1 Dwa tryby](#81-dwa-tryby)
   - [8.2 Potok zapytania w trybie szybkim](#82-potok-zapytania-w-trybie-szybkim)
   - [8.3 Agent AI — pętla, narzędzia, budżety](#83-agent-ai--pętla-narzędzia-budżety)
   - [8.4 Ranking trafności](#84-ranking-trafności)
   - [8.5 Najmniejsza liczba wyników — odcięcie](#85-najmniejsza-liczba-wyników--odcięcie)
   - [8.6 Weryfikacja odpowiedzi i poufność](#86-weryfikacja-odpowiedzi-i-poufność)
   - [8.7 Budżet czasu i kosztu zapytania](#87-budżet-czasu-i-kosztu-zapytania)
9. [Proces aktualizacji danych](#9-proces-aktualizacji-danych)
   - [9.1 ELT z wydaniem tygodniowym](#91-elt-z-wydaniem-tygodniowym)
   - [9.2 Kalendarz tygodnia](#92-kalendarz-tygodnia)
   - [9.3 Katalog kontroli automatycznych](#93-katalog-kontroli-automatycznych)
   - [9.4 Walidacja ręczna](#94-walidacja-ręczna)
   - [9.5 Weryfikacja powiązań i kotwice wersji](#95-weryfikacja-powiązań-i-kotwice-wersji)
   - [9.6 Publikacja i wycofanie](#96-publikacja-i-wycofanie)
   - [9.7 Auto-Tezy na vGPU](#97-auto-tezy-na-vgpu)
10. [Model budowy linii orzeczniczych](#10-model-budowy-linii-orzeczniczych)
    - [10.1 Definicja operacyjna linii](#101-definicja-operacyjna-linii)
    - [10.2 Pomiar grafu cytowań](#102-pomiar-grafu-cytowań)
    - [10.3 Potok budowy](#103-potok-budowy)
    - [10.4 Siła powiązania i hierarchia](#104-siła-powiązania-i-hierarchia)
    - [10.5 Utrzymanie i walidacja](#105-utrzymanie-i-walidacja)
11. [Odpowiedzi na 12 pytań](#11-odpowiedzi-na-12-pytań)
12. [Próg 99 % — definicja, pomiar, osiągalność](#12-próg-99---definicja-pomiar-osiągalność)
    - [12.1 Co dokładnie znaczy próg](#121-co-dokładnie-znaczy-próg)
    - [12.2 Zbiór kontrolny](#122-zbiór-kontrolny)
    - [12.3 Liczebność próby](#123-liczebność-próby)
    - [12.4 Protokół oceny](#124-protokół-oceny)
    - [12.5 Ocena osiągalności](#125-ocena-osiągalności)
13. [Założenia sprzętowe](#13-założenia-sprzętowe)
14. [Analiza zalet i wad](#14-analiza-zalet-i-wad)
15. [Ryzyka](#15-ryzyka)
16. [Plan wdrożenia etapami](#16-plan-wdrożenia-etapami)
17. [Rozstrzygnięcia dla Operatora i kryteria odbioru](#17-rozstrzygnięcia-dla-operatora-i-kryteria-odbioru)
18. [Źródła zewnętrzne](#18-źródła-zewnętrzne)

---

## 1. Czym jest proponowany system

### 1.1 Architektura w pięciu zdaniach

1. **System prawdy to jeden klaster PostgreSQL 18 z pięcioma bazami składowymi jako
   schematami** (akty, orzecznictwo, komentarze, instytucje, powiązania z liniami) oraz
   schematem wydań; wersjonowanie aktów wymusza baza konstrukcją `WITHOUT OVERLAPS`
   i kluczem obcym czasowym `PERIOD`, a nie audytem.
2. **Wyszukiwanie obsługują dwa indeksy pochodne, odtwarzalne z systemu prawdy:**
   OpenSearch z polską morfologią dla całych treści, tez i brzmień oraz Qdrant z około
   milionem kluczy wektora zbudowanych wyłącznie według reguły z punktu 6 zlecenia.
3. **Znaczenie zapytania niesie agent AI (Claude Sonnet 5 w trybie zerowej retencji),**
   który rozkłada pytanie na zagadnienie, hipotezy przepisów i pojęcia, wywołuje
   narzędzia bazy, czyta tezy i fragmenty kandydatów, odrzuca słabe i zwraca kilka
   pozycji z uzasadnieniem, a każdy cytat przechodzi deterministyczną kontrolę
   zgodności z bazą.
4. **Dane wchodzą raz w tygodniu jako numerowane wydanie:** pobranie ciągłe do strefy
   surowej, cięcie tygodniowe, import do strefy roboczej, 22 kontrole automatyczne
   wyprowadzone z wad wykrytych w raportach kontroli i w pomiarach, przegląd ręczny próby, kotwice
   wersji, publikacja jedną transakcją z przełączeniem wskaźnika wydania i wycofanie
   w sekundach.
5. **Linie orzecznicze powstają automatycznie z grafu 4,9 mln rozwiązanych cytowań
   [pomiar własny]** przez autorytet liczony w kontekście przepisu, klasyfikację
   charakteru cytowania i wykrywanie wspólnot, a hierarchia linii wynika z autorytetu
   i trafności wobec zagadnienia, nie z chronologii.

### 1.2 Rozstrzygnięcia kluczowe

| Pytanie | Rozstrzygnięcie | Podstawa |
|---|---|---|
| Silnik systemu prawdy | PostgreSQL 18 | ograniczenia czasowe PG 18 [źródło zewnętrzne: [PostgreSQL 18 Release Notes](https://www.postgresql.org/docs/release/18.0/)]; klucz obcy przez granicę bazy niemożliwy [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Jedna baza czy wiele | wiele baz logicznych, jeden klaster fizyczny, jedyny szew między bazami w schemacie `powiazania` | złączenie przez `postgres_fdw` +63 % [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Wyszukiwanie leksykalne | OpenSearch, BM25, pola morfologiczne, bez obowiązku reguły wektora | BM25 po treści artykułu: 85 % trafień w pierwszej dziesiątce przy zapytaniu opisowym [pomiar własny] |
| Wektor | jeden punkt na klucz (akt, artykuł), nie na dokument; około 1 mln punktów | 45 205 kluczy dla 15,3 mln par dokument–klucz [pomiar własny] |
| Rola wektora | normalizacja i zakotwiczenie przepisu, a nie nośnik treści dokumentu | artykuł w pierwszej dziesiątce 1,0–1,25 % przy zapytaniu opisowym [pomiar własny] |
| Znaczenie zapytania | agent AI przed wektorem i po nim | reguła z punktu 6, rozdz. 3.9 |
| Ranking | fuzja RRF, cechy z danych, model porządkujący na GPU, odcięcie kalibrowane | reranker na CPU: 604 ms na tezę [pomiar własny] |
| Aktualizacja | ELT, wydanie tygodniowe, kwarantanna per źródło | rozdz. 9 |
| Linie orzecznicze | autorytet kontekstowy + charakter cytowania + wspólnoty Leiden | globalny PageRank wynosi na szczyt orzeczenia z 2–7 cytowaniami [pomiar własny] |
| Próg 99 % | precyzja wyniku zwróconego, ocena panelu prawników, dolna granica 95 % przedziału ufności | rozdz. 12 |

### 1.3 Stosunek do projektu zastanego

[Projekt architektury bazy](/danaco/projekty/danaco-lex/dokumentacja/PROJEKT-ARCHITEKTURY-BAZY.md)
jest materiałem wejściowym. Poniższa tabela mówi, co przejmuję, co zmieniam i co odrzucam.

| Element projektu zastanego | Decyzja | Uzasadnienie |
|---|---|---|
| PostgreSQL 18, jeden klaster, schematy | **przyjęte i rozszerzone** | dołożone klucze obce czasowe `PERIOD` i `WITHOUT OVERLAPS` z PG 18, których projekt nie użył |
| Tożsamość aktu przez adres ELI, oznaczenia w osobnej tabeli | **przyjęte** | 1 974 postaci oznaczeń aktu w powiązaniach [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Numer ewidencyjny `DanacoLex` jako tożsamość orzeczenia | **przyjęte** | ciągłość odwołań w aktach spraw klientów |
| Wyszukiwanie pełnotekstowe w PostgreSQL (Hunspell, GIN) | **zmienione** — przeniesione do OpenSearch | `ts_rank_cd` nie ma składnika IDF; wyróżnianie fragmentów dla 50 wyników po średnio 14 266 znaków w `ts_headline` przelicza całą treść; rozdz. 5.2 |
| Warstwa etykiet tematycznych 200 znaków (decyzja 15) | **odrzucone** | zastąpione regułą z punktu 6 zlecenia, która wyklucza człon tematyczny |
| Warstwa zapasowa wektorów treści, 7 459 129 fragmentów | **odrzucone** | łamie regułę z punktu 6; zupełność przejmuje indeks leksykalny i agent |
| Kolekcja wektorów „jeden punkt na dokument” | **odrzucone** | 15,3 mln identycznych wektorów zajęłoby rząd 89 GB wobec 6 GB dla kluczy [szacunek z 5,8 GB/1 mln punktów, pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Reranker poza drogą zapytania | **zmienione** | na CPU potwierdzone i zaostrzone (604 ms na tezę przy 6 wątkach) [pomiar własny]; w produkcji reranker na GPU albo ocena listy przez agenta |
| Wycofanie przez `bieg_id` w wierszu | **zmienione** | dziennik zmian wydania z obrazem sprzed zmiany i wskaźnik wydania aktywnego; rozdz. 9.6 |
| Bramka pokrycia cytatem przy tezach | **odrzucone** zgodnie z decyzją 27 | kontrola wierności kieruje do przeglądu, nie odrzuca |
| Bieg dobowy | **zmienione na tygodniowy** | punkt 3 zlecenia; pobieranie pozostaje ciągłe z powodu limitów `sn.pl` |

---

## 2. Podstawa pomiarowa

### 2.1 Pomiary własne

Wszystkie pomiary wykonano 14.09.2026 na `danaco-server`, najwyżej 6 wątkami, bez zapisu
do repozytorium, Qdranta i Dockera. Katalogów `portal-ms-tresc` i `sn` nie czytano.

| Plik skryptu i wyniku | Co mierzy | Czas biegu |
|---|---|---:|
| [m1_klucze_wektorow.py](pomiary/m1_klucze_wektorow.py) · [wynik](pomiary/m1_wynik.json) | liczebność kluczy (akt, artykuł) w 17 413 384 powiązaniach, liczba dokumentów przy kluczu | 6,3 s |
| [m1b_przepis_wiodacy.py](pomiary/m1b_przepis_wiodacy.py) · [wynik](pomiary/m1b_wynik.json) | skutek wyboru jednego przepisu wiodącego na dokument | 26,1 s |
| [m2a_inwentarz.py](pomiary/m2a_inwentarz.py) | liczebność kluczy dla jednostek redakcyjnych aktów | nie mierzono |
| [m2_regula_wektora.py](pomiary/m2_regula_wektora.py) · [wynik](pomiary/m2_wynik.json) | co rozróżnia wektor BGE-M3 z reguły punktu 6; tor BM25 dla porównania | 495,4 s |
| [m3_liczebnosc_proby.py](pomiary/m3_liczebnosc_proby.py) · [wynik](pomiary/m3_wynik.json) | liczebność próby dla dolnej granicy 99 % (Clopper–Pearson) | < 1 s |
| [m4_graf_cytowan.py](pomiary/m4_graf_cytowan.py) · [wynik](pomiary/m4_wynik.json) | graf 6 400 764 cytowań: rozwiązywalność, kierunek czasu, stopnie, PageRank | 10,0 s |
| [m5_reranker_tezy.py](pomiary/m5_reranker_tezy.py) · [wynik](pomiary/m5_wynik.json) | koszt `bge-reranker-v2-m3` dla kandydatów długości tezy | nie mierzono |
| [m6_linia_kontekstowa.py](pomiary/m6_linia_kontekstowa.py) · [wynik](pomiary/m6_wynik.json) | autorytet orzeczenia w kontekście przepisu wobec globalnego | 8,5 s |

Wyniki, które niosą rozstrzygnięcia, zestawia tabela:

| Wynik | Wartość | Rozdział |
|---|---:|---|
| Różnych kluczy (akt, artykuł) w powiązaniach orzeczeń | **45 205** | 3.2 |
| Par dokument–klucz po usunięciu powtórzeń | **15 346 394** | 3.2 |
| Najwięcej dokumentów z identycznym tekstem wejściowym (art. 145 PPSA) | **288 623** | 3.2 |
| Kluczy, przy których stoi ponad 10 000 dokumentów | **263** | 3.2 |
| Kluczy (akt, numer) w jednostkach redakcyjnych wyciągu | **976 340** | 3.2 |
| Kosinus sąsiednich artykułów tego samego aktu, mediana | **0,904–0,938** | 3.3 |
| Kosinus losowych kluczy różnych aktów, mediana | **0,464–0,508** | 3.3 |
| Zapytanie opisowe → właściwy artykuł w pierwszej dziesiątce (wektor klucza) | **1,0–1,25 %** | 3.4 |
| To samo zapytanie → właściwy artykuł w pierwszej dziesiątce (BM25 po treści) | **85,0 %** | 3.4 |
| „art. N” + nazwa aktu w dopełniaczu („kodeksu cywilnego”) → właściwy klucz na 1. miejscu | **87,3–97,0 %** | 3.1 |
| „art. N” + skrót kropkowy („k.c.”, „k.p.c.”) → właściwy klucz na 1. miejscu | **51,3–56,0 %** | 3.7 |
| Wektory kluczy na sekundę, 6 wątków | **30,6–40,0** | 3.8 |
| Wektor zapytania, 6 wątków, mediana / p90 | **64,9 / 81,9 ms** | 8.7 |
| Cytowań z nierozwiązanym celem | **1 472 236 (23,0 %)** | 10.2 |
| Cytowań „w przyszłość” wśród rozwiązanych | **1,88 %** | 9.3 |
| PageRank, 3 173 081 węzłów, 4 928 528 krawędzi, 1 proces | **3,88 s** | 10.2 |
| Reranker, teza o medianie 353 znaków, 6 wątków | **525–604 ms na kandydata** | 8.4 |
| Ocenionych pozycji dla dolnej granicy 99 % przy 10 błędach | **1 693** | 12.3 |

### 2.2 Liczby przejęte i ich status

| Liczba | Wartość | Pochodzenie |
|---|---:|---|
| Treść orzeczeń razem / mediana / średnia / p90 | 45,3 mld znaków / 8 904 / 14 266 / 33 293 | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Orzeczenia w PostgreSQL po kompresji TOAST (641 499 poz.) | 4 041 MB | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Qdrant, 1 mln punktów, hybryda gęsty i rzadki | 2,2 ms, 5,8 GB na 1 mln punktów | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| BGE-M3, wektor zapytania, 16 i 24 wątki | 73,7 ms i 1 728 ms | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Złączenie przez `postgres_fdw` wobec schematu | +63 %; klucz obcy niemożliwy | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Jednoznaczność odtworzenia diakrytyki | 98,88 % haseł | [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Wykaz orzeczeń / po odjęciu duplikatów | 3 027 565 / 2 726 832 | [dane z dysku: `METRYKA-orzeczenia-wykaz.json`] |
| Łańcuchy tożsamości aktów / z tekstem stanu bieżącego | 155 039 / 35 302 | [dane z dysku: `METRYKA-akty-wykaz.json`] |
| Wersje aktów | 222 774 | [dane z dysku: raport naprawy wersji] |
| Tezy zebrane / do przeglądu | 1 073 638 / 944 597 | [dane z dysku: `METRYKA-kolejka-tez.json`] |
| Trafność systemu zastanego `recall@10` | 0,528–0,613 | [dane z dysku: `PLAN-BUDOWY.md`] |
| Czas odpowiedzi systemu zastanego | 4,0–6,5 s | [dane z dysku: `PROJEKT-ARCHITEKTURY-BAZY.md`] |

Liczby z raportów kontroli przywołuję z oznaczeniem raportu. Tam, gdzie raport kontroli
podważył raport naprawy, przyjmuję liczbę kontroli.

---

## 3. Reguła wektorowania — skutki i obsługa

### 3.1 Treść reguły i jej postać kanoniczna

Reguła z punktu 6 zlecenia jest założeniem projektowym i nie podlega zmianie. Wektor
składa się wyłącznie z numeru artykułu, numeru aktu prawnego i najwyżej 100 znaków
rozwinięcia tytułu aktu. Reguła nie rozstrzyga zapisu tych trzech członów, więc
architektura musi go ustalić, bo od zapisu zależy, czy ten sam przepis zawsze daje ten
sam wektor.

Postać kanoniczna tekstu wejściowego, zmierzona w dwóch wariantach mieszczących się
w regule:

```
wariant przedmiotowy (zalecany):   art. 415 | Dz.U. 1964 nr 16 poz. 93 | Kodeks cywilny
wariant urzędowy:                  art. 415 | Dz.U. 1964 nr 16 poz. 93 | Ustawa z dnia 23 kwietnia 1964 r. - Kodeks cywilny
```

| Człon | Postać kanoniczna | Dlaczego tak |
|---|---|---|
| numer artykułu | `art. 22¹` — indeks górny jako znak Unicode, bez paragrafu i punktu | reguła mówi „numer artykułu”; kolizja `22¹`/`221` opisana w rozdz. 3.7 |
| numer aktu | adres publikacyjny aktu pierwotnego: `Dz.U. 1964 nr 16 poz. 93` | adres tekstu jednolitego zmienia się przy każdym obwieszczeniu (`Dz.U. 2026 poz. 236 t.j.` [dane z dysku]), co zmieniałoby wektor przy niezmienionym przepisie |
| tytuł | wariant przedmiotowy: nazwa aktu bez członu „Ustawa z dnia …”, najwyżej 100 znaków | zmierzona przewaga w rozdz. 3.3 i 3.7 |

Wynik porównania wariantów [pomiar własny, `m2_wynik.json`, 7 842 artykuły 12 aktów]:

| Miara | Wariant urzędowy | Wariant przedmiotowy |
|---|---:|---:|
| Średnia długość tekstu wejściowego | 100,6 znaku | 65,7 znaku |
| Kosinus sąsiednich artykułów tego aktu, mediana (niżej = lepsze rozróżnienie) | 0,938 | 0,904 |
| „art. N” + nazwa aktu w dopełniaczu → klucz na 1. miejscu | 87,3 % | **97,0 %** |
| Zapytanie opisowe → właściwy akt na 1. miejscu | **41,0 %** | 34,75 % |
| Wektorów na sekundę, 6 wątków | 30,6 | 40,0 |

**[DO DECYZJI OPERATORA]** Czy wariant przedmiotowy tytułu mieści się w pojęciu
„rozwinięcie tytułu aktu”. Rekomenduję go, bo lepiej rozróżnia przepisy i szybciej się
liczy; wariant urzędowy lepiej trafia w akt z zapytania opisowego, lecz tę funkcję
architektura przejmuje torem leksykalnym (rozdz. 3.4).

### 3.2 Skutek pierwszy — identyczne wejście dla tysięcy dokumentów

Każdy dokument przypięty do tego samego artykułu dostaje identyczny tekst wejściowy,
więc identyczny wektor. Pomiar na komplecie 17 413 384 powiązań [pomiar własny,
`m1_wynik.json`]:

| Miara | Wartość |
|---|---:|
| Orzeczeń z co najmniej jednym kluczem | 2 541 700 |
| Par dokument–klucz (po zwinięciu paragrafów i źródeł) | 15 346 394 |
| Kluczy na orzeczenie, średnio | 6,04 |
| Różnych kluczy (akt, artykuł) | 45 205 |
| Różnych kluczy (akt, artykuł, paragraf) — dla porównania | 79 728 |
| Kluczy z jednym dokumentem | 15 468 |
| Kluczy z ponad 1 000 dokumentów | 1 560 |
| Kluczy z ponad 10 000 dokumentów | 263 |
| Udział par w 100 najczęstszych kluczach | 45,59 % |
| Udział par w 1 000 najczęstszych kluczach | 84,00 % |

Najliczniejsze grupy dokumentów o identycznym wektorze:

```
art. 145 PPSA  ███████████████████████████████████████████████████████████  288 623
art. 7 KPA     ████████████████████████████████████████████████             233 794
art. 151 PPSA  ████████████████████████████████████████████                 215 151
art. 184 PPSA  █████████████████████████████████████████                    203 000
art. 246 PPSA  ████████████████████████████████████████                     197 412
art. 98 KPC    ████████████████████████████████████                         176 755
art. 138 KPA   ██████████████████████████████████                           166 076
art. 385 KPC   █████████████████████████                                    124 472
art. 233 KPC   ████████████████████████                                     121 017
```

Legenda: długość paska proporcjonalna do liczby orzeczeń przy kluczu [pomiar własny].

Konsekwencje dla projektu, każda rozstrzygnięta:

| Konsekwencja | Rozstrzygnięcie |
|---|---|
| Porównanie wektorów nie ustala porządku dokumentów w obrębie klucza — 288 623 orzeczenia mają równy wynik podobieństwa | porządek w obrębie klucza ustala wyłącznie etap po wektorze (rozdz. 8.4) |
| Punkt wektorowy na dokument byłby powieleniem | **punkt wektorowy na klucz**; lista dokumentów klucza w tabeli relacyjnej; 45 205 punktów zamiast 15,3 mln dla orzecznictwa |
| Liczba punktów dla całej bazy | klucze jednostek aktów: 976 340 w wyciągu [pomiar własny]; w bazie docelowej rząd 1 mln [szacunek] |
| Brzmienia historyczne tego samego artykułu | wszystkie brzmienia artykułu mają jeden klucz (KPC ma 317 wersji aktu [dane z dysku]) — wersja nie wchodzi do wektora; wersję wybiera filtr daty po wektorze |

### 3.3 Skutek drugi — wektor rozróżnia akty, nie artykuły

Numer artykułu jest dla modelu zanurzeń krótkim ciągiem cyfr. Pomiar podobieństwa
kosinusowego kluczy [pomiar własny, wariant przedmiotowy / urzędowy]:

```
podobieństwo kosinusowe (mediana)      0,4      0,6      0,8      1,0
                                        │        │        │        │
sąsiednie artykuły tego samego aktu     │        │        │    ●   │  0,904 / 0,938
losowe artykuły tego samego aktu        │        │        │ ●      │  0,798 / 0,864
ten sam numer, inny akt                 │        │   ●    │        │  0,712 / 0,684
losowe klucze różnych aktów             │    ●   │        │        │  0,464 / 0,508
```

Legenda: punkt `●` oznacza medianę wariantu przedmiotowego; druga liczba to wariant
urzędowy.

Wniosek: odległość w przestrzeni kluczy niesie przede wszystkim **tożsamość aktu**.
Artykuły 415 i 416 tego samego kodeksu leżą przy sobie bliżej niż ten sam numer w dwóch
różnych kodeksach. Wyszukiwanie najbliższych sąsiadów w tej przestrzeni nie odróżnia
zatem artykułu właściwego od sąsiedniego.

### 3.4 Skutek trzeci — zapytanie opisowe nie trafia w klucz

Test: zapytaniem jest tytuł redakcyjny artykułu („Odpowiedzialność ex delicto — zasada
winy”, „Oszustwo”, „Koszty procesu”), celem — klucz tego artykułu wśród 7 842 kluczy
12 aktów. 400 zapytań losowych [pomiar własny]:

| Tor | Artykuł na 1. miejscu | Artykuł w 1. dziesiątce | Akt na 1. miejscu |
|---|---:|---:|---:|
| wektor klucza, wariant urzędowy | 0,0 % | 1,0 % | 41,0 % |
| wektor klucza, wariant przedmiotowy | 0,0 % | 1,25 % | 34,75 % |
| losowy wybór — odniesienie | 0,01 % | 0,13 % | 8,33 % |
| **BM25 po treści artykułu (bez tytułu), obcięcie wyrazów do 6 znaków** | **51,0 %** | **85,0 %** | **85,75 %** |

Zastrzeżenie uczciwości pomiaru: tytuły redakcyjne pisano na podstawie treści artykułu,
więc wspólne słownictwo sprzyja torowi BM25. Zapytania prawników będą trudniejsze dla
BM25 niż ten test. Test dowodzi kierunku, nie poziomu docelowego.

Wniosek wiążący dla architektury: **wektor klucza nie jest torem wyszukiwania
opisowego**. Zapytanie użytkownika nie może trafiać do przestrzeni kluczy wprost —
musi zostać najpierw przekształcone w hipotezę przepisu w postaci klucza (rozdz. 3.9).

### 3.5 Skutek czwarty — przepisy procesowe dominują przestrzeń

Dziewięć z dziesięciu najliczniejszych kluczy to przepisy procesowe (PPSA, KPA, KPC).
Orzeczenie o wpisie od skargi i orzeczenie o istocie sprawy podatkowej dzielą ten sam
wektor art. 145 PPSA. Gdy dokument ma dostać jeden przepis wiodący, wybór ma znaczenie
[pomiar własny, `m1b_wynik.json`]:

| Wariant wyboru przepisu wiodącego | Kluczy użytych | Największa grupa | Dokumenty w grupach > 1 000 | Dokumenty w grupach ≤ 10 |
|---|---:|---:|---:|---:|
| najczęściej wymieniany w dokumencie | 22 907 | 85 024 (art. 220 PPSA) | 67,66 % | 1,63 % |
| **najbardziej swoisty w korpusie** (najmniejsza liczba dokumentów przy kluczu) | **36 790** | **68 261** (art. 61 PPSA) | **56,12 %** | **2,60 %** |

Rozstrzygnięcie: tabela `orzeczenie_klucz` przechowuje **wszystkie** klucze dokumentu
z miarą swoistości `ln(N / liczba dokumentów przy kluczu)`, a przepis wiodący wybiera
swoistość. Nawet po tym wyborze ponad połowa orzeczeń leży w grupach powyżej 1 000
dokumentów — rozróżnienie wewnątrz grupy pozostaje zadaniem etapu po wektorze.

### 3.6 Skutek piąty — dokumenty bez przepisu nie mają wektora

| Zbiór | Dlaczego bez wektora | Skala | Obsługa |
|---|---|---:|---|
| Orzeczenia bez powiązania z artykułem | brak numeru artykułu | co najmniej 441 429 z 2 983 129 (14,8 %) [pomiar własny: 2 983 129 − 2 541 700] | tor leksykalny i graf cytowań; kolejka wydobycia przepisów z treści |
| Powiązania z aktem bez numeru artykułu | reguła wymaga numeru | 67 909 wierszy [pomiar własny] | dokument osiągalny przez akt i leksykę |
| Powiązania bez oznaczenia aktu | brak aktu | 69 667 wierszy [pomiar własny] | kolejka rozstrzygania tożsamości |
| Instytucje | nie są przypięte do artykułu | 396 sądów, 2 191 wydziałów [dane z dysku] | wyszukiwanie strukturalne i leksykalne |
| Linie bez przepisu | brak przepisu w treści linii | 146 z 1 115 [dane z dysku: raport naprawy piśmiennictwa] | przypięcie przez orzeczenia członkowskie |

### 3.7 Skutek szósty — tożsamość numeru i aktu staje się krytyczna

Skoro wektor to adres, **każdy błąd adresu jest błędem wektora** i nic go nie maskuje
treścią. Pomiar i materiał wykazują cztery klasy takich błędów:

| Klasa | Dowód | Skala | Obsługa |
|---|---|---:|---|
| Spłaszczony indeks górny | klucz `art. 3989 KPC` w czołówce przepisów wiodących zamiast `art. 398⁹` [pomiar własny]; `art. 22¹` i `art. 221` KC pod jednym kluczem [dane z dysku: raport kontroli wersji] | 1 072 jednostki, 2 135 trójek | numer z polem `numer_druk`, ograniczenie `CHECK` wzorca numeru, kontrola kolizji w stagingu |
| Skrót wskazujący inny akt | `KKW` w wyciągu to Kodeks karny wykonawczy z 1969 r. o statusie uchylonym [pomiar własny, `m2a_inwentarz.py`] | 1 974 postaci oznaczeń [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | tabela oznaczeń z kluczem głównym (oznaczenie, rodzaj), rozstrzygnięcie przez datę orzeczenia |
| Pomylony adres ELI | `DU/2002/1269` to Prawo o ustroju sądów administracyjnych, a PPSA to `DU/2002/1270` [pomiar własny, odczyt wykazu aktów]; `DU/1992/85` z treścią ustawy o CIT [dane z dysku: raport kontroli wersji] | 46 rekordów w raporcie | kontrola zgodności tytułu z treścią pliku |
| Zapis skrótowy aktu w zapytaniu | „art. N” ze skrótem kropkowym aktu trafia właściwy klucz w 51,3–56,0 %, „N” ze skrótem bez kropek w 55,0–60,7 % [pomiar własny, 12 aktów] | — | parser adresu i słownik oznaczeń przed wektorem; wektor wyłącznie jako rozstrzygnięcie zapasowe |

### 3.8 Co reguła daje

Reguła ma cechy, które architektura wykorzystuje wprost:

| Cecha | Liczba | Wykorzystanie |
|---|---:|---|
| Brak zatrucia metryką portalu | 99,6 % fragmentów bazy zastanej zaczynało się metryką [dane z dysku: `PLAN-BUDOWY.md`] | wektor z samego adresu nie może być zatruty |
| Mała przestrzeń | rząd 1 mln punktów [szacunek] | indeks kluczy mieści się w 1 GB pamięci w postaci int8 [szacunek: 1 mln × 1 024 B] |
| Tanie liczenie na CPU | 40,0 wektorów/s na 6 wątkach [pomiar własny] → 1 mln kluczy w około 7 h | przeliczenie całości bez podów vGPU, jednej nocy |
| Determinizm | ten sam klucz = ten sam wektor | wektor liczony raz; bufor zapytań po skrócie tekstu wejściowego |
| Stabilność w czasie | nowelizacja nie zmienia klucza | tygodniowo liczone są wyłącznie nowe klucze — rząd setek [szacunek] |
| Wyjaśnialność | punkt to przepis | agent pokazuje prawnikowi, przez jaki przepis doszedł do dokumentu |

### 3.9 Jak architektura obsługuje skutki bez łamania reguły

Potok zapytania dzieli pracę na trzy strefy. Wektor stoi w środku i robi to, do czego
reguła go przeznacza: zakotwicza przepis.

```
PRZED WEKTOREM                       WEKTOR                    PO WEKTORZE
─────────────────────────────        ──────────────────        ──────────────────────────────
zapytanie prawnika                                             przepis → dokumenty (graf
  │                                                              powiązań, 15,3 mln par)
  ├─ parser adresu (regex)  ──── trafienie ──────────────────►   │
  │                                                              ├─ BM25: tezy, treść, filtr
  ├─ agent AI: zagadnienie,         klucze hipotez                 kluczy i gałęzi
  │  pojęcia, hipotezy     ─────►   w postaci kanonicznej          │
  │  przepisów                      │                            ├─ autorytet kontekstowy
  │                                 ▼                              (graf cytowań)
  ├─ BM25 po treści       ─────►  Qdrant: najbliższy klucz ──►   │
  │  artykułów (85 % @10)           normalizuje zapis aktu       ├─ model porządkujący (GPU)
  │                                 i numeru                     │
  └─ słownik oznaczeń                                            ├─ agent: czytanie, odrzucenie
     aktów (1 974 postaci)                                       │
                                                                 └─ weryfikator cytatów
```

Legenda: `@10` — trafienie właściwego artykułu w pierwszej dziesiątce [pomiar własny].

Rozdział obowiązków stref:

| Strefa | Co robi | Co przejmuje ze skutków reguły |
|---|---|---|
| Przed wektorem | zamienia opis na hipotezy przepisów: agent AI proponuje przepisy z wiedzy prawniczej, BM25 po treści artykułów zwraca kandydatów, parser rozpoznaje adresy | skutek trzeci (zapytanie opisowe nie trafia w klucz) |
| Wektor | hipoteza w postaci kanonicznej → najbliższy istniejący klucz; rozstrzyga niepewny zapis nazwy aktu i literówki numeru | skutek szósty (warianty zapisu), w granicach zmierzonych w rozdz. 3.7 |
| Po wektorze | rozwija klucz w dokumenty, porządkuje je sygnałami treści, tez i autorytetu, wybiera najmniejszy trafny zbiór | skutki pierwszy, drugi, czwarty (identyczne wejście, bliskość sąsiednich artykułów, dominacja przepisów procesowych) |
| Poza wektorem | tor leksykalny i graf dla dokumentów bez klucza | skutek piąty |

**[DO DECYZJI OPERATORA]** Architektura przyjmuje, że reguła punktu 6 dotyczy zanurzeń
modelu (gęstych i rzadkich wyprowadzonych z tekstu wejściowego do embeddingu), a nie
indeksu odwróconego BM25, modelu porządkującego par zapytanie–tekst ani czytania
tekstu przez model językowy. Gdyby Operator rozciągnął regułę na indeks leksykalny,
wyszukiwanie opisowe traci jedyny zmierzony tor, który trafia w artykuł (85 % w pierwszej
dziesiątce wobec 1,25 %), i architektura wymaga ponownego rozstrzygnięcia.

---

## 4. Proponowana architektura

### 4.1 Warstwy

Diagram pokazuje sześć warstw systemu i kierunek przepływu danych od źródeł do
użytkownika.

```
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│ 6 · DOSTĘP        API zapytań (tryb szybki · tryb asystenta) · przeglądarka repozytorium │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ 5 · AGENT AI      intencja · plan · narzędzia · ocena kandydatów · weryfikator cytatów   │
│                   Claude Sonnet 5 (ZDR) · Claude Opus 5 do eskalacji · maskowanie danych │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ 4 · WYSZUKIWANIE  parser adresu · OpenSearch BM25 · Qdrant klucze · graf · fuzja RRF     │
│                   model porządkujący (GPU) · odcięcie kalibrowane                        │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ 3 · INDEKSY       OpenSearch: brzmienia · orzeczenia · tezy · komentarze · instytucje    │
│   (pochodne)      Qdrant: klucze_przepisow (~1 mln)  ·  tabele autorytetu i linii        │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ 2 · SYSTEM PRAWDY PostgreSQL 18: akty · orzecznictwo · komentarze · instytucje           │
│                   klucze · powiazania · wyszukiwanie · wydania · wspolne                 │
├──────────────────────────────────────────────────────────────────────────────────────────┤
│ 1 · POZYSKANIE    strefa surowa (pliki niezmienne, skrót SHA-256) → strefa robocza       │
│                   ELI · Portal MS · sn.pl · CELLAR · IPO TK · dostawy komentarzy         │
└──────────────────────────────────────────────────────────────────────────────────────────┘
       zależności wyłącznie w dół; warstwa 3 odtwarzalna w całości z warstwy 2
```

Legenda: ZDR — umowa zerowej retencji danych z dostawcą API; RRF — fuzja odwrotnej rangi
[źródło zewnętrzne: [Cormack, Clarke, Büttcher, SIGIR 2009](https://dl.acm.org/doi/abs/10.1145/1571941.1572114)].

| Warstwa | Źródło prawdy | Odtworzenie po utracie | Kopia |
|---|---|---|---|
| 1 · Pozyskanie | pliki niezmienne | ponowne pobranie tam, gdzie źródło żyje; CBOSA zamknięta — kopia obowiązkowa | kopia pełna, bo 2 248 466 orzeczeń NSA i WSA nie ma skąd pobrać ponownie [dane z dysku] |
| 2 · System prawdy | tak | kopia podstawowa + dziennik zapisu | ciągła |
| 3 · Indeksy | nie | przebudowa z warstwy 2 | migawka tygodniowa dla skrócenia odtworzenia |
| 4–6 | nie | wdrożenie kodu | repozytorium kodu |

### 4.2 Moduły i reguła zależności

Moduł odpowiada za jedną bazę albo jedną funkcję. Zależność płynie w jedną stronę;
cykl jest błędem projektu.

| Moduł | Odpowiada za | Udostępnia | Wymaga |
|---|---|---|---|
| `pozyskanie` | pobranie, strefę surową, sumy kontrolne, horyzont pobrania | pliki z metryką pobrania | nic z bazy |
| `akty` | schemat `akty`, wczytanie wersji, odtwarzanie brzmień, kotwice | widoki `akty.api_*` | `wspolne` |
| `orzecznictwo` | schemat `orzecznictwo`, tożsamość, duplikaty, tezy | widoki `orzecznictwo.api_*` | `wspolne`, `instytucje` (klucz obcy sądu) |
| `komentarze` | schemat `komentarze`, licencje, przypięcia | widoki `komentarze.api_*` | `wspolne` |
| `instytucje` | schemat `instytucje`, właściwość, identyfikatory | widoki `instytucje.api_*` | `wspolne` |
| `klucze` | tabela kluczy wektora, funkcja tekstu wejściowego, zasilanie kolekcji `klucze_przepisow` | widok `klucze.api_klucz` | `akty` |
| `powiazania` | orzeczenie–przepis, cytowania, komentarz–przepis, klucze dokumentów, linie, autorytet | widoki `powiazania.api_*` | `akty`, `orzecznictwo`, `komentarze`, `klucze` |
| `wyszukiwanie` | słownik pojęć prawnych, wagi rankingu, zasilanie indeksów OpenSearch, usługa trybu szybkiego | usługa zapytań trybu szybkiego | wszystkie moduły danych przez `api_*`; żaden moduł danych nie zależy od niego |
| `agent` | pętla modelu językowego, narzędzia, weryfikator, maskowanie | usługa trybu asystenta | `wyszukiwanie` (wyłącznie przez narzędzia) |
| `wydania` | stany wydania, kontrole, kwarantanna, dziennik zmian, wskaźnik aktywny | stan wydania aktywnego | wszystkie moduły danych |

Reguła zależności, sprawdzana maszynowo przy scaleniu kodu:

```
akty ─────────────┐
orzecznictwo ─────┼──► wspolne
komentarze ───────┤
instytucje ───────┘
orzecznictwo ─────────► instytucje                    klucz obcy sądu wydającego
klucze ───────────────► akty                          klucz = (akt, numer artykułu)
powiazania ───────────► akty · orzecznictwo · komentarze · klucze
wyszukiwanie ─────────► api_* wszystkich modułów danych (wyłącznie odczyt)
agent ────────────────► wyszukiwanie                   wyłącznie przez narzędzia
wydania ──────────────► wszystkie moduły danych        steruje publikacją
pozyskanie ───────────► nic                            pisze do strefy surowej
```

Legenda: strzałka `A ─► B` znaczy „A zależy od B”. Poza kluczem obcym sądu wydającego
(orzecznictwo → instytucje) jedynym schematem z kluczami obcymi do kilku baz składowych
jest `powiazania`. Tędy przechodzi przyszłe fizyczne rozdzielenie baz, gdyby skala tego
wymagała (rozdz. 11, pytanie 12). Cykl zależności nie występuje: żaden moduł danych nie
zależy od `wyszukiwanie` ani od `agent`.

### 4.3 Przepływ danych

Sekwencja pokazuje drogę jednej pozycji od źródła do wyniku wyszukiwania.

```
Źródło      Strefa surowa      Strefa robocza        System prawdy       Indeksy        API
  │               │                  │                     │                 │            │
  │ plik/rekord   │                  │                     │                 │            │
  ├──────────────►│ SHA-256, metryka │                     │                 │            │
  │               ├─────────────────►│ typowanie, tożsamość│                 │            │
  │               │                  │ 22 kontrole         │                 │            │
  │               │                  │ kwarantanna/przegląd│                 │            │
  │               │                  ├──── dokumenty z ────────────────────►│ wydanie N+1│
  │               │                  │     wydanie_od=N+1  │                 │ ukryte     │
  │               │                  │ transakcja: diff +  │                 │            │
  │               │                  │ wskaźnik = N+1 ────►│                 │            │
  │               │                  │                     │ wskaźnik N+1 ──►│ widoczne   │
  │               │                  │                     │                 ├───────────►│
```

Legenda: indeksy dostają dokumenty wydania przed zatwierdzeniem w systemie prawdy, lecz
filtr wydania ukrywa je do chwili przełączenia wskaźnika w tej samej transakcji, w której
system prawdy przyjmuje zmiany (rozdz. 7.4).

---

## 5. Uzasadnienie wyboru technologii

Każde rozstrzygnięcie ma układ zapisu decyzji: kontekst, warianty, decyzja, konsekwencje.

### 5.1 System prawdy — PostgreSQL 18

**Kontekst.** Wymogi wiążące: pełne wersjonowanie przepisów bez nakładania się okresów,
integralność 17,4 mln powiązań orzeczenie–przepis i 6,4 mln cytowań, jedna gałąź
wiodąca na byt, zapis współbieżny kilku modułów, kopia z punktem w czasie.

| Wariant | Wersjonowanie wymuszone | Integralność między bazami | Wady |
|---|---|---|---|
| **PostgreSQL 18** | `PRIMARY KEY … WITHOUT OVERLAPS`, `FOREIGN KEY … PERIOD`, `EXCLUDE USING gist` — nowość PG 18 [źródło zewnętrzne: [PostgreSQL 18 Release Notes](https://www.postgresql.org/docs/release/18.0/)]; `EXCLUDE` odrzuca nakładkę [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | klucz obcy między schematami | tabela powiązań 1 320 MB wobec 48,8 MB w Parquet [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Osobne bazy PostgreSQL + `postgres_fdw` | jak wyżej | klucz obcy niemożliwy; złączenie +63 % [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | integralność przez audyt — mechanizm, który zawiódł w bazie zastanej |
| SQLite / DuckDB | brak typu zakresu i ograniczenia wykluczającego [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | brak | jeden pisarz; 1 745 565 wpisów dziennika napraw bazy zastanej [dane z dysku] |
| Baza grafowa (Neo4j) jako system prawdy | brak typu zakresu z wykluczeniem | tak, w obrębie grafu | treści 45,3 mld znaków nie trzyma się w bazie grafowej; drugi silnik bez zysku dla aktów |

**Decyzja.** PostgreSQL 18, jeden klaster, jedna baza danych, schematy jako bazy
składowe. Przewaga nad projektem zastanym: klucz obcy czasowy wiąże brzmienie przepisu
z okresem obowiązywania aktu, co odrzuca konstrukcyjnie klasy wad z raportu kontroli
wersji — 1 943 okresy o końcu przed początkiem i 157 wersji z datą końca spoza źródła
[dane z dysku: raport kontroli wersji].

**Konsekwencje.** Awaria klastra zabiera wszystkie bazy naraz — zabezpiecza replika
strumieniowa i odtworzenie do punktu w czasie (rozdz. 13). Wymagane rozszerzenia:
`btree_gist`, `ltree`, `pg_trgm` — obecne w obrazie `postgres:18` [pomiar:
PROJEKT-ARCHITEKTURY-BAZY]. PostgreSQL nie jest zainstalowany na serwerze [dane
z dysku: zlecenie, rozdz. 8] — instalacja wymaga zgody Operatora.

### 5.2 Wyszukiwarka leksykalna — OpenSearch

**Kontekst.** Wyszukiwanie opisowe opiera się na torze leksykalnym (rozdz. 3.4).
Potrzebne: BM25 ze składnikiem IDF i wagami pól, polska morfologia, wyróżnianie
fragmentów dla agenta, filtry po kluczach, gałęzi, dacie i wydaniu, typ pola zakresu dat
dla brzmień, skalowanie poziome, migawki.

| Wariant | Ranking | Polszczyzna | Wyróżnianie fragmentów | Licencja | Wady |
|---|---|---|---|---|---|
| **OpenSearch 3.x** | BM25, wagi pól, fuzja RRF wbudowana od 2.19 [źródło zewnętrzne: [OpenSearch RRF](https://opensearch.org/blog/introducing-reciprocal-rank-fusion-hybrid-search/)] | analizator `polish` z wtyczki `analysis-stempel` [źródło zewnętrzne: [OpenSearch Polish analyzer](https://docs.opensearch.org/latest/analyzers/language-analyzers/polish/)] | z przesunięć w indeksie, bez ponownego parsowania treści | Apache 2.0 | trzecia usługa; pamięć JVM; zapis podwójny (obsłużony wydaniem, rozdz. 7.4) |
| PostgreSQL FTS (projekt zastany) | `ts_rank_cd` bez IDF | Hunspell, 781 tys. znaków/s na połączenie; wada przedrostka „nie” [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | `ts_headline` przelicza całą treść dokumentu | PostgreSQL | ranking gorszy konstrukcyjnie; wyróżnianie drogie |
| ParadeDB `pg_search` | BM25 (Tantivy) w PostgreSQL | brak stemmera polskiego w Tantivy — wymaga własnej lematyzacji | tak | **AGPL-3.0** [źródło zewnętrzne: [ParadeDB](https://github.com/paradedb/paradedb)] | licencja wymusza ujawnienie kodu usługi sieciowej albo licencję komercyjną |

**Decyzja.** OpenSearch jako indeks pochodny. Pola wielowariantowe: temat (Stempel),
postać dosłowna, postać bez diakrytyki. Wadę przedrostka „nie” sprawdza test odbiorczy
(rozdz. 7.2), bo Stempel nie był mierzony na tym materiale.

**Konsekwencje.** Pamięć: sterta JVM do 31 GB plus bufor systemu plików dla indeksu
rzędu 45–50 GB [szacunek, rozdz. 7.1]. Na serwerze `danaco-server` (62 GiB) OpenSearch
działa w konfiguracji roboczej ze stertą 8 GB; produkcja wymaga sprzętu z rozdz. 13.

### 5.3 Indeks kluczy wektora — Qdrant

**Kontekst.** Przestrzeń kluczy liczy rząd 1 mln punktów o wymiarze 1 024 (rozdz. 3.2).
Zapytanie wektorowe dotyczy wyłącznie hipotez przepisów, więc nie jest wąskim gardłem.

| Wariant | Za | Przeciw |
|---|---|---|
| **Qdrant (działa na serwerze)** | zmierzony tutaj: 2,0 ms na 1 mln punktów, filtr przyspiesza [pomiar: PROJEKT-ARCHITEKTURY-BAZY]; aliasy kolekcji, migawki, kwantyzacja int8, wektor rzadki BGE-M3 z tego samego tekstu wejściowego | czwarta usługa |
| `pgvector` w PostgreSQL | brak zapisu podwójnego | niemierzony na tym sprzęcie; obraz `postgres:18` nie ma rozszerzenia [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Wektory w OpenSearch (k-NN) | jedna usługa mniej | niemierzone; miesza indeks treści z indeksem kluczy, które mają inny cykl przebudowy |

**Decyzja.** Qdrant, jedna kolekcja `klucze_przepisow`. Wybór jest odwracalny tanio:
kolekcja odtwarza się z tabeli `klucze.klucz_wektora` w około 7 h liczenia na CPU
[szacunek z pomiaru własnego 40,0 wektora/s].

**Konsekwencje.** Qdrant nie ma transakcji; spójność zapewnia znakowanie wydaniem
(rozdz. 7.4). Nasłuch wyłącznie na `127.0.0.1` [dane z dysku: START.md, reguły zapory].

### 5.4 Graf cytowań — tabele relacyjne i obliczenie wsadowe

**Kontekst.** Linie orzecznicze wymagają miar grafowych na 3,17 mln węzłów i 4,93 mln
krawędzi [pomiar własny].

| Wariant | Za | Przeciw |
|---|---|---|
| **Krawędzie w PostgreSQL, obliczenia wsadowe w Pythonie (numpy), wynik w tabelach** | PageRank całości 3,88 s na jednym procesie; autorytet w kontekście trzech przepisów z wczytaniem 8,5 s [pomiar własny] | brak zapytań grafowych w czasie rzeczywistym powyżej dwóch skoków |
| Neo4j lub inna baza grafowa | zapytania wieloskokowe | drugi system prawdy dla krawędzi; synchronizacja; licencja wersji klastrowej |
| Rozszerzenie Apache AGE w PostgreSQL | zapytania Cypher w tym samym klastrze | niemierzone; dojrzałość rozszerzenia do sprawdzenia |

**Decyzja.** Krawędzie i wyniki (autorytet, członkostwo w linii, siła powiązania)
w schemacie `powiazania`; algorytmy w module budowy linii uruchamianym w wydaniu.
Użytkownik widzi wyniki policzone, więc zapytanie „kto cytuje to orzeczenie” jest
odczytem po indeksie.

**Konsekwencje.** Wykrywanie wspólnot algorytmem Leiden wymaga biblioteki spoza rejestru
środowiska (`igraph` albo `leidenalg`) — **[DO DECYZJI OPERATORA]** zgoda na instalację.

### 5.5 Modele AI i poufność zapytań

**Kontekst.** Zapytania prawników bywają poufne (dane klientów). Serwer nie ma GPU ani
lokalnego dużego modelu językowego [dane z dysku: START.md]. Materiał bazy (orzeczenia,
akty) jest jawny.

| Zadanie | Model | Dlaczego | Cena za 1 mln tokenów wej./wyj. |
|---|---|---|---|
| Wektory kluczy i hipotez | BGE-M3 (lokalnie) | zainstalowany, zmierzony [pomiar własny] | koszt CPU |
| Porządkowanie par zapytanie–teza | `bge-reranker-v2-m3` (lokalnie, GPU w produkcji) | zainstalowany; na CPU 604 ms na tezę [pomiar własny] | koszt sprzętu |
| Agent — analiza intencji, plan, ocena kandydatów | **Claude Sonnet 5** `claude-sonnet-5` | koszt 2,5 raza niższy niż Opus 5; dostępny w ZDR | 2 / 10 USD [źródło zewnętrzne: [cennik Claude](https://platform.claude.com/docs/en/about-claude/pricing)] |
| Agent — eskalacja pytań złożonych (wieloaktowych, międzyczasowych) | **Claude Opus 5** `claude-opus-5` | głębsze rozumowanie; dostępny w ZDR | 5 / 25 USD [źródło zewnętrzne: j.w.] |
| Klasyfikacja krótkich tekstów (charakter cytowania — wariant API) | Claude Haiku 4.5 `claude-haiku-4-5-20251001`, Batch | najtańszy; materiał jawny | wsadowo 0,50 / 2,50 USD [źródło zewnętrzne: j.w.] |
| Auto-Tezy (masowo) | model otwarty na vGPU, wariant: Bielik-11B v3 (Apache 2.0) [źródło zewnętrzne: [Bielik-11B-v3.0-Instruct](https://huggingface.co/speakleash/Bielik-11B-v3.0-Instruct)] | decyzja Operatora o vGPU; koszt rząd 770 USD dla 2,4 mln orzeczeń (rozdz. 9.7) | koszt GPU-godzin |
| Kontrola jakości Auto-Tez (próba) | Claude Sonnet 5, Batch | ocena niezależna od modelu wytwórczego | wsadowo 1 / 5 USD [źródło zewnętrzne: j.w.] |
| **Nie stosuję do zapytań użytkowników** | Claude Fable 5.1 `claude-fable-5-1` | wymaga 30-dniowej retencji, niedostępny w ZDR bez odrębnej zgody dostawcy [źródło zewnętrzne: [Anthropic Privacy Center — ZDR](https://privacy.claude.com/en/articles/8956058-i-have-a-zero-data-retention-agreement-with-anthropic-what-products-does-it-apply-to)]; 10 / 50 USD | — |

**Decyzja w sprawie poufności.** Zapytanie użytkownika opuszcza serwer wyłącznie po
maskowaniu danych osobowych (rozdz. 8.6) i wyłącznie do API objętego umową zerowej
retencji. Bez umowy ZDR domyślna retencja API wynosi 30 dni [źródło zewnętrzne:
[Anthropic — API i retencja](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)].
Tryb szybki działa w całości lokalnie i jest trybem dla spraw objętych tajemnicą,
w których kancelaria nie dopuszcza przetwarzania zewnętrznego.

**[DO DECYZJI OPERATORA]** Zawarcie umowy ZDR z Anthropic przed uruchomieniem trybu
asystenta; wariant lokalnego modelu językowego na GPU produkcyjnym dla trybu poufnego
(rozdz. 13).

### 5.6 Orkestracja procesu wydań

| Wariant | Za | Przeciw |
|---|---|---|
| **Moduł `wydania` w Pythonie + stan w PostgreSQL + jednostki `systemd` z zegarem** | brak nowej usługi; stan wydania i kontroli w tej samej bazie co dane; wzorzec już stosowany na serwerze | brak graficznego podglądu przebiegu |
| Dagster (zasoby i kontrole zasobów) | rodowód danych, ponowienie fragmentu przebiegu | nowa usługa i baza metadanych; uzasadniona przy ponad ośmiu źródłach równolegle |
| Apache Airflow | dojrzały | ciężki dla jednego przebiegu tygodniowo |

**Decyzja.** Moduł `wydania` z maszyną stanów w tabeli `wydania.wydanie` (rozdz. 9.6).
Przejście na Dagster wraca pod rozstrzygnięcie po etapie 5 planu, gdy liczba źródeł
przekroczy osiem.

---

## 6. Struktura baz danych

### 6.1 Schematy i właścicielstwo

| Schemat | Baza składowa | Właściciel (rola zapisu) | Tabele kluczowe | Wierszy docelowo |
|---|---|---|---|---|
| `akty` | Baza 1 — akty prawne | `rola_akty` | `akt`, `akt_oznaczenie`, `akt_obowiazywanie`, `akt_wersja`, `jednostka`, `brzmienie`, `zmiana`, `tekst_zrodlowy` | 155 039 łańcuchów aktów, 222 774 wersje [dane z dysku]; jednostek rząd 1 mln [szacunek z 976 340, pomiar własny] |
| `orzecznictwo` | Baza 2 — orzecznictwo | `rola_orzecznictwo` | `orzeczenie`, `orzeczenie_tresc`, `orzeczenie_egzemplarz`, `teza`, `streszczenie` | 2 726 832 orzeczenia po duplikatach, 3 027 565 egzemplarzy [dane z dysku] |
| `interpretacje` | zbiór odrębny (nie orzeczenia) | `rola_orzecznictwo` | `interpretacja` | 198 254 [dane z dysku] |
| `komentarze` | Baza 3 — komentarze | `rola_komentarze` | `publikacja`, `komentarz` | 3 378 z 47 publikacji [dane z dysku] |
| `instytucje` | Baza 4 — instytucje | `rola_instytucje` | `instytucja`, `identyfikator`, `adres`, `wlasciwosc_rzeczowa`, `wlasciwosc_miejscowa` | 396 sądów, 2 191 wydziałów, 416 prokuratur, 2 481 kancelarii komorniczych, 10 074 wpisy właściwości [dane z dysku] |
| `powiazania` | szew między bazami i linie | `rola_powiazania` | `orzeczenie_przepis`, `orzeczenie_cytowanie`, `komentarz_przepis`, `orzeczenie_klucz`, `komentarz_klucz`, `linia`, `linia_orzeczenie`, `autorytet` | 17,4 mln · 6,4 mln · 15,3 mln [pomiar własny] |
| `klucze` | klucze wektora | `rola_klucze` | `klucz_wektora` | rząd 1 mln kluczy [szacunek] |
| `wyszukiwanie` | słownik pojęć i konfiguracja rankingu | `rola_wyszukiwanie` | `pojecie`, `waga` | — |
| `wydania` | proces aktualizacji | `rola_wydania` | `wydanie`, `wskaznik`, `zmiana_wiersza`, `kontrola`, `kwarantanna`, `horyzont` | — |
| `wspolne` | słowniki wspólne | `rola_wydania` | `galaz`, `dziedzina`, `klasyfikacja`, `organ`, `rodzaj_spraw`, `konfiguracja` | 10 gałęzi, 60 dziedzin [dane z dysku: `taksonomia-galezi-v2.json`] |

Schemat encji i relacji między bazami składowymi:

```
            instytucje.instytucja ◄───────────────┐
                    ▲                             │ sąd wydający
                    │ właściwość                  │
  akty.akt ──┬── akty.akt_obowiazywanie     orzecznictwo.orzeczenie ──── orzecznictwo.teza
     │       │          ▲ PERIOD                  │         │
     │       └── akty.jednostka ── akty.brzmienie │         └── orzecznictwo.orzeczenie_egzemplarz
     │                  │                         │
     │                  ▼                         ▼
     │     powiazania.orzeczenie_przepis ◄── (jednostka, orzeczenie)
     │     powiazania.orzeczenie_cytowanie ◄── (orzeczenie → orzeczenie)
     │     powiazania.komentarz_przepis ◄──── komentarze.komentarz
     │                  │
     └──► klucze.klucz_wektora (akt, numer artykułu) ◄── powiazania.orzeczenie_klucz
                        ▲                                   ◄── powiazania.komentarz_klucz
                        └── powiazania.linia ── powiazania.linia_orzeczenie
```

Legenda: `PERIOD` — klucz obcy czasowy PostgreSQL 18; każda strzałka to klucz obcy
wymuszony przez bazę.

### 6.2 Baza 1 — akty prawne

Model stoi na podziale FRBR stosowanym w legislation.gov.uk: akt jako utwór (Work),
wersja jako wyrażenie (Expression), plik jako postać (Manifestation) [źródło zewnętrzne:
[National Archives — Legislation API](https://cdn.nationalarchives.gov.uk/documents/cas-82049-presentation-notes.pdf)];
identyfikator zgodny z ontologią ELI [źródło zewnętrzne:
[ELI ontology](http://data.europa.eu/eli/ontology)].

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS ltree;

CREATE TABLE akty.akt (                                   -- utwór
  id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  eli                text NOT NULL UNIQUE
                     CHECK (eli ~ '^(DU|MP)/[0-9]{4}/[0-9]+$'),   -- akty lokalne: rozdz. 17
  adres_publikacyjny text NOT NULL,       -- „Dz.U. 1964 nr 16 poz. 93” — człon klucza wektora
  tytul_urzedowy     text NOT NULL,
  tytul_przedmiotowy text NOT NULL CHECK (char_length(tytul_przedmiotowy) BETWEEN 3 AND 100),
  rodzaj             text NOT NULL,       -- ustawa · rozporządzenie · obwieszczenie · akt lokalny
  organ_wydajacy     text,
  data_aktu          date,
  ogloszono          date
);

CREATE TABLE akty.akt_oznaczenie (
  akt_id     bigint NOT NULL REFERENCES akty.akt(id),
  oznaczenie text   NOT NULL,             -- KC · k.c. · WDU19640160093 · Kodeks cywilny
  rodzaj     text   NOT NULL CHECK (rodzaj IN ('skrot_urzedowy','skrot_potoczny','adres_isap',
                                               'nazwa_dopelniacz','tytul_wersalikami')),
  obowiazuje daterange NOT NULL DEFAULT '(,)',
  PRIMARY KEY (oznaczenie, rodzaj, obowiazuje WITHOUT OVERLAPS)  -- skrót nie wskaże dwóch aktów naraz
);

CREATE TABLE akty.akt_obowiazywanie (
  akt_id     bigint    NOT NULL REFERENCES akty.akt(id),
  obowiazuje daterange NOT NULL,
  stan_konca text      NOT NULL CHECK (stan_konca IN ('obowiazuje','uchylony','wygasl',
                                         'utracil_moc_wyrok_tk','koniec_nieustalony')),
  zrodlo_daty text     NOT NULL,          -- ELI:entryIntoForce · ELI:repealDate · krawędź uchylenia
  PRIMARY KEY (akt_id, obowiazuje WITHOUT OVERLAPS),
  CHECK (upper_inf(obowiazuje) = (stan_konca IN ('obowiazuje','koniec_nieustalony')))
);

CREATE TABLE akty.jednostka (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id         bigint NOT NULL REFERENCES akty.akt(id),
  sciezka        ltree  NOT NULL,           -- ksiega_3.tytul_6.art_415.par_1
  poziom         text   NOT NULL,
  numer_artykulu text   NOT NULL CHECK (numer_artykulu ~ '^[0-9]+[a-z]{0,2}[⁰¹²³⁴⁵⁶⁷⁸⁹]*$'),
  oznaczenie     text   NOT NULL,           -- „art. 22¹ § 1”
  tytul_redakcyjny text,                    -- tytuł nadany przez Danaco, nie urzędowy
  UNIQUE (akt_id, sciezka),
  UNIQUE (id, akt_id)                       -- cel klucza obcego złożonego z brzmienia
);
CREATE INDEX jednostka_sciezka ON akty.jednostka USING gist (sciezka);
CREATE INDEX jednostka_artykul ON akty.jednostka (akt_id, numer_artykulu);

CREATE TABLE akty.akt_wersja (               -- wyrażenie na poziomie aktu (konsolidacja)
  id          bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
  akt_id      bigint    NOT NULL REFERENCES akty.akt(id),
  obowiazuje  daterange NOT NULL,
  podstawa    text      NOT NULL CHECK (podstawa IN ('tekst_jednolity','nowelizacja','brzmienie_pierwotne')),
  eli_obwieszczenia text,                   -- DU/2026/236 dla tekstu jednolitego
  PRIMARY KEY (akt_id, obowiazuje WITHOUT OVERLAPS),
  FOREIGN KEY (akt_id, PERIOD obowiazuje)
    REFERENCES akty.akt_obowiazywanie (akt_id, PERIOD obowiazuje)
);

CREATE TABLE akty.tekst_zrodlowy (           -- postać (plik w strefie surowej)
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id      bigint NOT NULL REFERENCES akty.akt(id),
  postac      text   NOT NULL CHECK (postac IN ('U','T','H','O','W','MD_CC0','przepisany')),
  plik_sha256 bytea  NOT NULL UNIQUE,
  sciezka     text   NOT NULL,
  stan_na     date,                          -- data stanu prawnego tekstu jednolitego
  wady        text[] NOT NULL DEFAULT '{}',  -- zaslepka-html · tekst-bez-liter · zla-diakrytyka · strona-zapory
  CHECK (postac NOT IN ('U','T') OR stan_na IS NOT NULL)
);

CREATE TABLE akty.zmiana (                  -- zdarzenie nowelizacji
  id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_zmieniany_id   bigint NOT NULL REFERENCES akty.akt(id),
  akt_zmieniajacy_id bigint NOT NULL REFERENCES akty.akt(id),
  przepis_zmieniajacy text,                 -- „art. 1 pkt 12”
  wejscie_w_zycie    date,
  stosowanie_od      date,                  -- odroczone stosowanie (101 przypadków w raporcie kontroli)
  pewnosc            text NOT NULL CHECK (pewnosc IN ('wysoka','srednia','niska')),
  CHECK (akt_zmieniany_id <> akt_zmieniajacy_id)
);

CREATE TABLE akty.brzmienie (                -- wyrażenie na poziomie jednostki
  id           bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
  jednostka_id bigint    NOT NULL REFERENCES akty.jednostka(id),
  akt_id       bigint    NOT NULL,
  obowiazuje   daterange NOT NULL,
  tekst        text      NOT NULL,
  pochodzenie  text      NOT NULL CHECK (pochodzenie IN ('ujednolicony_U','jednolity_T',
                  'ogloszony_bez_zmian','odtworzony_zweryfikowany','odtworzony_niezweryfikowany')),
  kotwica_od   bigint REFERENCES akty.tekst_zrodlowy(id),   -- tekst jednolity A
  kotwica_do   bigint REFERENCES akty.tekst_zrodlowy(id),   -- tekst jednolity B potwierdzający
  zmiana_id    bigint REFERENCES akty.zmiana(id),
  skrot_tekstu bytea GENERATED ALWAYS AS (sha256(convert_to(tekst, 'UTF8'))) STORED,
  PRIMARY KEY (jednostka_id, obowiazuje WITHOUT OVERLAPS),
  FOREIGN KEY (jednostka_id, akt_id) REFERENCES akty.jednostka (id, akt_id),
  FOREIGN KEY (akt_id, PERIOD obowiazuje)
    REFERENCES akty.akt_obowiazywanie (akt_id, PERIOD obowiazuje),
  CHECK (pochodzenie <> 'odtworzony_zweryfikowany' OR kotwica_do IS NOT NULL)
);
```

Uwaga do klucza `brzmienie`: kolumna `id` zostaje identyfikatorem technicznym dla
powiązań, a klucz główny czasowy wymusza brak nakładania się okresów tej samej jednostki.
Klucz obcy złożony `(jednostka_id, akt_id)` nie pozwala przypiąć brzmienia do jednostki
innego aktu, a klucz obcy czasowy — do okresu, w którym akt nie obowiązywał. Plik
z wadą w kolumnie `akty.tekst_zrodlowy.wady` nie może być kotwicą; pilnuje tego kontrola
stagingu, bo warunek sięga do drugiej tabeli.

Trzy zapytania, dla których baza aktów istnieje:

```sql
-- brzmienie przepisu na dzień
SELECT b.tekst, b.pochodzenie
  FROM akty.brzmienie b
 WHERE b.jednostka_id = :jednostka AND b.obowiazuje @> DATE '2019-03-14';

-- droga od pierwszego brzmienia do aktualnego
SELECT lower(obowiazuje) AS od, upper(obowiazuje) AS do_, pochodzenie, zmiana_id
  FROM akty.brzmienie WHERE jednostka_id = :jednostka ORDER BY lower(obowiazuje);

-- porównanie dwóch wersji aktu: jednostki, których skrót tekstu się różni
SELECT j.oznaczenie, a.tekst AS przed, b.tekst AS po
  FROM akty.jednostka j
  LEFT JOIN akty.brzmienie a ON a.jednostka_id = j.id AND a.obowiazuje @> :data_a
  LEFT JOIN akty.brzmienie b ON b.jednostka_id = j.id AND b.obowiazuje @> :data_b
 WHERE j.akt_id = :akt AND a.skrot_tekstu IS DISTINCT FROM b.skrot_tekstu;
```

Porównanie na poziomie wyrazów liczy usługa w chwili żądania, bo dotyczy par brzmień
jednej jednostki (mediana 575 znaków [pomiar: PROJEKT-ARCHITEKTURY-BAZY]).

### 6.3 Baza 2 — orzecznictwo

```sql
CREATE TABLE orzecznictwo.orzeczenie (
  id               bigint PRIMARY KEY,       -- numer ewidencyjny DanacoLex bez przedrostka
  organ            text   NOT NULL REFERENCES wspolne.organ(kod),   -- SN · NSA · WSA · SA · SO · SR · TK · TSUE · KIO
  instytucja_id    bigint REFERENCES instytucje.instytucja(id),
  sad_konflikt     jsonb,                    -- dwie nazwy przy sprzecznych głosach (3 480 w raporcie)
  sygnatura        text   NOT NULL,
  sygnatura_norm   text   NOT NULL,
  kod_repertorium  text,
  rocznik_sygnatury smallint,
  data_orzeczenia  date,
  data_pewnosc     text   NOT NULL CHECK (data_pewnosc IN ('pewna','prawdopodobna','sporna','brak')),
  data_zrodlo      text   NOT NULL,          -- naglowek-tresci · portal · kolumna-zastana
  rodzaj           text   NOT NULL,
  czynnosc_nierozstrzygajaca boolean NOT NULL DEFAULT false,   -- 6 021 zarządzeń i wyciągów z protokołu
  ecli             text UNIQUE,
  grupa_tozsamosci bigint NOT NULL,          -- egzemplarze z różnych kanałów
  wiodacy          boolean NOT NULL,
  CHECK ((data_orzeczenia IS NULL) = (data_pewnosc = 'brak')),
  CHECK (data_orzeczenia IS NULL OR data_orzeczenia BETWEEN DATE '1918-01-01' AND DATE '2100-12-31'),
  CHECK (data_pewnosc <> 'pewna' OR rocznik_sygnatury IS NULL
         OR extract(year FROM data_orzeczenia) >= rocznik_sygnatury)   -- sprawa nie kończy się przed wpisaniem
);
CREATE UNIQUE INDEX orzeczenie_wiodacy ON orzecznictwo.orzeczenie (grupa_tozsamosci) WHERE wiodacy;
CREATE INDEX orzeczenie_sygnatura ON orzecznictwo.orzeczenie (sygnatura_norm, data_orzeczenia);

CREATE TABLE orzecznictwo.orzeczenie_tresc (
  orzeczenie_id bigint NOT NULL,
  organ         text   NOT NULL,
  tekst         text   NOT NULL,
  skrot_tresci  bytea  GENERATED ALWAYS AS (sha256(convert_to(tekst, 'UTF8'))) STORED,
  PRIMARY KEY (organ, orzeczenie_id),
  FOREIGN KEY (orzeczenie_id) REFERENCES orzecznictwo.orzeczenie(id)
) PARTITION BY LIST (organ);                  -- partycja WSA 1 802 498, NSA 445 968, SN 203 454 [dane z dysku]

CREATE TABLE orzecznictwo.orzeczenie_egzemplarz (
  orzeczenie_id  bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id),
  kanal          text   NOT NULL,           -- portal-ms · sn · standardyprawa · archiwum-danaco · cellar · ipo
  id_zrodlowe    text   NOT NULL,
  plik_sha256    bytea  NOT NULL,
  pobrano        timestamptz NOT NULL,
  PRIMARY KEY (kanal, id_zrodlowe)
);

CREATE TABLE orzecznictwo.teza (
  id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  orzeczenie_id   bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id),
  tresc           text   NOT NULL,
  postac          text   NOT NULL CHECK (postac IN ('teza','fragment_uzasadnienia','rozstrzygniecie')),
  pochodzenie     text   NOT NULL CHECK (pochodzenie IN ('urzedowa_portal','redakcyjna_zastana',
                                            'autoteza_model','ekspercka')),
  model           text,                      -- nazwa i skrót wag modelu wytwórczego
  wersja_polecenia text,
  wiernosc        real CHECK (wiernosc BETWEEN 0 AND 1),   -- kieruje do przeglądu, nie odrzuca (decyzja 27)
  stan_przegladu  text   NOT NULL CHECK (stan_przegladu IN ('automat','do_przegladu','zatwierdzona','odrzucona')),
  CHECK (postac <> 'teza' OR char_length(tresc) >= 40),
  CHECK (pochodzenie <> 'autoteza_model' OR (model IS NOT NULL AND wersja_polecenia IS NOT NULL)),
  UNIQUE (orzeczenie_id, pochodzenie, tresc)
);

CREATE TABLE orzecznictwo.streszczenie (     -- streszczenie eksperckie
  orzeczenie_id bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id),
  autor         text   NOT NULL,
  licencja      text   NOT NULL,
  tresc         text   NOT NULL,
  PRIMARY KEY (orzeczenie_id, autor)
);
```

Klasyfikacja tematyczna orzeczeń stoi w `wspolne.klasyfikacja` (gałąź i dziedzina,
pewność, źródło, jedna gałąź wiodąca wymuszona indeksem częściowym) — konstrukcja
przejęta z projektu zastanego. Źródła przypisania w kolejności pewności: kod repertorium
(98 % orzeczeń [dane z dysku]), wydział i właściwość rzeczowa, akty powołane,
klasyfikator modelu językowego dla dziedziny drugiego poziomu. Decyzja 24 obowiązuje
konstrukcyjnie: tabela `orzeczenie` nie ma kolumny ważności.

### 6.4 Baza 3 — komentarze

```sql
CREATE TABLE komentarze.publikacja (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tytul     text NOT NULL,
  autorzy   text[] NOT NULL,
  wydawca   text NOT NULL,
  wydanie   text NOT NULL,
  stan_prawny_na date NOT NULL,             -- data stanu prawnego wydania komentarza
  licencja  text NOT NULL,
  UNIQUE (tytul, wydanie)
);

CREATE TABLE komentarze.komentarz (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  publikacja_id  bigint NOT NULL REFERENCES komentarze.publikacja(id),
  oznaczenie     text   NOT NULL,          -- „Komentarz do art. 415”
  tresc          text   NOT NULL,
  pozycja        int    NOT NULL,
  UNIQUE (publikacja_id, pozycja)
);

CREATE TABLE powiazania.komentarz_przepis (
  komentarz_id  bigint NOT NULL REFERENCES komentarze.komentarz(id),
  jednostka_id  bigint NOT NULL REFERENCES akty.jednostka(id),
  brzmienie_id  bigint REFERENCES akty.brzmienie(id),   -- brzmienie z daty stanu prawnego wydania
  pewnosc       text   NOT NULL CHECK (pewnosc IN ('wysoka','srednia','propozycja')),
  PRIMARY KEY (komentarz_id, jednostka_id)
);
```

Przypięcie do brzmienia z daty stanu prawnego wydania rozwiązuje wadę 34 komentarzy
przy jednostkach uchylonych [dane z dysku: raport kontroli piśmiennictwa]: komentarz
stoi przy brzmieniu, które komentował, a interfejs pokazuje, że brzmienie nie obowiązuje.
Luki materiałowe (KSH, KRO, KP, KC art. 1–699, KPC art. 1–729 [dane z dysku]) nie są
wadą schematu.

### 6.5 Baza 4 — instytucje

```sql
CREATE TABLE instytucje.instytucja (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  rodzaj       text   NOT NULL CHECK (rodzaj IN ('sad','wydzial','prokuratura','kancelaria_komornicza',
                                             'urzad','organ_administracji','trybunal','inny')),
  nazwa        text   NOT NULL,
  nadrzedna_id bigint REFERENCES instytucje.instytucja(id),
  sciezka      ltree  NOT NULL,              -- apelacja.okreg.rejon.wydzial
  istnieje     daterange NOT NULL,
  UNIQUE (sciezka)
);

CREATE TABLE instytucje.identyfikator (
  instytucja_id bigint NOT NULL REFERENCES instytucje.instytucja(id),
  rodzaj  text NOT NULL CHECK (rodzaj IN ('kod_portalu_ms','krs','regon','nip','teryt','epuap','ecli_sad')),
  wartosc text NOT NULL,
  PRIMARY KEY (rodzaj, wartosc)
);

CREATE TABLE instytucje.adres (
  instytucja_id bigint NOT NULL REFERENCES instytucje.instytucja(id),
  obowiazuje    daterange NOT NULL,
  ulica text, numer text, kod_pocztowy text CHECK (kod_pocztowy ~ '^[0-9]{2}-[0-9]{3}$'),
  miejscowosc text NOT NULL, teryt_simc text, telefon text, email text,
  PRIMARY KEY (instytucja_id, obowiazuje WITHOUT OVERLAPS)
);

CREATE TABLE instytucje.wlasciwosc_rzeczowa (
  instytucja_id bigint NOT NULL REFERENCES instytucje.instytucja(id),
  rodzaj_spraw  text   NOT NULL REFERENCES wspolne.rodzaj_spraw(kod),     -- 26 pozycji słownika
  obowiazuje    daterange NOT NULL,
  PRIMARY KEY (instytucja_id, rodzaj_spraw, obowiazuje WITHOUT OVERLAPS)
);

CREATE TABLE instytucje.wlasciwosc_miejscowa (
  instytucja_id bigint NOT NULL REFERENCES instytucje.instytucja(id),
  obszar_teryt  text   NOT NULL,             -- gmina · miejscowość · ulica
  szczebel      text   NOT NULL CHECK (szczebel IN ('rejonowy','okregowy','apelacyjny','administracyjny')),
  rodzaj_spraw  text   NOT NULL REFERENCES wspolne.rodzaj_spraw(kod),
  obowiazuje    daterange NOT NULL,
  EXCLUDE USING gist (obszar_teryt WITH =, szczebel WITH =, rodzaj_spraw WITH =, obowiazuje WITH &&)
);
```

Ograniczenie wykluczające na właściwości miejscowej wymusza, że dla danego obszaru,
szczebla i rodzaju spraw w danym dniu właściwy jest jeden organ. 257 z 2 191 wydziałów
nie ma rodzaju spraw [dane z dysku: raport kontroli piśmiennictwa] — nie dostają wiersza
w `wlasciwosc_rzeczowa` i trafiają do kolejki przeglądu z powodem.

### 6.6 Powiązania, klucze wektora i linie

```sql
CREATE TABLE klucze.klucz_wektora (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id         bigint NOT NULL REFERENCES akty.akt(id),
  numer_artykulu text   NOT NULL,
  tekst_wejsciowy text  NOT NULL CHECK (char_length(tekst_wejsciowy) <= 160),
  model          text   NOT NULL,             -- 'bge-m3@' || skrót wag
  wariant_tytulu text   NOT NULL CHECK (wariant_tytulu IN ('przedmiotowy','urzedowy')),
  UNIQUE (akt_id, numer_artykulu, model)
);

CREATE TABLE powiazania.orzeczenie_przepis (
  orzeczenie_id bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id),
  jednostka_id  bigint NOT NULL REFERENCES akty.jednostka(id) ON DELETE RESTRICT,
  brzmienie_id  bigint REFERENCES akty.brzmienie(id),     -- brzmienie z daty orzeczenia, gdy ustalone
  surowy        text,
  zrodlo        text   NOT NULL CHECK (zrodlo IN ('portal-xlexlink','tekst','eureka','przypisanie',
                                                'teza','model')),
  pewnosc       real   NOT NULL CHECK (pewnosc BETWEEN 0 AND 1),
  PRIMARY KEY (orzeczenie_id, jednostka_id, zrodlo)
);

CREATE TABLE powiazania.orzeczenie_klucz (
  orzeczenie_id bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id),
  klucz_id      bigint NOT NULL REFERENCES klucze.klucz_wektora(id),
  swoistosc     real   NOT NULL,              -- ln(N / dokumentów przy kluczu)
  wiodacy       boolean NOT NULL DEFAULT false,
  PRIMARY KEY (orzeczenie_id, klucz_id)
);
CREATE UNIQUE INDEX orzeczenie_klucz_wiodacy ON powiazania.orzeczenie_klucz (orzeczenie_id) WHERE wiodacy;
CREATE INDEX orzeczenie_klucz_odwrotny ON powiazania.orzeczenie_klucz (klucz_id, swoistosc DESC);
-- komentarz_klucz ma tę samą budowę z kluczem obcym do komentarze.komentarz

CREATE TABLE powiazania.orzeczenie_cytowanie (
  zrodlo_id   bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id),
  cel_id      bigint REFERENCES orzecznictwo.orzeczenie(id),   -- NULL: cel nierozwiązany (23,0 %)
  cel_surowy  text   NOT NULL,
  wystapien   smallint NOT NULL CHECK (wystapien > 0),
  charakter   text   NOT NULL DEFAULT 'nieustalony'
              CHECK (charakter IN ('aprobata','odmienne','rozroznienie','powolanie_formalne','nieustalony')),
  pewnosc     real   NOT NULL CHECK (pewnosc BETWEEN 0 AND 1),
  kontekst    text,                            -- okno ±600 znaków wokół wzmianki
  CHECK (cel_id IS DISTINCT FROM zrodlo_id)
);
CREATE UNIQUE INDEX cytowanie_para ON powiazania.orzeczenie_cytowanie (zrodlo_id, cel_id) WHERE cel_id IS NOT NULL;
CREATE INDEX cytowanie_cel ON powiazania.orzeczenie_cytowanie (cel_id, charakter);

CREATE TABLE powiazania.linia (
  id               bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  zagadnienie      text   NOT NULL,
  teza_linii       text,
  klucz_id         bigint REFERENCES klucze.klucz_wektora(id),   -- przepis wiodący linii
  pochodzenie      text   NOT NULL CHECK (pochodzenie IN ('zastana','automatyczna','ekspercka')),
  stan             text   NOT NULL CHECK (stan IN ('kandydat','opublikowana','scalona')),
  scalona_do       bigint REFERENCES powiazania.linia(id),
  wersja_algorytmu text   NOT NULL,
  CHECK ((stan = 'scalona') = (scalona_do IS NOT NULL))
);

CREATE TABLE powiazania.linia_orzeczenie (
  linia_id      bigint NOT NULL REFERENCES powiazania.linia(id),
  orzeczenie_id bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id),
  rola          text   NOT NULL CHECK (rola IN ('wiodace','kontynuujace','odmienne','rozrozniajace')),
  poziom        smallint NOT NULL CHECK (poziom >= 0),
  autorytet     real   NOT NULL,
  trafnosc      real   NOT NULL,
  PRIMARY KEY (linia_id, orzeczenie_id),
  CHECK ((rola = 'wiodace') = (poziom = 0))
);
CREATE UNIQUE INDEX linia_jedno_wiodace ON powiazania.linia_orzeczenie (linia_id) WHERE rola = 'wiodace';

CREATE TABLE powiazania.autorytet (
  orzeczenie_id     bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(id),
  kontekst_klucz_id bigint REFERENCES klucze.klucz_wektora(id),   -- NULL: autorytet globalny
  cytowan           int    NOT NULL,
  cytowan_aprobata  int    NOT NULL,
  ppr               real   NOT NULL,
  wydanie_nr        int    NOT NULL REFERENCES wydania.wydanie(nr),
  UNIQUE NULLS NOT DISTINCT (orzeczenie_id, kontekst_klucz_id)
);
```

Linia nie ma stanu „wygaszona”: zmiana stanowiska sądów tworzy gałąź `odmienne` w tej
samej linii albo nową linię, a wcześniejsze orzeczenia pozostają pełnoprawne
(decyzja 24).

### 6.7 Wydania, kontrole i horyzont kompletności

```sql
CREATE TABLE wydania.wydanie (
  nr            int PRIMARY KEY,
  stan          text NOT NULL CHECK (stan IN ('w_budowie','kontrola','przeglad','gotowe',
                                             'opublikowane','wycofane','odrzucone')),
  odciecie      timestamptz NOT NULL,        -- koniec okna pobrania tygodnia
  opublikowano  timestamptz,
  wycofano      timestamptz,
  powod_wycofania text,
  raport        jsonb NOT NULL DEFAULT '{}',
  CHECK ((stan = 'wycofane') = (wycofano IS NOT NULL))
);

CREATE TABLE wydania.wskaznik (
  jeden   boolean PRIMARY KEY DEFAULT true CHECK (jeden),
  aktywne int NOT NULL REFERENCES wydania.wydanie(nr)
);

CREATE TABLE wydania.zmiana_wiersza (        -- obraz przed zmianą i po zmianie
  wydanie_nr int    NOT NULL REFERENCES wydania.wydanie(nr),
  tabela     regclass NOT NULL,
  klucz      jsonb  NOT NULL,
  operacja   char(1) NOT NULL CHECK (operacja IN ('I','U','D')),
  przed      jsonb,
  po         jsonb,
  CHECK ((operacja = 'I') = (przed IS NULL) AND (operacja = 'D') = (po IS NULL))
);

CREATE TABLE wydania.kontrola (
  wydanie_nr int  NOT NULL REFERENCES wydania.wydanie(nr),
  regula     text NOT NULL,
  poziom     text NOT NULL CHECK (poziom IN ('blokuje_pozycje','blokuje_zrodlo','ostrzezenie')),
  zrodlo     text NOT NULL,
  sprawdzonych int NOT NULL, naruszen int NOT NULL,
  probka     jsonb NOT NULL,
  PRIMARY KEY (wydanie_nr, regula, zrodlo)
);

CREATE TABLE wydania.kwarantanna (
  wydanie_nr int  NOT NULL REFERENCES wydania.wydanie(nr),
  zrodlo     text NOT NULL,
  id_zrodlowe text NOT NULL,
  regula     text NOT NULL,
  powod      text NOT NULL,
  stan       text NOT NULL CHECK (stan IN ('czeka','zwolniona','odrzucona')),
  PRIMARY KEY (wydanie_nr, zrodlo, id_zrodlowe, regula)
);

CREATE TABLE wydania.horyzont (               -- decyzja 25: horyzont kompletności przy gałęzi źródła
  zrodlo        text NOT NULL,
  organ         text NOT NULL,
  kompletne_do  date NOT NULL,
  stan_kanalu   text NOT NULL CHECK (stan_kanalu IN ('czynny','ograniczony','zamkniety','wygaszany')),
  wydanie_nr    int  NOT NULL REFERENCES wydania.wydanie(nr),
  uwagi         text,
  PRIMARY KEY (zrodlo, organ)
);
```

### 6.8 Ograniczenia a wady materiału

Tabela łączy konstrukcje schematu z wadami wykrytymi w raportach kontroli. Wada
odrzucona przez bazę trafia do kwarantanny z powodem, nie znika.

| Wada w materiale | Skala | Konstrukcja, która ją zatrzymuje |
|---|---:|---|
| Nakładające się okresy brzmień | 12 593 rekordy [dane z dysku: raport kontroli wersji] | `PRIMARY KEY (jednostka_id, obowiazuje WITHOUT OVERLAPS)` |
| Koniec okresu przed początkiem | 1 943 rekordy | typ `daterange` odrzuca zakres o dolnej granicy powyżej górnej |
| Brzmienie poza okresem obowiązywania aktu | 157 wersji z fałszywym pochodzeniem daty | `FOREIGN KEY (akt_id, PERIOD obowiazuje)` |
| Jeden skrót dla dwóch aktów | 308 pozycji rejestru [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | `PRIMARY KEY (oznaczenie, rodzaj, obowiazuje WITHOUT OVERLAPS)` |
| Spłaszczony indeks górny | 1 072 jednostki | `CHECK` wzorca numeru artykułu i `UNIQUE (akt_id, sciezka)` |
| Data „pewna” sprzeczna z rocznikiem sygnatury | 3 350, w tym 599 dowodliwie błędnych [dane z dysku: raport kontroli powszechnych] | `CHECK` rocznika sygnatury przy `data_pewnosc = 'pewna'` |
| Teza „brak”, „nietezowane” i rozstrzygnięcie jako teza | 3 592 i 13 385 [dane z dysku: raport kontroli piśmiennictwa] | `CHECK (postac <> 'teza' OR char_length(tresc) >= 40)` + kontrola słownikowa w stagingu |
| Duplikat identyfikatora tezy | 1 193 | `UNIQUE (orzeczenie_id, pochodzenie, tresc)` |
| Dwa egzemplarze tego samego orzeczenia jako dwa orzeczenia | 239–877 tys. [dane z dysku: zlecenie] | `grupa_tozsamosci` + unikalny egzemplarz wiodący |
| Autoteza bez śladu modelu | 19 657 autotez GPU z potwierdzonymi halucynacjami [dane z dysku] | `CHECK` wymagający modelu i wersji polecenia |
| Dwa organy właściwe dla jednego obszaru | nieznana [szacunek niemożliwy bez wczytania] | `EXCLUDE USING gist` na właściwości miejscowej |

---

## 7. Architektura indeksowania

### 7.1 Katalog indeksów

Każdy indeks należy do jednego magazynu i ma jednoznaczną drogę odtworzenia.

| Magazyn | Indeks | Zawartość | Rozmiar | Budowa od zera | Aktualizacja |
|---|---|---|---:|---:|---|
| PostgreSQL | klucze główne czasowe, GiST na `daterange` | brzmienia, obowiązywanie, właściwość | w rozmiarze tabel | przy wczytaniu | transakcja wydania |
| PostgreSQL | btree `sygnatura_norm, data_orzeczenia`, `eli`, `numer_artykulu` | tor adresowy | rząd 1,5 GB [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | minuty | transakcja wydania |
| PostgreSQL | GIN trygramowy na `sygnatura_norm` | sygnatura z błędem | rząd 0,3 GB [szacunek] | minuty | transakcja wydania |
| PostgreSQL | btree `orzeczenie_klucz (klucz_id, swoistosc DESC)` | rozwinięcie klucza w dokumenty | rząd 0,5 GB [szacunek z 1 320 MB dla 17,4 mln wierszy, pomiar: PROJEKT-ARCHITEKTURY-BAZY] | 10 s [pomiar: PROJEKT-ARCHITEKTURY-BAZY, indeksy powiązań 11,27 s] | transakcja wydania |
| PostgreSQL | btree `orzeczenie_cytowanie (cel_id, charakter)` | „kto cytuje” | rząd 0,3 GB [szacunek] | sekundy | transakcja wydania |
| OpenSearch | `orzeczenia` | egzemplarze wiodące: treść, metryka, klucze, gałęzie, autorytet | 36–54 GB [szacunek: 0,8–1,2 × rząd 45 GB tekstu UTF-8] | 1–4 h [szacunek] | dokumenty znakowane wydaniem |
| OpenSearch | `tezy` | tezy wszystkich postaci z pochodzeniem | rząd 1,5 GB [szacunek z 1,23 GB pliku `tezy-zebrane.jsonl`, dane z dysku] | minuty | j.w. |
| OpenSearch | `brzmienia` | tekst jednostki, tytuł redakcyjny, pole `date_range` okresu | 3–6 GB [szacunek z 1,18 mld znaków bieżących, pomiar: PROJEKT-ARCHITEKTURY-BAZY] | minuty | j.w. |
| OpenSearch | `komentarze` | fragmenty komentarzy z przypięciem | rząd 0,1 GB [szacunek] | sekundy | j.w. |
| OpenSearch | `instytucje` | nazwy, adresy, identyfikatory | rząd 0,05 GB [szacunek] | sekundy | j.w. |
| Qdrant | `klucze_przepisow` | rząd 1 mln kluczy: wektor gęsty 1 024 + rzadki BGE-M3 z tego samego tekstu wejściowego | rząd 6 GB dysku [szacunek z 5,8 GB/1 mln, pomiar: PROJEKT-ARCHITEKTURY-BAZY]; rząd 1 GB pamięci int8 | około 7 h CPU + 11 min zasilenia [szacunek z 40,0 wekt./s, pomiar własny, i 1 501 pkt/s, pomiar: PROJEKT-ARCHITEKTURY-BAZY] | nowe klucze tygodnia |
| PostgreSQL (wynik) | `powiazania.autorytet`, `linia_orzeczenie` | miary grafowe policzone | rząd 1 GB [szacunek] | minuty [szacunek z 3,88 s PageRank, pomiar własny] | przeliczenie w wydaniu |

**[DO WERYFIKACJI POMIAREM W ETAPIE 2]** Rozmiar i czas budowy indeksu `orzeczenia`
mierzy się na próbie 5 % orzeczeń przed zamówieniem sprzętu produkcyjnego. Szacunek
0,8–1,2 × tekst opiera się na założeniu przechowywania źródła dokumentu w kompresji
`best_compression` i trzech polach analizowanych.

### 7.2 Indeksy leksykalne i polszczyzna

Każde pole tekstowe ma trzy postacie, bo trzy rodzaje zapytań potrzebują trzech
dopasowań:

```json
{
  "settings": {
    "analysis": {
      "filter": {
        "oznaczenia_aktow": { "type": "synonym_graph", "synonyms_path": "analysis/oznaczenia_aktow.txt" },
        "pojecia_prawne":   { "type": "synonym_graph", "synonyms_path": "analysis/pojecia_prawne.txt" }
      },
      "analyzer": {
        "pl_temat":    { "tokenizer": "standard", "filter": ["lowercase", "polish_stem"] },
        "pl_temat_zap":{ "tokenizer": "standard", "filter": ["lowercase", "oznaczenia_aktow", "pojecia_prawne", "polish_stem"] },
        "pl_doslowny": { "tokenizer": "standard", "filter": ["lowercase"] },
        "pl_bez_ogonkow": { "tokenizer": "standard", "filter": ["lowercase", "asciifolding"] }
      }
    }
  },
  "mappings": {
    "properties": {
      "tresc": { "type": "text", "analyzer": "pl_temat", "search_analyzer": "pl_temat_zap",
                 "index_options": "offsets",
                 "fields": { "doslowny": { "type": "text", "analyzer": "pl_doslowny" },
                             "bez_ogonkow": { "type": "text", "analyzer": "pl_bez_ogonkow" } } },
      "sygnatura_norm": { "type": "keyword" },
      "klucze":         { "type": "long" },
      "klucz_wiodacy":  { "type": "long" },
      "galaz":          { "type": "keyword" },
      "organ":          { "type": "keyword" },
      "data_orzeczenia":{ "type": "date" },
      "autorytet":      { "type": "rank_feature" },
      "wydanie_od":     { "type": "integer" },
      "wydanie_do":     { "type": "integer" }
    }
  }
}
```

| Postać pola | Rozstrzyga | Przykład |
|---|---|---|
| temat (Stempel) | odmiana | „przedawnienia roszczeń” ↔ „przedawnienie roszczenia” |
| dosłowna | frazy, cytaty, przeczenia | „czyn niedozwolony” jako fraza |
| bez ogonków | zapytanie bez diakrytyki | „zasiedzenie nieruchomosci” |

Trzy mechanizmy wokół analizatora, każdy z uzasadnieniem z pomiaru:

| Mechanizm | Po co | Podstawa |
|---|---|---|
| Odtworzenie diakrytyki w zapytaniu przed analizą | zapytanie bez ogonków nie trafia w temat | jednoznaczność 98,88 % [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Test przeczeń w odbiorze indeksu: para „czyn dozwolony” / „czyn niedozwolony” i lista 500 przymiotników z przedrostkiem „nie” wziętych z tez | Hunspell zdejmował „nie” i mylił pojęcia przeciwstawne [pomiar: PROJEKT-ARCHITEKTURY-BAZY]; Stempel niezmierzony | warunek przyjęcia analizatora: zero pomyłek na liście |
| Słownik oznaczeń aktów jako synonimy zapytania (nie indeksu) | „k.c.”, „kodeksu cywilnego”, „WDU19640160093” → jedno pojęcie; zmiana słownika bez przebudowy indeksu | 1 974 postaci oznaczeń [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |

Wagi pól na starcie strojenia: `teza` 3,0 · `tytul_redakcyjny` 2,0 · `tresc` 1,0 ·
`tresc.doslowny` 1,5 dla fraz. Wagi leżą w `wspolne.konfiguracja` i stroi je zbiór
rozwojowy (rozdz. 12.2).

### 7.3 Kolekcja kluczy wektora

```json
{
  "vectors": { "gesty": { "size": 1024, "distance": "Cosine", "on_disk": true } },
  "sparse_vectors": { "rzadki": {} },
  "quantization_config": { "scalar": { "type": "int8", "always_ram": true } },
  "hnsw_config": { "m": 16, "ef_construct": 100 },
  "payload_indexes": ["akt_id", "galaz", "obowiazuje_dzis", "dokumentow", "wydanie_od", "wydanie_do"]
}
```

| Pole ładunku | Po co |
|---|---|
| `klucz_id` | złączenie z `powiazania.orzeczenie_klucz` |
| `akt_id`, `galaz` | filtr przy hipotezie przepisu z gałęzią |
| `obowiazuje_dzis` | preferencja przepisów obowiązujących przy zapytaniu o stan bieżący — bez usuwania uchylonych |
| `dokumentow` | liczba dokumentów przy kluczu — sygnał swoistości dla agenta |
| `wydanie_od`, `wydanie_do` | widoczność w wydaniu aktywnym |

Wektor rzadki BGE-M3 powstaje z tego samego tekstu wejściowego co gęsty i tym samym
przebiegiem modelu, więc mieści się w regule. Jego wkład w rozróżnienie numerów
artykułów (rozdz. 3.3) mierzy etap 2 planu — **[DO WERYFIKACJI POMIAREM]**.

Tekst wejściowy powstaje wyłącznie w module `klucze` z jednej funkcji; kontrola
wydania porównuje `tekst_wejsciowy` z wartością wyliczoną z `akty.akt` i `akty.jednostka`
i blokuje wydanie przy jakiejkolwiek różnicy.

### 7.4 Znakowanie wydaniem i spójność indeksów

System prawdy trzyma stan bieżący i dziennik zmian wydania. Indeksy pochodne trzymają
dokumenty znakowane numerem wydania. Zapytanie filtruje po wskaźniku wydania aktywnego.

```
filtr widoczności w OpenSearch i Qdrant:
  wydanie_od <= :aktywne  AND  (wydanie_do IS NULL OR wydanie_do > :aktywne)

dokument zmieniony w wydaniu N+1:
  stara postać:  wydanie_od = 7,   wydanie_do = N+1   → widoczna, dopóki aktywne = N
  nowa postać:   wydanie_od = N+1, wydanie_do = NULL  → ukryta, dopóki aktywne = N
```

| Stan | System prawdy | OpenSearch / Qdrant | Co widzi użytkownik |
|---|---|---|---|
| Przed publikacją | wydanie N | dokumenty N i ukryte N+1 | wydanie N |
| Transakcja publikacji | diff N+1 + wskaźnik = N+1 w jednym `COMMIT` | bez zmian | wydanie N+1 od chwili `COMMIT` |
| Wycofanie | diff odwrotny z `zmiana_wiersza` + wskaźnik = N w jednym `COMMIT` | bez zmian — filtr ukrywa N+1 i przywraca N | wydanie N |
| Sprzątanie po 2 wydaniach | — | fizyczne usunięcie postaci z `wydanie_do <= N−1` | bez zmian |

Kontrola spójności `spojnosc-indeksow` (rozdz. 9.3) porównuje przed publikacją liczbę
dokumentów widocznych w wydaniu N+1 w każdym indeksie z liczbą wierszy w systemie prawdy
i blokuje wydanie przy różnicy większej niż zero.

---

## 8. Architektura wyszukiwania semantycznego i agent AI

### 8.1 Dwa tryby

| Cecha | Tryb szybki | Tryb asystenta |
|---|---|---|
| Model językowy | brak | Claude Sonnet 5, eskalacja do Opus 5 |
| Dane poza serwerem | żadne | zapytanie po maskowaniu, do API w ZDR |
| Czas do pierwszego wyniku | p50 rząd 0,3 s na sprzęcie produkcyjnym [szacunek] | lista wstępna trybu szybkiego po rząd 0,5 s, odpowiedź końcowa 8–20 s [szacunek] |
| Wynik | lista do 10 pozycji z odcięciem kalibrowanym | do 5 pozycji z uzasadnieniem, cytatem i zastrzeżeniami |
| Rozumienie zapytania | parser adresu, słowniki, BM25 po przepisach | intencja, zagadnienie, hipotezy przepisów, pojęcia pokrewne |
| Koszt zmienny | energia i sprzęt | 0,076 USD na zapytanie [szacunek, rozdz. 8.7] |
| Przeznaczenie | adresy, sygnatury, sprawy objęte tajemnicą bez zgody na API | pytania opisowe i badanie zagadnienia |

### 8.2 Potok zapytania w trybie szybkim

```
 zapytanie
    │
    ▼
 1 normalizacja: Unicode, odtworzenie diakrytyki, rozwinięcie skrótów        < 1 ms
    │
    ├──► 2 parser adresu (sygnatura · art. N aktu · Dz.U. · ELI · ECLI · C-N/RR)
    │        │ trafienie jednoznaczne ──► odczyt po indeksie ──► WYNIK (zwarcie obwodu)   0,07 ms
    │        │ trafienie niejednoznaczne (art. 7 bez aktu) ──► lista aktów do wyboru
    ▼
 3 hipotezy przepisów
    ├── BM25 `brzmienia` (tytuł redakcyjny, tekst), top 20                    5–20 ms
    ├── wzmianki aktów w zapytaniu → słownik oznaczeń → klucz
    └── wzmianki niepewne → tekst w postaci kanonicznej → Qdrant `klucze_przepisow`
    │
    ▼
 4 rozwinięcie przepis → dokumenty: `orzeczenie_klucz`, `komentarz_klucz`, linie
    │
    ▼
 5 BM25 `orzeczenia` + `tezy`: (a) z filtrem kluczy hipotez, (b) bez filtru          20–80 ms
    │
    ▼
 6 fuzja RRF torów 3a · 5a · 5b + cechy z danych (rozdz. 8.4), top 50            < 5 ms
    │
    ▼
 7 model porządkujący par zapytanie–teza (GPU), top 50 → top 10              150–300 ms
    │
    ▼
 8 odcięcie kalibrowane (rozdz. 8.5), zwinięcie duplikatów grupy tożsamości
    │
    ▼
 WYNIK: pozycje + przepis, przez który dotarły + horyzont kompletności źródła
```

Legenda: czasy etapów 3, 5 i 7 to [szacunek] dla sprzętu produkcyjnego z rozdz. 13;
czas etapu 2 — [pomiar: PROJEKT-ARCHITEKTURY-BAZY]. Na serwerze bez GPU etap 7 jest
pomijany, bo 50 kandydatów kosztuje 30,18 s [pomiar własny].

### 8.3 Agent AI — pętla, narzędzia, budżety

Diagram sekwencji jednego pytania w trybie asystenta.

```
Prawnik          Usługa agenta              Model (Sonnet 5, ZDR)         Narzędzia bazy
   │                │                           │                             │
   ├─ pytanie ─────►│                           │                             │
   │                │ maskowanie danych         │                             │
   │                ├─ tryb szybki równolegle ───────────────────────────────►│
   │◄─ lista wstępna po rząd 0,5 s ───────────────────────────────────────────┤
   │                ├─ pytanie + narzędzia ────►│                             │
   │                │                           │ zagadnienie, gałąź, data    │
   │                │                           │ stanu, hipotezy przepisów   │
   │                │◄─ wywołania narzędzi ─────┤                             │
   │                ├─ równolegle ───────────────────────────────────────────►│
   │                │◄─ przepisy, brzmienia, kandydaci ───────────────────────┤
   │                ├─ wyniki narzędzi ────────►│                             │
   │                │                           │ ocena listy, odrzucenie     │
   │                │◄─ pogłębienie (≤ 6 rund) ─┤                             │
   │                ├─ kolejne wywołania ────────────────────────────────────►│
   │                │◄─ wyniki ───────────────────────────────────────────────┤
   │                ├─ wyniki narzędzi ────────►│                             │
   │                │◄─ odpowiedź JSON ─────────┤                             │
   │                │ weryfikator cytatów       │                             │
   │◄─ odpowiedź ───┤                           │                             │
```

Narzędzia udostępnione modelowi (definicje ścisłe, `strict: true`):

| Narzędzie | Wejście | Wyjście | Magazyn |
|---|---|---|---|
| `rozpoznaj_adres` | `tekst` | obiekty rozpoznane: przepis, orzeczenie, akt | PostgreSQL |
| `znajdz_przepisy` | `opis`, `galaz`, `data_stanu`, `limit ≤ 20` | jednostki z tytułem, fragmentem, liczbą dokumentów | OpenSearch `brzmienia` |
| `rozstrzygnij_przepis` | `nazwa_aktu`, `numer_artykulu` | `klucz_id`, akt, pewność, alternatywy | słownik + Qdrant |
| `pobierz_brzmienie` | `jednostka_id`, `data` | tekst, okres, pochodzenie tekstu | PostgreSQL |
| `szukaj_orzeczen` | `zapytanie`, `klucze[]`, `galaz`, `organy[]`, `od`, `do`, `limit ≤ 30` | kandydaci: sygnatura, organ, data, teza, fragment, autorytet | OpenSearch + PostgreSQL |
| `pobierz_fragmenty` | `orzeczenie_id`, `zapytanie`, `limit ≤ 5` | fragmenty z przesunięciami znaków | OpenSearch |
| `rozwin_cytowania` | `orzeczenie_id`, `kierunek`, `charakter` | orzeczenia cytujące albo cytowane z liczbą i charakterem | PostgreSQL |
| `pobierz_linie` | `klucz_id` albo `orzeczenie_id` | linie, rola orzeczenia, orzeczenie wiodące | PostgreSQL |
| `znajdz_instytucje` | `nazwa`, `obszar_teryt`, `rodzaj_spraw`, `data` | instytucje z właściwością | PostgreSQL + OpenSearch |
| `sprawdz_horyzont` | `zrodlo`, `organ` | data kompletności, stan kanału | PostgreSQL |

Definicja jednego narzędzia w postaci wymuszonej:

```json
{
  "name": "szukaj_orzeczen",
  "description": "Wyszukuje orzeczenia w wydaniu aktywnym. Zwraca najwyżej 30 kandydatów z tezą i fragmentem. Nie zwraca orzeczeń spoza bazy.",
  "strict": true,
  "input_schema": {
    "type": "object",
    "additionalProperties": false,
    "required": ["zapytanie", "klucze", "galaz", "organy", "od", "do", "limit"],
    "properties": {
      "zapytanie": { "type": "string" },
      "klucze":    { "type": "array", "items": { "type": "integer" } },
      "galaz":     { "type": ["string", "null"] },
      "organy":    { "type": "array", "items": { "type": "string" } },
      "od":        { "type": ["string", "null"], "format": "date" },
      "do":        { "type": ["string", "null"], "format": "date" },
      "limit":     { "type": "integer", "minimum": 1, "maximum": 30 }
    }
  }
}
```

Budżety i warunki stopu pętli:

| Parametr | Wartość | Uzasadnienie |
|---|---|---|
| Rund narzędzi | najwyżej 6 | powyżej sześciu rund czas przekracza 20 s [szacunek] |
| Kandydatów czytanych przez model | najwyżej 40 tez i 20 fragmentów | koszt wejścia w rozdz. 8.7 |
| Wysiłek (`effort`) | `medium` dla Sonnet 5, `high` przy eskalacji do Opus 5 | strojenie kosztu na zbiorze rozwojowym |
| Eskalacja do Opus 5 | pytanie wieloaktowe, międzyczasowe albo pusty wynik po 3 rundach | [DO WERYFIKACJI POMIAREM] w etapie 4 |
| Stop pozytywny | co najmniej jedna pozycja z oceną 3 i brak nowych kandydatów w ostatniej rundzie | „najmniejsza liczba wyników” |
| Stop negatywny | brak pozycji z oceną ≥ 2 po 6 rundach | odpowiedź „brak trafnego wyniku w bazie” z horyzontem źródeł |
| Obsługa odmowy modelu | `stop_reason: "refusal"` → powrót do wyniku trybu szybkiego z informacją | odmowa modelu nie może zostawić prawnika bez wyniku |

Kontrakt odpowiedzi (wyjście ustrukturyzowane):

```json
{
  "zagadnienie": "string",
  "stan_prawny_na": "YYYY-MM-DD",
  "wyniki": [
    { "rodzaj": "przepis|orzeczenie|komentarz|linia",
      "identyfikator": "string",
      "ocena": 2,
      "uzasadnienie": "string",
      "cytat": { "zrodlo_id": "string", "od_znaku": 0, "do_znaku": 0 } }
  ],
  "odrzucone_liczba": 0,
  "zastrzezenia": ["horyzont:WSA:2026-07-31", "brzmienie:odtworzony_niezweryfikowany"],
  "brak_wyniku_powod": null
}
```

Cytat jest wskazaniem przesunięć w tekście bazy, nie tekstem wpisanym przez model.
Usługa wstawia treść cytatu z bazy, więc model nie może przeinaczyć przytoczenia.

### 8.4 Ranking trafności

Ranking ma trzy piętra. Piętro wyższe wchodzi, gdy niższe nie rozstrzyga.

| Piętro | Mechanizm | Kiedy działa | Koszt |
|---|---|---|---|
| 1 · fuzja | RRF torów leksykalnych i hipotez przepisów + cechy z danych | zawsze | < 5 ms [szacunek] |
| 2 · model porządkujący | `bge-reranker-v2-m3` na parach zapytanie–teza, top 50 | tryb szybki na GPU | 525–604 ms/kandydat na CPU 6 wątków [pomiar własny]; na GPU [DO WERYFIKACJI POMIAREM] |
| 3 · ocena listy przez model językowy | Sonnet 5 czyta tezy i fragmenty top 40, nadaje ocenę 0–3 z uzasadnieniem | tryb asystenta | rozdz. 8.7 |

Wzór piętra pierwszego:

```
wynik(d) = Σ_t w_t / (60 + ranga_t(d))              — fuzja RRF po torach t
         + a1 · ln(1 + cytowan_w_kontekscie(d))    — autorytet kontekstowy (rozdz. 10)
         + a2 · ranga_organu(d)                    — uchwała 7 sędziów SN > SN > SA > SO > SR
         + a3 · swoistosc(klucz, przez który d)    — mało za art. 145 PPSA, dużo za art. 415 KC
         + a4 · [gałąź d = gałąź zapytania]
         + a5 · [d ma tezę postaci „teza”]
         − a6 · [czynność nierozstrzygająca]
```

| Cecha | Źródło | Uwaga |
|---|---|---|
| ranga BM25 w polach `teza`, `tresc`, `tresc.doslowny` | OpenSearch | trzy tory w fuzji |
| ranga hipotezy przepisu | agent albo BM25 `brzmienia` | tor czwarty |
| autorytet kontekstowy | `powiazania.autorytet` z `kontekst_klucz_id` | w art. 286 KK orzeczenie `III KK 181/10` ma 119 cytowań w kontekście i 5 970. miejsce globalnie [pomiar własny] |
| swoistość klucza | `orzeczenie_klucz.swoistosc` | przeciwdziała skutkowi czwartemu reguły |
| data orzeczenia | metryka | **nie jest karą za wiek** — decyzja 24; wchodzi wyłącznie jako preferencja jawnie wskazana w zapytaniu |
| sygnał aktualności wykładni | brzmienie z daty orzeczenia wobec brzmienia dziś | pokazany jako zastrzeżenie, nie obniża rangi |

Wagi `w_t` i `a1–a6` stroi się na zbiorze rozwojowym. Po zebraniu co najmniej 20 000
ocenionych par przewiduję zastąpienie wzoru uczonym modelem porządkowania (LambdaMART)
— **[DO DECYZJI OPERATORA]** zgoda na bibliotekę spoza rejestru (`lightgbm`).

### 8.5 Najmniejsza liczba wyników — odcięcie

Założenie strategiczne „jak najmniej wyników przy maksymalnej trafności” realizuje
odcięcie kalibrowane, nie stała długość listy.

```
dla każdej pozycji d na liście po piętrze 2 lub 3:
    p(d) = kalibracja(wynik(d))          — regresja izotoniczna na zbiorze rozwojowym
zwróć pozycje z p(d) >= τ, najwyżej 10 (tryb szybki) albo 5 (tryb asystenta)
jeśli żadna nie spełnia τ:
    zwróć „brak wyniku o wymaganej pewności” + 3 najlepsze pozycje oznaczone jako niepewne
τ dobiera się tak, by dolna granica precyzji na zbiorze rozwojowym wynosiła >= 0,99
```

| Parametr | Wartość początkowa | Strojenie |
|---|---|---|
| `τ` tryb szybki | 0,90 | zbiór rozwojowy orzeczniczy |
| `τ` tryb asystenta | ocena ≥ 2 nadana przez model i p(d) ≥ 0,80 | j.w. |
| Zwinięcie duplikatów | jedna pozycja na `grupa_tozsamosci` | 300 733 duplikatów oznaczonych [dane z dysku] |
| Wskaźnik odmowy | monitorowany; próg alarmowy 5 % zapytań ze znaną odpowiedzią | rozdz. 12.1 |

### 8.6 Weryfikacja odpowiedzi i poufność

Weryfikator deterministyczny działa po każdej odpowiedzi modelu:

| Kontrola | Reakcja przy niezgodności |
|---|---|
| Każdy `identyfikator` istnieje w wydaniu aktywnym | pozycja usunięta, ponowienie jednej rundy |
| Przesunięcia cytatu mieszczą się w tekście źródła | pozycja bez cytatu, zastrzeżenie |
| Przepis wskazany z datą: brzmienie istnieje dla tej daty | zastrzeżenie „brak brzmienia na dzień” |
| Brzmienie o pochodzeniu `odtworzony_niezweryfikowany` | zastrzeżenie obowiązkowe |
| Źródło z horyzontem kompletności wcześniejszym niż zakres pytania | zastrzeżenie z datą horyzontu (decyzja 25) |
| Sygnatura z tekstu uzasadnienia nieobecna w bazie | usunięta z odpowiedzi; zapis do kolejki pozyskania |

Zabezpieczenia poufności:

| Zabezpieczenie | Postać wiążąca |
|---|---|
| Maskowanie przed API | PESEL, NIP, REGON, numery ksiąg wieczystych, rachunki, adresy e-mail i telefony — wzorce; imiona i nazwiska — słownik imion i reguła wielkiej litery; zamiana na znaczniki `[OSOBA_1]` z odwróceniem po odpowiedzi |
| Umowa z dostawcą | ZDR dla organizacji API; modele objęte 30-dniową retencją (Fable 5.1) wyłączone z trybu asystenta |
| Dziennik zapytań | lokalnie, szyfrowany, retencja 90 dni [DO DECYZJI OPERATORA], bez treści zapytania w metrykach |
| Tryb poufny | wyłącznie tryb szybki albo lokalny model językowy na GPU produkcyjnym |
| Nasłuch usług | `127.0.0.1`, dostęp zewnętrzny przez bramę z uwierzytelnieniem |

### 8.7 Budżet czasu i kosztu zapytania

Założenia rachunku kosztu trybu asystenta [szacunek]: trzy wywołania modelu; stała część
polecenia i definicji narzędzi 6 000 tokenów w buforze podręcznym; wejścia kolejnych
wywołań 6 100, 11 700, 16 500 tokenów; wyjścia 600, 800, 1 200 tokenów. Ceny
[źródło zewnętrzne: [cennik Claude](https://platform.claude.com/docs/en/about-claude/pricing)].

| Model | Koszt jednego zapytania | 10 000 zapytań | Uwaga |
|---|---:|---:|---|
| Claude Sonnet 5 | 0,076 USD | 760 USD | rekomendowany domyślnie |
| Claude Opus 5 | 0,190 USD | 1 900 USD | eskalacja |
| Claude Haiku 4.5 | 0,038 USD | 380 USD | niezalecany do oceny listy — [DO WERYFIKACJI POMIAREM] |

Budżet czasu trybu szybkiego:

| Składnik | Serwer `danaco-server` (CPU) | Produkcja z GPU (rozdz. 13) |
|---|---:|---:|
| Normalizacja, parser | < 1 ms [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | < 1 ms |
| Wektor hipotezy przepisu | 64,9 ms mediana, 6 wątków [pomiar własny] | rząd 10 ms [szacunek] |
| Qdrant | 2,0 ms [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | 2 ms |
| Rozwinięcie klucza w dokumenty | 13,1 ms dla art. 415 KC [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | rząd 10 ms |
| BM25 przepisy i orzeczenia | [DO WERYFIKACJI POMIAREM] | 25–100 ms [szacunek] |
| Model porządkujący 50 kandydatów | 30,18 s [pomiar własny] — pomijany | 150–300 ms [szacunek] |
| **Razem** | **rząd 100–200 ms bez modelu porządkującego [szacunek]** | **rząd 0,3–0,5 s [szacunek]** |
| System zastany | 4,0–6,5 s [dane z dysku] | — |

---

## 9. Proces aktualizacji danych

### 9.1 ELT z wydaniem tygodniowym

**Rozstrzygnięcie: ELT.** Surowiec ładuje się do strefy roboczej PostgreSQL w postaci
bliskiej źródłu (kolumna `jsonb` + kolumny typowane), a przekształcenia wykonuje SQL
i Python w strefie roboczej. Uzasadnienie: kontrole z raportów działają na złączeniach
(data wobec sygnatury, cytowanie wobec daty celu, ELI wobec treści), a te wymagają
danych obok siebie; surowiec w strefie roboczej pozwala powtórzyć przekształcenie po
poprawce reguły bez ponownego pobrania.

```
POBRANIE CIĄGŁE              CIĘCIE TYGODNIOWE       STREFA ROBOCZA              SYSTEM PRAWDY
────────────────             ─────────────────       ──────────────              ─────────────
ELI changes/acts ─┐
Portal MS okna ───┤  strefa surowa:                  schemat stg_<nr>:           schematy baz
sn.pl (limit) ────┼─► pliki niezmienne ─► odcięcie ─► typowanie, tożsamość, ──►  diff + wskaźnik
CELLAR ───────────┤   SHA-256, metryka    nd 23:59    duplikaty, 22 kontrole,     w jednej
IPO TK ───────────┤   pobrania                        kwarantanna, przegląd,      transakcji
dostawy ręczne ───┘                                   kotwice, indeksy N+1
```

Pobieranie jest ciągłe, bo `sn.pl` stosuje limit kubełkowy z trwałą karą i odmowę
ukrytą w HTTP 200 [dane z dysku: `PRZEKAZANIE-SESJI.md`]; próba pobrania tygodnia
jednym przebiegiem wpycha kanał w tryb karny. Przetwarzanie jest tygodniowe, zgodnie
z punktem 3 zlecenia.

Wolumen tygodniowy, który proces musi obsłużyć:

| Źródło | Droga wykrycia zmian | Tygodniowo | Pochodzenie |
|---|---|---:|---|
| ELI Sejmu | `GET /eli/changes/acts?since=` | rząd 32 nowe pozycje Dz.U. + zmiany statusów | 1 202 pozycje Dz.U. 2026 w 37 tygodniach [dane z dysku: `PROJEKT-ARCHITEKTURY-BAZY.md`] |
| Portal Orzeczeń MS | okna miesięczne po dacie, nigdy przesunięcie globalne | rząd 359 | 18 671 w 2024 r. [dane z dysku: `ZRODLA-ORZECZNICTWO-POLSKIE.md`] |
| sn.pl | okna miesięczne, jeden proces | rząd 365 | 18 975 w 2024 r. [dane z dysku: j.w.] |
| CELLAR (TSUE) | SPARQL po dacie zmiany | rząd 30–60 [szacunek] | treść w tyle za metryką o miesiące [dane z dysku: `ZRODLA-ORZECZNICTWO-EUROPEJSKIE-I-TEZY.md`] |
| IPO TK | do zbudowania | rząd 5–10 [szacunek] | kanał niepozyskiwany [dane z dysku: zlecenie] |
| CBOSA (NSA, WSA) | brak drogi | 0 | zbiór zamrożony na 2 248 466 [dane z dysku] |
| Komentarze | dostawa Operatora | nieregularnie | — |
| **Razem orzeczeń** | | **rząd 750–800** [szacunek] | |

Przy średniej długości 14 266 znaków [pomiar: PROJEKT-ARCHITEKTURY-BAZY] tydzień wnosi
rząd 11 mln znaków treści orzeczeń [szacunek] — ułamek promila korpusu.

### 9.2 Kalendarz tygodnia

| Dzień i godzina | Stan wydania | Czynność | Czas |
|---|---|---|---:|
| nd 23:59 | — | odcięcie okna pobrania; horyzont tygodnia zapisany | — |
| pn 00:30 | `w_budowie` | import do `stg_<nr>`, typowanie, rozstrzygnięcie tożsamości aktów i orzeczeń | < 1 h [szacunek] |
| pn 01:30 | `kontrola` | 22 kontrole automatyczne, kwarantanna, kolejka przeglądu | < 1 h [szacunek] |
| pn 02:30 | `kontrola` | wektory nowych kluczy (rząd setek), dokumenty indeksów ze znakiem N+1, przeliczenie autorytetu | < 30 min [szacunek z 40 wekt./s i 3,88 s PageRank, pomiar własny] |
| pn 08:00 – śr 16:00 | `przeglad` | przegląd ręczny próby i kwarantanny (rozdz. 9.4) | praca redakcji |
| śr 16:00 | `przeglad` | zbiór adresowy i zbiór rozwojowy — regresja trafności | < 1 h [szacunek] |
| czw 06:00 | `gotowe` → `opublikowane` | transakcja publikacji, przełączenie wskaźnika | sekundy |
| czw – nd | `opublikowane` | okno obserwacji; wycofanie w sekundach | — |

### 9.3 Katalog kontroli automatycznych

Każda kontrola ma nazwę używaną w `wydania.kontrola.regula`, poziom i zakotwiczenie
w zmierzonej wadzie.

| Reguła | Warunek naruszenia | Poziom | Zmierzona wada |
|---|---|---|---|
| `zgodnosc-schematu-wiersza` | wiersz o innym zestawie pól niż schemat źródła | blokuje pozycję | 138 wierszy o 18 polach zamiast 20 [dane z dysku: raport kontroli treści aktów] |
| `tekst-bez-liter` | udział liter alfabetu poniżej 20 % | blokuje pozycję | 93 akty z plikiem-śmieciem jako najlepszym tekstem [j.w.] |
| `strona-zapory` | odpowiedź poniżej 10 kB z frazą „support ID” | blokuje pozycję | 14 plików po 6 164 B [j.w.] |
| `tresc-szczatkowa` | plik 0 B, HTML < 3 000 B, treść < 500 znaków, uszkodzone kodowanie | blokuje pozycję | 2,5 % plików HTML ELI [dane z dysku: `ZRODLA-AKTY-ELI-SEJM.md`]; 135 352 kadłubki, 714 uszkodzeń kodowania [dane z dysku: `METRYKA-orzeczenia-wykaz.json`] |
| `eli-zgodne-z-trescia` | tytuł z treści pliku niezgodny z rejestrem; obwieszczenie niezwinięte do aktu | blokuje pozycję | 46 rekordów pod `DU/1992/85`; 538 rekordów pod ELI obwieszczeń [dane z dysku: raport kontroli wersji] |
| `okres-obowiazywania` | nakładka, koniec przed początkiem, brzmienie poza okresem aktu | blokuje pozycję | 12 593 · 1 943 · 157 [j.w.] |
| `kolizja-indeksu-gornego` | powtórzona trójka (akt, jednostka, wersja) | blokuje jednostkę | 2 135 trójek, 1 072 jednostki [j.w.] |
| `data-wobec-rocznika-sygnatury` | rok daty mniejszy niż rocznik sygnatury | odbiera etykietę `pewna`, kieruje do przeglądu | kolumna 1,21 %, treść 6,77 %, Portal 0,35 % dat niemożliwych [dane z dysku: raport kontroli powszechnych] |
| `data-niemozliwa` | data spoza kalendarza | blokuje pozycję | 13 dat w rangach orzeczeń, w tym `2014-02-29` [pomiar własny] |
| `cytowanie-w-przyszlosc` | data orzeczenia cytującego wcześniejsza niż cytowanego | kieruje do przeglądu daty albo celu | 1,88 % krawędzi, 19 713 o ponad rok [pomiar własny] |
| `dopasowanie-innej-sygnatury` | dopasowanie do pozycji Portalu o innym numerze wydziału | odrzuca dopasowanie | 959 rekordów [dane z dysku: raport kontroli powszechnych] |
| `konflikt-sadu` | dwa źródła wskazują różne sądy | wypełnia `sad_konflikt`, przegląd | 3 480 rekordów [j.w.] |
| `teza-pusta-lub-rozstrzygniecie` | treść ze słownika „brak · nietezowane · bez tezy · nie tezowano · nie tezowane” albo < 40 znaków | postać `rozstrzygniecie`, kolejka Auto-Tez | 3 592 i 13 385 [dane z dysku: raport kontroli piśmiennictwa] |
| `teza-doslowny-fragment` | teza występuje w treści słowo w słowo | postać `fragment_uzasadnienia` | 747 362 w bazie zastanej; 35,3 % próby zbioru `eureka` [j.w.] |
| `duplikat-miedzy-kanalami` | ta sama sygnatura, data i sąd albo identyczna treść po normalizacji | grupa tożsamości | 300 733 oznaczonych [dane z dysku]; 239–877 tys. w WSA i NSA [dane z dysku: zlecenie] |
| `przypiecie-do-jednostki-uchylonej` | komentarz przy jednostce bez brzmienia na datę wydania | przypięcie do brzmienia z daty stanu prawnego | 34 komentarze [dane z dysku: raport kontroli piśmiennictwa] |
| `kod-repertorium-wielkosc-liter` | kod rozpoznany dopiero po zrównaniu wielkości liter | blokuje przypisanie gałęzi | 245 orzeczeń `Zs` przypisanych do gałęzi karnej, 368 ogółem [j.w.] |
| `wydzial-bez-rodzaju-spraw` | wydział bez rodzaju spraw | przegląd | 257 z 2 191 [j.w.] |
| `wolumen-tygodnia` | liczba nowych pozycji źródła poza przedziałem p10–p90 z 12 tygodni | blokuje źródło | luka okna `2020-03` w indeksie Portalu [dane z dysku: raport naprawy powszechnych] |
| `kotwica-wersji` | odtworzenie od tekstu jednolitego A nie daje tekstu jednolitego B | odbiera pochodzenie `odtworzony_zweryfikowany` | 69 % plików U bez odnośnika nowelizacyjnego [dane z dysku: zlecenie] |
| `regresja-trafnosci` | zbiór adresowy < 100 % pozycji rozpoznanych albo spadek precyzji na zbiorze rozwojowym > 0,5 pkt proc. | blokuje wydanie | rozdz. 12 |
| `spojnosc-indeksow` | liczba dokumentów wydania w indeksie ≠ liczba wierszy w systemie prawdy | blokuje wydanie | rozdz. 7.4 |

**Reguła kwarantanny źródła.** Gdy pozycje zablokowane przekraczają 5 % tygodniowego
przyrostu źródła, całe źródło tego tygodnia czeka, a pozostałe źródła się publikują.
Wydanie jako całość blokują wyłącznie dwie ostatnie reguły.

### 9.4 Walidacja ręczna

| Przedmiot | Próba | Kto | Kryterium przyjęcia |
|---|---|---|---|
| Nowe orzeczenia | 50 na źródło na tydzień | redaktor | najwyżej 1 błąd metryki (data, sąd, sygnatura, kompletność treści) |
| Zmiany aktów z listy 300 najczęściej powoływanych | 100 % | redaktor prawnik | zgodność z tekstem urzędowym |
| Brzmienia `odtworzony_niezweryfikowany` | 20 na tydzień | redaktor prawnik | brak rozbieżności merytorycznej |
| Auto-Tezy | 2 % tygodniowego przyrostu + 100 % z wiernością poniżej progu | prawnik | teza oddaje istotę rozstrzygnięcia, bez zdań nieobecnych w orzeczeniu |
| Kwarantanna | 100 % | redaktor | zwolnienie albo odrzucenie z powodem |
| Nowe linie w stanie `kandydat` | 20 najczęściej odwiedzanych przepisów | prawnik | orzeczenie wiodące i kierunek linii |

Moc planu próby 50 pozycji z dopuszczeniem 1 błędu [szacunek: rachunek dwumianowy]:
partia z 2 % wad przechodzi z prawdopodobieństwem 73,6 %, z 5 % — 27,9 %, z 10 % — 3,4 %.
Plan wychwytuje zatem partię z wadą systemową (≥ 10 %), a nie pojedyncze usterki — te
wychwytują kontrole automatyczne.

### 9.5 Weryfikacja powiązań i kotwice wersji

| Powiązanie | Weryfikacja strukturalna | Weryfikacja merytoryczna |
|---|---|---|
| orzeczenie–przepis | klucz obcy do jednostki; akt rozstrzygnięty przez oznaczenie z okresem obowiązywania | brzmienie z daty orzeczenia istnieje; próba 50 powiązań ze źródła `tekst` na tydzień |
| orzeczenie–orzeczenie | klucz obcy celu; cel nierozwiązany z `cel_surowy` | kontrola `cytowanie-w-przyszlosc`; cel z sygnaturą wieloznaczną dostaje pewność < 0,5 |
| komentarz–przepis | klucz obcy do jednostki i brzmienia | kontrola `przypiecie-do-jednostki-uchylonej` |
| linia–orzeczenie | klucz obcy; jedno orzeczenie wiodące | rozdz. 10.5 |
| brzmienie–akt | klucz obcy czasowy `PERIOD` | kotwica wersji |

Kotwica wersji to test porównania tekstów jednolitych, z którego wynika pochodzenie
brzmienia:

```
dla aktu z tekstami jednolitymi T_A (stan na a) i T_B (stan na b), a < b:
    R = zastosuj(T_A, zmiany z okresu (a, b] w kolejności wejścia w życie)
    dla każdej jednostki j:
        jeśli normalizuj(R[j]) == normalizuj(T_B[j]):
            brzmienia j z okresu (a, b] → pochodzenie = odtworzony_zweryfikowany
        w przeciwnym razie:
            brzmienia j z okresu (a, b] → pochodzenie = odtworzony_niezweryfikowany
normalizuj: jednolite spacje, cudzysłowy, myślniki, indeksy górne, numeracja odnośników
```

### 9.6 Publikacja i wycofanie

Maszyna stanów wydania:

```
             ┌──────────────┐
             │  w_budowie   │
             └──────┬───────┘
                    ▼
             ┌──────────────┐  reguła blokująca wydanie   ┌──────────────┐
             │   kontrola   ├────────────────────────────►│  odrzucone   │
             └──────┬───────┘                             └──────────────┘
                    ▼                                             ▲
             ┌──────────────┐  regresja trafności                 │
             │   przeglad   ├─────────────────────────────────────┘
             └──────┬───────┘
                    ▼
             ┌──────────────┐
             │    gotowe    │
             └──────┬───────┘
                    ▼  transakcja publikacji
             ┌──────────────┐  wycofanie (diff odwrotny)  ┌──────────────┐
             │ opublikowane ├────────────────────────────►│   wycofane   │
             └──────────────┘                             └──────────────┘
```

Transakcja publikacji:

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT wydania.zastosuj_diff(:nr);          -- wstawienia i zmiany ze stg_<nr>, obraz przed do zmiana_wiersza
UPDATE wydania.wydanie SET stan = 'opublikowane', opublikowano = now() WHERE nr = :nr AND stan = 'gotowe';
UPDATE wydania.wskaznik SET aktywne = :nr;
UPDATE wydania.horyzont h SET kompletne_do = s.kompletne_do, wydanie_nr = :nr
  FROM stg_horyzont s WHERE (h.zrodlo, h.organ) = (s.zrodlo, s.organ);
COMMIT;
```

Poziomy wycofania:

| Zakres | Postępowanie | Czas |
|---|---|---:|
| Pojedyncza pozycja | pozycja do kwarantanny w następnym wydaniu | tydzień albo wydanie nadzwyczajne |
| Całe wydanie | `wydania.wycofaj(:nr)`: diff odwrotny z `zmiana_wiersza` + wskaźnik = N w jednej transakcji; indeksy bez zmian | sekundy [szacunek: tydzień zmienia rząd tysięcy wierszy] |
| Uszkodzenie systemu prawdy | odtworzenie do punktu w czasie z kopii podstawowej i dziennika zapisu | rząd 15–20 min dla 40 GB [szacunek z odczytu 3,8 GB/s, pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Utrata indeksu | migawka OpenSearch/Qdrant + dokumenty wydań od migawki | rząd 1 h [szacunek] |
| Utrata indeksu bez migawki | przebudowa z systemu prawdy | 1–4 h OpenSearch, 7 h kluczy [szacunek] |

### 9.7 Auto-Tezy na vGPU

Auto-Tezy są przebiegiem wsadowym na materiale jawnym, poza drogą zapytania. Zakres
w kolejności pilności:

| Zakres | Pozycji | Pochodzenie liczby |
|---|---:|---|
| 1 · tezy Portalu do ponownego wytworzenia: „brak/nietezowane” i rozstrzygnięcia < 40 znaków | 16 977 | [dane z dysku: zlecenie, 3 592 + 13 385; możliwa część wspólna] |
| 2 · SN, TK, SA, SO, SR, TSUE bez tezy użytkowej (priorytet z decyzji 6) | rząd 0,6 mln [szacunek] | — |
| 3 · NSA i WSA bez tezy użytkowej | rząd 1,8 mln [szacunek] | — |
| **Razem bez tezy użytkowej** | **rząd 2,42 mln** | [szacunek: 2 726 832 orzeczenia − rząd 309 tys. tez użytkowych] |

Przebieg jednego orzeczenia:

```
treść ──► przycięcie do sentencji i części „Sąd zważył” (najwyżej 24 000 znaków)
      ──► model otwarty na vGPU: teza ≤ 600 znaków + wskazanie akapitów źródłowych (JSON)
      ──► kontrola wierności: wspólne pojęcia i przepisy tezy z akapitami źródłowymi
      ──► wierność ≥ próg: stan `automat` · poniżej progu: `do_przegladu` (decyzja 27)
      ──► próba 2 %: ocena Claude Sonnet 5 (Batch) + ocena prawnika
```

Rachunek kosztu [szacunek]: 1 token ≈ 3 znaki polszczyzny; wejście = 14 266 znaków / 3
+ 1 000 tokenów polecenia; wyjście 500 tokenów; vGPU L40S 1,09 USD/h w chmurze
społecznościowej, około dwukrotnie drożej w chmurze bezpiecznej [źródło zewnętrzne:
[RunPod — przegląd cen](https://www.runpod.io/product/cloud-gpus)]; wydajność wypełniania
kontekstu 8 000 tokenów/s i dekodowania zbiorczego 1 500 tokenów/s na kartę.

| Wariant | Zakres 1 (16 977) | Całość (rząd 2,42 mln) |
|---|---:|---:|
| Tokeny wejścia / wyjścia | 97,7 mln / 8,5 mln | 13,9 mld / 1,21 mld |
| vGPU L40S, model 11B — GPU-godziny | 5 | 708 |
| vGPU L40S — koszt społecznościowy / bezpieczny | rząd 5 / 11 USD | rząd 770 / 1 540 USD |
| Czas przy 4 kartach | rząd 1,3 h | rząd 7,4 doby |
| Claude Haiku 4.5, Batch | 70 USD | 9 989 USD |
| Claude Sonnet 5, Batch | 140 USD | 19 978 USD |
| Claude Opus 5, Batch | 350 USD | 49 945 USD |

Rekomendacja: zakres 1 w wariancie pilotażowym równolegle na vGPU (model otwarty)
i Claude Sonnet 5 Batch, ocena ślepa 300 par przez prawników; zwycięzca obsługuje
zakresy 2 i 3. Materiał orzeczeń jest jawny, więc wariant API nie narusza poufności.
Kontrola z 06.09.2026 wykazała halucynacje w autotezach GPU [dane z dysku] — dlatego
próba ocen prawniczych jest obowiązkowa dla każdej wersji modelu i polecenia.

---

## 10. Model budowy linii orzeczniczych

### 10.1 Definicja operacyjna linii

**Linia orzecznicza** to zbiór orzeczeń rozstrzygających to samo zagadnienie prawne na
tle tego samego przepisu albo zespołu przepisów, powiązanych cytowaniami o charakterze
aprobaty lub kontynuacji, z jednym orzeczeniem wiodącym. Stanowisko przeciwne w tym samym
zagadnieniu tworzy gałąź `odmienne` tej linii.

Kryteria ze zlecenia i miara, która je realizuje:

| Kryterium zlecenia | Miara | Tabela |
|---|---|---|
| liczba cytowań | `cytowan` — liczba orzeczeń cytujących, w kontekście przepisu i globalnie | `powiazania.autorytet` |
| częstotliwość cytowania sygnatur | `wystapien` — liczba wzmianek w orzeczeniu cytującym; cytowania na rok | `powiazania.orzeczenie_cytowanie` |
| kierunek powiązań | skierowana krawędź cytowania + `charakter` (aprobata, odmienne, rozróżnienie, powołanie formalne) | `powiazania.orzeczenie_cytowanie` |
| siła wpływu na kolejne rozstrzygnięcia | personalizowany PageRank w podgrafie przepisu, udział aprobaty, ranga organów cytujących | `powiazania.autorytet` |

### 10.2 Pomiar grafu cytowań

Graf z wyciągu bazy zastanej [pomiar własny, `m4_wynik.json`]:

| Miara | Wartość |
|---|---:|
| Wierszy cytowań | 6 400 764 |
| Krawędzi z rozwiązanym celem | 4 928 528 |
| Krawędzi bez celu (`cel_id` pusty) | 1 472 236 (23,0 %) |
| Orzeczeń cytowanych / cytujących | 534 453 / 1 463 264 |
| Stopień wejściowy: mediana / p90 / p99 / maksimum | 2 / 14 / 131 / 10 217 |
| Orzeczeń cytowanych co najmniej 10 razy / 100 razy | 71 809 / 7 613 |
| Krawędzi „w przyszłość” (cytujące starsze niż cytowane) | 1,88 %; 19 713 o ponad rok |
| PageRank globalny: czas / iteracje | 3,88 s / 96 |

Dwa ustalenia z pomiaru zmieniają model linii.

**Pierwsze — autorytet globalny wynosi orzeczenia cytowane przekrojowo i artefakty.**
Najczęściej cytowane są orzeczenia i uchwały NSA, każde powoływane w ponad 8 tysiącach
orzeczeń: `GZ 71/04` (10 217 cytowań), `II FPS 8/09` (10 107),
`I OPS 10/09` (9 535), `II GPS 1/16` (8 737) [pomiar własny]; ich przedmiotu pomiar nie
ustala.
PageRank globalny umieszcza w pierwszej dziesiątce `III SA 1287/02` z dwoma cytowaniami
i `IV SA/Wa 1724/05` z siedmioma [pomiar własny] — to znany artefakt łańcuchów
cytowań prowadzących do wierzchołków bez wyjścia. Autorytet globalny nie może
porządkować linii.

**Drugie — autorytet w kontekście przepisu wydobywa orzeczenia merytorycznie
wiodące.** Podgraf cytowań orzeczeń powołujących dany artykuł [pomiar własny,
`m6_wynik.json`]:

| Przepis | Orzeczeń w podgrafie | Czołówka w kontekście (cytowań w kontekście / globalnie / miejsce globalne) |
|---|---:|---|
| art. 415 KC | 20 092 | `I CK 131/03` (530 / 2 398 / 36) · `III CZP 49/07` (510 / 6 538 / 5) · `III CZP 32/03` (420 / 1 317 / 137) · `III CZP 68/01` (384 / 1 349 / 132) |
| art. 286 KK | 22 021 | `I KZP 36/04` (191 / 541 / 728) · `II OPS 4/09` (150 / 641 / 537) · `I KZP 2/22` (145 / 1 606 / 84) · `III KK 181/10` (119 / 121 / 5 970) |
| art. 86 UPTU | 42 629 | `II FPS 8/09` (1 015 / 10 107 / 2) · `I FSK 1029/07` (759 / 856 / 318) · `I FSK 1700/07` (698 / 766 / 396) · `I FPS 9/10` (635 / 687 / 484) |

Orzeczenie `III KK 181/10` stoi w kontekście oszustwa na czwartym miejscu, a globalnie na
5 970. Obecność uchwały NSA `II OPS 4/09` w kontekście art. 286 KK wskazuje na cytowanie
formalne albo błędne rozstrzygnięcie sygnatury. `II FPS 8/09` jest drugim co do liczby
cytowań orzeczeniem całego grafu; bez klasyfikacji charakteru cytowania nie da się
rozstrzygnąć, czy jego pierwsze miejsce w kontekście VAT wynika z treści, czy z powołań
formalnych. Dlatego klasyfikacja charakteru cytowania jest krokiem obowiązkowym.

### 10.3 Potok budowy

```
 1 rozstrzygnięcie celów cytowań      sygnatura_norm + organ z kodu repertorium + data celu
   (1 472 236 bez celu)               ≤ data cytującego; wieloznaczne → kandydaci z pewnością
            │
            ▼
 2 okno kontekstu wzmianki            ±600 znaków wokół sygnatury w treści cytującego
            │
            ▼
 3 charakter cytowania                model na vGPU albo Claude Haiku 4.5 Batch:
                                      aprobata · odmienne · rozróżnienie · powołanie formalne
            │
            ▼
 4 podgrafy przepisów                 dla każdego klucza z ≥ 20 orzeczeniami: orzeczenia
                                      powołujące + cytowane przez nie
            │
            ▼
 5 autorytet kontekstowy              cytowania w kontekście, cytowania z aprobatą,
                                      PPR ze skokiem na orzeczenia powołujące przepis
            │
            ▼
 6 wspólnoty zagadnień                Leiden na grafie siły powiązania (rozdz. 10.4) w podgrafie
                                      [źródło zewnętrzne: Traag i in., Scientific Reports 2019]
            │
            ▼
 7 linia: orzeczenie wiodące,         poziomy z drogi aprobaty; gałąź „odmienne”;
   poziomy, gałęzie                   zagadnienie i teza linii z tez orzeczeń wiodących (model)
            │
            ▼
 8 walidacja i publikacja             kandydaci → przegląd (rozdz. 9.4) → opublikowana
```

Wybór miar opiera się na praktyce badań sieci precedensów: miary centralności (w tym
wynik autorytetu i koncentratora) lepiej niż surowa liczba cytowań przewidują przyszłe
powoływanie orzeczenia [źródło zewnętrzne: [Fowler i in., Political Analysis 2007](https://ideas.repec.org/a/cup/polals/v15y2007i03p324-346_00.html)];
klasyfikację charakteru cytowania stosują cytatory komercyjne (Shepard's, KeyCite)
[źródło zewnętrzne: [LexisNexis — Shepard's Signals](https://supportcenter.lexisnexis.com/app/answers/answer_view/a_id/1088155/~/shepards-signals-and-analysis)].
Wspólnoty wykrywa algorytm Leiden, który gwarantuje spójne wspólnoty w odróżnieniu od
Louvain [źródło zewnętrzne: [Traag, Waltman, van Eck 2019](https://www.nature.com/articles/s41598-019-41695-z)].

Koszt kroku 3 [szacunek]: 4 928 528 krawędzi × (400 tokenów okna + 300 polecenia)
+ 20 tokenów wyjścia = 3,55 mld tokenów wejścia. Claude Haiku 4.5 Batch: rząd 2 021 USD;
vGPU L40S: rząd 141 GPU-godzin, czyli rząd 154 USD w chmurze społecznościowej. Zawężenie
do podgrafów przepisów z co najmniej 20 orzeczeniami zmniejsza zakres —
**[DO WERYFIKACJI POMIAREM]** udział krawędzi w takich podgrafach.

### 10.4 Siła powiązania i hierarchia

Siła powiązania dwóch orzeczeń `a` i `b` (symetryzowana dla wykrywania wspólnot,
skierowana dla hierarchii):

```
siła(a, b) = c1 · Σ wystapien(a→b) · waga(charakter)      waga: aprobata 1,0 · rozróżnienie 0,5
                                                              odmienne 0,3 · formalne 0,1
           + c2 · współcytowanie(a, b)                     ile orzeczeń cytuje oba
           + c3 · sprzężenie(a, b)                         ile wspólnych orzeczeń cytują oba
           + c4 · Σ_k∈K(a)∩K(b) swoistość(k) / Σ_k∈K(a)∪K(b) swoistość(k)
                                                          wspólne przepisy ważone swoistością
           + c5 · podobieństwo leksykalne tez(a, b)        BM25 teza a → teza b, znormalizowane
```

Współczynniki `c1–c5` stroi zbiór linii (rozdz. 12.2). Człon `c4` korzysta ze swoistości
kluczy, więc wspólny art. 145 PPSA prawie nic nie wnosi, a wspólny art. 415 KC wnosi dużo.

Hierarchia linii — porządek wynika z autorytetu i trafności, nie z chronologii:

```
autorytet_w_linii(d) = PPR(d; skok na orzeczenia linii)
                     · (1 + ranga_organu(d)) · (0,5 + 0,5 · udział_aprobaty(d))
trafność(d)          = podobieństwo tezy d do tezy linii (BM25, znormalizowane)

poziom 0: orzeczenie wiodące = argmax autorytet_w_linii(d) · trafność(d)
poziom k: orzeczenia, których najkrótsza droga krawędzi aprobaty do wiodącego ma długość k
w obrębie poziomu: malejąco po siła(d, wiodące) · autorytet_w_linii(d)
gałąź „odmienne”: orzeczenia z krawędzią charakteru odmienne do członków linii, z własnym
                  orzeczeniem wiodącym i tym samym porządkiem
data orzeczenia: atrybut wyświetlany, nigdy kryterium porządku
```

Co widzi użytkownik po wybraniu orzeczenia:

| Element widoku | Źródło | Porządek |
|---|---|---|
| Orzeczenia cytujące | `orzeczenie_cytowanie WHERE cel_id = :id` | charakter (aprobata najpierw), potem autorytet cytującego |
| Jak często cytowane | liczba cytujących, wzmianek, cytowań na rok, podział na organy | — |
| Najsilniej powiązane | `siła(:id, b)` dla b w linii i w podgrafie przepisu | malejąco po sile |
| Linie, do których należy | `linia_orzeczenie` | rola i poziom |
| Orzeczenia cytowane | `orzeczenie_cytowanie WHERE zrodlo_id = :id` | autorytet kontekstowy |
| Sygnał aktualności wykładni | brzmienie przepisu z daty orzeczenia wobec brzmienia dziś | zastrzeżenie, bez obniżenia rangi |

### 10.5 Utrzymanie i walidacja

| Czynność | Częstotliwość | Czas |
|---|---|---:|
| Rozstrzygnięcie celów i charakter cytowań nowych orzeczeń | wydanie tygodniowe | rząd 800 orzeczeń × 6 cytowań [szacunek] — minuty |
| Autorytet kontekstowy i PPR | wydanie tygodniowe | sekundy do minut [szacunek z 3,88 s i 8,5 s, pomiar własny] |
| Dołączenie nowych orzeczeń do linii istniejących | wydanie tygodniowe | najwyższa siła powiązania z członkami linii |
| Pełne przeliczenie wspólnot Leiden | raz w miesiącu | [DO WERYFIKACJI POMIAREM] |
| Scalenie linii o wspólnym orzeczeniu wiodącym | przy przeliczeniu | stan `scalona`, odsyłacz `scalona_do` |

Walidacja wobec zbioru zastanego: 1 115 linii, z czego 7 009 przypięć orzeczeń
rozwiązanych (4 581 z pewnością wysoką) i 118 linii bez orzeczeń [dane z dysku: raport
naprawy piśmiennictwa]. Miary odbioru:

| Miara | Definicja | Próg |
|---|---|---|
| Pokrycie członkostwa | udział przypięć zastanych o pewności wysokiej, które trafiają do linii automatycznej tego samego przepisu | [DO DECYZJI OPERATORA] po pilotażu na 100 liniach |
| Zgodność orzeczenia wiodącego | orzeczenie wiodące linii zastanej jest w pierwszej trójce linii automatycznej | j.w. |
| Ocena prawnicza | 100 linii automatycznych ocenionych: zagadnienie, wiodące, kierunek | ≥ 90 % ocen „poprawna” [szacunek celu] |

---

## 11. Odpowiedzi na 12 pytań

**1. Jaki silnik bazodanowy jest optymalny.** PostgreSQL 18 jako system prawdy, bo jako
jedyny z rozważanych wymusza konstrukcją brak nakładania się wersji (`WITHOUT OVERLAPS`),
zgodność brzmienia z okresem obowiązywania aktu (`FOREIGN KEY … PERIOD`) i integralność
17,4 mln powiązań kluczami obcymi; obok niego dwa indeksy pochodne: OpenSearch dla
wyszukiwania leksykalnego z BM25 i polską morfologią oraz Qdrant dla około miliona kluczy
wektora. Rozdz. 5.

**2. Jedna baza czy architektura wielu baz.** Wiele baz logicznych w jednym klastrze
fizycznym: pięć baz składowych jako schematy z osobnymi rolami zapisu, osobnymi
przebiegami wczytania i osobnymi indeksami wyszukiwania, połączone wyłącznie przez schemat
`powiazania`. Osobne klastry odrzucam, bo klucz obcy przez granicę bazy jest niemożliwy,
a złączenie przez `postgres_fdw` kosztuje +63 % [pomiar: PROJEKT-ARCHITEKTURY-BAZY].
Rozdz. 4.2 i 6.1.

**3. Jak przechowywać relacje między aktami, orzeczeniami i komentarzami.** Jako tabele
powiązań w schemacie `powiazania` z kluczami obcymi do jednostki redakcyjnej (nie do
skrótu aktu), z brzmieniem z daty orzeczenia albo daty stanu prawnego komentarza,
ze źródłem i pewnością w kluczu, oraz jako tabele kluczy dokumentu (`orzeczenie_klucz`,
`komentarz_klucz`) ze swoistością przepisu. Cytowania między orzeczeniami niosą charakter
cytowania i okno kontekstu. Rozdz. 6.6.

**4. Jak realizować indeksowanie.** Trzy klasy indeksów o jednoznacznym właścicielu:
relacyjne w PostgreSQL (adresy, zakresy dat, rozwinięcie klucza w dokumenty), leksykalne
w OpenSearch (treść, tezy, brzmienia, komentarze w trzech postaciach pola: temat,
dosłowna, bez ogonków) i wektorowe w Qdrant (klucze przepisów według reguły z punktu 6);
indeksy pochodne są znakowane numerem wydania i odtwarzalne w całości z systemu prawdy.
Rozdz. 7.

**5. Jak realizować wyszukiwanie semantyczne.** Przy regule z punktu 6 wektor nie niesie
treści dokumentu, więc znaczenie realizuje łańcuch: agent AI rozkłada pytanie na
zagadnienie, pojęcia i hipotezy przepisów, wektor klucza zakotwicza hipotezę w istniejącym
przepisie, graf powiązań rozwija przepis w dokumenty, a model porządkujący i agent oceniają
znaczeniową zgodność tez i fragmentów z pytaniem. Pomiar uzasadnia ten podział: wektor
klucza trafia właściwy artykuł z opisu w 1,0–1,25 % przypadków, tor leksykalny po treści
w 85 % [pomiar własny]. Rozdz. 3.9 i 8.

**6. Jak realizować wyszukiwanie hybrydowe.** Fuzją odwrotnej rangi (RRF) czterech torów:
BM25 z filtrem kluczy hipotez, BM25 bez filtru, BM25 po tezach i tor hipotez przepisów
(parser, słownik, wektor klucza), uzupełnioną cechami z danych — autorytetem kontekstowym,
rangą organu, swoistością klucza i zgodnością gałęzi; trafienie adresowe zwiera obwód
i idzie na pierwsze miejsce bez fuzji. Rozdz. 8.2 i 8.4.

**7. Jak realizować rankingi trafności.** Trzy piętra: fuzja RRF z cechami z danych,
model porządkujący par zapytanie–teza na GPU dla top 50 i ocena listy przez model językowy
w trybie asystenta; wynik końcowy przechodzi odcięcie kalibrowane dobrane tak, by dolna
granica precyzji na zbiorze rozwojowym wynosiła co najmniej 0,99, a wiek orzeczenia nie
obniża rangi (decyzja 24). Rozdz. 8.4 i 8.5.

**8. Jak realizować wersjonowanie aktów prawnych.** Model FRBR: akt jako utwór, wersja
aktu i brzmienie jednostki jako wyrażenie z okresem `daterange`, plik jako postać;
klucz główny czasowy wyklucza nakładki, klucz obcy czasowy wiąże brzmienie z okresem
obowiązywania aktu, a kolumna pochodzenia mówi, czy tekst jest urzędowy (U, T), ogłoszony
bez zmian, odtworzony i potwierdzony kotwicą, czy odtworzony bez potwierdzenia.
Porównanie wersji i droga od pierwszego do aktualnego brzmienia to zapytania po okresie.
Rozdz. 6.2 i 9.5.

**9. Jak realizować budowę linii orzeczniczych.** Automatycznie z grafu cytowań: rozstrzygnięcie
celów, klasyfikacja charakteru cytowania, podgrafy przepisów, autorytet kontekstowy
(PPR ze skokiem na orzeczenia powołujące przepis), wspólnoty Leiden na grafie siły
powiązania, hierarchia od orzeczenia wiodącego po drogach aprobaty. Pomiar pokazał, że
autorytet globalny jest nieużyteczny (artefakty z 2–7 cytowaniami w czołówce), a kontekstowy
wydobywa orzeczenia merytorycznie wiodące [pomiar własny]. Rozdz. 10.

**10. Jak realizować aktualizacje tygodniowe.** Pobieranie ciągłe do strefy surowej,
odcięcie w niedzielę, ELT do strefy roboczej w poniedziałek, 22 kontrole automatyczne
z kwarantanną per źródło, przegląd ręczny próby do środy, publikacja w czwartek jedną
transakcją przełączającą wskaźnik wydania, wycofanie diffem odwrotnym w sekundach.
Rozdz. 9.

**11. Jak zapewnić skalowalność dla zbioru ponad 100 GB.** Przez rozdzielenie ciężarów:
system prawdy rzędu 40 GB [szacunek z 24 GB treści orzeczeń, pomiar: PROJEKT-ARCHITEKTURY-BAZY]
z partycjonowaniem treści po organie, indeks leksykalny rzędu 36–54 GB [szacunek]
w shardach po 15–25 GB skalowany węzłami i replikami, przestrzeń wektorowa ograniczona
regułą do rzędu 1 mln punktów niezależnie od liczby dokumentów, obliczenia grafowe
wsadowe (PageRank całości 3,88 s [pomiar własny]). Przyrost tygodniowy rzędu 800 orzeczeń
[szacunek] nie zmienia tych proporcji przez lata. Rozdz. 7.1 i 13.

**12. Jak zapewnić dalszą rozbudowę bez przebudowy całej architektury.** Przez cztery
punkty rozszerzeń zapisane w konstrukcji: nowe źródło to nowy łącznik pozyskania
z kontrolami w katalogu, nowa baza składowa (akty lokalne, ETPCz, wzory pism) to nowy
schemat, nowy indeks i nowe tabele w `powiazania` bez zmian w bazach istniejących,
nowy model wektora to nowa wartość kolumny `model` w `klucz_wektora` i nowa kolekcja
przełączana wydaniem, nowe narzędzie agenta to nowa definicja w rejestrze narzędzi.
Widoki `api_*` są kontraktem modułów, więc zmiana tabeli wewnętrznej nie przenosi się
na konsumentów. Rozdz. 4.2.

---

## 12. Próg 99 % — definicja, pomiar, osiągalność

### 12.1 Co dokładnie znaczy próg

Próg 99 % w tej architekturze jest **precyzją wyniku zwróconego**, liczoną osobno
dla czterech klas zapytań, ocenianą przez panel prawników na zamrożonym zbiorze
testowym i deklarowaną wyłącznie wtedy, gdy **dolna granica jednostronnego 95 %
przedziału ufności** wynosi co najmniej 0,99.

| Element definicji | Rozstrzygnięcie |
|---|---|
| Metryka główna | precyzja wyniku zwróconego: `Σ_q liczba(d ∈ R_q : ocena ≥ 2) / Σ_q liczba(R_q)`, gdzie `R_q` to pozycje zwrócone na zapytanie `q` po zapytaniach z niepustym wynikiem |
| Poziom | cztery poziomy liczone osobno: przepis, dokument (orzeczenie, komentarz), brzmienie na dzień, odpowiedź agenta |
| Głębokość | wszystkie pozycje zwrócone po odcięciu: najwyżej 10 w trybie szybkim, najwyżej 5 w trybie asystenta |
| Skala oceny | 0 nieistotna · 1 styczna (dziedzina tak, zagadnienie nie) · 2 istotna (dotyczy zagadnienia, użyteczna w argumentacji) · 3 kluczowa (rozstrzyga zagadnienie albo jest przepisem właściwym) |
| Zbiór | zamrożona część testowa zbioru kontrolnego (rozdz. 12.2), niedostępna przy strojeniu |
| Kto ocenia | panel praktykujących prawników (adwokaci, radcy prawni) z przydziałem wg gałęzi; dwie niezależne oceny, trzecia rozstrzyga rozbieżność; oceniający nie wie, który wariant systemu dał wynik |
| Przedział ufności | Clopper–Pearson dla liczby błędów; bootstrap po zapytaniach dla efektu skupień |
| Poziom odpowiedzi agenta | odpowiedź trafna = wszystkie pozycje ocenione ≥ 2 i uzasadnienie bez twierdzenia sprzecznego z tekstem; raportowany jako „odsetek odpowiedzi bez błędu” |

Metryka główna jest podatna na grę: system zwracający jedną pewną pozycję albo odmawiający
odpowiedzi ma wysoką precyzję. Dlatego deklaracja progu wymaga jednoczesnego spełnienia
metryk ochronnych:

| Metryka ochronna | Definicja | Warunek deklaracji |
|---|---|---|
| Kompletność kluczowa | `Σ_q liczba(d ∈ R_q : ocena = 3) / Σ_q liczba(d ∈ Pula_q : ocena = 3)` | raportowana obok progu; cel [DO DECYZJI OPERATORA] |
| Wskaźnik odpowiedzi pustej | udział zapytań z co najmniej jedną pozycją kluczową w puli, na które system nie zwrócił nic | ≤ 5 % |
| Wierność cytatów | udział cytatów, których przesunięcia wskazują tekst istniejący w bazie | 100 % (kontrola maszynowa, nie próba) |
| Dokładność adresowa | zapytania adresowe rozpoznane i rozwiązane na właściwy obiekt | ≥ 99,9 % na zbiorze adresowym |
| `recall@10` dla ciągłości z systemem zastanym | na puli ocenionej | raportowany; porównanie z 0,528–0,613 [dane z dysku] **nie jest porównaniem tego samego zbioru** |

### 12.2 Zbiór kontrolny

| Część | Liczebność | Jak powstaje | Ocena | Podział rozwojowy / testowy |
|---|---:|---|---|---|
| Zbiór adresowy | 12 000 | generowany z bazy: sygnatury w 4 zapisach (`III CZP 34/20`, `III CZP 34/2020`, `IIICZP34/20`, `sygn. akt III CZP 34/20`), przepisy w 5 zapisach (`art. 22¹ k.c.`, `art. 22(1) KC`, `art. 22^1 KC`, `art. 22¹ kodeksu cywilnego`, `art. 22¹ Dz.U. 1964 nr 16 poz. 93`), adresy Dz.U., ECLI, numery spraw TSUE | maszynowa | 30 / 70 |
| Zbiór przepisowy | 1 000 zapytań | prawnicy panelu: 10 gałęzi × 100 opisów zagadnień, bez numerów przepisów | prawnicza, pula głębokości 10 | 30 / 70 |
| Zbiór orzeczniczy | 1 200 zapytań | 10 gałęzi × 3 rodzaje (zagadnienie prawne, stan faktyczny, poszukiwanie argumentu) × 40 | prawnicza, pula głębokości 20 | 30 / 70 |
| Zbiór czasowy | 2 000 par (jednostka, data) + 200 ręcznie | pary z kotwic tekstów jednolitych; 200 dat między tekstami jednolitymi | maszynowa + prawnicza | 30 / 70 |
| Zbiór linii | 1 115 linii zastanych + 100 ocenionych | linie zastane jako zbiór pomocniczy; 100 linii automatycznych oceniają prawnicy | maszynowa + prawnicza | 30 / 70 |

Zasady zbioru, każda przeciw znanemu mechanizmowi zawyżenia:

| Zasada | Mechanizm, któremu zapobiega |
|---|---|
| Zapytania piszą prawnicy spoza zespołu budującego system | zapytania dopasowane do wiedzy o systemie |
| Pula oceniana powstaje z co najmniej czterech wariantów: tryb szybki, tryb asystenta, BM25 bez modelu, wariant z wyłączonym grafem; gdy Operator ma licencje — także LEX i Legalis | ocena wyłącznie tego, co system sam znalazł |
| Część testowa zamrożona, zmieniana w 20 % raz na kwartał; nigdy w poleceniach agenta ani w strojeniu wag | przeuczenie na zbiorze testowym |
| Zapytania adresowe generowane z bazy liczą się wyłącznie do dokładności adresowej | zawyżenie precyzji łatwymi zapytaniami |
| Wynik raportowany osobno dla każdej klasy i gałęzi | ukrycie słabej gałęzi w średniej |
| Ocena modelem językowym wyłącznie jako selekcja wstępna, nigdy jako ocena rozstrzygająca | model oceniający własny rodzaj błędów jako trafne |

### 12.3 Liczebność próby

Ile ocenionych pozycji trzeba, żeby dolna granica jednostronnego 95 % przedziału
Clopper–Pearsona wynosiła co najmniej 0,99 [pomiar własny, `m3_wynik.json`]:

| Dopuszczonych błędów w próbie | 0 | 1 | 2 | 3 | 5 | 10 |
|---|---:|---:|---:|---:|---:|---:|
| Minimalna liczba ocenionych pozycji | 299 | 473 | 628 | 773 | 1 049 | 1 693 |

Dolna granica przy obserwowanej precyzji [pomiar własny]:

| Ocenionych pozycji | obserwowane 99,0 % | obserwowane 99,5 % | obserwowane 99,8 % |
|---:|---:|---:|---:|
| 500 | 97,91 % | 98,75 % | 99,05 % |
| 1 000 | 98,31 % | 98,95 % | 99,37 % |
| 2 000 | 98,55 % | 99,15 % | 99,54 % |
| 5 000 | 98,74 % | 99,30 % | 99,66 % |

Trzy wnioski wiążące:

1. **System o rzeczywistej precyzji dokładnie 99 % nigdy nie wykaże progu** — dolna
   granica jest zawsze poniżej wartości obserwowanej. Deklaracja wymaga precyzji
   rzeczywistej rzędu 99,5–99,8 %.
2. **Pozycje w obrębie zapytania są skorelowane.** Efekt skupień przy 5 pozycjach
   na zapytanie wynosi 1,4 dla korelacji 0,1 i 2,2 dla korelacji 0,3 [pomiar własny].
   Dla deklaracji przy 10 błędach potrzeba zatem rząd 2 400–3 700 ocenionych pozycji
   [szacunek: 1 693 × 1,4–2,2].
3. **Deklaracja na klasę zapytań wymaga tej liczby w każdej klasie**, nie łącznie.
   Część testowa zbiorów przepisowego i orzeczniczego (700 + 840 zapytań) daje przy
   średnio 4 pozycjach rząd 6 100 pozycji łącznie [szacunek] — wystarcza dla dwóch klas,
   nie wystarcza dla deklaracji w każdej z 10 gałęzi osobno.

### 12.4 Protokół oceny

```
 1 wytyczne oceny (definicje 0–3 z przykładami w każdej gałęzi)
        │
        ▼
 2 kalibracja panelu: 100 zapytań ocenianych przez wszystkich; kappa Cohena ≥ 0,70
        │          jeśli < 0,70 → poprawa wytycznych i powtórzenie
        ▼
 3 pule wyników z ≥ 4 wariantów, kolejność losowa, bez oznaczenia wariantu
        │
        ▼
 4 dwie niezależne oceny każdej pozycji; rozbieżność ≥ 2 stopni albo 1↔2 → ocena rozjemcy
        │
        ▼
 5 zamrożenie ocen z wersją zbioru i wersją wytycznych
        │
        ▼
 6 bieg systemu na części testowej (wydanie produkcyjne, bez strojenia)
        │
        ▼
 7 pozycje zwrócone spoza puli → ocena uzupełniająca tym samym protokołem
        │
        ▼
 8 raport: precyzja, dolna granica, metryki ochronne, per klasa i gałąź, kappa
```

Zmienność ocen trafności między oceniającymi jest zjawiskiem udokumentowanym; rankingi
systemów bywają na nią odporne, ale wartości bezwzględne nie [źródło zewnętrzne:
[Voorhees, Information Processing & Management 2000](https://www.nist.gov/publications/variations-relevance-judgments-and-measurement-retrieval-effectiveness)].
Próg 99 % jest wartością bezwzględną, więc protokół wymaga kalibracji panelu i rozjemcy.

Koszt pracy panelu przy pierwszym zbudowaniu [szacunek]: zbiór orzeczniczy 1 200 zapytań
× 20 pozycji puli × 2 oceny × 1,5 min = 1 200 h; zbiór przepisowy 1 000 × 10 × 2 × 1 min
= 333 h; razem rząd 1 500 h pracy prawniczej. Odnowienie kwartalne 20 % — rząd 300 h.

### 12.5 Ocena osiągalności

Punkt odniesienia rynkowego: w pierwszej prerejestrowanej ocenie narzędzi AI do
badań prawniczych Lexis+ AI udzielał odpowiedzi poprawnej w 65 % pytań i halucynował
w około 17 %, Westlaw AI-Assisted Research — 42 % i około 33 % [źródło zewnętrzne:
[Magesh i in., Journal of Empirical Legal Studies 2025](https://onlinelibrary.wiley.com/doi/full/10.1111/jels.12413)].
Źródła przejrzane w tej pracy nie podają dla żadnego systemu wyniku 99 % z podstawą
pomiarową.

| Klasa zapytań | Czy 99 % precyzji jest osiągalne | Warunek | Pewność oceny |
|---|---|---|---|
| Adresowe (sygnatura, art. N aktu, Dz.U.) | **tak, konstrukcyjnie** | słownik oznaczeń, zwarcie obwodu, kontrola `kolizja-indeksu-gornego` | wysoka — mierzalne maszynowo na 12 000 zapytań |
| Brzmienie na dzień | **tak dla okresów z tekstem urzędowym (U, T)**; dla okresów odtworzonych wyłącznie z zastrzeżeniem pochodzenia | odpowiedź z poprawnym zastrzeżeniem liczy się jako trafna; brzmienie odtworzone bez zastrzeżenia — jako błąd | średnia — zależy od udziału kotwic |
| Przepisowe (które przepisy regulują zagadnienie) | **prawdopodobnie tak dla precyzji przy 1–3 pozycjach**, nie dla kompletności | agent + odcięcie + odpowiedź pusta dozwolona | niska — brak pomiaru; [DO WERYFIKACJI POMIAREM] w etapie 4 |
| Orzecznicze (orzeczenia do zagadnienia) | **niepewne**; wymaga precyzji rzeczywistej ≥ 99,5 % przy wyniku do 5 pozycji | ocena listy przez model, weryfikator, odcięcie konserwatywne; kompletność kluczowa zauważalnie niższa niż precyzja | niska — punkt odniesienia rynkowego 65 % poprawnych odpowiedzi |
| Odpowiedź agenta bez błędu | **mało prawdopodobne** w pierwszym roku [szacunek] | każde zdanie uzasadnienia zgodne z tekstem | niska |
| Kompletność 99 % (znaleźć wszystko) | **nie** i nie jest deklarowana | — | wysoka — przy 23 % nierozwiązanych cytowań i 14,8 % orzeczeń bez przepisu [pomiar własny] zbiór sam nie jest kompletny |

Rozstrzygnięcie uczciwości: dokument **nie deklaruje** osiągnięcia progu. Deklaracja
może paść wyłącznie po etapie 7 planu (rozdz. 16), w klasie, w której raport z protokołu
12.4 wykaże dolną granicę ≥ 0,99 przy spełnionych metrykach ochronnych.

---

## 13. Założenia sprzętowe

Środowisko produkcyjne nie jest przesądzone [dane z dysku: zlecenie]. Propozycja
rozdziela trzy role sprzętu.

| Rola | Sprzęt | Co działa | Uzasadnienie |
|---|---|---|---|
| Budowa wydań i staging | `danaco-server`: 24 wątki, 62 GiB RAM, brak GPU, 665 GB wolnego na `/danaco` [dane z dysku] | PostgreSQL staging, OpenSearch roboczy (sterta 8 GB), Qdrant, BGE-M3, kontrole, zbiór adresowy | wydanie tygodniowe nie wymaga GPU: wektory nowych kluczy w sekundach, PageRank w sekundach [pomiar własny] |
| Produkcja — węzeł główny | 32 rdzenie / 64 wątki, 256 GB RAM, 2 × 3,84 TB NVMe w RAID 1, 1 × GPU 24–48 GB (NVIDIA L4 albo L40S) [szacunek] | PostgreSQL główny, OpenSearch (shardy główne), Qdrant, model porządkujący i koder zapytań na GPU, usługi API i agenta | model porządkujący na CPU: 30,18 s dla 50 kandydatów [pomiar własny] — bez GPU tryb szybki traci piętro 2 rankingu |
| Produkcja — węzeł zapasowy | jak główny, bez GPU | replika strumieniowa PostgreSQL, repliki shardów OpenSearch, migawki Qdrant | awaria jednego klastra zabiera wszystkie bazy (rozdz. 5.1) |
| vGPU wynajmowane | L40S 48 GB, 1–4 karty na przebieg [źródło zewnętrzne: [RunPod](https://www.runpod.io/product/cloud-gpus)] | Auto-Tezy, charakter cytowań, przeliczenie kluczy po zmianie modelu (opcjonalnie) | decyzja 17 Operatora |
| Magazyn kopii | ≥ 2 TB poza węzłami produkcyjnymi | kopie podstawowe PostgreSQL, dziennik zapisu, migawki indeksów, strefa surowa | strefa surowa zawiera zbiór bez drugiego źródła (CBOSA) |

Budżet pamięci węzła głównego [szacunek]:

| Odbiorca | Przydział | Podstawa |
|---|---:|---|
| PostgreSQL `shared_buffers` | 48 GB | system prawdy rzędu 40 GB mieści się w buforze w całości wraz z indeksami |
| PostgreSQL pamięć robocza i utrzymanie | 8 GB | budowa indeksów GiST przy wczytaniu |
| OpenSearch sterta | 31 GB | granica skompresowanych wskaźników JVM |
| Bufor systemu plików dla OpenSearch | 60 GB | rząd całości indeksu 36–54 GB w pamięci |
| Qdrant | 4 GB | 1 mln × 1 024 B int8 = rząd 1 GB + graf HNSW + wektory rzadkie |
| Usługi API, agenta, maskowania | 8 GB | — |
| System operacyjny i zapas szczytowy | 97 GB | zapas na wzrost indeksu i przebudowę w tle |
| **Razem** | **256 GB** | |

Budżet dysku węzła głównego [szacunek]:

| Składnik | Miejsce |
|---|---:|
| PostgreSQL: treść orzeczeń po TOAST | 24 GB [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| PostgreSQL: brzmienia, powiązania, cytowania, tezy, indeksy | rząd 16 GB |
| Dziennik zapisu (14 dni) | rząd 30 GB |
| OpenSearch: shardy główne | 36–54 GB |
| OpenSearch: zapas na przebudowę indeksu obok bieżącego | 36–54 GB |
| Qdrant | rząd 6 GB |
| Strefa surowa (materiał źródłowy) | 64 GB [dane z dysku: `ZRODLA.md`] + przyrost |
| **Razem** | **rząd 210–250 GB** |

Ustawienia wiążące, każde z pomiaru:

| Ustawienie | Wartość | Pomiar |
|---|---|---|
| `OMP_NUM_THREADS` procesu kodera zapytań na CPU | ≤ 16, nigdy liczba wątków maszyny | 73,7 ms przy 16 wątkach, 1 728 ms przy 24 [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Wsad zasilania Qdrant | ≤ 1 000 punktów | limit ładunku 32 MiB [pomiar: PROJEKT-ARCHITEKTURY-BAZY] |
| Nasłuch usług | `127.0.0.1` | reguły zapory Dockera [dane z dysku: START.md] |
| Katalogi danych | `/danaco`, nigdy `/` | dysk systemowy 9,6 GB [dane z dysku] |

**[DO WYJAŚNIENIA]** Zlecenie podaje „Docker dostępny przez sudo”, a rejestr środowiska
(`START.md`) — „Docker nie zainstalowany”. Instalacja PostgreSQL i OpenSearch na
serwerze budowy wymaga rozstrzygnięcia drogi (kontener albo pakiet w `/danaco/programy`)
i zgody Operatora.

---

## 14. Analiza zalet i wad

| Obszar | Zaleta | Wada | Jak wada jest ograniczona |
|---|---|---|---|
| Wersjonowanie | nakładki, okresy ujemne i brzmienia poza okresem aktu odrzuca baza konstrukcją PG 18 | wczytanie odrzuci tysiące rekordów z gałęzi naprawczych (12 593 nakładki [dane z dysku]) | kwarantanna z powodem; poprawka reguł w strefie roboczej bez ponownego pobrania |
| Bazy składowe | integralność kluczami obcymi; jeden szew `powiazania` | jeden klaster — awaria zabiera wszystkie bazy | replika strumieniowa, odtworzenie do punktu w czasie |
| Reguła wektora | brak zatrucia metryką, rząd 1 mln punktów, 7 h liczenia na CPU, wyjaśnialność przez przepis | wektor nie niesie treści; opis → artykuł 1,0–1,25 % [pomiar własny] | agent i BM25 przed wektorem, graf i ranking po wektorze (rozdz. 3.9) |
| Wyszukiwanie leksykalne | BM25 z IDF, trzy postacie pola, fuzja RRF wbudowana | trzecia usługa; pamięć JVM; zapis podwójny | znakowanie wydaniem, kontrola `spojnosc-indeksow` |
| Agent AI | rozumie zagadnienie, czyta tezy, odrzuca słabe, zwraca mało | koszt zmienny 0,076 USD na zapytanie, 8–20 s [szacunek]; zależność od dostawcy | tryb szybki niezależny; ZDR; maskowanie; weryfikator cytatów |
| Ranking | cechy z danych, autorytet kontekstowy, odcięcie kalibrowane | piętro 2 wymaga GPU | tryb asystenta zastępuje piętro 2 oceną listy |
| Aktualizacje | kwarantanna per źródło, wycofanie w sekundach, dziennik zmian | przegląd ręczny to stały koszt redakcji | próba 50 na źródło; automaty wyłapują wady pojedyncze |
| Linie orzecznicze | automatyczne, hierarchia z autorytetu, charakter cytowania | 23 % cytowań bez celu [pomiar własny]; koszt klasyfikacji 154–2 021 USD [szacunek] | rozstrzyganie celów jako krok 1; walidacja na 1 115 liniach zastanych |
| Próg 99 % | definicja sprawdzalna, protokół ślepej oceny, przedział ufności | rząd 1 500 h pracy prawniczej [szacunek]; próg w klasie orzeczniczej niepewny | odcięcie konserwatywne, metryki ochronne, brak deklaracji bez pomiaru |
| Sprzęt | budowa wydań na obecnym serwerze | produkcja wymaga nowego sprzętu z GPU | tryb szybki bez piętra 2 działa na CPU z niższą jakością rankingu |

---

## 15. Ryzyka

Skala: prawdopodobieństwo i skutek — wysokie, średnie, niskie. Trzy pierwsze wiersze to
ryzyka największe.

| Ryzyko | Prawd. | Skutek | Zabezpieczenie | Po czym poznać, że się ziściło |
|---|---|---|---|---|
| **Semantyka zależy od modelu językowego, bo wektor klucza nie niesie treści** — bez agenta (tryb poufny, niedostępność API, brak umowy ZDR) wyszukiwanie opisowe opiera się na BM25 | wysokie | wysoki | tryb szybki z BM25 po przepisach (85 % @10 w teście [pomiar własny]); słownik pojęć prawnych jako synonimy; lokalny model językowy na GPU produkcyjnym jako wariant | precyzja trybu szybkiego na zbiorze przepisowym niższa o ponad 20 pkt proc. niż trybu asystenta |
| **Próg 99 % niewykazywalny albo zadeklarowany bez podstawy** — przy precyzji rzeczywistej 99 % dolna granica nigdy nie przekroczy 0,99; zmienność ocen panelu | wysokie | wysoki | definicja z rozdz. 12.1, protokół 12.4, zakaz deklaracji przed etapem 7, raport per klasa | kappa panelu < 0,70; dolna granica < 0,99 w klasie orzeczniczej |
| **Jakość i kompletność materiału** — 23 % cytowań bez celu, co najmniej 14,8 % orzeczeń bez przepisu [pomiar własny], 35 % sprzecznych dat w partii `archiwum-danaco`, 239–877 tys. duplikatów, pochodzenie tez bazy zastanej [dane z dysku] | wysokie | wysoki | 22 kontrole, kwarantanna, grupa tożsamości, postać tezy, horyzont kompletności | udział kwarantanny > 5 % przyrostu źródła przez 3 tygodnie |
| Brzmienia „na dzień” częściowo odtworzone — 69 % plików U bez odnośnika nowelizacyjnego, 1 793 akty z tekstem ogłoszonym mimo nowelizacji [dane z dysku] | wysokie | średni | pochodzenie tekstu w kolumnie, kotwice, zastrzeżenie obowiązkowe | udział `odtworzony_niezweryfikowany` > 30 % w 300 najczęściej powoływanych aktach |
| Zamknięte i niepozyskane źródła — CBOSA zamrożona (2 248 466), TK: 10 374 z co najmniej 12 642 spraw, akty lokalne bez źródła [dane z dysku] | pewne | średni | horyzont kompletności przy każdym źródle, zastrzeżenie w odpowiedzi | pytania o WSA po dacie horyzontu bez zastrzeżenia |
| Kara limitu `sn.pl` — tryb 3–4 żądań na godzinę, odmowa w HTTP 200 [dane z dysku] | średnie | średni | pobieranie ciągłe jednym procesem, kontrola `wolumen-tygodnia` | tydzień SN poniżej p10 przyrostu |
| Halucynacje Auto-Tez — potwierdzone w kontroli z 06.09.2026 [dane z dysku] | wysokie | średni | kontrola wierności kieruje do przeglądu, próba prawnicza 2 %, ślepy pilotaż dwóch modeli | teza ze zdaniem nieobecnym w orzeczeniu w próbie > 1 % |
| Prawa autorskie — tezy redakcyjne zbiorów urzędowych i komentarze (decyzja 14) | średnie | wysoki | pochodzenie tezy w kolumnie, licencja publikacji komentarza | tezy pochodzenia nieustalonego w wynikach produkcyjnych |
| Interpretacja reguły z punktu 6 rozciągnięta na indeks leksykalny | niskie | wysoki | rozstrzygnięcie Operatora przed etapem 2 (rozdz. 3.9) | — |
| Pamięć i utrzymanie OpenSearch na obecnym serwerze | średnie | niski | sterta 8 GB na staging; produkcja na sprzęcie z rozdz. 13 | czasy BM25 p95 > 500 ms na staging |
| Przeciążenie wątkami kodera — 23-krotny wzrost opóźnienia [pomiar: PROJEKT-ARCHITEKTURY-BAZY] | średnie | średni | `OMP_NUM_THREADS` w jednostce usługi, koder na GPU w produkcji | mediana wektora zapytania > 150 ms |
| Zależność od dostawcy modelu — cena, wersje modeli, dostępność | średnie | średni | narzędzia agenta niezależne od modelu, tryb szybki, zbiór rozwojowy do porównania modeli | spadek precyzji po zmianie wersji modelu > 1 pkt proc. |
| Zmiana postaci kanonicznej klucza po uruchomieniu | niskie | niski | przeliczenie 1 mln kluczy w 7 h CPU [szacunek z pomiaru własnego], nowa kolekcja przełączana wydaniem | — |

---

## 16. Plan wdrożenia etapami

Czasy trwania to [szacunek] dla zespołu dwóch inżynierów i redaktora prawnika z dostępem
do panelu oceniającego.

```
tydzień        1   3   5   7   9  11  13  15  17  19  21  23  25  27  29
etap 0 decyzje ██
etap 1 rdzeń     ██████
etap 2 szybki          ████████
etap 3 wersje          ████████████
etap 4 agent                   ████████████
etap 5 linie               ████████████████
etap 6 Auto-Tezy       ██████████████████████████
etap 7 odbiór                              ████████
etap 8 produkcja                                   ████ → praca ciągła
panel prawników ██████████████████████████████████████
```

| Etap | Wynik | Warunek przejścia sprawdzalny maszynowo | Zależność |
|---|---|---|---|
| 0 · Decyzje i protokół (2 tyg.) | rozstrzygnięcia z rozdz. 17; wytyczne oceny; skład panelu; umowa ZDR w toku | wszystkie pozycje `[DO DECYZJI OPERATORA]` z rozdz. 17 mają rozstrzygnięcie w rejestrze decyzji | — |
| 1 · Rdzeń danych (6 tyg.) | PostgreSQL 18 na serwerze budowy; schematy baz 1–4, `powiazania`, `wydania`; wczytanie z wykazów naprawionych; wydanie nr 1 | 22 kontrole wykonane; zero wierszy poza kwarantanną łamiących ograniczenia; kopia odtworzona kontrolnie | etap 0 |
| 2 · Wyszukiwanie szybkie (8 tyg.) | OpenSearch z analizatorami; kolekcja kluczy (rząd 1 mln, 7 h CPU); parser adresu; fuzja RRF | zbiór adresowy ≥ 99,9 %; test przeczeń zero pomyłek; `spojnosc-indeksow` zero różnic; pomiar indeksu na 5 % próby | etap 1 |
| 3 · Wersjonowanie (12 tyg., od tyg. 7) | odtwarzanie brzmień dla 300 najczęściej powoływanych aktów; kotwice; porównanie wersji | zbiór czasowy: 100 % poprawności dla okresów U i T; udział pochodzenia zapisany w metryce wydania | etap 1 |
| 4 · Agent AI (12 tyg., od tyg. 13) | narzędzia, pętla, weryfikator, maskowanie, odcięcie kalibrowane | wierność cytatów 100 %; zbiór rozwojowy przepisowy i orzeczniczy — raport precyzji z dolną granicą | etapy 2, 0 (ZDR) |
| 5 · Linie orzecznicze (16 tyg., od tyg. 9) | rozstrzyganie celów, charakter cytowań (vGPU), autorytet kontekstowy, Leiden, widok orzeczenia | pokrycie członkostwa na 1 115 liniach zastanych raportowane; 100 linii ocenionych | etap 1 |
| 6 · Auto-Tezy (26 tyg., od tyg. 7) | pilotaż zakresu 1 (16 977) na dwóch modelach; zakresy 2 i 3 | próba prawnicza: tezy ze zdaniem nieobecnym w orzeczeniu ≤ 1 % | etap 1 |
| 7 · Pomiar odbiorczy (8 tyg., od tyg. 23) | bieg na zamrożonej części testowej; raport z protokołu 12.4 | raport per klasa i gałąź; deklaracja progu tylko w klasach z dolną granicą ≥ 0,99 | etapy 2–6 |
| 8 · Produkcja (od tyg. 29) | sprzęt z rozdz. 13; wydania tygodniowe; horyzonty; kopie | 4 kolejne wydania bez wycofania; odtworzenie kontrolne co tydzień | etap 7 |

Koszty zewnętrzne etapów [szacunek]:

| Pozycja | Koszt |
|---|---:|
| Auto-Tezy zakres 1, pilotaż dwóch wariantów | rząd 150 USD |
| Auto-Tezy całość na vGPU | rząd 770–1 540 USD |
| Charakter cytowań na vGPU | rząd 154 USD |
| Agent — zbiór rozwojowy i testowy (rząd 10 przebiegów × 2 200 zapytań × 0,076 USD) | rząd 1 700 USD |
| Panel prawników — pierwsze zbudowanie zbioru | rząd 1 500 h pracy |

---

## 17. Rozstrzygnięcia dla Operatora i kryteria odbioru

Pozycje oznaczone w dokumencie, które blokują wskazane etapy:

| Do rozstrzygnięcia | Rozdział | Blokuje | Rekomendacja |
|---|---|---|---|
| **[DO DECYZJI OPERATORA]** Wariant tytułu w kluczu wektora: przedmiotowy albo urzędowy | 3.1 | etap 2 | przedmiotowy (97,0 % wobec 87,3 % trafień zapisu opisowego adresu [pomiar własny]) |
| **[DO DECYZJI OPERATORA]** Czy reguła z punktu 6 dotyczy wyłącznie zanurzeń, a nie indeksu BM25, modelu porządkującego i czytania przez model językowy | 3.9 | etap 2 | tak — inaczej wyszukiwanie opisowe traci tor mierzony 85 % |
| **[DO DECYZJI OPERATORA]** Umowa ZDR z Anthropic dla trybu asystenta | 5.5 | etap 4 | zawrzeć przed etapem 4 |
| **[DO DECYZJI OPERATORA]** Instalacja PostgreSQL 18 i OpenSearch na serwerze budowy — kontener czy pakiet | 5.1, 13 | etap 1 | kontener z nasłuchem na `127.0.0.1`, katalog danych na `/danaco` |
| **[DO DECYZJI OPERATORA]** Biblioteki spoza rejestru: `leidenalg`/`igraph`, `lightgbm` | 5.4, 8.4 | etapy 5 i 7 | zgoda z dopisaniem do rejestru środowiska |
| **[DO DECYZJI OPERATORA]** Retencja dziennika zapytań | 8.6 | etap 4 | 90 dni, szyfrowanie, bez treści w metrykach |
| **[DO DECYZJI OPERATORA]** Progi pokrycia członkostwa linii i kompletności kluczowej | 10.5, 12.1 | etapy 5 i 7 | ustalić po pilotażu na 100 liniach i na zbiorze rozwojowym |
| **[DO DECYZJI OPERATORA]** Słownik gałęzi prawa (10 gałęzi, 60 dziedzin w wersji 2) | 6.1 | etap 1 | przyjąć wersję 2 z poprawkami z raportu kontroli piśmiennictwa |
| **[DO DECYZJI OPERATORA]** Sprzęt produkcyjny z GPU | 13 | etap 8 | węzeł główny z GPU 24–48 GB + węzeł zapasowy |
| **[DO DECYZJI OPERATORA]** Identyfikacja i źródło aktów lokalnych (dzienniki urzędowe województw) | 6.2 | rozszerzenie bazy 1 | osobne rozpoznanie źródła; schemat `akty` przyjmuje nowy publikator po rozszerzeniu wzorca `eli` |
| **[DO WYJAŚNIENIA]** Rozbieżność: Docker dostępny (zlecenie) wobec niezainstalowany (rejestr) | 13 | etap 1 | sprawdzić przed etapem 1 |

Kryteria odbioru architektury:

| Warunek sprawdzalny | Sposób sprawdzenia |
|---|---|
| Brzmienia nie nakładają się i nie wychodzą poza okres aktu | próba wstawienia nakładki i brzmienia spoza okresu kończy się błędem ograniczenia |
| Każdy klucz wektora ma tekst wejściowy równy wyliczonemu z aktu i jednostki | zapytanie porównujące `tekst_wejsciowy` z funkcją kanoniczną zwraca zero wierszy |
| Liczba punktów kolekcji kluczy równa liczbie wierszy `klucz_wektora` dla modelu | kontrola `spojnosc-indeksow` |
| Zbiór adresowy rozwiązany | ≥ 99,9 % na części testowej |
| Test przeczeń analizatora | zero pomyłek na liście 500 przymiotników z przedrostkiem „nie” |
| Wierność cytatów agenta | 100 % cytatów wskazuje tekst istniejący w wydaniu aktywnym |
| Wycofanie wydania | wycofanie wydania testowego przywraca liczniki wydania poprzedniego w każdym magazynie |
| Horyzont kompletności | każde źródło i organ ma wiersz w `wydania.horyzont` |
| Próg 99 % | raport z protokołu 12.4 z dolną granicą per klasa; brak deklaracji w klasie bez pomiaru |

---

## 18. Źródła zewnętrzne

| Temat | Odnośnik |
|---|---|
| Ograniczenia czasowe PostgreSQL 18 (`WITHOUT OVERLAPS`, `PERIOD`) | [PostgreSQL 18 Release Notes](https://www.postgresql.org/docs/release/18.0/) |
| Fuzja odwrotnej rangi | [Cormack, Clarke, Büttcher, SIGIR 2009](https://dl.acm.org/doi/abs/10.1145/1571941.1572114) |
| RRF w OpenSearch | [OpenSearch — reciprocal rank fusion](https://opensearch.org/blog/introducing-reciprocal-rank-fusion-hybrid-search/) |
| Analizator polski OpenSearch | [OpenSearch — Polish analyzer](https://docs.opensearch.org/latest/analyzers/language-analyzers/polish/) |
| Licencja ParadeDB `pg_search` | [ParadeDB — repozytorium](https://github.com/paradedb/paradedb) |
| Cennik modeli Claude, Batch, bufor podręczny | [Claude — Pricing](https://platform.claude.com/docs/en/about-claude/pricing) |
| Retencja danych API i ZDR | [Claude — API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention) · [Anthropic Privacy Center — ZDR](https://privacy.claude.com/en/articles/8956058-i-have-a-zero-data-retention-agreement-with-anthropic-what-products-does-it-apply-to) |
| Model Bielik | [speakleash/Bielik-11B-v3.0-Instruct](https://huggingface.co/speakleash/Bielik-11B-v3.0-Instruct) |
| Ceny vGPU | [RunPod — Cloud GPUs](https://www.runpod.io/product/cloud-gpus) |
| Halucynacje narzędzi AI w badaniach prawniczych | [Magesh i in., JELS 2025](https://onlinelibrary.wiley.com/doi/full/10.1111/jels.12413) · [arXiv 2405.20362](https://arxiv.org/abs/2405.20362) |
| Zmienność ocen trafności | [Voorhees, IP&M 2000](https://www.nist.gov/publications/variations-relevance-judgments-and-measurement-retrieval-effectiveness) |
| Sieć precedensów, miary centralności | [Fowler i in., Political Analysis 2007](https://ideas.repec.org/a/cup/polals/v15y2007i03p324-346_00.html) |
| Algorytm Leiden | [Traag, Waltman, van Eck, Scientific Reports 2019](https://www.nature.com/articles/s41598-019-41695-z) |
| Cytatory i charakter cytowania | [LexisNexis — Shepard's Signals](https://supportcenter.lexisnexis.com/app/answers/answer_view/a_id/1088155/~/shepards-signals-and-analysis) |
| FRBR w legislation.gov.uk | [National Archives — Legislation API](https://cdn.nationalarchives.gov.uk/documents/cas-82049-presentation-notes.pdf) |
| Ontologia ELI | [ELI ontology](http://data.europa.eu/eli/ontology) |
| Rynek polski — asystenci AI w systemach informacji prawnej | [Wolters Kluwer — LEX Expert AI](https://www.wolterskluwer.com/pl-pl/solutions/lex/expert-ai) · [Beck-Noxtua](https://beck-noxtua.pl/en/home/) |

---

*Koniec dokumentu. Architektura docelowa bazy wiedzy prawnej Danaco LEX — specyfikacja
docelowa, wersja 1.0.0, 14.09.2026.*

Danaco Core CRS v1.1.0 / © Danaco Holding Group

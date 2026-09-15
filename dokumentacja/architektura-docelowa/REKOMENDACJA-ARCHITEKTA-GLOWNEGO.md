---
name: REKOMENDACJA-ARCHITEKTA-GLOWNEGO
description: Weryfikacja propozycji A i B architektury docelowej bazy wiedzy prawnej Danaco LEX, porównanie, architektura rekomendowana, definicja progu 99 %, plan, ryzyka i decyzje Operatora
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: rekomendacja do decyzji Operatora
---

# Danaco LEX — Rekomendacja Architekta Głównego: architektura docelowa bazy wiedzy prawnej

| | |
|---|---|
| **Produkt** | Danaco LEX |
| **Rodzaj** | Baza wiedzy prawnej z agentem AI |
| **Opis** | Baza aktów prawnych z pełnym wersjonowaniem, orzecznictwa, komentarzy i instytucji, z wyszukiwaniem po znaczeniu i agentem AI zwracającym najkrótszą listę najtrafniejszych wyników. |
| **Producent** | Danaco Holding Group Sp. z o.o. |
| **Twórca** | Dariusz Naharnowicz |
| **Wersja** | v1.0 |
| **Status** | Projekt do decyzji Operatora |
| **Data** | 2026-09-14 |

**Informacje szczegółowe dokumentu:**

| | |
|---|---|
| **Tytuł** | Rekomendacja Architekta Głównego: architektura docelowa bazy wiedzy prawnej Danaco LEX |
| **Klasa dokumentu** | Specyfikacja docelowa |
| **Odbiorcy** | Operator · architekt wykonawczy · deweloper potoku aktualizacji · zespół oceny trafności |
| **Przeznaczenie** | Rozstrzyga, która architektura docelowa LEX powstaje — na podstawie weryfikacji liczb propozycji A i B — i wyznacza definicję progu 99 %, plan wdrożenia, ryzyka oraz decyzje Operatora |
| **Zakres** | weryfikacja 22 twierdzeń A i B · porównanie ośmiu punktów formatu i dwunastu pytań zlecenia · mocne i słabe strony · architektura rekomendowana: silnik, bazy składowe, model danych, relacje, indeksowanie, wyszukiwanie z agentem AI, ranking, wersjonowanie, linie orzecznicze, ETL/ELT, skalowalność, rozbudowa · próg 99 % · plan · ryzyka · decyzje |
| **Poza zakresem** | interfejs użytkownika; kod potoków i usług; cennik produktu; umowy licencyjne komentarzy; rozpoznanie źródeł aktów lokalnych (rozdz. 15.1); repozytorium przeglądalne — [Projekt architektury bazy](../PROJEKT-ARCHITEKTURY-BAZY.md) rozdz. 8 |
| **Dokument nadrzędny** | [Zlecenie: architektura docelowa bazy wiedzy prawnej](ZLECENIE.md) |
| **Dokumenty powiązane** | [Propozycja A](PROPOZYCJA-A.md) · [Propozycja B](PROPOZYCJA-B.md) · [Ustalenia po propozycjach](raporty-po-14-09/USTALENIA-PO-PROPOZYCJACH.md) · [Rejestr decyzji Operatora](../DECYZJE-OPERATORA.md) · [Projekt architektury bazy](../PROJEKT-ARCHITEKTURY-BAZY.md) · [Stan posiadania i luki źródeł](../STAN-POSIADANIA-I-LUKI-ZRODEL.md) |
| **Źródła normatywne** | [Zlecenie](ZLECENIE.md) pkt 1–8 · [Rejestr decyzji Operatora](../DECYZJE-OPERATORA.md) · `zrodla/wyciag/` (wyciąg bazy zastanej, tylko odczyt) · raporty napraw i kontroli w `raporty-po-14-09/` · skrypty i wyniki w `pomiary-weryfikatora/` · `/context/rejestr/*.yaml` · umiejętność `claude-api` (stan 2026-06-24) |
| **Zasada nadrzędna** | Liczba bez sprawdzonego pochodzenia nie jest argumentem, a treść prawa w odpowiedzi systemu pochodzi wyłącznie z bazy, nigdy z wag modelu |

---

## Spis treści

1. [Czym jest ta rekomendacja](#1-czym-jest-ta-rekomendacja)
   - [1.1 Werdykt w skrócie](#11-werdykt-w-skrócie)
   - [1.2 Podstawa i metoda weryfikacji](#12-podstawa-i-metoda-weryfikacji)
   - [1.3 Oznaczenia pochodzenia liczb](#13-oznaczenia-pochodzenia-liczb)
2. [Weryfikacja twierdzeń](#2-weryfikacja-twierdzeń)
   - [2.1 Wykaz twierdzeń i werdykty](#21-wykaz-twierdzeń-i-werdykty)
   - [2.2 Tor wektorowy zgodny z pkt 6 i tor BM25](#22-tor-wektorowy-zgodny-z-pkt-6-i-tor-bm25)
   - [2.3 Klucze wektora i dokumenty bez wektora](#23-klucze-wektora-i-dokumenty-bez-wektora)
   - [2.4 Graf cytowań wobec ustaleń po propozycjach](#24-graf-cytowań-wobec-ustaleń-po-propozycjach)
   - [2.5 PostgreSQL 18 — ograniczenia czasowe i błąd DDL wspólny dla A i B](#25-postgresql-18--ograniczenia-czasowe-i-błąd-ddl-wspólny-dla-a-i-b)
   - [2.6 Rachunek progu 99 % i koszt ocen](#26-rachunek-progu-99--i-koszt-ocen)
   - [2.7 Ceny i warunki modeli Claude](#27-ceny-i-warunki-modeli-claude)
   - [2.8 Dowód empiryczny: model „Pan Paragraf”](#28-dowód-empiryczny-model-pan-paragraf)
3. [Porównanie propozycji](#3-porównanie-propozycji)
   - [3.1 Osiem punktów formatu](#31-osiem-punktów-formatu)
   - [3.2 Dwanaście pytań technologicznych](#32-dwanaście-pytań-technologicznych)
   - [3.3 Obie propozycje wobec ustaleń po 14.09](#33-obie-propozycje-wobec-ustaleń-po-1409)
4. [Mocne i słabe strony](#4-mocne-i-słabe-strony)
   - [4.1 Propozycja A](#41-propozycja-a)
   - [4.2 Propozycja B](#42-propozycja-b)
5. [Wybór: architektura trzecia](#5-wybór-architektura-trzecia)
   - [5.1 Dlaczego ani A, ani B](#51-dlaczego-ani-a-ani-b)
   - [5.2 Co przejęto, co poprawiono](#52-co-przejęto-co-poprawiono)
6. [Architektura rekomendowana](#6-architektura-rekomendowana)
   - [6.1 Warstwy i przepływ danych](#61-warstwy-i-przepływ-danych)
   - [6.2 Moduły i reguła zależności](#62-moduły-i-reguła-zależności)
   - [6.3 Silnik i podział baz — zapis decyzji](#63-silnik-i-podział-baz--zapis-decyzji)
   - [6.4 Model danych — tabele kluczowe](#64-model-danych--tabele-kluczowe)
   - [6.5 Relacje i graf cytowań](#65-relacje-i-graf-cytowań)
   - [6.6 Indeksowanie](#66-indeksowanie)
7. [Wyszukiwanie semantyczne i hybrydowe z agentem AI](#7-wyszukiwanie-semantyczne-i-hybrydowe-z-agentem-ai)
   - [7.1 Reguła wektorowania: postać kanoniczna i skutki](#71-reguła-wektorowania-postać-kanoniczna-i-skutki)
   - [7.2 Potok zapytania](#72-potok-zapytania)
   - [7.3 Agent AI — role, modele, granice](#73-agent-ai--role-modele-granice)
   - [7.4 Ranking i odcięcie](#74-ranking-i-odcięcie)
   - [7.5 Treść prawa wyłącznie z bazy — weryfikator](#75-treść-prawa-wyłącznie-z-bazy--weryfikator)
   - [7.6 Poufność i tryb lokalny](#76-poufność-i-tryb-lokalny)
   - [7.7 Czas i koszt zapytania](#77-czas-i-koszt-zapytania)
8. [Wersjonowanie aktów](#8-wersjonowanie-aktów)
9. [Linie orzecznicze przy stanie grafu](#9-linie-orzecznicze-przy-stanie-grafu)
   - [9.1 Bramka jakości grafu](#91-bramka-jakości-grafu)
   - [9.2 Model linii](#92-model-linii)
   - [9.3 Widok orzeczenia](#93-widok-orzeczenia)
10. [ETL/ELT i cykl tygodniowy](#10-etlelt-i-cykl-tygodniowy)
   - [10.1 Strefy i przebieg](#101-strefy-i-przebieg)
   - [10.2 Kontrole wydania](#102-kontrole-wydania)
   - [10.3 Publikacja i wycofanie](#103-publikacja-i-wycofanie)
   - [10.4 Auto-Tezy](#104-auto-tezy)
11. [Skalowalność i rozbudowa](#11-skalowalność-i-rozbudowa)
   - [11.1 Budżet miejsca i sprzęt](#111-budżet-miejsca-i-sprzęt)
   - [11.2 Rozbudowa bez przebudowy](#112-rozbudowa-bez-przebudowy)
12. [Próg 99 %](#12-próg-99-)
   - [12.1 Ocena definicji A i B](#121-ocena-definicji-a-i-b)
   - [12.2 Definicja docelowa](#122-definicja-docelowa)
   - [12.3 Metoda pomiaru i zbiór kontrolny](#123-metoda-pomiaru-i-zbiór-kontrolny)
   - [12.4 Liczebność, moc i szum](#124-liczebność-moc-i-szum)
   - [12.5 Koszt](#125-koszt)
   - [12.6 Osiągalność](#126-osiągalność)
13. [Plan wdrożenia etapami](#13-plan-wdrożenia-etapami)
14. [Ryzyka](#14-ryzyka)
15. [Decyzje Operatora](#15-decyzje-operatora)
   - [15.1 Decyzje wymagające Operatora](#151-decyzje-wymagające-operatora)
   - [15.2 Pytania A i B rozstrzygnięte przez architekta](#152-pytania-a-i-b-rozstrzygnięte-przez-architekta)
16. [Uzasadnienie i granice rekomendacji](#16-uzasadnienie-i-granice-rekomendacji)
   - [16.1 Dlaczego ta architektura](#161-dlaczego-ta-architektura)
   - [16.2 Gdzie architektura ustępuje ideałowi](#162-gdzie-architektura-ustępuje-ideałowi)
17. [Kryteria odbioru](#17-kryteria-odbioru)
18. [Źródła zewnętrzne](#18-źródła-zewnętrzne)

---

## 1. Czym jest ta rekomendacja

Dokument jest rozstrzygnięciem Architekta Głównego po weryfikacji dwóch niezależnych propozycji
architektury docelowej bazy wiedzy prawnej Danaco LEX: [Propozycji A](PROPOZYCJA-A.md)
i [Propozycji B](PROPOZYCJA-B.md), przygotowanych na podstawie [Zlecenia](ZLECENIE.md)
z 14.09.2026. Weryfikacja objęła liczby i twierdzenia, na których stoją decyzje obu
propozycji, ich stosunek do [Ustaleń po propozycjach](raporty-po-14-09/USTALENIA-PO-PROPOZYCJACH.md)
oraz zgodność z rejestrem [Decyzji Operatora](../DECYZJE-OPERATORA.md).

### 1.1 Werdykt w skrócie

| Pytanie | Rozstrzygnięcie |
|---|---|
| Czy któraś propozycja jest gotowa do przyjęcia | **nie** — obie mają DDL, który nie przejdzie w PostgreSQL 18, oba modele grafu nie przyjmą stanu faktycznego grafu, obie mają co najmniej jedną nieprawdziwą liczbę w rozdziale decyzyjnym (rozdz. 2, 5.1) |
| Która jest lepsza | żadna w całości: A jest lepsza w integralności czasowej, procesie wydań, statystyce progu i pomiarze autorytetu kontekstowego; B jest lepsza w tożsamości bytów, przepływie agenta, indeksowaniu i rzetelności pomiaru toru BM25 (rozdz. 3–4) |
| Co jest rekomendowane | **architektura trzecia** — synteza A i B z poprawkami wad wykrytych weryfikacją (rozdz. 5–11) |
| Czy wymóg wektorowania z pkt 6 jest zachowany | tak, bez wyjątku; wektor pełni rolę normalizatora hipotezy przepisu, a rozróżnienie dokumentów przypiętych do tego samego przepisu realizuje potok przed wektorem i po nim (rozdz. 7.1) |
| Czy próg 99 % jest osiągnięty | **nie wiadomo i dokument tego nie deklaruje**; definicja docelowa, metoda i koszt pomiaru — rozdz. 12 |

### 1.2 Podstawa i metoda weryfikacji

Weryfikacja przebiegła trzema drogami, każda z zapisanym wynikiem:

| Droga | Zakres | Gdzie wynik |
|---|---|---|
| przeliczenie na danych z dysku | klucze wektora, orzeczenia bez wektora, graf cytowań, tor BM25, tor wektorowy, opóźnienie i przepustowość BGE-M3 | [klucze_i_graf.py](pomiary-weryfikatora/klucze_i_graf.py), [wektor_i_bm25.py](pomiary-weryfikatora/wektor_i_bm25.py), wyniki w `pomiary-weryfikatora/wyniki/` |
| rachunek | liczebność próby dla progu 99 %, moc wykazania progu, wpływ błędu oceniających, nakład pracy panelu | [prog_99.py](pomiary-weryfikatora/prog_99.py) |
| dokumentacja techniczna i lektura kodu | ograniczenia czasowe i zmienność funkcji w PostgreSQL 18, klon indeksu OpenSearch, ceny i warunki modeli Claude, skrypty pomiarowe A i B | rozdz. 2.5, 2.7, 18 |

Warunki pomiarów: najwyżej 6 procesów, najdłuższy bieg 739 s, wyłącznie odczyt z
`zrodla/wyciag/`, bez zapisu do Qdranta, Dockera i dysku systemowego. W czasie pomiarów na
serwerze pracowały inne agenty (średnie obciążenie 7–12), co podnosi zmierzone opóźnienia.
Plik `orzeczenia-wykaz.jsonl` nie zmienił się w trakcie odczytu (znacznik czasu
2026-09-14 16:18:48, sprawdzony przed odczytem i po nim).

### 1.3 Oznaczenia pochodzenia liczb

| Oznaczenie | Znaczenie |
|---|---|
| `[A]`, `[B]` | liczba z propozycji zespołu, z rozdziałem, gdy potrzebny |
| `[pomiar własny]` | policzone w tej weryfikacji skryptem z `pomiary-weryfikatora/` |
| `[dane z dysku]` | odczytane z metryki, raportu albo opracowania na dysku |
| `[Ustalenia]` | [Ustalenia po propozycjach](raporty-po-14-09/USTALENIA-PO-PROPOZYCJACH.md) |
| `[źródło: …]` | dokumentacja zewnętrzna, odnośnik w rozdz. 18 |
| `[szacunek]` | rachunek z jawnymi założeniami, bez pomiaru |

---

## 2. Weryfikacja twierdzeń

### 2.1 Wykaz twierdzeń i werdykty

Werdykt ma trzy wartości: **potwierdzone**, **nieprawdziwe**, **niesprawdzalne**. Wartość
„potwierdzone z zastrzeżeniem” oznacza, że liczba się zgadza, lecz wniosek wyprowadzony z niej
w propozycji wymaga korekty.

| Twierdzenie | Kto | Wynik sprawdzenia | Werdykt |
|---|---|---|---|
| Wektor zgodny z pkt 6 trafia właściwy artykuł w pierwszej dziesiątce przy zapytaniu opisowym: 1,0–1,25 % (400 zapytań, 12 aktów) | A | 0,25 % na 800 zapytaniach tego samego zestawu; losowo 0,13 % [pomiar własny] | **potwierdzone z zastrzeżeniem** — rząd i wniosek zgodne; wartość A leży na górnym skraju zmienności próby 400 zapytań |
| Jak wyżej: 0,6 % (1 500 zapytań) i 0,14 % (721), 6 kodeksów | B | 0,37 % (zapis B) i 0,13 % (zapis A) na 800 zapytaniach; losowo 0,17 %; akt na pierwszym miejscu 35,6 % i 29,5 % [pomiar własny] | **potwierdzone** |
| BM25 po treści artykułu „bez tytułu”: 85,0 % w pierwszej dziesiątce | A | skrypt A indeksuje pole `tekst`, które w 16,4 % artykułów zaczyna się nagłówkiem równym zapytaniu; na komplecie 7 842 zapytań metodą A: 81,1 % z nagłówkiem, 78,7 % bez nagłówka [pomiar własny] | **nieprawdziwe** co do opisu metody i wartości (zawyżenie o 3,9–6,3 pkt proc.); kierunek wniosku potwierdzony |
| BM25 po treści artykułu z usuniętym nagłówkiem: 81,9 % | B | 83,3 % metodą A na 800 zapytaniach zestawu B bez nagłówka [pomiar własny] | **potwierdzone** |
| 45 205 różnych kluczy (akt, artykuł) w 17,4 mln powiązań | A | 45 205 [pomiar własny] | **potwierdzone** |
| 45 987 kluczy przepisu (akt, numer) w populacji orzeczeń unikalnych | B | 45 987 kluczy odtworzone, lecz 1 761 z nich nie ma numeru artykułu albo aktu; kluczy zgodnych z regułą pkt 6 jest 44 226 [pomiar własny] | **potwierdzone z zastrzeżeniem** — opis klucza nieprawdziwy |
| Rząd 1 mln kluczy dla wszystkich przepisów (976 340 w wyciągu) | A, B | 976 340 kluczy (akt, numer) w 982 284 jednostkach [pomiar własny]; jednostki zbudowano z tekstu ogłoszonego, nie ujednoliconego [dane z dysku: STAN-POSIADANIA, pozycja N6]; 18 914 z 44 226 kluczy powiązań (42,8 %) nie ma jednostki w wyciągu, choć niosą 1,4 % powiązań [pomiar własny] | **potwierdzone z zastrzeżeniem** — rząd prawdziwy, liczba zmieni się po ponownej segmentacji |
| Orzeczeń bez powiązania z artykułem „co najmniej 14,8 %” (441 429 z 2 983 129) | A | odjemna i odjemnik z różnych populacji; w populacji 2 682 396 orzeczeń unikalnych z treścią bez tekstu wejściowego zgodnego z pkt 6 jest 561 309 (20,93 %) [pomiar własny] | **nieprawdziwe** |
| Orzeczeń bez przepisu 559 467 (20,9 %) | B | 559 467 [pomiar własny] | **potwierdzone** |
| Graf: 4 928 528 „rozwiązanych” cytowań jako podstawa linii | A, B | liczba krawędzi z `cel_id` potwierdzona; 31,0 % z nich wskazuje cel, którego sygnatura należy do co najmniej 2 rekordów, 10,7 % wskazuje duplikat; `cel_id` zgodny z sygnaturą rekordu w 99,55 % jako `id` pliku treści i w 0,0003 % jako `danaco_id`; 9 062 rekordy o `id` > 3 173 080 poza grafem [pomiar własny] | **potwierdzone z zastrzeżeniem** — „rozwiązane” nie znaczy „poprawne”; liczby Ustaleń (31 %, 10,7 %) odtworzone |
| `WITHOUT OVERLAPS` i `PERIOD` w PostgreSQL 18 | A | obecne od wersji 18; kolumna musi być typu zakresowego, zakresy puste niedopuszczalne, w kluczu obcym czasowym wyłącznie `NO ACTION` [źródło: PostgreSQL 18 Release Notes, CREATE TABLE] | **potwierdzone** |
| Kolumna wyliczana `sha256(convert_to(tekst,'UTF8')) STORED` | A, B | `convert_to` i `textsend` mają zmienność `STABLE`; wyrażenie kolumny wyliczanej musi być `IMMUTABLE` [źródło: pg_proc.dat REL_18_STABLE, CREATE TABLE] | **nieprawdziwe** — DDL niewykonalny |
| Liczebność próby dla dolnej granicy 0,99: 299/473/628/773/1 049/1 693 przy 0/1/2/3/5/10 błędach (CP jednostronnie) | A | wartości odtworzone [pomiar własny] | **potwierdzone** |
| Liczebność Wilsona 381/563/878/1 574/9 612; 4 200 ocen wystarcza przy precyzji 0,995 | B | wartości odtworzone; przy korelacji ocen w zapytaniu 0,3 liczebność efektywna spada do 1 909, a prawdopodobieństwo wykazania progu przy prawdziwej precyzji 0,995 do 0,75 [pomiar własny] | **potwierdzone z zastrzeżeniem** — rachunek B pomija efekt skupień |
| Nakład pracy panelu: rząd 1 500 h | A | 1 533 h odtworzone; przy 3 min na ocenę orzeczenia zamiast 1,5 min — 3 910 h z rozjemstwem [pomiar własny, szacunek] | **potwierdzone z zastrzeżeniem** — założenie czasu oceny niesprawdzalne i optymistyczne |
| Nakład pracy panelu: rząd 1 240 h + 15 % | B | 1 238 h i 1 423 h odtworzone [pomiar własny] | **potwierdzone z zastrzeżeniem** — jak wyżej |
| Ceny: Sonnet 5 2/10, Opus 5 5/25, Haiku 4.5 1/5, Fable 5.1 10/50 USD za 1 mln tokenów; tryb wsadowy −50 %; Fable 5.1 wymaga 30-dniowej retencji | A, B | zgodne z referencją `claude-api` (stan 2026-06-24) [źródło: claude-api] | **potwierdzone** |
| Koszt zapytania trybu asystenta 0,076 USD | A | 0,0760 USD odtworzone przy zapisie do bufora 1,25× i odczycie 0,1× ceny wejścia; rachunek pomija tokeny myślenia, włączonego domyślnie w Sonnet 5 [szacunek] | **potwierdzone z zastrzeżeniem** |
| Sonnet 5 „dostępny w ZDR” | A | referencja potwierdza dostępność w ZDR dla Opus 5, nie wymienia Sonnet 5 ani Haiku 4.5 [źródło: claude-api] | **niesprawdzalne** |
| Wektor zapytania 64,9 ms i 40,0 tekstu/s (A); 60,5 ms i 35,7 tekstu/s (B), 6 wątków | A, B | 78,3 i 91,2 ms mediany w dwóch biegach przy obciążeniu serwera innymi agentami (średnie obciążenie 7–12); 22,2–43,1 tekstu/s, czyli 1 mln kluczy w 6,4–12,5 h [pomiar własny, `wektor_i_bm25.json` i `wektor_i_bm25.bieg-pierwszy.json`] | **potwierdzone** co do rzędu |
| Rozbiór regułowy odwołań: 100 % | B | zapytania generowane z tej samej tablicy oznaczeń, której używa rozbiór (lektura `07_wektor_jako_rozstrzygacz_przepisu.py`) | **potwierdzone, bez wartości dowodowej** — wynik okrężny |
| Qdrant: 2,0–2,2 ms na 1 mln punktów | A, B | pomiar przejęty z PROJEKTU-ARCHITEKTURY-BAZY; powtórzenie wymaga zapisu do Qdranta, wykluczonego w tej weryfikacji | **niesprawdzalne** |

### 2.2 Tor wektorowy zgodny z pkt 6 i tor BM25

Pomiar powtórzono na obu zestawach artykułów i w obu zapisach tekstu wejściowego, żeby
rozdzielić wpływ zestawu, próby i zapisu [pomiar własny, `wyniki/wektor_i_bm25.json`].

| Wariant | Zestaw | Zapytań | Artykuł @1 | Artykuł @10 | Akt @1 | Losowo @10 |
|---|---|---:|---:|---:|---:|---:|
| wektor: `art. N \| ELI \| tytuł urzędowy ≤ 100` (zapis B) | 6 kodeksów, 5 740 art. | 800 | 0,0 % | 0,37 % | 35,6 % | 0,17 % |
| wektor: `art. N \| Dz.U. \| tytuł przedmiotowy` (zapis A) | 6 kodeksów, 5 740 art. | 800 | 0,0 % | 0,13 % | 29,5 % | 0,17 % |
| wektor: zapis A | 12 aktów, 7 842 art. | 800 | 0,0 % | 0,25 % | 33,9 % | 0,13 % |
| BM25 metodą A, treść z nagłówkiem (jak skrypt A) | 12 aktów | 7 842 | 49,8 % | 81,1 % | — | — |
| BM25 metodą A, treść bez nagłówka | 12 aktów | 7 842 | 45,6 % | 78,7 % | — | — |
| BM25 metodą A, treść z nagłówkiem | 6 kodeksów | 800 | 54,8 % | 84,5 % | — | — |
| BM25 metodą A, treść bez nagłówka | 6 kodeksów | 800 | 52,0 % | 83,3 % | — | — |

Trzy wnioski z pomiaru:

1. **Wektor zgodny z regułą nie rozróżnia artykułów po znaczeniu zapytania** — wynik leży
   w pobliżu losowania niezależnie od zapisu tekstu wejściowego. Zapis z ELI i tytułem
   urzędowym lepiej trafia akt (35,6 % wobec 29,5 %), co jest jedyną zmierzoną różnicą między
   zapisami przy zapytaniu opisowym.
2. **Tor BM25 niesie znaczenie treści** i jest rzędu 79–84 % trafień w pierwszej dziesiątce na
   zapytaniach z nagłówków redakcyjnych. Liczba A (85,0 %) jest zawyżona przez nagłówek
   w treści i przez małą próbę. Zapytania prawników będą trudniejsze: na nagłówkach
   komentarzy B zmierzył 60,8 % [B].
3. **Oba zespoły mierzyły scenariusz, którego żaden nie projektuje** — surowe zapytanie
   zamienione na wektor i porównane z kluczami. Pomiar dowodzi, że ten scenariusz jest
   bezużyteczny, i to jest jego jedyna wartość decyzyjna. Rolę wektora projektowaną przez obie
   propozycje, czyli rozstrzyganie hipotezy przepisu zapisanej nieformalnie, zmierzył B:
   kandydat docelowy stał w pierwszej piątce w 88,4–98,6 % przypadków [B].

### 2.3 Klucze wektora i dokumenty bez wektora

Przeliczenie na komplecie 17 413 384 powiązań i 2 682 396 orzeczeniach unikalnych z treścią
[pomiar własny, `wyniki/klucze_i_graf.json`]:

| Miara | Wartość | Uwaga |
|---|---:|---|
| klucze (akt, numer) z aktem i numerem — wszystkie powiązania | 45 205 | zgodne z A |
| klucze łącznie z pustym aktem albo numerem — wszystkie powiązania | 46 970 | — |
| klucze użyte w populacji — metodą B | 45 987 | zgodne z B |
| w tym z aktem i numerem (mogą mieć wektor) | **44 226** | liczba właściwa dla reguły pkt 6 |
| w tym bez numeru albo bez aktu (nie mogą mieć wektora) | 1 761 | B proponuje im tekst „art. —” |
| klucze z numerem obecne w jednostkach wyciągu | 25 312 | 57,2 % kluczy |
| powiązania populacji z numerem, których klucz jest w jednostkach wyciągu | 14 788 864 z 15 001 531 | 98,58 % powiązań |
| orzeczenia populacji bez żadnego powiązania | 559 467 (20,86 %) | zgodne z B |
| orzeczenia populacji bez tekstu wejściowego zgodnego z pkt 6 | **561 309 (20,93 %)** | A podał 14,8 % |

Skutek dla architektury: 42,8 % kluczy powiązań nie ma odpowiednika w jednostkach wyciągu.
To długi ogon — akty spoza wyciągu, spłaszczone indeksy górne, numeracja paragrafowa
rozporządzeń — ale każdy taki klucz bez rozstrzygnięcia tożsamości daje wektor punktu, którego
nie da się połączyć z brzmieniem. Rozstrzygnięcie tożsamości przepisu jest zatem warunkiem
wejścia klucza do kolekcji wektorów, a nie krokiem porządkowym (rozdz. 10.2).

### 2.4 Graf cytowań wobec ustaleń po propozycjach

| Miara | Wartość [pomiar własny] | Ustalenia |
|---|---:|---|
| krawędzi | 6 400 764 | 6 400 764 |
| krawędzi z `cel_id` | 4 928 528 | — |
| zgodność `sygnatura_cel` z sygnaturą rekordu, gdy `cel_id` = `id` pliku treści | 99,55 % | „`zrodlo_id`/`cel_id` to `orzeczenia.id` z lex.db” |
| zgodność, gdy `cel_id` potraktować jako `danaco_id` | 0,0003 % (15 z 4 869 113) | „łączenie po samym numerze daje błędne pary” |
| krawędzie do celu z sygnaturą obecną w ≥ 2 rekordach | 1 528 563 (31,0 %) | 31 % |
| różne cele z sygnaturą w ≥ 2 rekordach / po wyłączeniu duplikatów | 23,8 % / 13,5 % | — |
| krawędzie do celu będącego duplikatem wg wykazu | 526 062 (10,7 %) | 10,7 % |
| krawędzie ze źródła będącego duplikatem | 516 742 (10,5 %) | — |
| rekordy treści o `id` większym niż największe `id` grafu (3 173 080) | 9 062 (SA 4 267, SO 2 475, SR 2 286, SN 28, inny 6) | „rekordy o id > 3 173 080 bez krawędzi” |

Pomiary A i B nie są skażone błędem identyfikatorów, bo oba łączyły krawędzie z datami po
`id` pliku rangi, w tej samej przestrzeni identyfikatorów. Skażone byłyby **schematy** obu
propozycji: A wiąże cytowanie z `orzecznictwo.orzeczenie.id` opisanym jako numer DanacoLex
[A rozdz. 6.3, 6.6], B — z `tozsamosc.orzeczenie` zawierającym wyłącznie numer
ewidencyjny [B rozdz. 6.2]. Wczytanie krawędzi po liczbie dałoby 99,9997 % błędnych par.
Precyzji celu (rząd 98 %), udziału historii sprawy (rząd 8 %) i kompletności (75–78 %)
weryfikacja nie powtarzała — wymagają zbioru wzorcowego [Ustalenia].

### 2.5 PostgreSQL 18 — ograniczenia czasowe i błąd DDL wspólny dla A i B

Ograniczenia czasowe PostgreSQL 18 potwierdzone w dokumentacji
[źródło: PostgreSQL 18 Release Notes; CREATE TABLE]:

| Własność | Brzmienie dokumentacji | Skutek dla projektu |
|---|---|---|
| `PRIMARY KEY (…, okres WITHOUT OVERLAPS)` | kolumna typu zakresowego; zakresy puste niedopuszczalne; kolumny równości wymagają `btree_gist` | 1 943 okresy o końcu przed początkiem [dane z dysku: kontrola-akty-wersje] trafiają do kwarantanny, nie do tabeli |
| `FOREIGN KEY (…, PERIOD okres)` | referencja musi pokryć cały okres; tabela wskazywana musi mieć klucz `WITHOUT OVERLAPS` | brzmienie nie może wyjść poza okres obowiązywania aktu (157 przypadków w raporcie kontroli) |
| akcje klucza obcego czasowego | `RESTRICT`, `CASCADE`, `SET NULL`, `SET DEFAULT` niedostępne — wyłącznie `NO ACTION` | transakcja wydania zmienia najpierw brzmienia, potem okresy aktu |
| kolumna wyliczana | „Any functions and operators used must be immutable” | patrz niżej |

Katalog funkcji PostgreSQL 18 [źródło: pg_proc.dat, gałąź REL_18_STABLE]:

```
{ oid => '1717', proname => 'convert_to', provolatile => 's', prorettype => 'bytea', ... }
{ oid => '2415', proname => 'textsend',   provolatile => 's', prorettype => 'bytea', ... }
{ oid => '3420', proname => 'sha256', proleakproof => 't', prorettype => 'bytea', ... }   -- immutable
{ oid => '2311', proname => 'md5',    proleakproof => 't', prorettype => 'text', ... }    -- immutable
```

Wyrażenie `sha256(convert_to(tekst, 'UTF8'))` jest więc `STABLE`, a `CREATE TABLE` z taką
kolumną wyliczaną kończy się błędem. Dotyczy to `akty.brzmienie` i
`orzecznictwo.orzeczenie_tresc` w A oraz `akty.brzmienie` w B (i projektu zastanego, z którego
obie konstrukcję przejęły). Rozstrzygnięcie w architekturze rekomendowanej: skrót SHA-256
liczy potok ELT i zapisuje w zwykłej kolumnie `bytea NOT NULL` z `CHECK (length(skrot) = 32)`,
a kontrola wydania porównuje skrót z treścią na próbie.

### 2.6 Rachunek progu 99 % i koszt ocen

| Rachunek | A | B | Weryfikacja [pomiar własny] |
|---|---|---|---|
| przedział | Clopper–Pearson jednostronnie 95 % | Wilson dwustronnie 95 % | oba odtworzone; CP jest dokładny i bardziej konserwatywny (995 z 1 000: CP 0,9895, Wilson 0,9883) |
| korelacja pozycji w zapytaniu | efekt skupień 1,4–2,2 | pominięta | przy 4 200 pozycjach i korelacji 0,1 / 0,3 liczebność efektywna 3 000 / 1 909 |
| szum ocen | kappa ≥ 0,70 | kappa ≥ 0,70 | kappa 0,70 nie ogranicza szumu do poziomu potrzebnego progowi — tabela niżej |

Moc wykazania progu — prawdopodobieństwo, że dolna granica CP ≥ 0,99, przy danej prawdziwej
precyzji [pomiar własny, `wyniki/prog_99.json`]:

| Plan | Liczebność efektywna | Dopuszczalnych błędów | Prawdziwa 0,99 | 0,993 | 0,995 | 0,997 |
|---|---:|---:|---:|---:|---:|---:|
| 4 200 pozycji, bez korelacji | 4 200 | 31 | 0,047 | 0,661 | 0,985 | 1,000 |
| 4 200 pozycji, korelacja 0,3 | 1 909 | 11 | 0,033 | 0,317 | 0,748 | 0,986 |
| 6 100 pozycji, korelacja 0,1 | 4 692 | 35 | 0,042 | 0,687 | 0,991 | 1,000 |
| 6 100 pozycji, korelacja 0,3 | 3 210 | 22 | 0,038 | 0,516 | 0,941 | 1,000 |

Wpływ błędu oceniających po rozjemstwie na precyzję obserwowaną [pomiar własny]:

| Prawdziwa precyzja | Pozycja istotna oceniona jako nieistotna | Pozycja nieistotna oceniona jako istotna | Obserwowana |
|---:|---:|---:|---:|
| 0,995 | 0,5 % | 2 % | 0,9901 |
| 0,995 | 1 % | 5 % | 0,9853 |
| 0,995 | 2 % | 10 % | 0,9756 |
| 0,999 | 1 % | 5 % | 0,9891 |

Wniosek, którego nie wyciągnęła żadna propozycja: **przy błędzie oceny negatywnej rzędu 1 %
system o prawdziwej precyzji 0,999 wykazuje obserwowaną 0,989 i progu nie przekroczy**.
Szum ocen jest dla progu 99 % ważniejszy niż liczebność próby. Stąd w definicji docelowej
rozjemstwo obejmuje **każdą** ocenę negatywną (rozdz. 12.3).

Nakład pracy panelu [pomiar własny: arytmetyka; szacunek: czasy oceny]:

| Wariant | Godzin |
|---|---:|
| A: 1 200 × 20 × 2 × 1,5 min + 1 000 × 10 × 2 × 1 min | 1 533 |
| B: 990 × 25 × 2 × 1,5 min / + 15 % rozjemstwa | 1 238 / 1 423 |
| pula A, 2 oceny, rozjemstwo 15 %, **3 min** na ocenę | 3 910 |
| pula A, 2 oceny, rozjemstwo 15 %, **5 min** na ocenę | 6 517 |

Czas 1,5 min jest realny dla oceny tezy albo przepisu. Dla orzeczenia bez tezy — a tezę ma
29,9 % orzeczeń [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY] — ocena istotności wymaga lektury
fragmentu uzasadnienia przy medianie treści 8 904 znaki; 3–5 min jest założeniem
ostrożniejszym [szacunek]. Plan oceny docelowej ogranicza pulę (rozdz. 12.5).

### 2.7 Ceny i warunki modeli Claude

Porównanie z referencją umiejętności `claude-api` (stan 2026-06-24) [źródło: claude-api]:

| Model | Identyfikator | Wejście / wyjście USD za 1 mln tokenów | Minimum bufora podręcznego | ZDR | Zgodność z A i B |
|---|---|---|---:|---|---|
| Claude Opus 5 | `claude-opus-5` | 5 / 25 | 512 tokenów | dostępny | zgodne |
| Claude Sonnet 5 | `claude-sonnet-5` | 2 / 10 | 1 024 tokeny | referencja nie rozstrzyga | A: „dostępny w ZDR” — niesprawdzalne; B: „wymaga potwierdzenia” — zgodne |
| Claude Haiku 4.5 | `claude-haiku-4-5-20251001` | 1 / 5 | 4 096 tokenów | referencja nie rozstrzyga | zgodne co do ceny; prompt krótszy niż 4 096 tokenów nie trafi do bufora |
| Claude Fable 5.1 | `claude-fable-5-1` | 10 / 50 | 512 tokenów | niedostępny bez odrębnej zgody; wymagana 30-dniowa retencja | zgodne |

Uzupełnienia istotne dla kosztu, pominięte w obu rachunkach:

| Własność | Brzmienie referencji | Skutek |
|---|---|---|
| myślenie adaptacyjne | domyślnie włączone w Sonnet 5 i Opus 5; kosztuje jak tokeny wyjścia | koszt zapytania A i B zaniżony o tokeny myślenia; strojenie przez `effort` |
| tokenizator Sonnet 5 | ok. 30 % więcej tokenów niż Sonnet 4.6 dla tego samego tekstu | B zaznacza to poprawnie; A nie |
| tryb wsadowy | Message Batches niedostępny na Vertex AI | wariant EOG przez Vertex AI (B) wyklucza wsadowe Auto-Tezy przez Claude |
| budżet zadania | beta, minimum 20 000 tokenów | budżet 64 000 z B mieści się w dopuszczalnym zakresie |

### 2.8 Dowód empiryczny: model „Pan Paragraf”

Koordynator przekazał wynik próby modelu Danaco „Pan Paragraf” (DarNah/pan-paragraf, Bielik 11B
dostrojony na danych Danaco LEX). Zapytany o art. 300 k.k. model podał tekst sprzeczny z
brzmieniem: jego „§ 1” był okrojonym § 2 bez znamienia celu udaremnienia wykonania orzeczenia
i bez „usuwa znaki zajęcia”, „§ 2” zawierał słowo nieistniejące i sankcję z innego przepisu,
brakowało rzeczywistych § 1, § 3 i § 4; w tej samej rozmowie model raz twierdził, że nie zna
prawa polskiego, a dwie wiadomości dalej, że zna treść art. 300 k.k.

| Element dowodu | Stan weryfikacji |
|---|---|
| brzmienie art. 300 k.k. w materiale: § 1 niewypłacalność lub upadłość, do lat 3; § 2 cel udaremnienia wykonania orzeczenia, „bądź usuwa znaki zajęcia”, od 3 miesięcy do lat 5; § 3 szkoda wielu wierzycielom, od 6 miesięcy do lat 8; § 4 tryb wnioskowy | **potwierdzone** w `zrodla/akty-prawne/nalegalu-cc0/rozpakowane/prawo-karne/WDU19970880553/index.md`, wiersze 2990–2998 [dane z dysku] |
| odpowiedź modelu | **niesprawdzalne** w tej weryfikacji — relacja koordynatora |

Wniosek wiążący dla architektury rekomendowanej: **treść aktów, brzmienia przepisów i
przytoczenia orzeczeń nie mogą pochodzić z wag żadnego modelu** — ani z modelu otwartego
dostrojonego na danych LEX, ani z modeli Claude. Model językowy wybiera, klasyfikuje i
uzasadnia; tekst prawa wstawia usługa z bazy po identyfikatorze i przesunięciach, a weryfikator
usuwa z odpowiedzi każde powołanie przepisu, którego brzmienia narzędzia nie zwróciły w
bieżącym zadaniu (rozdz. 7.5).

Ocena obu propozycji pod tym kątem:

| Kryterium | A | B |
|---|---|---|
| cytat nie jest tekstem wpisanym przez model | tak — przesunięcia w tekście bazy [A rozdz. 8.3] | częściowo — cytat wpisany przez model, odrzucany, gdy nie ma go dosłownie w treści [B rozdz. 8.4] |
| brzmienie przepisu w odpowiedzi pochodzi z bazy na datę | tak — narzędzie `pobierz_brzmienie` i kontrola daty | tak — narzędzie `brzmienie_na_dzien` i kontrola daty |
| weryfikacja zdań uzasadnienia powołujących przepis | nie | nie; miara „twierdzenia niepoparte ≤ 1 %” na próbie [B rozdz. 11.2] |
| tryb bez API | tryb szybki bez modelu językowego; wariant lokalnego modelu językowego na GPU bez zastrzeżenia co do źródła treści [A rozdz. 5.5, 8.6] | tryb lokalny bez modelu językowego — bezpieczny co do źródła treści [B rozdz. 4.4] |
| Auto-Tezy modelem otwartym (Bielik) | pilotaż ślepy dwóch modeli, próba prawnicza obowiązkowa [A rozdz. 9.7] | pilotaż 1 000 orzeczeń z podwójną oceną, kryterium ≤ 2 % tez sprzecznych [B rozdz. 9.8] |

Tryb lokalny B jest zgodny z wnioskiem, bo nie generuje tekstu. Wariant A z lokalnym modelem
językowym dla trybu poufnego jest dopuszczalny wyłącznie w roli klasyfikatora kandydatów
pobranych z bazy, z tym samym weryfikatorem co tryb z API.

---
## 3. Porównanie propozycji

Oceny w tabelach mają trzy wartości: **A**, **B** albo **synteza** — ta ostatnia oznacza, że
żadna propozycja nie jest lepsza w całości, a architektura rekomendowana (rozdz. 6–11) bierze
z obu po elemencie. Ocena uwzględnia wyniki weryfikacji z rozdz. 2 i ustalenia po 14.09,
których zespoły nie znały.

### 3.1 Osiem punktów formatu

| Punkt formatu | Propozycja A | Propozycja B | Ocena | Lepsza i dlaczego |
|---|---|---|---|---|
| 1 · Proponowana architektura | sześć warstw; jeden klaster i jedna baza PostgreSQL 18 z pięcioma bazami składowymi jako schematami i schematem wydań; OpenSearch i Qdrant jako indeksy pochodne; agent Sonnet 5 [A rozdz. 1.1, 4.1–4.3] | pięć warstw; klaster PostgreSQL 18 z bazą produkcyjną `lex` i roboczą `lex_roboczy`; osiem schematów i rejestr tożsamości tylko do dopisywania; tryb pełny z agentem i tryb lokalny [B rozdz. 4.1–4.4] | zespoły doszły niezależnie do tego samego zestawu silników; różnią się tożsamością bytów i miejscem stagingu | **synteza** — rejestr tożsamości z B odsprzęga przebudowę modułów; staging w tej samej bazie z A pozwala opublikować wydanie jedną transakcją |
| 2 · Uzasadnienie technologii | zapis decyzji z wariantami dla systemu prawdy, wyszukiwarki, wektorów, grafu, modeli i orkestracji; wiąże wybór PostgreSQL 18 z nowością `WITHOUT OVERLAPS` i `PERIOD` [A rozdz. 5] | zapis decyzji z wariantami, w tym Elasticsearch i Morfologik; rozdział „czego projekt nie wprowadza” [B rozdz. 5] | A pisze bez zastrzeżeń, że Sonnet 5 jest „dostępny w ZDR” — w materiałach referencyjnych potwierdzone jest to wyłącznie dla Opus 5 (rozdz. 2.7); B oznacza to jako wymagające potwierdzenia; B powołuje benchmark dostawcy konkurencyjnego rozwiązania (ParadeDB) jako argument przeciw PostgreSQL FTS | **B** — uczciwiej oznacza niepewność; różnica niewielka |
| 3 · Struktura baz danych | pełne DDL; brzmienie z `PRIMARY KEY … WITHOUT OVERLAPS` i kluczem obcym czasowym do okresu obowiązywania aktu; oznaczenia aktu z okresem; właściwość miejscowa z szczeblem; klucze dokumentu ze swoistością [A rozdz. 6] | pełne DDL; rejestr tożsamości aktu, przepisu i orzeczenia; `numer_kanon`; następstwo przepisów; pięć stopni pewności treści; tekst wejściowy wektora jako kolumna wyliczana z `CHECK ≤ 150` [B rozdz. 6] | **oba DDL są niewykonalne w obecnej postaci**: kolumna wyliczana `sha256(convert_to(…))` z funkcją `STABLE` (rozdz. 2.5); B dodatkowo: oznaczenia aktu bez okresu, wykluczenie właściwości bez szczebla, linia z obowiązkowym przepisem wbrew 146 liniom bez przepisu; A: cytowanie z jednym celem wbrew 31 % krawędzi do sygnatury wieloznacznej | **synteza** — integralność czasowa z A, tożsamość i ochrona reguły wektora w schemacie z B, poprawki obu |
| 4 · Architektura indeksowania | katalog indeksów z rozmiarami; trzy postacie pola; synonimy po stronie zapytania; znakowanie dokumentów numerem wydania (`wydanie_od`, `wydanie_do`) i filtr w każdym zapytaniu [A rozdz. 7] | cztery indeksy OpenSearch z podziałem treści na części; trzy warianty analizy polszczyzny wybierane pomiarem; indeksy budowane w cieniu i przełączane aliasem [B rozdz. 7] | znakowanie A obciąża każde zapytanie filtrem i podwaja dokumenty zmienione; przełączanie B oznacza przebudowę indeksu rzędu 45–60 GB po każdym wydaniu, choć tydzień wnosi rząd 1 000 dokumentów | **B** z poprawką — klon indeksu przez dowiązania twarde i wczytanie różnicy zamiast przebudowy (rozdz. 6.6) |
| 5 · Wyszukiwanie semantyczne i agent | dwa tryby; swobodna pętla narzędzi (≤ 6 rund); cytat jako przesunięcia znaków w tekście bazy; fuzja RRF czterech torów; model porządkujący na GPU; odcięcie kalibrowane [A rozdz. 8] | przepływ sterowany kodem z krokami modelu; wektor jako generator kandydatów przepisu z weryfikacją deterministyczną; wektor wyłączony z fuzji po pomiarze; klasyfikacja kandydatów modelem Haiku 4.5; tryb pogłębienia z budżetem zadania [B rozdz. 8] | przepływ B jest testowalny i ma przewidywalny koszt; cytat przez przesunięcia z A wyklucza przeinaczenie przytoczenia konstrukcyjnie; odcięcie kalibrowane z A realizuje założenie „najmniej wyników” | **B** jako szkielet, **A** dla cytatu i odcięcia |
| 6 · Proces aktualizacji | ELT; pobieranie ciągłe i cięcie tygodniowe; schemat `stg_<nr>`; 22 kontrole z wad; kwarantanna źródła przy 5 % naruszeń; plan próby z policzoną mocą; publikacja jedną transakcją; wycofanie różnicą odwrotną [A rozdz. 9] | ELT; osobna baza robocza; 19 reguł; próba wg ISO 2859-1 (sam B zaznacza, że nieodczytana z normy); publikacja różnicy i aliasów; wycofanie trzystopniowe; test regresji po publikacji [B rozdz. 9] | przeniesienie różnicy między dwiema bazami B nie mieści się w jednej transakcji PostgreSQL i wymaga dodatkowego kroku kopiowania; A ma kwarantannę per źródło i kontrolę wolumenu tygodnia | **A** |
| 7 · Linie orzecznicze | pomiar autorytetu w kontekście przepisu (najcenniejszy pomiar obu propozycji dla linii); charakter cytowania; Leiden; siła powiązania; hierarchia z dróg aprobaty; walidacja na 1 115 liniach [A rozdz. 10] | czyszczenie grafu z duplikatów i cytowań w przyszłość; podgrafy przepisów; Leiden; wynik wpływu; stabilność linii między wydaniami (Jaccard) [B rozdz. 10] | oba traktują 4 928 528 krawędzi z `cel_id` jako rozwiązane; żadne nie wykryło, że identyfikatory grafu nie są `danaco_id`, że 31 % krawędzi wskazuje sygnaturę wieloznaczną i że rząd 8 % to historia sprawy (rozdz. 2.4) | **synteza** — autorytet kontekstowy z A, czyszczenie i stabilność z B, bramka jakości grafu z ustaleń po 14.09 |
| 8 · Analiza zalet i wad | tabela obszarów z wadą i sposobem jej ograniczenia; 13 ryzyk z sygnałem ziszczenia [A rozdz. 14–15] | osobne tabele zalet i wad; 13 ryzyk z sygnałem zawodu zabezpieczenia [B rozdz. 14–15] | oba uczciwe; A wiąże każdą wadę z ograniczeniem; oba pomijają ryzyko, że treść prawa trafi do odpowiedzi z wag modelu (rozdz. 2.8) | **A** |

### 3.2 Dwanaście pytań technologicznych

| Pytanie | Propozycja A | Propozycja B | Ocena | Lepsza i dlaczego |
|---|---|---|---|---|
| 1 · Silnik | PostgreSQL 18 (ograniczenia czasowe), OpenSearch, Qdrant [A rozdz. 11] | PostgreSQL 18 (`EXCLUDE USING gist`), OpenSearch, Qdrant [B rozdz. 12] | ten sam wybór; klucz obcy czasowy A wymusza brzmienie w okresie obowiązywania aktu — B tego nie wymusza; PostgreSQL 18 dopuszcza w kluczu czasowym wyłącznie `NO ACTION` (rozdz. 2.5) | **A** |
| 2 · Jedna baza czy wiele | jeden klaster, jedna baza, schematy jako bazy składowe, szew w `powiazania` | jeden klaster, dwie bazy (produkcja, robocza), schematy i rejestr tożsamości | jedna baza z A daje publikację w jednej transakcji; rejestr B daje niezależną przebudowę modułów | **synteza** |
| 3 · Relacje | tabele powiązań z kluczem obcym do jednostki i brzmienia z daty; klucze dokumentu ze swoistością | tabele powiązań z kluczem obcym do tożsamości przepisu; paragraf, źródło, pewność; komentarz–orzeczenie | klucz obcy do brzmienia (A) blokuje przebudowę tabeli brzmień; swoistość (A) jest potrzebna rankingowi | **B** z miarą swoistości z A |
| 4 · Indeksowanie | znakowanie wydaniem | aliasy i indeksy w cieniu | patrz rozdz. 3.1 punkt 4 | **B** z poprawką |
| 5 · Wyszukiwanie semantyczne | agent rozkłada pytanie, wektor zakotwicza hipotezę, graf rozwija, model porządkujący i agent oceniają | agent wyznacza hipotezy, wektor zamienia je na przepisy istniejące, BM25 i klasyfikacja niosą znaczenie treści | oba zgodne z pkt 6 i oba poprawnie oceniają rolę wektora; B dodatkowo zmierzył szkodę wektora w fuzji | **B** |
| 6 · Hybrydowe | RRF czterech torów z cechami | hybryda w potoku: adres zwiera obwód, wektor filtruje przepisy, BM25 porządkuje | fuzja z torem wektorowym obniżyła trafność z 81,9 % do 63,4 % [B]; tor „hipotez przepisów” A nie jest wektorem surowego zapytania, więc nie jest tym samym błędem, ale zależy od jakości hipotez | **B** |
| 7 · Ranking | RRF + cechy → model porządkujący na GPU → ocena listy modelem; odcięcie izotoniczne; LambdaMART po 20 000 par | regresja logistyczna na dziesięciu cechach → klasyfikacja 50 kandydatów modelem Haiku 4.5 | model porządkujący na CPU kosztuje 525–604 ms na kandydata [A], więc bez GPU wypada z drogi zapytania; odcięcie kalibrowane A jest jedynym mechanizmem „najmniej wyników” | **synteza** |
| 8 · Wersjonowanie | FRBR; brzmienie z okresem; klucz czasowy i obcy czasowy; pochodzenie tekstu w pięciu wartościach; kotwice tekstów jednolitych | tożsamość przepisu; `EXCLUDE`; pięć stopni pewności treści; data stosowania odrębna od wejścia w życie; następstwo przy przenumerowaniu; kotwice | B lepiej obsługuje 962 jednostki z brzmieniem obowiązującym i odroczonym obok siebie (data stosowania) i przenumerowania; A lepiej wymusza zgodność z okresem aktu | **synteza** |
| 9 · Linie | autorytet kontekstowy, charakter cytowania, Leiden, hierarchia z dróg aprobaty | czyszczenie grafu, Leiden w podgrafie, wpływ, stabilność | patrz rozdz. 3.1 punkt 7 | **synteza** |
| 10 · Aktualizacje tygodniowe | kalendarz tygodnia, kwarantanna źródła, wycofanie w sekundach | cykl pięciu dni, próba ISO, wycofanie trzystopniowe | patrz rozdz. 3.1 punkt 6 | **A** |
| 11 · Skalowalność > 100 GB | system prawdy rzędu 40 GB, indeks 36–54 GB, jeden węzeł 256 GB + zapasowy | baza rzędu 45 GB, OpenSearch 80–130 GB z repliką na trzech węzłach, razem 320–370 GB z kopiami | oba poprawnie stwierdzają, że objętość nie jest ograniczeniem; B pełniej liczy repliki i kopie i nie uzależnia drogi zapytania od GPU | **B** |
| 12 · Rozbudowa bez przebudowy | cztery punkty rozszerzeń; widoki `api_*` jako kontrakt modułów | nowy schemat, potok i indeks z kluczami do rejestru; nowa kolekcja pod aliasem | rejestr tożsamości (B) i widoki kontraktowe (A) uzupełniają się | **synteza** |

### 3.3 Obie propozycje wobec ustaleń po 14.09

| Ustalenie po propozycjach | Jak radzi sobie A | Jak radzi sobie B | Czego brakuje obu |
|---|---|---|---|
| Graf: identyfikatory `orzeczenia.id` z lex.db, nie `danaco_id` | pomiar A łączył daty po `id` rangi, więc liczby A są poprawne; schemat A wiąże cytowanie z `orzeczenie.id` = numer DanacoLex bez mapy przejścia | pomiar B używał mapy `id → danaco_id` przy powiązaniach, lecz schemat B wymaga numeru DanacoLex bez mapy dla grafu | tabeli identyfikatorów źródłowych i kroku przemapowania przed wczytaniem krawędzi |
| Graf: 31 % krawędzi do sygnatury wieloznacznej, 10,7 % do duplikatów, rząd 8 % historii sprawy | cel wieloznaczny dostaje pewność < 0,5 [A rozdz. 9.5]; kontekst ±600 znaków; brak kategorii historii sprawy | scalenie duplikatów i usunięcie cytowań w przyszłość; kategoria `neutralny` obejmuje historię sprawy | tabeli kandydatów celu, kategorii `historia_sprawy`, tłumienia cytowań szablonowych, zbioru wzorcowego 500 cytowań |
| Graf: kompletność 75–78 %, Portal pokryty w 11–19 %, rekordy id > 3 173 080 bez krawędzi | kolejka rozstrzygania 1 472 236 celów | brak | wydobycia cytowań z nowego materiału i metryki kompletności w horyzoncie źródła |
| Produkt orz-wyższe: W1–W6 (zgubione rekordy, NSA/WSA, sprawy powszechne jako TK/KIO/TSUE/SN, pisma w złych plikach) | kontrole `konflikt-sadu`, `dopasowanie-innej-sygnatury` | reguła `pozycja_nieorzecznicza`, pole `kanal_zrodlowy`, `jezyk` | kontroli „organ sporny” i „sygnatura w dwóch organach” jako reguł wydania |
| Daty WSA/NSA: plik 358 212 korekt | `data_pewnosc`, `data_zrodlo`, `CHECK` rocznika | `pewnosc_daty`, rozstrzygnięcie czterema głosami | wczytania pliku korekt jako źródła daty z własnym pochodzeniem |
| Oś czasu: klucz spłaszczający indeks górny, pole `numer_kanon`, 962 jednostki nierozstrzygalne | `CHECK` wzorca numeru z indeksem Unicode; `stosowanie_od` w zmianie | `numer_kanon` zgodny z poprawką; `data_stosowania` | stanu kwarantanny dla 962 jednostek zamiast wymuszania jednego brzmienia |
| Deduplikacja fizyczna WSA/NSA | grupa tożsamości z egzemplarzem wiodącym (usuwanie logiczne) | `duplikat_do` | tabeli scaleń kierującej cytowania i powiązania z rekordu usuniętego do zachowanego |
| Pozyskania: TSUE 19 372 z 43 014 z treścią PL, TK +938, KIO +1 255, ELI postać O z kodowaniem MacRoman i załącznikami-obrazami | kontrola `tresc-szczatkowa`, wada `zla-diakrytyka` | reguła `zla_diakrytyka`, pole `jezyk` | kontroli kodowania MacRoman jako naprawy odwracalnej, oznaczenia załącznika bez tekstu, horyzontu języka dla TSUE |
| Paczka startowa Auto-Tez 310 485 | zakresy 16 977 / rząd 0,6 mln / rząd 1,8 mln | 16 977 / rząd 500 tys. / rząd 2,2 mln | obie zgodne z paczką; obie przed dowodem z modelu dostrojonego (rozdz. 2.8) |

---

## 4. Mocne i słabe strony

### 4.1 Propozycja A

| Mocne strony | Rozdział A | Słabe strony | Rozdział A |
|---|---|---|---|
| wersjonowanie wymuszane konstrukcją PostgreSQL 18: klucz czasowy, klucz obcy czasowy, oznaczenia aktu z okresem — odrzuca klasy wad z raportu kontroli wersji (12 593 nakładki, 157 brzmień poza okresem) | 6.2, 6.8 | DDL niewykonalny: kolumny wyliczane z `convert_to()` w `akty.brzmienie` i `orzecznictwo.orzeczenie_tresc` | 6.2, 6.3 |
| pomiar autorytetu w kontekście przepisu (art. 415 KC, 286 KK, 86 UPTU) — jedyny dowód, że linie da się porządkować znaczeniem, a nie liczbą cytowań | 10.2 | teza nośna „graf 4,9 mln rozwiązanych cytowań” jako podstawa linii — liczba prawdziwa, kwalifikacja nie (31 % krawędzi do sygnatury wieloznacznej) | 1.1, 10.2 |
| rachunek progu 99 % z przedziałem Clopper–Pearsona jednostronnym i efektem skupień — jedyny, który uwzględnia korelację pozycji w zapytaniu | 12.3 | BM25 „po treści artykułu (bez tytułu)” w rzeczywistości z nagłówkiem w 16,4 % treści; 85,0 % na próbie 400 wobec 81,1 % na komplecie i 78,7 % bez nagłówka | 3.4 |
| 22 kontrole wyprowadzone z wad, kwarantanna per źródło, kontrola wolumenu tygodnia, plan próby ręcznej z policzoną mocą | 9.3, 9.4 | „co najmniej 14,8 % orzeczeń bez przepisu” — różnica liczb z dwóch populacji; w populacji unikalnej jest 20,9 % | 3.6 |
| cytat w odpowiedzi agenta jako przesunięcia w tekście bazy — model nie może przeinaczyć przytoczenia | 8.3 | swobodna pętla agenta (do 6 rund) bez zmierzonego kosztu i czasu; model porządkujący wymaga GPU, bez którego tryb szybki traci piętro rankingu | 8.3, 8.4 |
| odcięcie kalibrowane jako realizacja „najmniej wyników przy maksymalnej trafności” | 8.5 | znakowanie dokumentów indeksu numerem wydania — filtr w każdym zapytaniu i sprzątanie postaci | 7.4 |
| rachunek kosztu Auto-Tez i klasyfikacji charakteru cytowań w trzech wariantach modelu | 9.7, 10.3 | „Sonnet 5 dostępny w ZDR” bez podstawy w materiałach; wariant lokalnego modelu językowego dla trybu poufnego bez zastrzeżenia, że model nie może być źródłem treści prawa | 5.5, 8.6 |

### 4.2 Propozycja B

| Mocne strony | Rozdział B | Słabe strony | Rozdział B |
|---|---|---|---|
| rejestr tożsamości tylko do dopisywania — powiązania wskazują tożsamość, więc tabele brzmień da się przebudować bez naruszania 17,4 mln powiązań | 6.2 | DDL niewykonalny: `akty.brzmienie.skrot_tresci` z `convert_to()`; `numer_ewidencyjny NOT NULL` bez drogi dla 44 436 pozycji Portalu bez numeru | 6.3, 6.2 |
| reguła wektorowania zapisana jako ograniczenie bazy: tekst wejściowy wyliczany, `CHECK ≤ 150`, brak kolumny na inny tekst | 6.9 | „45 987 kluczy przepisu (akt, numer)” — 1 761 z nich nie ma numeru albo aktu, więc nie może mieć wektora; kluczy zgodnych z regułą jest 44 226 | 2.2, 3.2 |
| pomiar szkody wektora w fuzji rang (81,9 % → 63,4 %) i decyzja o niewłączaniu go do rankingu opisowego | 3.3, 8.6 | „rozbiór regułowy 100 %” jako podstawa osiągalności progu adresowego — zapytania generowano z tej samej tablicy, której używa rozbiór; wynik okrężny | 3.3, 11.6 |
| przepływ agenta sterowany kodem — stała kolejność, mierzalny koszt 0,07 USD na zapytanie, tryb pogłębienia z budżetem | 8.1, 8.5, 8.7 | `akt_oznaczenie` bez okresu: skrót nie może wskazywać różnych aktów w różnych latach; wykluczenie właściwości miejscowej bez szczebla odrzuci poprawne dane dla sądu rejonowego i okręgowego tej samej gminy | 6.3, 6.6 |
| pomiar długości tytułów (91,2 % ustaw i rozporządzeń w mocy ponad 100 znaków) i reguła rozwinięcia tytułu dla wszystkich aktów | 3.4 | dwie bazy (produkcja, robocza) — publikacja różnicy nie mieści się w jednej transakcji | 6.1, 9.7 |
| data stosowania odrębna od wejścia w życie, następstwo przepisów, pięć stopni pewności treści | 6.3, 9.6 | rachunek progu ignoruje korelację pozycji w zapytaniu (840 zapytań × 5 pozycji traktowane jak 4 200 niezależnych ocen); przedział Wilsona dwustronny | 11.5 |
| test trzech analizatorów polszczyzny na parach przeciwstawnych przed wyborem | 5.2 | linia z obowiązkowym przepisem (`przepis_id NOT NULL`) — 146 linii zastanych nie ma przepisu | 6.7 |
| uczciwe oznaczenie niepewności ZDR i kosztu tokenów polszczyzny | 8.7, 8.8 | tryb lokalny i przebudowa indeksów po publikacji tworzą okno, w którym baza jest w wydaniu N+1, a indeksy w N | 4.4, 9.7 |

---

## 5. Wybór: architektura trzecia

### 5.1 Dlaczego ani A, ani B

Żadna propozycja nie nadaje się do przyjęcia bez zmian z czterech powodów, z których każdy
jest sprawdzalny:

| Powód | A | B | Podstawa |
|---|---|---|---|
| DDL nie przejdzie `CREATE TABLE` | tak (2 tabele) | tak (1 tabela) | `convert_to` ma `provolatile => 's'` w katalogu PostgreSQL 18 [źródło: pg_proc.dat] |
| model grafu nie przyjmie stanu faktycznego (identyfikatory, cele wieloznaczne, duplikaty) | tak | tak | rozdz. 2.4 [pomiar własny] |
| błąd liczby nośnej w rozdziale decyzyjnym | BM25 85 % z przeciekiem nagłówka; 14,8 % bez przepisu | 45 987 kluczy z kluczami bez numeru; 100 % rozbioru okrężne | rozdz. 2.2–2.3 [pomiar własny] |
| brak jawnej zasady, że treść prawa w odpowiedzi pochodzi wyłącznie z bazy | częściowo (cytat przez przesunięcia) | częściowo (cytat dosłowny) | rozdz. 2.8 |

Obie propozycje są przy tym wysokiej jakości i w większości zbieżne. Architektura trzecia nie
jest nową koncepcją, lecz syntezą z poprawkami: zachowuje wspólny zestaw silników, bierze
lepsze rozstrzygnięcie w każdym punkcie spornym i usuwa wady wykryte weryfikacją.

### 5.2 Co przejęto, co poprawiono

| Element | Źródło | Zmiana wobec źródła |
|---|---|---|
| PostgreSQL 18 jako system prawdy, jeden klaster, jedna baza, schematy jako bazy składowe | A | staging jako schemat `stg_<nr>` w tej samej bazie, z osobną rolą i przestrzenią tabel |
| rejestr tożsamości aktu, przepisu, orzeczenia; tylko dopisywanie | B | dołożone: tabela identyfikatorów źródłowych (lex.db `id`, `danaco_id`, Portal, ECLI, CELEX), tabela scaleń duplikatów, numer DanacoLex nadawany z sekwencji |
| brzmienie z kluczem czasowym i kluczem obcym czasowym do okresu aktu | A | klucz do tożsamości przepisu zamiast jednostki; data stosowania z B; skrót treści liczony w ELT |
| oznaczenia aktu z okresem obowiązywania | A | — |
| właściwość miejscowa z szczeblem w wykluczeniu | A | powód braku rodzaju spraw z B |
| tekst wejściowy wektora jako kolumna wyliczana z ograniczeniem długości | B | zapis numeru artykułu z indeksem górnym jak w `numer_kanon`; brak wektora dla powiązań bez numeru artykułu |
| klucze dokumentu ze swoistością przepisu | A | — |
| cytowanie z jednym celem | A, B | zastąpione cytowaniem z kandydatami celu, kontekstem ±300 znaków i kategorią `historia_sprawy` |
| indeksy OpenSearch z podziałem treści na części, analiza wybierana pomiarem | B | test przeczeń na 500 przymiotnikach z A |
| publikacja indeksów | A (znakowanie), B (aliasy) | indeks nazwany numerem wydania, tworzony klonem przez dowiązania twarde i różnicą tygodnia, a usługa zapytań odczytuje numer wydania aktywnego z bazy |
| przepływ agenta sterowany kodem, tryb pogłębienia | B | cytat jako przesunięcia (A); weryfikator obejmuje każde powołanie przepisu w uzasadnieniu |
| odcięcie kalibrowane | A | — |
| kontrole wydania | A (22), B (19) | połączone i uzupełnione o kontrole z ustaleń po 14.09 (rozdz. 10.2) |
| autorytet kontekstowy, charakter cytowania, Leiden, stabilność linii | A, B | bramka jakości grafu przed publikacją linii automatycznych |
| definicja progu 99 % | A (precyzja, CP, skupienia), B (koniunkcja miar) | rozjemstwo wszystkich ocen negatywnych, szum ocen w rachunku, zbiór adresowy z odwołań rzeczywistych |

---
## 6. Architektura rekomendowana

### 6.1 Warstwy i przepływ danych

Diagram pokazuje warstwy systemu, kierunek zależności i miejsce każdego silnika.

```
┌───────────────────────────────────────────────────────────────────────────────────────┐
│ DOSTĘP      API zapytań: tryb lokalny · tryb pełny · pogłębienie · przeglądarka bazy  │
├───────────────────────────────────────────────────────────────────────────────────────┤
│ AGENT       przepływ sterowany kodem · kroki modelu (Sonnet 5 · Haiku 4.5 · Opus 5)   │
│             bramka poufności · weryfikator odpowiedzi (treść prawa wyłącznie z bazy)  │
├───────────────────────────────────────────────────────────────────────────────────────┤
│ WYSZUKIWANIE rozbiór adresowy · rozstrzyganie przepisu (słownik → wektor pkt 6)       │
│             BM25 · rozwinięcie przepis → dokumenty · ranking cechami · odcięcie       │
├───────────────────────────────────────────────────────────────────────────────────────┤
│ INDEKSY     OpenSearch: indeksy nazwane numerem wydania · Qdrant: kolekcja wydania    │
│ (pochodne)  PostgreSQL: tabele wyliczane (autorytet, linie, swoistość)                │
├───────────────────────────────────────────────────────────────────────────────────────┤
│ SYSTEM      PostgreSQL 18, jedna baza `lex`: tozsamosc · akty · orzecznictwo ·        │
│ PRAWDY      interpretacje · komentarze · instytucje · powiazania · wyszukiwanie ·     │
│             linie · wspolne · wydania · stg_<nr> (staging)                            │
├───────────────────────────────────────────────────────────────────────────────────────┤
│ POZYSKANIE  strefa surowa: pliki niezmienne ze skrótem SHA-256 i metryką pobrania     │
│             ELI · Portal MS · sn.pl · CELLAR · IPO TK · UZP KIO · dostawy komentarzy  │
└───────────────────────────────────────────────────────────────────────────────────────┘
      zależności wyłącznie w dół; indeksy odtwarzalne w całości z systemu prawdy
```

Legenda: `stg_<nr>` — schemat stagingu wydania o numerze `<nr>`; „pkt 6” — reguła
wektorowania ze zlecenia.

| Warstwa | Źródło prawdy | Odtworzenie po utracie | Kopia |
|---|---|---|---|
| pozyskanie | tak, dla materiału bez drugiego źródła (CBOSA, standardyprawa) | ponowne pobranie tam, gdzie kanał żyje | pełna, poza węzłami produkcyjnymi |
| system prawdy | tak | kopia podstawowa + archiwum dziennika zapisu | ciągła |
| indeksy | nie | klon wydania poprzedniego albo przebudowa z systemu prawdy | migawka tygodniowa |
| wyszukiwanie, agent, dostęp | nie | wdrożenie kodu | repozytorium kodu |

### 6.2 Moduły i reguła zależności

| Moduł | Właściciel danych | Udostępnia | Wymaga |
|---|---|---|---|
| `tozsamosc` | identyfikatory aktu, przepisu, orzeczenia; identyfikatory źródłowe; scalenia | klucze `tozsamosc.*.id` | nic |
| `akty` | okresy obowiązywania, wersje, brzmienia, zmiany, oznaczenia aktu, kotwice | widoki `akty.api_*` | `tozsamosc` |
| `orzecznictwo` | metryka, treść, tezy, streszczenia, egzemplarze kanałów | widoki `orzecznictwo.api_*` | `tozsamosc`, `instytucje` |
| `interpretacje` | interpretacje podatkowe | widok metryki | `tozsamosc` |
| `komentarze` | publikacje, komentarze, licencje | widoki `komentarze.api_*` | `tozsamosc` |
| `instytucje` | podmioty, jednostki, identyfikatory, adresy, właściwość | widoki `instytucje.api_*` | `tozsamosc` |
| `powiazania` | orzeczenie–przepis, komentarz–przepis, komentarz–orzeczenie, cytowania i kandydaci celu, klucze dokumentu | widoki `powiazania.api_*` | `tozsamosc` |
| `wyszukiwanie` | teksty wejściowe wektora, przypisanie przepis → tekst wejściowy, słownik pojęć, wagi rankingu | tablica tekstów wejściowych, zasilanie indeksów | `tozsamosc`, `akty` (rozwinięcie tytułu) |
| `linie` | autorytet, linie, członkostwo, siła powiązania | widoki `linie.api_*` | `powiazania`, `orzecznictwo` |
| `wydania` | wydania, wskaźnik aktywny, zmiany wierszy, kontrole, kwarantanna, horyzonty | numer wydania aktywnego | wszystkie moduły danych |
| `agent` | brak danych trwałych poza dziennikiem zapytań | usługa trybu pełnego | `wyszukiwanie` przez narzędzia |

Reguła zależności: moduł zapisuje wyłącznie do własnego schematu (rola bazodanowa z
`INSERT`/`UPDATE` na jednym schemacie), czyta cudze dane wyłącznie przez widoki `api_*` albo
klucze `tozsamosc`; klucze obce między schematami wskazują wyłącznie `tozsamosc` i słowniki
`wspolne`, z jednym wyjątkiem — `orzecznictwo` → `instytucje` (sąd wydający). Test w potoku
budowy odczytuje `pg_constraint` i `pg_depend` i odrzuca zmianę, która tworzy cykl albo klucz
obcy spoza tej listy.

```
akty ─────────┐
orzecznictwo ─┤
interpretacje ┤
komentarze ───┼──► tozsamosc ◄── powiazania ◄── linie
instytucje ───┘        ▲
orzecznictwo ──► instytucje            wyszukiwanie ──► tozsamosc · akty (api_*)
wydania ──► wszystkie moduły danych    agent ──► wyszukiwanie (narzędzia)
```

Legenda: strzałka `A ──► B` znaczy „A zależy od B”.

### 6.3 Silnik i podział baz — zapis decyzji

**Kontekst.** Wymogi wiążące: wersjonowanie bez nakładania okresów, integralność 17,4 mln
powiązań i 6,4 mln cytowań, bazy składowe łatwe w modernizacji (decyzja 3), publikacja po
weryfikacji (pkt 3 zlecenia), wycofanie wydania.

| Wariant | Za | Przeciw | Rozstrzygnięcie |
|---|---|---|---|
| **PostgreSQL 18, jedna baza, schematy jako bazy składowe, rejestr tożsamości** | klucz czasowy i obcy czasowy (rozdz. 2.5); klucze obce do tożsamości przez schematy; staging i publikacja w jednej transakcji | awaria klastra zabiera wszystkie bazy składowe | **wybrany** |
| PostgreSQL 18, baza produkcyjna i robocza (B) | izolacja obciążenia stagingu | publikacja różnicy nie mieści się w jednej transakcji; kopiowanie między bazami to dodatkowy krok z własnym stanem błędu | odrzucony — izolację daje osobna rola, przestrzeń tabel i limit zasobów roli |
| osobne bazy na bazę składową z `postgres_fdw` | fizyczne rozdzielenie | klucz obcy niemożliwy; złączenie masowe +63 % [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY] | odrzucony |
| SQLite, DuckDB | stan zastany, szybki przegląd | brak typu zakresu i ograniczenia wykluczającego; jeden pisarz | DuckDB wyłącznie jako przystawka analityczna nad eksportem |
| baza grafowa jako system prawdy | przejścia wieloskokowe | drugi system prawdy; graf 4,9 mln krawędzi liczy się wsadowo w sekundach [A, B] | odrzucony |

**Konsekwencje.** Replika strumieniowa i odtworzenie do punktu w czasie są obowiązkowe.
Instalacja PostgreSQL 18 i OpenSearch wymaga zgody Operatora (decyzja 8); rejestr środowiska
podaje „Docker nie zainstalowany” [dane z dysku: START.md], zlecenie — „Docker dostępny przez
sudo”; droga instalacji jest przedmiotem decyzji z rozdz. 15.1.

### 6.4 Model danych — tabele kluczowe

Poniższe DDL obejmuje tabele, w których architektura rekomendowana różni się od A albo B.
Tabele przejęte bez zmian wskazuje tabela pod DDL.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS ltree;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- tożsamość: tylko dopisywanie (rola aplikacji bez UPDATE i DELETE)
CREATE SEQUENCE tozsamosc.numer_ewidencyjny_seq;     -- przy wczytaniu: setval na największy numer + 1
CREATE TABLE tozsamosc.orzeczenie (
  id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  numer_ewidencyjny text NOT NULL UNIQUE
                    DEFAULT 'DanacoLex' || nextval('tozsamosc.numer_ewidencyjny_seq')
                    CHECK (numer_ewidencyjny ~ '^DanacoLex[0-9]+$'),
  utworzono_w_wydaniu int NOT NULL
);
CREATE TABLE tozsamosc.orzeczenie_identyfikator (       -- mapa przejścia dla grafu i kanałów
  orzeczenie_id bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  system  text NOT NULL CHECK (system IN ('lex_db_id','danaco_id','portal_pid','sn_id',
                                          'ecli','celex','ipo_tk','uzp_kio')),
  wartosc text NOT NULL,
  PRIMARY KEY (system, wartosc)
);
CREATE TABLE tozsamosc.orzeczenie_scalenie (            -- deduplikacja fizyczna WSA/NSA
  usuniete_id   bigint PRIMARY KEY REFERENCES tozsamosc.orzeczenie(id),
  zachowane_id  bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  kryterium     text   NOT NULL,                        -- ten sam sąd i ta sama treść
  wydanie_nr    int    NOT NULL,
  CHECK (usuniete_id <> zachowane_id)
);
CREATE TABLE tozsamosc.akt (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  eli        text NOT NULL UNIQUE,                      -- DU/1964/93 · MP/… · CELEX dla aktów UE
  publikator text NOT NULL CHECK (publikator IN ('DU','MP','EU','LOK')),
  utworzono_w_wydaniu int NOT NULL,
  CHECK (publikator IN ('EU','LOK') OR eli ~ '^(DU|MP)/[0-9]{4}/[0-9]+$')
);
CREATE TABLE tozsamosc.przepis (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id      bigint NOT NULL REFERENCES tozsamosc.akt(id),
  numer_kanon text   NOT NULL CHECK (numer_kanon ~ '^[0-9]+[a-z]{0,3}(\^[0-9]+)?$'),  -- 22^1
  numer_druk  text   NOT NULL,                          -- 22¹
  sciezka     ltree  NOT NULL,
  utworzono_w_wydaniu int NOT NULL,
  UNIQUE (akt_id, numer_kanon),
  UNIQUE (id, akt_id)                                   -- cel klucza złożonego z brzmienia
);
CREATE TABLE tozsamosc.przepis_nastepstwo (
  przepis_id          bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  przepis_nastepca_id bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  data_zmiany         date   NOT NULL,
  akt_zmieniajacy_id  bigint REFERENCES tozsamosc.akt(id),
  PRIMARY KEY (przepis_id, przepis_nastepca_id),
  CHECK (przepis_id <> przepis_nastepca_id)
);

-- akty: okres obowiązywania, oznaczenia z okresem, brzmienia
CREATE TABLE akty.akt_obowiazywanie (
  akt_id      bigint    NOT NULL REFERENCES tozsamosc.akt(id),
  obowiazuje  daterange NOT NULL,
  stan_konca  text      NOT NULL CHECK (stan_konca IN ('obowiazuje','uchylony','wygasl',
                                         'utracil_moc_wyrok_tk','koniec_nieustalony')),
  zrodlo_daty text      NOT NULL,
  PRIMARY KEY (akt_id, obowiazuje WITHOUT OVERLAPS)
);
CREATE TABLE akty.oznaczenie_aktu (
  oznaczenie text      NOT NULL,                        -- KC · k.c. · WDU19640160093 · KKW
  rodzaj     text      NOT NULL CHECK (rodzaj IN ('skrot_urzedowy','skrot_potoczny','isap',
                                                    'eli','nazwa_dopelniacz','tytul_wersalikami')),
  akt_id     bigint    NOT NULL REFERENCES tozsamosc.akt(id),
  obowiazuje daterange NOT NULL DEFAULT '(,)',
  PRIMARY KEY (oznaczenie, rodzaj, obowiazuje WITHOUT OVERLAPS)
);
CREATE TYPE akty.pewnosc_tresci AS ENUM ('tekst_ujednolicony_sejm','tekst_jednolity_ogloszony',
  'tekst_ogloszony_bez_zmian','rekonstrukcja_zgodna_z_kotwica','rekonstrukcja_bez_kotwicy');
CREATE TABLE akty.brzmienie (
  id             bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
  przepis_id     bigint    NOT NULL,
  akt_id         bigint    NOT NULL,
  obowiazuje     daterange NOT NULL,                    -- od wejścia w życie brzmienia
  stosowanie_od  date,                                  -- odroczone stosowanie
  tekst          text      NOT NULL,
  skrot_tresci   bytea     NOT NULL CHECK (length(skrot_tresci) = 32),  -- SHA-256 z ELT
  pewnosc_tresci akty.pewnosc_tresci NOT NULL,
  kotwica_od_id  bigint,
  kotwica_do_id  bigint,
  zmiana_id      bigint,
  wydanie_nr     int       NOT NULL,
  PRIMARY KEY (przepis_id, obowiazuje WITHOUT OVERLAPS),
  FOREIGN KEY (przepis_id, akt_id) REFERENCES tozsamosc.przepis (id, akt_id),
  FOREIGN KEY (akt_id, PERIOD obowiazuje) REFERENCES akty.akt_obowiazywanie (akt_id, PERIOD obowiazuje),
  CHECK (stosowanie_od IS NULL OR stosowanie_od >= lower(obowiazuje)),
  CHECK (pewnosc_tresci <> 'rekonstrukcja_zgodna_z_kotwica' OR kotwica_do_id IS NOT NULL)
);

-- powiązania: do tożsamości; akt bez numeru artykułu dopuszczony, bez wektora
CREATE TABLE powiazania.orzeczenie_przepis (
  orzeczenie_id bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  akt_id        bigint NOT NULL REFERENCES tozsamosc.akt(id),
  przepis_id    bigint REFERENCES tozsamosc.przepis(id),   -- NULL: powiązanie z aktem jako całością
  paragraf      text   NOT NULL DEFAULT '',
  surowy        text,
  zrodlo        text   NOT NULL CHECK (zrodlo IN ('tekst','portalms-xlexlink','eureka-przepisy',
                                   'przypisanie','przypisanie-sekcja','teza','model')),
  pewnosc       real   NOT NULL CHECK (pewnosc BETWEEN 0 AND 1),
  UNIQUE NULLS NOT DISTINCT (orzeczenie_id, akt_id, przepis_id, paragraf, zrodlo)
);
CREATE TABLE powiazania.dokument_przepis_swoistosc (    -- wyliczana w wydaniu
  orzeczenie_id bigint NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  przepis_id    bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  swoistosc     real   NOT NULL,                        -- ln(N / orzeczeń przy przepisie)
  wiodacy       boolean NOT NULL DEFAULT false,
  PRIMARY KEY (orzeczenie_id, przepis_id)
);
CREATE UNIQUE INDEX dokument_jeden_wiodacy ON powiazania.dokument_przepis_swoistosc (orzeczenie_id) WHERE wiodacy;
CREATE INDEX dokument_przepis_odwrotny ON powiazania.dokument_przepis_swoistosc (przepis_id, swoistosc DESC);

-- cytowania z kandydatami celu
CREATE TABLE powiazania.cytowanie (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  zrodlo_id      bigint   NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  sygnatura_celu text     NOT NULL,
  wystapien      smallint NOT NULL CHECK (wystapien > 0),
  kontekst       text,                                  -- okno ±300 znaków pierwszej wzmianki
  charakter      text     NOT NULL DEFAULT 'nieustalony' CHECK (charakter IN ('aprobata','odmienne',
                   'rozroznienie','powolanie_neutralne','historia_sprawy','szablonowe','nieustalony')),
  stan_celu      text     NOT NULL CHECK (stan_celu IN ('jednoznaczny','wieloznaczny','nierozwiazany')),
  UNIQUE (zrodlo_id, sygnatura_celu)
);
CREATE TABLE powiazania.cytowanie_kandydat (
  cytowanie_id bigint  NOT NULL REFERENCES powiazania.cytowanie(id),
  cel_id       bigint  NOT NULL REFERENCES tozsamosc.orzeczenie(id),
  pewnosc      real    NOT NULL CHECK (pewnosc BETWEEN 0 AND 1),
  sposob       text    NOT NULL CHECK (sposob IN ('sygnatura_organ_data','kontekst','scalenie','przeglad')),
  wybrany      boolean NOT NULL DEFAULT false,
  PRIMARY KEY (cytowanie_id, cel_id)
);
CREATE UNIQUE INDEX cytowanie_jeden_wybrany ON powiazania.cytowanie_kandydat (cytowanie_id) WHERE wybrany;
CREATE INDEX cytowanie_kandydat_cel ON powiazania.cytowanie_kandydat (cel_id) WHERE wybrany;

-- reguła pkt 6 jako ograniczenie bazy
CREATE TABLE wyszukiwanie.wejscie_wektora (
  id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  oznaczenie_jednostki text NOT NULL CHECK (oznaczenie_jednostki IN ('art.','§')),  -- § w rozporządzeniach
  numer_artykulu     text NOT NULL CHECK (numer_artykulu ~ '^[0-9]+[a-z]{0,3}[⁰¹²³⁴⁵⁶⁷⁸⁹]*$'),
  numer_aktu         text NOT NULL,                     -- ELI albo CELEX
  rozwiniecie_tytulu varchar(100) NOT NULL,
  tekst              text GENERATED ALWAYS AS
                     (oznaczenie_jednostki || ' ' || numer_artykulu || ' | ' || numer_aktu || ' | ' || rozwiniecie_tytulu) STORED,
  wersja_szablonu    smallint NOT NULL,
  model              text NOT NULL,
  UNIQUE (oznaczenie_jednostki, numer_artykulu, numer_aktu, rozwiniecie_tytulu, wersja_szablonu, model),
  CHECK (char_length(oznaczenie_jednostki) + char_length(numer_artykulu) + char_length(numer_aktu)
         + char_length(rozwiniecie_tytulu) + 7 <= 150)
);
CREATE TABLE wyszukiwanie.przepis_wejscie (
  przepis_id bigint NOT NULL REFERENCES tozsamosc.przepis(id),
  wejscie_id bigint NOT NULL REFERENCES wyszukiwanie.wejscie_wektora(id),
  wersja_szablonu smallint NOT NULL,
  PRIMARY KEY (przepis_id, wersja_szablonu)
);

-- instytucje: wykluczenie ze szczeblem
CREATE TABLE instytucje.wlasciwosc_miejscowa (
  instytucja_id bigint    NOT NULL REFERENCES instytucje.instytucja(id),
  obszar_teryt  text      NOT NULL,
  szczebel      text      NOT NULL CHECK (szczebel IN ('rejonowy','okregowy','apelacyjny','administracyjny')),
  rodzaj_spraw  text      NOT NULL REFERENCES wspolne.rodzaj_spraw(kod),
  obowiazuje    daterange NOT NULL,
  podstawa_akt_id bigint  REFERENCES tozsamosc.akt(id),
  EXCLUDE USING gist (obszar_teryt WITH =, szczebel WITH =, rodzaj_spraw WITH =, obowiazuje WITH &&)
);
```

Kolumna `tekst` w `wyszukiwanie.wejscie_wektora` łączy wartości typu `text` operatorem `||`,
który jest `IMMUTABLE`, więc kolumna wyliczana jest dopuszczalna (w odróżnieniu od
`convert_to` z rozdz. 2.5). Stała 7 w `CHECK` to długość członów stałych: spacji po oznaczeniu
jednostki i dwóch separatorów ` | `.

| Tabela | Przejęta z | Zmiana |
|---|---|---|
| `akty.zmiana` (data wejścia, data stosowania, akt zmieniający, pewność z powodem) | B rozdz. 6.3 | klucz do `tozsamosc.przepis` |
| `akty.kotwica_tekstu_jednolitego`, `akty.tekst_zrodlowy` (postać U/T/H/O/W, wady) | B rozdz. 6.3, A rozdz. 6.2 | wada `kodowanie_macroman` dla postaci O z lat 2004–2009 |
| `orzecznictwo.orzeczenie` (organ, sąd z konfliktem, sygnatura, data z pewnością i źródłem, rodzaj, czynność nierozstrzygająca, ECLI, CELEX, język) | A rozdz. 6.3 + B rozdz. 6.4 | klucz `orzeczenie_id` do `tozsamosc`; pole `data_zrodlo` przyjmuje wartość `korekta_wsa_nsa` |
| `orzecznictwo.orzeczenie_tresc` partycjonowana po organie | A rozdz. 6.3 | skrót treści liczony w ELT |
| `orzecznictwo.teza` (postać, pochodzenie, model, wersja polecenia, wierność, stan przeglądu) | A rozdz. 6.3 | wartość `pochodzenie = 'autoteza_model'` bez stanu `zatwierdzona` nie jest cechą rankingu „ma tezę” |
| `komentarze.*` z przypięciem do brzmienia z daty stanu prawnego i do orzeczeń | A rozdz. 6.4 + B rozdz. 6.5 | — |
| `instytucje.instytucja`, `identyfikator`, `adres`, `wlasciwosc_rzeczowa`, jednostka z powodem braku rodzaju spraw | A rozdz. 6.5 + B rozdz. 6.6 | — |
| `wydania.wydanie`, `wskaznik`, `zmiana_wiersza`, `kontrola`, `kwarantanna`, `horyzont` | A rozdz. 6.7 | — |
| `linie.linia`, `czlonek`, `autorytet`, `powiazanie` | A rozdz. 6.6 + B rozdz. 6.7 | `przepis_id` dopuszcza `NULL` (146 linii bez przepisu); stan `nieaktywna` z odsyłaczem do następczyni zamiast „wygaszona” |

### 6.5 Relacje i graf cytowań

Schemat encji i relacji między bazami składowymi; strzałka wskazuje encję wskazywaną kluczem
obcym.

```
                     ┌─────────────────────────┐
                     │ tozsamosc.akt           │◄─────────────── akty.akt_obowiazywanie
                     └───────────▲─────────────┘                     ▲ PERIOD
                                 │                                    │
akty.oznaczenie_aktu ────────────┤                    akty.brzmienie ─┘
                     ┌───────────┴─────────────┐          │
                     │ tozsamosc.przepis       │◄─────────┘
                     └──▲────────▲────────▲────┘
                        │        │        └──────── wyszukiwanie.przepis_wejscie ──► wejscie_wektora
   powiazania.orzeczenie_przepis │
                        │   komentarze.komentarz_przepis
                        ▼
                     ┌─────────────────────────┐        tozsamosc.orzeczenie_identyfikator
                     │ tozsamosc.orzeczenie    │◄─────── tozsamosc.orzeczenie_scalenie
                     └──▲────────▲────────▲────┘
                        │        │        └──────── powiazania.cytowanie_kandydat ◄── powiazania.cytowanie
        orzecznictwo.orzeczenie  └──────── linie.czlonek ──► linie.linia ──► tozsamosc.przepis
                        │
                        └──► instytucje.instytucja
```

Legenda: `PERIOD` — klucz obcy czasowy PostgreSQL 18.

Przebieg wczytania grafu zastanego do schematu — kolejność wiążąca, bo pominięcie kroku 1
daje 99,9997 % błędnych par (rozdz. 2.4):

```
 1 mapa id → tożsamość     lex.db `id` i `danaco_id` z plików treści → tozsamosc.orzeczenie_identyfikator
 2 scalenia                rekordy usunięte deduplikacją → tozsamosc.orzeczenie_scalenie
 3 krawędź                 (zrodlo: id → tożsamość zachowana, sygnatura_celu, wystapien) → powiazania.cytowanie
 4 kandydaci celu          wszystkie rekordy o sygnaturze celu po normalizacji → cytowanie_kandydat
                           rozstrzygnięcie: organ z kodu repertorium, data celu ≤ data źródła, sąd
 5 kontekst                okno ±300 znaków z treści źródła
 6 charakter               klasyfikacja okna: aprobata · odmienne · rozróżnienie · neutralne ·
                           historia sprawy · szablonowe (model wsadowy)
 7 wybór kandydata         jeden `wybrany` przy pewności ≥ progu; poniżej — `stan_celu = 'wieloznaczny'`
 8 wydobycie z nowego      Portal (pokrycie 11–19 %), SN i TK 2026 (id > 3 173 080) → te same kroki
```

### 6.6 Indeksowanie

| Magazyn | Indeks | Zawartość | Rozmiar | Budowa od zera | Wydanie tygodniowe |
|---|---|---|---:|---:|---|
| PostgreSQL | klucze czasowe GiST | brzmienia, okresy, oznaczenia, właściwość | w rozmiarze tabel | przy wczytaniu | transakcja wydania |
| PostgreSQL | btree adresowe | `eli`, `numer_kanon`, `sygnatura_norm`, `numer_ewidencyjny`, ECLI, CELEX, identyfikatory źródłowe | rząd 1,5 GB [A] | minuty | transakcja wydania |
| PostgreSQL | GIN trygramowy | `sygnatura_norm` z błędem | rząd 0,3 GB [szacunek] | minuty | transakcja wydania |
| PostgreSQL | btree odwrotny swoistości | przepis → dokumenty malejąco po swoistości | rząd 0,5 GB [szacunek] | sekundy | przeliczenie w wydaniu |
| OpenSearch | `lex_orzeczenia_w<nr>` | części treści (nagłówek, sentencja, akapity uzasadnienia do 2 000 znaków), metryka, przepisy, gałąź, autorytet | 35–60 GB na kopię podstawową [B; do pomiaru na próbie 5 %] | 1–4 h [szacunek] | klon + różnica |
| OpenSearch | `lex_tezy_w<nr>` | tezy z postacią i pochodzeniem, streszczenia | rząd 1,5 GB [A] | minuty | klon + różnica |
| OpenSearch | `lex_brzmienia_w<nr>` | brzmienia z zakresem dat i pewnością treści | 3–6 GB [A] | minuty | klon + różnica |
| OpenSearch | `lex_komentarze_w<nr>`, `lex_instytucje_w<nr>` | części komentarzy, instytucje | < 0,2 GB [A] | sekundy | klon + różnica |
| Qdrant | `przepisy_w<nr>` | jeden punkt na niepowtarzalny tekst wejściowy; wektor gęsty 1 024 i rzadki BGE-M3 z tego samego tekstu | rząd 6 GB dla 1 mln [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY] | 6,4–12,5 h liczenia zależnie od obciążenia [pomiar własny] + zasilenie | kopia kolekcji poprzedniej + nowe punkty |

**Publikacja indeksów — rozstrzygnięcie.** Indeks wydania powstaje przed transakcją
publikacji: indeks wydania bieżącego ma blokadę zapisu, jest klonowany (OpenSearch tworzy
dowiązania twarde do segmentów źródła) [źródło: OpenSearch Clone Index API], a do klonu
wczytuje się różnicę tygodnia ze `stg_<nr>`. Usługa zapytań na początku każdego żądania czyta
numer wydania aktywnego z `wydania.wskaznik` i kieruje zapytania do indeksów o tym numerze.
Wynik:

| Własność | Znakowanie A | Aliasy B | Rekomendacja |
|---|---|---|---|
| filtr w każdym zapytaniu | tak | nie | nie |
| przebudowa po wydaniu | nie | tak (45–60 GB) | nie — klon i różnica |
| okno niespójności baza ↔ indeks | brak | minuty do godzin | brak — numer wydania czytany z bazy w żądaniu |
| wycofanie | wskaźnik + różnica odwrotna | alias wstecz | wskaźnik + różnica odwrotna; indeks N pozostaje |
| miejsce | dwie postaci zmienionych dokumentów | dwa pełne indeksy | klon współdzieli segmenty do scalenia; trzymane 2 wydania |

**Analiza polszczyzny.** Trzy postaci pola (temat, dosłowna, bez diakrytyki) [A, B]; wybór
analizatora tematu spośród Stempel, Morfologik i Hunspell bez reguły `PFX b` na liście par
przeciwstawnych i 500 przymiotnikach z przedrostkiem „nie” [A rozdz. 7.2, B rozdz. 5.2];
warunek przyjęcia: zero pomyłek na liście par i ≥ 98 % trafień form odmienionych [B]. Słownik
oznaczeń aktów działa jako synonimy zapytania, nie indeksu [A], więc zmiana słownika nie
wymaga przebudowy.

---

## 7. Wyszukiwanie semantyczne i hybrydowe z agentem AI

### 7.1 Reguła wektorowania: postać kanoniczna i skutki

**Postać kanoniczna tekstu wejściowego** — jedna funkcja w module `wyszukiwanie`:

```
{art.|§} {numer_druk} | {ELI aktu albo CELEX} | {rozwinięcie tytułu ≤ 100 znaków}

art. 415 | DU/1964/93 | Kodeks cywilny
art. 22¹ | DU/1964/93 | Kodeks cywilny
art. 145 | DU/2002/1270 | Prawo o postępowaniu przed sądami administracyjnymi
```

| Człon | Rozstrzygnięcie | Podstawa |
|---|---|---|
| numer artykułu | zapis z indeksem górnym Unicode (`22¹`); `numer_kanon` (`22^1`) jako klucz tożsamości | kolizja `art. 22¹`/`art. 221` [Ustalenia]; 61 kolizji na 5 740 artykułach [B] |
| numer aktu | ELI aktu pierwotnego; CELEX dla aktów UE | ELI jest tożsamością aktu i nie zmienia się przy obwieszczeniu tekstu jednolitego [A, B]; zapis z ELI trafia akt lepiej niż zapis z adresem Dz.U. (35,6 % wobec 29,5 %) [pomiar własny] |
| rozwinięcie tytułu | reguła B: nazwa powszechna aktu → rodzaj + przedmiot bez daty i organu → przedmiot obcięty na granicy wyrazu do 100 znaków | 91,2 % ustaw i rozporządzeń w mocy ma tytuł pełny dłuższy niż 100 znaków [B]; zapis przedmiotowy lepiej rozróżnia artykuły tego samego aktu (kosinus sąsiadów 0,904 wobec 0,938) i trafia klucz z zapisu „art. N kodeksu cywilnego” w 97,0 % wobec 87,3 % [A] |
| jednostka rozporządzenia oznaczona paragrafem | zapis `§ N` w miejscu `art. N`; kolumna `oznaczenie_jednostki` | jednostką podstawową rozporządzenia jest paragraf; wyciąg zapisuje ją jako `§ 1 RPSW` [dane z dysku: artykuly.0001] |
| powiązanie z aktem bez numeru artykułu | brak wektora; dokument osiągalny torem leksykalnym i strukturalnym | reguła wymaga numeru artykułu; 1 761 kluczy, 131 359 powiązań [pomiar własny, B] |

**Skutek główny i jego obsługa.** Każdy dokument przypięty do tego samego przepisu ma
identyczny tekst wejściowy, więc identyczny wektor. Skala: art. 145 PPSA — 249 613 orzeczeń
unikalnych [B]; 88,0 % par przepis–orzeczenie leży w przepisach powołanych ponad 1 000 razy
[B]; 63,3 % orzeczeń dzieli z innym orzeczeniem identyczny zbiór przepisów [B].

| Skutek | Gdzie obsłużony | Mechanizm |
|---|---|---|
| wektor nie porządkuje dokumentów w obrębie przepisu | po wektorze | punkt wektora na tekst wejściowy, nie na dokument; kolejność dokumentów z BM25 tez i treści, swoistości przepisu, autorytetu kontekstowego, rangi organu, zgodności brzmienia w czasie; klasyfikacja modelem czołówki |
| nawet zbiór przepisów dokumentu nie wyróżnia go (63,3 % grup) | po wektorze | cechy treści i grafu, nie przepisów |
| wektor nie wskazuje artykułu po znaczeniu zapytania (0,13–0,37 % @10) | przed wektorem | hipotezy przepisów z analizy intencji i z BM25 w brzmieniach; do wektora trafia wyłącznie tekst w postaci kanonicznej, nigdy surowe zapytanie |
| wektor myli akt przy nazwie potocznej (hit@1 46,1 % dla „k.c.”) [B] | przed wektorem | słownik oznaczeń z okresem najpierw; wektor jako generator 5 kandydatów; weryfikacja numeru i aktu deterministyczna |
| fuzja wektora z BM25 obniża trafność (81,9 % → 63,4 %) [B] | ranking | wektor nie jest cechą rankingu; wpływa wyłącznie przez to, które przepisy przyjęto |
| przepisy procesowe dominują (9 z 10 największych grup) [A] | po wektorze | swoistość `ln(N / orzeczeń przy przepisie)`; przepis wiodący wybierany swoistością [A] |
| 20,93 % orzeczeń bez tekstu wejściowego | poza wektorem | tor leksykalny, graf cytowań, rozszerzenie ekstrakcji powiązań (Konstytucja, akty UE z CELEX, Pzp dla KIO) |
| brak czasu w wektorze | po wektorze | brzmienie z `akty.brzmienie` na datę stanu faktycznego |
| błąd tożsamości klucza = błąd wektora | przed wczytaniem | klucz wchodzi do kolekcji dopiero po rozstrzygnięciu tożsamości przepisu (42,8 % kluczy powiązań bez jednostki w wyciągu) |

### 7.2 Potok zapytania

Diagram sekwencji zapytania opisowego w trybie pełnym; tryb lokalny kończy się na kroku 8.

```
Prawnik    Usługa zapytań              Model (API, ZDR)         OpenSearch   Qdrant   PostgreSQL
  │              │                           │                       │          │          │
  ├─ zapytanie ─►│ 1 numer wydania aktywnego ───────────────────────────────────────────────►│
  │              │ 2 rozbiór adresowy ──────────────────────────────────────────────────────►│ trafienie → WYNIK
  │              │ 3 tryb lokalny: BM25 brzmień, tez, treści ─────────►│          │          │
  │◄─ wynik ─────┤   wstępny (bez modelu), ≤ 10 pozycji                 │          │          │
  │  wstępny     │ 4 pseudonimizacja                                    │          │          │
  │              ├ 5 intencja ──────────────►│ Sonnet 5: typ, data,      │          │          │
  │              │◄──────────────────────────┤ gałąź, hipotezy, terminy  │          │          │
  │              │ 6 hipoteza → słownik oznaczeń ───────────────────────────────────────────►│
  │              │   brak w słowniku → tekst kanoniczny → wektor ──────────────────►│          │
  │              │   5 kandydatów → weryfikacja numeru i aktu ─────────────────────────────►│
  │              │ 7 brzmienia na datę ─────────────────────────────────────────────────────►│
  │              ├   ocena przepisów ───────►│ Haiku 4.5: reguluje /     │          │          │
  │              │◄──────────────────────────┤ pokrewny / nie dotyczy    │          │          │
  │              │ 8 BM25 z filtrem przepisów i bez filtru ───────────►│          │          │
  │              │   cechy rankingu, 50 kandydatów ────────────────────────────────────────►│
  │              ├ 9 klasyfikacja 0–3 ──────►│ Haiku 4.5 × 5 wywołań     │          │          │
  │              │◄──────────────────────────┤                           │          │          │
  │              │ 10 odcięcie kalibrowane, ≤ 7 pozycji                  │          │          │
  │              ├ 11 odpowiedź ────────────►│ Sonnet 5: identyfikatory, │          │          │
  │              │◄──────────────────────────┤ przesunięcia, uzasadnienie│          │          │
  │              │ 12 weryfikator: identyfikatory, przesunięcia, brzmienia, powołania ──────►│
  │◄─ odpowiedź ─┤    tekst prawa wstawiony z bazy, zastrzeżenia horyzontu i pewności       │
```

Legenda: ZDR — umowa zerowej retencji danych; numery kroków odpowiadają tabeli niżej.

| Krok | Wykonawca | Wejście → wyjście | Czas [szacunek, produkcja] |
|---|---|---|---:|
| 1 numer wydania | PostgreSQL | — → `wskaznik.aktywne` | < 1 ms |
| 2 rozbiór adresowy | kod + słownik oznaczeń z okresem | tekst → przepis, sygnatura, ELI, ECLI, CELEX | < 1 ms |
| 3 tryb lokalny | OpenSearch + cechy z PostgreSQL | tekst → ≤ 10 pozycji | 150–300 ms |
| 4 pseudonimizacja | kod (wzorce PESEL, NIP, REGON, KW, rachunków, e-mail, telefonu; słowniki imion i nazwisk PESEL) | tekst → tekst ze znacznikami `[OSOBA_1]` | < 5 ms |
| 5 intencja | Sonnet 5, wyjście w schemacie ścisłym | tekst → typ, data stanu, gałąź, hipotezy (nazwa aktu, numer), terminy, wykluczenia | 1,5–3 s |
| 6 rozstrzygnięcie przepisu | słownik → dokładny tekst kanoniczny → Qdrant → weryfikacja | hipotezy → przepisy istniejące | 60–120 ms na CPU |
| 7 brzmienia i ocena przepisów | PostgreSQL + Haiku 4.5 | przepisy → brzmienia na datę, klasa istotności | ≈ 1 s |
| 8 wyszukanie i cechy | OpenSearch + PostgreSQL | przepisy, terminy → 400 kandydatów → 50 po rankingu | 50–150 ms |
| 9 klasyfikacja | Haiku 4.5, 5 wywołań równoległych po 10 kandydatów (tezy i fragmenty z bazy) | kandydaci → ocena 0–3 z krótkim uzasadnieniem | 1–2 s |
| 10 odcięcie | regresja izotoniczna | oceny → pozycje z p ≥ τ | < 1 ms |
| 11 odpowiedź | Sonnet 5, schemat ścisły | pozycje → lista, uzasadnienie, przesunięcia cytatów | 3–6 s strumieniowo |
| 12 weryfikator | kod | odpowiedź → odpowiedź zweryfikowana | < 10 ms |

**Tryb pogłębienia** (na żądanie prawnika albo przy pustym wyniku kroku 10): Opus 5 z
narzędziami `szukaj_leksykalnie`, `rozstrzygnij_przepis`, `brzmienie_na_dzien`, `cytujace`,
`cytowane`, `linia_orzecznicza`, `wlasciwosc`, `sprawdz_horyzont` [A, B], definicje
`strict: true`, budżet zadania 64 000 tokenów, najwyżej 6 rund, ten sam weryfikator.

### 7.3 Agent AI — role, modele, granice

| Rola | Model startowy | Warunek zmiany modelu | Uzasadnienie |
|---|---|---|---|
| intencja i odpowiedź końcowa | Claude Sonnet 5 `claude-sonnet-5`, `effort` `medium` | pomiar na części rozwojowej: Opus 5 przy `effort` `low` o precyzji wyższej przy koszcie ≤ 1,5× | referencja zaleca porównanie modelu najmocniejszego przy niższym `effort` przed kaskadą modeli [źródło: claude-api] |
| ocena przepisów i klasyfikacja kandydatów | Claude Haiku 4.5 `claude-haiku-4-5-20251001` | precyzja klasyfikacji Haiku niższa o > 1 pkt proc. od Sonnet 5 na części rozwojowej → Sonnet 5 | koszt i równoległość; A zastrzega brak pomiaru jakości Haiku [A rozdz. 8.7] |
| pogłębienie i przypadki sporne | Claude Opus 5 `claude-opus-5` | — | jedyny z trzech potwierdzony w ZDR [źródło: claude-api] |
| ocena wstępna części rozwojowej zbioru kontrolnego | Claude Opus 5, tryb wsadowy | — | ocena nie wchodzi do wyniku progu [A, B] |
| Auto-Tezy, charakter cytowań | model otwarty na vGPU (decyzja 17); Claude Haiku 4.5 wsadowo jako droga zastępcza | pilotaż ślepy (rozdz. 10.4) | materiał jawny; koszt |
| wyłączony | Claude Fable 5.1 `claude-fable-5-1` | — | wymagana 30-dniowa retencja [źródło: claude-api] |

Granice wiążące: odmowa modelu (`stop_reason: "refusal"`) zwraca prawnikowi wynik trybu
lokalnego z informacją [A]; model nie dostaje narzędzia zapisu; każda odpowiedź przechodzi
krok 12; dziennik zapytań lokalnie, po pseudonimizacji, bez treści w metrykach.

### 7.4 Ranking i odcięcie

| Stopień | Mechanizm | Kiedy | Podstawa |
|---|---|---|---|
| 1 | regresja logistyczna na parach (zapytanie, dokument) z części rozwojowej; cechy niżej | zawsze, także w trybie lokalnym | 360 zapytań i rząd 9 tys. par wystarczają do stabilnych wag dziesięciu cech [B] |
| 2 | klasyfikacja 50 kandydatów modelem 0–3 | tryb pełny | model porządkujący na CPU 525–604 ms na kandydata [A] wypada z drogi zapytania |
| 3 | odcięcie kalibrowane regresją izotoniczną; `τ` dobrane tak, by dolna granica precyzji na części rozwojowej była ≥ 0,99 | zawsze | realizuje „najmniej wyników przy maksymalnej trafności” [A] |

| Cecha | Źródło | Uwaga |
|---|---|---|
| BM25 tezy (tylko tezy zatwierdzone albo urzędowe) | `lex_tezy_w<nr>` | autoteza niezweryfikowana nie zawyża rangi |
| BM25 najlepszej części treści | `lex_orzeczenia_w<nr>` | — |
| swoistość wspólnego przepisu, suma i maksimum | `dokument_przepis_swoistosc` | przeciw dominacji przepisów procesowych |
| liczba przepisów przyjętych obecnych w dokumencie | `orzeczenie_przepis` | — |
| pewność i źródło powiązania | `orzeczenie_przepis` | — |
| autorytet kontekstowy (PPR w podgrafie przepisu, cytowania z aprobatą) | `linie.autorytet` | tylko krawędzie `jednoznaczny` bez `historia_sprawy` i `szablonowe`; do przejścia bramki grafu — waga 0 |
| ranga organu i rodzaju | metryka | uchwała 7 sędziów SN > uchwała SN > SN > SA > SO > SR |
| zgodność brzmienia w czasie | `akty.brzmienie` | zastrzeżenie, nie usunięcie (decyzja 24) |
| zgodność gałęzi | `wspolne.klasyfikacja` | — |
| rola w linii | `linie.czlonek` | po bramce grafu |

Data orzeczenia nie jest cechą rankingu — wiek orzeczenia nie obniża pozycji (decyzja 24).

### 7.5 Treść prawa wyłącznie z bazy — weryfikator

| Kontrola weryfikatora | Reakcja |
|---|---|
| identyfikator pozycji nie istnieje w wydaniu aktywnym | pozycja usunięta, jedna runda ponowienia |
| przesunięcia cytatu wychodzą poza tekst źródła | pozycja bez cytatu, zastrzeżenie |
| tekst przytoczenia w odpowiedzi | zawsze wstawiany przez usługę z bazy po przesunięciach; model nie zwraca tekstu przytoczenia |
| przepis powołany w uzasadnieniu (wzorzec „art. N” z nazwą albo skrótem aktu) nie jest wśród przepisów zwróconych przez narzędzia w tym zadaniu | zdanie usunięte z uzasadnienia, zapis do dziennika jakości |
| brzmienie wskazane z datą nie istnieje dla tej daty | zastrzeżenie „brak brzmienia na dzień” |
| brzmienie o pewności `rekonstrukcja_bez_kotwicy` | zastrzeżenie obowiązkowe |
| źródło z horyzontem kompletności wcześniejszym niż zakres pytania (decyzja 25) | zastrzeżenie z datą horyzontu |
| sygnatura z uzasadnienia nieobecna w bazie | usunięta; zapis do kolejki pozyskania |

Podstawą tej rozdzielności jest dowód z rozdz. 2.8: model dostrojony na danych LEX podał
brzmienie art. 300 k.k. sprzeczne z tekstem aktu. Architektura nie zakłada, że którykolwiek
model „zna” prawo.

### 7.6 Poufność i tryb lokalny

| Tryb | Co działa | Co wychodzi poza serwer | Przeznaczenie |
|---|---|---|---|
| lokalny | kroki 1–3, 6 (bez modelu), 8, 10 | nic | sprawy objęte tajemnicą bez zgody klienta na API; niedostępność API; wynik wstępny |
| pełny | kroki 1–12 | zapytanie po pseudonimizacji, fragmenty dokumentów jawnych | zapytania opisowe |
| pogłębienie | tryb pełny + narzędzia Opus 5 | jak wyżej | badanie zagadnienia |

Pseudonimizacja nie usuwa nazw firm ani opisów faktów identyfikujących [B rozdz. 8.8] —
wybór trybu lokalnego dla spraw poufnych należy do prawnika, a interfejs pokazuje, który tryb
jest aktywny.

### 7.7 Czas i koszt zapytania

Rachunek trybu pełnego [szacunek; ceny: rozdz. 2.7]. Założenia: instrukcje stałe w buforze
podręcznym tam, gdzie mieszczą się w minimum modelu; liczby tokenów z rachunku B powiększone
o 30 % (tokenizator Sonnet 5); tokeny myślenia przy `effort` `medium` równe dwukrotności
wyjścia widocznego dla kroków Sonnet 5.

| Krok | Model | Wejście / w buforze / wyjście z myśleniem (tokeny) | Koszt USD |
|---|---|---|---:|
| 5 intencja | Sonnet 5 | 3 900 / 3 250 / 3 100 | 0,0330 |
| 7 ocena przepisów | Haiku 4.5 | 4 200 / 0 / 400 | 0,0062 |
| 9 klasyfikacja | Haiku 4.5 | 5 × 4 000 / 0 / 5 × 600 | 0,0350 |
| 11 odpowiedź | Sonnet 5 | 8 200 / 2 600 / 3 500 | 0,0467 |
| **razem** | | | **rząd 0,12** |

| Wolumen | Koszt miesięczny [szacunek] |
|---|---:|
| 1 000 zapytań dziennie w trybie pełnym | rząd 3 600 USD |
| + 5 % zapytań w pogłębieniu po rząd 0,30 USD | + rząd 450 USD |

Rachunek jest wyższy niż w A (0,076 USD) i B (0,07 USD), bo liczy myślenie i tokenizator.
Warunek wejścia trybu pełnego do produkcji: pomiar kosztu na 200 zapytaniach części rozwojowej
z odczytem `usage` z odpowiedzi API.

---

## 8. Wersjonowanie aktów

| Wymóg pkt 4 zlecenia | Konstrukcja | Zapytanie |
|---|---|---|
| każda historyczna wersja przepisu | `akty.brzmienie` z kluczem `(przepis_id, obowiazuje WITHOUT OVERLAPS)` | `WHERE przepis_id = :p AND obowiazuje @> :data` |
| porównanie zmian między wersjami | dwa brzmienia tego samego przepisu; różnica wyrazowa w usłudze, buforowana po parze skrótów | `ORDER BY lower(obowiazuje)` |
| od pierwszej wersji do aktualnego brzmienia | łańcuch brzmień i `tozsamosc.przepis_nastepstwo` przy przenumerowaniu | `WITH RECURSIVE` po następstwie |
| brzmienie w okresie obowiązywania aktu | klucz obcy czasowy do `akty.akt_obowiazywanie` | wymuszone przez bazę |
| data stosowania odrębna od wejścia w życie | `akty.brzmienie.stosowanie_od`, `akty.zmiana.data_stosowania` | odpowiedź o stan faktyczny bierze pod uwagę datę stosowania |
| jawny stopień pewności treści | `akty.pewnosc_tresci` (pięć wartości) | zastrzeżenie w odpowiedzi |

Maszyna stanów pewności brzmienia:

```
 plik U ────► tekst_ujednolicony_sejm ────┐
 plik T ────► tekst_jednolity_ogloszony ──┤ nowelizacja wchodzi w życie
 H/O bez zmian ► tekst_ogloszony_bez_zmian┤
                                          ▼
                                rekonstrukcja_bez_kotwicy
                                          │ ogłoszono tekst jednolity z roku B
                          zgodny ─────────┴───────── niezgodny
                             ▼                           ▼
            rekonstrukcja_zgodna_z_kotwica      kwarantanna: różnica wyrazowa
                                                + akt zmieniający, przegląd
```

Legenda: nazwy w ramach to wartości typu `akty.pewnosc_tresci`.

| Wada materiału | Skala | Obsługa |
|---|---:|---|
| nakładki brzmień w produkcie gałęzi | 12 593 [dane z dysku: kontrola-akty-wersje] | odrzucane kluczem czasowym → kwarantanna; po poprawce osi czasu 0 nakładek [Ustalenia] |
| okres o końcu przed początkiem | 1 943 | typ `daterange` odrzuca → kwarantanna |
| brzmienie obowiązujące i odroczone obok siebie w TJ | 962 jednostki [Ustalenia] | kwarantanna `nierozstrzygalne`; po ustaleniu daty — dwa brzmienia z `stosowanie_od` |
| luki materiału | 2 574 flagi [Ustalenia] | brak brzmienia w luce; zastrzeżenie w odpowiedzi |
| historie prawdopodobnie rozszczepione | 148 [Ustalenia] | przegląd przed wczytaniem |
| pliki U bez odnośników nowelizacyjnych | 69 % [dane z dysku: zlecenie] | rekonstrukcja z kotwicą TJ; bez kotwicy — pewność najniższa |
| tekst U istnieje dla 4 % aktów (6 148 z 155 039) | [dane z dysku: naprawa-akty-wersje] | pierwszeństwo 300 najczęściej powoływanych aktów |

---

## 9. Linie orzecznicze przy stanie grafu

### 9.1 Bramka jakości grafu

Linie automatyczne nie są publikowane, dopóki graf nie przejdzie bramki. Do tego czasu widok
orzeczenia pokazuje listy „cytujące” i „cytowane” z pewnością celu i charakterem cytowania, bez
wyznaczania linii.

| Warunek bramki | Próg | Pomiar |
|---|---|---|
| mapa identyfikatorów kompletna | 100 % krawędzi z `zrodlo_id` w `orzeczenie_identyfikator` | zapytanie |
| precyzja wybranego celu | ≥ 98 % na zbiorze wzorcowym 500 cytowań (dolna granica CP ≥ 96 %) | ocena ręczna [Ustalenia: rząd 98 % na próbie 300] |
| krawędzie do celu wieloznacznego bez wyboru | wyłączone z autorytetu | zapytanie |
| historia sprawy i cytowania szablonowe | sklasyfikowane i wyłączone z autorytetu | próba 300 okien, zgodność klasyfikacji ≥ 90 % |
| kompletność powołań precedensów | raportowana w metryce wydania (stan: 75–78 %) | próba 80 orzeczeń [Ustalenia] |

Szacunek pracy naprawy grafu: 2–4 dni i zbiór wzorcowy rzędu 500 cytowań [Ustalenia].

### 9.2 Model linii

| Element | Rozstrzygnięcie | Źródło |
|---|---|---|
| definicja | zbiór orzeczeń rozstrzygających to samo zagadnienie na tle tego samego przepisu albo zespołu przepisów, powiązanych cytowaniami aprobaty, z orzeczeniem wiodącym; stanowisko przeciwne tworzy gałąź `odmienne` | A rozdz. 10.1 |
| autorytet | PPR w podgrafie przepisu ze skokiem na orzeczenia powołujące przepis; wyłącznie krawędzie z bramki | A rozdz. 10.2 (pomiar: `III KK 181/10` 4. w kontekście art. 286 KK, 5 970. globalnie) |
| tłumienie szablonowych | krawędzie do celu cytowanego w wielu niezwiązanych podgrafach przepisów z niską swoistością kontekstu dostają charakter `szablonowe` | Ustalenia (GZ 71/04, FZ 478/04 na szczycie surowej liczby) |
| wspólnoty | Leiden na grafie siły powiązania w podgrafie przepisu (≥ 20 orzeczeń) | A, B |
| siła powiązania | cytowanie × charakter + współcytowanie + sprzężenie + wspólne przepisy ważone swoistością + podobieństwo leksykalne tez | A rozdz. 10.4, B rozdz. 10.5 |
| hierarchia | poziom 0: argmax autorytet × trafność; poziom k: najkrótsza droga aprobaty; w poziomie: siła do wiodącego × autorytet; data wyłącznie jako atrybut | A rozdz. 10.4 |
| zagadnienie linii | etykieta ze słownika zagadnień przepisu nadana modelem z tez orzeczeń wiodących (tez z bazy) | B rozdz. 10.3 |
| stabilność | Jaccard ≥ 0,5 — ta sama linia; scalenie; `nieaktywna` z następczynią; nowa jako `kandydat` | B rozdz. 10.6 |
| walidacja | 1 115 linii zastanych jako zbiór pomocniczy (7 009 przypięć, 4 581 pewnych); 100 linii automatycznych ocenionych przez prawnika; wiodące z < 3 cytowaniami w linii — błąd | A rozdz. 10.5, B rozdz. 18 |

### 9.3 Widok orzeczenia

| Element | Źródło | Porządek |
|---|---|---|
| orzeczenia cytujące | `cytowanie_kandydat WHERE cel_id = :id AND wybrany` | charakter (aprobata najpierw), potem autorytet cytującego |
| jak często | liczba cytujących, wzmianek, cytowań na rok, podział na organy | — |
| najsilniej powiązane | `linie.powiazanie` | malejąco po sile, z rozbiciem na składowe |
| linie, do których należy | `linie.czlonek` (po bramce) | rola i poziom |
| cytowania o celu wieloznacznym | `stan_celu = 'wieloznaczny'` | osobna lista z kandydatami |
| sygnał aktualności wykładni | brzmienie przepisu z daty orzeczenia wobec brzmienia dziś | zastrzeżenie, bez obniżenia rangi |

Koszt klasyfikacji charakteru cytowań: 4 928 528 krawędzi × (350 tokenów wejścia, 15 wyjścia)
w trybie wsadowym Haiku 4.5 — rząd 1 050 USD [B, odtworzone arytmetycznie]; na vGPU rząd
150 USD [A, szacunek]. Zawężenie do krawędzi z bramki i do celów cytowanych ponad 10 razy
(66 393 cele) [B] zmniejsza koszt pierwszej budowy.

---

## 10. ETL/ELT i cykl tygodniowy

### 10.1 Strefy i przebieg

**Rozstrzygnięcie: ELT z wydaniem tygodniowym.** Surowiec ładuje się do `stg_<nr>` w postaci
bliskiej źródłu; przekształcenia i kontrole wykonuje SQL i Python w bazie, bo kontrole z
raportów działają na złączeniach (data wobec sygnatury, cytowanie wobec daty celu, ELI wobec
treści) [A rozdz. 9.1].

```
POBRANIE CIĄGŁE          CIĘCIE          STAGING stg_<nr>                  PUBLIKACJA
───────────────          ──────          ────────────────                  ──────────
ELI changes ──┐
Portal MS ────┤   strefa surowa:    nd   typowanie · tożsamość · scalenia    indeksy w<nr>:
sn.pl ────────┼─► pliki niezmienne ─► 23:59 ─► kontrole · kwarantanna ──────► klon + różnica
CELLAR ───────┤   SHA-256, metryka       przegląd ręczny · kotwice              │
IPO TK ───────┤                          wektory nowych tekstów wejściowych     ▼
UZP KIO ──────┤                          test regresji na indeksach w<nr>   transakcja:
dostawy ──────┘                                                              diff + wskaźnik
```

Legenda: `w<nr>` — indeksy i kolekcja wydania o numerze `<nr>`.

Pobieranie jest ciągłe, bo `sn.pl` stosuje limit kubełkowy z trwałą karą i odmowę ukrytą
w HTTP 200 [dane z dysku: zlecenie]; przetwarzanie jest tygodniowe (pkt 3 zlecenia).

| Dzień i godzina | Stan wydania | Czynność |
|---|---|---|
| nd 23:59 | — | cięcie okna pobrania; horyzont tygodnia zapisany |
| pn 00:30 | `w_budowie` | import do `stg_<nr>`, typowanie, tożsamość, scalenia |
| pn 01:30 | `kontrola` | kontrole automatyczne, kwarantanna, kolejka przeglądu |
| pn 02:30 | `kontrola` | wektory nowych tekstów wejściowych, klony indeksów i różnica, przeliczenie swoistości i autorytetu |
| pn 08:00 – śr 16:00 | `przeglad` | przegląd ręczny próby i kwarantanny |
| śr 16:00 | `przeglad` | test regresji na indeksach `w<nr>`: zbiór adresowy, część rozwojowa, pary przeciwstawne, p95 trybu lokalnego |
| czw 06:00 | `gotowe` → `opublikowane` | transakcja publikacji |
| czw – nd | `opublikowane` | obserwacja; wycofanie w sekundach |

Wolumen tygodnia: rząd 800–1 000 orzeczeń i rząd 33 pozycji Dz.U. [A, B]; wydania przyspieszą
w czasie pozyskań z kolejki zaległości (KIO: rząd 24 358 pozycji, TK: rząd 1 200–1 300)
[Ustalenia] — te wchodzą jako wydania nadzwyczajne z tym samym przebiegiem.

### 10.2 Kontrole wydania

Katalog łączy 22 kontrole A [A rozdz. 9.3] i 19 reguł B [B rozdz. 9.3] (części wspólne raz)
i dokłada kontrole wynikające z ustaleń po 14.09 oraz z weryfikacji.

| Kontrola | Warunek naruszenia | Poziom | Pochodzenie |
|---|---|---|---|
| `schemat-wiersza` | wiersz o innym zestawie pól niż schemat źródła | blokuje pozycję | A |
| `tekst-bez-liter` | udział liter < 20 % niezależnie od liczby wyrazów | blokuje pozycję | A, B |
| `strona-zapory`, `tresc-szczatkowa`, `zaslepka` | odpowiedź < 10 kB z „support ID”; HTML < 3 000 B; treść < 500 znaków | blokuje pozycję | A, B |
| `eli-zgodne-z-trescia` | tytuł z treści niezgodny z rejestrem; obwieszczenie niezwinięte | blokuje pozycję | A, B |
| `okres-obowiazywania` | nakładka, koniec przed początkiem, brzmienie poza okresem aktu | blokuje pozycję | A, B |
| `kolizja-indeksu-gornego` | dwa teksty pod `(akt, numer_kanon)` w jednej wersji | blokuje przepis | A, B |
| `odroczone-stosowanie`, `przywrocenie-wyrokiem-tk` | zwrot o późniejszym stosowaniu przy pustej dacie; odżycie przepisu | przegląd | B |
| `data-wobec-rocznika-sygnatury`, `data-niemozliwa` | rok daty < rocznik; data spoza kalendarza | odbiera `pewna` / blokuje | A, B |
| `korekta-daty-wsa-nsa` | pozycja z pliku 358 212 korekt: `popraw` → data zastąpiona z pochodzeniem; `nierozstrzygnięte` (2 658) → `sporna` | automatyczna | Ustalenia |
| `dopasowanie-innej-sygnatury`, `konflikt-sadu` | dopasowanie po rdzeniu bez numeru wydziału; dwa sądy | odrzuca dopasowanie / przegląd | A |
| `organ-sporny` | tory rozpoznania organu się kłócą; sygnatura w dwóch organach (1 173) | przegląd | Ustalenia (W2, W3, W6) |
| `pozycja-nieorzecznicza` | zarządzenie, wyciąg z protokołu, pismo, interpretacja w katalogu orzeczeń | `rozstrzyga_sprawe = false`, poza indeksem | B, Ustalenia (W4, W5) |
| `teza-pusta-lub-rozstrzygniecie`, `teza-doslowny-fragment`, `teza-zduplikowana` | lista „brak/nietezowane”, < 40 znaków; teza słowo w słowo w treści; powtórzony identyfikator | postać tezy, kolejka Auto-Tez, scalenie | A, B |
| `duplikat-miedzy-kanalami` | ten sam sąd i ta sama treść po normalizacji | scalenie w `tozsamosc.orzeczenie_scalenie` | A, B, Ustalenia |
| `mapa-identyfikatorow-grafu` | krawędź, której `zrodlo_id` albo kandydat celu nie ma identyfikatora w mapie | blokuje krawędź | weryfikacja (rozdz. 2.4) |
| `cytowanie-w-przyszlosc` | data źródła < data celu | przegląd daty albo celu | A, B |
| `cel-wieloznaczny` | sygnatura celu w ≥ 2 rekordach bez rozstrzygnięcia | `stan_celu = 'wieloznaczny'` | Ustalenia |
| `kodowanie-macroman` | postać O z lat 2004–2009 z podmienionymi literami | naprawa tablicą odwracalną + oznaczenie | Ustalenia |
| `zalacznik-obraz` | strona aktu będąca obrazem bez tekstu | oznaczenie „załącznik tylko w oryginale” | Ustalenia, naprawa-akty-tresc |
| `tsue-bez-tresci-pl` | CELEX bez polskiej treści albo tylko streszczenie | `jezyk` ≠ `pl`, horyzont języka | Ustalenia |
| `kod-repertorium-kolizja`, `wydzial-bez-rodzaju-spraw` | kod po małych literach koliduje; wydział bez rodzaju spraw | blokuje gałąź / przegląd | A, B |
| `klucz-bez-tozsamosci` | tekst wejściowy wektora dla przepisu bez rekordu w `tozsamosc.przepis` | blokuje punkt wektora | weryfikacja (rozdz. 2.3) |
| `tekst-wejsciowy-kanoniczny` | `wejscie_wektora.tekst` różny od funkcji kanonicznej | blokuje wydanie | A |
| `skrot-tresci` | SHA-256 treści różny od zapisanego skrótu na próbie 1 000 wierszy | blokuje wydanie | weryfikacja (rozdz. 2.5) |
| `wolumen-tygodnia` | przyrost źródła poza p10–p90 z 12 tygodni | blokuje źródło | A, B |
| `kotwica-wersji` | rekonstrukcja od TJ z roku A nie daje TJ z roku B | odbiera pewność kotwicy | A, B |
| `spojnosc-indeksow` | liczba dokumentów w indeksach `w<nr>` ≠ liczba wierszy systemu prawdy po różnicy | blokuje wydanie | A |
| `regresja-trafnosci` | zbiór adresowy < 99,9 %; spadek precyzji części rozwojowej > 0,5 pkt proc.; ≥ 1 trafienie pary przeciwstawnej; p95 trybu lokalnego > 300 ms | blokuje wydanie | A, B |

Reguła kwarantanny źródła: gdy pozycje zablokowane przekraczają 5 % przyrostu źródła, całe
źródło tego tygodnia czeka, a pozostałe się publikują [A]. Wydanie jako całość blokują
wyłącznie kontrole o poziomie „blokuje wydanie”.

Przegląd ręczny: 50 nowych orzeczeń na źródło z dopuszczeniem 1 błędu metryki (partia z 10 %
wad przechodzi z prawdopodobieństwem 3,4 %) [A]; 100 % zmian aktów z listy 300 najczęściej
powoływanych; 20 brzmień `rekonstrukcja_bez_kotwicy` tygodniowo; 100 % kwarantanny.

### 10.3 Publikacja i wycofanie

```
 w_budowie ──► kontrola ──► przeglad ──► gotowe ──► opublikowane ──► wycofane
                  │             │                         
                  ▼             ▼                         
              odrzucone     odrzucone (regresja trafności)
```

Legenda: stany tabeli `wydania.wydanie` [A rozdz. 6.7].

```sql
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT wydania.zastosuj_diff(:nr);   -- brzmienia przed okresami aktu (klucz czasowy: NO ACTION)
UPDATE wydania.wydanie SET stan = 'opublikowane', opublikowano = now() WHERE nr = :nr AND stan = 'gotowe';
UPDATE wydania.wskaznik SET aktywne = :nr;
UPDATE wydania.horyzont h SET kompletne_do = s.kompletne_do, wydanie_nr = :nr
  FROM stg_horyzont s WHERE (h.zrodlo, h.organ) = (s.zrodlo, s.organ);
COMMIT;
```

| Zakres wycofania | Postępowanie | Czas |
|---|---|---:|
| pojedyncza pozycja | kwarantanna w wydaniu następnym albo wydanie nadzwyczajne | tydzień / godziny |
| całe wydanie | `wydania.wycofaj(:nr)`: różnica odwrotna z `zmiana_wiersza` + wskaźnik = N w jednej transakcji; indeksy `w<N>` nietknięte, bo powstały jako klony | sekundy [szacunek A] |
| uszkodzenie systemu prawdy | kopia podstawowa + dziennik zapisu | rząd 15–20 min dla 40 GB [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY] |
| utrata indeksu | migawka tygodniowa + różnice wydań | rząd 1 h [szacunek] |
| utrata indeksu bez migawki | przebudowa z systemu prawdy | 1–4 h OpenSearch; 6,4–12,5 h wektorów [szacunek, pomiar własny] |

### 10.4 Auto-Tezy

| Zakres | Pozycji | Pochodzenie |
|---|---:|---|
| tezy Portalu do ponownego wytworzenia | 16 977 (3 592 + 13 385) | [dane z dysku: zlecenie] |
| paczka startowa wg ścisłych kryteriów (SN, SO, SA, KIO, SR, TK, TSUE) | 310 485 | [Ustalenia] |
| WSA i NSA po deduplikacji | rząd 1,38 mln | [Ustalenia] |

```
treść z bazy ──► przycięcie (sentencja, „Sąd zważył”, ≤ 24 000 znaków)
             ──► model na vGPU: teza ≤ 600 znaków + wskazanie akapitów źródłowych (JSON)
             ──► kontrola wierności: pojęcia i przepisy tezy obecne w akapitach, brak imion stron,
                 zdanie reguły, nie rozstrzygnięcia
             ──► zapis zawsze (decyzja 27: kontrola kieruje do przeglądu, nie odrzuca):
                 wierność ≥ próg → `automat`; poniżej → `do_przegladu`
             ──► próba 2 % tygodniowo: ocena Claude Sonnet 5 wsadowo + ocena prawnika
```

Pilotaż przed zakresem powyżej 20 000 pozycji: 1 000 orzeczeń, dwa warianty (model otwarty na
vGPU i Claude Haiku 4.5 wsadowo), ocena ślepa dwóch prawników, kryterium odbioru — rozdz.
15.1. Dowód z rozdz. 2.8 dotyczy modelu dostrojonego pytanego o treść przepisu z pamięci;
Auto-Teza streszcza tekst podany na wejściu, więc ryzyko jest innego rodzaju, ale ta sama
zasada obowiązuje: teza nie może zawierać przepisu ani sygnatury nieobecnej w treści
orzeczenia, a kontrola wierności sprawdza to maszynowo.

Koszt [A, B, odtworzone arytmetycznie]: całość rzędu 2,4–2,7 mln orzeczeń — vGPU 480–1 540 USD;
Claude Haiku 4.5 wsadowo rząd 9 600–10 000 USD. Znaków na token XLM-R: 3,83 [B]; dla
tokenizatora Claude liczba niesprawdzalna bez wywołania API.

---

## 11. Skalowalność i rozbudowa

### 11.1 Budżet miejsca i sprzęt

| Składnik | Miejsce | Pochodzenie |
|---|---:|---|
| PostgreSQL `lex` (treść 24 GB po TOAST, powiązania 1,3 GB, brzmienia, tezy, linie, metryka, przyrost Portalu i CELLAR) | rząd 45 GB | [B rozdz. 7.5] |
| schematy `stg_<nr>` jednego cyklu | rząd 5 GB | [B] |
| OpenSearch: kopia podstawowa + replika | 80–130 GB | [B] |
| OpenSearch: klon wydania poprzedniego (segmenty rozbieżne po scaleniach) | + 10–30 GB | [szacunek] |
| Qdrant: 2 kolekcje wydań | rząd 12 GB | [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY] |
| strefa surowa | 64 GB + przyrost | [dane z dysku: DRZEWO-PROJEKTU] |
| kopie: 3 pokolenia PostgreSQL + dziennik 14 dni | rząd 160 GB | [B] |
| **razem** | **rząd 380–450 GB** | [szacunek] |

| Rola | Pilotaż na `danaco-server` | Produkcja [szacunek] |
|---|---|---|
| PostgreSQL | `shared_buffers` 12 GiB [B] | 2 węzły (główny + replika strumieniowa): 16 rdzeni, 128 GB, 2 × 2 TB NVMe RAID 1 |
| OpenSearch | sterta 16 GiB [B] | 3 węzły: 16 rdzeni, 64 GB, sterta 31 GB, 1 TB NVMe; fragmenty 10–30 GB z repliką |
| usługa zapytań, Qdrant, BGE-M3 | 3 GiB + 6 GiB, `OMP_NUM_THREADS ≤ 16` | 2 węzły: 32 rdzenie, 64 GB; dwa procesy kodera po ≤ 16 wątków |
| GPU w drodze zapytania | brak | brak — klasyfikacja przez API; opcja przedmiotem decyzji z rozdz. 15.1 |
| vGPU | — | wynajem na czas zadań wsadowych (decyzja 17) |
| kopie | — | 1 węzeł, 4 TB, poza węzłami produkcyjnymi |

Ustawienia wiążące z pomiarów: wątki kodera ≤ 16 (73,7 ms przy 16, 1 728 ms przy 24
[dane z dysku: PROJEKT-ARCHITEKTURY-BAZY]); wsad zasilania Qdrant ≤ 1 000 punktów; nasłuch
usług na `127.0.0.1`; katalogi danych na `/danaco`.

Ocena skalowalności: zbiór 100 GB nie jest dla tych silników ograniczeniem — treść orzeczeń to
45,3 mld znaków, rząd 52 GB [dane z dysku: PROJEKT-ARCHITEKTURY-BAZY]. Przestrzeń wektorowa
jest z reguły pkt 6 ograniczona do rzędu 1 mln punktów niezależnie od liczby dokumentów.
Wąskim gardłem nie jest objętość, lecz jakość materiału i koszt ocen prawniczych.

### 11.2 Rozbudowa bez przebudowy

| Rozszerzenie | Co powstaje | Czego nie zmienia |
|---|---|---|
| nowe źródło (ETPCz, KIO 2019–2026, akty lokalne) | łącznik pozyskania, kontrole w katalogu, wiersz w `wydania.horyzont` | schematy baz składowych |
| nowa baza składowa (akty lokalne, wzory pism) | schemat, rola, widoki `api_*`, indeks `lex_<baza>_w<nr>`, klucze do `tozsamosc` | pozostałe schematy i indeksy |
| nowy publikator aktów | wartość `publikator` i wzorzec w `CHECK` `tozsamosc.akt` | model brzmień |
| nowy model wektora albo nowa wersja szablonu | `wersja_szablonu` i `model` w `wejscie_wektora`, nowa kolekcja wydania | tabele powiązań, indeksy OpenSearch |
| nowy analizator polszczyzny | nowy indeks wydania z przebudową jednorazową | system prawdy |
| nowe narzędzie agenta | definicja narzędzia z `strict: true` i test weryfikatora | przepływ trybu pełnego |
| fizyczne rozdzielenie klastra | przeniesienie schematu z kluczami wyłącznie do `tozsamosc` (reguła zależności rozdz. 6.2 czyni to wykonalnym) | kontrakty `api_*` |

---
## 12. Próg 99 %

### 12.1 Ocena definicji A i B

| Element | A [rozdz. 12] | B [rozdz. 11] | Ocena |
|---|---|---|---|
| metryka | precyzja pozycji zwróconych (ocena ≥ 2 w skali 0–3) | precyzja mikro listy końcowej (ocena ≥ 2) | zbieżne i właściwe dla założenia „najmniej wyników” |
| poziom | cztery klasy osobno: przepis, dokument, brzmienie na dzień, odpowiedź agenta | lista opisowa łącznie, osobno raportowana wg rodzaju dokumentu; adresowy osobno | A lepiej: próg deklarowany w klasie, nie w średniej |
| głębokość | wszystkie zwrócone: ≤ 10 (szybki), ≤ 5 (asystent) | cała lista, ≤ 7 | zbieżne |
| przedział | Clopper–Pearson jednostronnie 95 %, bootstrap po zapytaniach | Wilson dwustronnie 95 % | A lepiej: przedział dokładny i korelacja |
| liczebność | 1 693 przy 10 błędach × efekt skupień 1,4–2,2 | 1 574 przy 0,995; 4 200 ocen „wystarcza” | A lepiej; B pomija korelację (rozdz. 2.6) |
| oceniający | panel prawników, dwie oceny, rozjemca, kappa ≥ 0,70 | jak A + ponowna ocena 10 % po 30 dniach | B dokłada stabilność; oba nie liczą skutku szumu ocen dla progu |
| metryki ochronne | kompletność kluczowa, odpowiedź pusta ≤ 5 %, wierność cytatów 100 %, adresowa ≥ 99,9 % | pokrycie ≥ 90 %, zupełność kluczowych ≥ 80 %, identyfikatory i cytaty 0 błędów, twierdzenia niepoparte ≤ 1 % | B lepiej: progi liczbowe dla każdej miary |
| zbiór adresowy | 12 000 generowanych z bazy | 20 000 generowanych z bazy w 9 postaciach | oba syntetyczne; wynik 100 % rozbioru na postaciach z tablicy jest okrężny |
| deklaracja | dopiero po pomiarze odbiorczym, w klasie z dolną granicą ≥ 0,99 | nie deklaruje; raport zawsze z przedziałem | zbieżne i uczciwe |

### 12.2 Definicja docelowa

> **Próg 99 % jest spełniony w danej klasie zapytań, gdy precyzja pozycji zwróconych w
> odpowiedzi końcowej — udział pozycji ocenionych jako istotne albo kluczowe (ocena 2 lub 3
> w skali 0–3) wśród wszystkich pozycji zwróconych na zapytania zamrożonej części testowej tej
> klasy — ma jednostronną dolną granicę 95 % przedziału ufności nie niższą niż 0,99, liczoną
> przedziałem Clopper–Pearsona na liczebności efektywnej po poprawce na korelację pozycji w
> zapytaniu, przy ocenie ślepej dwóch prawników z rozjemstwem każdej oceny negatywnej, i gdy
> jednocześnie spełnione są progi miar towarzyszących z tabeli poniżej.**

| Miara towarzysząca | Definicja | Próg | Kontrola |
|---|---|---|---|
| pokrycie | udział zapytań z co najmniej jedną pozycją kluczową w puli, na które odpowiedź nie jest pusta | ≥ 90 % | prawnicy (pula) |
| kompletność kluczowa | udział pozycji kluczowych puli obecnych w odpowiedzi albo w liście rozszerzonej 20 pozycji | ≥ 80 % | prawnicy (pula) |
| wierność przytoczeń | przytoczenia wskazujące tekst istniejący w wydaniu aktywnym | 100 % | maszynowo, każda odpowiedź |
| identyfikatory spoza bazy | pozycje i sygnatury nieobecne w wydaniu | 0 | maszynowo, każda odpowiedź |
| brzmienie z niewłaściwej daty | przepis podany w brzmieniu innym niż na datę stanu faktycznego | 0 | maszynowo, zapytania z datą |
| powołania przepisów spoza wyników narzędzi | zdania uzasadnienia usunięte przez weryfikator | raportowane; > 1 % odpowiedzi blokuje wydanie | maszynowo |
| błąd ocen negatywnych po rozjemstwie | niezgodność ponownej oceny starszego prawnika z oceną rozjemczą na próbie 200 pozycji ocenionych negatywnie | ≤ 0,5 % | prawnicy |
| recall@10 dla ciągłości | na puli ocenionej | raportowany; porównanie z 0,528–0,613 nie dotyczy tego samego zbioru | prawnicy (pula) |

| Klasa | Poziom | Głębokość | Ocenia |
|---|---|---|---|
| adresowa | rozstrzygnięcie identyfikatora: sygnatura, przepis ze skrótem, adres publikatora, ELI, ECLI, CELEX; próg dokładności ≥ 99,9 % zamiast precyzji | pozycja 1 | maszynowo |
| brzmienie na dzień | tekst przepisu na datę z poprawnym zastrzeżeniem pewności; brzmienie rekonstruowane bez zastrzeżenia = błąd | pozycja 1 | maszynowo (kotwice) + prawnik (200 pozycji) |
| przepisowa | przepisy regulujące zagadnienie | ≤ 7 | prawnicy |
| orzecznicza | orzeczenia do zagadnienia albo stanu faktycznego | ≤ 7 | prawnicy |

Poziom „odpowiedź agenta bez błędu” [A] jest raportowany, nie jest progiem — zdanie
uzasadnienia oceniane w skali binarnej nie ma dziś ani metody, ani punktu odniesienia
pozwalającego na próg 99 %.

### 12.3 Metoda pomiaru i zbiór kontrolny

| Część | Liczebność | Jak powstaje | Ocena | Rozwojowa / testowa |
|---|---:|---|---|---|
| adresowa syntetyczna | 12 000 | generowana z bazy: sygnatury w 4 zapisach, przepisy w 5 zapisach, ELI, ECLI, CELEX, z błędami literowymi i bez diakrytyki [A, B] | maszynowa | 30 / 70 |
| adresowa rzeczywista | 2 000 | odwołania wylosowane z treści orzeczeń i komentarzy spoza zbioru uczącego słownik oznaczeń, cel ustalony ręcznie | prawnik, jedna ocena + próba 10 % druga | 30 / 70 |
| przepisowa | 1 430 | prawnicy spoza zespołu budującego: 10 gałęzi × 143 opisy zagadnień bez numerów przepisów | prawnicy, pula | 30 / 70 |
| orzecznicza | 1 430 | 10 gałęzi × (zagadnienie, stan faktyczny, poszukiwanie argumentu) | prawnicy, pula | 30 / 70 |
| czasowa | 2 000 par + 200 ręcznie | pary (przepis, data) z kotwic TJ; 200 dat między TJ | maszynowa + prawnik | 30 / 70 |
| przeciwstawna | 150 | pary przeciwstawne, przepisy uchylone, przenumerowania, skróty wieloznaczne, organy o zamrożonym horyzoncie [B] | prawnicy + reguła | tylko test regresji |
| linie | 100 linii automatycznych + 1 115 zastanych | [A, B] | prawnik + maszynowo | 30 / 70 |

Protokół oceny:

```
 1 wytyczne oceny 0–3 z przykładami w każdej gałęzi
 2 kalibracja: 100 zapytań ocenianych przez wszystkich; kappa ≥ 0,70 na granicy 1↔2
        │  < 0,70 → poprawa wytycznych i powtórzenie
 3 pule: odpowiedź trybu pełnego · 20 pozycji trybu lokalnego · 20 pozycji BM25 bez modelu ·
         wyszukanie prawnika w systemie komercyjnym (gdy Operator ma licencję)
 4 dwie niezależne oceny ślepe każdej pozycji zwróconej
 5 rozjemstwo: każda pozycja z co najmniej jedną oceną 0–1 oraz każda rozbieżność 1↔2
 6 audyt ocen pozytywnych: 300 pozycji z oceną zgodną 2–3 ocenione przez starszego prawnika
 7 zamrożenie ocen z wersją zbioru i wytycznych
 8 bieg wydania produkcyjnego na części testowej, bez strojenia
 9 pozycje spoza puli → ocena uzupełniająca tym samym protokołem
10 raport: precyzja punktowa, liczebność nominalna i efektywna, korelacja zmierzona,
   dolna granica CP, miary towarzyszące, per klasa i gałąź, kappa, błąd ocen negatywnych
```

Uzasadnienie kroku 5 i 6: przy progu 99 % liczy się każdy błąd oceny negatywnej, bo zamienia
pozycję trafną w błąd systemu; pozycji ocenionych negatywnie jest mało (przy precyzji 0,99 —
1 % pozycji plus rozbieżności), więc rozjemstwo wszystkich jest tanie, a obniża szum, który
inaczej sam uniemożliwia wykazanie progu (rozdz. 2.6). Audyt pozytywnych chroni przed
pobłażliwością oceniających, która zawyża wynik.

### 12.4 Liczebność, moc i szum

| Parametr | Wartość | Podstawa |
|---|---|---|
| pozycji zwróconych w części testowej klasy przepisowej i orzeczniczej | ≥ 4 000 w każdej (rząd 1 000 zapytań testowych × 4 pozycje) | prawdopodobieństwo wykazania progu 0,918 przy prawdziwej precyzji 0,995, korelacji 0,1 i 5 pozycjach na zapytanie [pomiar własny] |
| korelacja pozycji w zapytaniu | mierzona na części rozwojowej; przy korelacji > 0,1 liczebność rośnie proporcjonalnie do `1 + (m − 1) ρ` | przy 0,3 prawdopodobieństwo spada do 0,748 [pomiar własny] |
| prawdziwa precyzja potrzebna do wykazania | rzędu 0,995 i wyżej | przy prawdziwej 0,99 prawdopodobieństwo wykazania 3–5 % [pomiar własny] |
| błąd ocen negatywnych | ≤ 0,5 % | przy 1 % system o prawdziwej precyzji 0,999 wykazuje 0,989 [pomiar własny] |

### 12.5 Koszt

Nakład pierwszego zbudowania zbioru i pomiaru odbiorczego [szacunek; czasy oceny: 3 min pozycja
zwrócona, 5 min rozjemstwo i audyt, 10 min napisanie zapytania]:

| Czynność | Rachunek | Godzin pracy prawniczej |
|---|---|---:|
| napisanie zapytań przepisowych, orzeczniczych i czasowych | (1 430 + 1 430 + 200) × 10 min | 510 |
| kalibracja panelu | 100 zapytań × 5 pozycji × 4 oceniających × 3 min | 100 |
| część testowa: dwie oceny pozycji zwróconych | 2 × 4 000 × 2 × 3 min | 800 |
| rozjemstwo ocen negatywnych i rozbieżności | rząd 15 % z 8 000 × 5 min | 100 |
| audyt ocen pozytywnych | 300 × 5 min | 25 |
| pula kompletności (10 % zapytań testowych) | 200 × 20 pozycji × 2 × 3 min | 400 |
| część rozwojowa: jedna ocena prawnika po ocenie wstępnej Opus 5 | 860 × 4 × 3 min | 172 |
| adresowa rzeczywista i czasowa ręczna | 2 000 × 2 min + 200 × 2 × 10 min | 133 |
| **razem pierwsze zbudowanie** | | **rząd 2 250** |
| odświeżenie kwartalne 20 % | | rząd 450 |

| Koszt zewnętrzny | Rachunek | USD [szacunek] |
|---|---|---:|
| biegi trybu pełnego na części rozwojowej | 10 biegów × 2 000 zapytań × 0,12 | rząd 2 400 |
| ocena wstępna części rozwojowej Opus 5 wsadowo | 860 zapytań × 20 pozycji × 2 500 tokenów wejścia × 2,5 USD/1 mln + wyjście | rząd 170 |

Rachunek jest wyższy niż w A (rząd 1 500 h) i B (rząd 1 240 h), bo liczy ostrożniejszy czas
oceny orzeczenia, pisanie zapytań i rozjemstwo wszystkich ocen negatywnych, a części testowe
klas opisowych są wielkości potrzebnej do wykazania progu z mocą ≥ 0,9, a nie mniejszej.

### 12.6 Osiągalność

| Klasa | Czy 99 % jest osiągalne | Warunek | Pewność oceny |
|---|---|---|---|
| adresowa (≥ 99,9 %) | **tak, konstrukcyjnie** — na zapisach znanych słownikowi | słownik oznaczeń z okresem; część rzeczywista wykaże zapisy nieznane; wynik 100 % B jest okrężny | wysoka dla syntetycznej, średnia dla rzeczywistej |
| brzmienie na dzień | **tak dla okresów z tekstem U i T**; dla rekonstrukcji wyłącznie z zastrzeżeniem pewności | tekst U istnieje dla 4 % aktów [dane z dysku]; pierwszeństwo 300 aktów najczęściej powoływanych | średnia |
| przepisowa | **niepewne**; prawdopodobne przy odpowiedziach 1–3 pozycji i odcięciu konserwatywnym | pokrycie ≥ 90 % ogranicza odcięcie; brak pomiaru | niska |
| orzecznicza | **mało prawdopodobne w pierwszym roku** | B oczekuje pierwszego pomiaru 0,85–0,95 dla stanu faktycznego [B, szacunek]; najlepsze narzędzia komercyjne w badaniu prerejestrowanym: 65 % odpowiedzi poprawnych, 17 % z halucynacją [źródło: Magesh i in.]; graf poniżej bramki; 20,93 % orzeczeń bez przepisu | niska |
| kompletność 99 % | **nie** i nie jest deklarowana | graf kompletny w 75–78 %; WSA/NSA zamrożone | wysoka |

Rozstrzygnięcie: dokument nie deklaruje osiągnięcia progu w żadnej klasie. Deklaracja może paść
wyłącznie po pomiarze odbiorczym (rozdz. 13), w klasie, w której raport z protokołu 12.3
wykaże dolną granicę ≥ 0,99 przy spełnionych miarach towarzyszących.

---

## 13. Plan wdrożenia etapami

Diagram pokazuje etapy w tygodniach od decyzji Operatora; wiersz „prace na źródłach” pokazuje
zależności od gałęzi naprawczych [Ustalenia, STAN-POSIADANIA].

```
tydzień                 1   3   5   7   9  11  13  15  17  19  21  23  25  27  29  31
decyzje i protokół      ██
prace na źródłach       ████████████                         deduplikacja, daty, oś czasu,
                                                               orz-wyższe, graf, segmentacja
fundament danych          ██████████
wyszukiwanie lokalne                ████████████
graf i widok cytowań                ████████
wersjonowanie                           ████████████████████
agent i zbiór kontrolny     ░░░░░░░░░░░░████████████████████      ░ pisanie zapytań
linie orzecznicze                           ████████████
Auto-Tezy                                ████████ ░░░░░░░░░░░░░░░░ ░ zakresy po pilotażu
cykl tygodniowy                                         ████████
pomiar odbiorczy                                                ████████████
produkcja                                                                   ██ → ciągła
```

Legenda: `█` — praca etapu; `░` — praca równoległa o niższym natężeniu.

| Etap | Czas [szacunek] | Wynik | Warunek przejścia sprawdzalny | Zależność od prac na źródłach |
|---|---:|---|---|---|
| decyzje i protokół | 2 tyg. | rozstrzygnięcia z rozdz. 15.1 w rejestrze decyzji; wytyczne oceny; skład panelu | każda pozycja rozdz. 15.1 ma wpis w [Decyzjach Operatora](../DECYZJE-OPERATORA.md) | — |
| fundament danych | 6 tyg. od tyg. 3 | PostgreSQL 18; schematy rozdz. 6.4; rejestr tożsamości z mapą identyfikatorów i scaleniami; wczytanie wykazów; wydanie nr 1 | zero wierszy poza kwarantanną łamiących ograniczenia; kopia odtworzona kontrolnie; `mapa-identyfikatorow-grafu` = 0 naruszeń | deduplikacja WSA/NSA zakończona; korekty dat WSA/NSA wczytane do wykazu; poprawki orz-wyższe W1–W6 (0,5–1 dnia); oś czasu po poprawce; kod tez kompilowalny; słownik gałęzi rozstrzygnięty |
| wyszukiwanie lokalne | 6 tyg. od tyg. 9 | OpenSearch z analizatorem wybranym pomiarem; kolekcja tekstów wejściowych; rozbiór adresowy; ranking cechami; publikacja indeksów klonem | zbiór adresowy syntetyczny ≥ 99,9 %; zero trafień par przeciwstawnych; p95 trybu lokalnego ≤ 300 ms przy 5 użytkownikach; rozmiar indeksu zmierzony na próbie 5 % | ponowna segmentacja przepisów z U, T i nalegalu (jednostki z tekstu ogłoszonego nie wchodzą do kluczy wektora) |
| graf i widok cytowań | 4 tyg. od tyg. 9 | przebieg z rozdz. 6.5; kandydaci celu; kontekst; charakter; widok orzeczenia bez linii | warunki bramki z rozdz. 9.1 zmierzone i zapisane w metryce wydania | naprawa grafu (2–4 dni) i zbiór wzorcowy 500 cytowań [Ustalenia] |
| wersjonowanie | 10 tyg. od tyg. 11 | odtwarzanie brzmień dla 300 najczęściej powoływanych aktów; kotwice; porównanie wersji | zbiór czasowy: 100 % dla okresów U i T; udział pewności zapisany w metryce | parser nowelizacji; postać O ≥ 2002 z naprawą kodowania |
| agent i zbiór kontrolny | 10 tyg. od tyg. 13 (zapytania od tyg. 3) | przepływ rozdz. 7.2; weryfikator; pseudonimizacja; odcięcie; pomiar kosztu | wierność przytoczeń 100 %; precyzja części rozwojowej z dolną granicą; koszt na 200 zapytaniach zmierzony; kappa ≥ 0,70 | umowa ZDR |
| linie orzecznicze | 6 tyg. od tyg. 15 | autorytet kontekstowy; Leiden; hierarchia; stabilność | bramka grafu przepuszczona; 100 linii ocenionych; zero linii z wiodącym < 3 cytowania w linii | bramka grafu (etap „graf i widok cytowań”) |
| Auto-Tezy | pilotaż 4 tyg. od tyg. 11; zakresy później | pilotaż 1 000 orzeczeń na dwóch modelach; zakres 16 977; paczka 310 485 | kryterium pilotażu z rozdz. 15.1 spełnione | paczka startowa; WSA/NSA po deduplikacji |
| cykl tygodniowy | 4 tyg. od tyg. 21 | pobieracze ELI, Portal, sn.pl, CELLAR, IPO, UZP; kontrole rozdz. 10.2; wycofanie ćwiczone | trzy kolejne wydania; jedno wycofanie ćwiczebne w czasie z rozdz. 10.3 | kanały IPO TK i UZP KIO domknięte [Ustalenia] |
| pomiar odbiorczy | 6 tyg. od tyg. 25 | bieg na części testowej; raport z protokołu 12.3 | raport per klasa; deklaracja wyłącznie w klasie z dolną granicą ≥ 0,99 | — |
| produkcja | od tyg. 31 | sprzęt z rozdz. 11.1; wydania tygodniowe; horyzonty | 4 wydania bez wycofania; odtworzenie kontrolne co tydzień | — |

---

## 14. Ryzyka

Pięć pierwszych wierszy to ryzyka największe.

| Ryzyko | Prawd. | Skutek | Zabezpieczenie | Sygnał ziszczenia |
|---|---|---|---|---|
| **Znaczenie zapytania zależy od modelu językowego i BM25, bo wektor zgodny z pkt 6 nie niesie treści** — tryb lokalny ma niższą trafność; zależność od dostawcy API | wysokie | wysoki | BM25 w brzmieniach i treści (78,7–84,5 % @10 na nagłówkach [pomiar własny]); słownik pojęć; tryb lokalny zawsze dostępny; porównanie modeli na części rozwojowej | precyzja trybu lokalnego na części przepisowej niższa o > 20 pkt proc. od trybu pełnego |
| **Treść prawa w odpowiedzi z wag modelu zamiast z bazy** — dowód: model dostrojony podał fałszywe brzmienie art. 300 k.k. | średnie | bardzo wysoki | tekst przytoczeń i brzmień wyłącznie z bazy; weryfikator powołań przepisów; lokalny model językowy wyłącznie jako klasyfikator | zdanie z przepisem spoza wyników narzędzi w odpowiedzi opublikowanej > 0 w kontroli tygodniowej |
| **Jakość materiału przenosi się do wyników**: graf (31 % krawędzi do celu wieloznacznego, 10,7 % do duplikatów, 23 % bez celu), duplikaty WSA/NSA 239–877 tys., 35 % dat partii `archiwum-danaco` sprzecznych z treścią, jednostki przepisów z tekstu ogłoszonego | wysokie | wysoki | kontrole rozdz. 10.2; kwarantanna źródła; bramka grafu; rejestr scaleń; ponowna segmentacja przed kluczami wektora | kwarantanna > 5 % przyrostu źródła trzy tygodnie z rzędu; bramka grafu nieprzepuszczona po etapie |
| **Próg 99 % niewykazywalny** — szum ocen, korelacja pozycji, koszt panelu rzędu 2 250 h | wysokie | wysoki | definicja rozdz. 12.2; rozjemstwo negatywnych; moc ≥ 0,9; raport per klasa; zakaz deklaracji bez pomiaru | kappa < 0,70; błąd ocen negatywnych > 0,5 %; dolna granica < 0,99 w dwóch pomiarach kwartalnych |
| **Brzmienia historyczne rekonstruowane** — tekst U dla 4 % aktów, 69 % plików U bez odnośników, 962 jednostki nierozstrzygalne | wysokie | średni | pewność treści w odpowiedzi; kotwice TJ; pierwszeństwo 300 aktów | udział `rekonstrukcja_bez_kotwicy` > 30 % w 300 aktach najczęściej powoływanych |
| poufność zapytań w API | średnie | wysoki | pseudonimizacja; ZDR; tryb lokalny; dziennik bez treści w metrykach | dana osobowa w dzienniku zapytań wysłanych w kontroli miesięcznej |
| halucynacje Auto-Tez | wysokie | średni | pilotaż ślepy; kontrola wierności kierująca do przeglądu; teza niezatwierdzona bez wpływu na ranking | > kryterium pilotażu w próbie kwartalnej |
| koszt API wyższy od rachunku (myślenie, tokenizator) | średnie | średni | pomiar na 200 zapytaniach; `effort`; bufor podręczny | koszt zapytania > 0,25 USD w miesiącu produkcyjnym |
| źródła zamknięte i niepozyskane: CBOSA (2 248 466), TK, KIO, TSUE bez PL, akty lokalne | pewne | średni | horyzont kompletności i języka w każdej odpowiedzi | pytanie o WSA po dacie horyzontu bez zastrzeżenia |
| przeciążenie wątkami kodera (×23 opóźnienia) | średnie | średni | `OMP_NUM_THREADS ≤ 16` w jednostce usługi | mediana wektora zapytania > 150 ms |
| kara limitu `sn.pl` | średnie | średni | pobieranie ciągłe jednym procesem; kontrola wolumenu | tydzień SN poniżej p10 przyrostu |
| licencje: analizatory polszczyzny, komentarze, tezy redakcyjne (decyzja 14) | średnie | wysoki | wybór analizatora z licencją; `licencja NOT NULL`; pochodzenie tezy | teza o pochodzeniu nieustalonym w wynikach produkcyjnych |
| błąd DDL albo ograniczenia czasowego ujawniony dopiero przy wczytaniu | niskie po weryfikacji | niski | `CREATE TABLE` całego schematu na PostgreSQL 18 jako warunek fundamentu | — |

---

## 15. Decyzje Operatora

### 15.1 Decyzje wymagające Operatora

Wykaz scala pytania „do decyzji” A [rozdz. 17] i B [rozdz. 17] oraz rozstrzygnięcia otwarte z
rejestru i ze STANU-POSIADANIA. Zostały pozycje, które dotyczą pieniędzy, prawa, poufności,
zgody na instalację albo polityki jakości produktu.

| Decyzja | Blokuje etap | Rekomendacja | Pochodzenie pytania |
|---|---|---|---|
| **[DO DECYZJI OPERATORA]** Przyjęcie definicji progu 99 % z rozdz. 12.2 jako wykładni założenia strategicznego — precyzja pozycji zwróconych per klasa, bez deklaracji kompletności | agent i zbiór kontrolny | przyjąć | A, B |
| **[DO DECYZJI OPERATORA]** Budżet pracy panelu prawników: rząd 2 250 h pierwszego zbudowania i rząd 450 h kwartalnie; skład panelu | decyzje i protokół | przyjąć; bez panelu progu nie da się wykazać | A, B, weryfikacja |
| **[DO DECYZJI OPERATORA]** Umowa z Anthropic: API bezpośrednie z zerową retencją (potwierdzenie dostępności ZDR dla Sonnet 5 i Haiku 4.5) albo Vertex AI z punktem UE (bez Message Batches) | agent | API bezpośrednie z ZDR, jeśli klienci nie wymagają przetwarzania w EOG | A, B |
| **[DO DECYZJI OPERATORA]** Zgoda na instalację PostgreSQL 18, OpenSearch, biblioteki Leiden (`igraph`/`leidenalg`) oraz droga instalacji (kontener czy pakiety w `/danaco/programy`) — decyzja 8 | fundament | zgoda; nasłuch `127.0.0.1`, dane na `/danaco` | A, B |
| **[DO DECYZJI OPERATORA]** Sprzęt produkcyjny i miejsce (rozdz. 11.1); czy dopuszczalny jest węzeł z GPU dla lokalnego klasyfikatora trybu poufnego | produkcja | sprzęt bez GPU w drodze zapytania; GPU tylko, jeśli tryb poufny ma mieć klasyfikację modelem | A, B |
| **[DO DECYZJI OPERATORA]** Kryterium odbioru pilotażu Auto-Tez: dopuszczalny udział tez ze zdaniem sprzecznym z orzeczeniem albo nieobecnym w nim (A: ≤ 1 %, B: ≤ 2 %) | Auto-Tezy | ≤ 1 % — teza trafia do wyników jako tekst redakcji | A, B |
| **[DO DECYZJI OPERATORA]** Retencja dziennika zapytań i zgoda na zapis ocen i kliknięć prawników do uczenia rankingu | agent, produkcja | 90 dni po pseudonimizacji; zapis ocen z pseudonimizacją | A, B |
| **[DO DECYZJI OPERATORA]** Słownik gałęzi prawa (10 gałęzi, 60 dziedzin; 8 dziedzin bez pokrycia) | fundament | wersja 2 z poprawkami raportu kontroli piśmiennictwa | A, rejestr |
| **[DO DECYZJI OPERATORA]** Zakres i źródło aktów lokalnych oraz instytucji administracji | rozszerzenie bazy 1 i 4 | osobne rozpoznanie przed włączeniem do planu | A, B, STAN-POSIADANIA |
| **[DO DECYZJI OPERATORA]** Wpis do rejestru decyzji: pkt 6 zlecenia zastępuje decyzję 15 (etykieta 200 znaków) i rozstrzygnięcie otwarte „ostateczny kształt wektorów”; potwierdzenie postaci kanonicznej tekstu wejściowego z rozdz. 7.1 | wyszukiwanie lokalne | wpisać; zmiana postaci później kosztuje 6,4–12,5 h przeliczenia na CPU | A, B, STAN-POSIADANIA |
| **[DO DECYZJI OPERATORA]** Los 6 021 czynności nierozstrzygających i 132 pism | fundament | poza indeksem orzeczeń, dostępne w repozytorium | STAN-POSIADANIA |
| **[DO DECYZJI OPERATORA]** Wniosek do Prezesa NSA o dostęp do CBOSA | cykl tygodniowy (horyzont WSA/NSA) | przygotować | rejestr |

### 15.2 Pytania A i B rozstrzygnięte przez architekta

Poniższe pytania propozycji mają odpowiedź wynikającą ze zlecenia, z pomiaru albo z
dokumentacji i nie wymagają Operatora. Tabela podaje skutek, gdyby Operator rozstrzygnął
inaczej.

| Pytanie | Rozstrzygnięcie | Podstawa | Skutek rozstrzygnięcia przeciwnego |
|---|---|---|---|
| czy reguła pkt 6 obejmuje indeks BM25, model porządkujący i czytanie tekstu przez model językowy [A 3.9, B 3.8] | **nie** — reguła dotyczy tekstu wejściowego do embeddingu; zlecenie wprost dopuszcza obsługę skutków „przed wektorem i po nim w potoku zapytania” | pkt 6 zlecenia | wyszukiwanie opisowe spada do poziomu wektora (0,13–0,37 % @10) — architektura wymagałaby ponownego projektu |
| wariant tytułu: urzędowy obcięty czy przedmiotowy [A 3.1, B 3.4] | rozwinięcie wg reguły B (nazwa powszechna → rodzaj + przedmiot → przedmiot obcięty) | 91,2 % tytułów > 100 znaków [B]; zapis przedmiotowy lepiej rozróżnia artykuły [A] | przeliczenie kolekcji 6,4–12,5 h |
| numer aktu: ELI czy adres Dz.U. | ELI (CELEX dla UE) | tożsamość aktu; lepsze trafienie aktu [pomiar własny] | jak wyżej |
| wektor „art. —” dla powiązań bez numeru artykułu [B] | brak wektora | reguła wymaga numeru artykułu | 1 761 dodatkowych punktów |
| CELEX jako numer aktu UE [B] | tak | CELEX jest numerem aktu prawnego UE | 86,6 % orzeczeń TSUE bez wektora [B] |
| OpenSearch czy Elasticsearch [B] | OpenSearch | licencja Apache 2.0; równorzędność techniczna [B] | — |
| wartości rang organów [B] | wartości wyjściowe B, strojone na części rozwojowej | parametr rankingu, nie polityka produktu | — |
| progi pokrycia członkostwa linii [A] | ustalane pomiarem na 100 liniach; kryterium bramki z rozdz. 9.1 | parametr jakości mierzony | — |
| zgoda na `lightgbm` [A] | niepotrzebna na starcie — regresja logistyczna [B]; wraca przy ≥ 20 000 ocenionych par | liczebność części rozwojowej | — |
| rozbieżność Docker w zleceniu i w rejestrze [A] | wchodzi w decyzję o drodze instalacji (rozdz. 15.1) | START.md: „Docker nie zainstalowany” | — |

---

## 16. Uzasadnienie i granice rekomendacji

### 16.1 Dlaczego ta architektura

Zaawansowanie tej architektury nie polega na doborze silników — PostgreSQL, OpenSearch i
Qdrant są rozwiązaniami dojrzałymi i oba zespoły wybrały je niezależnie. Polega na sześciu
własnościach, z których każda jest sprawdzalna:

| Własność | Czym jest sprawdzalna | Czego nie ma w systemie zastanym |
|---|---|---|
| wersjonowanie wymuszane przez bazę — brzmienie nie nakłada się na inne ani nie wychodzi poza okres aktu | próba wstawienia nakładki kończy się błędem ograniczenia | `wersja_do` przy 12 aktach z 43 004 [dane z dysku: USTALENIA-WERSJONOWANIE-AKTOW] |
| publikacja wydania w wielu magazynach atomowo względem użytkownika i wycofywalna w sekundach | ćwiczenie wycofania przywraca liczniki i skróty | bieg dobowy z audytem, 1 745 565 wpisów dziennika napraw [A] |
| zakotwiczenie wyszukiwania w przepisie przy zgodności z pkt 6 — wektor normalizuje hipotezę przepisu, znaczenie niesie model językowy i BM25, a porządek dokumentów — cechy spoza wektora | pomiar hipotez przepisów na części rozwojowej; brak wektora surowego zapytania w kodzie | wektory fragmentów zatrute metryką portalu (99,6 %) [A] |
| treść prawa w odpowiedzi wyłącznie z bazy — przytoczenia przez przesunięcia, brzmienia na datę, weryfikator powołań | kontrola maszynowa każdej odpowiedzi | — |
| autorytet orzeczenia liczony w kontekście przepisu z charakterem cytowania i bramką jakości grafu | zbiór wzorcowy 500 cytowań; 100 linii ocenionych | `orzeczenia_ranga` = stały szczebel organu [Ustalenia] |
| trafność deklarowana wyłącznie z przedziałem ufności, per klasa, z kontrolą szumu ocen | raport protokołu 12.3 | recall@10 0,528–0,613 bez przedziału i bez podziału na klasy [dane z dysku: zlecenie] |

Skalowalność wynika z rozdzielenia ciężarów: system prawdy rzędu 45 GB mieści się w buforze
jednego węzła; indeks leksykalny skaluje się poziomo fragmentami i replikami; przestrzeń
wektorowa jest z reguły ograniczona do rzędu 1 mln punktów; obliczenia grafowe są wsadowe i
trwają sekundy [A, B]. Rozbudowa nie wymaga przebudowy, bo moduły wiążą się wyłącznie przez
rejestr tożsamości i widoki `api_*`, a indeksy — przez numer wydania (rozdz. 11.2).

### 16.2 Gdzie architektura ustępuje ideałowi

| Ograniczenie | Skala | Dlaczego zostaje |
|---|---|---|
| brak wektorów treści | utrata 9,4 pkt proc. na nagłówkach artykułów i 11,8 pkt proc. na nagłówkach komentarzy wobec wektora treści [B] | pkt 6 zlecenia jest nienaruszalny |
| znaczenie zapytania zależy od zewnętrznego API | tryb lokalny bez klasyfikacji modelem | brak GPU i lokalnego modelu o jakości wystarczającej; dowód z rozdz. 2.8 wyklucza model lokalny jako źródło treści |
| czas odpowiedzi trybu pełnego | rząd 6–12 s [szacunek] | kroki modelu; wynik lokalny po ułamku sekundy łagodzi, nie usuwa |
| brzmienia historyczne w większości rekonstruowane | tekst U dla 4 % aktów | brzmień „na dzień” nie ma w żadnym źródle urzędowym [dane z dysku: zlecenie] |
| graf niekompletny | 75–78 % powołań precedensów; Portal 11–19 % [Ustalenia] | materiał; wydobycie z nowej treści poprawi, nie domknie |
| orzecznictwo WSA/NSA zamrożone | 2 248 466 orzeczeń [dane z dysku] | CBOSA zamknięta |
| komentarze szczątkowe | 3 378 z 47 publikacji, brak KSH, KRO, KP [dane z dysku] | brak kanału i licencji |
| brak aktów lokalnych | — | źródło nierozpoznane |
| próg 99 % w klasach opisowych | niewykazany i niepewny | rozdz. 12.6 |
| jeden klaster PostgreSQL | awaria zabiera wszystkie bazy składowe | replika i odtworzenie do punktu w czasie ograniczają; rozdzielenie klastrów kosztuje integralność kluczy obcych |

---

## 17. Kryteria odbioru

| Warunek sprawdzalny | Sposób sprawdzenia |
|---|---|
| cały DDL rozdz. 6.4 wykonuje się na PostgreSQL 18 | `psql -v ON_ERROR_STOP=1 -f schemat.sql` kończy się kodem 0 |
| brzmienie nachodzące na istniejące i brzmienie poza okresem aktu są odrzucane | dwa `INSERT` testowe kończą się błędem ograniczenia |
| oznaczenie aktu nie wskazuje dwóch aktów w tym samym dniu | `INSERT` testowy dla `KKW` z nakładającym się okresem kończy się błędem |
| tekst wejściowy wektora dłuższy niż 150 znaków albo z tytułem > 100 znaków nie zostaje zapisany | `INSERT` testowy kończy się błędem `CHECK` |
| każdy punkt kolekcji wydania ma rekord `wejscie_wektora` z przepisem w `tozsamosc.przepis` | liczniki Qdrant i PostgreSQL równe; kontrola `klucz-bez-tozsamosci` = 0 |
| każda krawędź grafu ma źródło i kandydatów przemapowanych przez `orzeczenie_identyfikator` | kontrola `mapa-identyfikatorow-grafu` = 0 |
| zgodność sygnatury kandydata wybranego z `sygnatura_celu` | ≥ 99,5 % krawędzi `jednoznaczny` (stan zastany 99,55 %) |
| linie automatyczne publikowane wyłącznie po bramce grafu | stan bramki zapisany w metryce wydania; brak linii `opublikowana` przed jej przejściem |
| numer wydania w indeksach równy wskaźnikowi w bazie | żądanie testowe po publikacji i po wycofaniu trafia do indeksów `w<nr>` zgodnych z `wskaznik.aktywne` |
| wycofanie wydania przywraca stan poprzedni | ćwiczenie: publikacja testowa, wycofanie, porównanie skrótów tabel i liczników indeksów |
| zbiór adresowy syntetyczny i rzeczywisty | ≥ 99,9 % na części testowej każdego |
| zero trafień par przeciwstawnych | lista kontrolna w teście regresji |
| p95 trybu lokalnego ≤ 300 ms przy 5 użytkownikach | test obciążeniowy `k6` |
| wierność przytoczeń 100 %, identyfikatory spoza bazy 0, brzmienia z niewłaściwej daty 0 | automat na każdej odpowiedzi części testowej |
| powołania przepisów spoza wyników narzędzi | raport weryfikatora; > 1 % odpowiedzi blokuje wydanie |
| próg 99 % | raport protokołu 12.3 z liczebnością nominalną i efektywną, dolną granicą CP per klasa; brak deklaracji w klasie bez pomiaru |
| każda liczba w dokumentacji wdrożeniowej ma pochodzenie | przegląd redakcyjny |

---

## 18. Źródła zewnętrzne

| Temat | Odnośnik |
|---|---|
| Ograniczenia czasowe i kolumny wirtualne w PostgreSQL 18 | [PostgreSQL 18 Release Notes](https://www.postgresql.org/docs/release/18.0/) |
| `WITHOUT OVERLAPS`, `PERIOD`, akcje klucza obcego czasowego, niezmienność wyrażeń kolumn wyliczanych | [PostgreSQL 18 — CREATE TABLE](https://www.postgresql.org/docs/18/sql-createtable.html) |
| Zmienność `convert_to`, `textsend`, `sha256`, `md5` | [pg_proc.dat, REL_18_STABLE](https://raw.githubusercontent.com/postgres/postgres/REL_18_STABLE/src/include/catalog/pg_proc.dat) |
| Powód zmienności `STABLE` funkcji `convert_to` | [pgsql-bugs, BUG #4421](https://www.postgresql.org/message-id/20831.1221673615@sss.pgh.pa.us) |
| Klon indeksu przez dowiązania twarde | [OpenSearch — Clone Index API](https://docs.opensearch.org/latest/api-reference/index-apis/clone/) |
| Ceny, bufor podręczny, retencja, tokenizator, budżet zadania modeli Claude | umiejętność `claude-api`, stan 2026-06-24; [Claude — Pricing](https://platform.claude.com/docs/en/about-claude/pricing) |
| Halucynacje narzędzi AI w badaniach prawniczych | [Magesh i in., arXiv 2405.20362](https://arxiv.org/abs/2405.20362) |
| Algorytm Leiden | [Traag, Waltman, van Eck, Scientific Reports 2019](https://www.nature.com/articles/s41598-019-41695-z) |
| Fuzja odwrotnej rangi | [Cormack, Clarke, Büttcher, SIGIR 2009](https://dl.acm.org/doi/abs/10.1145/1571941.1572114) |

---

*Koniec dokumentu. Rekomendacja Architekta Głównego: architektura docelowa bazy wiedzy prawnej Danaco LEX — Specyfikacja docelowa, wersja 1.0, 2026-09-14.*

---
*Danaco LEX — Baza wiedzy prawnej z agentem AI · v1.0 · status Projekt do decyzji Operatora*
*© 2026 Danaco Holding Group Sp. z o.o. Wszelkie prawa zastrzeżone — Dariusz Naharnowicz.*
*Warunki korzystania: [Licencja produktu](../../LICENSE). Kontakt: support@danaco-group.pl*

Danaco Core CRS v1.1.0 / © Danaco Holding Group

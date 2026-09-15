---
name: PLAN-SILNIKOW-LEX
description: Projekt warstwy silników wokół bazy Danaco LEX — cotygodniowa aktualizacja, przygotowanie, test, synchronizacja, cofanie, wyszukiwanie, generowanie, ekstrakcja, PDF, integracje
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: projekt do budowy
---

# Warstwa silników bazy `lex` — projekt budowy

| Pole | Wartość |
|---|---|
| Dokument | projekt komponentów silnikowych utrzymujących bazę `lex` w pełnej automatyzacji i samowystarczalności |
| Podstawa | zlecenie Operatora z 15.09.2026; stan bazy po domknięciu (`dokumentacja/PLAN-DOMKNIECIA-BAZY.md`) |
| Zasada nadrzędna | przez wiele miesięcy bez ingerencji człowieka baza nie traci jakości ani poprawności |
| Nienaruszalna reguła | aktualizacja **nigdy** nie idzie wprost na produkcję — zawsze najpierw baza robocza, test, migawka, dopiero synchronizacja |
| Stan wyjściowy usług | wyszukiwanie `:8713`, API v2 `:8761`, repozytorium `:8015`, generator PDF `:8796`, mosty MCP dla e-kancelarii i witryny — już działają |

## Spis treści

1. [Cel i zasada samowystarczalności](#1-cel-i-zasada-samowystarczalności)
2. [Architektura dwóch baz i katalogów obiegu](#2-architektura-dwóch-baz-i-katalogów-obiegu)
3. [Silnik aktualizacji — pobranie ze sprawdzonych źródeł](#3-silnik-aktualizacji--pobranie-ze-sprawdzonych-źródeł)
4. [Silnik przygotowania — indeks, wektor, powiązania](#4-silnik-przygotowania--indeks-wektor-powiązania)
5. [Silnik testujący — sprawność i poprawność](#5-silnik-testujący--sprawność-i-poprawność)
6. [Silnik synchronizacji — migawka i wejście na produkcję](#6-silnik-synchronizacji--migawka-i-wejście-na-produkcję)
7. [Silnik cofający — droga odwrotu](#7-silnik-cofający--droga-odwrotu)
8. [Powiadomienie e-mail](#8-powiadomienie-e-mail)
9. [Silniki wyszukiwania](#9-silniki-wyszukiwania)
10. [Silniki generowania i ekstrakcji](#10-silniki-generowania-i-ekstrakcji)
11. [Generator PDF wg standardu Danaco Core](#11-generator-pdf-wg-standardu-danaco-core)
12. [Integracje z serwisami](#12-integracje-z-serwisami)
13. [Harmonogram, wyłącznik awaryjny, dziennik](#13-harmonogram-wyłącznik-awaryjny-dziennik)
14. [Kolejność budowy](#14-kolejność-budowy)

## 1. Cel i zasada samowystarczalności

Baza `lex` ma żyć bez opiekuna. Prawo się zmienia — co tydzień pojawiają się nowe
akty, nowelizacje i orzeczenia — a baza pozostawiona sama sobie z tygodnia na tydzień
traci aktualność, a przy każdej nietrafionej aktualizacji także poprawność. Warstwa
silników zamyka ten obieg: pobiera zmiany ze sprawdzonych źródeł, przygotowuje je w
pełni (rozbiór, indeks, wektor, powiązania), sprawdza sama siebie, a na produkcję
wpuszcza tylko to, co przeszło test — z migawką zdjętą tuż przed wejściem i z drogą
odwrotu, gdy test pokaże pogorszenie.

Samowystarczalność nie jest hasłem: mierzy się ją tym, że po kilku miesiącach ciszy
wskaźnik trafień nie spadł, żaden bieg nie zostawił bazy w stanie pośrednim, a każda
zmiana ma zapisane źródło i możliwość cofnięcia.

## 2. Architektura dwóch baz i katalogów obiegu

Rdzeń projektu to rozdzielenie **bazy roboczej** od **produkcyjnej**.

| Element | Rola |
|---|---|
| Klaster produkcyjny `lex` (`127.0.0.1:5432`) | obsługuje żywe zapytania usług; nietykalny poza oknem synchronizacji |
| Baza robocza `lex_robocza` | miejsce każdej aktualizacji; tu trafia pobrany materiał, tu liczą się indeksy i wektory, tu działa test |
| `/danaco/kopie/lex-migawka` | **jeden** plik migawki produkcyjnej, nadpisywany co tydzień, z datą wykonania w nazwie wewnętrznej i manifeście |
| `/danaco/aktualizacje/dodane/<data>` | źródło aktualizacji, która weszła na produkcję — dowód, co i kiedy dołożono |
| `/danaco/aktualizacje/cofniete/<data>` | aktualizacja, którą test odrzucił albo która pogorszyła bazę — odłożona do analizy, nie skasowana |
| `/danaco/aktualizacje/dziennik.jsonl` | wiersz na bieg: zakres, wynik testu, decyzja, czas |

Baza robocza powstaje nie jako druga kopia całości, lecz jako **klon schematu z
nałożoną aktualizacją**: przed biegiem odtwarzana z ostatniej migawki produkcyjnej,
żeby test mierzył dokładnie ten stan, który wejdzie na produkcję. Qdrant dostaje
kolekcje z przyrostkiem `_robocza`, podmieniane aliasem dopiero przy synchronizacji.

## 3. Silnik aktualizacji — pobranie ze sprawdzonych źródeł

Uruchamiany timerem **w niedzielę, okno 24:00–6:00**, wyłącznie ze źródeł uznanych za
pewne. Dla aktów i orzecznictwa źródła są rozłączne i każde ma swój pobieracz:

| Materiał | Źródło pewne | Pobieracz (wzór istniejący) |
|---|---|---|
| Akty i nowelizacje | API ELI Sejmu (DU, MP) | `pozyskiwanie/eli-sejm/`, `baza/ladowanie/akty_*.py` |
| Orzeczenia | Portal Orzeczeń MS, SN, NSA, TK, TSUE, ETPCz | `zrodla/03-orzecznictwo/`, mosty pobierania |

Silnik pyta źródło **różnicowo**: bierze tylko pozycje nowsze od najwyższego znanego
adresu publikacyjnego / daty pobrania w bazie. Wynik surowy ląduje w
`/danaco/aktualizacje/dodane/<data>/surowe/` i dopiero stamtąd wchodzi do potoku.

**Wersjonowanie.** Akt prawny i orzeczenie są bytami zmiennymi w czasie: nowelizacja
nie kasuje starego brzmienia, tylko domyka jego zakres obowiązywania. Model bazy już
to niesie — `akty.brzmienie.obowiazuje` jest przedziałem dat (`daterange`), a jednostka
ma łańcuch brzmień. Silnik aktualizacji **dokłada nowe brzmienie z otwartym zakresem
i domyka poprzednie**, nigdy nie nadpisując tekstu w miejscu. Dla orzeczeń
wersjonowanie oznacza dopięcie sprostowań i zmian statusu (np. uchylenie w instancji),
nie podmianę treści.

## 4. Silnik przygotowania — indeks, wektor, powiązania

Aktualizacja nie jest gotowa do bazy, dopóki nie przejdzie tych samych procesów, co
budowa. Silnik przygotowania działa **na bazie roboczej** i wykonuje po kolei:

1. **Rozbiór** — akt na jednostki (art→ust→pkt→lit), orzeczenie na tezy i normy tez
   (skrypty domknięcia `baza/naprawy/16–18`, `13`, `15`).
2. **Indeks** — numer DanacoLex z sekwencji, adres trwały w `wspolne.indeks`,
   indeksy pełnotekstowe (`brzmienie_tsv_obowiazujace`) zakładane `CONCURRENTLY`.
3. **Wektor** — etykieta krótka i policzenie BGE-M3 przez ONNX (okno 128, CPU) dla
   nowych jednostek, tez i orzeczeń; upsert do kolekcji roboczych.
4. **Powiązania** — powołania orzeczeń do jednostek, przepis główny, orzeczenia po
   normie tezy, dziedzina i gałąź.

Każdy krok kończy się liczbą do dziennika biegu; krok, który nie osiągnął swojej
miary, zatrzymuje potok przed testem.

## 5. Silnik testujący — sprawność i poprawność

Osobny skrypt, uruchamiany po przygotowaniu, **na bazie roboczej**. Trzy grupy kontroli:

| Grupa | Co sprawdza | Narzędzie |
|---|---|---|
| Sprawność | baza wstaje, usługa odpowiada, czasy zapytań w normie | rozszerzenie `kontrola/walidacja_budowy.py` |
| Poprawność wpięcia | zero osieroconych bytów, adresy trwałe spójne, brzmienia bez dziur w czasie | `kontrola/rejestr_luk.py` na bazie roboczej |
| Poprawność wyświetlania i wyszukiwania | nowe akty i orzeczenia dają się otworzyć i znaleźć; wskaźnik trafień nie spadł | `kontrola/wskaznik_trafien.py` z zestawem także dla świeżo dodanych pozycji |

Test kończy się werdyktem maszynowym: **zielony** (wolno synchronizować), **czerwony**
(pogorszenie — cofnąć), **pusty** (aktualizacja nic nie wniosła — nie synchronizować,
nie robić migawki). Próg pogorszenia: spadek wskaźnika trafień o więcej niż punkt
procentowy w którymkolwiek zestawie albo pojawienie się nowego werdyktu czerwonego
w walidacji.

## 6. Silnik synchronizacji — migawka i wejście na produkcję

Uruchamiany **tylko po werdykcie zielonym**. Kolejność jest twarda i nieodwracalna
w środku:

1. **Migawka produkcyjna** do `/danaco/kopie/lex-migawka` — `pg_dump` katalogowy plus
   migawki kolekcji Qdrant. Jeden plik, nadpisywany; data biegu w manifeście
   `KOPIA.json` i w nazwie wewnętrznej katalogu migawki. Migawka **nie powstaje**, gdy
   aktualizacja była pusta (nie ma czego chronić) — to wprost wymaganie Operatora.
2. **Synchronizacja** różnicy z bazy roboczej na produkcyjną: nowe brzmienia,
   jednostki, orzeczenia, tezy, powiązania; podmiana aliasów kolekcji Qdrant
   `_robocza` → produkcyjne. Zmiany partiami, indeksy `CONCURRENTLY`, żadnego
   `ALTER … GENERATED` na tabeli w użyciu (regresja znana z budowy).
3. **Potwierdzenie** — powtórzony skrót testu na produkcji; przy niepowodzeniu
   natychmiastowe odtworzenie z migawki zdjętej w kroku 1.
4. **Zapis źródła** do `/danaco/aktualizacje/dodane/<data>` i wiersz w dzienniku.

## 7. Silnik cofający — droga odwrotu

Cofanie jest równorzędnym silnikiem, nie ratunkiem doraźnym. Wyzwala je werdykt
czerwony testu (na bazie roboczej — wtedy aktualizacja w ogóle nie wchodzi) albo
niepowodzenie potwierdzenia po synchronizacji (wtedy produkcja wraca z migawki).

| Wynik biegu | Działanie silnika cofającego |
|---|---|
| Test czerwony na bazie roboczej | aktualizacja nie wchodzi; źródło do `/aktualizacje/cofniete/<data>` z powodem |
| Potwierdzenie po synchronizacji nieudane | odtworzenie produkcji z migawki; źródło do `/aktualizacje/cofniete/<data>` |
| Aktualizacja pusta | brak migawki, brak synchronizacji, wiersz „bez zmian" w dzienniku |
| Aktualizacja weszła i potwierdzona | źródło do `/aktualizacje/dodane/<data>` |

Każde cofnięcie zostawia w `cofniete` komplet: surowe źródło, log przygotowania, wynik
testu i przyczynę — żeby dało się później zrozumieć, dlaczego dana partia nie weszła.

## 8. Powiadomienie e-mail

Po każdym biegu, który zapisał do bazy roboczej, silnik wysyła list wskazujący
**zakres aktualizacji**: ile aktów nowych i znowelizowanych, ile orzeczeń, jakie
gałęzie, wynik testu i decyzję (weszło / cofnięte / bez zmian). Nadawca i odbiorca z
konfiguracji serwera; treść z szablonu tekstowego, bez załączników. List jest jedynym
regularnym sygnałem do człowieka — ma być czytelny w trzydzieści sekund.

## 9. Silniki wyszukiwania

Warstwa wyszukiwania już stoi (`uslugi/zapytania/`, usługa `:8713`) i po domknięciu
obejmuje cztery tory:

- **dosłowny** — adres przepisu i sygnatura orzeczenia (rozbiór + słownik skrótów
  z warstwą rdzeni, adres głębszy niż artykuł);
- **pełnotekstowy** — brzmienia, tezy i orzeczenia w PostgreSQL, indeks częściowy
  na brzmieniach obowiązujących;
- **wektorowy** — kolekcje `lex_przepisy`, `lex_akty`, a po domknięciu `lex_tezy`
  i `lex_orzeczenia`;
- **złączenie RRF** — klucz jednostki po (ELI, numer kanoniczny), remis rozstrzyga
  tor wektorowy.

Zadanie warstwy silników: utrzymać te tory aktualnymi po każdej synchronizacji
(reindeks pełnotekstowy, upsert wektorów) bez ręcznego kroku.

## 10. Silniki generowania i ekstrakcji

- **Generowanie** — autotezy z uzasadnień (`katalogowanie/autotezy/`), oznaczane jako
  opracowanie maszynowe, nie teza sądu; opracowania procesowe i ściągi na salę
  (zwięzłe, wg pamięci `feedback-zwiezle-opracowania-procesowe`).
- **Ekstrakcja** — repozytorium `lex` na serwisie klienta wystawia każdy akt i każde
  orzeczenie w postaci strukturalnej (JSON, `most/repo_prawa_v2.py`, usługa `:8015`)
  jako źródło dla PDF i dla integracji.

## 11. Generator PDF wg standardu Danaco Core

Generator istnieje (`danaco-core/baza-lex/pdf/serwer_pdf.py`, WeasyPrint, usługa
`:8796`) i zna dwie papeterie: **danaco-lex** i **e-kancelaria** — ta druga dopracowana
pod poprawne formatowanie orzeczeń i aktów. Zadanie warstwy silników:

1. Objąć generatorem **każdy** akt i **każde** orzeczenie wprost z repozytorium
   (dziś składa na żądanie; docelowo także wstępnie dla najczęściej pobieranych).
2. Zachować zgodność ze standardem Danaco Core (tokeny barw z `tokeny.py`, kroje
   z katalogu `kroje`, znak wodny okresu bezpłatnego).
3. Formatowanie osobne dla aktu (jednostki, brzmienia, przypisy o nowelizacjach)
   i dla orzeczenia (sentencja, uzasadnienie, teza jako opracowanie oznaczone).

## 12. Integracje z serwisami

Baza jako jedno źródło prawa dla całego ekosystemu, przez API v2 `:8761` i mosty MCP:

| Serwis | Wejście do bazy | Stan |
|---|---|---|
| danaco-lex.pl | witryna `:3300`, konta `:8795`, silnik `:8793`, most MCP witryny | działa |
| e-kancelaria.app | aplikacja `:3000`, most przepisów `:3200`, most instytucji `:3400`, silnik `:8792` | działa |
| Plugin Danaco LexAI Pro | serwer MCP `:8766` (mcp.danaco-core.pl) | działa |
| danaco-hub | do podłączenia przez API v2 / MCP | do budowy |
| eAdmin | do podłączenia przez API v2 / MCP | do budowy |
| Danaco Core | wspólne tokeny projektu, generator PDF | częściowo |

Integracja nowych serwisów (danaco-hub, eAdmin) idzie tą samą drogą co istniejące:
most MCP nad API v2, bez bezpośredniego dostępu do klastra.

## 13. Harmonogram, wyłącznik awaryjny, dziennik

- **Timery systemd** — `danaco-lex-aktualizacja.timer` (niedziela 24:00, `Persistent=true`,
  żeby bieg pominięty przy wyłączonym serwerze wykonał się po starcie), łańcuch jednostek
  `aktualizacja → przygotowanie → test → (synchronizacja | cofanie) → powiadomienie`
  spięty przez `OnSuccess=`/`OnFailure=`.
- **Wyłącznik awaryjny** — plik `/danaco/aktualizacje/STOP`; obecność wstrzymuje cały
  łańcuch przed pobraniem. Człowiek zatrzymuje automat jednym dotknięciem, bez zaglądania
  w systemd.
- **Dziennik** — `/danaco/aktualizacje/dziennik.jsonl` i `wspolne.dziennik_biegow`;
  każdy bieg zostawia ślad nawet wtedy, gdy nic nie wniósł.

## 14. Kolejność budowy

| Kolejność | Komponent | Zależy od |
|---|---|---|
| 1 | Baza robocza `lex_robocza` i katalogi obiegu | domknięcie bazy |
| 2 | Silnik synchronizacji + migawka (najpierw droga bezpieczna) | 1 |
| 3 | Silnik cofający | 2 |
| 4 | Silnik testujący | 1 |
| 5 | Silnik przygotowania (indeks, wektor, powiązania) | 1, 4 |
| 6 | Silnik aktualizacji (pobranie różnicowe) | 5 |
| 7 | Powiadomienie e-mail | 6 |
| 8 | Timery i wyłącznik awaryjny — spięcie łańcucha | 2–7 |
| 9 | Rozszerzenie generatora PDF na cały korpus | domknięcie bazy |
| 10 | Integracje danaco-hub, eAdmin | API v2 |

Kolejność jest odwrotna do biegu produkcyjnego celowo: najpierw powstają silniki
ochronne (migawka, cofanie, test), a dopiero na końcu ten, który wpuszcza zmiany.
Automat, który potrafi się cofnąć, wolno uczyć pobierania; nie odwrotnie.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

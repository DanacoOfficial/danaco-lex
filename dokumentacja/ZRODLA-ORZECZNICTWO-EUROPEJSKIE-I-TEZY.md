---
name: ZRODLA-ORZECZNICTWO-EUROPEJSKIE-I-TEZY
description: Orzecznictwo TSUE i ETPCz po polsku oraz źródła tez — pomiary, licencje, ostrzeżenie o pochodzeniu
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: ustalenia z badania
---

# Orzecznictwo europejskie i tezy

Badanie z 14.09.2026, liczby z rzeczywistych wywołań.

## Ostrzeżenie, które trzeba rozstrzygnąć przed budową warstwy tez

**Baza zastana ma 950 371 tez, a jedyne sprawdzone źródło publiczne daje około 45 000.**
To rozbieżność dwudziestokrotna. Żaden ze zbadanych kanałów publicznych nie tłumaczy
pochodzenia pozostałych 905 tysięcy.

Sprawdzone i wykluczone jako źródło tej skali:

| Źródło | Co daje | Dlaczego nie tłumaczy |
|---|---|---|
| SAOS, pole `summary` | ~44 900 tez, pokrycie 8,3 % | jedyne publiczne, rząd wielkości za mały |
| Portal Orzeczeń MS, pole „Teza" | to samo co SAOS | SAOS jest jego agregatem, nie źródłem niezależnym |
| OSNC, OSNKW, OSNP, OSNAPiUS | zbiory urzędowe SN | **wydaje Wolters Kluwer**, brak postaci maszynowej, `sn.pl/orzecznictwo/` zwraca 403 |
| OTK ZU Trybunału Konstytucyjnego | **tylko sygnatura publikacyjna**, nie tekst tezy | aplikacja JSF, brak API, i tak bez tez |
| HUDOC, streszczenia `CLIN` | 6 538 pozycji | **wyłącznie po angielsku, zero po polsku** |
| CBOSA (NSA, WSA) | — | **nie ma pola tezy w ogóle** |

Zbiory tej wielkości znane są wyłącznie z komercyjnych systemów informacji prawnej.
**Pochodzenie 202 545 tez kuratorowanych trzeba ustalić, zanim warstwa tez trafi do
produktu.** To jest ryzyko prawne, nie techniczne.

## Orzecznictwo europejskie — rozstrzygnięcie

**CELLAR Urzędu Publikacji UE** — jedyny kanał dający pełne teksty po polsku na
licencji **CC BY 4.0**, czyli nadającej się do użytku komercyjnego.

| Deskryptor | Znaczenie | Pozycji po polsku |
|---|---|---:|
| CJ | wyroki Trybunału Sprawiedliwości | 18 154 |
| TJ | wyroki Sądu UE | 12 897 |
| CC | **opinie rzeczników generalnych** | 11 493 |
| CO / TO | postanowienia TS i Sądu | 4 276 / 4 021 |
| FJ / FO | Sąd do spraw Służby Publicznej | 724 / 532 |
| CP / CV | stanowiska i opinie | 42 / 29 |
| **razem pełnotekstowe** | | **52 168** |
| `_SUM` | **streszczenia urzędowe TSUE** | **1 413** |

**Mamy 3 925 orzeczeń TSUE. CELLAR daje 52 168** — to trzynastokrotne powiększenie za
około godzinę pobierania, w tym 11 493 opinie rzeczników generalnych, których w bazie
zastanej nie ma wcale.

Tempo zmierzone: **18,4 dokumentu na sekundę** przy czterech strumieniach, średnio
68–88 kB na dokument. Całość: 3,5–4,6 GB, **około 47 minut**.

Procedura: SPARQL do wylistowania sygnatur CELEX (1 000 rekordów na żądanie,
500 rekordów/s), potem REST z negocjacją treści `Accept-Language: pol`.

### Europejski Trybunał Praw Człowieka — warstwa tylko obcojęzyczna

| Miara | Wartość |
|---|---:|
| dokumentów razem | 211 856 |
| wyroki Wielkiej Izby i Izby | 71 583 |
| **sprawy przeciwko Polsce** | **9 576** |
| wyroki przeciwko Polsce | 1 346 |
| **dokumentów po polsku** | **1 316** |

Polskie tłumaczenia są objęte prawem autorskim i **wymagają pisemnej zgody na użycie
komercyjne**. 1 139 z 1 316 wykonały polskie organy publiczne — u nich to informacja
publiczna, ale są rozproszone: pod wskazanymi adresami znaleziono 38 plików na stronie
Trybunału Konstytucyjnego i jeden na stronie NSA. To nie zastąpi HUDOC ilościowo.

Wniosek: warstwę ETPCz da się zbudować na tekstach angielskich i francuskich
(71 583 wyroki, około 9,9 GB, 2,4 godziny), z polskim indeksem po 9 576 sprawach
przeciwko Polsce.

## Kanały wykluczone

| Źródło | Powód |
|---|---|
| **EUR-Lex (serwis WWW)** | zwraca automatom **HTTP 202 z pustym ciałem**, także dla `robots.txt` — zablokowany; CELLAR działa i jest zbędny |
| **curia.europa.eu** | nowy portal oparty na JavaScripcie, identyfikatory dokumentów nieobecne w HTML — brak kanału maszynowego |
| **EUIPO** | `api.euipo.europa.eu` zwraca 404, `robots.txt` zabrania wyszukiwarki orzecznictwa |
| **EFTA Court** | publikuje wyłącznie po angielsku |
| **data.europa.eu, Zenodo, Hugging Face** | brak korpusu polskiego; jedyny zbiór TSUE jest anglojęzyczny |
| **SAOS jako źródło sądów administracyjnych** | `courtType=ADMINISTRATIVE` zwraca **zero** |

## HUDOC — kanał zamknięty dla automatu przedstawiającego się uczciwie

Sprawdzone 16.09.2026 przy próbie dociągnięcia treści **3 359 spraw ETPCz**, które
stoją w bazie bez treści i nie mają pliku na dysku (`zrodla/03-orzecznictwo/etpcz-hudoc`).

| identyfikator w `User-Agent` | odpowiedź `hudoc.echr.coe.int` |
|---|---|
| `DanacoLexBot/1.0 (+support@danaco-group.pl)` | **403** — przesłona Cloudflare „Just a moment…" |
| `ClaudeBot/1.0` | **204** — puste ciało, zero treści |
| strona główna, identyfikator własny | **403** |

`robots.txt` nie rozstrzyga sprawy w żadną stronę: `hudoc.echr.coe.int/robots.txt`
**nie istnieje** — adres oddaje powłokę aplikacji jednostronicowej z kodem 200, nie plik
reguł. `www.echr.coe.int/robots.txt` istnieje, ma wyłącznie sekcję `User-Agent: *`
i zakazuje tras wyszukiwania; **sekcji dla ClaudeBota ani żadnego innego automatu
w nim nie ma**. Wcześniejsze ustne ustalenie o zapisie „ClaudeBot Disallow: /"
nie potwierdziło się w pliku.

Rozstrzyga zachowanie serwisu, nie plik reguł: **pod każdym uczciwie zadeklarowanym
identyfikatorem automatu HUDOC treści nie wydaje.** Treść wychodzi dopiero po podaniu
się za przeglądarkę — tak działa zastany `pozyskiwanie/hudoc/pobierz_etpcz_pol.py`
(`UA = "Mozilla/5.0"`), i tak powstało 6 217 plików leżących dziś na dysku.

**Kanał uznany za zamknięty. Przesłony nie obchodzimy** — ani podszyciem się pod
przeglądarkę, ani rozwiązywaniem wyzwania JavaScript (zasada Z22 z `PLAN-DOMKNIECIA-LEX-v3.md`:
`robots.txt` i regulaminów nie obchodzimy, tylko legalny kanał). Skutek dla bazy:
3 359 spraw ETPCz zostaje bez treści, wykaz w `kontrola/etpcz-do-pobrania.jsonl`
(numer Danaco, `itemid` HUDOC, sygnatura skargi, język).

Drogi wyjścia, każda wymaga decyzji Operatora, nie biegu agenta:
zapytanie do ECHR o dostęp maszynowy albo o zrzut zbioru; sprawdzenie, czy sprawy
te są w zbiorach pochodnych (CLIN, zbiory uczelniane); odpuszczenie warstwy —
5 635 spraw ETPCz z treścią w bazie zostaje nietknięte.

### Do decyzji Operatora: metoda, którą pobrano materiał zastany

`pozyskiwanie/hudoc/pobierz_etpcz_pol.py` przedstawia się jako `Mozilla/5.0`, czyli
**podaje się za przeglądarkę**. Tą drogą powstało 6 217 plików leżących dziś
w `zrodla/03-orzecznictwo/etpcz-hudoc` i treść 5 635 spraw stojących w bazie.

Rozstrzygnięcie koordynatora z 16.09.2026: **materiał zostaje, metoda ma być opisana,
a nie powtarzana.** Skrypt nie jest uruchamiany ponownie. Zmiana identyfikatora
na uczciwy sprawia, że serwis nie wydaje treści (403 albo 204), więc skrypt w obecnej
postaci jest albo nieskuteczny, albo działa przez podszycie — trzeciej możliwości nie ma.

Do rozstrzygnięcia przez Operatora, poza zakresem biegów agenta:

* czy materiał pobrany tą metodą zostaje w bazie produkcyjnej,
* czy występujemy do ECHR o zgodę albo o dostęp maszynowy, co zalegalizowałoby
  zarówno materiał zastany, jak i brakujące 3 359 spraw,
* czy skrypt zostaje w repozytorium jako zapis historii, czy jest wycofany.

Do czasu rozstrzygnięcia skrypt traktować jako **nieczynny**.

Ta sama uwaga dotyczy każdego innego kanału, w którym `User-Agent` nie mówi prawdy —
przy dopisywaniu nowego źródła sprawdzać to na równi z `robots.txt`.


## Luka czasowa w CELLAR

Metadane są niemal bieżące — najnowszy wpis polski nosi datę sprzed czterech dni.
**Treść zostaje w tyle:** próba dwunastu wyroków z 2024 r. dała dziewięć z treścią,
podczas gdy roczniki 2015, 2020, 2023 i 2025 dają komplet. Ostatnie kilkanaście
miesięcy trzeba domykać osobno.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

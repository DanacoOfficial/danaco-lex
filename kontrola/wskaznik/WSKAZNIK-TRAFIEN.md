# Wskaźnik trafień usługi zapytań — 15.09.2026

Pomiar na usłudze produkcyjnej :8713, 1 849 zapytań z rozstrzygniętym wzorcem.
Narzędzie: `kontrola/wskaznik_trafien.py` (próbki losowane z ziarnem, powtarzalne).
Surowe wyniki: `WSKAZNIK-20260915T111829Z.json` (A–C), `WSKAZNIK-20260915T111850Z.json` (D),
szczegóły zapytań w `szczegoly-*.jsonl`.

## Wynik ścisły — trafiony dokładnie przepis wzorcowy

| Zestaw | Zapytań | @1 | @5 | @10 | Mediana |
|---|---:|---:|---:|---:|---:|
| A1 adres przepisu, kodeksy („art. 415 kc”) | 300 | **100 %** | 100 % | 100 % | 2 ms |
| A2 adres przepisu, inne ustawy („art. 12 UGN”) | 200 | **100 %** | 100 % | 100 % | 2 ms |
| A3 sygnatura orzeczenia („III CZP 34/20”) | 300 | **30 %** | 30 % | 30 % | 51 ms |
| A3 po naprawie rozbioru sygnatur (`WSKAZNIK-20260915T122325Z.json`) | 300 | **99 %** | 100 % | 100 % | 1 ms |
| A3 po naprawie zapisów prawnika (`WSKAZNIK-20260915T132556Z.json`) | 300 | **100 %** | 100 % | 100 % | 1 ms |
| C tytuł jednostki wpisany dosłownie | 300 | **74 %** | 93 % | 96 % | 372 ms |
| D fraza prawnika bliska zagadnieniu | 149 | **50 %** | 75 % | 80 % | 428 ms |
| D opis sytuacji własnymi słowami | 149 | **24 %** | 42 % | 48 % | 169 ms |
| B 12 pierwszych słów tezy → przepis główny | 300 | **12 %** | 18 % | 20 % | 199 ms |

Zestaw D: 150 losowych przepisów z tytułem z aktów w mocy; zapytania napisali agenci-prawnicy
bez dostępu do wyszukiwarki, bez numeru artykułu i bez nazwy aktu.

## Trafiony właściwy akt

| Zestaw | akt @1 | akt @5 |
|---|---:|---:|
| D fraza bliska zagadnieniu | 80 % | 95 % |
| D opis sytuacji | 52 % | 75 % |
| C tytuł dosłownie | 80 % | 95 % |
| B początek tezy | 28 % | 50 % |

## Wynik oceniony — czy odpowiedź jest trafna, choć nie jest wzorcem

Przepis wzorcowy to jeden z możliwych dobrych wyników. Wszystkie 188 zapytań zestawu D, w których
wzorzec nie stanął na pozycji 1, ocenili agenci-prawnicy: czy w pierwszej piątce jest przepis, który
prawnik przyjąłby jako odpowiedź. Ocena surowa — wspólne słowo albo ten sam dział prawa nie wystarcza,
wątpliwość rozstrzyga na nietrafny. Oceny: `OCENA-AGENTOW-20260915.json`.

| Zestaw | Zapytań | trafny @1 | trafny @5 |
|---|---:|---:|---:|
| D fraza prawnika bliska zagadnieniu | 149 | **61 %** | **81 %** |
| D opis sytuacji własnymi słowami | 149 | **32 %** | **52 %** |

Bez przepisów czysto technicznych i bez przepisów przypiętych w bazie do złego aktu (100 zapytań):
fraza bliska zagadnieniu 60 % / 82 %, opis sytuacji 34 % / 55 %.

**Zestaw B nie nadaje się na wskaźnik.** Z 40 losowych chybień tylko 21 miało wzorzec rzeczywiście
zgodny z tezą, a w 13 dwanaście pierwszych słów tezy nie pozwalało rozpoznać zagadnienia. Wzorcem jest
przepis najczęściej powołany w orzeczeniu, a to zwykle przepis procesowy: art. 477 k.p.c. jest wzorcem
w 60 z 300 zapytań. Na 15 rzetelnych przypadkach wyszukiwarka trafiła 2.

## Przyczyny chybień, które da się usunąć

1. **Sygnatury — 30 % zamiast ~98 %.** Dwie wady w warstwie zapytań:
   * rozbiór nie rozpoznaje sygnatur sądów administracyjnych („VIII SA/Wa 25/15”, „OSK 1117/04”,
     „FSK 1952/04”) — 162 z 300 zapytań poszło jako opisowe;
   * `sygnatura_norm` w bazie jest wersalikami („II CA 74/13”), a rozbiór zachowuje wielkość liter
     („II Ca 74/13”) — 47 rozpoznanych sygnatur nie znalazło orzeczenia.
   Po obu poprawkach ta sama próbka daje 295 z 300 (sprawdzone zapytaniem do bazy).
   **Usunięte 15.09** (`uslugi/zapytania/rozbior.py`, `tory.py`): przez usługę A3 @1 99,3 %, @5 100 %
   — dwa zapytania mają na pozycji 1 tę samą sprawę zapisaną „SA/Łd” zamiast „SA/Ld”. Sprawdzian
   `kontrola/sprawdzian_sygnatur.py` na 5 000 innych orzeczeń: 99,8 %; zmian rodzaju rozbioru
   w A1, A2, C i D — zero.

   **Druga tura 15.09 — zapisy, którymi sygnaturę wpisuje prawnik.** Weryfikacja pokazała, że
   rozpoznawana była tylko sygnatura stojąca sama: „sygn. akt X” i „sygn. X” trafiały 0 na 1 800,
   nazwa organu przed sygnaturą i data po niej — 0, spacje wokół ukośnika w sygnaturze TSUE i numerze
   skargi ETPCz — 0, pisownia małymi literami bez wydziału rzymskiego (całe TK) — 0. Odwrotnie,
   128 z 314 zapisów podobnych do sygnatury (numery aktów unijnych „WE 44/2001”, zbiory „OSNC
   2004/12/196”, skróty urzędów „ZUS 12/2020”, daty, ułamki) rozbiór brał za sygnaturę i fałszował
   metadane odpowiedzi.

   Rozbiór dopuszcza teraz ramę cytatu („wyrok SN z dnia 6 lipca 2021 r., sygn. akt III CZP 34/20,
   OSNC 2021, nr 3, poz. 18”), a o tym, czy człon przed numerem jest repertorium, rozstrzyga wykaz
   z bazy (`uslugi/zapytania/repertoria.py`, generuje `buduj_repertoria.py`). Data, organ i
   miejscowość z ramy porządkują wyniki, a etykieta podaje sąd, nie kategorię organu
   („I C 474/14 · Sąd Okręgowy w Słupsku · 2016-09-09”). Wyniki:

   | Zapis | Rozbiór całej tabeli (2,87 mln, klucz zgodny) | Usługa, próbka 2 100 |
   |---|---:|---:|
   | sygnatura sama | 99,93 % | 99,86 % |
   | małymi literami | 99,93 % | 99,86 % |
   | spacje wokół ukośnika | 99,92 % | 99,86 % |
   | „sygn. akt X”, „sygn. X” | 99,93 % | 99,90 % |
   | cytat z datą, „sygn. akt” i zbiorem | 99,93 % | 99,90 % |
   | data po sygnaturze | 99,93 % | 99,86 % |
   | cudzysłów | 99,93 % | 99,86 % |

   Zapisy, które sygnaturą nie są (92 zapytania weryfikatorów): 0 uznanych za sygnaturę. Zmian rodzaju
   rozbioru w A1, A2, C, D, w 43 855 tytułach jednostek, 40 680 adresach „art. N SKRÓT” i 60 000
   początkach tez — zero. Zmieniło się 1 474 ze 145 705 tytułów aktów: to tytuły publikowanych w Dz.U.
   wyroków i postanowień TK („Wyrok Trybunału Konstytucyjnego z dnia … sygn. akt SK 35/01”), które
   idą teraz torem dosłownym wprost do tego orzeczenia.

   Kryterium pomiaru A3 porównuje teraz sygnaturę po postaci `sygnatura_norm`, a nie po surowym
   tekście: „II SA/Ld 813/14” i „II SA/Łd 813/14” to ta sama sprawa pod tym samym kluczem, a dawne
   porównanie liczyło ją jako chybienie (2 z 300). Ten sam pomiar starym kryterium daje 298 z 300.

   Zostaje rozróżnienie spraw o tej samej sygnaturze: to samo orzeczenie stoi na pozycji 1 w 70 %
   (w pierwszej dziesiątce w 99,8 %), bo „I C 474/14” nosi w bazie kilka spraw różnych sądów.
   Bez sądu albo daty w zapytaniu nie da się wskazać właściwej — usługa dopisuje wtedy uwagę i podaje
   sąd oraz datę przy każdym wyniku.
2. **Przepisy ustawy o Policji pod ustawą o podatkach i opłatach lokalnych.** Skrót `UPOL` rozwiązano do
   `DU/1991/31`; z 399 jednostek tego aktu około 305 ma treść ustawy o Policji. W zestawie D 7 ze 150
   przepisów miało treść niepasującą do aktu — agenci zgłosili to sami.
3. **Tytuły jednostek, które nie są tytułami.** Część jednostek ma w `tytul` początek treści
   („Prezes Urzędu, w drodze decyzji:”) albo tytuł powtarzany w wielu aktach („Zmiana ustawy o podatku
   dochodowym…”). W zestawie C 22 z 78 chybień na pozycji 1 miało przed wzorcem jednostkę o identycznym
   tytule.
4. **Adres z indeksem górnym.** „art. 449^9 kc” nie trafia torem dosłownym; „art. 449⁹ kc” i
   „art. 4499 kc” trafiają dopiero wektorem.

## Ile wyników daje zapytanie i skąd szum (15.09, po uwagach Operatora)

**Liczba wyników.** Zapytanie opisowe bierze 20 kandydatów z toru pełnotekstowego i 20 z wektorowego,
łączy je RRF i zwraca **zawsze 10 przepisów** — bez progu trafności, więc ogon listy wypełnia się
nawet wtedy, gdy nic więcej nie pasuje. Do tych 10 przepisów złożenie dokłada (25 zapytań zestawu D):
orzeczeń na pierwszej stronie mediana 7 (do 100), łącznie do stronicowania do 1 475; tez mediana 3
(do 65); linii mediana 3 (do 30). Cosinus pierwszego wyniku wektorowego: fraza bliska zagadnieniu
mediana 0,67, opis sytuacji 0,58, tytuł dosłownie 0,80.

**Który tor szumi** (`ABLACJA-TOROW-20260915.json`, wzorzec @5):

| konfiguracja | fraza bliska | opis sytuacji | tytuł dosłownie |
|---|---:|---:|---:|
| oba tory → RRF (dziś) | **75 %** | **42 %** | **93 %** |
| sam wektor | 71 % | 40 % | 81 % |
| sam pełnotekstowy | 52 % | 12 % | 88 % |
| pełnotekstowy 5 + wektor 20 | 77 % | 40 % | 93 % |
| wektor bez przepisów uchylonych | 71 % | 40 % | 81 % |

Połączenie torów nie psuje wyniku — każdy tor osobno trafia rzadziej.

**Długość zapytania** (zestaw D, wzorzec @5):

| słów | zapytań | @1 | @5 | akt @5 |
|---|---:|---:|---:|---:|
| 3–4 | 17 | 65 % | 88 % | 94 % |
| 5–6 | 74 | 55 % | 78 % | 93 % |
| 7–8 | 48 | 44 % | 75 % | 98 % |
| 9–11 | 72 | 25 % | 42 % | 75 % |
| 12–15 | 87 | 22 % | 41 % | 78 % |

**Mechaniczne cięcie zapytania do słów kluczowych** (`SLOWA-KLUCZOWE-20260915.json`): wybór 2–3 najrzadszych
słów bez sprowadzania do formy podstawowej obniżył frazę bliską zagadnieniu z 75 % do 56 % (3 słowa)
i 36 % (2 słowa) @5. Wybrane słowa gubią sens („sprzedać pistolet żadnego”, „drzwiami interwenient dwie”).
Test dotyczy strony zapytania; etykiet wektorów jako słów kluczowych nie badano — wymaga przeliczenia
90 043 wektorów.

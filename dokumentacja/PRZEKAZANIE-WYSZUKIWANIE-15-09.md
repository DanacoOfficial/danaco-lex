# Przekazanie — jakość wyszukiwania i naprawy danych (sesja 15.09.2026)

Sesja skupiona na wskaźniku trafień usługi zapytań i naprawie wad, które go obniżały.
Baza działa na produkcji (usługa `127.0.0.1:8713`). Poniżej: co gotowe, co w toku (trzej
agenci w tle), co czeka na decyzję Operatora.

## Liczby bazy na koniec sesji
- orzeczenia 2 871 304 · jednostki 398 430 (tylko poziom art/par — patrz „W toku #2") · tezy 908 464.
- Qdrant: `lex_akty` 155 039, `lex_przepisy` 90 043 (produkcyjne) + **dwie kolekcje testowe**
  `lex_przepisy_rozczl` i `lex_przepisy_trzy` (do skasowania po decyzji o postaci wektora).

## Wskaźnik trafień (pomiar 15.09, `kontrola/wskaznik/WSKAZNIK-TRAFIEN.md`)
Narzędzie `kontrola/wskaznik_trafien.py`, 1 849 zapytań z rozstrzygniętym wzorcem.

| Rodzaj zapytania | Trafnie @1 | Trafnie @5 |
|---|---:|---:|
| Adres przepisu („art. 415 kc") | 100 % | 100 % |
| Sygnatura orzeczenia | **99,3 %** (było 30 %) | 100 % |
| Fraza prawnika nazywająca zagadnienie | 61 % | 81 % |
| Opis sytuacji własnymi słowami | 32 % | 52 % |
| Tytuł przepisu dosłownie | 74 % | 93 % |

Zestaw „12 słów tezy" (20 %) odrzucony jako wskaźnik: wzorcem był przepis najczęściej
powołany, zwykle procesowy (art. 477 k.p.c. w 60 z 300 zapytań).

## GOTOWE i na produkcji (commity tej sesji)
1. **Sygnatury** (`4070f96`, `c5bfc88`): rozbiór 99,87 % formatów (sądy administracyjne,
   repertoria, TSUE, ETPCz, listy spraw łączonych, małe litery), porównanie po
   `sygnatura_norm` bez względu na wielkość liter. Sprawdzian: `kontrola/sprawdzian_sygnatur.py`.
2. **Tor pełnotekstowy przyspieszony** (`008406d`, `fd7191d`): 700–1000 ms → 93 ms mediany.
   Indeks częściowy `brzmienie_tsv_obowiazujace` (tylko brzmienia obowiązujące), ranking
   dwuetapowy, próg długości po `pg_column_size`.
3. **Kolumna `tsv` brzmień bez zamykania tabeli** (`baza/indeksy/11_tsv_brzmienia_online.py`):
   ALTER GENERATED zamykał tabelę na 27 min — zamiast tego kolumna + wyzwalacz +
   wypełnienie partiami + CREATE INDEX CONCURRENTLY.
4. **Złączenie RRF**: klucz jednostki po (ELI, numer kanoniczny), remis rozstrzyga tor
   wektorowy, byt liczony raz na tor.

## W TOKU — trzej agenci w tle (stan: żaden nie zapisał jeszcze do bazy nowych tabel)

### #1 Regresja po przepięciu UPOL — **PILNE, produkcja częściowo zdegradowana**
- Bieg `e4656cd` przepiął **6 168 jednostek** spod błędnych aktów pod właściwe (kolizja
  skrótu UPOL: przepisy ustawy o Policji stały pod ustawą o podatkach lokalnych; imienniki:
  Ordynacja, Prawo bankowe, k.k.w., Prawo atomowe, akcyza, Konstytucja 1997, k.p.w. 2001).
  **Dane poprawne**, kopia cofnięcia: schemat `naprawy.przypiecie_*` (kompletna).
- **Ale wprowadził regresje**: **60 aktów docelowych nie ma skrótu** (Policja DU/1990/179,
  Konstytucja DU/1997/483…), przez co złożenie odpowiedzi i tor dosłowny nie działają dla
  2 159 przepiętych jednostek. Potwierdzone na żywo: „art. 32 Konstytucji RP" → art. 32
  Prawa łowieckiego; „art. 1 ustawy o Policji" → złożenie puste.
- **Agent naprawia do przodu**: nadaje 60 aktom skróty, uczy rozbiór adresu Konstytucji,
  prostuje 349 etykiet Qdrant z formułą „Ustawa z dnia…", scala rozjazd baza↔wektor serii
  UPol. **Jeśli nie domknie bez cofania danych — ma zatrzymać się i zarekomendować cofnięcie.**
- **Sprawdzić po wznowieniu**: czy 60 aktów ma skrót (`select count(*) from akty.akt where
  id in (select akt_id from naprawy.przypiecie_jednostka_20260915) and (skrot is null or skrot='')`
  → ma być 0); czy „art. 32 Konstytucji RP" i „art. 1 ustawy o Policji" działają.

### #2 Podjednostki (ustęp, punkt, litera) z cięcia brzmień
- Decyzja Operatora: **NIE scalać segmentacji N6** — jej pole `podjednostki` to sama lista
  ścieżek bez tekstu (sprawdzone). Poziom podjednostek budować z **cięcia istniejących
  brzmień** po znacznikach (§, „N)", „a)"). 289 857 z 379 911 brzmień (76 %) ma znacznik.
- Skrypt: `baza/naprawy/13_podjednostki_z_brzmien.py`. Reguły: zero podmiany istniejących,
  precyzja ≥ 98 % przed wczytaniem, odsiew OCR i numeracji nieciągłej, numery DanacoLex dla
  podjednostek, hierarchia w `sciezka` ltree.
- Dziś w bazie `poziom` to tylko art/par — podjednostek jeszcze **nie ma**.

### #3 Orzeczenia po normie tezy (największy zakres)
- Wymaganie Operatora: na zapytanie o artykuł mają przyjść orzeczenia, których **norma tezy**
  (nie treść tezy) wskazuje ten artykuł. Drugi klucz: sama sygnatura (bez sądu w wektorze).
- Rozpoznanie i projekt: `kontrola/orzeczenia-po-normie/PROJEKT.md` + `ROZPOZNANIE.json`.
  Dane są: 158 634 tezy z normą, rozbiór rozwiązuje 90–99 %, 86 270 orzeczeń; z Portalem
  (legalBasis z XML, niewczytane) +25 856. Dziś orzeczenie trafia pod przepis tylko przez
  „przepis główny" (najczęstsze powołanie); dla 10 artykułów normę ma 13 861 orzeczeń, na
  stronach 1 jest ich 12.
- Agent buduje na **instancji próbnej :8714** (produkcji :8713 nie rusza). Etap 1 (rozbiór
  normy) już scommitowany (`c19e2f7`, Portal 80→90,8 %, gpu 90,2→93,5 %). Dalej: tabele
  `norma_tezy`, wynik przepisu w 3 warstwach, złożenie na :8714.
- **Decyzja Operatora dopięta**: tezy z `bramka='nie-przeszla'` (33 840, dla 17 032 orzeczeń)
  WCHODZĄ do warstwy 1 — „lepiej kiepska teza niż żadna" (`b62b709`).
- **Operator ZGODZIŁ SIĘ na przełączenie produkcji** po przejściu weryfikacji na :8714.

## DECYZJE OPERATORA — czekają na rozstrzygnięcie
1. **Postać wektora przepisu.** Test (`kontrola/wskaznik/ROZCZLONKOWANIE-*.json`,
   `TRZY-WEKTORY-*.json`): rozdzielenie na osobny wektor numeru, aktu i tytułu działa tak
   samo lub lepiej niż jedna długa etykieta (fraza @5: 72,5 % dla „tytuł+0,5 aktu" wobec
   69,8 %; tytuł dosłownie 94,7 % wobec 91,3 %). Limit 110 znaków szkodzi (ucina tytuł).
   **Do decyzji: którą postać przyjąć produkcyjnie** — wtedy przeliczyć 90 043 wektory
   i podmienić `lex_przepisy`. Kolekcje testowe `lex_przepisy_rozczl`/`lex_przepisy_trzy`
   wtedy skasować.
2. **Wektory jednostek bez osobnego tytułu.** Operator: „każdy ma tytuł, niektóre zaczynają
   się nagłówkowym zdaniem — pełna fraza zasadnicza to wektor". Do zrobienia: etykieta wektora
   z zasadniczej frazy początku brzmienia. Podniesie pokrycie wektorów z 22,3 %.

## Zasady Operatora o wektorach (zapisane w pamięci `wektory-krotkie-klucze-orzeczen`)
- Wektor krótki; nie pełne zdanie, nie fragment orzeczenia.
- Cudzysłów (fraza jako całość) NIE — test `CUDZYSLOW-*.json`: phraseto spycha frazę
  prawnika z 11 % na 1 %; wektor w cudzysłowie lekko gorszy.
- Orzeczenia po normie tezy; sygnatura jako drugi klucz, **bez nazwy sądu w wektorze**.
- Tytuł seryjny („Zmiana ustawy o…") to standard aktów bez własnego tytułu, nie wada.

## Otwarte, spoza tej sesji
- 3 776 orzeczeń (0,13 %) z sygnaturą-śmieciem ekstrakcji; 118 z `sygnatura_norm` opisującym
  inną sprawę; 2 184 sygnatury wspólne dla >10 orzeczeń — wada danych, nie wyszukiwarki.
- Rozjazd adresów trwałych jednostek (`STAN-BUDOWY.md`) — `baza/napraw_adresy_jednostek.py`.
- Wniosek do SOKiK (klauzule), regeneracja 446 autotez, **rotacja klucza RunPod** z czatu.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

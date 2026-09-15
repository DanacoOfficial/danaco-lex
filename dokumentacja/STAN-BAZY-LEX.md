---
name: STAN-BAZY-LEX
description: Metryka bazy Danaco LEX — akty, przepisy, dziedziny, orzeczenia wg sądów, linie, komentarze, technologia, wyszukiwanie
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: pomiar z żywej bazy 15.09.2026, godz. ~13:00 — liczby z PostgreSQL 18 i Qdrant, nie z dzienników
---

# Stan bazy LEX — 15.09.2026

Wszystkie liczby odczytane wprost z bazy w chwili sporządzenia, nie z dokumentacji.

## 1. Akty i przepisy

| Miara | Liczba | Uwaga |
|---|---:|---|
| Akty | **155 039** | DU 88 689 · MP 66 350 |
| w mocy | 77 269 | 49,8 % — po korekcie flagi, patrz p. 9 |
| z tekstem | **91 309** | 58,9 % |
| Jednostki redakcyjne | **404 571** | artykuły 213 334 · paragrafy 191 237 |
| Brzmienia (oś czasu) | **703 665** | średnio 1,74 brzmienia na jednostkę |

### Dlaczego nie ma tekstu (63 823 aktów)

| Powód | Akty |
|---|---:|
| tylko skan (brak warstwy tekstowej, OCR niewykonany) | 39 126 |
| brak w rejestrze ELI | 24 612 |
| OCR nieużyteczny | 85 |

### Rodzaje aktów (12 najliczniejszych)

Rozporządzenie 66 864 · Zarządzenie 18 845 · Postanowienie 17 162 · Uchwała 13 934 ·
**Ustawa 9 952** · Obwieszczenie 9 630 · Oświadczenie rządowe 6 534 · Komunikat 3 402 ·
Orzeczenie 1 865 · Umowa międzynarodowa 1 778 · Dekret 1 295 · Konwencja 656

### ⚠ Luka segmentacji — wynik policzony, nie wczytany

Pełna segmentacja **przebiegła** 15.09 o 03:48 (`zrodla/02-przepisy/przepisy-v2/pelny/`):
90 557 aktów, 604/604 części, 0 błędów odczytu, wynik **543 932 jednostki +
2 673 647 podjednostek**.

W bazie stoi **404 571** jednostek i **0** podjednostek — wynik segmentacji nie został
wczytany. Skutki widać w trzech miejscach: tor dosłowny nie rozpoznaje adresów poniżej
paragrafu (ustęp, punkt, litera), komentarze przypinają się do jednostki w 78,5 %,
a wektory pokrywają 22,3 % jednostek.

**Segmentacja nie jest jednak nadzbiorem bazy** — zestawienie po kluczu (ELI, numer):

| | Jednostki | Akty |
|---|---:|---:|
| w segmentacji | 543 932 | 51 126 |
| w bazie | 404 571 | 41 072 |
| **wspólne** | **171 790** | **13 152** |
| tylko w segmentacji | 372 142 | 37 974 |
| tylko w bazie | 233 171 | 27 920 |

Te dwa zbiory opisują w dużej mierze **inne akty**, nie te same akty dokładniej.
Wszystkie 233 171 jednostek „tylko w bazie" ma własne brzmienie (tekst), a 2 947 ma
powołania orzeczeń, 436 komentarze, 398 linie orzecznicze — **podmiana jest wykluczona**,
wczytanie musi być scaleniem z zachowaniem numerów DanacoLex.

Drugi warunek: kontrola dopasowania tekstu do wykazu daje zgodność **87,8 %**, a rozjazd
daty dotyka **6 032 aktów, czyli 64 011 jednostek** — tekst spod innej edycji aktu niż wpis
w wykazie. Odsiać albo wczytać z wadą; po cichu nie wpuszczać, bo psuje oś czasu brzmień.

Liczba **982 284**, która chodzi po wcześniejszych notatkach, to wiersze **starej** tabeli
`artykuly` — punkt odniesienia, nie cel segmentacji.

Pełna analiza: `dokumentacja/NAPRAWY-DANYCH-BACKLOG.md`, sekcja „#2 — analiza przed wczytaniem".

## 2. Dziedziny prawa (gałęzie)

Słownik 10 gałęzi zatwierdzony (decyzja 46). Przypisanie orzeczeń: **2 810 733 = 97,89 %**.

| Gałąź | Orzeczenia | Udział |
|---|---:|---:|
| administracyjne | 1 603 670 | 55,9 % |
| cywilne | 466 957 | 16,3 % |
| karne | 221 287 | 7,7 % |
| pracy i ubezpieczeń | 194 348 | 6,8 % |
| gospodarcze | 177 795 | 6,2 % |
| finansowe i podatkowe | 93 737 | 3,3 % |
| międzynarodowe i europejskie | 27 596 | 1,0 % |
| konstytucyjne | 12 623 | 0,4 % |
| rodzinne | 11 495 | 0,4 % |
| zawodowe i dyscyplinarne | 1 225 | 0,04 % |
| **bez gałęzi** | **60 571** | **2,11 %** |

Przewaga prawa administracyjnego jest odbiciem struktury źródeł, nie doboru: same WSA i NSA
to 1 775 748 orzeczeń, bo ich orzecznictwo jest publikowane w całości (CBOSA), podczas gdy
sądy powszechne publikują wybiórczo.

## 3. Orzeczenia — podział na sądy

Razem **2 871 304**.

| Sąd / organ | Orzeczenia | Udział |
|---|---:|---:|
| WSA — wojewódzkie sądy administracyjne | 1 468 131 | 51,1 % |
| sądy powszechne (bez rozbioru instancji) | 453 738 | 15,8 % |
| NSA — Naczelny Sąd Administracyjny | 307 617 | 10,7 % |
| SN — Sąd Najwyższy | 204 213 | 7,1 % |
| SO — sądy okręgowe | 160 855 | 5,6 % |
| SA — sądy apelacyjne | 94 238 | 3,3 % |
| inny organ | 58 115 | 2,0 % |
| KIO — Krajowa Izba Odwoławcza | 47 713 | 1,7 % |
| SR — sądy rejonowe | 37 105 | 1,3 % |
| TSUE | 18 019 | 0,6 % |
| TK — Trybunał Konstytucyjny | 11 984 | 0,4 % |
| ETPCz | 9 576 | 0,3 % |

Pozycja „sądy powszechne" (453 738) to orzeczenia, przy których rozbiór sygnatury nie
rozstrzygnął instancji — nie osobny rodzaj sądu. Po ich rozdzieleniu SR/SO/SA urosną.

### Powiązania orzeczeń

| Miara | Liczba |
|---|---:|
| Powołania przepisów w orzeczeniach | **12 661 002** |
| Cytowania orzeczenie → orzeczenie | **4 266 733** |
| Orzeczenia z ustalonym przepisem głównym | 1 942 731 (67,7 %) |

## 4. Tezy

| Pochodzenie | Tezy |
|---|---:|
| baza zastana | 752 129 |
| autotezy AI z bazy zastanej | 89 360 |
| portal orzeczeń | 43 887 |
| autotezy z GPU (wrzesień 2026) | 23 088 |
| **razem** | **908 464** |

Bramka cytatu: nie dotyczy 796 016 · przeszła 78 608 · **nie przeszła 33 840** (zachowane
z flagą, zgodnie z regułą „nie odrzucamy tez"). Duplikaty oznaczone: 1 166.
Autotezy jako osobny byt: 46 967, z czego **446 wstrzymanych** bez numeru (błąd gałęzi,
regeneracja wstrzymana decyzją 33). W indeksie DanacoLex: 46 521.
Kolejka tez do dociągnięcia: 199 014.

## 5. Linie orzecznicze

Razem **553 466**.

| Rodzaj | Liczba | Ugruntowane |
|---|---:|---:|
| budowane z cytowań (decyzja 44–45) | 552 351 | **40 096** |
| źródłowe (z bazy zastanej) | 1 115 | 0 |

Wiązania orzeczeń z linią: **4 842 045**. Próg „ugruntowana" = 6–10 wiązań i więcej.

| Liczba orzeczeń w linii | Linie |
|---|---:|
| 1 | 28 |
| 2–5 | 434 505 |
| 6–10 | 52 920 |
| 11–50 | 51 574 |
| 51 i więcej | 14 439 |

Dziedziny linii: administracyjne 335 393 · cywilne 60 030 · finansowe-podatkowe 41 206 ·
gospodarcze 38 583 · karne 27 973 · pracy-ubezpieczeń 24 391 · konstytucyjne 3 316 ·
rodzinne 1 139 · międzynarodowe 801 · zawodowe 698 · bez dziedziny 19 878.

## 6. Komentarze

**8 049** komentarzy z **106 publikacji**, łącznie **54,2 mln znaków**.
Przypiętych do konkretnej jednostki redakcyjnej: **7 904 (98,2 %)** — było 6 320 (78,5 %),
naprawione 15.09, patrz p. 10.

Najlepiej obsłużone akty: KC 2 259 · KPC 1 416 · KK 913 · Ordynacja podatkowa 702 ·
KKW 690 · ustawa o s.u.s. 423 · KPK 414 · Prawo o prokuraturze 390 ·
warunki techniczne 342 · KPA 226.

Skład: 3 378 z bazy zastanej + 4 671 z 12 zakupionych ksiąg (w polu `tezy` dodatkowo
23 881 tez wydawniczych).

## 7. Technologia

### Baza relacyjna
**PostgreSQL 18** natywnie, `/danaco/bazy-danych/postgresql-18/lex`, rozmiar **19 GB**.

| Schemat | Tabele | Rozmiar |
|---|---:|---:|
| `orzecznictwo` | 3 | 7 043 MB |
| `akty` | 5 | 4 770 MB |
| `wspolne` | 15 | 3 602 MB |
| `pismiennictwo` | 6 | 3 288 MB |
| `orzecznictwo_budowa` | 3 | 1 167 MB |

Integralność: więzów niezwalidowanych **0**, osieroceń **0** (tezy, autotezy, powołania,
cytowania, komentarze), 37 kluczy obcych.

### Tożsamość rekordu
Numer **DanacoLex** (`wspolne.indeks`) — **4 947 414** adresów trwałych:
orzeczenia 2 871 304 · tezy 908 464 · linie 553 466 · jednostki 404 571 · akty 155 039 ·
autotezy 46 521 · komentarze 8 049. Adres trwały, nie `id` bazy — przeżywa przeładowanie.

### Wektory
**Qdrant**, model **BAAI/bge-m3**, 1024 wymiary, metryka Cosine, okno 128 tokenów.

| Kolekcja | Punkty | Pokrycie |
|---|---:|---|
| `lex_akty` | **155 039** | 100 % aktów |
| `lex_przepisy` | **90 043** | 22,3 % jednostek |

Pokrycie przepisów jest niepełne z tego samego powodu co luka segmentacji — wektoryzowane
są jednostki z etykietą v2, a te powstają tylko dla załadowanych poziomów.

## 8. Sposób wyszukiwania

Trzy tory, wynik składany metodą **RRF** (Reciprocal Rank Fusion):

1. **Tor dosłowny** — rozbiór zapytania na skrót aktu + numer jednostki (`art. 415 kc`),
   trafienie wprost w `akty.jednostka` po kluczu kanonicznym. Warstwa poprawek skrótów
   (55 pozycji) rozstrzyga imienniki — bez niej `KKW` trafiał w kodeks z 1969 r.,
   uchylony w 1998. Rozpoznanie skrótów: **964/964**.
2. **Tor pełnotekstowy** — PostgreSQL, indeks częściowy, ranking dwuetapowy;
   obejmuje brzmienia przepisów, tezy i treść orzeczeń.
3. **Tor wektorowy** — Qdrant, bge-m3; zapytanie kodowane w locie.

Po złożeniu doliczana jest **kolejka w akcie** (pozycja jednostki w danym akcie) oraz
linie orzecznicze do 10 pozycji z jawnym `linii_razem`, żeby ucięcie nie było ciche.

### Czasy — pomiar kontrolny rozdz. 13

| Rodzaj | Budżet planu | Mediana | Dotrzymany |
|---|---|---:|---|
| adresowane, bez złożenia | 10 ms | **0,4 ms** | tak |
| opisowe, bez złożenia | 90–120 ms | **103,4 ms** | tak |
| złożenie RAG na jednostkę | rząd 20 ms | **2,1 ms** | tak |

### Czasy — ruch rzeczywisty (15 907 zapytań, dziennik z 15.09)

| Rodzaj | n | Mediana | p95 | W budżecie |
|---|---:|---:|---:|---:|
| po sygnaturze | 9 364 | 0,2 ms | 2,0 ms | 98,7 % |
| po przepisie | 4 533 | 0,3 ms | 51,3 ms | 76,2 % |
| **opisowe** | 1 957 | **265,8 ms** | 1 971,7 ms | **25,1 %** |
| po akcie | 34 | 621,2 ms | 2 500 ms | 0 % |

**Rozjazd był rzeczywisty.** Pomiar kontrolny rozdz. 13 wykonano przy składzie danych
`postgresql` — czyli **bez toru wektorowego**. W ruchu rzeczywistym tor wektorowy jest
włączony i to on zjadał czas: 420–910 ms na zapytanie, z czego Qdrant tylko 6–10 ms.

### Przyczyna i naprawa (15.09, godz. 13)

Zanurzenie jednego krótkiego zdania modelem BGE-M3 rozpraszało się na wszystkie
**12 wątków** obciążonej maszyny — synchronizacja kosztowała więcej niż sam rachunek:

| Wątki PyTorch | Czas zanurzenia |
|---:|---:|
| 12 (domyślne) | 1 218–1 451 ms |
| 8 | 119 ms |
| **4** | **112 ms** |
| 2 | 199 ms |
| 1 | 252 ms |

Naniesione w `uslugi/zapytania/tory.py`: ograniczenie do 4 wątków, `torch.inference_mode()`
oraz bufor LRU 512 ostatnich zanurzeń (agent pyta seriami o to samo zagadnienie).

| Stan | Mediana opisowego | Tor wektorowy |
|---|---:|---:|
| przed | 700–1 000 ms | 420–910 ms |
| **po** | **143–161 ms** | **6 ms** |
| po, z trafieniem w bufor | **51 ms** | 0 ms |

Ogon toru pełnotekstowego zdjęty drugą poprawką. Kandydatów dobierał OR par słów, co przy
zapytaniu z samych częstych słów zarzucało sieć na tysiące brzmień — a koszt siedzi
w odczycie sterty i rozpakowaniu tylu wektorów `tsv`, nie w indeksie:

| „wypowiedzenie umowy o pracę bez wypowiedzenia" | Brzmień do rankingu | Czas |
|---|---:|---:|
| pary przez LUB (dotąd) | 6 640 | 137 ms |
| wszystkie słowa przez I | 466 | **16 ms** |

Tor idzie więc najpierw ścieżką ścisłą i dobiera parami tylko wtedy, gdy nie starczyło
wyników. Jakości to nie psuje — zapytanie i tak dawało dopasowaniu pełnemu premię ×4.

**Wynik po obu poprawkach** (`razem` mierzone w usłudze, n = 31):

| Składowa | Mediana | p90 |
|---|---:|---:|
| **całość** | **98,4 ms** | 164,4 ms |
| złożenie | 21,1 ms | 27,4 ms |
| tor pełnotekstowy | 9,9 ms | 24,0 ms |
| tor wektorowy | 7,4 ms | 121,2 ms |
| RRF | 0,2 ms | 0,2 ms |

**Budżet 90–120 ms dotrzymany.** Wskaźnik trafień na zestawie C (300 zapytań, tytuły
jednostek) po zmianie: trafienie@1 **0,743** (było 0,740), @5 **0,933** (0,930),
@10 **0,967** (0,960) — jakość nieznacznie w górę, regresji nie ma.

**Zastrzeżenie do pomiarów czasu:** maszyna nie jest pusta — obok liczy
`katalogowanie/kolekcja_rozczlonkowana.py` na 14 rdzeniach (obciążenie 17,5).
Porównania *między* biegami z różnych godzin są przez to niepewne; wiarygodne są
porównania w obrębie jednego biegu, i to one dały liczby wyżej. Ta sama rywalizacja
o rdzenie jest zresztą przyczyną pierwszej usterki — przy pustej maszynie 12 wątków
nie kosztowałoby 1,2 s.

Usługa zapytań **działa** na :8713 (plik PID był nieaktualny — pierwsza wersja tego raportu
błędnie podawała, że usługa stoi).

## 9. Audyt flagi `w_mocy` (pkt 3 zgłoszenia Operatora)

Zgłoszenie potwierdzone: **DU/1989/21 — Prawo bankowe z 1989 r.** miało `w_mocy = true`,
choć jest `uchylony` z datą **1998-01-01**. Przegląd całego zbioru dał 30 aktów sprzecznych.
Uwaga metodyczna: pierwsze przybliżenie dawało 102 akty, ale 72 z nich to akty z datą
uchylenia w **przyszłości** — te są oznaczone poprawnie i nie są wadą.

### Naprawione automatycznie — 21 aktów
Reguła bez wątpliwości: `w_mocy = true` przy dacie uchylenia w przeszłości → `w_mocy = false`,
wada `w-mocy-sprzeczne-z-data-uchylenia` dopisana, stan sprzed zmiany w
`wspolne.audyt_w_mocy_20260915`.

Zbiór jest jednorodny: **17 rozporządzeń o utworzeniu parków narodowych** (1947–1990,
uchylone 1994–1997 przy scaleniu w ustawie o ochronie przyrody) oraz
**Prawo bankowe 1989** (7 powołań), **ustawa o kulturze fizycznej 1996** (4 powołania),
**ustawa o restrukturyzacji banków spółdzielczych 1994**.

### Pozostawione do oceny prawnika — 9 aktów
Oznaczone wadą `w-mocy-do-oceny-prawnej`, flaga **nietknięta** — to nie są usterki danych,
tylko sporny stan prawny, którego nie wolno rozstrzygać skryptem:

- **MP/2015/1038–1042** — pięć uchwał Sejmu z 8.10.2015 o wyborze sędziów TK,
  w rejestrze ze statusem „brak mocy prawnej".
- **DU/2018/1077–1079** — trzy wyroki TK z 2016 r. ogłoszone w 2018 r. z adnotacją
  „wydane z naruszeniem prawa".
- **DU/1991/446** — status „wygaśnięcie aktu" bez daty.

W drugą stronę (`w_mocy = false` przy statusie „obowiązujący") sprzeczności **nie ma** — 0.

Lista: `bazy/robocze/audyt-w-mocy/wady-w-mocy.txt`.

## 10. Imienniki skrótów w bazie — naprawione 15.09

Warstwa poprawek skrótów v3 (55 pozycji) była wpięta w usługę zapytań i w ładunki Qdranta,
ale **nie w tabele bazy**. Skutek: usługa rozstrzygała skróty poprawnie, a baza — nie.

### Co było źle

**Wszystkie 55** wierszy `akty.akt_oznaczenie` dla tych skrótów wskazywały akt
**nieobowiązujący** — poprzednika o tym samym tytule:

| Skrót | Baza wskazywała | Powinno być |
|---|---|---|
| `KKW` | DU/1969/98 — k.k.w. z 1969, uchylony 1998 | DU/1997/557 |
| `PrTel` | DU/2001/1321 — ustawa **zmieniająca** | DU/2004/1800 |
| `RegSN` | DU/1932/911 | DU/2022/1489 |
| `ORDYNACJA-PODATKOWA` | DU/1934/346 | DU/1997/926 |
| `PRAWO-BANKOWE` | DU/1975/108 | DU/1997/939 |
| …i 50 dalszych | zawsze akt bez mocy | akt w mocy |

Najdotkliwszy skutek: **688 komentarzy wisiało pod artykułami k.k.w. z 1969 r.** —
prawnik szukający komentarza do art. 1 KKW dostawał kodeks uchylony 28 lat temu.

### Co zrobione

1. **688 komentarzy przepiętych** na k.k.w. z 1997 r. (wszystkie 688 miały odpowiednik
   o tym samym numerze), z wadą `przepiete-z-imiennika-KKW-1969`.
2. **55 wierszy `akt_oznaczenie`** przestawionych na akty wskazane przez v3; 0 pozostało
   niezgodnych, 0 stało się dwuznacznych.
3. **3 wskaźniki `akty.akt.skrot`** zdjęte z aktów-imienników i nadane właściwym
   (`KKW`, `PrTel`, `RegSN`).
4. **7 brakujących skrótów dopisanych** do `akt_oznaczenie`: `OrdPod`, `WarTechR`
   (były w `akt_oznaczenie.tsv`, nie weszły do tabeli), `UoSUS`, `UPOL` (ze słownika
   usługi) oraz `UDorE`, `UoOS`, `USkPrzewl` rozpoznane z tytułów komentarzy —
   `UoOS` to **ochrona sygnalistów**, nie ochrona środowiska.
5. **1 584 komentarze dopięte** do jednostek, w tym 457 przez uzgodnienie zapisu indeksu
   górnego (komentarze piszą `449_1`, baza trzyma `449^1`).

Stan sprzed każdej zmiany: `wspolne.audyt_skroty_20260915`.

| | Przed | Po |
|---|---:|---:|
| komentarze przypięte do jednostki | 6 320 (78,5 %) | **7 904 (98,2 %)** |
| kolejka `komentarz-bez-przepisu` | 1 729 | **145** |

Reszta kolejki to twarde dno: 62 pozycje nieartykułowe (wstęp, wykaz skrótów — poprawnie
bez przypięcia) i 83 artykuły, których w bazie zwyczajnie nie ma (`1153¹⁶`, `183¹²`,
`795¹⁰` k.p.c.) — to znów luka segmentacji z p. 1.

Poprawiony też **mylący komunikat kolejki**: obwiniał skrót zawsze, gdy `kodeks` było
niepuste, choć 540 z 1 667 pozycji miało skrót rozwiązywalny i brakowało im wyłącznie
jednostki. Teraz powód nazywa rzecz po imieniu (`pismiennictwo_09_wczytaj.py`).

Danaco Core CRS v1.1.0 / © Danaco Holding Group

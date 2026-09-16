---
name: PRAWO-MIEJSCOWE
description: Pozyskanie prawa miejscowego z wojewódzkich dzienników urzędowych — zasięg, punkty dostępowe, równoległość, pułapki
product: Danaco LEX
version: 1.0.0
date: 16.09.2026
mark: opracowanie wykonawcze
---

# Prawo miejscowe — pozyskanie z dzienników wojewódzkich

Prawo miejscowe jest największą częścią zbioru źródeł Danaco LEX: 1,6 miliona aktów wobec
164 tysięcy aktów centralnych. Ten dokument opisuje, skąd się je bierze, ile się da wziąć
i co wygląda na brak, choć nim nie jest.

## Zasięg

Tekst każdego aktu leży w składzie jednolitym:
`zrodla/00-tekst-jednolity/DzUrzWoj/<województwo>/<rok>/DzUrzWoj-<województwo>_<rok>_<pozycja>.txt`.
Pozycja z numerem zeszytu zapisuje się jako `<zeszyt>-<pozycja>`.

| Województwo | Roczniki w składzie | Aktów |
|---|---|---|
| dolnośląskie | 2009–2026 | 107 884 |
| kujawsko-pomorskie | 2009–2026 | 100 017 |
| łódzkie | 2009–2026 | 122 021 |
| lubelskie | 2010–2026 | 98 378 |
| lubuskie | 2009–2026 | 51 658 |
| małopolskie | 1999–2026 | 193 223 |
| mazowieckie | 2017–2026 | 17 353 |
| opolskie | 2001–2026 | 76 723 |
| podkarpackie | 2005–2026 | 96 211 |
| podlaskie | 2009–2026 | 90 259 |
| pomorskie | 2001–2026 | 97 078 |
| śląskie | 2005–2026 | 152 614 |
| świętokrzyskie | 2009–2026 | 79 856 |
| warmińsko-mazurskie | 2010–2026 | 84 241 |
| wielkopolskie | 2010–2026 | 150 377 |
| zachodniopomorskie | 2009–2026 | 93 249 |

**Głębokość zasięgu wyznacza wydawca, nie my.** Serwis oddaje tylko te roczniki, które sam
wystawia: małopolskie sięga 1999, opolskie i pomorskie 2001, śląskie i podkarpackie 2005,
pozostałe 2009–2010. Wykaz roczników zwraca `api/eli/acts` w polu `years` — nie zgaduj,
odpytaj. Żądanie o rocznik spoza zasięgu kończy się błędem, nie pustym wykazem.

Mazowieckie odstaje, bo `edziennik.mazowieckie.pl` odrzuca ruch maszynowy (Akamai, HTTP 403
po IPv6, brak połączenia po IPv4) ze wszystkich czterech adresów wyjściowych. Prowadzi je
osobne postępowanie; szczegóły w `KANALY-POZYSKANIA.md`.

## Punkty dostępowe platformy Legislator

Czternaście z szesnastu dzienników stoi na tej samej platformie i wystawia trzy drogi.

| Droga | Adres | Do czego | Kiedy zawodzi |
|---|---|---|---|
| wykaz roczny | `api/eli/acts/{KOD}/{rok}` | spis pozycji rocznika wraz z `totalCount` | Poznań odpowiada wolno — przy limicie 90 s zwraca `TimeoutError`, co wygląda jak komplet; potrzebuje 300 s i ponowień |
| treść, droga podstawowa | `api/eli/acts/{KOD}/{rok}/{poz}/text.pdf` | PDF aktu | pozycje wycofane zwracają 404 |
| treść, droga zapasowa | `GetActPdf.ashx?year=&book=&position=` | PDF aktu | używana, gdy droga podstawowa nie oddaje `%PDF` |
| wykaz miesięczny | `api/positions?year=&month=&isList=true` | metryka miesiąca jednym żądaniem | nie oddaje treści aktu |

**`text.html` nie jest źródłem treści.** Wygląda kusząco — 3 kB zamiast 300 kB — ale niesie samą
osnowę aktu. Pomiar: śląskie 2012 poz. 50 daje z HTML 1 384 znaki wobec 5 875 znaków z PDF-a;
dla uchwał budżetowych i planów zagospodarowania cała treść normatywna siedzi w załącznikach,
których HTML nie oddaje. Treść bierzemy wyłącznie z PDF-a przez `pdftotext`.

## Droga tekstowa zamiast składowania PDF-ów

`pozyskiwanie/akty-lokalne/pobierz_tekst_vps.py` pobiera PDF do bufora, przepuszcza przez
`pdftotext -layout` i zapisuje sam tekst. Zużycie miejsca spada z około 1,8 MB na akt do
około 25 kB — czterdziestokrotnie. Przy 1,2 miliona aktów to różnica między 2,1 TB a 30 GB,
czyli między „nie zmieści się na dysku" a „nie ma tematu".

Wywołanie: `pobierz_tekst_vps.py <województwo> <roczniki> <wątki>`, gdzie roczniki to lista
po przecinku albo pusty ciąg (wszystkie z zasięgu serwisu). Bieg jest wznawialny: pozycja
z gotowym plikiem w składzie albo wpisem w `_puste.txt` jest pomijana.

## Równoległość — sufit ustala serwis, nie maszyna

Każdy dziennik ma własny serwer i własny sufit. Przy 24 rdzeniach i wolnej maszynie
ograniczeniem jest zawsze strona wydawcy. Pomiary z 16.09.2026, po 40–72 pozycje na stopień:

| Dziennik | 12 wątków | 24 | 32 | 48 | 64 | 96 |
|---|---|---|---|---|---|---|
| małopolskie | 362/min | 194 | 389 | 498 | **721** | — |
| śląskie | 499/min | — | **545** | — | — | — |
| wielkopolskie | 278/min | — | **343** | — | — | — |
| lubelskie | — | 371/min | — | **474** | — | 57 |
| warmińsko-mazurskie | — | 145/min | — | **579** | — | 287 |

Wnioski do stosowania: małopolskie znosi 64 wątki, lubelskie i warmińsko-mazurskie 48,
śląskie i wielkopolskie wypłaszczają się przy 32 i dokładanie im wątków nic nie daje.
**Przy 96 wątkach tempo spada** — to już nie sufit, tylko dławienie.

Żaden serwis nie zwrócił 429 ani 503 przy żadnym ustawieniu. Jedyne odmowy, jakie widać,
to 404 na pozycjach wycofanych.

Cztery adresy wyjściowe (serwer główny i trzy VPS-y) sumują limity: ten sam dziennik
odpowiada każdemu adresowi osobno. Ale **jeden rocznik prowadź z jednego adresu** — dwa
biegi na ten sam rocznik z dwóch adresów dławią serwis zamiast przyspieszać (lubelskie:
303/min z jednego adresu, 60/min z dwóch).

## Co wygląda na brak, a brakiem nie jest

Pomiar kompletności polega na porównaniu `totalCount` z wykazu rocznego z liczbą plików
w składzie. Dwie kategorie zawyżają wynik i nigdy nie zejdą do zera.

**Skany bez warstwy tekstowej.** Starsze roczniki bywają skanami: PDF waży 200 kB,
a `pdftotext` zwraca zero znaków. Takich pozycji jest około 2 300 w 41 rocznikach;
największe skupiska to małopolskie 1999 (1 344 na 1 344 — cały rocznik), zachodniopomorskie
2009 (553 z 2 648), małopolskie 2001 (148) i 2000 (122), łódzkie 2009 (91), opolskie 2009 (82).
Bieg zapisuje je do `zrodla/01-akty-prawne/lokalne/<województwo>/<rok>/_puste.txt` i pomija
przy wznowieniu. To materiał dla OCR, nie dla pobierania.

**Pozycje wykazane, lecz nieoddawane.** Wykaz roczny deklaruje pozycje, których serwis nie
wydaje żadną z dwóch dróg — obie zwracają 404. Około 380 sztuk, najwięcej w pomorskim 2011
(170 na 4 297 wykazanych, m.in. pozycje 2477 i 2478), dalej lubelskie 2023 (25) i 2014 (10).

Rocznik uznaje się za pełny, gdy różnica między deklaracją a składem sprowadza się do tych
dwóch kategorii.

## Pułapki, które kosztowały godziny

**Bieg na VPS-ie sprawdza obecność aktu we własnej poczekalni, nie w składzie głównym.**
`DANACO_SKLAD` wskazuje na VPS-ie katalog roboczy, więc sprawdzenie „czy już mam" widzi
wyłącznie własny dorobek. Bieg pobiera po raz drugi to, co dawno leży w składzie, a przyjmowanie
odrzuca wynik jako duplikat: praca idzie, postęp stoi, procesy żyją i nie zgłaszają błędów.
Objaw mylił trzykrotnie, zanim przyczyna wyszła na jaw. Rozpoznanie: celowany
`rsync --ignore-existing` z poczekalni przenosi zero plików, choć poczekalnia ma ich tysiące.
Rozwiązanie: przed biegiem na VPS-ie zbuduj wykaz `wykaz_posiadanych.py <województwa>`,
prześlij go i wskaż zmienną `DANACO_POSIADANE`. Przy wolnej maszynie głównej prościej
prowadzić takie roczniki u siebie, gdzie sprawdzenie widzi prawdziwy skład.

**Stakowanie procesów na ten sam rocznik.** Pętla domykająca dokładała proces przy każdym
obrocie, nie sprawdzając, czy poprzedni jeszcze pracuje. Lubelskie doszło do trzech procesów
na każdy z siedmiu roczników — 21 procesów po 16 wątków, ponad 300 połączeń na jeden serwis.
Im więcej mocy dokładaliśmy, tym wolniej serwis odpowiadał; pomiar kontrolny nie kończył się
w 120 s. Po zdjęciu duplikatów ten sam pomiar: 24 pozycje w 4,8 s. `bieg_rocznikami.sh`
sprawdza teraz `pgrep` przed uruchomieniem i pomija rocznik, który już ma swój bieg.

**Roczniki przechodzone szeregowo.** Jeden proces na województwo przechodzi roczniki po kolei,
a rocznik to kilka minut. Przy dwunastu brakujących rocznikach województwo kończy godzinę po
reszcie — niezależnie od liczby wątków, bo wątki działają wewnątrz rocznika, nie między nimi.
Objaw wygląda jak zator, choć proces pracuje bez przerwy. Reguła: **jeden proces na rocznik,
nie na województwo**. Po zmianie wszystkie brakujące roczniki napełniają się równolegle.

**Mapa braków starzeje się w trakcie biegu.** Wykaz braków ma dwie strony: deklarację serwisu
(448 żądań, wolno) i stan składu (odczyt katalogów, sekundy). Strona składu dezaktualizuje się
z każdą minutą pobierania — wykaz sprzed godziny kazał mielić szesnaście roczników, które już
były kompletne. Deklaracje można trzymać, ale stronę składu **przeliczaj przed każdym biegiem**
(`przelicz_braki.py`).

## Narzędzia

| Plik | Do czego |
|---|---|
| `pobierz_tekst_vps.py` | pobranie rocznika prosto do tekstu, bez trzymania PDF-ów |
| `wykaz_brakow.py` | wykaz braków: deklaracja serwisu wobec składu, rocznik po roczniku |
| `przelicz_braki.py` | przeliczenie samej strony składu z gotowych deklaracji |
| `bieg_rocznikami.sh` | jeden proces na każdy rocznik z brakiem, z ochroną przed dublowaniem |
| `bieg_wedlug_brakow.sh` | biegi wedle wykazu braków, wątki wedle zmierzonego sufitu |
| `dociagnij_braki.sh` | pętla domykająca: przelicza wykaz i dorzuca biegi do skutku |
| `czekaj_na_szczecin.sh` | oczekiwanie na powrót niedostępnego serwisu i wznowienie |
| `wykaz_posiadanych.py` | wykaz kluczy ze składu dla biegu na VPS-ie |
| `przyjmij_z_vps.sh` | przerzut tekstu z VPS-ów do składu głównego |

Danaco Core CRS v1.1.0 / © Danaco Holding Group

## Stan prawny aktu miejscowego — słownik i sposób ustalania

Stan: 16.09.2026. Biegi `stan-miejscowy-20260916`, `-v2-`, `-v3-`.
Skrypty: `baza/naprawy/37` … `41`.

### Wartości `akt_miejscowy.stan_prawny`

| Wartość | Znaczenie | `stan_pewnosc` |
|---|---|---|
| `uchylony` | akt utracił moc | `fakt` albo `wnioskowanie` |
| `zmieniony` | stwierdzono nieważność albo uchylono **część** aktu | `fakt` |
| `nie-podlega` | akt z natury jednorazowy — wykonuje się i wygasa, nikt go nie uchyla (budżet, absolutorium, nadanie nazwy, rozstrzygnięcie nadzoru, wyrok, sprawozdanie) | `natura-aktu` |
| `wchloniety` | akt zmieniający — po wejściu w życie nie ma bytu samodzielnego, jego treść żyje w akcie macierzystym | `natura-aktu` |
| `nieustalony` | nie wiemy — i to jest uczciwa odpowiedź, nie luka do zasypania domysłem | `null` |

`nieustalony` nie może znaczyć naraz „obowiązuje", „wygasł", „nie podlega" i „nie
wiemy". Kolumny `stan_zrodlo` i `stan_pewnosc` mówią, skąd wartość pochodzi;
`stan_data` — od kiedy.

### Dwa sposoby pracy sprawdzone w tym biegu — stosuj je, nie wymyślaj od nowa

**1. Data cyfrowa liczy się wyłącznie po zwrocie „z dnia".**
W klauzulach derogacyjnych data bywa zapisana `31.05.2017`, `31-05-2017`,
`2017-05-31`, `31/05/2017`, `31.05.17` oraz miesiącem rzymskim `31 V 2017`.
Bez zastrzeżenia „z dnia" wzorzec bierze numer uchwały (`XX/5/2017`) za datę.
Zastrzeżenie kosztuje ok. 7 % trafień i kupuje pewność — wymiana we właściwą
stronę. Wzorce: `baza/naprawy/39_stan_prawny_miejscowy_odczyt_v2.py`.

**2. Wielkie akty czytaj oknami z początku i końca, nigdy w całości.**
Uchwały budżetowe z załącznikami sięgają setek megabajtów: w
`prawo_miejscowe_budowa.tekst_aktu` stoi **1 551 aktów powyżej 2 MB, łącznie
20 GB, największy 288 MB**. Wzięte w całości zabierają kilkanaście GB na proces
i wywracają bieg. Sposób: powyżej progu 2 MB pobieraj `substring(tekst from 1 for
400000) || ' ' || right(tekst, 400000)` — klauzula derogacyjna stoi w części
normatywnej na początku albo w zakończeniu, nigdy w środku załącznika
tabelarycznego. Przy dwóch procesach szczyt pamięci wyniósł 5,1 GB, poza
największymi aktami ok. 0,9 GB. Żadnego aktu nie trzeba pomijać.

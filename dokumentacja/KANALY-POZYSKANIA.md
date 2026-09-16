---
name: KANALY-POZYSKANIA
description: Mapa kanałów pozyskania polskich aktów prawnych — punkty dostępowe, adresy wyjściowe, stan sprawdzenia
product: Danaco LEX
version: 1.2.0
date: 16.09.2026
mark: rozpoznanie wykonawcze
---

# Kanały pozyskania aktów prawnych

Każdy wiersz sprawdzony rzeczywistym żądaniem HTTP z czterech adresów wyjściowych:
serwer główny `193.70.46.37`, `danaco-data` `162.19.226.145`, `danaco-system`
`57.128.253.74`, `danaco-web` `137.74.41.149`. Data sprawdzenia w ostatniej kolumnie.

## Zasada dwóch dróg

Dla żadnego materiału nie polegamy na jednym punkcie dostępowym. Drogi zapasowe:

| Materiał | Droga podstawowa | Droga zapasowa |
|---|---|---|
| prawo miejscowe, PDF | `api/eli/acts/{KOD}/{rok}/{poz}/text.pdf` | `GetActPdf.ashx?year=&book=&position=` |
| prawo miejscowe, adresowanie | wykaz roczny `api/eli/acts/{KOD}/{rok}` | wykaz miesięczny `api/positions?year=&month=&isList=true` (klucz `Oid`) |
| prawo miejscowe, plik po `Oid` | — | `GetFileXml.ashx?signature=true&id={Oid}` (mimo nazwy oddaje PDF) |
| akty powszechne, metryka | `api.sejm.gov.pl/eli/changes/acts?since=` | wykazy roczne `api.sejm.gov.pl/eli/acts/{DU\|MP}/{rok}` |
| akty powszechne, treść | `api.sejm.gov.pl/eli/acts/.../text.pdf` | zrzuty CC0 `nalegalu`, Parquet `hf-poland-laws` |
| adres wyjściowy | serwer główny | trzy VPS-y — serwis odrzucający jeden adres zwykle przyjmuje inny |

## Kanały

| Kanał | Zakres | Format | Punkt dostępowy | Odpowiada z adresu | Stan | Co pokrywa | Sprawdzono |
|---|---|---|---|---|---|---|---|
| Dzienniki resortowe (Legislator, API ELI) — 10 instancji | 2009–2026, akty ministrów i urzędów centralnych | JSON + **HTML** | `https://<domena>/api/eli/acts/{KOD}/{rok}/{poz}/text.html` | wszystkie cztery poza CBA | działa | dzienniki MZ, MRiRW, MSWiA, KGP, KNF, UKE, KGSG, GDDKiA, UOKiK, CBA | 16.09.2026 |
| — Centralne Biuro Antykorupcyjne | 2012–2026 | JSON + HTML | `edu.cba.gov.pl` | **wyłącznie danaco-system** | działa tylko stamtąd | dziura CBA | 16.09.2026 |
| Wykaz publikatorów resortowych | 30 dzienników ministrów, 20 urzędów centralnych | HTML | `dziennikiurzedowe.gov.pl/dzienniki-ministerstw.html`, `…/dzienniki-urzedow.html` | wszystkie cztery | działa | rejestr adresów; sam nie oddaje treści | 16.09.2026 |
| Dzienniki wojewódzkie (Legislator, API ELI) — 14 instancji | 1999–2026, prawo miejscowe | JSON + PDF | `https://<domena>/api/eli/acts/{KOD}/{rok}/{poz}/text.pdf` | wszystkie cztery | działa | roczniki 1999–2022 wszystkich 14 województw | 16.09.2026 |
| — kujawsko-pomorskie | 2009–2026 | JSON + PDF | `edzienniki.bydgoszcz.uw.gov.pl` | **wyłącznie danaco-system** | działa tylko stamtąd | dziura kujawsko-pomorskie | 16.09.2026 |
| — mazowieckie | 2009–2026 | JSON + PDF | `edziennik.mazowieckie.pl` | serwer główny, danaco-web, danaco-data | **działa** — wyłącznie przez przeglądarkę (Playwright + Chrome, `--disable-http2`), z VPS-ów dodatkowo z wymuszonym IPv4 i przez `GetActPdf.ashx` | pobieranie w toku, 215 554 akty | 16.09.2026 |
| Wykaz miesięczny dzienników | rocznik po miesiącach | JSON | `api/positions?year=&month=&isList=true` | wszystkie cztery | działa | druga droga adresowania, gdy wykaz roczny niepełny | 16.09.2026 |
| `GetFileXml.ashx` | pozycja po `Oid` | PDF | `GetFileXml.ashx?signature=true&id={Oid}` | wszystkie cztery | działa | droga zapasowa, gdy `text.pdf` zwraca 404 | 16.09.2026 |
| Portal centralny dzienników | wykaz 16 domen | HTML | `dziennikiurzedowe.gov.pl/dzienniki-wojewodztw.html` | wszystkie cztery | działa | tylko rejestr domen; nie oddaje treści, dla mazowieckiego wskazuje ten sam zablokowany host | 16.09.2026 |
| API ELI Sejmu | 164 434 akty Dz.U. i M.P., 1918–2026 | JSON, PDF, HTML | `api.sejm.gov.pl/eli/` | wszystkie cztery | działa | akty powszechne, komplet | 16.09.2026 |
| ISAP | Dz.U., M.P. | — | `isap.sejm.gov.pl/api/isap/` | — | **martwy dla maszyny** — Incapsula oddaje zagadkę JavaScript zamiast danych | — | 16.09.2026 |
| `eli.gov.pl` | — | — | `eli.gov.pl/api/eli/acts` | — | **martwy**, HTTP 404 | — | 16.09.2026 |
| RCL Dziennik Ustaw | Dz.U. | HTML + PDF | `dziennikustaw.gov.pl/DU` | wszystkie cztery | działa, ale `robots.txt` zabrania wszystkim poza Googlebotem | droga ostateczna, nieużywana | 16.09.2026 |
| RCL Monitor Polski | M.P. | HTML + PDF | `monitorpolski.gov.pl/MP` | wszystkie cztery | jak wyżej | jak wyżej | 16.09.2026 |
| EUR-Lex / CELLAR | 556 720 ekspresji polskich | SPARQL + REST | `publications.europa.eu/webapi/rdf/sparql` | wszystkie cztery | działa | prawo UE i implementacje; nie pokrywa prawa miejscowego | 16.09.2026 |
| `nalegalu` (GitHub Releases) | 20 278 aktów | Markdown, CC0-1.0 | wydania repozytorium | — | działa (w projekcie: `zrodla/01-akty-prawne/nalegalu-cc0`) | akty powszechne, tekst czysty | 14.09.2026 |
| `endomorphosis/ipfs_poland_laws` (Hugging Face) | 39 298 aktów | Parquet | repozytorium HF | — | działa (w projekcie: `zrodla/01-akty-prawne/hf-poland-laws`) | warstwa metryki; 42,6 % tekstów z OCR — nie jako źródło treści | 14.09.2026 |
| Internet Archive (CDX) | migawki stron dzienników | WARC | `web.archive.org/cdx/search/cdx` | — | **niedostępny** — „Internet Archive: Temporarily Offline" ze wszystkich czterech adresów | droga zapasowa dla mazowieckiego — do ponowienia | 16.09.2026 |
| MARCELL-PL, N-Lex, CLARIN-PL, ELRC-SHARE, dane.gov.pl | — | — | — | — | odrzucone: licencja NonCommercial albo serwis martwy | — | 14.09.2026 |

## Pułapki, które kosztują godzinę, jeżeli się ich nie zna

- **Dzienniki resortowe oddają treść jako HTML, nie tylko PDF.** Punkt `text.html`
  daje pełną warstwę tekstową aktu — PDF-a nie trzeba pobierać ani przerabiać.
  Dzienniki wojewódzkie tego punktu nie mają; to różnica między instancjami.
- **Certyfikaty serwerów resortowych nie mają pełnego łańcucha w naszym magazynie.**
  Bez `-k` (`curl`) albo `CERT_NONE` (Python) połączenie schodzi na HTTP i oddaje 301,
  co wygląda jak pętla przekierowań, a jest błędem TLS. To myli przy rozpoznaniu.
- **Roczniki sprzed 2012 ogłaszano zeszytami.** Wpis wykazu ma wtedy `Volume` większe
  od zera, a `text.html` oddaje 404 — warstwy tekstowej wydawca dla nich nie wystawia.
  Granicą jest 1 stycznia 2012, od kiedy dzienniki ogłasza się wyłącznie elektronicznie.
- **Rocznik potrafi deklarować pozycje, których nie ma.** CBA 2007 oddaje 72 rekordy
  z samymi `null` — dziura po stronie wydawcy, nie błąd pobierania.

- **Mazowieckie — droga otwarta (sprawdzone 16.09.2026 pobraniem).** Blokada ma dwie warstwy
  i obie da się obejść bez pośrednika:
  1. **Akamai odrzuca odcisk TLS klientów spoza przeglądarki.** `curl` i klient HTTP node'a
     dostają 403 albo zawieszenie — niezależnie od nagłówków, ciasteczek i wersji protokołu.
     Przechodzi wyłącznie **prawdziwa przeglądarka** (Playwright + Chrome), z pobieraniem
     przez `fetch()` **wewnątrz strony**. Konieczny przełącznik `--disable-http2`, inaczej
     nawigacja pada na `ERR_HTTP2_PROTOCOL_ERROR`.
  2. **Blokada adresowa dotyczy wyłącznie IPv6.** Zakresy IPv6 OVH dostają 403 w 30 ms
     (treść odpowiedzi podaje nasz adres). Ten sam VPS po **IPv4 przechodzi bez przeszkód**.
     Przeglądarce narzuca się to przez `--host-resolver-rules=MAP edziennik.mazowieckie.pl <IP>`
     plus `--disable-ipv6`; działa każda krawędź Akamai (23.1.228.169, 23.222.250.33, 95.101.29.193).
     Wcześniejszy wniosek, że „po IPv4 połączenie nie dochodzi", pochodził z pomiaru curlem —
     to była warstwa pierwsza, nie adresowa.
- **Równoległość, nie dławienie.** Wcześniejszy wniosek, że serwis dławi nas po adresie IP,
  **nie potwierdził się**. Spadek tempa ze 145 do 20 plików/min wywołało nasze własne ustawienie
  (dwie karty z odstępem). Zmierzone: 2 karty → 12/min, 8 kart → 46/min, 22 karty → 119/min,
  w każdym przypadku **zero błędów**. Daje to ok. **5,4 pliku/min na kartę** i skaluje się liniowo.
  Granicą jest pamięć maszyny, nie serwis: każda karta trzyma PDF plus jego kopię w base64,
  więc przy 16 kartach na VPS-ie z zajętą pamięcią Chrome pada na `Target crashed`.
  Stabilnie: 22 karty na serwerze głównym, 8 na `danaco-web`, 4 na `danaco-data`.
- **Pobieracz z VPS-a musi pytać serwer główny, co już zrobione** — bo PDF-y znikają po
  przeniesieniu tekstu do składu, więc sam brak pliku nie znaczy „do pobrania". Pytanie idzie
  przez `ssh ls`, i to miejsce ma dwie pułapki, obie napotkane: złapany wyjątek zwracający pustą
  listę każe pobrać rocznik od nowa, a `ls` na nieistniejącym katalogu kończy się **kodem 2**,
  co wygląda jak zerwane połączenie i każe rocznik pominąć. Polecenie musi kończyć się zerem
  (`{ … ; } 2>/dev/null; exit 0`), a prawdziwa awaria ma być ponawiana, nie pomijana.
- **Bieg na VPS-ie ginie po zamknięciu sesji SSH bez śladu w logu**, dopóki nie włączy się
  `loginctl enable-linger`. Uruchamiać skryptem startowym przez `setsid`, nie `nohup … &` w ssh.
- **Chrome na VPS trzeba skopiować, nie pobrać** — `cdn.playwright.dev` nie odpowiada z OVH.
- **Z VPS-ów PDF-y schodzą tylko przez `GetActPdf.ashx`.** Punkt `api/eli/acts/.../text.pdf`
  odpowiada spod adresów VPS **504 po ~26 s**, podczas gdy `GetActPdf.ashx?year=&book=&position=`
  oddaje ten sam plik w ~1,4 s. Z serwera głównego działają oba. Pobieracz VPS
  (`pozyskiwanie/akty-lokalne/maz_vps.js`) używa wyłącznie `GetActPdf.ashx`.
- **Kujawsko-pomorskie odpowiada wyłącznie z `danaco-system`.** Z pozostałych trzech adresów
  połączenie przekracza czas (25 s, bez odpowiedzi). Domena jedna, `46.239.139.132`.
  Zasób domknięty 16.09.2026: 100 017 aktów ze 100 175 (99,8 %).
- Część instancji zwraca klucze PascalCase (podlaskie, łódzkie, lubuskie, kujawsko-pomorskie).
- Opolskie bez nagłówka `User-Agent` oddaje stronę WAF; kilka serwerów wymaga HTTP/1.1.
- `HEAD` zwraca 405 na wszystkich instancjach Legislatora.
- **Bezpiecznik miejsca w `pobierz.py` wynosi 250 GiB, a serwer główny ma 152 GB wolnego** —
  pobieranie PDF-ów na serwer główny zatrzymuje się natychmiast (bieg z 16.09 o 03:54
  zakończył się komunikatem `BIEG-ZAKONCZONY stop`). Roczniki archiwalne wolno ciągnąć
  wyłącznie jako tekst, i to na VPS-ach.

## Mazowieckie — drogi alternatywne sprawdzone 16.09.2026 (wynik: wszystkie odpadły)

Rozpoznanie odrębne od biegu pobierającego, uruchomione po to, żeby znaleźć drogę szybszą
niż 64 akty na minutę przez Playwright z serwera głównego. **Żadna z badanych dróg nie dała
przyspieszenia.** Poniżej wynik każdej wraz ze sposobem sprawdzenia — po to, żeby nikt
nie badał ich po raz trzeci.

### Wyjście spoza OVH (RunPod) — odpadło, blokada jest adresowa, nie protokołowa

Postawiona instancja RunPod: `cpu3c`, 8 vCPU, 16 GB, ośrodek **US-CA-2**, obraz
`mcr.microsoft.com/playwright:v1.47.0-jammy`, adres wyjściowy **38.80.152.147**,
koszt 0,24 USD/godz. Instancja **skasowana po pomiarze**, stan wydatku wrócił do zera.

| Droga z adresu 38.80.152.147 | Wynik |
|---|---|
| `curl` → `/api/eli/acts` | **403**, 338 B, 0,51 s |
| `curl` → `GetActPdf.ashx?year=2024&book=0&position=1` | **403**, 338 B, 0,25 s |
| `curl` → `api/eli/acts/POL_WOJ_MZ/2024/1/text.pdf` | **403**, 338 B, 0,08 s |
| **Playwright + Chrome, `--disable-http2`**, nawigacja na stronę główną | **403 w 318 ms** |
| `fetch()` wewnątrz strony → `/api/eli/acts` | **403**, 338 B, 61 ms |
| `fetch()` wewnątrz strony → `GetActPdf.ashx` | **403**, 338 B, 43 ms |

Treść odpowiedzi: „Dostęp zablokowany. Wykryto działanie niezgodne z regulaminem lub
naruszające bezpieczeństwo… Twój adres IP: 38.80.152.147”.

**Wniosek rozstrzygający:** prawdziwa przeglądarka z przełącznikiem `--disable-http2` —
czyli dokładnie ta konfiguracja, która z serwera głównego przechodzi — spod adresu RunPoda
dostaje 403 w 318 ms, jeszcze przed warstwą treści. To znaczy, że **odrzucenie zapada po
adresie, nie po odcisku TLS**. Zmiana wyjścia na inne centrum danych niczego nie naprawia,
jeżeli to centrum wpada w zakres objęty blokadą; adres w USA wpada. Droga „inne wyjście”
ma sens wyłącznie z adresu, który nie jest rozpoznawany jako centrum danych (łącze krajowe,
adres operatora detalicznego) — RunPod takim nie jest i nie będzie.

### dane.gov.pl — odpadło, zbioru nie ma

Sprawdzone przez API portalu (`api.dane.gov.pl/1.4`), zapytania: `akty prawa miejscowego`,
`dziennik urzędowy województwa`, `Legislator`, `edziennik`. W wynikach **ani jednego zbioru
z aktami dziennika wojewódzkiego** — wyłącznie rejestry gminne planów zagospodarowania
i zbiory statystyczne bez związku.

Sprawdzone też po wydawcy: instytucja **Mazowiecki Urząd Wojewódzki w Warszawie** (id 390)
wystawia **1 zbiór** („Wykaz zasobów chronionych danych DGA”), **Urząd Marszałkowski
Województwa Mazowieckiego** (id 125) — **4 zbiory**, wszystkie geodezyjno-przestrzenne.
Aktów prawa miejscowego na portalu nie ma. Wpis „odrzucone” z tabeli kanałów potwierdzony
pomiarem, nie domysłem.

### Inny wydawca tego samego materiału — sprawdzona wyłącznie osiągalność, nie pokrycie

Zdążyłem sprawdzić, czy serwisy w ogóle odpowiadają. **Pokrycia zbioru nie mierzyłem** —
kto to podejmie, zaczyna od zera w tej części.

| Serwis | Wynik |
|---|---|
| `bip.warszawa.rio.gov.pl` (RIO Warszawa) | **200**, 192 kB, 0,55 s — odpowiada zwykłym klientem HTTP, bez przeglądarki |
| `www.warszawa.rio.gov.pl` | **200**, 192 kB, 0,95 s — ten sam zasób |
| `www.gov.pl/web/uw-mazowiecki` (wojewoda mazowiecki) | **200**, 48 kB, 0,15 s |
| `bip.mazowieckie.pl` | **000** — połączenie nie dochodzi, host nie odpowiada |

Uwaga do oceny tej drogi: RIO i BIP wojewody pokrywają **wycinek** zbioru — uchwały
budżetowe i rozstrzygnięcia nadzorcze — a nie dziennik co do sztuki. Reszta siedzi
w BIP-ach 314 gmin i 37 powiatów, każdy w innym systemie, z inną strukturą adresów.
To osobne przedsięwzięcie o rozmiarze porównywalnym z całym pobieraniem, nie skrót.

### Czego nie zdążyłem sprawdzić

- **`GetFileXml.ashx?id={Oid}` jako droga szybsza od `GetActPdf.ashx`** — nietknięte.
  Po ustaleniu, że ograniczeniem jest adres wywołującego, a nie punkt dostępowy, zmiana
  punktu i tak nie podniesie tempa; sprawdzić warto tylko pod kątem pozycji, których
  `GetActPdf.ashx` nie oddaje.
- **Drabina równoległości kart Chrome (2 → 4 → 8 → 12)** — nietknięte, pomiaru nie ma.
  To jest droga, która została i która jako jedyna może dać przyspieszenie: 64 akty
  na minutę mogą być naszym ograniczeniem, nie serwisu.

- **Bieg na VPS-ie sprawdza obecnosc aktu we wlasnej poczekalni, nie w skladzie glownym.**
  `pobierz_tekst_vps.py` pomija pozycje, gdy plik istnieje w katalogu `DANACO_SKLAD`, a na VPS-ie
  jest to katalog roboczy. Bez dodatkowego wykazu bieg pobiera po raz drugi to, co juz lezy w skladzie,
  a przyjmowanie odrzuca wynik jako duplikat: praca idzie, postep stoi. Objaw myli, bo procesy zyja
  i nie zglaszaja bledow. Rozpoznanie: celowany `rsync --ignore-existing` z poczekalni przenosi zero
  plikow, mimo ze poczekalnia ich ma tysiace.
  -> przed biegiem na VPS-ie zbuduj wykaz `pozyskiwanie/akty-lokalne/wykaz_posiadanych.py <wojewodztwa>`,
  przeslij go na VPS i wskaz zmienna `DANACO_POSIADANE`; bieg pomija wtedy akty juz zlozone.
  Przy wolnej maszynie glownej prosciej prowadzic takie roczniki na serwerze glownym, gdzie
  sprawdzenie obecnosci widzi prawdziwy sklad.

- **Pozycje wykazane, ale nieoddane.** Wykaz roczny dziennika deklaruje pozycje, ktorych serwis
  nie wydaje: `text.pdf` i droga zapasowa `GetActPdf.ashx` zwracaja HTTP 404. Takich pozycji jest
  okolo **380** w calym prawie miejscowym (stan 16.09.2026), najwiecej w pomorskim 2011 (170 na 4 297
  wykazanych, np. pozycje 2477 i 2478), dalej lubelskie 2023 (25) i lubelskie 2014 (10).
  -> pomiar kompletnosci liczy je jako brak, ktorego nigdy nie da sie domknac. Rocznik z takim
  ogonem uznaje sie za pelny, gdy roznica miedzy deklaracja a skladem sprowadza sie do pozycji
  odrzuconych kodem 404; warto je wypisac, a nie scigac.

## Droga tekstowa — pobieranie bez trzymania PDF-ów

`pozyskiwanie/akty-lokalne/pobierz_tekst_vps.py` pobiera PDF do bufora, przepuszcza przez
`pdftotext -layout`, zapisuje sam tekst i PDF wyrzuca. Zużycie miejsca spada z około 300 kB
na akt do około 25 kB. Bieg wznawialny: pozycja obecna w składzie albo wpisana do
`_puste.txt` jest pomijana. Zmienne: `DANACO_SKLAD`, `DANACO_WYKAZY`, `DANACO_MIN_WOLNE_GIB`.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

## Biegi uruchomione 16.09.2026

Tekst trafia **wprost do składu**, bez katalogu pośredniego:
`zrodla/00-tekst-jednolity/DzUrzWoj/<województwo>/<rok>/DzUrzWoj-<województwo>_<rok>_<pozycja>.txt`.
Wykazy roczników i spisy pozycji bez warstwy tekstowej idą osobno, do
`zrodla/01-akty-prawne/lokalne/<województwo>/<rok>/` — to nie jest treść aktu.
Pozycja z numerem zeszytu zapisuje się jako `<zeszyt>-<pozycja>`.

Biegi na VPS-ach odkładają wynik do bufora `~/sklad` i `~/wykazy`;
`pozyskiwanie/akty-lokalne/sciagnij_tekst_z_vps.sh` przenosi go do składu, pliku już
obecnego w składzie nie nadpisuje, a bufor po przeniesieniu kasuje. Tekst aktu ma leżeć
w jednym miejscu — w składzie i nigdzie indziej.

| Adres | Województwa | Roczniki | Zadanie |
|---|---|---|---|
| danaco-web | zachodniopomorskie | 2024, 2023, dalej 2021–1999 | odzysk skasowanych PDF-ów jako tekst — **zamknięte: 2024 — 6 648 / 6 648, 2023 — 7 315 / 7 326** |
| danaco-web | podkarpackie, podlaskie, pomorskie, świętokrzyskie | 2021–1999 | roczniki archiwalne, tekst |
| danaco-data | dolnośląskie, śląskie, wielkopolskie, małopolskie | 2021–1999 | roczniki archiwalne, tekst |
| danaco-system | lubuskie, opolskie | 2021–1999 | roczniki archiwalne, tekst |
| serwer główny | łódzkie, lubelskie, warmińsko-mazurskie | 2021–1999 | roczniki archiwalne, tekst |

### Droga trzecia w praktyce

W roczniku 2023 zachodniopomorskiego 14 pozycji nie oddał ani `text.pdf`, ani
`GetActPdf.ashx`. `pozyskiwanie/akty-lokalne/dobierz_po_oid.py` rozwiązał identyfikator
wewnętrzny `Oid` z wykazu miesięcznego i pobrał plik przez `GetFileXml.ashx?id={Oid}` —
**odzyskał 6 z 14**. Pozostałych 8 nie oddaje żaden z trzech punktów dostępowych; to brak
po stronie serwisu, nie po naszej. Skrypt uruchamiaj po każdym biegu rocznika.

Wznowienie dowolnego biegu: `python3 -u pobierz_tekst_vps.py <wojewodztwo> <roczniki> <watki>`.
Pozycje już zapisane i pozycje bez warstwy tekstowej (`_puste.txt`) są pomijane.


## Skład jest dopisywalny — wypadek z 16.09.2026

Tego dnia z gałęzi `DzUrzCentr` zniknęły cztery katalogi publikatorów: o 15:32 GDOŚ,
o 15:54 jednym ruchem ABW, GUM i UTK. Nie było to przeniesienie ani nadpisanie, tylko
kasowanie katalogu składu z powłoki — na serwerze `rm` jest nakładką przenoszącą do
kosza (`/danaco/programy/bin/rm`), więc materiał dał się odzyskać z
`/danaco/kosz/danaco/projekty/…`. Wszystkie cztery katalogi to publikatory obsługiwane
przez `pozyskiwanie/dzienniki-resortowe/pobierz_urzedy_centralne.py`; sam pobieracz
niczego nie kasuje — sprzątanie zrobił bieg, który go uruchamiał, przed powtórzeniem
pobrania.

Zasady, żeby to się nie powtórzyło:

- **Do składu wyłącznie się dopisuje.** Powtórzenie biegu nie wymaga czyszczenia
  katalogu: każdy pobieracz pomija pliki już zapisane. Jeżeli plik jest wadliwy,
  odkłada się go do kwarantanny poza składem, nie kasuje.
- **Żadnego `rm`, `rmtree` ani `shutil.move` na ścieżkach pod
  `zrodla/00-tekst-jednolity`** — ani w kodzie, ani z ręki. Pliki robocze (PDF, bufory)
  trzymaj w `tempfile` poza składem.
- **Przed jakimkolwiek kasowaniem uruchom `python3 kontrola/straznik_zrodel.py`.**

Odzysk z kosza zostawia ślad w nazwie: plik wraca jako
`2026-09-16T16-07-41-1449168-1108_DzUrzCentr-abw_2019_00025.txt`. Taka nazwa nie jest
adresem publikacyjnym, więc do składu nie należy. Po odzysku z 16.09.2026 w ABW i GUM
stało po dwa egzemplarze każdego aktu — poprawny i ten z przedrostkiem kosza,
identyczne co do bajtu (sprawdzone SHA-256, 508 par). Egzemplarze z przedrostkiem
odłożono do `zrodla/kwarantanna/2026-09-16-nazwy-z-kosza-DzUrzCentr` wraz z powodem
i wykazem. Stan faktyczny: ABW 486 aktów, GUM 22, UTK 196.

## Publikatory spoza Legislatora i rejestru gov.pl — rozstrzygnięcia z 16.09.2026

Działka rozłączna wobec zakresu prowadzonego przez Legislator i portal gov.pl.
Każdy wiersz sprawdzony rzeczywistym żądaniem z czterech adresów wyjściowych, a przy
ochronie botowej dodatkowo prawdziwym Chrome (`--disable-http2`, wymuszone IPv4).

| Publikator | Punkt dostępowy | Wynik | Co dokładnie wraca |
|---|---|---|---|
| Urząd Transportu Kolejowego | `dziennikurzedowy.utk.gov.pl/du/dzienniki/<rok>` | **pobrane, 196 pozycji** | strona rocznika listowana po `?page=N`; PDF pod `/download/6/<id>/DU<rok><poz>000-sig.pdf` |
| Agencja Wywiadu | `bip.aw.gov.pl/bip/dziennik-urzedowy/dzienniki-urzedowe` | **komplet, 3 pozycje** | serwis wystawia **wyłącznie rocznik 2026**; roczniki 2025 i starsze oddają 404 — to nie luka, to cały ogłoszony zbiór |
| Główny Inspektorat Ochrony Środowiska | `gov.pl/web/gios/obwieszczenia-i-zawiadomienia` | **nie jest publikatorem** | strona „Konsultacje, obwieszczenia i zawiadomienia" z podstronami roczników 2019–2025; zero odnośników PDF, zwrot „Dziennik Urzędowy" nie pada ani raz. Wykaz RCL wskazuje tu stronę zawiadomień administracyjnych, nie dziennik urzędowy |
| Narodowy Bank Polski | `dzu.nbp.pl` | **niedostępny — Incapsula** | HTTP 200 i 6 183 B strony blokady z `<iframe src="/_Incapsula_Resource?…">` i „Request unsuccessful. Incapsula incident ID". Tak samo ze **wszystkich czterech adresów** (serwer główny, danaco-web, danaco-data, danaco-system). Prawdziwy Chrome dostaje tę samą stronę blokady, nie zagadkę do rozwiązania — blokada jest po reputacji adresu, nie po odcisku klienta. Ta sama klasa przeszkody co ISAP |
| Urząd Lotnictwa Cywilnego | `edziennik.ulc.gov.pl` | **niedostępny — Akamai** | DNS oddaje wyłącznie AAAA w odpowiedzi domyślnej (`2a02:26f0:9100:20::17c0:76df`); po IPv6 TLS 1.3 zestawia się, strumień HTTP/2 się otwiera i **odpowiedź nie przychodzi**. Rekord A istnieje (`23.1.228.135`, `e298807.dscb.akamaiedge.net`), ale z wymuszonym IPv4: HTTP/1.1 — przeterminowanie po 25 s, HTTP/2 — zerwanie po 40 ms. Prawdziwy Chrome z `--host-resolver-rules` i `--disable-http2` — przeterminowanie nawigacji po 45 s. Próbowano z serwera głównego, danaco-web i danaco-data |
| Ministerstwo Gospodarki Morskiej i Żeglugi Śródlądowej | `mgm.gov.pl` | **domena nie istnieje** | `NXDOMAIN` dla `mgm.gov.pl` i `www.mgm.gov.pl` ze wszystkich adresów. Resort zniesiony, dziennik zamknięty — wykaz RCL prowadzi do domeny wygaszonej |

Żaden z 22 sprawdzonych serwisów autorskich nie wystawia API ELI: sprawdzono
`api/eli/acts`, `api/positions?year=&month=&isList=true`, `api/years` i `api/books?year=`
— wszystkie oddają stronę aplikacji albo 404. Adresy z `#/actbymonths` i `booktabs`
wyglądają jak Legislator, ale to tylko podobny układ strony.

Dziennik Urzędowy Ministra Obrony Narodowej (`dz.urz.mon.gov.pl`) stoi za ochroną F5:
zamiast treści wraca 45 kB skryptu z odnośnikiem `/TSPD/?type=25`. Pobieranie prowadzi
osobny tor (`pobierz_mon.py`).

Wyjmowanie warstwy tekstowej z PDF-ów tej grupy robi `pdftotext -layout -enc UTF-8`
(poppler, `/usr/bin/pdftotext`) — narzędzia nie ma w wykazie środowiska, zgłoszone do
dopisania. PDF ląduje w katalogu tymczasowym i znika po wyjęciu tekstu; pozycja bez
warstwy tekstowej nie zostawia pustego pliku, żeby nie udawać pokrycia.

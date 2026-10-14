---
name: ZRODLA-POBIERANIE-PRAKTYKA
description: Jak się pobiera i składa materiał źródłowy — tempo, równoległość, pułapki, nazewnictwo, wznawialność
product: Danaco LEX
version: 1.0.0
date: 18.09.2026
mark: dokument zbiorczy — wiedza wykonawcza wyjęta z ośmiu skasowanych opisów kanałów
---

# Pobieranie i składanie materiału — praktyka

Dokument towarzyszący `ZRODLA-KANALY.md`. Tamten mówi **skąd i czy wolno**, ten mówi
**jak** — i głównie po to, żeby nikt nie tracił godzin na przeszkody już rozpoznane.

> ⛔ **Pobierania wstrzymane 18.09.2026, skrypty skasowane.** Nazwy plików w tym
> dokumencie (`pobierz_tekst_vps.py`, `wykaz_brakow.py` itd.) opisują **jak to było
> zrobione**, a nie co dziś leży na dysku. Wznowienie wymaga polecenia Operatora.

## 1. Zasada nadrzędna: do składu wyłącznie się dopisuje

Powtórzenie biegu **nie wymaga czyszczenia katalogu** — każdy pobieracz pomija pliki
już zapisane. Plik wadliwy schodzi do katalogu zdjętych poza projektem, **nie kasuje się**.

**Żadnego `rm`, `rmtree` ani `shutil.move` na ścieżkach pod `zrodla_biblioteka/`** — ani
w kodzie, ani z ręki. Pliki robocze (PDF-y, bufory) trzymaj w `tempfile` poza składem.

**Skąd ta zasada — wypadek z 16.09.2026.** Tego dnia z gałęzi `DzUrzCentr` zniknęły
cztery katalogi publikatorów: o 15:32 GDOŚ, o 15:54 jednym ruchem ABW, GUM i UTK.
Nie było to przeniesienie ani nadpisanie, tylko kasowanie katalogu składu z powłoki.
Materiał dał się odzyskać wyłącznie dlatego, że `/danaco-server/danaco-services/trash-fs/app/bin/rm` przenosi do
kosza. Sprzątanie zrobił bieg, który uruchamiał pobieracz, przed powtórzeniem pobrania —
sam pobieracz niczego nie kasuje.

**Odzysk z kosza zostawia ślad w nazwie** (`2026-09-16T16-07-41-…_DzUrzCentr-abw_2019_00025.txt`),
a taka nazwa nie jest adresem publikacyjnym, więc do składu nie należy. Po tamtym odzysku
w ABW i GUM stało po dwa egzemplarze każdego aktu — identyczne co do bajtu (SHA-256,
508 par); egzemplarze z przedrostkiem odłożono do kwarantanny (skasowanej 21.09.2026).

## 2. Droga tekstowa — nie trzymamy PDF-ów

PDF idzie do bufora, przechodzi przez `pdftotext -layout -enc UTF-8`, zapisuje się sam
tekst, PDF znika. Zużycie miejsca spada z ok. 1,8 MB na akt do ok. 25 kB —
**czterdziestokrotnie**. Przy 1,2 mln aktów to różnica między 2,1 TB a 30 GB, czyli
między „nie zmieści się" a „nie ma tematu".

Pozycja bez warstwy tekstowej **nie zostawia pustego pliku** — pusty plik udawałby
pokrycie. Idzie do `_puste.txt` i jest pomijana przy wznowieniu.

Tekst trafia **wprost do składu**, bez katalogu pośredniego:
`zrodla_biblioteka/akty/DzUrzWoj/<województwo>/<rok>/DzUrzWoj-<województwo>_<rok>_<pozycja>.txt` (pozycja bez zer wiodących);
pozycja z numerem zeszytu zapisuje się jako `<zeszyt>-<pozycja>`. Wykazy roczników
i spisy pozycji bez warstwy tekstowej idą osobno, poza projekt — **to nie jest treść aktu**.

## 3. Równoległość — sufit ustala serwis, nie nasza maszyna

Każdy dziennik ma własny serwer i własny sufit. Pomiary z 16.09.2026, po 40–72 pozycje
na stopień:

| Dziennik | 12 wątków | 24 | 32 | 48 | 64 | 96 |
|---|---|---|---|---|---|---|
| małopolskie | 362/min | 194 | 389 | 498 | **721** | — |
| śląskie | 499/min | — | **545** | — | — | — |
| wielkopolskie | 278/min | — | **343** | — | — | — |
| lubelskie | — | 371/min | — | **474** | — | 57 |
| warmińsko-mazurskie | — | 145/min | — | **579** | — | 287 |

Małopolskie znosi 64 wątki, lubelskie i warmińsko-mazurskie 48, śląskie i wielkopolskie
wypłaszczają się przy 32 i dokładanie im wątków nic nie daje. **Przy 96 wątkach tempo
spada — to już nie sufit, tylko dławienie.** Żaden serwis nie zwrócił 429 ani 503; jedyne
odmowy to 404 na pozycjach wycofanych.

**Cztery adresy wyjściowe sumują limity**, ale **jeden rocznik prowadź z jednego adresu** —
dwa biegi na ten sam rocznik z dwóch adresów dławią serwis zamiast przyspieszać
(lubelskie: 303/min z jednego adresu, **60/min z dwóch**).

Dla API ELI Sejmu: JSON 8–32 równolegle (222 żądania/s przy P=128, zero błędów),
PDF **32** (51 plików/s dla typu `U`, 24 dla `O`), HTML 32–64 (43 pliki/s przy P=64 —
wąskie gardło po stronie serwera). Serwer **nie zgłasza limitu tempa**: brak
`X-RateLimit-*`, `Retry-After`, `ETag`, `Last-Modified`; kompresja HTTP nie działa,
`Accept-Encoding` jest ignorowane.

Dla Portalu Orzeczeń: **równoległość 16–32, nie więcej** — P=32 daje 58,5 dok/s,
**P=64 spada do 44,6**.

**Budżet czasu dla API ELI Sejmu — zmierzony:** metadane całości 13 s; zestaw roboczy
(`U`+`T`+`W`+`H`, 59 258 plików, 15,0 GB) — **22 min**; komplet z oryginałami
(223 552 pliki, 181 GB) — 2 h 20 min. Ogranicza objętość, nie tempo serwera.

**Mazowieckie przez przeglądarkę:** ok. **5,4 pliku/min na kartę**, skalowanie liniowe
(2 karty → 12/min, 8 → 46/min, 22 → 119/min, w każdym przypadku zero błędów). Granicą
jest pamięć maszyny, nie serwis: każda karta trzyma PDF plus kopię w base64, więc przy
16 kartach na obciążonym VPS-ie Chrome pada na `Target crashed`. Stabilnie: 22 karty na
serwerze głównym, 8 na `danaco-web`, 4 na `danaco-data`. **Wcześniejszy wniosek, że
serwis dławi nas po adresie IP, nie potwierdził się** — spadek ze 145 do 20 plików/min
wywołało nasze własne ustawienie.

## 4. Pułapki, które kosztują godziny

### Pobieranie

- **Certyfikaty serwerów resortowych nie mają pełnego łańcucha w naszym magazynie.**
  Bez `-k` (curl) albo `CERT_NONE` (Python) połączenie schodzi na HTTP i oddaje 301,
  co **wygląda jak pętla przekierowań, a jest błędem TLS**.
- **`HEAD` zwraca 405 na wszystkich instancjach Legislatora** — sprawdzaj `GET`-em.
- **Część instancji zwraca klucze PascalCase** (podlaskie, łódzkie, lubuskie,
  kujawsko-pomorskie) — parser musi znieść oba układy.
- **Opolskie bez nagłówka `User-Agent` oddaje stronę WAF**; kilka serwerów wymaga HTTP/1.1.
- **`www.sn.pl` zwraca 403 bez `User-Agent`**, ścieżki bez przedrostka `/pl/` idą na 404.
- **Poznań odpowiada wolno** — przy limicie 90 s zwraca `TimeoutError`, co **wygląda jak
  komplet**; potrzebuje 300 s i ponowień.
- **Cicha awaria zamiast błędu** (API ELI): sporadyczne HTTP 500 i pliki zerowej długości
  bez sygnału. Bez ponowień i kontroli rozmiaru zbiór będzie dziurawy, a nic tego nie pokaże.
- **`text.html` dla aktu bez HTML zwraca 200 i zero bajtów**, nie 404. A `textHTML: true`
  nie gwarantuje treści — ok. 2,5 % plików to zaślepki poniżej 3 000 B.
- **`limit` w `/changes/acts` milcząco obcina do 5000** przy kodzie 200.
- **`text.pdf` zwraca typ `O`, nie najlepszy dostępny** — po tekst ujednolicony trzeba
  iść jawnie przez `/text/U/{nazwa}`.
- **Wyszukiwarka SN tnie po cichu na 10 000 rekordach** (`strona=101` zwraca cztery
  rekordy zamiast błędu), więc od 2019 r. trzeba ciąć miesięcznie; API **nie podaje
  łącznej liczby wyników** — liczebność wyznacza się wyszukiwaniem binarnym po numerze strony.
- **Nie iterować po globalnym przesunięciu** (Portal Orzeczeń): `offset=0` — 0,8 s,
  `offset=150000` — 27,0 s, `offset=300000` — **46,8 s**. Naiwna pętla zamienia pobranie
  dwugodzinne w kilkudniowe. Tnij po zakresie dat, miesiącami.
- **Bezpiecznik miejsca** w pobieraczu wynosił 250 GiB przy 152 GB wolnego na serwerze
  głównym — bieg kończył się natychmiast komunikatem `BIEG-ZAKONCZONY stop`. Roczniki
  archiwalne wolno było ciągnąć wyłącznie jako tekst i na VPS-ach.

### Biegi na VPS-ach

- **Bieg sprawdza obecność aktu we własnej poczekalni, nie w składzie głównym.**
  `DANACO_SKLAD` wskazuje na VPS-ie katalog roboczy, więc „czy już mam" widzi wyłącznie
  własny dorobek. Bieg pobiera po raz drugi to, co dawno leży w składzie, a przyjmowanie
  odrzuca wynik jako duplikat: **praca idzie, postęp stoi, procesy żyją i nie zgłaszają
  błędów**. Objaw mylił trzykrotnie. Rozpoznanie: celowany `rsync --ignore-existing`
  z poczekalni przenosi zero plików, choć poczekalnia ma ich tysiące.
  → przed biegiem zbuduj wykaz posiadanych kluczy ze składu i wskaż go zmienną
  `DANACO_POSIADANE`; przy wolnej maszynie głównej prościej prowadzić rocznik u siebie.
- **Pobieracz z VPS-a musi pytać serwer główny, co już zrobione** — bo PDF-y znikają po
  przeniesieniu tekstu, więc sam brak pliku nie znaczy „do pobrania". Pytanie idzie przez
  `ssh ls` i ma **dwie pułapki, obie napotkane**: złapany wyjątek zwracający pustą listę
  każe pobrać rocznik od nowa, a `ls` na nieistniejącym katalogu kończy się **kodem 2**,
  co wygląda jak zerwane połączenie i każe rocznik pominąć. Polecenie musi kończyć się
  zerem (`{ … ; } 2>/dev/null; exit 0`), a prawdziwa awaria ma być **ponawiana, nie pomijana**.
- **Bieg ginie po zamknięciu sesji SSH bez śladu w logu**, dopóki nie włączy się
  `loginctl enable-linger`. Uruchamiać przez `setsid`, nie `nohup … &` w ssh.
- **Chrome na VPS trzeba skopiować, nie pobrać** — `cdn.playwright.dev` nie odpowiada z OVH.
- **Z VPS-ów PDF-y schodzą tylko przez `GetActPdf.ashx`** — `api/eli/acts/.../text.pdf`
  odpowiada spod adresów VPS **504 po ~26 s**, podczas gdy `GetActPdf.ashx` oddaje ten sam
  plik w ~1,4 s. Z serwera głównego działają oba.

### Prowadzenie biegu

- **Stakowanie procesów na ten sam rocznik.** Pętla domykająca dokładała proces przy
  każdym obrocie, nie sprawdzając, czy poprzedni pracuje. Lubelskie doszło do **21 procesów
  po 16 wątków** — ponad 300 połączeń na jeden serwis. Im więcej mocy dokładaliśmy, tym
  wolniej serwis odpowiadał; pomiar kontrolny nie kończył się w 120 s. Po zdjęciu duplikatów
  ten sam pomiar: **24 pozycje w 4,8 s**.
- **Jeden proces na rocznik, nie na województwo.** Proces przechodzący roczniki po kolei
  kończy godzinę po reszcie niezależnie od liczby wątków — wątki działają wewnątrz rocznika,
  nie między nimi. Objaw wygląda jak zator, choć proces pracuje bez przerwy.
- **Mapa braków starzeje się w trakcie biegu.** Wykaz ma dwie strony: deklarację serwisu
  (wolno) i stan składu (sekundy). Strona składu dezaktualizuje się z każdą minutą —
  wykaz sprzed godziny kazał mielić szesnaście roczników, które już były kompletne.
  **Deklaracje można trzymać, stronę składu przeliczaj przed każdym biegiem.**

## 5. Nazewnictwo i rozpoznawanie oznaczeń

**Oznaczenie czyta się z nagłówka samego aktu, nie z nazwy pliku na serwerze wydawcy** —
ta bywa przypadkowa i niesie śmieci serwisu. Wzorzec sprawdza `kontrola/kontrola_skladu.py`.

Nagłówek pierwszej strony dziennika niesie komplet metadanych — publikator, rok, pozycja,
data ogłoszenia, typ aktu, numer, organ, data podjęcia, przedmiot i podstawa prawna.
**Adres publikacyjny buduje się z trójki województwo–rok–pozycja**; ta trójka jest
unikalna i to ona jest kluczem, nie nazwa pliku.

### Trzy wady nazywania, które nie dają komunikatu o błędzie

Każda wpuszcza akt do składu **pod cudzym oznaczeniem** i milczy. Wychodzą tylko
z porównania nazwy z treścią, nie z kodu wyjścia biegu.

1. **Rok z daty zamiast z oznaczenia.** Przy treści z OCR data bywa uszkodzona
   („z dnia 9 grudnia 20160 r."); wzór sięgał wtedy po rok z powołanej ustawy i akt
   z 2010 r. lądował jako akt z 1990 r. Gdzie rok stoi w samym oznaczeniu
   (KILW `Nr 28/2010/V`, KIDL `179/V/2022`, IARP `O-119-VI-2023`) — bierzemy go stamtąd.
   Bezpiecznik: **rok spoza zakresu 1989–2027 odrzuca akt do kolejki**.
2. **Organ z przedmiotu uchwały.** „w sprawie programu działania Krajowej Izby…" robiło
   z uchwały Zjazdu uchwałę Rady. **Organ stoi w nagłówku przed datą i tylko tam wolno
   go szukać.** Wada dotknęła 55 plików w sześciu samorządach.
3. **Numer z „Załącznik nr 1".** Numer załącznika nie jest numerem aktu: „Załącznik nr 1
   do Uchwały 10-P/III/2011" to akt nr 10. Wzór numeru rusza dopiero od powołania uchwały.

> ⚠ **Czego nie robić: nie przeliczać oznaczeń z treści leżącej w składzie.** Wygląda to
> na tani sposób naprawy po poprawce reguły, ale nim nie jest. Plik z dopisanym załącznikiem
> niesie więcej niż jeden nagłówek, a w treści stoją oznaczenia aktów powołanych —
> przeliczenie trafia wtedy w cudze oznaczenie. Próba na zbiorze IARP dała 619 przemianowań,
> w tym dwa różne akty wskazujące jedną nazwę i kadencje „LII" oraz „ILL" wzięte
> z rozpoznanego tekstu. **Poprawiona reguła obowiązuje następne pobranie**, a materiał
> złożony poprawia się tylko tam, gdzie zmiana dotyczy jednego, dającego się sprawdzić
> członu nazwy — tak zrobiono z organem.

### Trzy rzeczy, które wychodzą dopiero z oglądania plików

1. **Zapowiedź zamiast treści.** 34 wpisy NIPiP niosły w treści samo „Uchwała Nr 1412",
   a akt leżał w załączonym `.docx`. Próg przechodziły siłą **tytułu**, bo tytuł stał na
   czele tekstu. Stąd reguła: **próg mierzymy na samej treści**, a gdy treści nie ma —
   sięgamy po załącznik (pandoc dla `.docx`, pdftotext dla `.pdf`). Odzyskane tą drogą: 46 aktów.
2. **Wpis zbiorczy zamiast aktu.** „Uchwały od 2185/VIIP/2022 do 2198/VIIP/2022" to
   kilkanaście aktów pod jednym wpisem. Pod jednym oznaczeniem do składu nie wchodzą.
3. **Wydruk strony zamiast aktu.** Nazwa pliku powstaje z oznaczenia odczytanego
   z nagłówka, więc wydruk strony w ogóle nie przeszedłby — nie niesie oznaczenia.

### Jeden wydawca, trzy układy nagłówka — przykład KIDL

KIDL stał na 710 z 2 695 nie z powodu pobierania, tylko **reguły nagłówka**. Wydawca
ogłasza w trzech układach, a rozpoznawany był jeden: (1) zjazd — nad oznaczeniem nazwa
zjazdu z miastem i datą, rodzaju nie ma na początku wiersza; (2) rada wersalikami
w mianowniku, gdy reguła szukała dopełniacza; (3) rodzaj w tym samym wierszu co numer.
Po dołożeniu trzech reguł: skład 710 → **851**, nierozpoznanych nagłówków 870 → 720.

## 6. Kiedy różnica „wydawca — skład" nie jest błędem

**Jest dopuszczalna wtedy i tylko wtedy, gdy ma zapisany powód.** Powody są trzy i każdy
ma swoje miejsce na dysku:

1. **skan bez warstwy tekstowej** → `zrodla_biblioteka/poza-baza/<gałąź>/<wydawca>/skany/`, czeka na OCR;
2. **martwy odnośnik u wydawcy** → 404 zapisany w `do-przegladu.tsv`;
3. **nagłówek, z którego nie da się odczytać oznaczenia** → też `do-przegladu.tsv`.

**Cisza nie jest dowodem powodzenia.** Bez zestawienia trzech liczb — deklarowane
u wydawcy, pliki w składzie, wiersze w bazie — bieg melduje sukces i zostawia materiał
za sobą. Robi to `kontrola/rozjazd_samorzady.py` (dla samorządów) i `kontrola/kontrola_skladu.py`.

**Przykład, dlaczego pierwszy pomiar bywa fałszywy — KILW.** 673 pozycje u wydawcy,
po pobraniu w składzie stały **2**, po OCR stoi **245**. Rozkład: 362 skany bez warstwy
tekstowej, 186 martwych odnośników (stare adresy `docman`, 404 także po przekierowaniu),
72 akty z nieczytelnym nagłówkiem, 51 załączników. Zostawienie „2" bez rozbioru byłoby
fałszywym wnioskiem. **Dla odmiany PIRP — 6 plików u wydawcy, 3 w składzie — znaczy
dokładnie to, co mówi**: izba ogłasza statut, kodeks etyki i zasady reklamy i nic ponadto.
**To nie jest luka.**

## 7. OCR i próg jakości

Skany PDF **zostają na dysku poza składem** — są jedynym egzemplarzem obrazu, a lepszy
model da kiedyś lepszy wynik tylko wtedy, gdy obraz przetrwa.

Do składu wchodzi wyłącznie tekst, który przeszedł **próg jakości: udział liter
i obecność polskich znaków diakrytycznych**. Tekst poniżej progu nie wchodzi ani do
składu, ani do bazy — idzie na listę do przeglądu z powodem.
**Lepiej zostawić akt bez tekstu niż wpisać bełkot.**

Uwaga o warstwie tekstowej wydawcy: u NIL i NIA PDF-y **mają** warstwę tekstową, ale jest
to OCR gubiący polskie znaki — dlatego treść powstaje z **naszego** OCR, mimo że warstwa
formalnie istnieje. Sam fakt obecności warstwy tekstowej nie jest dowodem jej jakości.

## 8. Wielkie akty — czytaj oknami, nigdy w całości

W `prawo_miejscowe_budowa.tekst_aktu` stoi **1 551 aktów powyżej 2 MB, łącznie 20 GB,
największy 288 MB** (uchwały budżetowe z załącznikami). Wzięte w całości zabierają
kilkanaście GB na proces i wywracają bieg.

Sposób: powyżej progu 2 MB pobieraj
`substring(tekst from 1 for 400000) || ' ' || right(tekst, 400000)` — klauzula derogacyjna
stoi w części normatywnej na początku albo w zakończeniu, **nigdy w środku załącznika
tabelarycznego**. Przy dwóch procesach szczyt pamięci wyniósł 5,1 GB. Żadnego aktu nie
trzeba pomijać.

## 9. Odczyt daty z treści

**Data cyfrowa liczy się wyłącznie po zwrocie „z dnia".** W klauzulach derogacyjnych data
bywa zapisana `31.05.2017`, `31-05-2017`, `2017-05-31`, `31/05/2017`, `31.05.17` oraz
miesiącem rzymskim `31 V 2017`. Bez zastrzeżenia „z dnia" wzorzec bierze **numer uchwały**
(`XX/5/2017`) za datę. Zastrzeżenie kosztuje ok. 7 % trafień i kupuje pewność — wymiana
we właściwą stronę.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

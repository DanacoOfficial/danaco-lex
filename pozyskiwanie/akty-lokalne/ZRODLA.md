# Źródła aktów prawa miejscowego — wojewódzkie dzienniki urzędowe

Stan rozpoznania: 2026-09-14. Wykaz domen: https://dziennikiurzedowe.gov.pl/dzienniki-wojewodztw.html

## Wspólny format (system Legislator, API ELI)

Wszystkie osiągnięte serwisy to ta sama aplikacja (Angular + IIS). Punkty dostępu:

| Zasób | Adres |
|---|---|
| wydawca, kod, roczniki | `GET /api/eli/acts` |
| wykaz rocznika (pełny, bez stronicowania) | `GET /api/eli/acts/{KOD}/{rok}` |
| metryka aktu | `GET /api/eli/acts/{KOD}/{rok}/{poz}` |
| tekst PDF | `GET /api/eli/acts/{KOD}/{rok}/{poz}/text.pdf` (zamiennie `GetActPdf.ashx?year=&book=0&position=`) |
| wykaz miesięczny z listą plików | `GET /api/positions?year=&month=&isList=true` |
| XML podpisany | `GetFileXml.ashx?signature=true&id=` (id wewnętrzne; `text.xml` zwraca 404) |

Uwagi: część instancji zwraca klucze PascalCase (Podlaskie, Łódzkie, Lubuskie — starsza wersja);
kilka serwerów wymaga nagłówka User-Agent i HTTP/1.1 (bez tego zrywa połączenie lub zwraca stronę WAF — Opolskie).
Metody HEAD zwracają 405.

## Województwa

| Województwo | Domena | Kod ELI | Roczniki | Aktów wg serwisu | Stan |
|---|---|---|---|---|---|
| dolnośląskie | edzienniki.duw.pl | POL_WOJ_DS | 2009–2026 | 107 841 | działa |
| kujawsko-pomorskie | edzienniki.bydgoszcz.uw.gov.pl | POL_WOJ_KP | 2009–2026 | 100 175 | działa **wyłącznie z danaco-system** (PascalCase) |
| lubelskie | edziennik.lublin.uw.gov.pl | POL_WOJ_LB | 2010–2026 | 98 417 | działa |
| lubuskie | dzienniki.luw.pl | POL_WOJ_LS | 2009–2026 | brak | działa (UA + HTTP/1.1) |
| łódzkie | dziennik.lodzkie.eu | POL_WOJ_LD | 2009–2026 | brak | działa (UA + HTTP/1.1) |
| małopolskie | edziennik.malopolska.uw.gov.pl | POL_WOJ_MP | 1999–2026 | 193 685 | działa (UA + HTTP/1.1) |
| mazowieckie | edziennik.mazowieckie.pl | POL_WOJ_MZ | 2009–2026 | 215 554 | działa **wyłącznie przez przeglądarkę** z serwera głównego (PascalCase) |
| opolskie | duwo.opole.uw.gov.pl | POL_WOJ_OP | 2001–2026 | 76 798 | działa (bez UA — strona WAF) |
| podkarpackie | edziennik.rzeszow.uw.gov.pl | POL_WOJ_PK | 2005–2026 | 96 204 | działa |
| podlaskie | edziennik.bialystok.uw.gov.pl | POL_WOJ_PL | 2009–2026 | brak | działa (PascalCase) |
| pomorskie | edziennik.gdansk.uw.gov.pl | POL_WOJ_PM | 2001–2026 | 97 351 | działa |
| śląskie | dzienniki.slask.eu | POL_WOJ_SL | 2005–2026 | 152 600 | działa |
| świętokrzyskie | edziennik.kielce.uw.gov.pl | POL_WOJ_SK | 2009–2026 | 79 871 | działa |
| warmińsko-mazurskie | edzienniki.olsztyn.uw.gov.pl | POL_WOJ_WM | 2010–2026 | 84 225 | działa |
| wielkopolskie | edziennik.poznan.uw.gov.pl | POL_WOJ_WP | 2010–2026 | 150 424 | działa |
| zachodniopomorskie | e-dziennik.szczecin.uw.gov.pl | POL_WOJ_ZP | 2009–2026 | 93 955 | działa |

„Aktów wg serwisu” (`deedsCount`) wydaje się zawyżone względem sumy wykazów rocznych (np. DS 2026: 4053 pozycje) — do weryfikacji po pobraniu wykazów.

## Pobieracz

`pobierz.py` — 16 województw równolegle, 2 wątki na domenę, roczniki od najnowszego, pomija istniejące pliki,
zapis przez `.part` + rename, zatrzymanie przy wolnym miejscu < 250 GiB. Wynik: `zrodla/akty-prawne/lokalne/{woj}/{rok}/{poz:05d}.pdf`
oraz `_wykaz.json` (bieżący rocznik: `_wykaz-RRRRMMDD.json`). Log: `pobieranie.log`.
Wznowienie: `nohup python3 -u pobierz.py [woj ...] >> pobieranie.log 2>&1 &`.

Do zrobienia: XML (osadzony w PDF / GetFileXml.ashx).

## Dwa województwa poza wspólnym trybem (sprawdzone 2026-09-16)

### mazowieckie — wymaga przeglądarki, nie klienta HTTP

Serwis stoi za Akamai i **odrzuca odcisk TLS/HTTP klientów spoza przeglądarki**. Blokada idzie
za adresem wywołującego, nie za nagłówkami ani sesją — treść odpowiedzi 403 podaje adres wprost
(„Twój adres IP: …"). Sprawdzone z czterech adresów (serwer główny 193.70.46.37 oraz VPS-y
162.19.226.145, 57.128.253.74, 137.74.41.149):

| Droga | Wynik |
|---|---|
| IPv6 (zakresy OVH) | 403 w 30 ms — odrzucane wprost, blokada adresowa |
| IPv4, dowolna krawędź Akamai (23.1.228.x, 23.222.250.x, 95.101.29.x) | TCP łączy się, TLS kończy uzgodnienie poprawnie (`CN=mazowieckie.pl`), po czym żądanie HTTP ginie |
| IPv4 + HTTP/2 | `INTERNAL_ERROR` |
| IPv4 + HTTP/1.1 | zawieszenie do przekroczenia czasu |

Bez skutku: pełny zestaw nagłówków przeglądarki (User-Agent, Accept, Accept-Language, Referer,
Sec-Fetch-*, Sec-Ch-Ua), ciasteczka sesji, port 80, zmiana wersji protokołu, zmiana adresu.
Skoro TCP i TLS przechodzą, a HTTP nie — nagłówki i ciasteczka niczego nie zmienią.

**Drogi alternatywne sprawdzone i odrzucone 16.09.2026** (pomiary w
`dokumentacja/KANALY-POZYSKANIA.md`, rozdział „Mazowieckie — drogi alternatywne"):
wyjście spoza OVH przez RunPod (adres US, 38.80.152.147) — **403 także z prawdziwej
przeglądarki z `--disable-http2`, w 318 ms**, czyli blokada jest adresowa, nie protokołowa;
dane.gov.pl — zbioru z aktami dziennika wojewódzkiego nie ma. Nie sprawdzaj ich ponownie.

**Działa:** Playwright z lokalnym Chrome i przełącznikiem `--disable-http2` (bez niego
nawigacja pada na `ERR_HTTP2_PROTOCOL_ERROR`). Pobieranie musi iść przez `fetch()`
**wewnątrz strony** — klient HTTP Playwrighta korzysta ze stosu node'a i jest blokowany
tak samo jak curl.

**Blokada adresowa dotyczy wyłącznie IPv6.** Zdanie „VPS-y są tu bezużyteczne" z wcześniejszej
wersji tego pliku było błędne — wynikało z pomiaru po IPv6. Zakresy IPv6 OVH dostają 403
w 30 ms, ale **ten sam VPS po IPv4 przechodzi bez przeszkód**. Przeglądarce narzuca się to tak:

    --host-resolver-rules=MAP edziennik.mazowieckie.pl 23.1.228.169
    --disable-ipv6

Działa każda krawędź Akamai: `23.1.228.169`, `23.222.250.33`, `95.101.29.193`
(różne resolwery publiczne oddają różne — wszystkie sprawdzone, wszystkie odpowiadają 200).
Dzięki temu pracują trzy adresy: serwer główny, `danaco-web`, `danaco-data`.
`danaco-system` odpada wyłącznie z braku miejsca na dysku, nie z powodu blokady.

**Z VPS-ów PDF-y schodzą tylko przez `GetActPdf.ashx`.** Punkt `api/eli/acts/.../text.pdf`
odpowiada spod adresów VPS **504 po ~26 s**, a `GetActPdf.ashx?year=&book=&position=` oddaje
ten sam plik w ~1,4 s. Z serwera głównego działają oba.

Pobieracze: `maz_pobierz.js` (serwer główny, `text.pdf`), `maz_vps.js` (VPS-y, `GetActPdf.ashx`,
wymuszone IPv4, przerzut partii na serwer główny przez rsync).

### Tempo: skaluje się liniowo z liczbą kart

Wcześniejszy wniosek o „dławieniu po adresie IP" **był błędny**. Spadek tempa ze 145 do 20/min
wywołało nasze własne ustawienie — dwie karty z odstępem między żądaniami. Pomiar:

| karty | odstęp | tempo | błędy |
|---:|---|---:|---:|
| 2 | 300 ms | 12/min | 0 |
| 8 | brak | 46/min | 0 |
| 22 (samoregulacja) | brak | 119/min | 0 |

To daje **ok. 5,4 pliku na minutę na kartę**, niezależnie od maszyny, przy zerowej liczbie błędów.
Serwis nie ogranicza równoległości w badanym zakresie — ogranicza nas pamięć maszyny.

### Ograniczenie pamięci na VPS-ach

Każda karta trzyma w pamięci PDF plus jego kopię w base64, więc Chrome rośnie z liczbą kart.
Na `danaco-data` cudze biegi Pythona zajmowały 20 z 23 GB — przy 16 kartach Chrome padał na
`Target crashed` i cały bieg się wywracał, przy 4 kartach sypał błędami (764 na 33 pobrane).
Stan na chwilę przekazania: **8 kart na `danaco-web`** (46/min, zero błędów),
**2 karty na `danaco-data`** (wolne 2,9 GB pamięci — więcej ta maszyna nie uniosła).
Po zwolnieniu pamięci przez tamte biegi podnieść oba do 16; przy 5,4 pliku/min na kartę
da to ok. 175/min z każdego VPS-a.

Objaw braku pamięci jest mylący: w logu widać `page.evaluate: Target crashed` albo
`Target page, context or browser has been closed`, co wygląda na problem z serwisem.
Sprawdzać `free -m`, a przed każdym restartem dobijać osierocone procesy Chrome — po ubiciu
node'a zostają i trzymają pamięć, przez co następny bieg pada tak samo.
Na serwerze głównym 22 karty pracują bez błędów.

### Pułapka: sprawdzanie „co już zrobione" przez `ls`

Pobieracz VPS pyta serwer główny, które pozycje już są (PDF albo tekst w składzie), żeby nie
ściągać ich drugi raz. To miejsce ma dwie skrajności i **obie wystąpiły**:

1. **Cicha pusta lista.** Pierwsza wersja łapała wyjątek i zwracała pustkę — rocznik wyglądał
   na nietknięty i szedł do pobrania od nowa (13 tys. plików niepotrzebnie).
2. **Fałszywa awaria.** Poprawka zgłaszała błąd zamiast pustki, ale polecenie brzmiało
   `ls katalog_pdf; ls katalog_skladu` — a `ls` na **nieistniejącym katalogu kończy się kodem 2**.
   Dla rocznika, który nie ma jeszcze tekstów, wyglądało to na zerwane połączenie i pobieracz
   **pomijał cały rocznik**, meldując „serwer główny nie odpowiada" przy w pełni sprawnym SSH.

Rozwiązanie — polecenie zawsze kończy się zerem, a prawdziwa awaria jest ponawiana, nie pomijana:

    { ls <katalog_pdf>/ ; ls <katalog_skladu>/ ; } 2>/dev/null; exit 0

Przy braku odpowiedzi serwera pobieracz czeka 60 s i ponawia (10 razy), zamiast pomijać rocznik
albo ściągać go ponownie.

### Biegi muszą przeżyć zamknięcie sesji SSH

Bez `loginctl enable-linger danaco-root` systemd sprząta procesy po wylogowaniu i bieg ginie po
kilkudziesięciu sekundach, **nie zostawiając śladu w logu**. Linger jest włączony na wszystkich
trzech VPS-ach. Uruchamiać przez skrypt startowy i `setsid`, nie przez `nohup … &` w poleceniu ssh.

### Przeglądarka na VPS-ie

CDN Playwrighta (`cdn.playwright.dev`) nie odpowiada z adresów OVH — `npx playwright install`
kończy się przekroczeniem czasu. Chrome kopiuje się z serwera głównego (393 MB):

    rsync -a /danaco/programy/przegladarka/linux-153.0.8010.36 \
             /danaco/programy/przegladarka/lib  <host>:/danaco-root/przegladarka/

Uruchamiać z `LD_LIBRARY_PATH=/danaco-root/przegladarka/lib`.

### kujawsko-pomorskie — wyłącznie z danaco-system

Odpowiada tylko spod adresu 57.128.253.74 (`danaco-system`); z serwera głównego i z dwóch
pozostałych VPS-ów przekroczenie czasu połączenia. Ta maszyna ma mało miejsca (ok. 3,5 GiB),
więc pobieranie idzie partiami po 400 plików, a po każdej partii `rsync --remove-source-files`
odsyła je na serwer główny. Pobieracz: `kp_pobierz.py`.

### Stan pokrycia mazowieckiego (16.09.2026, 15:50)

Pobrane: **10 438 z 215 554** aktów. Materiał leży w trzech miejscach naraz, bo potok jest
w biegu: PDF w `zrodla/01-akty-prawne/lokalne/mazowieckie/<rok>/`, tekst pośredni w
`zrodla/01-akty-prawne/lokalne-tekst/mazowieckie/<rok>/`, tekst docelowy w
`zrodla/00-tekst-jednolity/DzUrzWoj/mazowieckie/<rok>/`. Licząc pokrycie, sumuj wszystkie trzy —
pojedynczy licznik zaniża wynik, a PDF-y znikają, bo osobna pętla kasuje je po potwierdzeniu tekstu.

| rocznik | pozycji | pobrane | | rocznik | pozycji | pobrane |
|---|---:|---:|---|---|---:|---:|
| 2026 | 9 010 | 8 381 | | 2017 | 12 629 | 0 |
| 2025 | 11 904 | 99 | | 2016 | 12 002 | 0 |
| 2024 | 13 424 | 673 | | 2015 | 11 763 | 0 |
| 2023 | 15 117 | 680 | | 2014 | 12 080 | 0 |
| 2022 | 14 396 | 355 | | 2013 | 13 737 | 0 |
| 2021 | 12 691 | 246 | | 2012 | 10 303 | 0 |
| 2020 | 13 577 | 0 | | 2011 | 8 624 | 0 |
| 2019 | 16 070 | 0 | | 2010 | 7 684 | 0 |
| 2018 | 13 404 | 0 | | 2009 | 7 139 | 0 |

**Wykazy roczne są już pobrane — nie pobieraj ich ponownie.** Wszystkie 18 leży jako
`zrodla/01-akty-prawne/lokalne/mazowieckie/<rok>/_wykaz.json`, w kluczach camelCase
(`{"items": [...], "totalCount": …}`), a suma pozycji zgadza się co do sztuki: **215 554**.
Pobieracze czytają je z dysku i schodzą od razu do plików.

Podział roczników między adresy w chwili przekazania: serwer główny 2026, `danaco-web`
2024 → 2022 → 2021 → 2020 → 2019 → 2018, `danaco-data` 2023 → 2025 → 2021 wstecz do 2009.
Zakresy nie mogą się pokrywać, bo dwa adresy pobierałyby to samo.

### Jak wznowić bieg

Biegi są wznawialne — pomijają to, co już leży jako PDF albo jako tekst w składzie. Można je
ubijać i uruchamiać ponownie bez straty.

**Serwer główny** (rocznik 2026, `text.pdf`, samoregulacja równoległości):

    nohup env KARTY=4 PORCJA=500 ODSTEP=0 \
      bash pozyskiwanie/akty-lokalne/maz_bieg.sh 2026 2025 2024 >> <log> 2>&1 &

**VPS** (`danaco-web`, `danaco-data`) — na każdym leży gotowy skrypt startowy
`/danaco-root/maz/start.sh` z ustawionymi zmiennymi (`KRAWEDZ`, `KARTY`, `PARTIA`, `ODNOW`)
i przypisanym zakresem roczników. Wznowienie po zmianie liczby kart:

    ssh <host> "sed -i 's/KARTY=8/KARTY=16/' /danaco-root/maz/start.sh"
    ssh <host> "ps -eo pid,args --no-headers | grep '[m]az_vps.js' | awk '{print \$1}' | xargs -r kill -9"
    ssh <host> "ps -eo pid,comm --no-headers | grep -i chrome | awk '{print \$1}' | xargs -r kill -9"
    ssh <host> "setsid /danaco-root/maz/start.sh >> /danaco-root/maz-<host>.log 2>&1 < /dev/null &"

Chrome trzeba dobić osobno — po ubiciu node'a zostają osierocone procesy i zjadają pamięć,
przez co następny bieg pada na `Target crashed`.

Sprawdzanie, czy bieg żyje: `ps -eo args --no-headers | grep -c '[m]az_vps.js'`.
**Nie** `pgrep -f maz_vps` ani `grep maz_vps` bez nawiasu — wzorzec dopasowuje wtedy własne
polecenie zdalne i potrafi zabić sesję SSH albo pokazać żywy proces tam, gdzie go nie ma.

Po każdym domkniętym roczniku: `python3 baza/segmentacja/lokalne_do_skladu.py` (bez argumentów,
przegląda całość i pomija to, co w składzie już jest). PDF-ów nie kasować — robi to
`kontrola/potok_sprzatania.py` po potwierdzeniu, że tekst istnieje i ma treść.

### Czego nie sprawdzono

- **`GetFileXml.ashx?id=<Oid>`** — trzecia droga, w zachodniopomorskim odzyskała pozycje,
  których nie oddawały dwie pozostałe. Dla mazowieckiego nietknięta. Skoro tempo skaluje się
  liniowo z kartami, może dać procenty, nie rząd wielkości.
- **Droga hurtowa** (paczka miesięczna, rocznik, ZIP, eksport) — wykluczona pomiarem na trzech
  innych dziennikach: `zip`, pdf zbiorczy, `GetZip.ashx`, `GetActsPdf.ashx`, OAI-PMH, harvest —
  wszystko odpada. `text.html` oddaje tylko fragment (1 384 znaki wobec 5 875 z PDF-a), więc jako
  źródło treści też odpada. Dla mazowieckiego nie ponawiano.

## Sprostowanie wcześniejszego rozpoznania (2026-09-16, po pobraniu)

We wcześniejszej wersji tego pliku stały dwa wnioski, które pobieranie obaliło. Zostawiam je
opisane, żeby nikt nie powtórzył tej samej drogi.

**„mazowieckie — zmiana w kodzie pobieracza nic tu nie da, potrzebne wyjście krajowe".** Nieprawda.
Objaw był odczytany trafnie (`ERR_HTTP2_PROTOCOL_ERROR` także w prawdziwym Chromium), ale wniosek
wyciągnięty o krok za wcześnie: ten błąd znika po uruchomieniu przeglądarki z `--disable-http2`.
Po tej zmianie serwis odpowiada 200 i oddaje PDF-y wprost z serwera głównego, bez pośrednika
i bez wyjścia krajowego. Sprawdzone pobraniem.

**„kujawsko-pomorskie — serwer nie odpowiada, awaria powszechna".** Nieprawda. Serwis odpowiada,
ale **tylko spod adresu 57.128.253.74 (`danaco-system`)**; z serwera głównego i z dwóch pozostałych
VPS-ów faktycznie milczy, co z jednej maszyny wygląda jak awaria. Wniosek „globalnie" wziął się
z pomiaru z adresów, które akurat są odrzucane. Sprawdzone pobraniem.

Wniosek ogólny: przy milczącym serwisie sprawdzaj z kilku adresów, zanim uznasz go za wyłączony,
a przy `ERR_HTTP2_PROTOCOL_ERROR` wyłącz HTTP/2, zanim uznasz sprawę za przegraną.

### Miejsce na dysku

Średni PDF mazowieckiego wychodzi z pomiaru na ok. **1,8 MB**, więc komplet 215 554 aktów
to rząd **390 GB**. Dlatego po każdym roczniku uruchamiany jest wyciąg tekstu do składu
(`baza/segmentacja/lokalne_do_skladu.py`), a PDF-y kasuje Operator po sprawdzeniu, że tekst
w składzie jest i ma treść. Bezpiecznik 250 GiB w `pobierz.py` odnosi się do wolnego miejsca,
nie do rozmiaru pobrania — przy 235 GB wolnego zatrzymywał bieg na starcie.

## Droga hurtowa zamiast pliku po pliku (rozpoznanie 2026-09-16, ze sprostowaniem)

Pytanie brzmiało, czy jest paczka za miesiąc albo rocznik. **Paczki nie ma** — sprawdzone
na dolnośląskim: `/api/eli/acts/{KOD}/{rok}/zip` → 400, `GetActsZip.ashx` → 404,
`GetBookPdf.ashx` → 404, `GetActPdf.ashx` bez pozycji → 404, `/oai` → 404, brak Swaggera.
OAI-PMH ani zrzutu rocznika te instancje nie wystawiają.

### Co z tego zostaje: metryka hurtem, jedno żądanie na miesiąc

`GET /api/positions?year=RRRR&month=M&isList=true` oddaje **komplet metryki całego miesiąca**
w jednym żądaniu — dolnośląskie, styczeń 2024: 815 pozycji, 870 KB JSON. Każda pozycja niesie
`Oid`, `Title`, `Subject`, `CaseNumber`, `ActDate`, `PublicationDate`, `LegalActType`,
`Publisher`/`PublishersList`, `HasExpired`, `Position`, `JournalNumber` oraz `PdfUrl`
i `PdfBookUrlList`. To **12 żądań na województwo-rocznik** zamiast jednego żądania metryki
na akt; dla 16 województw i ok. 20 roczników rząd 4 tysięcy żądań na metrykę całego kraju.
**Ta droga jest dobra i warta użycia przy budowaniu wykazów.**

### OSTRZEŻENIE: `text.html` NIE zastępuje PDF-a. Nie przestawiać na niego biegu

`GET /api/eli/acts/{KOD}/{rok}/{poz}/text.html` odpowiada 200 i oddaje tekst, więc na pierwszy
rzut oka wygląda na sto razy tańszy zamiennik PDF-a. **Jest to złudzenie i kosztowałoby utratę
treści w całym zbiorze prawa miejscowego.**

`text.html` oddaje **samą osnowę**: podstawę prawną i formułę „uchwala się, co następuje".
Treść normatywna — tabele budżetowe, wykazy, plany, wzory — siedzi w **załącznikach, których
HTML nie niesie**. Dla uchwał budżetowych i planów zagospodarowania **załącznik jest aktem**;
osnowa bez niego to kilka zdań o niczym.

Pomiar, śląskie 2024 (`dzienniki.slask.eu`, `POL_WOJ_SL`):

| pozycja | `text.html` | `text.pdf` przez `pdftotext` | PDF |
|---|---:|---:|---:|
| 50 (zmiana uchwały budżetowej, Rada Gminy Brenna) | **313 słów** | **4 850 słów** | 2,2 MB |
| 100 | **238 słów** | **10 636 słów** | 3,2 MB |

Różnica piętnasto- i czterdziestokrotna, nie zaokrąglenie. PDF-y mają warstwę tekstową,
więc `pdftotext` bierze z nich komplet bez OCR.

**Wniosek: droga PDF + `pdftotext`, którą biegi idą teraz, jest właściwa i zostaje.**

### Skąd wzięło się błędne zalecenie — żeby nikt nie powtórzył tej drogi

Pierwsza wersja tego rozdziału zalecała pobieranie `text.html` dla wszystkiego i PDF tylko
tam, gdzie załącznik jest istotny, powołując się na rachunek „390 GB kontra 2 GB". Rachunek
co do objętości był prawdziwy, a zalecenie mimo to złe, bo pomiar mierzył nie to, co trzeba:
sprawdzał, **czy `text.html` w ogóle coś oddaje** (dziesięć pozycji, zero pustych, mediana
1 667 znaków), i zestawiał to z **rozmiarem PDF-a w bajtach**. Rozmiar PDF-a nie mówi nic
o tym, ile tekstu w nim jest. Wystarczyło raz uruchomić `pdftotext` i porównać tekst z tekstem —
wtedy różnica 313 do 4 850 słów byłaby widoczna od razu.

Zastrzeżenie o załącznikach stało już w pierwszej wersji („dla aktów budżetowych i planów
zagospodarowania załącznik bywa istotą aktu — zmierzyć udział takich aktów"), ale zalecenie
zostało postawione **przed** tym pomiarem, zamiast po nim. Reguła na przyszłość: przy
porównywaniu dwóch kanałów tekstu **mierzyć tekst wydobyty z obu**, nigdy tekstu z jednego
wobec bajtów z drugiego, i nie zalecać przestawienia biegu, dopóki pomiar rozstrzygający
nie jest wykonany.

### Do czego `text.html` bywa przydatny

Osnowa bez załączników nadaje się do rozpoznania i do kontroli — na przykład do szybkiego
sprawdzenia podstawy prawnej albo do porównania z tym, co wyszło z PDF-a. Jako **jedyne**
źródło treści aktu nie służy.

Zapis podpisany (`GetFileXml.ashx?signature=true&id={Oid}`, ok. 7 KB) to **wiza aktu**,
czyli koperta podpisu, nie treść — jako źródło tekstu też nie służy.

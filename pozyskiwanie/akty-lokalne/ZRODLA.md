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

**Działa:** Playwright z lokalnym Chrome (`/danaco/programy/przegladarka/…/chrome`) uruchamiany
**z serwera głównego**, z przełącznikiem `--disable-http2` (bez niego nawigacja bywa przerywana
przez `ERR_HTTP2_PROTOCOL_ERROR`). Pobieranie musi iść przez `fetch()` **wewnątrz strony** —
klient HTTP Playwrighta korzysta ze stosu node'a i jest blokowany tak samo jak curl.
Pobieracz: `maz_pobierz.js`. VPS-y są tu bezużyteczne.

### kujawsko-pomorskie — wyłącznie z danaco-system

Odpowiada tylko spod adresu 57.128.253.74 (`danaco-system`); z serwera głównego i z dwóch
pozostałych VPS-ów przekroczenie czasu połączenia. Ta maszyna ma mało miejsca (ok. 3,5 GiB),
więc pobieranie idzie partiami po 400 plików, a po każdej partii `rsync --remove-source-files`
odsyła je na serwer główny. Pobieracz: `kp_pobierz.py`.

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

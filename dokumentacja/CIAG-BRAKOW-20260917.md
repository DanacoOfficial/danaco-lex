# Ciąg braków do dociągnięcia — stan 17.09.2026

Wykaz jest zleceniem dla biegu dociągowego. Każda pozycja ma źródło, miarę braku
i miejsce zapisu **na naszym serwerze**. Nic nie może zostawać po stronie usługi
zewnętrznej ani w pamięci sesji: pobrana paczka ma być zapisana na dysk, zanim
ruszy następna, a bieg ma być wznawialny po zerwaniu.

## Stan bazy

| Zbiór | U nas |
|---|---|
| Akty krajowe (Dz.U., M.P.) | 164 434 |
| Prawo miejscowe | 1 679 270 |
| Akty UE | 108 209 |
| Dzienniki resortowe | 28 409 |
| Akty samorządu zawodowego | 11 420 |
| Interpretacje podatkowe | 29 176 (wykaz 2022–2026: 130 749) |
| Orzeczenia | 2 871 304, w tym 10 713 bez treści |
| Piśmiennictwo | 106 publikacji |
| Wzory pism | 92 |

## Pozycje do dociągnięcia

1. **Interpretacje podatkowe (Eureka, mf.gov.pl)** — brak 101 573 z wykazu
   2022–2026; wykaz wydawcy sięga 198 254, LEX ma około 537 tys. **Punkt API
   przestał odpowiadać** (przekroczenie czasu na `/api/public/v1/*`, strona WWW
   odpowiada 200). Do rozstrzygnięcia: odstęp, godziny nocne, nagłówki, droga
   przez stronę WWW zamiast API.
   Zapis: `zrodla/90-poza-baza/interpretacje/interpretacje-eureka/dokumenty/<rok>/`.

2. **Orzecznictwo TSUE i Sądu UE (CELLAR)** — 102 803 sygnatur CELEX sektora 6
   ma polską wersję, u nas 18 019. Bieg trwa (`dzienniki/tsue-cellar.log`).
   Zapis: `zrodla/orzeczenia/tsue-cellar/`.

3. **Dzienniki resortowe** — około 44 tys. pozycji poniżej wykazów wydawców
   (27 publikatorów). Zapis: `zrodla/01-akty-prawne/dzienniki-resortowe-*`.

4. **Prawo miejscowe, województwo mazowieckie** — około 136 tys. pozycji;
   wydawca dławi ruch, bieg łagodny `baza/robocze/mazowieckie-lagodny.sh`.

5. **Organy podatkowe i administracyjne** — izby skarbowe, Krajowa Informacja
   Skarbowa, wojewodowie, regionalne izby obrachunkowe, samorządowe kolegia
   odwoławcze. Brak rozpoznanego kanału maszynowego — do ustalenia.

6. **Orzeczenia bez treści** — 10 713 wierszy ma metrykę bez dokumentu.
   Do dociągnięcia z portali orzeczeń albo do oznaczenia jako niedostępne.

7. **Prawo UE bez polskiego tekstu** — 7 300 sygnatur CELEX, dla których CELLAR
   oddaje 404 we wszystkich trzech postaciach. Sprawdzone ręcznie: zasób nie
   istnieje pod tą sygnaturą. Do ustalenia: postać skonsolidowana ma w CELLAR
   inny identyfikator niż CELEX z przyrostkiem daty.

8. **Piśmiennictwo** — 106 publikacji to ślad; źródła otwarte (repozytoria
   uczelniane, CEON, Biblioteka Nauki) nie były przeglądane.

## Reguły biegu

- Zapis atomowy: plik tymczasowy i przemianowanie; gotowy plik pomijany.
- Każdy bieg pisze dziennik do `dzienniki/<nazwa>.log` i wznawia się po zerwaniu.
- Żadnego kasowania i przepisywania tabel na żywej bazie; wpisy addytywne
  z rejestrem cofnięcia w `naprawy.*`.
- Dławienie po stronie wydawcy nie jest powodem do zaprzestania — zwalniamy
  tempo i wracamy, nie rezygnujemy.

---

## Rozstrzygnięcia biegu dociągowego — 17.09.2026

### 7. Prawo UE bez polskiego tekstu — zamknięte

Przyczyna 404 ustalona. Punkt `/resource/celex/<CELEX>` z nagłówkiem
`Accept-Language: pol` nie rozwiązuje się dla postaci skonsolidowanych, sprostowań
i umów sektora 2, ponieważ CELLAR trzyma polską postać pod własnym identyfikatorem
wyrażenia i postaci (`cellar/<uuid>.<nr>.<nr>`), a nie pod sygnaturą CELEX. Drogę
otwiera zapytanie SPARQL do `publications.europa.eu/webapi/rdf/sparql` po
`cdm:resource_legal_id_celex`; treść bierzemy spod identyfikatora postaci, a postać
wieloczęściowa oddaje 300 Multiple Choice z wykazem pozycji `DOC_n`.

Pobieracz: `pozyskiwanie/eurlex/dociag_ue_sparql.py`, pętla
`baza/robocze/petla-ue-sparql.sh`, dziennik `dzienniki/ue-sparql-dociag.log`,
wykaz wyników `zrodla/01-akty-prawne/eurlex-wykazy/_wynik-dociagu-sparql.tsv`.

Wynik na całym wykazie 7 296 sygnatur:

| rozstrzygnięcie | pozycji |
|---|---:|
| pobrano polski tekst | 65 |
| wyrażenie polskie bez żadnej postaci (decyzje koncentracyjne `3....M....`, akty akcesyjne) | 6 084 |
| wyłącznie postać `print` — zasób istnieje tylko w papierze | 1 064 |
| postać cyfrowa jest, ale to skan bez warstwy tekstowej | 52 |

Sprawdzone osobno: dla decyzji koncentracyjnych CELLAR deklaruje wyrażenie
polskie, ale nie wiąże z nim żadnej postaci — treści po polsku nie ma. Pozostałe
7 200 pozycji to brak po stronie wydawcy, nie brak naszego biegu.

### 6. Orzeczenia bez treści — dwie drogi, obie uruchomione

10 713 wierszy rozkłada się tak: Portal Orzeczeń 5 512, wyciąg starej bazy
4 291 (SN, SA, SO), HUDOC 897, SN 2024–2026 13.

Portal Orzeczeń: wiersze nie niosą identyfikatora portalowego, wiąże je z Portalem
para (sygnatura, data orzeczenia) z indeksu miesięcznego na dysku. Pobieracz
`pozyskiwanie/portal-ms/dociag_bez_tresci.py`, dziennik
`dzienniki/orzeczenia-bez-tresci.log`. Wynik: 368 pozycji pobranych, 5 144 z
odpowiedzią 404 na punkcie treści przy poprawnej metryce — Portal nie opublikował
uzasadnienia.

Druga droga dla tych 5 144: SAOS wydaje pełny tekst części z nich. Pobieracz
`pozyskiwanie/portal-ms/dociag_saos.py`, pętla
`baza/robocze/petla-orzeczenia-saos.sh`, dziennik `dzienniki/orzeczenia-saos.log`.
Na próbie 25 pozycji SAOS oddał 14 pełnych tekstów.

Z wyciągu starej bazy i HUDOC (5 201 pozycji) **4 260 pokryto z własnego dysku** —
indeks Portalu, `sn/`, `sn-p2-uzupelnienia/` i `etpcz-hudoc/` już te treści miały,
trzeba było tylko zbudować wiązanie po sygnaturze i dacie. ETPCz domknięte w całości:
brakujące 165 to sprawy zakomunikowane i decyzje, dla których HUDOC nie prowadzi wersji
polskiej (142 angielskie, 23 francuskie — język odnotowany przy każdej pozycji).

Pozostałe 767 pozycji SN i SA zmierza do wyniku „niedostępne u wydawcy", i to
sprawdzone, a nie przyjęte: SAOS buduje indeksy poprawnie, ale naszych sygnatur w nich
nie ma, a baza orzeczeń sn.pl jest wyborem, nie pełnym repertorium — 41 % naszych braków
to izba karna (KK, KKN), 34 % stare orzeczenia cywilne (CK, CKN), których ta baza nie
publikuje.

Trzy rzeczy o wydawcach, warte zapamiętania: `api.saos.org.pl` nie istnieje już w DNS
(działa `www.saos.org.pl/api`); wyszukiwarka HUDOC `app/query/results` oddaje dziś 404,
choć punkt pobierania treści po itemid działa; zapory obu serwisów reagują odwrotnie na
podpis przeglądarki — HUDOC odrzuca własny podpis i wymaga `Mozilla/5.0`, SAOS odrzuca
`Mozilla/5.0` i przepuszcza domyślny podpis urllib. SAOS dławi powyżej trzech
równoległych żądań: przy ośmiu wątkach bieg idzie wolniej niż przy trzech.

### 1. Eureka — punkt API milczy, bieg czeka

Od około 05:00 dnia 17.09.2026 `/api/public/v1/*` nie odpowiada: połączenie TLS
dochodzi, żądanie zostaje wysłane, serwer nie oddaje nic. Strona WWW tego samego
hosta odpowiada 200 w 0,1 s. Nagłówki przeglądarkowe, ciasteczko ze strony WWW,
HTTP/1.1 i HTTP/2 nie zmieniają nic. Droga przez stronę WWW nie istnieje —
`/informacje/podglad/<id>` oddaje samą skorupę aplikacji, treść i tak idzie z tego
samego punktu API. Zbioru nie ma też na `dane.gov.pl`.

Wniosek: nie ma innej drogi niż ten punkt; trzeba go doczekać. Stoi na to bieg
łagodny — jedno połączenie z podtrzymaniem, jeden wątek, odstęp sekundowy,
oczekiwanie na powrót punktu zamiast porzucenia:
`pozyskiwanie/interpretacje-2022/pobierz_eureka_lagodny.py`, pętla
`baza/robocze/petla-eureka-lagodna.sh`, dziennik `dzienniki/eureka-lagodna.log`.
Do pobrania 97 695 pozycji; bieg ruszy sam, gdy wydawca wróci.

### 3. Dzienniki resortowe — miara braku była fałszywa

Około 44 tys. to luka historyczna, nie luka pobrania. Wydawcy nie wystawiają już
roczników sprzed uruchomienia bieżącej platformy: `api/eli/acts` MZ, KNF i UKE
zaczynają w 2012, MSWiA w 2015, UOKiK w 2021, rejestr gov.pl MS w 2018, MF w 2021.
Kanał zeszytowy, pod który napisano `pobierz_zeszyty.py`, jest dziś pusty —
`api/positions?year=2011&month=1&isList=true` oddaje `"Positions":[]`.

Twarda różnica wykazów wydawców wobec dysku, policzona 17.09.2026 trybem
`--roznica` dodanym do `pobierz.py` i `pobierz_govpl.py`, to **54 pozycje**, nie
tysiąc — wykaz `zrodla/01-akty-prawne/dzienniki-resortowe-wykazy/_roznica-20260917.tsv`.
Z tych 54 pobrało się 5; reszta jest niepobieralna po stronie wydawcy: metryka ELI
deklaruje `textPDF: true` i `textHTML: true`, ale `text.html` oddaje 302 na
`404_notfound`, a `text.pdf` 406 przy każdym nagłówku Accept (GDDKiA 26, KGP 17).

Trzy publikatory odcinają nasz adres: CBA (`edu.cba.gov.pl` milczy z tego serwera —
zostaje droga przez danaco-system, 314 pozycji), GUS (`dziennikigus.stat.gov.pl`
przyjmuje połączenie i nie odpowiada) oraz GUM, który odcina po serii pobrań —
stąd pętla z długim ostygnięciem `baza/robocze/petla-resortowe-gum.sh`.

Archiwum MF na Liferayu odpada: portlet biblioteki dokumentów nie renderuje się
serwerowo, w HTML-u nie ma ani jednego odsyłacza do dokumentu. Internet Archive
odpowiada, ale trzyma wyłącznie publikatory, które i tak mamy — roczników sprzed
uruchomienia platform tam nie ma, więc 44 tys. tą drogą nie wróci.

### 5. Organy podatkowe i administracyjne — kanały rozpoznane

| grupa | kanał |
|---|---|
| KIS, interpretacje indywidualne | wyłącznie Eureka; `sip.mf.gov.pl` nie odpowiada, na `dane.gov.pl` zbioru nie ma |
| KIS i MF, interpretacje ogólne | rejestr gov.pl, `pageId=20389907`, 41 pozycji wśród 746 |
| wojewodowie, rozstrzygnięcia nadzorcze | `POST /api/SearchLegalAct` na dziennikach wojewódzkich, filtr rodzaju; zmierzone 39 854 na 14 hostach, całość rzędu 50 tys. |
| RIO, uchwały kolegiów | ten sam punkt z filtrem po wydawcy (kilkanaście tysięcy) oraz BIP-y izb na platformie BIPv2 |
| izby administracji skarbowej | brak kanału maszynowego — decyzje odwoławcze nie są publikowane |
| SKO | brak kanału maszynowego — 49 kolegiów publikuje wyłącznie sprawozdania |

### 8. Piśmiennictwo — z 106 pozycji na wykaz rzędu 46 tysięcy

Otwarte kanały rozpoznane i uruchomione: Biblioteka Nauki (`POST bibliotekanauki.pl/api/search`,
38 883 kandydatów z dyscyplin „nauki prawne" i „prawo kanoniczne"), CEON przez OAI-PMH
(`open.icm.edu.pl/server/oai/request`, 3 173 kandydatów prawniczych), DOAJ
(68 polskich czasopism prawniczych), repozytoria uczelniane RUJ, AMUR i UŁ.

Brane są wyłącznie materiały na licencjach Creative Commons, CC0 i w domenie publicznej;
licencja stoi przy każdej pozycji, a czego licencji ustalić się nie da, tego nie bierzemy —
tak odpadło 1 616 rekordów prawniczych z repozytoriów i 88 z Biblioteki Nauki mimo
znacznika otwartości. Zbiór: `zrodla/06-komentarze/otwarte/`.

Dwa ograniczenia po stronie wydawców. **CEON nie odda pełnych tekstów maszynowo** —
pobranie pliku, także przez REST, wraca stroną z CAPTCHĄ; to zabezpieczenie dostępu,
więc go nie obchodzimy. Z CEON-u zostaje 3 173 pozycji samych metadanych z ustaloną
licencją; pełne teksty stamtąd wymagałyby zgody wydawcy. **RUJ odciął nasz adres** —
nie odpowiada nawet na `verb=Identify`, więc to nie dławienie do przeczekania; 158
pobranych partii i znacznik wznowienia leżą na dysku, podejście za dzień czy dwa
dociągnie od miejsca przerwania. AMUR i Repozytorium UŁ pobierają się bez przeszkód.

### 5a. Rozstrzygnięcia nadzorcze wojewodów i uchwały kolegiów RIO — pobieranie ruszyło

Kanał: `POST /api/SearchLegalAct` na dziennikach wojewódzkich, z zapasowym wykazem ELI
rocznika. Pobieracz `pozyskiwanie/nadzorcze-rio/`, pętla `baza/robocze/petla-nadzorcze.sh`,
dzienniki `dzienniki/nadzorcze-grupa*.log` i `dzienniki/rio-*.log`.

Trzy pułapki, których rozpoznanie nie pokazało, a które przesądzają o poprawności biegu:
`PageNumber` jest ignorowane (serwis zawsze oddaje 500 najnowszych pozycji — zbiór trzeba
ciąć polem `Year`); część wydawców przyjmuje filtry i je ignoruje, oddając całą bazę, więc
odpowiedź trzeba sprawdzać rocznikiem i rodzajem; śląskie dla starszych roczników nie wydaje
pliku pojedynczego aktu, tylko całą księgę dziennika — naiwne pobieranie dałoby około 165 GB
duplikatów.

Wynik: **40 083 rozstrzygnięcia nadzorcze z wykazu 40 097** (15 wojewodów, brak 14)
oraz **15 914 uchwał kolegiów RIO z wykazu 15 931** (16 izb, brak 17) — razem blisko
56 tysięcy dokumentów. Treść w przeważającej
części w HTML, bez potrzeby OCR; 687 pozycji nadzorczych i 389 RIO przyszło jako księgi
dziennika do rozcięcia w obróbce.

To zbiór, którego w bazie nie było wcale.

Mazowieckie pominięte celowo — pracuje tam osobny bieg.

**Kujawsko-pomorskie to jedyna realna luka w obu działach.** Nazwa rozwiązuje się na
`46.239.139.132`, ale ani port 443, ani 80 nie przyjmuje połączenia — pakiety padają bez
odpowiedzi. To zapora albo blokada naszego adresu, nie odmowa 403, jaką wskazywało
rozpoznanie; pobieracz nie ma tu czego naprawić, to sprawa do zgłoszenia wydawcy.

Kanału B dla RIO (BIP-y izb) nie budowano po sprawdzeniu w przeglądarce: strona artykułu
jest skorupą renderowaną u klienta, treści uchwały w HTML-u nie ma, a jedyne wywołanie
`bip-api` przy wejściu dotyczy okruszków nawigacyjnych. Wzorzec z rozpoznania z adresem
załącznika w wstrzykniętym JSON-ie może dotyczyć wyłącznie układu lubelsko-gdańskiego
z rocznymi zbiorami PDF. Kanał A daje ten sam materiał czyściej.

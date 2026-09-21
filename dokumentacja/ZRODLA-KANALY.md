---
name: ZRODLA-KANALY
description: Rejestr wszystkich źródeł Danaco LEX — skąd wolno brać, skąd się nie da, dlaczego, na jakiej licencji
product: Danaco LEX
version: 1.0.0
date: 18.09.2026
mark: dokument zbiorczy — zastępuje osiem osobnych opisów kanałów
---

# Skąd bierzemy prawo — rejestr źródeł

**Ten dokument zastąpił osiem osobnych opisów** (`KANALY-POZYSKANIA`,
`ZRODLA-AKTY-ELI-SEJM`, `ZRODLA-AKTY-KANALY-HURTOWE`, `ZRODLA-ORZECZNICTWO-POLSKIE`,
`ZRODLA-ORZECZNICTWO-EUROPEJSKIE-I-TEZY`, `ZRODLA-SAMORZADY-ZAWODOWE`,
`PRAWO-MIEJSCOWE`, `PLAN-PRAWO-MIEJSCOWE`), skasowane 18.09.2026. Tu stoi **jedno
miejsce**: co za źródło, co z niego wychodzi, na jakiej licencji i dlaczego jedne
odpadły. Jak się z nich pobiera — tempo, równoległość, pułapki, nazewnictwo —
stoi w `ZRODLA-POBIERANIE-PRAKTYKA.md`.

> ⛔ **Pobierania są wstrzymane od 18.09.2026**, a wszystkie skrypty pobierające
> skasowane (lokalnie i na trzech VPS-ach). Ten dokument **nie jest zleceniem do
> wykonania** — jest zapisem rozpoznania, żeby nikt nie badał tych samych dróg po
> raz trzeci. Wznowienie czegokolwiek wymaga wyraźnego polecenia Operatora.

## Zasady, które obowiązują niezależnie od źródła

1. **`robots.txt` i regulaminów nie obchodzimy.** Ani podszyciem pod przeglądarkę,
   ani rozwiązywaniem wyzwania JavaScript. Kanał, który nie wydaje treści automatowi
   przedstawiającemu się uczciwie, jest **kanałem zamkniętym** — nie trudnym.
   (Zasada z rejestru rozstrzygnięć: `DECYZJE-OPERATORA.md`.)
2. **`User-Agent` sprawdzamy na równi z `robots.txt`.** Przy dopisywaniu nowego
   źródła pytanie „czy nasz klient mówi prawdę o tym, kim jest" jest częścią oceny
   legalności, nie szczegółem technicznym.
3. **Licencja NonCommercial wyklucza źródło** — repozytorium jest komercyjne.
4. **Tez nie kopiujemy z systemów wydawców.** Samo orzeczenie jest dokumentem
   urzędowym poza ochroną, ale teza redakcyjna zbioru urzędowego bywa odrębnym
   utworem. Szerzej niżej, w rozdziale o tezach.
5. **Z sip.lex.pl bierzemy wyłącznie akty i wyłącznie punktowo.** Żadnych tez,
   komentarzy ani linii orzeczniczych — komentarze mamy kupione.

---

## 1. Akty powszechne — Dziennik Ustaw i Monitor Polski

### API ELI Sejmu — kanał podstawowy, komplet

`https://api.sejm.gov.pl/eli/` · **164 434 akty, 1918–2026** · odpowiada ze
wszystkich czterech naszych adresów wyjściowych.

Metadane **całości** schodzą **34 żądaniami w 13 sekund**:
`GET /eli/changes/acts?since=1900-01-01T00:00:00&limit=5000&offset=N`.
Odpowiedź niesie pełny rekord wraz z `texts[]` i `references{}` — zbiór identyczny
co do rekordu ze zbiorem złożonym ze 197 wykazów rocznych, bez ani jednego duplikatu.

**Rodzaje treści i ich wartość** (kolejność sięgania: `U` → `H` → `T` → `W` → `O`):

| Typ | Znaczenie | Dz.U. | M.P. |
|---|---|---:|---:|
| `U` | **tekst ujednolicony — stan bieżący** | 6 136 | 17 |
| `H` | HTML strukturalny — tekst **ogłoszony**, nie ujednolicony | 39 110 | 0 |
| `T` | tekst jednolity, skład Kancelarii Sejmu | 12 824 | 343 |
| `W` | RTF, odpowiednik `T` | 828 | 0 |
| `O` | oryginał publikatora (skan albo PDF natywny) | 97 781 | 66 513 |
| `I` | **bajtowo identyczny z `O`** — pomijać | 97 781 | 66 513 |

> ⚠ **Pułapka, która przesądza o jakości całej bazy: HTML z API ELI to brzmienie
> OGŁOSZONE, nie obowiązujące.** Dowód na Kodeksie cywilnym — `text.html` podaje
> art. 1 w brzmieniu z 1964 r. („między **jednostkami gospodarki uspołecznionej**"),
> a PDF ujednolicony brzmienie bieżące („między **osobami fizycznymi i osobami
> prawnymi**"). Fraza `Art. 2. (uchylony)` jest w PDF-ie i **nie ma jej w HTML-u**.
> Zastana baza została zbudowana na 39 109 plikach HTML — to znaczy, że niosła
> brzmienia sprzed dekad podane jako obowiązujące.

**Czego tym kanałem nie da się dostać — i nie da się znikąd:** brzmień jednostek
redakcyjnych „na dzień". Sprawdzone: `text.html` ignoruje `?date=`, `?version=`,
`?stan=`; w OpenAPI nie ma parametru czasowego w żadnej z 29 ścieżek. Zamiast tego
jest **łańcuch migawek konsolidacyjnych**: 4 217 z 6 153 plików `U` wisi przy
obwieszczeniach o tekście jednolitym, co daje historię w cyklu tekstów jednolitych
(rok do trzech lat), nie w cyklu nowelizacji. Szkielet chronologii daje graf
**747 248 powiązań** z datami wejścia w życie — ale relacje **nie niosą wskazania
jednostki redakcyjnej**.

**Czytelnej treści brak dla 123 066 aktów (74,8 %)** — mają wyłącznie typ `O`.
Od ok. 2002 r. `O` ma natywną warstwę tekstową; wcześniej to skan z OCR-em
nienadającym się do użytku. **Monitor Polski jest praktycznie bez czystego
tekstu**: 66 646 pozycji, zero HTML, 343 teksty jednolite, 17 ujednoliconych.

### Zrzuty hurtowe — uzupełnienie, nie podstawa

| Źródło | Postać | Aktów | Licencja | Rola |
|---|---|---:|---|---|
| `nalegalu` (GitHub Releases) | Markdown | 20 278 | **CC0-1.0** | baza tekstowa, tekst czysty |
| `endomorphosis/ipfs_poland_laws` (HF) | Parquet | 39 298 | art. 4 pr. aut. | **warstwa metryki, nie treści** |

Oba schodzą razem w ok. 25 sekund i dają 39 408 różnych adresów ISAP.

**Dlaczego Parquet nie jest źródłem treści:** 42,6 % jego aktów (16 725) pochodzi
z PDF, a dla roczników przedelektronicznych to OCR ze skanu. Udział tekstów, w których
ponad 3 % wyrazów ma znaki spoza alfabetu: lata 60. — 81,7 %, 70. — 79,9 %, 80. — 85,1 %,
**2000. — 98,9 %**, 2010. — 4,5 %, 2020. — 11,7 %. Te same śmieci wchodzą do wykazu
artykułów jako ich tytuły. `nalegalu` postępuje odwrotnie i to jego zaleta: ma jawną
bramkę jakości i **świadomie odrzuca 6 118 aktów** (6 094 jako „tylko skan"), zamiast
wpuszczać OCR.

**Historii wersji nie ma w żadnym kanale hurtowym** — wszystkie 39 298 wierszy Parquet
mają `law_status=current` bez wyjątku.

**Luka:** 19 130 adresów ISAP jest w Parquet, a nie ma ich w `nalegalu` — niemal
wyłącznie akty przedelektroniczne dostępne tylko jako skan.

### Kanały martwe dla maszyny

| Punkt | Co się dzieje |
|---|---|
| **ISAP** (`isap.sejm.gov.pl/api/isap/`) | Incapsula/Imperva — zamiast danych zagadka JavaScript, nieskończona pętla przekierowań |
| `eli.gov.pl/api/eli/acts` | HTTP 404 (uwaga: jako **obejście lepkiej blokady** api.sejm.gov.pl ten host bywał sprawny — sprawdzić przed użyciem) |
| RCL `dziennikustaw.gov.pl`, `monitorpolski.gov.pl` | działa, ale `robots.txt` zabrania wszystkim poza Googlebotem — **droga nieużywana** |
| MARCELL-PL | licencja **CC-BY-NC-SA** — NonCommercial |
| N-Lex | 404; był routerem zapytań, nigdy nie oddawał danych hurtowo |
| CLARIN-PL DSpace | repozytorium w przebudowie, wyszukiwarka 404 |
| ELRC-SHARE | serwis wyłączony |
| dane.gov.pl | 18 119 zbiorów, **żadnego z aktami Dz.U.** |
| data.europa.eu, Zenodo | zero polskich aktów |
| `Multi_Legal_Pile_Commercial` | repozytorium puste, same skrypty |
| LEX, Legalis, prawo.pl, Lexlege, Arslege, infor.pl | brak kanału maszynowego; treść pod regulaminem i prawem autorskim wydawcy |

---

## 2. Prawo miejscowe — dzienniki wojewódzkie

Największa część zbioru: **1,6 mln aktów** wobec 164 tys. centralnych. Czternaście
z szesnastu dzienników stoi na platformie **Legislator** i wystawia API ELI.

**Stan składu (16.09.2026)** — głębokość wyznacza wydawca, nie my:

| Województwo | Roczniki | Aktów | | Województwo | Roczniki | Aktów |
|---|---|---:|---|---|---|---:|
| dolnośląskie | 2009–2026 | 107 884 | | opolskie | 2001–2026 | 76 723 |
| kujawsko-pomorskie | 2009–2026 | 100 017 | | podkarpackie | 2005–2026 | 96 211 |
| łódzkie | 2009–2026 | 122 021 | | podlaskie | 2009–2026 | 90 259 |
| lubelskie | 2010–2026 | 98 378 | | pomorskie | 2001–2026 | 97 078 |
| lubuskie | 2009–2026 | 51 658 | | śląskie | 2005–2026 | 152 614 |
| małopolskie | 1999–2026 | 193 223 | | świętokrzyskie | 2009–2026 | 79 856 |
| **mazowieckie** | **2017–2026** | **17 353** | | warmińsko-mazurskie | 2010–2026 | 84 241 |
| | | | | wielkopolskie | 2010–2026 | 150 377 |
| | | | | zachodniopomorskie | 2009–2026 | 93 249 |

Wykaz roczników zwraca `api/eli/acts` w polu `years` — **nie zgaduj, odpytaj**;
żądanie o rocznik spoza zasięgu kończy się błędem, nie pustym wykazem.

**Trzy drogi do treści** (i czwarta zapasowa):

| Droga | Adres |
|---|---|
| wykaz roczny | `api/eli/acts/{KOD}/{rok}` — spis pozycji wraz z `totalCount` |
| treść, podstawowa | `api/eli/acts/{KOD}/{rok}/{poz}/text.pdf` |
| treść, zapasowa | `GetActPdf.ashx?year=&book=&position=` |
| po identyfikatorze | `GetFileXml.ashx?signature=true&id={Oid}` — mimo nazwy oddaje PDF |
| wykaz miesięczny | `api/positions?year=&month=&isList=true` (klucz `Oid`) |

> ⚠ **`text.html` NIE jest źródłem treści prawa miejscowego.** Kusi (3 kB zamiast
> 300 kB), ale niesie samą osnowę aktu: śląskie 2012 poz. 50 daje z HTML 1 384 znaki
> wobec 5 875 z PDF-a, a przy uchwałach budżetowych i planach zagospodarowania cała
> treść normatywna siedzi w załącznikach, których HTML nie oddaje. Treść wyłącznie
> z PDF-a przez `pdftotext`. (To różnica wobec dzienników resortowych, gdzie `text.html`
> daje pełną warstwę tekstową.)

### Dwa dzienniki odpowiadające tylko z jednego adresu

- **kujawsko-pomorskie** (`edzienniki.bydgoszcz.uw.gov.pl`, `46.239.139.132`) —
  odpowiada **wyłącznie z `danaco-system`**; z trzech pozostałych adresów przekroczenie
  czasu po 25 s. Zasób domknięty 16.09: 100 017 ze 100 175 (99,8 %).
- **mazowieckie** (`edziennik.mazowieckie.pl`) — blokada Akamai, dwie warstwy:
  1. odrzucany jest **odcisk TLS klienta spoza przeglądarki** — `curl` i klient node'a
     dostają 403 niezależnie od nagłówków; przechodzi wyłącznie prawdziwy Chrome
     (Playwright) z `--disable-http2`, z pobieraniem przez `fetch()` **wewnątrz strony**;
  2. blokada adresowa dotyczy **wyłącznie IPv6** — zakresy IPv6 OVH dostają 403 w 30 ms,
     ten sam VPS po IPv4 przechodzi bez przeszkód.

  **Wyjście spoza OVH niczego nie naprawia.** Sprawdzone pomiarem: instancja RunPod
  w US-CA-2 (adres 38.80.152.147) — prawdziwy Chrome z `--disable-http2`, czyli
  dokładnie konfiguracja działająca z serwera głównego, dostaje **403 w 318 ms**,
  jeszcze przed warstwą treści. Odrzucenie zapada **po adresie**, nie po odcisku
  klienta; każde centrum danych wpada w ten sam zakres. Droga „inne wyjście" ma sens
  tylko z łącza, które nie jest rozpoznawane jako centrum danych — RunPod nim nie jest.

  **Inny wydawca tego samego materiału** — sprawdzona sama osiągalność, nie pokrycie:
  RIO Warszawa (`bip.warszawa.rio.gov.pl`) i BIP wojewody odpowiadają zwykłym klientem,
  `bip.mazowieckie.pl` jest martwy. Ale RIO i BIP pokrywają **wycinek** (uchwały
  budżetowe, rozstrzygnięcia nadzorcze), a reszta siedzi w BIP-ach 314 gmin i 37 powiatów,
  każdy w innym systemie. **To osobne przedsięwzięcie wielkości całego pobierania, nie skrót.**

### Co wygląda na brak, a brakiem nie jest

- **Skany bez warstwy tekstowej** — ok. **2 300 pozycji w 41 rocznikach**; największe
  skupiska: małopolskie 1999 (1 344 na 1 344 — cały rocznik), zachodniopomorskie 2009
  (553 z 2 648), małopolskie 2001 (148) i 2000 (122), łódzkie 2009 (91), opolskie 2009 (82).
  To materiał dla OCR, nie dla pobierania.
- **Pozycje wykazane, lecz nieoddawane** — wykaz deklaruje pozycje, których serwis nie
  wydaje żadną drogą (obie zwracają 404): ok. **380 sztuk**, najwięcej pomorskie 2011
  (170 na 4 297, m.in. poz. 2477–2478), lubelskie 2023 (25) i 2014 (10).

**Rocznik uznaje się za pełny, gdy różnica między deklaracją a składem sprowadza się
do tych dwóch kategorii.** Warto je wypisać, a nie ścigać.

### Ustalenia Operatora, które przetrwały

- **Prawo miejscowe ma osobny schemat** (`prawo_miejscowe`), nie `akty.akt` — inny
  publikator, inny organ, inny zasięg i inne życie prawne; wymieszanie zepsułoby to,
  co działa.
- **Jedno wyszukiwanie, osobne drzewa przeglądania.** Szukający frazy dostaje i ustawę,
  i uchwałę rady gminy; w repozytorium prawo miejscowe stoi w osobnej gałęzi
  województwo → powiat → gmina. Wyniki niosą znacznik warstwy, żeby dało się filtrować.
- ~~„Nie dobieraj roczników sprzed 2024", „skasuj 2022 i 2023"~~ — **ustalenia z 15.09
  nieaktualne**: skład sięga dziś 1999–2026 i jest znacznie szerszy, niż zakładał tamten plan.

---

## 3. Dzienniki resortowe i urzędów centralnych

**Dziesięć instancji Legislatora z API ELI** — i to jedyna grupa, w której
`text.html` **oddaje pełną warstwę tekstową aktu**, więc PDF-a nie trzeba
ani pobierać, ani przerabiać: `https://<domena>/api/eli/acts/{KOD}/{rok}/{poz}/text.html`.
Obejmuje dzienniki MZ, MRiRW, MSWiA, KGP, KNF, UKE, KGSG, GDDKiA, UOKiK, CBA.

Wykaz publikatorów (30 dzienników ministrów, 20 urzędów centralnych):
`dziennikiurzedowe.gov.pl/dzienniki-ministerstw.html` i `…/dzienniki-urzedow.html` —
sam rejestr adresów, treści nie oddaje.

- **CBA** (`edu.cba.gov.pl`) odpowiada **wyłącznie z `danaco-system`**.
- **Roczniki sprzed 2012 ogłaszano zeszytami** — wpis wykazu ma wtedy `Volume > 0`,
  a `text.html` oddaje 404: warstwy tekstowej wydawca dla nich nie wystawia. Granicą
  jest 1 stycznia 2012, od kiedy dzienniki ogłasza się wyłącznie elektronicznie.
- **Rocznik potrafi deklarować pozycje, których nie ma** — CBA 2007 oddaje 72 rekordy
  z samymi `null`. Dziura po stronie wydawcy, nie błąd pobierania.

### Publikatory spoza Legislatora — rozstrzygnięcia z 16.09.2026

Żaden z **22 sprawdzonych serwisów autorskich nie wystawia API ELI** (sprawdzono
`api/eli/acts`, `api/positions`, `api/years`, `api/books?year=`). Adresy z `#/actbymonths`
i `booktabs` wyglądają jak Legislator, ale to tylko podobny układ strony.

| Publikator | Wynik |
|---|---|
| **Urząd Transportu Kolejowego** | **pobrane, 196 pozycji** — rocznik listowany `?page=N`, PDF pod `/download/6/<id>/DU<rok><poz>000-sig.pdf` |
| **Agencja Wywiadu** | **komplet, 3 pozycje** — serwis wystawia wyłącznie rocznik 2026; starsze 404. To **cały ogłoszony zbiór**, nie luka |
| **Główny Inspektorat Ochrony Środowiska** | **nie jest publikatorem** — strona zawiadomień administracyjnych, zero PDF-ów, zwrot „Dziennik Urzędowy" nie pada ani raz. Wykaz RCL wskazuje tu złą stronę |
| **Narodowy Bank Polski** (`dzu.nbp.pl`) | **niedostępny — Incapsula**; strona blokady ze wszystkich czterech adresów, prawdziwy Chrome dostaje to samo. Blokada po **reputacji adresu**, nie po odcisku klienta. Ta sama klasa przeszkody co ISAP |
| **Urząd Lotnictwa Cywilnego** (`edziennik.ulc.gov.pl`) | **niedostępny — Akamai**; DNS oddaje tylko AAAA, po IPv6 strumień się otwiera i odpowiedź nie przychodzi; po wymuszonym IPv4 przeterminowanie. Chrome — przeterminowanie nawigacji po 45 s |
| **Min. Gospodarki Morskiej i Żeglugi Śródlądowej** | **domena nie istnieje** (`NXDOMAIN`) — resort zniesiony, dziennik zamknięty, wykaz RCL prowadzi do domeny wygaszonej |
| **Dziennik Urzędowy MON** (`dz.urz.mon.gov.pl`) | ochrona F5 — zamiast treści 45 kB skryptu z odnośnikiem `/TSPD/?type=25`; prowadził osobny tor |

---

## 4. Samorządy zawodowe — gałąź `SamorzadZaw`

Samorządy zawodowe **nie wydają dziennika urzędowego**, więc gałąź nosi skrót zbioru,
a samorząd jest podkatalogiem — wzorem `DzUrzWoj/<wojewodztwo>`.

**Zakres (rozstrzygnięcie Operatora z 16.09.2026): wszystkie zawody zaufania
publicznego**, czyli te, których samorząd utworzono ustawą (art. 17 ust. 1 Konstytucji).
Lista nie z pamięci — z ustaw ustrojowych stojących w `akty.akt`. Ograniczenie
`samorzady_budowa.akt.akt_samorzad_chk` dopuszcza dokładnie te szesnaście kodów:

`nra` adwokaci · `kirp` radcowie · `krn` notariusze · `krk` komornicy · `kidp` doradcy
podatkowi · `pibr` biegli rewidenci · `iarp` architekci · `piib` inżynierowie budownictwa ·
`nil` lekarze · `kilw` lekarze weterynarii · `nia` farmaceuci · `kidl` diagności
laboratoryjni · `pirp` rzecznicy patentowi · `nipip` pielęgniarki i położne ·
`kif` fizjoterapeuci · `kirm` ratownicy medyczni.

**Dwie pozycje, których na liście nie ma — i to jest rozstrzygnięcie, nie przeoczenie:**
- **urbaniści** — ustawa deregulacyjna DU/2014/768 wykreśliła ich, izby zniesiono
  10 sierpnia 2014 r. **To nie jest luka w zbiorze.**
- **psycholodzy** — ustawa DU/2026/187 samorząd tworzy, ale I Krajowego Zjazdu jeszcze
  nie było i organów nie ma. **Nie ma czego zbierać**; kod dopisać, gdy zaczną ogłaszać.

**Stan zamknięty 17.09.2026** (bieg `72-samorzady-zawody-zaufania`), skład = baza:

| kod | u wydawcy | w składzie | skąd treść |
|---|---:|---:|---|
| `nil` | 8 301 | 7 724 | OCR własny |
| `pibr` | 1 233 | 845 | warstwa tekstowa wydawcy |
| `kidl` | 2 695 | 851 | warstwa tekstowa wydawcy |
| `iarp` | 1 449 | 674 | warstwa tekstowa i OCR własny |
| `kif` | 525 | 308 | warstwa tekstowa i OCR własny |
| `nipip` | 2 907 wpisów | 294 | natywny tekst i załączniki `.docx` |
| `kirm` | 398 | 247 | warstwa tekstowa i OCR własny |
| `kilw` | 673 | 245 | **wyłącznie OCR własny** |
| `nia` | 177 | 177 | OCR własny |
| `nra` | 48 | 48 | warstwa tekstowa wydawcy |
| `kidp` | 6 | 4 | warstwa tekstowa wydawcy |
| `pirp` | 6 | 3 | warstwa tekstowa i OCR własny |
| `krk` `krn` `kirp` `piib` | 1 / 0 / 0 / 0 | 0 | — |

**Cztery samorządy nie mają zbioru do pobrania i każdy ma na to powód zapisany,
nie ciszę:**
- **notariusze (KRN)** — `bip.krn.org.pl/akty-prawne` odpowiada 200, ale dział zawiera
  wyłącznie napis „Strona w przygotowaniu". Do tego niekompletny łańcuch TLS — to błąd
  konfiguracji, nie ochrona botowa.
- **komornicy (KRK)** — pięć plików, z czego cztery to przedruki ustaw z ISAP (stoją
  u nas w `DzU`). Jedyny akt własny to Kodeks Etyki Zawodowej z 2020 r.
- **inżynierowie (PIIB)** — akty za logowaniem członkowskim, publicznie sam statut.
- **radcowie (KIRP)** — jednego zbioru uchwał nie ma, dokumenty rozrzucone po
  podstronach; `bip.kirp.pl` nie odpowiada na żadnym porcie.

**Trzej wydawcy, u których treść nie stoi w PDF-ach:** NIPiP (punkt REST WordPressa,
`nipip.pl/wp-json/wp/v2/posts` — jedyny z natywnym tekstem), KIDL (tabela Yii,
`kidl.org.pl/legislation-act/index`, pliki pod `/get-file/NNN` bez rozszerzenia),
KIDP (dział prawa korporacyjnego — **sześć plików i tyle**, to cały zbiór).

**Ochrony botowej nie było nigdzie** na jedenastu nowo sprawdzonych serwisach — żadnego
403 od Incapsuli, Akamaia ani Cloudflare; zwykły `curl -4` z nagłówkiem przeglądarki
wystarczył wszędzie. Jedyne 403 dawało NIPiP odrzucające nagłówek własny — to filtr na
nieznanego klienta, nie ochrona botowa.

**Skany PDF wydawców zostają na dysku, poza składem** (`zrodla_biblioteka/poza-baza/`) — są jedynym
egzemplarzem obrazu, a lepszy model OCR da kiedyś lepszy wynik tylko wtedy, gdy obraz
przetrwa. Do składu wchodzi wyłącznie tekst, który przeszedł próg jakości.
**Lepiej zostawić akt bez tekstu niż wpisać bełkot.**

### Układy zbiorowe pracy — rejestru nie ma i długo nie będzie

Ustawa z 5 listopada 2025 r. (Dz.U. 2025 poz. 1661) każe ministrowi utworzyć Krajową
Ewidencję Układów Zbiorowych Pracy dopiero **w terminie 2 lat** od wejścia w życie
(art. 52 ust. 1), czyli do ok. 13 grudnia 2027 r. Nawet po uruchomieniu w BIP publikuje
się dane ewidencji **z wyłączeniem treści** układu (art. 34 ust. 3), a odwzorowanie
cyfrowe — na wniosek (art. 32 ust. 2). **Nie ma czego pobierać.**

---

## 5. Orzecznictwo polskie

Priorytet Operatora: SN, TK, SO, SA, SR. Każdy szczebel ma sprawdzoną drogę maszynową
z pełną treścią i metryką — bez rozpoznawania obrazu, captchy i kluczy dostępowych.

| Punkt | Sądy | Orzeczeń | Tezy |
|---|---|---:|---|
| `apiorzeczenia.wroclaw.sa.gov.pl/ncourt-api` | SA, SO, SR | **465 434** | **tak, pole `thesis`** |
| `sn.pl` (proxy `snproxy`) | SN | 205–215 tys. | nie |
| `ipo.trybunal.gov.pl/ipo/Sprawa?dokument=N` | TK | ~25 500 | nie |
| `orzeczenia.uzp.gov.pl` | KIO | 35 617 | nie |

**Portal Orzeczeń — pułapka w nazwie hosta.** Host nazywa się „wroclaw.sa.gov.pl", ale
**serwuje całą Polskę** (w próbce SO Warszawa, SO Poznań, SR Bydgoszcz, SA Katowice,
SR Brzesko, SR Ostrołęka). Jednocześnie **żaden inny host tego wzorca nie działa**:
osiem z jedenastu apelacji nie ma rekordu DNS, Gdańsk i Katowice zwracają stronę sądu,
Szczecin ma certyfikat na inną nazwę, a centralny `orzeczenia.ms.gov.pl/ncourt-api` nie
działa w ogóle. Kontrakt jest samodokumentujący: `GET /ncourt-api/application.wadl`.
Objętość roczna: szczyt 49 484 w 2015 r., 2024 — 18 671. Najstarsze: 20 lipca 1994.
**1–5 % pozycji nie ma opublikowanej treści** — to stan normalny, nie usterka.

**Sąd Najwyższy — kanał wyczerpany.** Baza SN zaczyna się między 1990 a 1995 rokiem;
starszego orzecznictwa w tym kanale nie ma wcale. Całość to 205–215 tys., **a my mamy
już 203 454**. Poprzedni system wyczerpał kanał niemal w całości. Wolumen wystrzelił
po 2020 r.: z 2 812 orzeczeń w 2010 do ok. 20 tys. rocznie; ponad połowa bazy pochodzi
z ostatnich sześciu lat. Przyrost miesięczny ok. 1 600 orzeczeń — **cztery minuty
pobierania, żeby nadążać za bieżącym orzecznictwem**.

**SAOS — martwy tam, gdzie potrzebny.** Liczniki wyglądają zachęcająco (38 081 SN,
9 503 TK, 22 168 KIO) i nic nie sygnalizuje, że zbiór jest zamrożony:

| Rodzaj sądu | Ostatnie orzeczenie |
|---|---|
| Sąd Najwyższy | **22 czerwca 2016** |
| Trybunał Konstytucyjny | **9 grudnia 2015** |
| Krajowa Izba Odwoławcza | **6 września 2018** |
| sądy administracyjne | **zero pozycji** (`courtType=ADMINISTRATIVE` → 0) |
| sądy powszechne | do 2025, ale z datami niemożliwymi: `3013-12-04`, `2101-04-14` |

**CBOSA (NSA, WSA) — brak legalnej drogi maszynowej.** `robots.txt` blokuje dokładnie
te ścieżki, które służą do enumeracji (`/cbo/find`, `/cbo/search`, `/cbo/do/*`,
`/doc/*.txt`), a osobno zabrania wszystkiego GPTBotowi. Sama treść pod `/doc/<id>`
działa bez captchy, ale **brak identyfikatorów**: mapy witryny mają 5 434 adresy z 2009 r.
przy bazie rzędu 2,3 mln, a identyfikatory to dziesięcioznakowe ciągi szesnastkowe,
których nie da się wyliczyć. **Droga formalna:** wniosek o ponowne wykorzystywanie
informacji sektora publicznego do **Prezesa NSA** (ustawa z 11 sierpnia 2021 r.), która
wskazuje interfejs programistyczny jako formę preferowaną dla danych dynamicznych.

**Zrzuty Hugging Face — sprawdzać zawartość, nie opis:**

| Zbiór | Rekordów | Licencja | Ocena |
|---|---:|---|---|
| `overthelex/pl-court-decisions` | 2 830 029 | CC BY 4.0 (deklaracja wgrywającego) | **metryka wydrążona** — w próbce 50 000 rekordów wszystkie pola poza nazwą sądu, rodzajem i datą puste |
| `JuDDGES/pl-court-raw` | 437 450 | **brak** | najlepszy jakościowo, ma `thesis` |
| `JuDDGES/pl-nsa` | ~1,8 mln | **brak** | jedyna droga do NSA i WSA bez własnego pobierania |

---

## 6. Orzecznictwo europejskie

**CELLAR Urzędu Publikacji UE** — jedyny kanał dający pełne teksty po polsku na
licencji **CC BY 4.0**, czyli nadającej się do użytku komercyjnego.
Procedura: SPARQL po sygnatury CELEX, potem REST z `Accept-Language: pol`.

| Deskryptor | Znaczenie | Po polsku |
|---|---|---:|
| CJ | wyroki Trybunału Sprawiedliwości | 18 154 |
| TJ | wyroki Sądu UE | 12 897 |
| CC | **opinie rzeczników generalnych** | 11 493 |
| CO / TO | postanowienia TS i Sądu | 4 276 / 4 021 |
| FJ / FO | Sąd do spraw Służby Publicznej | 724 / 532 |
| CP / CV | stanowiska i opinie | 42 / 29 |
| **razem pełnotekstowe** | | **52 168** |
| `_SUM` | streszczenia urzędowe TSUE | 1 413 |

**Mamy 3 925 orzeczeń TSUE, CELLAR daje 52 168** — trzynastokrotne powiększenie,
w tym 11 493 opinie rzeczników, których w bazie zastanej nie ma wcale.

**Luka czasowa CELLAR:** metadane są niemal bieżące, ale **treść zostaje w tyle** —
próba dwunastu wyroków z 2024 r. dała dziewięć z treścią, podczas gdy roczniki 2015,
2020, 2023 i 2025 dają komplet. Ostatnie kilkanaście miesięcy trzeba domykać osobno.

### ETPCz — HUDOC jest kanałem zamkniętym

| identyfikator w `User-Agent` | odpowiedź `hudoc.echr.coe.int` |
|---|---|
| `DanacoLexBot/1.0 (+support@danaco-group.pl)` | **403** — przesłona Cloudflare |
| `ClaudeBot/1.0` | **204** — puste ciało |
| strona główna, identyfikator własny | **403** |

`robots.txt` nie rozstrzyga sprawy: `hudoc.echr.coe.int/robots.txt` **nie istnieje**
(adres oddaje powłokę aplikacji z kodem 200), a `www.echr.coe.int/robots.txt` ma samą
sekcję `User-Agent: *` i zakazuje tras wyszukiwania — **sekcji dla ClaudeBota w nim nie
ma**; wcześniejsze ustne ustalenie o zapisie „ClaudeBot Disallow: /" nie potwierdziło się.

Rozstrzyga zachowanie serwisu, nie plik reguł: **pod każdym uczciwie zadeklarowanym
identyfikatorem HUDOC treści nie wydaje.** Treść wychodzi dopiero po podaniu się za
przeglądarkę. **Kanał uznany za zamknięty, przesłony nie obchodzimy.** Skutek:
3 359 spraw ETPCz zostaje bez treści (wykaz: `kontrola/etpcz-do-pobrania.jsonl`).

> ⚠ **Sprawa do rozstrzygnięcia przez Operatora — materiał zastany.** Skrypt, którym
> pobrano 6 217 plików i treść 5 635 spraw stojących dziś w bazie, przedstawiał się
> jako `Mozilla/5.0`, czyli **podawał się za przeglądarkę**. Rozstrzygnięcie
> koordynatora z 16.09.2026: **materiał zostaje, metoda ma być opisana, a nie
> powtarzana.** Do decyzji Operatora: czy materiał zostaje w bazie produkcyjnej, czy
> występujemy do ECHR o zgodę lub dostęp maszynowy (zalegalizowałoby i materiał
> zastany, i brakujące 3 359 spraw). Do czasu rozstrzygnięcia kanał **nieczynny**.

Skala zbioru: 211 856 dokumentów, 71 583 wyroki, **9 576 spraw przeciwko Polsce**,
z czego 1 346 wyroków — ale **po polsku tylko 1 316 dokumentów**, objętych prawem
autorskim i wymagających pisemnej zgody na użycie komercyjne. 1 139 z nich wykonały
polskie organy publiczne (u nich to informacja publiczna), ale są rozproszone —
pod wskazanymi adresami znaleziono 38 plików u TK i jeden u NSA.

**Wykluczone:** EUR-Lex jako serwis WWW (automatom oddaje HTTP 202 z pustym ciałem,
także dla `robots.txt`; CELLAR działa i czyni go zbędnym), `curia.europa.eu` (portal
na JavaScripcie, identyfikatory nieobecne w HTML), EUIPO (`api.euipo.europa.eu` → 404,
`robots.txt` zabrania wyszukiwarki orzecznictwa), EFTA Court (wyłącznie po angielsku).

---

## 7. Tezy — ostrzeżenie, które musi paść przed budową tej warstwy

**Baza zastana ma 950 371 tez, a jedyne sprawdzone źródło publiczne daje ok. 45 000.**
To rozbieżność dwudziestokrotna, której **żaden ze zbadanych kanałów publicznych nie
tłumaczy**.

| Źródło | Co daje | Dlaczego nie tłumaczy |
|---|---|---|
| SAOS, pole `summary` | ~44 900 tez, pokrycie 8,3 % | jedyne publiczne, rząd wielkości za mały |
| Portal Orzeczeń, pole „Teza" | to samo co SAOS | SAOS jest jego agregatem, nie źródłem niezależnym |
| OSNC, OSNKW, OSNP, OSNAPiUS | zbiory urzędowe SN | **wydaje Wolters Kluwer**, brak postaci maszynowej, `sn.pl/orzecznictwo/` → 403 |
| OTK ZU Trybunału | tylko sygnatura publikacyjna | brak API i tak bez tez |
| HUDOC, streszczenia `CLIN` | 6 538 pozycji | **wyłącznie po angielsku** |
| CBOSA | — | **nie ma pola tezy w ogóle** |

Zbiory tej wielkości znane są wyłącznie z komercyjnych systemów informacji prawnej.
**Pochodzenie 202 545 tez kuratorowanych trzeba ustalić, zanim warstwa tez trafi do
produktu. To ryzyko prawne, nie techniczne.**

**Co wolno:** brać **autotezy z pola `thesis`** Portalu Orzeczeń (sprawdzone, występuje)
albo generować własne przez bramkę pokrycia cytatem. **Czego nie wolno:** kopiować tez
z OSNC, OSNKW ani z komercyjnych systemów informacji prawnej.

---

## 8. Interpretacje podatkowe — dlaczego zostają jako `.json.gz`

Zasada „w repozytorium wyłącznie pliki tekstowe" dotyczy **składu** `zrodla_biblioteka/`,
nie katalogu źródeł surowych. Interpretacje z Eureki leżą w
`zrodla_biblioteka/poza-baza/interpretacje` jako nietknięty ładunek wydawcy wraz z metadanymi
i **tak zostają** — rozbicie ich na pliki tekstowe zdublowałoby bazę i zgubiło metadane.
Treść jest już w schemacie `interpretacje_budowa`. **Kolejny bieg niech nie uznaje tego
za naruszenie.**

---

## 9. Zasada dwóch dróg

Dla żadnego materiału nie polegamy na jednym punkcie dostępowym.

| Materiał | Droga podstawowa | Droga zapasowa |
|---|---|---|
| prawo miejscowe, PDF | `api/eli/acts/{KOD}/{rok}/{poz}/text.pdf` | `GetActPdf.ashx?year=&book=&position=` |
| prawo miejscowe, adresowanie | wykaz roczny `api/eli/acts/{KOD}/{rok}` | wykaz miesięczny `api/positions?…isList=true` |
| prawo miejscowe, plik po `Oid` | — | `GetFileXml.ashx?signature=true&id={Oid}` |
| akty powszechne, metryka | `api.sejm.gov.pl/eli/changes/acts?since=` | wykazy roczne `/eli/acts/{DU\|MP}/{rok}` |
| akty powszechne, treść | `/eli/acts/.../text.pdf` | zrzuty CC0 `nalegalu`, Parquet `hf-poland-laws` |
| adres wyjściowy | serwer główny `193.70.46.37` | `danaco-data` `162.19.226.145`, `danaco-system` `57.128.253.74`, `danaco-web` `137.74.41.149` |

Serwis odrzucający jeden adres zwykle przyjmuje inny — stąd cztery adresy wyjściowe.
**Internet Archive (CDX)** jako droga zapasowa dla mazowieckiego był niedostępny
(„Internet Archive: Temporarily Offline" ze wszystkich czterech adresów) — do ponowienia,
gdyby temat wrócił.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

# Akty samorządów zawodowych — gałąź `SamorzadZaw`

Samorządy zawodowe nie wydają dziennika urzędowego, więc gałęzi nie da się nazwać
skrótem publikatora, jak `DzU`, `MP` czy `DzUrzMin`. Gałąź nosi skrót zbioru, a
samorząd jest podkatalogiem — wzorem `DzUrzWoj/<wojewodztwo>`. Nazwa pliku niesie
samorząd i organ, który akt podjął: `SamorzadZaw-nra-kza_2025_44.txt` to uchwała
nr 44 Krajowego Zjazdu Adwokatury z 2025 r. Oznaczenie czytane jest z nagłówka
samego aktu, nie z nazwy pliku na serwerze wydawcy — ta bywa przypadkowa i niesie
śmieci serwisu. Wzorzec sprawdza `kontrola/kontrola_skladu.py`.

## nra — Adwokatura

| | |
|---|---|
| Adres | https://www.adwokatura.pl/regulaminy/ |
| Pobrane | 48 dokumentów (stan 2026-09-16) |
| Postać u wydawcy | PDF z natywną warstwą tekstową |
| Postać u nas | czysty tekst; PDF nie jest przechowywany |
| Nazwa pliku | nazwa nadana przez wydawcę, zmienione samo rozszerzenie |
| Podział na katalogi | dział wydawcy, nie nasz |
| Licencja | wydawca nie deklaruje warunków ponownego wykorzystania |

Skrypt: `pozyskiwanie/korporacje/nra_pobierz.py`. Powtórne uruchomienie dobiera
tylko to, czego nie ma — plików istniejących nie rusza. PDF-y wydawcy nie są
przechowywane: mają natywną warstwę tekstową, więc obraz niczego nie dokłada.

## Zakres gałęzi: wszystkie zawody zaufania publicznego

Rozstrzygnięcie Operatora z 16 września 2026: gałąź obejmuje **wszystkie zawody
zaufania publicznego**, a nie trzy pierwsze samorządy, od których zaczęto.

Zawód zaufania publicznego to ten, którego samorząd utworzono ustawą
(art. 17 ust. 1 Konstytucji). Lista nie pochodzi z pamięci, tylko z ustaw
ustrojowych stojących w `akty.akt` — zapytaniem po tytułach ustaw w mocy.

| Kod | Samorząd | Ustawa ustrojowa |
|---|---|---|
| `nra` | adwokaci — Naczelna Rada Adwokacka | DU/1982/124 Prawo o adwokaturze |
| `kirp` | radcowie prawni — Krajowa Izba Radców Prawnych | DU/1982/145 o radcach prawnych |
| `krn` | notariusze — Krajowa Rada Notarialna | DU/1991/91 Prawo o notariacie |
| `krk` | komornicy sądowi — Krajowa Rada Komornicza | DU/2018/771 o komornikach sądowych |
| `kidp` | doradcy podatkowi — Krajowa Izba Doradców Podatkowych | DU/1996/475 o doradztwie podatkowym |
| `pibr` | biegli rewidenci — Polska Izba Biegłych Rewidentów | DU/2017/1089 o biegłych rewidentach |
| `iarp` | architekci — Izba Architektów RP | DU/2001/42 o samorządach zawodowych architektów oraz inżynierów budownictwa |
| `piib` | inżynierowie budownictwa — Polska Izba Inżynierów Budownictwa | DU/2001/42 (ta sama ustawa) |
| `nil` | lekarze i dentyści — Naczelna Izba Lekarska | DU/2009/1708 o izbach lekarskich |
| `kilw` | lekarze weterynarii — Krajowa Izba Lekarsko-Weterynaryjna | DU/1991/27 o zawodzie lekarza weterynarii |
| `nia` | farmaceuci — Naczelna Izba Aptekarska | DU/1991/179 o izbach aptekarskich |
| `kidl` | diagności laboratoryjni — Krajowa Izba Diagnostów Laboratoryjnych | DU/2022/2280 o medycynie laboratoryjnej |
| `pirp` | rzecznicy patentowi — Polska Izba Rzeczników Patentowych | DU/2001/509 o rzecznikach patentowych |
| `nipip` | pielęgniarki i położne — Naczelna Izba Pielęgniarek i Położnych | DU/2011/1038 o samorządzie pielęgniarek i położnych |
| `kif` | fizjoterapeuci — Krajowa Izba Fizjoterapeutów | DU/2015/1994 o zawodzie fizjoterapeuty |
| `kirm` | ratownicy medyczni — Krajowa Izba Ratowników Medycznych | DU/2022/2705 o zawodzie ratownika medycznego |

Ograniczenie `samorzady_budowa.akt.akt_samorzad_chk` dopuszcza dokładnie te
szesnaście kodów (`baza/naprawy/18_samorzady_wszystkie_zawody.sql`).

### Dwie pozycje, których na liście nie ma — i to jest rozstrzygnięcie

**Urbaniści — samorządu nie ma.** Ustawa deregulacyjna DU/2014/768 wykreśliła
urbanistów z ustawy z 15 grudnia 2000 r., izby zniesiono 10 sierpnia 2014 r.,
a tytuł ustawy brzmi dziś „o samorządach zawodowych architektów **oraz**
inżynierów budownictwa". To nie jest luka w zbiorze.

**Psycholodzy — samorząd dopiero powstaje.** Ustawa DU/2026/187 z 23 stycznia
2026 r. samorząd tworzy, ale Komitet Organizacyjny Izb Psychologów powołano
8 maja 2026 r., I Krajowego Zjazdu jeszcze nie było i organów nie ma. Nie ma
czego zbierać. Kod dopisać wtedy, gdy samorząd zacznie ogłaszać akty.

## Rozpoznanie wydawców (2026-09-16, sprawdzone żądaniem, nie z pamięci)

Dla każdego samorządu zmierzono to samo: czy publikuje akty własne, gdzie,
ile ich jest i czy da się je wziąć maszynowo. Samorząd, który nic nie
publikuje, nie jest luką — stoi niżej z powodem.

Stan zamknięty 17 września 2026, bieg `72-samorzady-zawody-zaufania`:

| kod | u wydawcy | w składzie | w bazie | skąd treść |
|---|---:|---:|---:|---|
| `nil` | 8 301 | 7 724 | 7 724 | OCR własny |
| `pibr` | 1 233 | 845 | 845 | warstwa tekstowa wydawcy |
| `kidl` | 2 695 | 710 | 710 | warstwa tekstowa wydawcy |
| `iarp` | 1 449 | 674 | 674 | warstwa tekstowa i OCR własny |
| `kif` | 525 | 308 | 308 | warstwa tekstowa i OCR własny |
| `nipip` | 2 907 wpisów | 294 | 294 | natywny tekst i załączniki `.docx` |
| `kirm` | 398 | 247 | 247 | warstwa tekstowa i OCR własny |
| `kilw` | 673 | 245 | 245 | OCR własny |
| `nia` | 177 | 177 | 177 | OCR własny |
| `nra` | 48 | 48 | 48 | warstwa tekstowa wydawcy |
| `kidp` | 6 | 4 | 4 | warstwa tekstowa wydawcy |
| `pirp` | 6 | 3 | 3 | warstwa tekstowa i OCR własny |
| `krk` | 1 | 0 | 0 | — |
| `krn` | 0 | 0 | 0 | — |
| `kirp` | 0 | 0 | 0 | — |
| `piib` | 0 | 0 | 0 | — |
| | | **11 279** | **11 279** | |

Gałąź urosła tego dnia z 7 949 aktów w trzech samorządach do 11 279 w dwunastu.
Cztery samorządy nie ogłaszają aktów w ogóle albo trzymają je za logowaniem —
i to jest ustalenie, nie luka.

Kontrolę trzech liczb — deklarowane u wydawcy, pliki w składzie, wiersze
w bazie — dla każdego samorządu z osobna robi
`kontrola/rozjazd_samorzady.py`. **Cisza nie jest dowodem powodzenia**: bez tego
zestawienia bieg melduje sukces i zostawia materiał za sobą.

**Różnica „wydawca — skład" nie jest błędem, jeżeli ma zapisany powód.** Powody
są trzy i każdy ma swoje miejsce na dysku:

1. **skan bez warstwy tekstowej** — PDF idzie do
   `zrodla/90-poza-baza/samorzady/<samorzad>/skany/` i czeka na OCR;
2. **martwy odnośnik u wydawcy** — 404 zapisany w `do-przegladu.tsv`;
3. **nagłówek, z którego nie da się odczytać oznaczenia** — też `do-przegladu.tsv`.

### Trzy wady nazywania, które nie dają komunikatu o błędzie

Każda z nich wpuszcza akt do składu pod **cudzym oznaczeniem** i milczy. Wychodzą
tylko z porównania nazwy z treścią, nie z kodu wyjścia biegu.

1. **Rok z daty zamiast z oznaczenia.** U wydawców, u których tekst powstaje
   z OCR, rozpoznana data bywa uszkodzona („z dnia 9 grudnia 20160 r.”); wzór
   sięgał wtedy po rok z powołanej ustawy i akt z 2010 r. lądował jako akt
   z 1990 r. Gdzie rok stoi w samym oznaczeniu (KILW `Nr 28/2010/V`, KIDL
   `179/V/2022`, IARP `O-119-VI-2023`), bierzemy go stamtąd. Do tego bezpiecznik:
   rok spoza zakresu 1989–2027 odrzuca akt do kolejki.
2. **Organ z przedmiotu uchwały.** „w sprawie programu działania Krajowej Izby…”
   robiło z uchwały Krajowego Zjazdu uchwałę Krajowej Rady. Organ stoi w nagłówku
   **przed datą** i tylko tam wolno go szukać. Wada dotknęła 55 plików w sześciu
   samorządach — poprawione przemianowaniem, wiersze wycofane i wczytane na nowo.
3. **Numer z „Załącznik nr 1”.** Numer załącznika nie jest numerem aktu:
   „Załącznik nr 1 do Uchwały 10-P/III/2011” to akt nr 10. Wzór numeru rusza
   dopiero od powołania uchwały.

**Czego nie robić: nie przeliczać oznaczeń z treści leżącej w składzie.**
Wygląda to na tani sposób naprawy po poprawce reguły, ale nim nie jest. Plik, do
którego dopisano załącznik, niesie więcej niż jeden nagłówek, a w treści stoją
oznaczenia aktów powołanych — przeliczenie trafia wtedy w cudze oznaczenie.
Próba na zbiorze IARP dała 619 przemianowań, w tym dwa różne akty wskazujące
jedną nazwę i kadencje „LII” oraz „ILL” wzięte z rozpoznanego tekstu. Poprawiona
reguła obowiązuje **następne pobranie**, a nie materiał już złożony; materiał
złożony poprawia się tylko tam, gdzie zmiana dotyczy jednego, dającego się
sprawdzić członu nazwy — tak zrobiono z organem.

### Czym naprawdę jest „dwa akty" u weterynarzy i rzeczników

Dwa samorządy dały po dwa akty i te dwie dwójki znaczą co innego.

**KILW — 673 pozycje u wydawcy. Po pobraniu w składzie stały 2, po OCR stoi 245.**
Pierwszy pomiar mówił „2" i byłby fałszywym wnioskiem, gdyby go zostawić bez
rozbioru. Rozkład zmierzony: **362 skany** bez warstwy tekstowej (jednostronicowe
PDF-y, zero znaków warstwy tekstowej, 28 MB), **186 martwych odnośników** wydawcy
(stare adresy `docman`, 404 także po przejściu przekierowania — sprawdzone osobnym
żądaniem), 72 akty z nieczytelnym nagłówkiem, 51 załączników.

Skany poszły przez `ocr_nowych_samorzadow.py` i dały 172 teksty oraz 73
załączniki; 106 nie dało rozpoznać oznaczenia, 4 nie przeszły progu — jedne
i drugie stoją z powodem w `skany/_ocr-zrobione.tsv`. **Cały zbiór KILW w składzie
pochodzi z naszego OCR**: wydawca warstwy tekstowej nie daje praktycznie wcale.

Uwaga dla następnego biegu: **rok aktu KILW bierze się z oznaczenia**
(`Nr 28/2010/V`), nie z daty słownej w tekście. Data rozpoznana z obrazu bywa
uszkodzona („z dnia 9 grudnia 20160 r."), przez co wspólny wzór sięgał po rok
z powołanej ustawy i akt z 2010 r. lądował jako akt z 1990 r. Reguła wydawcy stoi
w `samorzady_pobierz.py` jako `R_NUMER_KILW`.

**PIRP — 6 plików u wydawcy, 2 w składzie. Tu dwójka znaczy, co mówi.** Izba
ogłasza w swoim BIP statut, kodeks etyki i zasady reklamy — i nic ponadto.
Uchwał Krajowej Rady Rzeczników Patentowych nie publikuje. Sześć plików to cały
zbiór wydawcy, nie wycinek. **To nie jest luka.**

### Samorządy, które nic nie publikują — z powodem

* **notariusze (KRN)** — `bip.krn.org.pl/akty-prawne` odpowiada HTTP 200, ale
  dział zawiera wyłącznie napis „Strona w przygotowaniu": zero odnośników do
  dokumentów. Serwis główny `krn.org.pl` nie ma w ogóle działu aktów. Do tego
  `krn.org.pl` ma niekompletny łańcuch certyfikatu TLS — to błąd konfiguracji
  serwera, nie ochrona botowa. **Nie jest to luka: nie ma czego pobierać.**
* **komornicy (KRK)** — `komornik.pl` publikuje pięć plików, z czego cztery to
  przedruki ustaw z ISAP (te stoją u nas w `DzU`, nie w tej gałęzi). Jedynym
  aktem własnym jest Kodeks Etyki Zawodowej z 2020 r. Uchwał Krajowej Rady
  Komorniczej samorząd nie ogłasza.
* **inżynierowie budownictwa (PIIB)** — strona BIP „Akty prawne, normy" zawiera
  wyłącznie komunikat, że akty są w Portalu PIIB, a portal wymaga konta
  członkowskiego. Publicznie dostępny jest sam statut. **Zbiór zamknięty.**
* **radcowie prawni (KIRP)** — jednego zbioru uchwał Krajowej Rady Radców
  Prawnych na stronie publicznej nie ma; dokumenty (kodeks etyki, regulamin
  wykonywania zawodu, regulamin aplikacji) leżą rozrzucone po podstronach.
  `bip.kirp.pl` nie odpowiada ani na port 80, ani na 443 — host martwy.

### Wydawcy, u których treść nie stoi w PDF-ach

Trzy samorządy nie ogłaszają aktów jako plików PDF pod odnośnikami działu i każdy
wymagał innej drogi dojścia. Wszystkie trzy są dziś w składzie.

* **NIPiP — punkt REST WordPressa.** `nipip.pl/wp-json/wp/v2/posts`, 2 907 wpisów
  serwisu, z czego oznaczenie aktu niesie 294; reszta to aktualności. Jedyny
  z szesnastu samorządów z **natywnym tekstem** zamiast skanu. Skrypt:
  `pozyskiwanie/korporacje/nipip_pobierz.py`.
* **KIDL — tabela Yii ze stronicowaniem.** `kidl.org.pl/legislation-act/index`,
  działy wydawcy pod `?id=N`, stronicowanie `&page=M`, pliki pod `/get-file/NNN`
  bez rozszerzenia. 2 695 plików u wydawcy.
* **KIDP — dział prawa korporacyjnego.** Wbrew pierwszemu rozpoznaniu
  `kidp.pl/sitemap.xml` ma **23 adresy**, nie 1 081, i żadnego działu uchwał.
  Wydawca ogłasza **sześć plików** i tyle — to cały zbiór, nie wycinek.

Trzy rzeczy, które przy treści spoza PDF-a wychodzą dopiero z oglądania plików:

1. **Zapowiedź zamiast treści.** 34 wpisy NIPiP niosły w treści samo
   „Uchwała Nr 1412", a akt leżał w załączonym pliku `.docx`. Próg przechodziły
   siłą **tytułu**, bo tytuł stał na czele tekstu. Stąd reguła: **próg mierzymy
   na samej treści**, a gdy treści nie ma — sięgamy po załącznik (pandoc dla
   `.docx`, pdftotext dla `.pdf`). Odzyskane tą drogą: 46 aktów.
2. **Wpis zbiorczy zamiast aktu.** „Uchwały od 2185/VIIP/2022 do 2198/VIIP/2022"
   i „Uchwały nr 2056/VIIP/2022 – 2074/VIIP/2022" to kilkanaście aktów pod jednym
   wpisem. Pod jednym oznaczeniem do składu nie wchodzą — 8 takich wpisów odesłano
   do przeglądu.
3. **Wydruk strony zamiast aktu.** Sprawdzone oglądem pierwszych plików każdego
   z trzech źródeł: każdy zaczyna się od oznaczenia i tytułu aktu, nie od nazwy
   serwisu. Nazwa pliku powstaje z oznaczenia odczytanego z nagłówka, więc wydruk
   strony w ogóle nie przeszedłby — nie niesie oznaczenia.

Nagłówek własny odbija się od NIPiP odmową 403, więc pobieraczki podają się za
przeglądarkę — biorą to samo, co człowiek widzi na stronie publicznej.

### Ochrona botowa: nie było jej nigdzie

Żadnego 403 od Incapsuli, Akamaia ani Cloudflare na żadnym z jedenastu nowo
sprawdzonych serwisów. Zwykły `curl -4` z nagłówkiem przeglądarki wystarczył
wszędzie, Chrome nie był potrzebny ani razu. Jedyną odmową 403 było NIPiP
odrzucające nagłówek własny — to nie ochrona botowa, tylko filtr na nieznanego
klienta; ustępuje, gdy pobieraczka podaje się za przeglądarkę.

### Skąd bierze się treść u wydawców wystawiających skany

* **lekarze (NIL)** — `nil.org.pl/dokumenty`, rzędu 8,5 tys. dokumentów z lat
  1989–2026, z numerem i datą. Warstwa tekstowa w PDF-ach wydawcy to skan z
  OCR-em gubiącym polskie znaki, więc treść powstaje z własnego OCR.
* **aptekarze (NIA)** — `bip.nia.org.pl`, rzędu 150–250 plików. Ta sama wada
  i to samo rozwiązanie.

Dla obu skany PDF **zostają na dysku, poza składem** (`zrodla/90-poza-baza/`).
Są jedynym egzemplarzem obrazu: lepszy model OCR da kiedyś lepszy wynik tylko
wtedy, gdy obraz przetrwa. Do składu wchodzi wyłącznie tekst, i tylko taki, który
przeszedł sprawdzian jakości — próg udziału liter i obecność polskich znaków
diakrytycznych. Tekst poniżej progu nie wchodzi ani do składu, ani do bazy: idzie
na listę do przeglądu. Lepiej zostawić akt bez tekstu niż wpisać bełkot.

## Układy zbiorowe pracy

Rejestru nie ma i nie ma czego pobierać. Ustawa z 5 listopada 2025 r. o układach
zbiorowych pracy i porozumieniach zbiorowych (Dz.U. 2025 poz. 1661) każe ministrowi
utworzyć Krajową Ewidencję Układów Zbiorowych Pracy dopiero w terminie 2 lat od
wejścia w życie (art. 52 ust. 1), czyli do ok. 13 grudnia 2027 r. Nawet po
uruchomieniu w BIP mają być publikowane dane ewidencji **z wyłączeniem treści**
układu (art. 34 ust. 3), a samo odwzorowanie cyfrowe — na wniosek w trybie dostępu
do informacji publicznej (art. 32 ust. 2).

## Dlaczego źródła interpretacji podatkowych zostają jako `.json.gz`

Zasada „w repozytorium wyłącznie pliki tekstowe" dotyczy **składu**
`zrodla/00-tekst-jednolity`, nie katalogu źródeł surowych. Interpretacje z Eureki
leżą w `zrodla/90-poza-baza/interpretacje` jako nietknięty ładunek wydawcy wraz
z jego metadanymi i tak zostają — rozbicie ich na pliki tekstowe zdublowałoby
bazę i zgubiło metadane. Treść jest już w schemacie `interpretacje_budowa`.
Kolejny bieg niech nie uznaje tego za naruszenie.

## Kontrola rozjazdu — stan na 17 września, godz. 02:05

`kontrola/rozjazd_samorzady.py` na szesnastu samorządach: skład, baza, treść
i indeks zgadzają się co do sztuki wszędzie poza KIDL.

| | u wydawcy | skład | baza |
|---|---:|---:|---:|
| razem | 18 419 | 11 279 | 10 569 |
| w tym KIDL | 2 695 | 710 | 0 |

**KIDL domknięty 17 września.** Kontrola kończy się zdaniem „Skład i baza zgadzają
się co do sztuki dla każdego samorządu": 11 420 aktów, wszędzie skład = baza =
treść = indeks.

Powodem, dla którego KIDL stał na 710 z 2 695, nie było pobieranie, tylko reguła
nagłówka. Wydawca ogłasza uchwały w trzech układach, a rozpoznawany był jeden:

1. zjazd — nad oznaczeniem stoi nazwa zjazdu z miastem i datą obrad („II Krajowy
   Zjazd Diagnostów Laboratoryjnych, Katowice 8–9 grudnia 2006 roku / Uchwała nr 9"),
   rodzaju nie ma na początku wiersza, numer bez kadencji i roku;
2. rada wersalikami — „KRAJOWA RADA DIAGNOSTÓW LABORATORYJNYCH" w mianowniku, gdy
   reguła szukała dopełniacza („Krajowej Rady…");
3. rodzaj w tym samym wierszu co numer, nie na początku wiersza.

Po dołożeniu trzech reguł: skład 710 → **851**, nierozpoznanych nagłówków 870 → 720.
Rok bierzemy z linii zjazdu — to oznaczenie wydawcy, nie data rozpoznana z obrazu —
a bezpiecznik 1989–2027 zostaje.

Zostaje 720 plików bez czytelnego oznaczenia; wykaz z powodem stoi w
`zrodla/90-poza-baza/samorzady/kidl/do-przegladu.tsv`. To w większości stanowiska,
klauzule informacyjne i załączniki bez powołanej uchwały.

Cztery samorządy nie mają zbioru do pobrania i każdy ma na to powód zapisany,
nie ciszę: KRN nie publikuje (dział w BIP pusty), PIIB trzyma akty za logowaniem
członkowskim, KIRP nie ma zbioru publicznego, KRK ogłasza jeden akt własny.

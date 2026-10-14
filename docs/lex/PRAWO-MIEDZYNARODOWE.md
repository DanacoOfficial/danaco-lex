# Prawo międzynarodowe w bazie Danaco LEX

Stan na 16.09.2026. Dokument opisuje, skąd bierze się w bazie prawo międzynarodowe
wiążące Rzeczpospolitą Polską i czego w niej jeszcze nie ma. Prawo Unii Europejskiej
jest poza zakresem tego dokumentu — prowadzi je osobny kanał pozyskania.

## Co jest w bazie

Umowa międzynarodowa staje się częścią krajowego porządku prawnego przez ogłoszenie
w Dzienniku Ustaw, więc materiał podstawowy pochodzi z rejestru ELI Sejmu i leży w bazie
pod własną metryką Dz.U., tak jak każdy inny akt. Umowa i oświadczenie rządowe o jej
ratyfikacji bywają ogłaszane jako dwie osobne pozycje dziennika — w repozytorium są
dwoma osobnymi aktami, każdy pod swoją metryką.

Typy aktów należące do tego obszaru: Umowa międzynarodowa, Oświadczenie rządowe,
Konwencja, Protokół, Układ, Porozumienie, Traktat, Statut, Umowa, Deklaracja.

## Skąd brany jest tekst

Kolejność jest stała i wynika z jakości postaci:

1. `text.html` z rejestru ELI — postać najlepsza, niesie strukturę jednostek aktu;
2. `text.pdf` z warstwą tekstową — wyciąg przez `pdftotext -layout`;
3. `text.pdf` bez warstwy tekstowej — rozpoznanie skanu przez tesseract,
   300 dpi, odcienie szarości, język polski.

PDF jest wyłącznie pośrednikiem i po wyciągnięciu tekstu jest kasowany — repozytorium
trzyma tylko pliki tekstowe.

Dla pozycji sprzed mniej więcej 1990 r. rejestr ELI nie oddaje postaci HTML (zwraca
odpowiedź pustą), więc materiał międzywojenny i powojenny pochodzi z PDF-ów.

## Dwie wady materiału, na które trzeba uważać

**Wadliwe kodowanie polskich znaków.** Część PDF-ów Dziennika Ustaw niesie czcionkę
o własnym układzie glifów, więc `pdftotext` oddaje polskie litery jako znaki obce —
`podró˝nych` zamiast `podróżnych`. Naprawia to `pozyskiwanie/eli-sejm/narzedzia-tekstu/
naprawa_kodowania.py`. Umowy są dwujęzyczne, więc glify wspólne z francuskim podmienia
się wyłącznie wtedy, gdy po podmianie cały wyraz jest polskim słowem.

**Nieczytelne rozpoznanie skanu.** Tekst z OCR bywa nieczytelny. Miarą jest udział
tokenów rozpoznanych jako polskie słowa; tekst poniżej progu nie trafia do składu,
tylko do `KWARANTANNA.tsv` z zapisaną miarą.

Uwaga przy ocenie: umowa dwujęzyczna ma z natury około połowy tokenów obcojęzycznych,
więc niski udział polskich słów sam w sobie nie świadczy o wadzie.

## Źródła spoza Dziennika Ustaw

| Źródło | Odpowiada | Co oddaje | Ponowne wykorzystanie |
|---|---|---|---|
| Internetowa Baza Traktatowa MSZ | tak, z serwera głównego | 5 116 umów: tytuł, data podpisania, data wejścia w życie, adres Dz.U., teksty PDF | brak klauzuli na stronie — nieustalone |
| United Nations Treaty Series | tak, z serwera głównego | skany PDF, angielski i francuski, bez polskiego; brak API | **zakazane** — un.org/en/about-us/copyright wymaga pisemnej zgody wydawcy |
| Rada Europy (ETS/CETS) | wykaz nie (Cloudflare 403 ze wszystkich adresów), teksty `rm.coe.int` tak z VPS | teksty konwencji PDF | nieustalone |
| Konferencja Haska | tak, z serwera głównego | 40 konwencji, HTML pod stabilnymi adresami | nieustalone (`/en/terms-of-use` zwraca 404) |
| Międzynarodowa Organizacja Pracy | nie (403 ze wszystkich adresów) | — | nieustalone |

Baza MSZ służy dziś jako **lista kontrolna**, nie jako źródło tekstu: pobierane są
z niej wyłącznie metryki, po to by sprawdzić, czy każda umowa wiążąca Polskę ma
odpowiednik w `akty.akt`. Pobranie tekstów wymagałoby wcześniejszego ustalenia
podstawy prawnej.

Teksty samych umów ogłoszone w Dzienniku Ustaw nie są objęte ochroną prawa autorskiego
jako materiały urzędowe, co jest podstawą trzymania ich w repozytorium. Nie przenosi
się to jednak automatycznie na bazy danych osób trzecich jako zbiory.

## Czego w bazie nie ma — ustalenie z 16.09.2026

Wykaz MSZ (5 116 umów) zestawiono z `akty.akt`. Wynik:

- **2 458 umów ma w wykazie MSZ adres publikacyjny Dziennika Ustaw i wszystkie 2 458
  są w bazie.** Pokrycie umów ogłoszonych jest pełne. Jedyna pozycja, która nie
  dopasowała się wprost, ma w bazie MSZ błąd zapisu roku (`1331/30/211` zamiast
  `1931/30/211`); akt `DU/1931/211` w bazie jest.
- **2 658 umów wykaz MSZ podaje bez adresu publikacyjnego.** To umowy niepublikowane
  w Dzienniku Ustaw — w znacznej części umowy resortowe i porozumienia zawierane
  w formie wymiany listów. Nie mają metryki Dz.U., więc nie mogą trafić do bazy tą
  drogą; jedynym ich źródłem jest baza MSZ.

Wykaz kontrolny leży w `kontrola/wykaz-umow-msz.jsonl`, a same pozycje spoza Dziennika
Ustaw w `kontrola/umowy-msz-poza-dziennikiem.jsonl`. Zestawienie odtwarza
`pozyskiwanie/msz-traktaty/luki_wobec_msz.py`.

### Luka znana i świadomie otwarta

**Te 2 658 umów zostaje poza bazą. Nie jest to przeoczenie i nie trzeba ich szukać
po raz drugi.**

Przyczyna jest jedna i nie da się jej obejść: **umowa nieogłoszona w dzienniku urzędowym
nie ma oznaczenia publikacyjnego nadanego przez wydawcę**, a w tym projekcie nie nadajemy
aktom oznaczeń własnych. Nazwa pliku w składzie jest identyfikatorem wydawcy i niczym
innym, więc dla umowy bez takiego identyfikatora miejsca w składzie po prostu nie ma.

Rozstrzygnięto też, że **z bazy MSZ nie pobieramy tekstów**, dopóki podstawa ponownego
wykorzystania pozostaje nieustalona. Strona MSZ nie zawiera klauzuli licencyjnej, a status
materiału urzędowego dotyczy treści samych umów, nie bazy MSZ jako zbioru. Metryki
pobrane do `kontrola/wykaz-umow-msz.jsonl` zostają jako wiedza o zakresie zasobu.

Co musiałoby się zmienić, żeby tę lukę domknąć:

1. ustalenie podstawy ponownego wykorzystania bazy MSZ, oraz
2. pojawienie się dla tych umów identyfikatora nadanego przez wydawcę.

Do tego czasu zbiór jest opisany, policzony i zamknięty.

## Wadliwe kodowanie — naprawa w całej bazie

Wada opisana wyżej nie ogranicza się do prawa międzynarodowego. Pomiar z 16.09.2026
wykazał ją w **12 836 aktach** całej `akty.akt_tekst`, w Dzienniku Ustaw i w Monitorze
Polskim, głównie w rocznikach 1996–2008 składanych z PDF-ów o czcionce z własnym
układem glifów.

Układ glifów ustalono z kontekstów w samych tekstach, nie z założeń:

| glif | znaczy | z czego odczytano |
|---|---|---|
| `∏` `¸` | ł Ł | `¸om˝y` = Łomży |
| `´` `¢` | ę Ę | `PRZEDSI¢BIORSTWA` |
| `˝` `˚` | ż Ż | `U˚YTECZNOÂCI` |
| `Ê` `Â` | ś Ś | `wysokoÊç`, `Ârodki` |
| `ƒ` `¡` | ń Ń | `PA¡STWOWEGO` |
| `Ñ` | Ą | `ROZPORZÑDZENIE` |
| `à` `ç` `ê` `å` | ą ć ź Ć | podmiana warunkowa — patrz niżej |

Znaki `±` `≥` `≤` `·` `•` `§` `—` `Ó` występują w tych samych tekstach **poprawnie**
i podmianie nie podlegają.

Cztery ostatnie glify są wspólne z francuskim, nordyckim i niemieckim, więc podmienia
się je wyłącznie wtedy, gdy po podmianie cały wyraz jest polskim słowem. Dzięki temu
francuskie `à travers` zostaje nietknięte, a polskie `wymagajà` staje się `wymagają`.

**Sprawdzian na próbce 200 aktów:** żaden akt nie zachował glifu po naprawie;
**92,7 %** wyrazów powstałych z naprawy to słowa ze słownika korpusu, a pozostałe
7,3 % to poprawna polszczyzna spoza słownika — nazwy własne (`Pierzchała`,
`Nadwiślańskich`), wyrazy krótsze niż trzy litery (`zł`, `że`, `iż`) i człony
przeniesień wyrazowych. Uszkodzeń nie stwierdzono. W 25 aktach dwujęzycznych
samodzielne francuskie `à` zachowało się w komplecie.

### Jak sprawdzana jest poprawność naprawy

Pierwotny bezpiecznik mierzył udział rozpoznanych słów polskich w całym akcie i odkładał
akt, w którym udział spadał. Miara okazała się zła: odrzuciła 922 naprawy **poprawne**.
Spada ona bowiem przy dokumentach pełnych nazw obcych i nazwisk — załącznikach z wykazami
miejsc, listach odznaczonych — choć sama naprawa jest bez zarzutu. Najniżej oceniony akt
zawierał jedyną zmianę `Kaczyƒski` → `Kaczyński`, czyli naprawę wzorcową.

Bezpiecznikiem są dziś **niezmienniki strukturalne**, bo przekształcenie podmienia znak
na znak i nic poza tym:

1. **długość tekstu musi zostać ta sama** — nic nie może zniknąć ani przybyć;
2. **po naprawie nie może zostać żaden glif wadliwego kodowania**.

Tekst, który któregoś z warunków nie spełnia, zostaje nietknięty, a jego oznaczenie trafia
do `kontrola/kodowanie-watpliwe.tsv`. W biegu z 16.09.2026 oba warunki spełniły **wszystkie
12 836 aktów** — odrzuconych nie było.

### Wynik biegu

| Miara | Wartość |
|---|---:|
| aktów z wadliwym kodowaniem przed biegiem | 12 836 |
| aktów naprawionych w `akty.akt_tekst` | 12 836 |
| plików składu naprawionych | 9 381 |
| **pozostało z wadą — baza** | **0** |
| **pozostało z wadą — skład** | **0** |

Poprzednie brzmienie każdego zmienionego pliku leży w `baza/robocze/kodowanie-*-20260916`.

Część aktów ma w `zrodlo_plik` ścieżkę sprzed przemianowania gałęzi (`DU/` zamiast `DzU/`),
więc pliku nie da się odnaleźć po tej kolumnie. Dlatego skład naprawia osobny bieg idący
od strony plików (`23_kodowanie_sklad.py`) — bez niego skład rozjechałby się z bazą.

# Wpływ decyzji 11 na istniejące portfolio znaku

| | |
|---|---|
| **Dokument** | DL-WP-01 |
| **Status** | wykonane — decyzje zleceniodawcy z 3 września |
| **Wersja** | 2.0.0 · 2026-09-03 · plan wykonany po rozstrzygnięciu nazewnictwa |
| **Podstawa** | `znak/PORTFOLIO.md` (124 pliki) · dziennik decyzji, pozycje 11 i 26 |

Decyzja 11 znosi kafel jako element znaku podstawowego. Portfolio w katalogu źródłowym
powstało **przed** tą decyzją i zawiera 124 pliki, z których część kafel niesie. Ten
dokument mówił, co dzieje się z każdą rodziną plików. Zleceniodawca 3 września zatwierdził
zdjęcie kafla i rozstrzygnął nazewnictwo (rozdz. 8), więc plan został **wykonany**: pliki
przerysowano i wytworzono ich pochodne w katalogu docelowym. Rozdziały 1–6 opisują, co
zrobiono; rozdział 7 zamyka punkty wcześniej otwarte, rozdział 8 zapisuje rozstrzygnięcie
nazewnictwa, rozdział 9 — stan po wykonaniu.

## 1. Zasada podziału

Rozstrzyga jedno pytanie: **czy nośnik przyjmuje przezroczystość?**

| Odpowiedź | Skutek |
|---|---|
| Tak (interfejs, skład, druk na podłożu) | kafel znika; obowiązuje rama i monogram |
| Nie — nośnik wymaga pełnego pola (ikona systemowa, awatar, kafel adaptacyjny) | kafel zostaje; to nie jest znak z kaflem, tylko **znak umieszczony na polu wymuszonym przez system** |

Rozróżnienie jest istotne, bo bez niego decyzja 11 kasowałaby ikonę aplikacji, czego nikt
nie chciał: PWA i iOS nie przyjmują ikony z przezroczystością bez artefaktów.

## 2. Pliki SVG — 27 pozycji

| Rodzina | Pozycji | Zmienione kaflem | Rozstrzygnięcie |
|---|---|---|---|
| `sygnet.svg` | 1 | **1** | bez kafla, barwy na jasnym; dawna treść zachowana jako nowy `sygnet-kafel.svg` |
| `sygnet-bez-kafla*.svg` | 2 | **1** | `sygnet-bez-kafla.svg` — przeliczone barwy na jasnym; `-na-ciemnym` bez zmian |
| `sygnet-kafel-pelny.svg` | 1 | 0 | bez zmian — wyjątek nośnikowy (iOS, awatary) |
| `sygnet-maskable.svg` | 1 | 0 | bez zmian — wyjątek nośnikowy (ikona adaptacyjna) |
| `sygnet-mono-*.svg` | 2 | 0 | bez zmian — jednobarwne, kafla nie miały |
| `sygnet-uproszczony*.svg` | 3 | **1** | kolorowy bez kafla (decyzja 26); dwa warianty mono bez zmian |
| `logo-poziomy*`, `logo-pionowy*` | 12 | **8** | cztery kolorowe poziome i cztery pionowe bez kafla; cztery mono kafla nie miały |
| `logotyp*.svg` | 4 | 0 | bez zmian — sam napis nigdy kafla nie miał |
| `okladka-og.svg` | 1 | 0 | bez zmian — tło okładki to podłoże kompozycji, nie kafel znaku |

**Zmienionych z tytułu kafla: 11 z 27.** (1 + 1 + 1 + 8 = 11 barwnych.) Pozostałe 16
plików SVG zostaje bez jednego bajtu zmiany z tego tytułu. Osobno korekta osi (rozdz. 9)
dotyka sześciu plików pionowych, z których cztery kolorowe liczą się już wyżej, a dwa
mono pionowe dochodzą — łącznie **13 unikalnych** plików SVG zastanych zmienionych oboma
poleceniami.

## 3. Nośniki, w których kafel zostaje

| Plik | Powód |
|---|---|
| `png/icon-192.png`, `icon-512.png` | ikona aplikacji internetowej — manifest zakłada pole nieprzezroczyste |
| `png/icon-maskable-512.png` | ikona adaptacyjna — system dorysowuje maskę do pełnego pola |
| `png/apple-icon-180.png` | iOS wypełnia przezroczystość czernią |
| `png/awatar-400.png`, `awatar-1024.png` | serwisy społecznościowe kadrują do koła i nie przyjmują przezroczystości |
| `ico/favicon.ico` | 16/32/48 px — kafel jest tu nośnikiem kontrastu wobec paska kart przeglądarki |

Sześć plików. W księdze marki to rozdz. 2.6 (wariant adaptacyjny) i 2.5 zdanie o progu 24 px.

## 4. Pliki PNG i PDF — 62 + 24 pozycji

PNG i PDF nie są w tym systemie plikami autorskimi; powstają ze SVG skryptem wytwórczym
(`PORTFOLIO.md`, zdanie o skrypcie; księga, rozdz. 11). Wniosek jest więc arytmetyczny,
nie projektowy: **zmiana 13 plików SVG (kafel + oś) pociąga ponowne wytworzenie ich
pochodnych** — 37 PNG i 13 PDF, razem 50. Pozostałe pochodne zostają bez zmian, bo ich
źródła się nie zmieniły.

Wykonane narzędziem `narzedzia/przerysuj-pochodne-znaku.py`; tor produkcji sprawdzony
pomiarem (odtworzenie niezmienionego PNG z jego SVG daje plik bajtowo identyczny
z zastanym), więc każda pochodna odtwarza swój plik SVG co do bajtu, a wymiary stron PDF
pozostają bez zmian. Żaden z tych plików nie wymaga decyzji projektowej — wymaga jednego
przebiegu skryptu.

## 5. Barwa ramy po zdjęciu kafla

Kafel pełnił funkcję, o której łatwo zapomnieć: **dawał ramie ciemne podłoże**. Po jego
zdjęciu złoto marki `#AE8A38` trafia wprost na kremowe lub białe tło i daje 2,86 : 1 —
poniżej progu 3,0 : 1 dla elementów nietekstowych (WCAG 1.4.11). Dlatego decyzja 11
wprowadza **dwie barwy ramy**, nie jedną:

| Podłoże | Barwa ramy | Kontrast |
|---|---|---|
| jasne (krem `#F3EFE6`, biel) | złoto ciemne `#8C6F2D` | 4,20 : 1 · 4,74 : 1 |
| ciemne (zieleń `#0C1F14`) | złoto marki `#AE8A38` | 5,31 : 1 |

To jest jedyna zmiana **barwna** wynikająca z decyzji 11. Krzywe pozostają nietknięte —
warunek z `PORTFOLIO.md` („krzywe monogramu i napisu są zatwierdzone i nietykalne")
jest zachowany: pakiet zmienia wypełnienie i usuwa prostokąt, nie rusza ścieżek.

## 6. Kontrola

`narzedzia/kontrola-znaku.py` porównuje wariant bez kafla wytworzony przez pakiet
z istniejącym plikiem `svg/sygnet-bez-kafla.svg`: **0,011 % różnych pikseli maski
kształtu**. To jest dowód, że wersja bez kafla nie jest nowym rysunkiem, tylko tym samym
znakiem pozbawionym prostokąta.

Pochodne przerysowano narzędziem `narzedzia/przerysuj-pochodne-znaku.py`, którego tor
produkcji został sprawdzony pomiarem: odtworzenie **niezmienionego** pliku PNG z jego SVG
daje wynik **bajtowo identyczny** z zastanym. Każdy z 37 przerysowanych plików PNG odtwarza
swój plik SVG co do bajtu (`kontrola-portfolio.py`), a wymiar strony każdego z 13 PDF
zgadza się z jego SVG — `sygnet.svg` zachował pole 64 × 64, więc `sygnet.pdf` pozostał
48 × 48 pt.

Barwa ramy po zdjęciu kafla jest wymuszona kontrastem, nie estetyką. Na jasnym podłożu
złoto ciemne `#8C6F2D` daje 4,20 : 1 na kremie i 4,74 : 1 na bieli — powyżej progu 3 : 1
(WCAG 1.4.11); litery w zieleni napisu `#1A4D2E` dają 8,67 : 1. Stare złoto marki `#AE8A38`
dawało na kremie 2,86 : 1, poniżej progu — dlatego zmiana barwy przy zdjęciu kafla była
konieczna. Warianty `-na-ciemnym` barw nie zmieniają: podłożem jest strona, nie kafel.

## 7. Punkty wcześniej otwarte

- ~~**CMYK**~~ — rozstrzygnięte przez zleceniodawcę: specyfikacja dla drukarni idzie
  **zawsze wzorcem Pantone**, receptura procesowa nie jest wartością wiążącą. Punkt
  zamknięty; reguła zapisana w `marka/ksiega-marki.html` rozdz. 6.1 i w
  `materialy/SPECYFIKACJA.md` pkt 4. Numery Pantone pozostają propozycją do
  potwierdzenia wachlarzem przy pierwszym zleceniu — to potwierdzenie robi się na
  papierze, nie w pliku.

Oba punkty, które ten dokument wcześniej zostawiał otwarte — CMYK i nazewnictwo — zostały
rozstrzygnięte przez zleceniodawcę 3 września. Nazewnictwo opisuje rozdział 8.

## 8. Rozstrzygnięcie nazewnictwa

Zleceniodawca zdecydował: **wersja bez kafla jest wersją podstawową**. Skutki dla nazw:

| Nazwa | Zawartość | Rola |
|---|---|---|
| `sygnet.svg` | **bez kafla** (rama + monogram, barwy na jasnym) | podstawowa — to jej używa większość nośników |
| `sygnet-na-ciemnym.svg` | bez kafla, barwy na ciemnym, pole 64 × 64 | podstawowa dla podłoży ciemnych |
| `sygnet-kafel.svg` | **z kaflem** — dotychczasowa treść `sygnet.svg` | zachowana dla nośników wymagających pełnego pola |
| `sygnet-bez-kafla.svg` | bez kafla, pole 56 × 56 (przycięte do inku) | pozostaje bez zmian dla zgodności wstecznej |

Rozstrzygnięcie odwraca wcześniejszy zapis rozdz. 2: to `sygnet.svg` niesie teraz wersję
bez kafla, a treść z kaflem zachowuje `sygnet-kafel.svg` — nowy plik, którego wcześniej
nie było, więc **żadne dotychczasowe wdrożenie nie zostaje zerwane**: kod, który odwołuje
się do `sygnet.svg`, dostaje wersję bez kafla (zamierzoną), a kod celowo używający pola
pełnego wskazuje `sygnet-kafel.svg`. `sygnet-na-ciemnym.svg` to nowy plik dodany, żeby para
jasny/ciemny miała to samo pole ochronne (64 × 64), którego `sygnet-bez-kafla-na-ciemnym.svg`
— przycięty do 56 × 56 — nie daje.

Zastany `znak/PORTFOLIO.md` jest plikiem zleceniodawcy i **nie jest nadpisywany** —
jego opis „sygnet podstawowy — kafel, rama, monogram" pochodzi sprzed tej decyzji i opisuje
stan zastany. Aktualne nazewnictwo i role plików podaje ten dokument (tablica wyżej);
przy najbliższej aktualizacji portfolio po stronie zleceniodawcy opis w `PORTFOLIO.md`
warto zsynchronizować z tą tablicą. Do tego czasu rozstrzyga ten dokument (DL-WP-01).

Nośniki z rozdz. 3, które kafla nie tracą (ikony PWA, iOS, awatary, favicon), powstają
z własnych źródeł `sygnet-kafel-pelny.svg` i `sygnet-maskable.svg` — decyzja ich nie
dotyka i pozostają bez jednego bajtu zmiany.

## 9. Stan po wykonaniu

Liczby są **rozłączne** — plik pionowy kolorowy objęty oboma poleceniami liczy się raz,
w wierszu kafla:

| Grupa | SVG | Pochodne | Wykonano |
|---|---|---|---|
| Zmienione z tytułu kafla (barwy na jasnym) | 11 | 33 PNG + 11 PDF | tak — każda pochodna odtwarza swój SVG co do bajtu |
| Zmienione **wyłącznie** korektą osi (2 mono pionowe) | 2 | 4 PNG + 2 PDF | tak |
| **Razem plików zastanych zmienionych** | **13** | **50** (37 PNG + 13 PDF) | — |
| Nowe pliki dopisane (`sygnet-kafel`, `sygnet-na-ciemnym`) | 2 | 12 | tak — kopia i wariant ciemny |
| Ikony PWA, iOS, awatary, favicon (kafel zostaje) | — | 8 | bez zmian — inne źródło |

Cztery pliki pionowe kolorowe zmieniła zarówno decyzja o kaflu (barwa), jak i korekta osi
(położenie napisu) — w tablicy liczą się raz, w wierszu kafla. Dwa mono pionowe zmieniła
tylko oś. Stąd 11 + 2 = **13 unikalnych** plików SVG zastanych.

Wszystko zapisane w katalogu docelowym `E:\ekancelaria\danaco-lex\znak`. Kontrola
`kontrola-znaku.py` i `kontrola-portfolio.py` przechodzą; bramka jako całość — również.

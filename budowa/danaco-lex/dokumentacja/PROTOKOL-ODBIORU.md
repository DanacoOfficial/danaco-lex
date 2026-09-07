# Protokół odbioru pakietu Danaco LEX

| | |
|---|---|
| **Dokument** | DL-PO-01 |
| **Status** | wiążący dla odbioru etapów |
| **Wersja** | 1.2.0 · 2026-09-03 · osiemnaście etapów bramki, decyzje zleceniodawcy z 3 września |

Odbiór etapu polega na przejściu listy warunków sprawdzalnych. Warunek albo przechodzi,
albo nie — nie ma odbioru warunkowego. Etap nieodebrany blokuje etap następny, ponieważ
poprawka w warstwie wcześniejszej unieważnia pracę w warstwie późniejszej.

## Etap 0 — kierunek

| Nr | Warunek | Sposób sprawdzenia |
|---|---|---|
| 0.1 | Karta kierunkowa obejmuje wszystkie zamówione obszary | wykaz części A–G w karcie |
| 0.2 | Każda pozycja ma decyzję, uzasadnienie i podgląd | przegląd 68 pozycji |
| 0.3 | Katalog źródłowy niezmieniony | porównanie czasów modyfikacji — wynik w `KONTROLA-ZRODEL.md` |

## Etap 1 — marka

| Nr | Warunek | Sposób sprawdzenia |
|---|---|---|
| 1.1 | Wymiary rysunków zgodne z księgą znaku | porównanie z rozdz. 2–5 `KSIEGA-ZNAKU.md` |
| 1.2 | Katalog 12 naruszeń zamknięty i uzasadniony; sześć pokazanych rysunkowo | rozdz. 11 księgi marki — tablica dwunastu pozycji, sześć okazów rysunkowych oznaczonych `data-okaz="naruszenie"` |
| 1.3 | Tablica kontrastu zgodna z pomiarem | uruchomienie `generuj.py`; wartości w tablicy tokenów |
| 1.4 | Motyw graficzny odtwarzalny z parametrów | `python3 narzedzia/kontrola-odtwarzalnosci.py` — dwa przebiegi generatorów, porównanie 191 plików bajt po bajcie |
| 1.5 | Lista kontrolna z rozdz. 12 przechodzi w całości | przegląd punkt po punkcie |
| 1.6 | Każdy odsyłacz źródła trafia w istniejący rozdział | `python3 narzedzia/kontrola-odsylaczy.py` |
| 1.7 | Znak w plikach pakietu odtwarza wzorce ze źródła | `python3 narzedzia/kontrola-znaku.py` — trzy warianty sygnetu (podstawowy bez kafla, na ciemnym, z kaflem), wariant uproszczony, klatka sygnału |
| 1.8 | Współrzędne monogramu z księgi wpisane wprost wyłącznie w `nosniki.py` | ten sam skrypt, etap wspólnego źródła |
| 1.9 | Wpływ decyzji 11 na istniejące portfolio wykonany plik po pliku | `dokumentacja/WPLYW-NA-PORTFOLIO.md` (DL-WP-01, wersja 2.0.0 — plan wykonany) |
| 1.10 | Każde odwołanie `var(--x)` w pakiecie ma deklarację | `python3 narzedzia/kontrola-tokenow-w-uzyciu.py` |
| 1.11 | Napis i deskryptor układu pionowego na osi sygnetu (decyzja 41 wykonana) | `kontrola-znaku.py`, sekcja osi pionowej — odchyłka +0,00 na 6 plikach |
| 1.12 | Wersja bez kafla jest podstawowa; kafel zachowany jako `sygnet-kafel.svg` (decyzja zleceniodawcy z 3 września) | `WPLYW-NA-PORTFOLIO.md` rozdz. 8–9; rama na jasnym w złocie ciemnym `#8C6F2D`, kontrast 4,20 : 1 |

## Etap 2 — system projektowy

| Nr | Warunek | Sposób sprawdzenia |
|---|---|---|
| 2.1 | Sześć wyjść wytwarzanych z jednego źródła | `python3 design/system/narzedzia/generuj.py` |
| 2.2 | Brak rozjazdu wyjść wobec źródła | `kontrola.py` kończy się kodem 0 |
| 2.3 | Brak literałów barwy w warstwie komponentów | jw. — sekcja druga kontroli |
| 2.4 | Żadna para w użyciu nie jest oznaczona jako zabroniona | tablica tokenów, obie sekcje kontrastu |
| 2.5 | Tryb ciemny nie jest inwersją i spełnia progi | tablica tokenów, sekcja trybu ciemnego |
| 2.6 | Każdy komponent makiety odniesienia ma odpowiednik | `POKRYCIE-MAKIETY.md`, mapa w punktach 2 i 3 |
| 2.7 | Wyliczone właściwości komponentów zgodne ze wzorcem | `node narzedzia/kontrola-wzorca.js` — kod 0 |

## Etap 3 — ekrany i wzorce

| Nr | Warunek | Sposób sprawdzenia |
|---|---|---|
| 3.1 | Makiety złożone wyłącznie z klas warstwy komponentów | przegląd źródła `makiety.html` |
| 3.2 | Odpowiedź nie renderuje się bez listy źródeł | próba widoku bez źródeł |
| 3.3 | Każde zdanie z twierdzeniem ma kotwicę | przegląd treści odpowiedzi |
| 3.4 | Żeton daty odniesienia obecny i sterujący na każdym ekranie | przegląd ekranów |
| 3.5 | Produkt obsłużony w całości z klawiatury | przejście ścieżki bez myszy |
| 3.6 | Cztery stany widoku wdrożone, w tym brak pokrycia | wymuszenie każdego stanu |
| 3.7 | Zastrzeżenie w trzech wariantach, żaden pomniejszony | pomiar stopnia pisma |
| 3.8 | Audyt dostępności bez naruszeń poza okazami barwy | `node narzedzia/audyt-dostepnosci.js`; wynik wobec `AUDYT-DOSTEPNOSCI.md` |
| 3.9 | Brak sformułowań zabronionych; katalog komunikatów zgodny | `python3 narzedzia/kontrola-jezyka.py` — kod 0 |
| 3.10 | Przełomy układu wynikają ze zmierzonej miary wiersza, nie z deklaracji | `node narzedzia/kontrola-miary.js` oraz `python3 narzedzia/kontrola-przelomow.py` |
| 3.11 | Liczby podane w dokumentach zgadzają się ze zbiorem | `python3 narzedzia/kontrola-liczb.py` — dziewięć miar |
| 3.12 | Opakowanie każdego dokumentu zgodne ze swoim fragmentem | `python3 narzedzia/opakuj-dokumenty.py` — bez `--zapisz` tylko sprawdza |

## Etap 4 — materiały

| Nr | Warunek | Sposób sprawdzenia |
|---|---|---|
| 4.1 | Komplet nośników wytworzony jednym uruchomieniem — 16 formatów z wykazu, 17 plików samodzielnych (wizytówka liczona dwiema stronami) plus seria 30 przepisów i osiem klatek sygnału | `python3 materialy/narzedzia/nosniki.py` |
| 4.2 | Tekst w konturach; brak odwołań do krojów | otwarcie pliku bez zainstalowanych krojów |
| 4.3 | Spady obecne w formatach drukowanych | pomiar w pliku |
| 4.4 | Treść wewnątrz pól bezpiecznych | pomiar wobec tablicy z `SPECYFIKACJA.md` |
| 4.5 | Roll-up: dolne 500 mm bez treści | pomiar |
| 4.6 | Znak w konfiguracji zgodnej z drzewem doboru | rozdz. 3.4 księgi marki |
| 4.7 | Znak w plikach produkcyjnych odtwarza wzorzec | `python3 narzedzia/kontrola-znaku.py` — sygnet poniżej 0,10 %, kształt napisu poniżej 1,50 % |
| 4.8 | Wymiar pliku = netto + 2 × spad dla każdej pozycji wykazu | `python3 narzedzia/kontrola-spadow.py` — 18 plików, brak dopasowania zatrzymuje bramkę |
| 4.9 | Treść wewnątrz pól bezpiecznych, mierzona na renderze | `python3 narzedzia/kontrola-pol.py` — grupa `data-rola="tresc"`, okazy oznaczone `data-okaz` |
| 4.10 | Grupy treści nie nachodzą na siebie | `python3 narzedzia/kontrola-kolizji.py` — część wspólna masek par |
| 4.11 | Wymiar strony PDF zgodny z plikiem SVG | `python3 narzedzia/kontrola-portfolio.py` — 0,75 pt/px albo 2,8346 pt/mm |
| 4.12 | Barwa dla drukarni podana wzorcem Pantone, nigdy recepturą procesową | `python3 narzedzia/kontrola-barw-druku.py` — zgodność księgi ze specyfikacją |

## Odbiór końcowy

Warunek zamykający: rozpakowanie archiwum na czystym stanowisku i uruchomienie

```bash
python3 materialy/narzedzia/pobierz-kroje.py
python3 materialy/narzedzia/nosniki.py
npm install axe-core --no-save
sh narzedzia/bramka.sh <ścieżka-do-katalogu-źródłowego>
```

kończy się bez błędu i bez ręcznych poprawek.

Bramka nie jest skrótem odbioru, ale zbiera z niego wszystko, co da się sprawdzić
maszynowo. Zestawienie etapów z warunkami:

| Etap bramki | Warunki |
|---|---|
| 1 · wytworzenie wyjść tokenów | 2.1 |
| 2 · rozjazd wyjść, literały barwy, standard DL-CSS-01 | 2.2, 2.3 |
| 3 · odwołania do tokenów w CSS | 1.10 |
| 4 · przełomy układu | 3.10 |
| 5 · odsyłacze źródła | 1.6 |
| 6 · zgodność z makietą odniesienia | 2.7 |
| 7 · znak w plikach produkcyjnych | 1.7, 4.7 |
| 8 · pochodne: portfolio znaku i wymiary stron PDF | 4.11 |
| 9 · spady wobec wykazu formatów | 4.3, 4.8 |
| 10 · pola bezpieczne nośników | 4.4, 4.9 |
| 11 · kolizje treści na nośnikach | 4.10 |
| 12 · odtwarzalność materiałów | 1.4, 4.1 |
| 13 · jedno źródło ikon | 1.8 |
| 14 · liczby deklarowane w dokumentach | 3.11 |
| 15 · język: sformułowania zabronione i katalog komunikatów | 3.9 |
| 16 · barwa dla druku: wzorce Pantone | 4.12 |
| 17 · opakowania dokumentów | 3.12 |
| 18 · dostępność dokumentów | 3.8 |

Poza bramką zostają warunki wymagające oceny człowieka: kompletność zakresu (0.1, 0.2),
zgodność rysunków z księgą znaku (1.1), ilustracje naruszeń (1.2), lista kontrolna
rozdz. 12 (1.5), pokrycie makiety (2.6), treść i obsługa ekranów (3.1–3.7) oraz dobór
konfiguracji znaku na nośniku (4.6). Warunek 0.3 sprawdza się listingiem katalogu
docelowego, a nie w pakiecie.

Data przeprowadzenia ostatniego przebiegu kontrolnego: 2026-09-03 — wynik pozytywny.

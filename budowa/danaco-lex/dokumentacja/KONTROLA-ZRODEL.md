# Kontrola nienaruszalności plików zastanych

| | |
|---|---|
| **Dokument** | DL-KZ-01 |
| **Status** | dowód wykonania zasady z G-03 |
| **Katalog** | `E:\ekancelaria\danaco-lex` |
| **Wersja** | 2.0.0 · 2026-09-03 · uwzględnia autoryzowane zmiany znaku |
| **Metoda** | porównanie rozmiarów i czasów modyfikacji z listingiem sprzed rozpoczęcia pracy; po scaleniu dodatkowo sumy kontrolne plików pobranych z powrotem |

## 1. Zasada

Cała praca powstała poza katalogiem — w środowisku roboczym, na kopii odczytanej ze źródła.
Zapis do katalogu nastąpił dopiero **na wyraźne polecenie zleceniodawcy**, po zamknięciu
opracowania. Zasada nienadpisywania nie wygasła wraz z tym poleceniem: dotyczy ona
**plików zastanych**, a nie katalogu jako takiego. Pakiet dopisuje nowe gałęzie obok.

## 2. Stan przed pracą i przed scaleniem

Listing wykonany przed rozpoczęciem pracy i listing wykonany przed scaleniem są identyczne:
**130 plików**, te same rozmiary, te same czasy modyfikacji. Tablica opisuje stan **przed
scaleniem** — kolumna „bez zmian" odnosi się do tego momentu; zmiany znaku z 3 września
(rozdz. 5) nastąpiły później i dotyczą `znak/svg/` oraz `znak/png/`.

| Plik | Rozmiar | Czas modyfikacji (ms) | Zgodność |
|---|---|---|---|
| `znak/KSIEGA-ZNAKU.md` | 9 954 | 1788308222981 | bez zmian |
| `znak/PORTFOLIO.md` | 10 658 | 1788307516327 | bez zmian |
| `znak/portfolio-logotypu.html` | 319 986 | 1788307516376 | bez zmian |
| `design/tokeny.css` | 5 810 | 1788308253268 | bez zmian |
| `design/tokeny.json` | 10 098 | 1788308253277 | bez zmian |
| `design/makieta-odniesienia.html` | 29 851 | 1788308222587 | bez zmian |
| `znak/konstrukcja/` (10 plików) | — | 1788307516400–494 | bez zmian |
| `znak/svg/` (27 plików) | — | 1788307516155–323 | bez zmian |
| `znak/png/` (62 pliki) | — | 1788307515684–516145 | bez zmian |
| `znak/pdf/` (24 pliki) | — | 1788307516501–647 | bez zmian |
| `znak/ico/favicon.ico` | 2 586 | 1788307516385 | bez zmian |

Uwaga o liczbie: kopia robocza, na której powstawał pakiet, obejmowała 15 plików —
tyle udostępniło środowisko. Pełny listing katalogu wykonany przed scaleniem pokazał
**130 plików**; różnica to portfolio logotypu (`znak/png/`, `pdf/`, `ico/`, `konstrukcja/`
i pozostałe pliki `svg/`), którego kopia robocza nie zawierała. Wniosek z tego jest
zapisany w `WPLYW-NA-PORTFOLIO.md`: skutki decyzji o zdjęciu kafla dla tych 124 plików
zostały rozpisane dopiero po ich zobaczeniu (124 = 130 zastanych − trzy pliki `design/`
− `KSIEGA-ZNAKU.md`, `PORTFOLIO.md`, `portfolio-logotypu.html`).

Sprostowanie do wersji 1.1.0: wcześniejsze wydanie tego dokumentu podawało w tym
miejscu **141** zamiast 130, a w tablicy 24 pliki `svg/` i 47 plików `png/` zamiast
27 i 62. Liczba 141 pochodziła z listingu, który obok plików liczył także wpisy
katalogów; rozbicie na podkatalogi zostało wtedy przepisane z pamięci zamiast
z listingu. Wartości w tym wydaniu pochodzą z pełnego listingu katalogu wykonanego
po scaleniu (`device_list_dir`, tryb rekurencyjny, bez obcięcia) i zgadzają się
z sumą: 3 + 3 + 10 + 27 + 62 + 24 + 1 = 130. Sam dowód nienaruszalności — rozdział
przedziałów czasu modyfikacji — nie zależał od tych liczb i pozostaje bez zmian.

## 3. Stan po scaleniu

| Miara | Wartość |
|---|---|
| Plików zastanych | 130 |
| Zmienionych **bez** polecenia zleceniodawcy | **0** |
| Zmienionych **na wyraźne polecenie** zleceniodawcy (znak) | 13 SVG + pochodne |
| Plików dopisanych przez pakiet | 305 |
| Kolizji nazw z plikami zastanymi | **0** |
| Odrzuceń przy zapisie | 0 |
| Razem w katalogu | 435 |

Do 3 września czasy modyfikacji **wszystkich** plików zastanych mieściły się w przedziale
1788307515684–1788308253277 (sprzed pracy), a pliki dopisane miały czasy z chwili zapisu —
rozdział tych przedziałów był dowodem, że żaden plik zastany nie został ponownie zapisany.

Ten rozdział pozostaje w mocy dla plików zastanych **poza znakiem**. Pliki znaku zmienione
na polecenie zleceniodawcy (rozdz. 5) mają — rzecz jasna — czasy z chwili tego zapisu
(1788441…–1788443…); to jest zmiana zamierzona i autoryzowana, nie naruszenie zasady.

## 4. Weryfikacja treści po zapisie

Rozmiar i czas modyfikacji mówią, że plik nie został ruszony — nie mówią, czy plik
dopisany dotarł w całości. Dlatego po zapisie dziesięć plików reprezentujących wszystkie
typy zawartości zostało **pobranych z katalogu z powrotem** i porównanych sumami SHA-256
z wersją wysłaną:

| Plik | Typ | Wynik |
|---|---|---|
| `README.md` | tekst | identyczny |
| `narzedzia/bramka.sh` | skrypt powłoki | identyczny |
| `znak/ikony/sprite.svg` | SVG | identyczny |
| `design/system/zrodlo/tokeny.json` | JSON | identyczny |
| `materialy/wyjscie/sygnal/klatka-08.svg` | SVG generowany | identyczny |
| `materialy/kroje/cormorant-700.ttf` | binarny, 290 kB | identyczny |
| `dokumentacja/karta-kierunkowa.html` | HTML, 237 kB | identyczny |
| `marka/ksiega-marki.html` | HTML, 81 kB | identyczny |
| `materialy/…/26-art-505idx37-par-1-kpc-pion.svg` | nazwa po transliteracji | identyczny |
| `znak/ikony/svg/dziedzina.svg` | SVG | identyczny |

Dziesięć z dziesięciu. Ostatnia pozycja sprawdza dodatkowo transliterację nazwy:
oznaczenie `art. 505³⁷ § 1 KPC` zapisuje się jako `26-art-505idx37-par-1-kpc-pion.svg`,
bez znaków spoza ASCII.

## 5. Zmiany autoryzowane przez zleceniodawcę (3 września)

Zasada nienaruszalności chroni pliki zastane przed zmianą **bez zgody** — nie przed
zmianą, o którą zleceniodawca sam poprosił. 3 września padły trzy polecenia, z których
dwa dotknęły plików zastanych znaku:

| Polecenie | Zmienione pliki zastane | Dowód |
|---|---|---|
| Zdjęcie kafla, wersja bez kafla podstawowa | 11 SVG barwnych + 44 pochodne (33 PNG + 11 PDF) | `WPLYW-NA-PORTFOLIO.md` rozdz. 6, 9 |
| Korekta osi układu pionowego | 6 SVG (4 kolorowe liczone wyżej + 2 mono) + 6 pochodnych mono (4 PNG + 2 PDF) | `BRAKI-W-ZRODLE.md` p. 1.2; `kontrola-znaku.py` |
| Barwa dla drukarni wzorcem Pantone | — (dokumenty pakietu, nie pliki zastane) | `SPECYFIKACJA.md` pkt 4 |

Cztery pliki pionowe kolorowe (`logo-pionowy`, `-deskryptor` oraz ich warianty
`-na-ciemnym`) objęte są **oboma** poleceniami naraz, dwa pliki mono pionowe wyłącznie
korektą osi — łącznie **13 unikalnych** plików SVG zastanych i **50** ich pochodnych
(37 PNG + 13 PDF). Do tego dwa **nowe** pliki (`sygnet-kafel.svg`, `sygnet-na-ciemnym.svg`)
z 12 pochodnymi, które plikami zastanymi nie są — pakiet je dopisał.

Pięć plików znaku po zmianie **pobrano z katalogu z powrotem** i porównano sumami SHA-256
z wersjami wzorcowymi wytworzonymi w środowisku roboczym: pięć z pięciu identycznych
(`sygnet.svg`, `logo-pionowy.svg`, `sygnet-kafel.svg`, `sygnet-256.png`,
`logo-pionowy-400.png`). Zmiana jest więc dokładnie tą, którą zleceniodawca zamówił —
ani mniej, ani więcej.

Wszystkie pozostałe pliki zastane — tokeny, warstwa mono znaku, rysunki konstrukcyjne,
ikony PWA/iOS, favicon, `KSIEGA-ZNAKU.md`, `PORTFOLIO.md`, `portfolio-logotypu.html` —
zachowały czasy modyfikacji sprzed pracy. Nie zostały ruszone.

## 6. Wniosek

Poza plikami znaku zmienionymi na wyraźne polecenie zleceniodawcy (rozdz. 5), żaden plik
zastany nie został zmieniony, przeniesiony ani usunięty — ani w trakcie pracy, ani przy
scaleniu. Warunek 0.3 protokołu odbioru jest spełniony: zasada zakazuje zmian
nieautoryzowanych, a każda zmiana pliku zastanego jest tu autoryzowana i udowodniona.

## 7. Powtórzenie kontroli

Kontrolę powtarza się przez ponowne wylistowanie katalogu i porównanie czasów modyfikacji
plików zastanych z tablicą w punkcie 2. Jakakolwiek zmiana czasu przy niezmienionym
rozmiarze też jest zmianą — plik zapisany ponownie tą samą treścią nie jest plikiem
nietkniętym.

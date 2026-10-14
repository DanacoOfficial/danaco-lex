# Danaco LEX — nośniki reklamowe, promocyjne i identyfikacyjne

| | |
|---|---|
| **Dokument** | DL-NO-01 |
| **Status** | wiążący dla produkcji |
| **Wersja** | 1.1.0 · 2026-09-03 · barwa specyfikowana wzorcem Pantone |
| **Wytwarzanie** | `narzedzia/nosniki.py` — jedno uruchomienie odtwarza komplet |
| **Źródło barw** | `../design/system/zrodlo/tokeny.json` |
| **Kroje** | `kroje/` — Cormorant Garamond 700, Plus Jakarta Sans 600/700, IBM Plex Mono 400 (SIL OFL 1.1) |

## 1. Zasada wytwarzania

**[NIENEGOCJOWALNE]** Pliki produkcyjne powstają przez uruchomienie generatora, nie przez
edycję w programie graficznym. Poprawka nośnika to poprawka parametru w `nosniki.py`
i ponowne wytworzenie kompletu. Ręcznie zmieniony plik traci zgodność z tokenami.

**[NIENEGOCJOWALNE]** Tekst jest konturem, nie odwołaniem do kroju. Pliki otwierają się
identycznie na każdym stanowisku, bez instalacji krojów, i nie da się ich przypadkiem
przełamać podmianą kroju w drukarni.

## 2. Wykaz formatów

| Nośnik | Wymiar | Jednostka | Spad | Uwaga produkcyjna |
|---|---|---|---|---|
| Billboard | 6000 × 3000 | mm | 30 mm | Zdanie do pięciu słów; krój danych nie występuje |
| Citylight | 1200 × 1800 | mm | 10 mm | Wykaz przepisów jest treścią główną |
| Roll-up | 850 × 2000 | mm | 20 mm | Dolne 500 mm to strefa martwa — bez treści |
| Wizytówka awers | 85 × 55 | mm | 3 mm | Papier barwiony w masie 350 g; znak pod folię |
| Wizytówka rewers | 85 × 55 | mm | 3 mm | Podłoże kremowe |
| Okładka udostępniania | 1200 × 630 | px | — | Jeden szablon dla strony głównej, aktu i orzeczenia |
| Format społecznościowy kwadrat | 1080 × 1080 | px | — | Seria „jeden przepis dziennie”; szablon z polami do podmiany |
| Format społecznościowy pion | 1080 × 1920 | px | — | Wariant na podłożu kremowym |
| Papier firmowy | 210 × 297 | mm | 3 mm | Nagłówek w polu 25 mm; marginesy 25/20/25/20 mm |
| Koperta | 220 × 110 | mm | 3 mm | DL |
| Teczka na dokumenty | 220 × 307 | mm | 5 mm | Nadruk motywu giloszowego w kryciu 12 % |
| Baner prostokątny | 300 × 250 | px | — | Wersja statyczna i trzyklatkowa |
| Baner prostokątny duży | 336 × 280 | px | — | jw. |
| Baner pas | 728 × 90 | px | — | Znak po lewej, zdanie skrócone |
| Baner pas mobilny | 320 × 100 | px | — | jw. |
| Baner wieża | 160 × 600 | px | — | Wykaz przepisów wraca |

## 3. Pola bezpieczne

**[REGUŁA]** Billboard i citylight: 5 % krótszego boku z każdej strony.
Roll-up: 80 mm z boków, 120 mm od góry, 500 mm od dołu (strefa martwa).
Górna wartość to szyna montażowa z zapasem, a nie odpowiednik strefy martwej —
na roll-upie zasłania stolik i nogi, czyli **dół**. Pierwsza wersja tablicy
podawała 300 mm także od góry, co zepchnęłoby nagłówek poniżej linii wzroku
i oddało najlepiej widoczną część nośnika pod pustkę.
Wizytówka: 8 mm od krawędzi netto.
Papeteria — dwie różne miary, których nie wolno mylić: **pole tekstu** to
20 mm z boków, 18 mm od góry i 25 mm od dołu (tam wchodzi treść listu),
a **pole bezpieczne** to 8 mm od krawędzi netto. Stopka papieru firmowego
stoi poniżej pola tekstu i to jest poprawne — jej granicą jest pole bezpieczne.
Pierwsza wersja tablicy podawała tylko pole tekstu, przez co stopka wyglądała
na naruszenie reguły, którą spełnia.
Formaty społecznościowe: 80 px (kwadrat), 90 px (pion).
Banery sieciowe: 16 px, przy formatach poniżej 200 px szerokości — 12 px.

## 4. Barwy i uszlachetnienia

**[NIENEGOCJOWALNE]** Specyfikacja barwy przekazywana drukarni jest **zawsze wzorcem
Pantone**, nigdy recepturą CMYK. Wzorzec jest przedmiotem fizycznym: drukarnia dobiera
farbę do wzornika, a odbitka próbna jest oceniana wobec wzornika, nie wobec monitora
i nie wobec wydruku biurowego. Rozkład na farby procesowe — jeżeli technika go wymaga —
należy do drukarni i nie jest wartością wiążącą w tej specyfikacji; przypisanie takiego
rozkładu do marki przenosiłoby na projekt odpowiedzialność za maszynę, papier i warunki
suszenia, których projekt nie zna.

| Zastosowanie | Ekran | Wzorzec dla drukarni | Uszlachetnienie |
|---|---|---|---|
| Podłoże ciemne | `#0C1F14` | Pantone 5535 C | — |
| Zieleń wiodąca | `#2D6B48` | Pantone 7729 C | — |
| Złoto | `#AE8A38` | Pantone 872 C (metaliczny) | folia Kurz Luxor 220 |
| Krem | `#F3F1EB` | papier barwiony w masie — bez zadruku tła | — |
| Zieleń członu „Danaco” w kontrze | `#4FA87D` | wyłącznie ekran | — |

**[REGUŁA]** Wartości Pantone w tej tablicy są **propozycją do potwierdzenia wzornikiem**
przy pierwszym zleceniu. Potwierdzenie polega na przyłożeniu wachlarza Pantone Solid
Coated i Uncoated do wybranego podłoża — dopiero wtedy numer staje się wiążący i wraca
do tej tablicy jako ustalony. Numer przyjęty z monitora nie jest ustaleniem.

**[REGUŁA]** Złoto Pantone 872 C jest barwą metaliczną: nie ma odpowiednika w farbach
procesowych i nie wolno go zastępować rozkładem procesowym. Tam, gdzie technika nie
pozwala na farbę dodatkową (druk cyfrowy, wielki format), złoto wychodzi jako folia
albo jako barwa zastępcza `#AE8A38` z adnotacją, że nie jest to barwa marki.

**[REGUŁA]** Folia i lakier nie występują na nośnikach wielkoformatowych (billboard,
citylight, roll-up, ścianka). Na tych nośnikach złoto jest farbą.

**[REGUŁA]** Podłoże kremowe uzyskuje się papierem barwionym w masie, nie zadrukiem
tła. Zadruk daje inną fakturę na krawędzi cięcia i inaczej się starzeje.

## 5. Kontrola przed oddaniem do druku

1. Plik pochodzi z katalogu `wyjscie/`, wytworzony bieżącym uruchomieniem generatora.
2. Wymiar netto zgodny z tablicą w punkcie 2; spad obecny po każdej stronie.
3. Cała treść wewnątrz pola bezpiecznego z punktu 3.
4. Tekst w konturach — plik nie odwołuje się do żadnego kroju.
5. Znak w konfiguracji zgodnej z drzewem doboru księgi marki (rozdz. 3.4).
6. Pole ochronne znaku **a** = 1/4 boku sygnetu zachowane, także wobec krawędzi formatu.
7. Barwy z tablicy w punkcie 4; w zamówieniu podany wzorzec Pantone, nie receptura
   procesowa; złoto na podłożu kremowym nie występuje jako tekst.
8. Dla roll-upu: dolne 500 mm nie zawiera treści.

## 6. Seria społecznościowa

Seria „jeden przepis dziennie" powstaje z jednego pliku danych
`dane/przepisy-seria.json` — trzydzieści pozycji, każda w dwóch formatach.

```bash
python3 narzedzia/seria-social.py
```

**[REGUŁA]** Redakcja podmienia treść w pliku danych i uruchamia skrypt. Nie edytuje
plików wynikowych — te są wytwarzane, nie utrzymywane.

Łamanie wierszy liczone jest z rzeczywistych szerokości glifów kroju, a stopień pisma
zmniejsza się automatycznie, gdy cytat nie mieści się w sześciu wierszach (kwadrat)
lub siedmiu (pion). Dzięki temu napis nigdy nie wychodzi poza pole bezpieczne,
niezależnie od długości przepisu.

**[NIENEGOCJOWALNE]** Treści w pliku danych są skrótami redakcyjnymi. Przed publikacją
redakcja podstawia zweryfikowane brzmienie jednostki redakcyjnej z bazy — post
z brzmieniem niezgodnym z tekstem urzędowym podważa wiarygodność całego serwisu.

## 7. Sygnał wideo

Trzysekundowa sekwencja otwierająca i zamykająca materiały wideo.

```bash
python3 narzedzia/sygnal-wideo.py
```

Powstaje plik animowany 1920 × 1080 (SVG z animacją SMIL, tekst w konturach),
osiem klatek kluczowych do montażu oraz podgląd w przeglądarce.

Przebieg: rama rysuje się jedną linią od lewego górnego narożnika (0,00–1,20 s),
litery pojawiają się kolejno (1,10–1,75 s), napis wchodzi z przesunięciem 18 jednostek
(1,80–2,30 s), spokój do końca (2,30–3,00 s).

**[NIENEGOCJOWALNE]** Bez obrotu i bez skalowania znaku. Ruch odbywa się wyłącznie
po ścieżce ramy — widz ogląda, jak znak jest zbudowany, a nie jak wpada w kadr.
Punkt 3 katalogu naruszeń obowiązuje także w ruchu.

## 8. Wyjścia

Dla każdego formatu generator wytwarza trzy pliki w katalogu `wyjscie/`:

- `*.svg` — plik roboczy i produkcyjny, tekst w konturach;
- `*.pdf` — plik do drukarni;
- `*.png` — podgląd kontrolny (szerokość 1400 px).

Plik `wyjscie/WYKAZ.json` zawiera spis pozycji z rozmiarami — służy do kontroli
kompletności paczki przekazywanej do produkcji.

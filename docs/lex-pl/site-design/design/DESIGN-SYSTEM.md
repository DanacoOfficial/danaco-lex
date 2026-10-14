# Danaco LEX — DESIGN-SYSTEM

| | |
|---|---|
| **Dokument** | DL-DS-01 |
| **Status** | wiążący; dokument nadrzędny dla księgi znaku i dla DESIGN-VIEW |
| **Wersja** | 1.0.0 · 2026-09-03 |
| **Docelowe położenie po scaleniu** | `danaco-lex/design/DESIGN-SYSTEM.md` |
| **Źródło wartości** | `zrodlo/tokeny.json` — jedyne źródło prawdy |
| **Kontrola** | `narzedzia/kontrola.py`, `narzedzia/generuj.py` |
| **Powód powstania** | `KSIEGA-ZNAKU.md` wskazuje ten dokument jako nadrzędny; makieta odniesienia powołuje rozdz. 6.5 i 6.6; dokument nie istniał |

Numeracja rozdziałów jest wiążąca — inne dokumenty odsyłają do niej po numerze.

## 1. Zakres i hierarchia

Dokument opisuje **wartości i reguły ich użycia**. Nie opisuje widoków (to `DESIGN-VIEW.md`)
ani konstrukcji znaku (to księga znaku).

Hierarchia rozstrzygania:

1. `KSIEGA-ZNAKU.md` — wymiary, barwy i metryki znaku;
2. **ten dokument** — wartości systemu i reguły ich użycia;
3. `DESIGN-VIEW.md` — budowa widoków;
4. `STANDARD-CSS.md` — zapis w kodzie.

## 2. Trzy warstwy własności

| Warstwa | Zakres | Tryb zmiany |
|---|---|---|
| **Wspólna** | paleta, kroje, promienie, cienie, ruch, siatka, przyciski, pola, nagłówek, stopka | zmiana wymaga zgody obu właścicieli produktów rodziny i wydania po obu stronach |
| **Rodzinna** | znak, deskryptor, barwy znaku zależne od podłoża | ta sama konstrukcja, inne parametry produktu |
| **Własna Danaco LEX** | stan prawny, kotwica, wyróżnienie trafienia, oś wersji, gęstość, krój danych | zmiana wyłącznie po stronie Danaco LEX |

**[NIENEGOCJOWALNE]** Każdy nowy token dostaje przypisaną warstwę. Token bez warstwy
nie wchodzi do wydania.

## 3. Architektura tokenów

Trzy poziomy i jeden kierunek zależności:

```
wartość (#2D6B48)  →  znaczenie (--color-brand-primary)  →  rola (--color-stan-obowiazujacy)
```

**[NIENEGOCJOWALNE]** Komponent sięga po poziom trzeci albo drugi. Nigdy po pierwszy.
Kontrola odrzuca każdy literał barwy poza plikiem poziomu pierwszego.

Uzasadnienie: bez tej separacji zmiana odcienia zieleni marki zmienia „przy okazji"
barwę stanu prawnego — czyli informację o obowiązywaniu przepisu.

## 4. Potok wydawniczy

Źródłem jest `zrodlo/tokeny.json` w formacie W3C Design Tokens. Generator wytwarza sześć wyjść:
arkusz CSS, warstwę Tailwind, stałe TypeScript, zmienne Figmy, paletę ASE do druku
i tablicę dokumentacyjną z pomiarem kontrastu.

**[NIENEGOCJOWALNE]** Wyjścia nie są edytowane ręcznie. Kontrola porównuje sumy kontrolne
wyjść z wygenerowanymi ze źródła; rozjazd zatrzymuje wydanie.

## 5. Typografia

Trzy kroje, trzy rozłączne role:

| Rola | Krój | Zastosowanie |
|---|---|---|
| Display | Cormorant Garamond | znak, tytuły, nagłówki odpowiedzi |
| Interfejs | Plus Jakarta Sans | treść bieżąca, etykiety, deskryptor |
| Dane prawne | IBM Plex Mono | sygnatury, oznaczenia jednostek, pozycje dzienników, daty wersji |

**[NIENEGOCJOWALNE]** Krój nie przechodzi między rolami. Sygnatura złożona krojem
proporcjonalnym rozjeżdża się w kolumnie i uniemożliwia porównanie wzrokiem.

Skala: stopień bazowy 15 px, mnożnik 1,25 dla nagłówków szeryfowych i 1,125 dla interfejsu.
Miara kolumny dwuwartościowa: `--measure-akt` 68ch, `--measure-odpowiedz` 62ch.
Interlinia treści prawnej 1,7 — wyżej niż w marce siostrzanej, bo czytelnik wraca wzrokiem
do tego samego akapitu wielokrotnie.

Skład polski: cudzysłowy „ ", półpauza z odstępami jako myślnik zdaniowy, spacja
nierozdzielająca po jednoliterowych spójnikach i w oznaczeniach (`art.&nbsp;118`, `§&nbsp;1`).

## 6. Kolor

### 6.1 Skala marki

Dziesięć stopni zieleni (`brand-50` … `brand-900`) i cztery stopnie złota
(`gold-hover`, `gold`, `gold-dark`, `gold-darker`). Warstwa wspólna, bez zmian wobec
e-kancelaria.app.

### 6.2 Role powierzchni i tekstu

Podłoże strony `bg-page`, powierzchnia `bg-surface`, powierzchnia druga `bg-surface-2`,
podłoże ekranu otwarcia `bg-hero`. Tekst: `text-primary`, `text-secondary`, `text-muted`
oraz trzy odpowiedniki w kontrze.

### 6.3 Barwa znaku zależna od podłoża

| Podłoże | Rama i pierwsza litera | Pozostałe litery | Kontrast ramy |
|---|---|---|---|
| Ciemne | `znak-rama-na-ciemnym` `#AE8A38` | krem | 5,31 : 1 |
| Jasne (biel) | `znak-rama-na-jasnym` `#8C6F2D` | `brand-700` | 4,74 : 1 |
| Jasne (krem) | `znak-rama-na-jasnym` `#8C6F2D` | `brand-700` | 4,20 : 1 |

**[REGUŁA]** Barwę ustawia pojemnik przez własność niestandardową; znak ją odczytuje.
Znak nie sprawdza, na czym stoi.

### 6.4 Rozszerzenie właściwe bazie prawnej

Cztery barwy stanu: obowiązujący, uchylony, przyszły, archiwalny — każda z barwą treści
i barwą tła. To jedyne rozszerzenie palety w Danaco LEX.

**[NIENEGOCJOWALNE]** Barwa stanu nie jest barwą marki użytą ozdobnie. Element, który nie
niesie stanu prawnego, nie dostaje barwy stanu.

### 6.5 Kolor nigdy nie jest jedynym nośnikiem stanu

**[NIENEGOCJOWALNE]** Stan prawny przekazuje się **słowem i barwą jednocześnie**.
Znacznik złożony z samej kropki, samego tła albo samej barwy tekstu jest błędem.

Reguła obejmuje także różnice w porównaniu brzmień: dodane i usunięte oznacza się
barwą **i** krojem (podkreślenie, przekreślenie) — patrz `DESIGN-VIEW.md`, rozdz. 7.

Uzasadnienie nie jest wyłącznie formalne: odbiorca rozróżniający barwy inaczej albo
czytający wydruk jednobarwny musi odróżnić przepis obowiązujący od uchylonego.
Pomyłka na tym rozróżnieniu jest w bazie prawnej pomyłką kosztowną.

### 6.6 Pary zabronione

Tablica kontrastu jest generowana z tokenów przy każdym wydaniu, nie przepisywana ręcznie.
Pary poniżej progu są **zabronione**, nie „odradzane".

| Para | Kontrast | Werdykt |
|---|---|---|
| złoto marki `#AE8A38` na kremie `#F3F1EB` | 2,86 : 1 | **zabronione** |
| złoto marki na bieli | 3,23 : 1 | dopuszczone tylko dla grafiki |
| złoto ciemne `#8C6F2D` na kremie | 4,20 : 1 | dopuszczone |
| krem na `brand-900` | 15,22 : 1 | dopuszczone |

Progi: 4,5 : 1 dla tekstu, 3 : 1 dla grafiki i tekstu powiększonego.

**[NIENEGOCJOWALNE]** Mierzone są także **pary złożone**: treść na tle półprzezroczystym
nałożonym na podłoże. Plakietka wygląda tak samo na bieli i na kremie, a kontrast jest inny —
tu systemy zawodzą po cichu.

| Para złożona | Na powierzchni | Na podłożu strony |
|---|---|---|
| kotwica na plakietce | 5,50 : 1 | 4,91 : 1 |
| stan obowiązujący | 5,50 : 1 | 4,91 : 1 |
| stan uchylony | 5,85 : 1 | 5,23 : 1 |
| stan wchodzi w życie | 6,00 : 1 | 5,37 : 1 |
| wersja archiwalna | 6,29 : 1 | 5,59 : 1 |

Pomiar par złożonych wykrył w pierwszym przebiegu dwa odstępstwa: stan uchylony
(4,08 : 1) i wersja archiwalna (4,06 : 1) na podłożu kremowym. Oba dotyczyły
najważniejszego komponentu produktu — znacznika mówiącego, czy przepis obowiązuje.
Barwy treści obu stanów pogłębiono; są to tokeny warstwy własnej, więc zmiana nie dotknęła
warstwy wspólnej rodziny.

**[REGUŁA]** Okazy par zabronionych w tablicach dokumentacyjnych są dozwolone i oznaczone
`aria-hidden`; tablica bez pary negatywnej przestaje uczyć, dlaczego reguła istnieje.

## 7. Elewacja

Pięć stopni cienia odpowiada pięciu poziomom uniesienia: powierzchnia płaska (brak),
karta (`sm`), element unoszony kursorem (`md`), warstwa nakładana (`lg`), okno (`xl`).

**[REGUŁA]** Cień nie występuje na elemencie, który nie unosi się nad tłem.
Wszystkie cienie mają barwę `rgba(12,31,20,·)` — czarny cień na kremie daje szarość
obcą palecie.

## 8. Promienie i krawędzie

`--radius-input` 0,5 rem, `--radius-button` 0,75 rem, `--radius-card` 1 rem,
`--radius-modal` 1,5 rem. Promień kafla znaku (21,9 % boku) należy do księgi znaku
i nie jest tokenem systemu.

Krawędź niesie znaczenie „osobny obiekt". **[REGUŁA]** Najechanie kursorem podnosi tło,
nie krawędź — krawędź jest już zajęta przez wskazanie.

## 9. Ruch

Cztery czasy (100 / 200 / 300 / 500 ms) i dwie krzywe: standardowa i sprężysta,
ta druga zarezerwowana dla pojawienia się okna.

**[NIENEGOCJOWALNE]** Ruch nie opóźnia dostępu do treści prawnej. Animowany jest stan
pośredni, nie tekst odpowiedzi. Przy `prefers-reduced-motion: reduce` zostaje wyłącznie
przejście krycia 100 ms.

## 10. Tryb ciemny

**[NIENEGOCJOWALNE]** Tryb ciemny to podmiana wartości tokenów, nie osobny zestaw reguł
komponentów, i nie inwersja palety.

Podstawą jest `#0C1F14` — ten sam kolor, który w trybie jasnym niesie ekran otwarcia.
Powierzchnie są jego rozjaśnieniami. Złoto jaśnieje o jeden stopień. Barwy stanu mają
własne odpowiedniki: czerwień uchylenia podnosi się do `#E88C80`, inaczej spada poniżej progu.

Wszystkie pary trybu ciemnego są mierzone tym samym narzędziem co pary trybu jasnego.

## 11. Siatka i przełomy

Układ produktu jest siatką trzykolumnową, nie dwunastokolumnowym rastrem. Powód jest
treściowy: trzy kolumny odpowiadają trzem rolom — **gdzie jestem** (nawigacja aktu),
**co czytam** (odpowiedź i treść), **jaki to ma stan** (stan prawny, oś wersji).
Raster o stałej liczbie kolumn wprowadzałby podziały, które żadnej z tych ról nie niosą.

| Token | Wartość | Co się dzieje poniżej |
|---|---|---|
| `uklad/przelom-czytnik` | 1200 px | kolumna kontekstu schodzi pod treść; nawigacja zostaje |
| `uklad/przelom-uklad` | 900 px | jedna kolumna; nawigacja jako szuflada, kontekst jako arkusz wysuwany |
| `uklad/przelom-telefon` | 600 px | ciaśniejsze marginesy treści, pasek na `navbar-h-mobile` |

**[REGUŁA]** O przełomie decyduje **miara wiersza, nie nazwa urządzenia**. Kolumna
środkowa niesie `measure-odpowiedz` = 62 znaki i `measure-akt` = 68 znaków. Przy kroju
tekstowym w stopniu 15 px daje to zmierzone **496 px** i **544 px**.

Stąd arytmetyka przełomów — szerokość treści to szerokość okna pomniejszona o kolumny
boczne i wcięcia kolumny środkowej (2 × 24 px):

| Układ | Szerokość treści | Miara aktu pęka przy | Przełom | Zapas |
|---|---|---|---|---|
| trzy kolumny (236 + 300) | `W − 584` | 1128 px | **1200 px** | 72 px |
| dwie kolumny (236) | `W − 284` | 828 px | **900 px** | 72 px |

Przełom wypada **powyżej** granicy, a nie na niej: przełączenie ma nastąpić, zanim wiersz
zrobi się ciasny, nie w chwili, gdy miara już jest złamana. Zapas 72 px to trzy wcięcia
podstawowe — tyle, żeby przy zmianie stopnia pisma o krok w górę reguła nadal się broniła.

Dlatego przełomy nie odpowiadają rozmiarom popularnych urządzeń i nie należy ich do nich
dopasowywać. **Zmiana szerokości kolumn bocznych albo stopnia pisma unieważnia tę tabelę** —
przelicza się ją wtedy od nowa, a nie dostraja przełom „na oko".

### 11.1. Jedyny literał w systemie

CSS nie przyjmuje `var()` w zapytaniu medialnym. Szerokość przełomu jest więc jedyną
wartością tokenu, która w arkuszu musi wystąpić jako liczba. Rozwiązanie:

- źródłem pozostaje `uklad/przelom-*` w `tokeny.json`;
- warstwa komponentów zapisuje liczbę i opatruje ją odsyłaczem do tokenu;
- preset Tailwinda wyprowadza przełomy jako `screens`, więc kod produktu buduje
  zapytania z tego samego źródła;
- `narzedzia/kontrola-przelomow.py` odrzuca każdą szerokość w warstwie komponentów,
  która nie odpowiada tokenowi, oraz każdą liczbę w dokumentach normatywnych podaną
  po słowie „poniżej"/„powyżej", która się z tokenem rozjeżdża.

Kontrola wchodzi do bramki. Bez niej przełom w arkuszu, przełom w prozie i przełom
w presecie rozjeżdżają się bezobjawowo — żaden z tych plików nie odwołuje się do
pozostałych.

### 11.2. Pojemniki

| Token | Wartość | Zastosowanie |
|---|---|---|
| `uklad/container-narrow` | 800 px | dokumenty czytane w całości: regulamin, o projekcie |
| `uklad/container-max` | 1400 px | powłoka produktu |
| `uklad/container-wide` | 1600 px | zestawienia i porównania brzmień |

## 12. Gęstość widoku

Trzy ustawienia sterowane atrybutem `data-gestosc` przestawiają trzy tokeny: wysokość
wiersza i dwa wcięcia. **[REGUŁA]** Komponent listy nie ma własnych wartości wysokości.

## 13. Dostępność

Progi kontrastu z rozdz. 6.6. Widoczny stan ogniskowania na każdym elemencie interaktywnym
(`--shadow-focus`). Pełna obsługa z klawiatury. Stan nigdy przekazywany samą barwą (rozdz. 6.5).

Audyt narzędziowy dokumentów pakietu: `narzedzia/audyt-dostepnosci.js`, wyniki
w `dokumentacja/AUDYT-DOSTEPNOSCI.md`.

## 14. Inwentarz komponentów

Warstwa komponentów liczy 97 klas i pokrywa wszystkie 65 pozycji makiety odniesienia —
mapa odpowiedników w `POKRYCIE-MAKIETY.md`.

**[REGUŁA]** Komponent bez wpisu w inwentarzu nie wchodzi do wdrożenia.

## 15. Lista kontrolna wydania

1. `python3 narzedzia/generuj.py` wytwarza sześć wyjść bez błędu.
2. `python3 narzedzia/kontrola.py` kończy się kodem 0.
3. Żadna para w użyciu nie jest oznaczona jako zabroniona.
4. Nowy token ma przypisaną warstwę własności.
5. Tryb ciemny przelicza wszystkie nowe pary.
6. Stan nigdzie nie jest przekazywany samą barwą.
7. Audyt dostępności bez nowych naruszeń.
8. Mapa pokrycia makiety odniesienia aktualna.

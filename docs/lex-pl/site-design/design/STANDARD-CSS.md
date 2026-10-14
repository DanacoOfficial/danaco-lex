# Danaco LEX — standard CSS

| | |
|---|---|
| **Dokument** | DL-CSS-01 |
| **Status** | wiążący dla całego kodu stylów Danaco LEX |
| **Wersja** | 1.0.0 · 2026-09-03 |
| **Warstwa tokenów** | `wyjscie/tokeny.css` (generowana) |
| **Warstwa komponentów** | `komponenty/komponenty.css` (pisana ręcznie) |
| **Kontrola** | `narzedzia/kontrola.py` — kod 1 zatrzymuje wydanie |
| **Dokument nadrzędny** | `../marka/ksiega-marki.html` |

## 1. Podział na warstwy

Kod stylów ma dokładnie trzy warstwy i jeden kierunek zależności:

```
tokeny.css  ←  komponenty.css  ←  arkusz widoku
   (generowana)     (pisana)        (pisany)
```

**[NIENEGOCJOWALNE]** Zależność nigdy nie biegnie w drugą stronę. Komponent nie wie,
w jakim widoku stoi; widok nie zmienia wnętrza komponentu selektorem potomnym.

**[NIENEGOCJOWALNE]** `tokeny.css` jest wyjściem generatora. Ręczna edycja tego pliku
jest błędem wykrywanym przez kontrolę — zmiana idzie do `zrodlo/tokeny.json`.

## 2. Zakaz literałów

**[NIENEGOCJOWALNE]** W warstwie komponentów i w arkuszach widoku nie występuje literał
barwy: ani `#RRGGBB`, ani `rgb()`, ani `rgba()`, ani nazwa barwy CSS.

Dopuszczone jest wyłącznie odwołanie `var(--color-…)`. Kontrola przegląda pliki
`.css`, `.ts` i `.tsx` w katalogu komponentów i zgłasza każdy wiersz z literałem,
który nie zawiera `var(--`.

Uzasadnienie: barwa wpisana wprost przeżywa każdą zmianę marki i wypływa dwa lata później
na jednym ekranie, którego nikt nie sprawdził.

## 3. Nazewnictwo

Konwencja blokowa z przedrostkiem produktu:

```
.lx-blok
.lx-blok__element
.lx-blok--wariant
```

**[REGUŁA]** Nazwa opisuje funkcję, nie wygląd i nie metaforę. `.lx-stan--uchylony`,
nie `.lx-stan--czerwony`. `.lx-jednostka--wskazana`, nie `.lx-jednostka--zolta`.

**[REGUŁA]** Nazwy są polskie, tak jak cała dokumentacja i słownik pojęć produktu.
Wyjątkiem są nazwy własne technologii i właściwości CSS.

**[ZALECENIE]** Zagnieżdżenie kończy się na elemencie. Element elementu
(`.lx-blok__element__cos`) jest znakiem, że powstał nowy blok.

## 4. Specyficzność

**[REGUŁA]** Selektor komponentu ma jeden poziom klasy. Wariant dokłada drugi.
Selektor typu (`div`, `p`, `span`) nie występuje w warstwie komponentów.

**Wyjątek [REGUŁA]:** dopuszczone są selektory typu dla elementów, które niosą znaczenie
i których nie da się zastąpić klasą bez utraty tego znaczenia — `ins`, `del`, `mark`,
`sup`, `strong`. Zastąpienie `<del>` elementem `<span class="…">` odbiera czytnikowi ekranu
informację, że fragment został usunięty. Wykaz jest zamknięty; `<b>` do niego nie należy —
pogrubienie bez znaczenia semantycznego zapisuje się klasą.

**[REGUŁA]** `!important` jest zabronione poza warstwą narzędziową stanu
(`[hidden]`), gdzie jest wymuszone przez kolejność kaskady.

**[ZALECENIE]** Deklaracje układu (`display`, `grid-template`, `gap`, `padding`)
przed deklaracjami zdobniczymi (`background`, `border`, `box-shadow`, `color`).
Ułatwia przegląd: pierwsze linie mówią, gdzie element stoi, kolejne — jak wygląda.

## 5. Odstępy

**[NIENEGOCJOWALNE]** Odstępy **między rodzeństwem** daje `gap` w kontenerze flex lub grid,
nie margines na dziecku. Margines własny bloku wobec treści poprzedzającej jest dopuszczony. Marginesy się zlewają albo podwajają i są najczęstszym
źródłem rozjazdu między makietą a wdrożeniem.

**[REGUŁA]** Wartości odstępów są wielokrotnością modułu 8 px. Wyjątki dotyczą
optycznego wyrównania typografii i wymagają komentarza z uzasadnieniem.

## 6. Barwa zależna od podłoża

Wzorzec obowiązujący dla znaku i dla każdego elementu, którego barwa zmienia się
z podłożem:

```css
.lx-znak{ --lx-rama: var(--color-znak-rama-na-jasnym); color: var(--color-brand-700); }
.lx-znak--na-ciemnym{ --lx-rama: var(--color-znak-rama-na-ciemnym); color: var(--color-text-light); }
```

**[REGUŁA]** Barwę ustawia pojemnik przez własność niestandardową, a element ją odczytuje.
Element nie sprawdza, na czym stoi, i nie ma dwóch kompletów reguł.

**[REGUŁA]** Części dziedziczące barwę tekstu używają `currentColor`, nie osobnego tokenu.

## 7. Tryb ciemny

**[NIENEGOCJOWALNE]** Tryb ciemny to podmiana wartości tokenów, nie osobny zestaw reguł
komponentów. Komponent napisany poprawnie działa w obu motywach bez ani jednej dodatkowej
deklaracji.

Bloki generowane są dwa: `@media (prefers-color-scheme: dark)` z zabezpieczeniem
`:root:not([data-motyw="jasny"])` oraz `:root[data-motyw="ciemny"]` dla jawnego wyboru.

## 8. Gęstość widoku

Trzy ustawienia sterowane atrybutem `data-gestosc` przestawiają trzy tokeny:
wysokość wiersza i dwa wcięcia. **[REGUŁA]** Komponent listy nie ma własnych wartości
wysokości — czyta tokeny gęstości. Jeden kod obsługuje wszystkie trzy ustawienia.

## 9. Ruch

**[REGUŁA]** Czas i krzywa pochodzą z tokenów. Wartość wpisana wprost w `transition`
jest błędem tej samej klasy co literał barwy.

**[NIENEGOCJOWALNE]** Każda animacja ma odpowiednik w `@media (prefers-reduced-motion: reduce)`.
Ruch nigdy nie opóźnia dostępu do treści prawnej — animowany jest stan pośredni,
nie tekst odpowiedzi.

## 10. Ogniskowanie

**[NIENEGOCJOWALNE]** Każdy element interaktywny ma widoczny stan ogniskowania.
`outline: none` bez podstawienia własnego wskaźnika jest zabronione.

Wzorzec: `:focus-visible{ outline: none; box-shadow: var(--shadow-focus); }`

## 11. Lista kontrolna przed scaleniem

1. `python3 narzedzia/kontrola.py` kończy się kodem 0.
2. Żaden plik w `wyjscie/` nie był edytowany ręcznie.
3. Nowy token ma wpis w źródle, nie tylko w arkuszu.
4. Nowa para barw ma pomiar kontrastu w tablicy tokenów i nie jest oznaczona jako zabroniona.
5. Nazwy klas opisują funkcję; brak nazw od wyglądu.
6. Odstępy przez `gap`; brak marginesów między rodzeństwem.
7. Brak `!important`; selektory typu wyłącznie z zamkniętego wykazu z punktu 4.
8. Każdy stan ogniskowania widoczny.
9. Animacje mają wariant dla ograniczonego ruchu.
10. Audyt dostępności (`node ../narzedzia/audyt-dostepnosci.js`) bez nowych naruszeń.

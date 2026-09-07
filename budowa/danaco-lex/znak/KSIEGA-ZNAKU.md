# Danaco LEX — Księga znaku

| | |
|---|---|
| **Produkt** | Danaco LEX — baza polskiego prawa z wyszukiwarką opartą na modelu językowym |
| **Relacja do rodziny** | Znak zbudowany według tej samej konstrukcji co znak e-kancelaria.app: ten sam kafel, ta sama rama, ten sam krój, ta sama paleta. Różnią się wyłącznie litery monogramu i napis |
| **Status** | wiążący dla wszystkich nośników Danaco LEX |
| **Pliki** | katalog `znak/` — wykaz w `PORTFOLIO.md`, galeria w `portfolio-logotypu.html` |
| **Rysunki konstrukcyjne** | `znak/konstrukcja/rys-01` … `rys-05` |
| **Dokument nadrzędny** | `../design/DESIGN-SYSTEM.md`; zasady rodzinne — `../../znak/KSIEGA-ZNAKU.md` |

Oznaczenia: **[REGUŁA]**, **[NIENEGOCJOWALNE]**, **[ZALECENIE]** — jak w księdze rodzinnej.

## 1. Idea znaku

### 1.1 Zdanie źródłowe

Znak to trzy litery `lex` — człon nazwy niosący znaczenie — złożone krojem, którym
mówi cała rodzina marek Danaco, i ujęte w ramę dokumentu.

### 1.2 Dlaczego monogram, a nie symbol prawa

Powód identyczny jak w marce siostrzanej: waga, tarcza, kolumna i paragraf są wspólnym
zasobem branży i nie identyfikują konkretnego serwisu. `lex` identyfikuje Danaco LEX
i czyta się bez objaśnienia w każdym języku, w którym słowo to funkcjonuje.

### 1.3 Dlaczego minuskuły

Rodzina konsekwentnie stosuje minuskuły w monogramie (`ek` → `lex`) i w logotypie
członu produktowego. Wersaliki `LEX` występują wyłącznie w napisie „Danaco LEX”,
gdzie oddzielają nazwę spółki od nazwy produktu.

### 1.4 Podział barw liter

Pierwsza litera monogramu jest złota, pozostałe kremowe — tak samo jak w znaku
e-kancelaria.app, gdzie złote jest `e`, a kremowe `k`. Reguła: złoto oznacza pierwszą
literę, nigdy dowolną.

## 2. Konstrukcja sygnetu

Rysunek: `konstrukcja/rys-01-siatka-sygnetu.svg`.

### 2.1 Siatka [NIENEGOCJOWALNE]

Pole 64 × 64 jednostki (`viewBox="0 0 64 64"`), oś X w prawo, oś Y w dół. Wszystkie
wymiary księgi wyrażone w tych jednostkach.

### 2.2 Kafel

Prostokąt 64 × 64, promień narożnika 14 (21,9 % boku), barwa `#0C1F14`. Wariant
`sygnet-kafel-pelny` ma promień 0 — dla nośników maskujących narożniki (iOS, awatary).

### 2.3 Rama [NIENEGOCJOWALNE]

Identyczna z ramą znaku e-kancelaria.app: od (8, 8) do (56, 56), promień narożnika 3,
linia 2,2 jednostki, łączenia zaokrąglone, barwa `#AE8A38`, bez wypełnienia.

```
M 11 8 H 53 A 3 3 0 0 1 56 11 V 53 A 3 3 0 0 1 53 56 H 11 A 3 3 0 0 1 8 53 V 11 A 3 3 0 0 1 11 8 Z
```

### 2.4 Litery [NIENEGOCJOWALNE]

Kontury glifów `l`, `e`, `x` kroju Cormorant Garamond w odmianie Bold (oś `wght` = 700
kroju zmiennego, licencja SIL OFL 1.1), skala 0,028 jednostki na jednostkę kroju
(1000 jednostek kroju = 28 jednostek sygnetu), odstęp między glifami −0,2 jednostki.

Blok liter ma 28,31 × 20,64 jednostki; lewa krawędź x = 17,84, górna krawędź y = 21,68,
linia bazowa y = 41,98. Pozycje glifów: `l` x = 17,84, `e` x = 23,97, `x` x = 33,89.

Litery są ścieżkami, nie tekstem. Plik znaku nie zawiera odwołania do kroju.

### 2.5 Wariant uproszczony [NIENEGOCJOWALNE]

Poniżej 24 px trzy litery w ramie tracą czytelność (rozdz. 5.2). Wariant uproszczony
to sam inicjał `L` w odmianie Bold, bez ramy, w skali 0,04816 (blok 23,98 × 30,10
jednostki, lewa krawędź x = 20,01, linia bazowa y = 47,05), w barwie złota marki
na kaflu.

[REGUŁA] Wariant uproszczony jest jedynym miejscem w systemie, w którym znak
Danaco LEX występuje jako pojedyncza litera. Nie wolno używać samego `L` jako znaku
w rozmiarach powyżej 20 px.

### 2.6 Wariant adaptacyjny

Kafel pełny, rama z monogramem przeskalowane do 74 % względem środka — treść mieści
się w kole bezpiecznym ikon adaptacyjnych Android. Wyłącznie `icon-maskable-512.png`.

## 3. Konstrukcja logotypu i deskryptora

Rysunki: `konstrukcja/rys-03-pole-ochronne-lockup-poziomy.svg`, `rys-04-lockup-pionowy.svg`.

### 3.1 Napis [NIENEGOCJOWALNE]

`Danaco LEX` złożone krojem Cormorant Garamond Bold z domyślnymi szerokościami glifów,
bez zmiany światła międzyliterowego. Człon `Danaco` i człon `LEX` mają odrębne barwy
(rozdz. 4.1). Napis jest ścieżkami w każdym pliku znaku.

### 3.2 Metryka układu poziomego [NIENEGOCJOWALNE]

Sygnet 64 × 64 w lewym narożniku pola; napis w stopniu 44 jednostki, linia bazowa
y = 44, lewa krawędź x = 78 (odstęp sygnet–napis 14 jednostek). Pole układu:
304 × 64 jednostki.

Z deskryptorem: napis w stopniu 40 z linią bazową y = 36, deskryptor w stopniu 10,5
z linią bazową y = 54, lewa krawędź x = 79. Pole: 285 × 64 jednostki.

### 3.3 Metryka układu pionowego [NIENEGOCJOWALNE]

Sygnet wyśrodkowany na osi pionowej; napis w stopniu 36 jednostek, wyśrodkowany,
odstęp sygnet–napis 14 jednostek. Pole: 255 × 123 jednostki.

### 3.4 Deskryptor [REGUŁA]

`BAZA POLSKIEGO PRAWA` — Plus Jakarta Sans SemiBold (600), wersaliki, światło
międzyliterowe 0,16 em. Występuje wyłącznie w konfiguracjach `*-deskryptor`
i nigdy nie jest dodawany ręcznie do innych.

## 4. Kolorystyka znaku

### 4.1 Barwy [NIENEGOCJOWALNE]

| Element | HEX | Token systemu projektowego |
|---|---|---|
| Kafel | `#0C1F14` | `--color-brand-900` |
| Rama, litera `l`, człon `LEX` | `#AE8A38` | `--color-brand-gold` |
| Litery `e`, `x` na kaflu | `#F3F1EB` | `--color-text-light` |
| Litery `e`, `x` bez kafla na tle jasnym; człon `Danaco` na tle jasnym | `#1A4D2E` | `--color-brand-700` |
| Człon `Danaco` na tle ciemnym | `#4FA87D` | `--color-brand-400` |
| Deskryptor na tle jasnym / ciemnym | `#1A4D2E` / `#F3F1EB` | jak wyżej |
| Mono czarny / mono biały | `#000000` / `#FFFFFF` | — |

### 4.2 Pary tło / znak z pomiarem kontrastu (WCAG 2.1)

Wartości identyczne jak w znaku e-kancelaria.app, ponieważ barwy są te same:

| Para | Kontrast | Ocena wobec progu 3 : 1 dla grafiki |
|---|---|---|
| złoto na kaflu | 5,31 : 1 | spełnia |
| krem na kaflu | 15,22 : 1 | spełnia |
| brand-400 na kaflu (napis w kontrze) | 5,92 : 1 | spełnia |
| brand-700 na kremie / na bieli | 8,67 : 1 / 9,79 : 1 | spełnia |
| złoto na bieli | 3,23 : 1 | spełnia |
| złoto na kremie `#F3F1EB` | 2,86 : 1 | **nie spełnia** |

[REGUŁA] Wersja bez kafla jest dozwolona wyłącznie na bieli. Na kremie strony
i innych tłach jasnych używa się sygnetu z kaflem.

## 5. Pole ochronne i wielkości minimalne

### 5.1 Moduł [REGUŁA]

Moduł **a** = 1/4 boku sygnetu (16 z 64 jednostek); pole ochronne wynosi **a**
z każdej strony obrysu znaku. W polu ochronnym nie umieszcza się tekstu, innych
znaków, elementów graficznych ani krawędzi formatu.

### 5.2 Tabela wielkości minimalnych [REGUŁA]

| Konfiguracja | Ekran | Druk |
|---|---|---|
| Sygnet uproszczony (inicjał `L`) | 16 px | — |
| Sygnet | 24 px | 8 mm |
| Logotyp (sam napis) | 110 px szerokości | 26 mm |
| Układ poziomy | 150 px szerokości | 34 mm |
| Układ poziomy z deskryptorem | 230 px szerokości | 52 mm |
| Układ pionowy | 100 px szerokości | 26 mm |
| Układ pionowy z deskryptorem | 140 px szerokości | 34 mm |

Próg 24 px wynika z dwóch wielkości: linia ramy 2,2/64 boku daje w 24 px 0,83 px
(najcieńsza linia oddawana jako ciągła), a szerokość litery `e` w monogramie
— 2,4 px, czyli granicę rozpoznawalności oczka. Trzy litery zamiast dwóch skracają
margines bezpieczeństwa wobec znaku e-kancelaria.app, dlatego wariant uproszczony
jest tu obowiązkowy już od 20 px, a nie zalecany.

## 6. Konfiguracje i drzewo doboru

Zbiór konfiguracji jest identyczny z rodziną: sygnet (z kaflem, kafel pełny, bez kafla,
mono, adaptacyjny), sygnet uproszczony, logotyp, układ poziomy, układ poziomy
z deskryptorem, układ pionowy, układ pionowy z deskryptorem, okładka udostępniania.
Pełny wykaz plików: `PORTFOLIO.md`.

Drzewo doboru [REGUŁA]:

1. Pole niższe niż 24 px → **sygnet uproszczony**.
2. Pole kwadratowe → **sygnet** (z kaflem; bez kafla wyłącznie na bieli).
3. Pole szersze niż 3 : 1 → **układ poziomy**; węższe → **układ pionowy**.
4. Pierwsze zetknięcie odbiorcy z marką → wersja **z deskryptorem**.
5. Tło ciemne → wariant **na-ciemnym**; reprodukcja jednobarwna → **mono**.

## 7. Katalog naruszeń [NIENEGOCJOWALNE]

1. Rozciąganie, ściskanie, obrót.
2. Zmiana barw poza tabelą 4.1, w tym rozłożenie złota na inną literę niż pierwsza.
3. Gradient, cień, poświata, drugi obrys, efekt przestrzenny.
4. Zmiana kroju monogramu, napisu lub deskryptora.
5. Zmiana odstępu sygnet–napis lub światła międzyliterowego.
6. Usunięcie ramy powyżej 20 px; dodanie ramy do wariantu uproszczonego.
7. Zmiana promienia kafla lub grubości ramy.
8. Sam inicjał `L` jako znak w rozmiarach powyżej 20 px.
9. Zapis nazwy inny niż `Danaco LEX` (`DanacoLex`, `Danaco Lex`, `danaco lex`).
10. Umieszczanie w polu ochronnym tekstu lub innych elementów.
11. Wersja bez kafla na kremie lub na fotografii.
12. Zestawianie znaku Danaco LEX i znaku e-kancelaria.app bez zachowania pól
    ochronnych obu i wspólnej osi optycznej.

## 8. Technika wytworzenia

Pliki katalogu `znak/` wytwarza jeden skrypt (Python 3, `fontTools`, `cairosvg`;
kroje z repozytorium Google Fonts — Cormorant Garamond zmienny, Plus Jakarta Sans 600).
Skrypt jest wspólny dla obu marek rodziny; różni się parametrami: literami monogramu,
inicjałem wariantu uproszczonego, treścią napisu i deskryptora. Zmiana znaku odbywa się
przez zmianę parametrów i ponowne wytworzenie kompletu, nie przez edycję pojedynczych
plików.

## 9. Lista kontrolna przed oddaniem projektu

1. Konfiguracja wybrana według drzewa z rozdz. 6.
2. Plik pochodzi z katalogu `znak/`, nie z przerysowania.
3. Rozmiar nie mniejszy niż w tabeli 5.2.
4. Pole ochronne **a** zachowane ze wszystkich stron.
5. Para tło/znak z tabeli 4.2 lub o kontraście ≥ 3 : 1.
6. Wariant barwny dobrany do tła.
7. Żadne z 12 naruszeń z rozdz. 7 nie występuje.

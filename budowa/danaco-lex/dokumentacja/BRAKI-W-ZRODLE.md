# Dokumenty powoływane przez źródło, których w źródle nie ma

| | |
|---|---|
| **Dokument** | DL-BZ-01 |
| **Status** | ustalenia z przeglądu; podstawa uzupełnień w pakiecie |
| **Wersja** | 1.0.0 · 2026-09-03 |

Przegląd odsyłaczy w katalogu źródłowym wykazał **sieć powołań prowadzących do trzech
dokumentów, które nie istnieją**. Nie jest to usterka redakcyjna: makieta odniesienia
odsyła do nich po numerze rozdziału, a księga znaku wskazuje jeden z nich jako dokument
nadrzędny. Bez nich zbiór jest niespójny — reguły są powołane, ale nigdzie nie zapisane.

## 1. Wykaz braków

| Powoływany dokument | Miejsce powołania | Powoływane rozdziały | Stan |
|---|---|---|---|
| `design/DESIGN-VIEW.md` | `makieta-odniesienia.html`, pięć podpisów | 4, 5, 7, 8, 12 | **nie istnieje** |
| `design/DESIGN-SYSTEM.md` | `KSIEGA-ZNAKU.md` (dokument nadrzędny), `makieta-odniesienia.html` | 6.5, 6.6 | **nie istnieje** |
| `KSIEGA-PROJEKTOWA.md` | `makieta-odniesienia.html`, podpis sekcji „Komponenty rodzinne" | 5 | **nie istnieje** |

### 1.1. Brak czwarty: księga znaku marki siostrzanej

Katalog źródłowy zawiera księgę znaku Danaco LEX, ale **nie zawiera księgi znaku
e-kancelaria.app**, mimo że cały brief opiera się na bliźniaczości obu witryn. Skutek jest
policzalny: monogram `lex` da się w pakiecie odtworzyć co do jednostki, bo jego kerning
jest w księdze wypisany, natomiast monogramu `ek` odtworzyć się nie da — jego układ jest
w dokumentach **rekonstrukcją** (blok inku środkowany na osi 32 przy naturalnych awansach
kroju, krawędzie 19,60 → 44,40), a nie cytatem. Zapisano to jako decyzję 22 dziennika.
Wszystkie wystąpienia `ek` w pakiecie mają charakter poglądowy — służą pokazaniu relacji
w rodzinie, nie są plikiem produkcyjnym tamtej marki. **Przed wdrożeniem zestawień rodziny
konieczne jest potwierdzenie u właściciela znaku e-kancelaria.app** albo udostępnienie jego
księgi; wtedy korekta sprowadza się do dwóch liczb w atrybutach `x`.

### 1.2. Usterka pomiarowa: układ pionowy był niewyśrodkowany — **naprawione 3 września**

Pomiar plików `svg/logo-pionowy*.svg` wykazał, że napis nie stał na osi znaku.
Zleceniodawca 3 września polecił korektę; została wykonana (decyzja 70, `DZIENNIK-DECYZJI.md`).
Poniższa tablica opisuje **stan sprzed poprawki**. W polu 255 jednostek:

| Element | Blok inku | Środek | Odchyłka od osi 127,5 |
|---|---|---|---|
| sygnet | 95,50 – 159,50 | 127,50 | **0,00** |
| napis „Danaco LEX" | 12,75 – 190,50 | 101,62 | **−25,88** |
| deskryptor „BAZA POLSKIEGO PRAWA" | 65,25 – 190,25 | 127,75 | +0,25 |

Sygnet i deskryptor stoją na osi; napis jest przesunięty o niemal 26 jednostek w lewo,
czyli o **10 % szerokości pola**. Przy wysokości sygnetu 64 jednostki to przesunięcie
rzędu 40 % jego boku — widoczne gołym okiem, nie zaś różnica pomiarowa.

Grupa napisu miała `transform="translate(11.80, 103.92)"`. Korekta ustawiła
**`translate(37.63, 103.92)`**, a deskryptor `translate(64.52, 124.72)` — oba środki
na osi 127,5; pozostałe współrzędne bez zmian. Wartość 37,63 (a nie szacowana wcześniej
37,68) pochodzi z pomiaru krawędzi inku pliku produkcyjnego narzędziem `svgelements`,
nie z zaokrąglenia.

Dotyczyło sześciu plików SVG (`logo-pionowy`, `-na-ciemnym`, `-mono-bialy`,
`-mono-czarny`, `-deskryptor`, `-deskryptor-na-ciemnym`) i ich pochodnych:
dwunastu PNG i sześciu PDF. Razem **24 pliki** — wszystkie przerysowane i zapisane
w katalogu docelowym.

**Stan po naprawie:** kontrola `narzedzia/kontrola-znaku.py`, sekcja osi pionowej,
mierzy odchyłkę środka każdej grupy od osi pola przy każdym przebiegu i **zatrzymuje
bramkę**, gdy przekroczy 1,0 jednostki. Na poprawionym zestawie odchyłka wynosi +0,00
na wszystkich sześciu plikach; regres (ponowne przesunięcie) zostanie wychwycony.

Konsekwencja dla pakietu: generator nośników nadal składa nośniki pionowe w układzie
poziomym (sygnet i napis obok siebie). Po naprawie osi układ pionowy jest już zdatny
do użycia na nośnikach pionowych — to jest do rewizji generatora przy najbliższej
aktualizacji serii pionowej (decyzja 42).

Powołane są także nazwy komponentów w zapisie wielkoliterowym: `PoleZapytania`,
`OdpowiedzZrodlowa`, `Kotwica`, `KartaZrodla`, `PokrycieZrodlami`, `ZnacznikStanuPrawnego`,
`OsWersji`. Żadna z nich nie miała definicji.

## 2. Co pakiet uzupełnia

| Dokument | Położenie w pakiecie | Położenie po scaleniu | Stan |
|---|---|---|---|
| `DESIGN-VIEW.md` | `design/DESIGN-VIEW.md` | `danaco-lex/design/DESIGN-VIEW.md` | napisany |
| `DESIGN-SYSTEM.md` | `design/DESIGN-SYSTEM.md` | `danaco-lex/design/DESIGN-SYSTEM.md` | napisany |
| `KSIEGA-PROJEKTOWA.md` | `marka/KSIEGA-PROJEKTOWA.md` | `danaco-lex/KSIEGA-PROJEKTOWA.md` | napisany |

**[NIENEGOCJOWALNE]** Numeracja rozdziałów w tych dokumentach jest wiążąca, ponieważ
makieta odniesienia odsyła do niej po numerze. Zmiana numeracji wymaga jednoczesnej
zmiany podpisów w makiecie — inaczej odsyłacz znowu przestaje działać.

## 3. Rozbieżność wykryta przy okazji

Sekcja „Stany widoku" makiety odniesienia mówi w opisie bocznym: **„Każdy widok ma komplet
pięciu"**, a pokazuje **cztery** karty (Ładowanie, Brak podstawy, Pusty, Błąd).

Brakującym stanem jest **spoczynkowy** — widok z gotowym wynikiem, od którego liczy się
każdy inny. `DESIGN-VIEW.md` rozdz. 12 definiuje komplet pięciu i wskazuje ten stan wprost.
Makieta odniesienia pozostaje bez zmian; rozbieżność jest po jej stronie i wymaga decyzji
właściciela zbioru.

## 4. Kontrola powtarzalna

```bash
python3 narzedzia/kontrola-odsylaczy.py <ścieżka-do-katalogu-źródłowego>
```

Skrypt wyszukuje w źródle powołania po numerze rozdziału i sprawdza, czy powoływany
rozdział istnieje w odpowiadającym dokumencie pakietu. Odsyłacz prowadzący donikąd
kończy się kodem 1. Kontrola wchodzi do bramki etapu 1 (warunek 1.6).

Wynik na dzień 2026-09-03: **każdy odsyłacz źródła trafia w istniejący rozdział**.

## 5. Zasada

Braki uzupełniono **w pakiecie**, nie w katalogu źródłowym. Żaden plik źródłowy nie został
utworzony, zmieniony ani usunięty — patrz `KONTROLA-ZRODEL.md`.

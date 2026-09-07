# Audyt dostępności dokumentów pakietu

| | |
|---|---|
| **Dokument** | DL-AD-01 |
| **Status** | ustalenia; podstawa bramki etapu 3 |
| **Wersja** | 1.0.0 · 2026-09-03 |
| **Metoda** | axe-core, zestawy reguł `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, przeglądarka Chromium, szerokość 1360 px |
| **Zakres** | pięć dokumentów HTML pakietu w wersjach dostarczonych |

## 1. Wynik

| Dokument | Naruszeń przed | Naruszeń po | Uwaga |
|---|---|---|---|
| Karta kierunkowa | 18 | **0** | — |
| Księga marki | 22 | **3** | okazy barwy — punkt 3 |
| Makiety wdrożeniowe | 7 | **0** | — |
| Tablica tokenów | 3 | **3** | okazy barwy — punkt 3 |
| Arkusz ikon | 0 | **0** | — |

Wszystkie wykryte naruszenia należały do jednej reguły — `color-contrast`. Nie wykryto braków
w strukturze nagłówków, w nazwach dostępnych, w atrybutach ARIA ani w kolejności ogniskowania.

## 2. Naprawione

| Miejsce | Przyczyna | Poprawka |
|---|---|---|
| Żeton stanu prawnego, część z datą | `opacity: .85` obniżało kontrast poniżej progu | usunięto krycie; hierarchię niesie stopień i grubość |
| Podpisy pod podglądami | barwa `--color-text-muted` na podłożu podbarwionym | podniesiono do `--color-text-secondary` |
| Podpisy w scenach ciemnych | `--color-text-light-muted` (krycie 0,5) | podniesiono do krycia 0,72 |
| Sceny B-06, F-02, F-03, F-07, F-09 | ciemne podłoże ustawione stylem, bez klasy `ciemna` | dodano klasę; podpisy przejmują barwę kontry |
| Spis rozdziałów księgi | białe karty na ciemnej stronie tytułowej dziedziczyły barwę kremową | barwa tekstu ustawiona wprost |
| Jednostka uchylona (D-04) | `opacity: .75` na całym bloku | usunięto; stan niesie przekreślenie i żeton |
| Oznaczenie jednostki wskazanej | barwa muted na tle złocistym | `--color-brand-gold-darker` |
| Bieżąca pozycja nawigacji | barwa muted na tle podbarwionym | `--color-brand-primary` |
| Metryka strony tytułowej | etykiety w kryciu 0,5 | 0,72 |
| Okazy uszlachetnień druku | tekst o celowo niskim kontraście (tłoczenie, lakier) | zamieniono na kontury — okaz materiału jest kształtem, nie tekstem |

## 3. Wyjątki przyjęte świadomie

Trzy węzły w księdze marki i trzy w tablicy tokenów pozostają zgłoszone przez narzędzie.
Są to **okazy barwy w tablicy kontrastu** — próbki „Aa" pokazujące pary, które progu nie spełniają.
Ich zadaniem jest właśnie pokazanie niedostatecznego kontrastu; wartość liczbowa i werdykt stoją
w sąsiedniej komórce tego samego wiersza, a próbki są oznaczone `aria-hidden="true"`, więc nie
trafiają do czytnika ekranu.

**[REGUŁA]** Usunięcie tych okazów jest zabronione: tablica kontrastu bez pary negatywnej przestaje
uczyć, dlaczego reguła istnieje.

## 4. Pomiar par złożonych

Audyt narzędziowy bada to, co widać na stronie. Osobno mierzone są **pary złożone** —
treść na tle półprzezroczystym nałożonym na podłoże — bo plakietka wygląda tak samo
na bieli i na kremie, a kontrast jest inny.

Pomiar wykrył dwa odstępstwa niewidoczne dla audytu dokumentów: **stan uchylony**
(4,08 : 1) i **wersja archiwalna** (4,06 : 1) na podłożu kremowym. Oba w znaczniku stanu
prawnego, czyli w komponencie mówiącym, czy przepis obowiązuje.

Barwy treści obu stanów pogłębiono do `#A82F22` i `#4A5C52`; po zmianie wszystkie dziesięć
par złożonych spełnia próg 4,5 : 1. Pomiar wchodzi do `generuj.py` i powtarza się przy
każdym wydaniu tokenów.

## 5. Powtórzenie audytu

```bash
npm install axe-core playwright-core --no-save
node narzedzia/audyt-dostepnosci.js   # kod 0 = brak naruszeń poza baseline
```

Od wersji 1.1.0 audyt **kończy się kodem 1**, gdy pojawi się choć jeden węzeł spoza
baseline. Baseline to wyłącznie okazy barwy z punktu 3, rozpoznawane po `aria-hidden="true"`
albo klasie `.probka` — sześć węzłów, trzy w księdze marki i trzy w tablicy tokenów.
Wcześniej narzędzie tylko wypisywało listę i zawsze kończyło się kodem 0, więc regres
dostępności przechodził przez bramkę niezauważony. Skrypt działa z pakietem `playwright`
albo `playwright-core`, a `axe-core` znajduje przez `require.resolve`, więc nie wymaga
instalacji dokładnie w katalogu pakietu.

Audyt wchodzi do bramki etapu 3 protokołu odbioru (`PROTOKOL-ODBIORU.md`, warunek 3.5).

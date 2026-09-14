---
name: USTALENIA-KLASYFIKACJA-AKTOW
description: Pomiary możliwości przypisania gałęzi prawa aktom, na materiale 43 004 aktów z migawki lex.db
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: ustalenia z pomiaru
---

# Przypisanie gałęzi prawa aktom — co da się wyprowadzić

Pomiary wykonane na wyciągu `zrodla/wyciag/akty/akty.0001.jsonl.zst` — komplet
43 004 aktów z migawki bazy zastanej.

## Stan wyjściowy

**5 974 akty mają dziedzinę (14 %), 37 030 nie ma (86 %).** Słownik nadanych dziedzin
liczy jedenaście pozycji i jest nierównomierny:

| Dziedzina | Aktów |
|---|---:|
| podatkowe | 1 690 |
| administracyjne | 1 016 |
| miedzynarodowe | 919 |
| pracy-i-ubezpieczen | 575 |
| gospodarcze | 574 |
| ustrojowe | 469 |
| cywilne | 342 |
| karne | 339 |
| konstytucyjne | 41 |
| pozostale | 5 |
| postepowania-szczegolne | 4 |

Ten słownik jest **niezgodny ze słownikiem orzeczeń**, gdzie te same obszary nazywają
się `pracy` i `ubezpieczen` osobno. Nowa baza dostaje jeden słownik wspólny.

## Z czego składa się 37 030 aktów bez przypisania

| Rodzaj aktu | Sztuk |
|---|---:|
| Obwieszczenia | 7 344 |
| Ustawy | 6 229 |
| Rozporządzenia Rady Ministrów | 2 870 |
| Rozporządzenia Prezesa Rady Ministrów | 1 484 |
| Rozporządzenia ministrów resortowych | około 17 000 |
| pozostałe (umowy, konwencje, dekrety, zarządzenia) | reszta |

Według statusu: 15 772 obowiązujące, 8 208 uchylonych, 4 710 objętych tekstem
jednolitym, 4 644 wygasłe, 2 517 jednorazowych, 1 179 archiwalnych.

## Cztery drogi przypisania — zmierzone

### Droga 1 — dziedziczenie po akcie macierzystym

9 658 aktów bez dziedziny ma wskazany akt macierzysty. **Ale tylko 478 z nich ma
macierzystego, który sam dziedzinę posiada** — reszta dziedziczyłaby pustkę.

Wniosek: droga działa, lecz dopiero **po** przypisaniu dziedzin aktom bazowym. Kolejność
ma znaczenie: najpierw akty pierwotne, potem pochodne.

### Droga 2 — łańcuchy tekstów jednolitych

Rola w łańcuchu tekstu jednolitego jest wypełniona dla **9 672 aktów** bez dziedziny:

| Rola | Sztuk |
|---|---:|
| tekst jednolity (kopia) | 4 115 |
| reprezentant tekstu jednolitego | 3 398 |
| brzmienie pierwotne (kopia) | 2 121 |
| duplikat skrótu | 38 |

To jest **warstwa wersji, nie osobne akty**. Wszystkie pozycje jednego łańcucha należą
do tej samej gałęzi prawa z definicji — wystarczy przypisać ją reprezentantowi.
Jednocześnie ta warstwa tłumaczy, dlaczego liczba „aktów" jest zawyżona: znaczna część
z 43 004 to kolejne brzmienia tych samych ustaw.

### Droga 3 — organ wydający rozporządzenie

Około 17 000 rozporządzeń resortowych niesie w tytule organ wydający, a resort jest
mocnym wskazaniem gałęzi. Rozkład największych:

| Organ | Rozporządzeń |
|---|---:|
| Rada Ministrów | 2 871 |
| Minister Rolnictwa i Rozwoju Wsi | 2 213 |
| Minister Spraw Wewnętrznych / Zagranicznych | 2 163 |
| Minister Zdrowia | 1 879 |
| Minister Sprawiedliwości | 1 641 |
| Prezes Rady Ministrów | 1 484 |
| Minister Finansów | 1 458 |
| Minister Klimatu i Środowiska | 1 083 |
| Minister Obrony Narodowej | 1 033 |
| Minister Infrastruktury | 1 083 |
| Minister Środowiska | 612 |

Zastrzeżenie: resort wskazuje gałąź **z dużym prawdopodobieństwem, nie z pewnością** —
rozporządzenie Ministra Sprawiedliwości może dotyczyć zarówno postępowania cywilnego,
jak i karnego czy ustroju sądów. Przypisanie z tej drogi wchodzi ze wskazaniem pewności,
nie jako fakt.

### Droga 4 — przedmiot z tytułu ustawy

Analiza słów w tytułach 6 229 ustaw bez dziedziny pokazuje, że **dominują ustawy
nowelizujące**: słowo „ustawy" występuje 3 133 razy, „niektórych" 1 233 razy. To są
tytuły postaci „Ustawa o zmianie ustawy o …".

Wniosek: dla ustaw nowelizujących gałęzi nie wyprowadza się z ich własnego tytułu, tylko
**z aktu, który nowelizują** — a ten trzeba z tytułu wydobyć i dopasować do rejestru.

## Kolejność wynikająca z pomiarów

1. Przypisanie gałęzi **aktom bazowym** — ustawom pierwotnym i kodeksom, których jest
   rząd tysiąca. To jedyny etap wymagający rozstrzygania merytorycznego.
2. Rozlanie na **łańcuchy tekstów jednolitych** — 9 672 pozycje, przypisanie
   deterministyczne po reprezentancie.
3. Rozlanie na **ustawy nowelizujące** — po akcie nowelizowanym, wydobytym z tytułu.
4. Przypisanie **rozporządzeniom** — po akcie upoważniającym, gdy jest wskazany,
   a gdy go nie ma — po organie wydającym, ze wskazaniem pewności.
5. Reszta trafia do kolejki ręcznej. **Nie dostaje pustej wartości po cichu** — to był
   błąd bazy zastanej.

## Czego ten materiał nie rozstrzyga

Słownika gałęzi prawa nie da się wyprowadzić z danych — trzeba go ustalić. Jedenaście
dziedzin bazy zastanej to za mało i miesza kryteria: `ustrojowe` i `konstytucyjne` to
podział przedmiotowy, a `postepowania-szczegolne` proceduralny. Słownik dla nowej bazy
musi być rozstrzygnięty osobno i wspólny dla aktów oraz orzecznictwa.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

---
name: PROPOZYCJA-SLOWNIK-GALEZI-PRAWA
description: Jeden słownik gałęzi i dziedzin prawa dla aktów i orzecznictwa, zakotwiczony we właściwości rzeczowej sądów
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: propozycja do rozstrzygnięcia
---

# Słownik gałęzi prawa — propozycja

## Po co osobny dokument

Klasyfikacji nie da się wyprowadzić z danych zastanych, bo ich tam nie ma: gałąź prawa
jest pusta dla **86 % aktów** i **66 % orzeczeń**, a te nieliczne przypisania pochodzą
z dwóch **niezgodnych** słowników — akty mają `pracy-i-ubezpieczen`, orzeczenia mają
`pracy` i `ubezpieczen` osobno. Słownik trzeba ustalić, nie odczytać.

## Zasada konstrukcyjna

Słownik **nie jest wymyślony** — zakotwiczony jest w trzech zbiorach, które już
istnieją i są urzędowe:

1. **Właściwość rzeczowa sądów** — 26 pozycji ze słownika bazy instytucji, czyli
   podział, według którego państwo dzieli sprawy między wydziały.
2. **Kody repertorium w sygnaturach** — 461 różnych kodów na 3,18 mln orzeczeń;
   kod wskazuje rodzaj sprawy i jest nadawany przez sąd, nie przez nas.
3. **Podział doktrynalny prawa polskiego** — dla aktów, gdzie repertorium nie działa.

Dzięki temu przypisanie orzeczenia do gałęzi jest **wyprowadzalne z jego sygnatury
i wydziału**, a nie zgadywane z treści.

## Dwa poziomy

Gałąź jest poziomem nadrzędnym i ma być stabilna — tego nie zmienia się przy każdej
nowelizacji. Dziedzina jest poziomem roboczym i może rosnąć.

| Gałąź | Dziedziny | Właściwość rzeczowa sądu | Kody repertorium |
|---|---|---|---|
| **konstytucyjne** | ustrój państwa, kontrola konstytucyjności, prawa podstawowe | — | `K`, `Ts`, `P`, `U`, `Kp`, `SK` (TK) |
| **administracyjne** | ogólne, samorządowe, budowlane, środowiskowe, celne, cudzoziemcy | `sadowoadm_ogolny`, `sadowoadministracyjny` | `SA`, `SAB`, `OSK`, `OZ`, `OW`, `GSK` |
| **finansowe i podatkowe** | podatki, daniny, finanse publiczne, celne | `sadowoadm_finansowy` | `FSK`, `FZ`, `FSK` |
| **cywilne** | zobowiązania, rzeczowe, spadkowe, księgi wieczyste, egzekucja | `cywilny`, `odwolawczy_cywilny`, `ksiag_wieczystych`, `wykonawczy` | `C`, `Ca`, `Cz`, `CO`, `CSK`, `CSKP`, `CZP`, `ACa`, `ACz`, `Ns`, `Nc` |
| **rodzinne** | małżeńskie, opieka, nieletni, alimenty | `rodzinny` | `RC`, `RNs`, `Nsm`, `RCa` |
| **karne** | materialne, procesowe, wykonawcze, wykroczenia, penitencjarne | `karny`, `odwolawczy_karny`, `penitencjarny`, `wykonawczy` | `K`, `Ka`, `KK`, `KO`, `KZP`, `AKa`, `W`, `Kp`, `Kow` |
| **pracy i ubezpieczeń** | stosunek pracy, zbiorowe, ubezpieczenia społeczne | `pracy`, `pracy_ubezpieczen`, `ubezpieczen` | `P`, `Pa`, `PK`, `U`, `UK`, `USK`, `AUa`, `Ua` |
| **gospodarcze** | handlowe, spółki, upadłościowe, rejestrowe, zamówienia publiczne, własność intelektualna | `gospodarczy`, `krs`, `upadlosciowy`, `rejestr_zastawow`, `wlasnosci_intelektualnej` | `GC`, `Ga`, `Gz`, `GZ`, `GSK`, `KIO`, `GW` |
| **międzynarodowe i europejskie** | umowy międzynarodowe, prawo UE, orzecznictwo trybunałów | — | sygnatury TSUE i ETPCz |
| **zawodowe i dyscyplinarne** | odpowiedzialność zawodowa, samorządy zawodowe | `odpowiedzialnosci_zawodowej`, `kontroli_nadzwyczajnej` | `SNO`, `D`, `DI` |

## Czego ten słownik świadomie nie robi

- **Nie miesza kryteriów.** Baza zastana miała obok siebie `ustrojowe` i `konstytucyjne`
  (podział przedmiotowy) oraz `postepowania-szczegolne` (podział proceduralny). Tu
  procedura jest dziedziną wewnątrz gałęzi, nie osobną gałęzią.
- **Nie rozdziela prawa materialnego od procesowego na poziomie gałęzi.** Kodeks
  postępowania cywilnego należy do gałęzi cywilnej, nie do osobnej „procesowej" —
  inaczej pół biblioteki trafia do worka, którego nikt nie przegląda.
- **Nie tworzy gałęzi „pozostałe".** Pozycja nierozpoznana trafia do kolejki ręcznej
  z zapisanym powodem, a nie do worka, który rośnie i nigdy nie maleje.

## Przypisanie wielokrotne

Akt i orzeczenie mogą należeć do **więcej niż jednej gałęzi** — ustawa o podatku od
spadków dotyka cywilnej i podatkowej naraz. Przypisanie ma być więc zbiorem, nie
pojedynczą wartością, z jedną gałęzią oznaczoną jako wiodąca. Baza zastana miała jedną
kolumnę tekstową i to jest jedna z przyczyn, dla których została pusta: przy pozycjach
granicznych nie było czego wpisać.

## Pewność przypisania

Każde przypisanie niesie źródło i pewność:

| Źródło | Pewność | Zakres |
|---|---|---|
| kod repertorium z sygnatury | wysoka | orzeczenia z rozpoznanym kodem |
| wydział sądu i jego właściwość rzeczowa | wysoka | orzeczenia sądów powszechnych |
| akt nowelizowany albo macierzysty | wysoka | akty pochodne, teksty jednolite |
| akt upoważniający | wysoka | rozporządzenia z podstawą prawną |
| organ wydający rozporządzenie | **średnia** | rozporządzenia bez podstawy |
| przypisanie ręczne albo modelem | zależna od bramki | reszta |

## Co trzeba rozstrzygnąć

1. Czy podział ma **dziesięć gałęzi**, jak wyżej, czy inny.
2. Czy `zawodowe i dyscyplinarne` jest gałęzią, czy dziedziną wewnątrz administracyjnej.
3. Czy prawo europejskie jest osobną gałęzią, czy przekrojem oznaczanym obok gałęzi
   przedmiotowej — argument za przekrojem: dyrektywa o ochronie konsumentów jest
   materialnie cywilna, a nie „europejska".
4. Jaki próg pewności dopuszcza przypisanie automatyczne bez przeglądu człowieka.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

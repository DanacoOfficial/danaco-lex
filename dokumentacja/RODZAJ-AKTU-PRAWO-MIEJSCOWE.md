# Rodzaj aktu w prawie miejscowym — 229 607 aktów bez własnego pola

| | |
|---|---|
| Stan | wada znaleziona i naprawiona w kodzie 17 września 2026; **dane wymagają przeliczenia** |
| Dotyczy | `prawo_miejscowe_budowa.akt_miejscowy`, kolumny `typ` i `typ_surowy` |

## Co jest nie tak

`typ_surowy` trzyma słowo wydawcy („Uchwała", „Zarządzenie", „Porozumienie"),
`typ` — postać znormalizowaną projektu („uchwała", „zarządzenie", „porozumienie",
„rozstrzygnięcie-nadzorcze"). Zmierzone:

| stan pola `typ` | aktów |
|---|---:|
| **puste, choć `typ_surowy` jest wypełniony** | **229 607** |

Rozkład tych aktów po słowie wydawcy:

| `typ_surowy` | aktów |
|---|---:|
| Uchwała | 177 971 |
| (puste) | 17 510 |
| Zarządzenie | 7 124 |
| Porozumienie | 4 928 |
| Rozstrzygnięcie nadzorcze | 3 364 |

## Skąd się to wzięło

Ładowacz uzupełnia braki nagłówka danymi z wykazu wydawcy
(dawny ładowacz prawa miejscowego, funkcja `_uzupelnij`). Dla rodzaju aktu robił
jedno: przepisywał `wykaz["type"]` do `typ_surowy`. **Nie normalizował go do
`typ`.** Gdy rozbiór nagłówka nie rozpoznał rodzaju z treści — a tak jest zawsze,
gdy plik zaczyna się od skanu, tabeli albo urwanej pierwszej strony — akt
zostawał z pustym polem własnym, mimo że wydawca rodzaj podał.

## Co to psuje

Kaskada filtrów Operatora idzie: **numer artykułu → rodzaj aktu → tytuł
przepisu**. Filtr rodzaju działa na kolumnie `typ`. 229 607 aktów — co siódmy akt
prawa miejscowego — jest dla tego filtra niewidoczne, choć ich rodzaj znamy.

## Naprawa w kodzie

`_uzupelnij` normalizuje teraz słowo wydawcy tą samą tablicą `TYPY`, której
używa rozbiór nagłówka (`lokalne_naglowek._rozpoznaj_typ`), i zapisuje wynik do
`typ`. Dzięki temu nazwy rodzajów są jedne dla całej gałęzi — z nagłówka i
z wykazu wydawcy wychodzi ta sama postać.

## Co zostaje do wykonania na danych

Kod naprawia akty wczytywane od teraz; akty już w bazie wymagały przeliczenia
jednym zapisem. Przebieg i wynik — niżej.

## Wykonane na danych — 17 września

Przepisanie słowa wydawcy do kolumny znormalizowanej, dwa przebiegi, rejestr
cofnięcia `naprawy.typ_aktu_przed_20260917` ze stanem sprzed zapisu:

| | aktów |
|---|---:|
| przebieg pierwszy (uchwała, zarządzenie, porozumienie, rozstrzygnięcie nadzorcze, …) | **212 097** |
| przebieg drugi (aneks, wyrok, komunikat, umowa, protokół, zestawienie, „Uchwala" bez ogonka) | **5 272** |
| **razem** | **217 369** |

Stan po naprawie:

| | aktów |
|---|---:|
| akty bez rodzaju, **bo wydawca też go nie podał** | 17 510 |
| akty bez rodzaju mimo słowa wydawcy — słowo spoza tablicy | **604** |
| akty bez rodzaju razem | 18 114 (było 229 607) |

Te 604 to nazwy, które rodzajem aktu nie są albo są nim tylko pozornie:
`Załącznik` 168, `Budżet` 61, `Inny` 61, `Lista` 53, `Ustawa` 41, `Rejestr` 37,
`Zarzadzenie` 30, `Sprostowanie` 27, `Wypowiedzenie porozumienia` 16,
`Oświadczenie` 15, `Statut` 15, `Program` 14. **Nie dopisuję ich do tablicy
w ciemno**: „Ustawa" w dzienniku wojewódzkim to prawie na pewno błąd wykazu,
a „Załącznik" i „Budżet" to nie rodzaj aktu, tylko część innego aktu. Każdą
z tych grup trzeba obejrzeć w treści, zanim dostanie własną nazwę.

Rozkład rodzajów po naprawie: uchwała 1 329 170, zarządzenie 69 967,
porozumienie 47 383, rozstrzygnięcie-nadzorcze 41 686, postanowienie 32 782,
obwieszczenie 27 363, aneks 17 883, sprawozdanie 15 933, wyrok 14 665,
rozporządzenie 12 395.

## Przedmiot aktu odczytany z treści — 17 września

42 532 akty miejscowe nie miały pola `przedmiot`: wykaz wydawcy go nie podał,
a rozbiór nagłówka nie rozpoznał, bo plik zaczyna się skanem albo tabelą. Dla
użytkownika to akt bez opisu — lista wyników pokazuje sam numer i organ.

Przedmiot stoi w samym akcie, w zwrocie, którym wydawca tytułuje każdą uchwałę
(`w sprawie uchwalenia miejscowego planu zagospodarowania przestrzennego …`).
`baza/naprawy/48_przedmiot_z_tresci.py` bierze **pierwszy taki zwrot z głowy
pliku** (3 000 znaków) i ucina go na końcu zdania. Zwrot spoza głowy jest
powołaniem cudzego aktu, nie własnym przedmiotem — dlatego głowa, nie cały tekst.

| | aktów |
|---|---:|
| zbadanych | 42 532 |
| **odczytanych i zapisanych** | **34 347** |
| bez zwrotu „w sprawie" w głowie pliku | 8 185 |

Rejestr cofnięcia `naprawy.przedmiot_przed_20260917`.

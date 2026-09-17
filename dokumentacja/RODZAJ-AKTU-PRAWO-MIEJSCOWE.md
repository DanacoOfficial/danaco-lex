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
(`prawo_miejscowe_wczytaj.py`, funkcja `_uzupelnij`). Dla rodzaju aktu robił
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

Kod naprawia akty wczytywane od teraz. Te 229 607 już w bazie wymaga
przeliczenia jednym zapisem — po stronie bazy wystarczy przepisać `typ`
z `typ_surowy` wedle tej samej tablicy, z rejestrem cofnięcia. Nie wykonuję tego
teraz, bo nie mam dostępu do bazy w tej turze; zapis do wykonania:

1. rejestr `naprawy.typ_aktu_przed_<data>` ze stanem sprzed zmiany,
2. przepisanie `typ` wyłącznie tam, gdzie jest puste, a `typ_surowy` rozpoznawalny,
3. sprawdzian: liczba aktów z pustym `typ` i niepustym `typ_surowy` ma spaść do
   liczby aktów, których słowa wydawcy tablica nie zna — tę resztę wymienić
   z nazwy, nie zostawiać w ciszy.

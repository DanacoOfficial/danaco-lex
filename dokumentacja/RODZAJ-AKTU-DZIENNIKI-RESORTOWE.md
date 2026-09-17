# Rodzaj aktu w dziennikach resortowych — 5 348 aktów odzyskanych

| | |
|---|---|
| Stan | naprawione 17 września 2026 |
| Tabela | `dzienniki_resortowe_budowa.akt_resortowy` |
| Rejestr cofnięcia | `naprawy.typ_resortowy_przed_20260917` |

## Co było

7 233 akty resortowe miały puste pole `typ`, choć wydawca podaje rodzaj wprost
w tytule: „Zarządzenie Ministra Sprawiedliwości z dnia 13 sierpnia 2021 r. …".
Dla filtra „rodzaj aktu" w kaskadzie takie akty nie istnieją.

## Co zrobiono

Rodzaj wzięty z pierwszego wyrazu tytułu, tą samą listą nazw co w prawie
miejscowym (zarządzenie, obwieszczenie, komunikat, decyzja, postanowienie,
informacja, ogłoszenie, uchwała, porozumienie, wytyczne, regulamin, apel,
stanowisko). **Zapisanych 5 348 aktów.**

## Co zostało i dlaczego

| grupa | aktów |
|---|---:|
| **tytuł jest pusty** — wydawca nie podał nic | 1 885 |
| **tytułem jest zeszyt, nie akt**: „Dziennik Urzędowy Nr 8 z dnia 31 grudnia…" | 1 167 |
| pozostałe nazwy spoza listy | 303 |
| razem bez rodzaju | 3 355 |

Druga grupa to ten sam defekt co w prawie miejscowym i w Dzienniku Ustaw sprzed
1950 r.: **pod adresem pozycji stoi cały zeszyt**. Tu widać go od strony
metryki — tytułem aktu jest nazwa i numer zeszytu wraz z datą wydania, a nie
tytuł aktu. 1 167 wpisów resortowych to zeszyty podszywające się pod pozycje.

Nie zgaduję dla nich rodzaju: dopóki pod adresem leży zeszyt, każdy rodzaj
byłby zmyślony. Te akty czekają na to samo rozcięcie po spisie treści, które
opisuje `ROZCIECIE-STRON-DZIENNIKA.md`.

## Samorządy zawodowe — domknięte do zera

W `samorzady_budowa.akt` 225 aktów nie miało rodzaju: nazwa pliku składu niesie
człon rodzaju między kodem organu a rokiem (`…-krdl-uchwala-iv_2016_85`), ale
NRA i NIA składają go bez tego członu (`SamorzadZaw-nra-kza_2025_1`). Rodzaj stoi
wtedy w pierwszym wierszu treści — sprawdzone w pliku:

```
Uchwała Nr 1
Krajowego Zjazdu Adwokatury
z dnia 27 czerwca 2025 roku
```

Rodzaj wzięty z pierwszego wiersza treści. **Aktów bez rodzaju: 0.**
Rejestr cofnięcia `naprawy.rodzaj_samorzady_przed_20260917`.

| rodzaj | aktów |
|---|---:|
| uchwała | 8 313 |
| stanowisko | 2 683 |
| apel | 356 |
| zarządzenie | 28 |
| obwieszczenie | 27 |
| regulamin | 12 |
| oświadczenie | 1 |

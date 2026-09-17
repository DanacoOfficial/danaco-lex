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

## Tytuły samorządów zawodowych odzyskane ze składu — 17 września

3 519 z 11 420 aktów samorządów zawodowych miało `tytul` pusty: wydawca nie daje
metryki, a ładowacz brał tytuł wyłącznie z niej. Bez tytułu akt jest niewidoczny
dla wyszukiwania po tytule i dla każdego wykazu.

Tytuł stoi w pierwszych wierszach pliku składu w postaci drukowanej przez organ.
`baza/naprawy/47_tytuly_samorzadow.py` bierze wiersze niepuste od początku,
kończąc na zdaniu „w sprawie …" albo przed „Na podstawie …" (to już podstawa
prawna, nie tytuł). **Odczytanych 3 519 z 3 519. Aktów bez tytułu: 0.**

| samorząd | aktów |
|---|---:|
| kidl | 851 |
| pibr | 845 |
| iarp | 674 |
| kif | 308 |
| nipip | 294 |
| kirm | 247 |
| kilw | 245 |
| nra | 48 |
| kidp | 4 |
| pirp | 3 |

Rejestr cofnięcia `naprawy.tytul_samorzady_przed_20260917`.

**Zauważone przy okazji:** wśród dwunastu samorządów nie ma Krajowej Izby Radców
Prawnych. To luka źródłowa, nie wada zapisu — do domknięcia razem z pozostałymi
publikatorami samorządowymi.

## Tytuły dzienników resortowych — 1 256 odzyskanych, 629 nieczytelnych w składzie

Ten sam skrypt, gałąź `--galaz resortowe`. Tu plik nie zaczyna się tytułem:
przed nim stoi koperta podpisu elektronicznego („Tomasz Piotr Wyderka
2021.01.13 16:14:08 +01'00'") i winieta dziennika. Tytuł zaczyna się dopiero
w wierszu z nazwą rodzaju aktu (`ZARZĄDZENIE`, `DECYZJA`, `OBWIESZCZENIE`…),
więc bieg wymaga takiego wiersza i bez niego nie zapisuje nic.

| | aktów |
|---|---:|
| zbadanych (bez tytułu) | 1 885 |
| **odczytanych i zapisanych** | **1 256** |
| bez czytelnego tytułu w składzie | 629 |

Te 629 to wiersze **rozstrzelone przez skład**: `M I N I S T R A K U L T U R Y`
— jedna spacja między literami i jedna między wyrazami. Sklejenie daje
`MINISTRAKULTURY`, a granic wyrazów nie da się odtworzyć bez słownika.
**Lepszy jawny brak niż zlepek w bazie** — bieg rozpoznaje taki wiersz
(ponad 30 % jednoliterowych wyrazów) i odkłada akt bez zapisu.

Rejestr cofnięcia `naprawy.tytul_resortowe_przed_20260917`.

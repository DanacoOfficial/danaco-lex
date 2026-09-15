# Weryfikacja gałęzi autotez — pomyłka kodeksu karnego z cywilnym

Sprawdzono WYŁĄCZNIE błąd gałęzi (karny/cywilny), zgodnie z poleceniem Operatora — bez
patrzenia na limity znaków, cytaty czy inną formę. Żadnej tezy nie odrzucono; błędne
oznaczono do ponownej ekstrakcji.

Wejście: `komplet-do-odbioru/komplet-autotez.jsonl` (46 967 orzeczeń, zdeduplikowany).
Skrypt: `weryfikacja_galezi.py`. Lista błędów: `blad-galezi-do-ekstrakcji.jsonl`.

| Miara | Liczba | Udział |
|---|---:|---:|
| Sprawdzonych | 46 967 | 100 % |
| **Błąd gałęzi → do ponownej ekstrakcji** | **1 229** | **2,6 %** |
| — sprawa karna z aktem cywilnym | 1 218 | |
| — sprawa cywilna/pracy/gospodarcza z aktem karnym | 11 | |
| Sygnatura niejednoznaczna (nie karna/cywilna — np. adm., podatkowa) | 12 952 | |
| Akt bez jednoznacznej gałęzi (mieszany/brak sygnału) | 4 649 | |

## Interpretacja
- 1 229 orzeczeń ma tezę z niewłaściwej gałęzi — to pozostałości starego promptu (0xxx),
  które przetrwały deduplikację, bo dla tych orzeczeń nie było wersji z poprawionego biegu.
  Wszystkie idą do ponownej ekstrakcji (nie do odrzucenia).
- 12 952 „niejednoznacznych" to sygnatury spoza osi karny/cywilny (administracyjne,
  podatkowe, wieczystoksięgowe itd.) — poza zakresem tej kontroli, nie są błędem.
- 4 649 „akt nierozstrzygnięty" — teza wskazuje akt bez wyraźnej gałęzi karnej/cywilnej
  (ustawy szczególne) albo miesza sygnały; nie klasyfikowane jako błąd.

## Następny krok
Ponowna ekstrakcja tezy dla 1 229 orzeczeń z `blad-galezi-do-ekstrakcji.jsonl` — po
danaco_id, z poprawionym promptem (gałąź wymuszana sygnaturą). Nie kasować obecnych tez.

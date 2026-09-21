# ⛔ TA USŁUGA PRACUJE NA NIEPEŁNEJ BAZIE — DO PRZEBUDOWY

**Stan na 18.09.2026. Nie traktować wyników tej usługi jako miarodajnych.**

## Czego brakuje

| Zasób | Ma wektory | Pokrycie |
|---|---|---:|
| Przepisy (jednostki redakcyjne) | 90 043 z 1 966 570 | **5 %** |
| Orzeczenia | 0 z 2 870 812 | **0 %** |
| Prawo miejscowe | 0 z 1 722 212 | **0 %** |
| Akty resortowe, nadzór, interpretacje | 0 | **0 %** |

Indeksy pełnotekstowe GIN, na których stał tor pełnotekstowy, zostały **skasowane
18.09.2026** (rejestr cofnięcia: `naprawy.indeksy_gin_20260918`). Ten tor nie ma
już czym pracować.

## Dlaczego tak jest

Źródła bazy zostały domknięte dopiero 18.09.2026 (patrz
`dokumentacja/DOMKNIECIE-ZRODEL-20260918.md`). Indeksacja i wektory budowane
przed tą datą powstawały na niekompletnym materiale — każdy pomiar trafności
z tamtego okresu mówi tylko o tym, czy pytanie trafiło w te 5 %, a nie o jakości
metody.

## Co ma się stać

Po zakończeniu przebudowy bazy **ten silnik trzeba zbudować od nowa**, wedle
architektury Operatora:

1. Indeksacja DanacoLex bez zer wiodących, na całym domkniętym korpusie.
2. Wektory **krótkie**: numer artykułu, nazwa aktu i tytuł znaczeniowy jako
   osobne wektory — nie sklejona etykieta i nie pełna treść.
3. Pierwszym torem jest wektor i numer DanacoLex. Wyszukiwanie pełnotekstowe
   nie wraca: zwraca ćwierć miliona trafień tam, gdzie prawnik potrzebuje
   dziesięciu.

Do tego czasu usługa stoi wyłącznie po to, żeby `most/api_lex_v2.py` nie zwracał
błędu. Nie rozbudowywać jej i nie odtwarzać skasowanych indeksów GIN.

## 18.09.2026 — usługa pracuje już tylko torem wektorowym i dosłownym

Tor pełnotekstowy został **zdjęty**, nie zepsuty: klasa `TorPelnotekstowy` wycięta
z `uslugi/zapytania/tory.py`, jej wywołanie z `uslugi/zapytania/usluga.py`, a wraz
z nimi indeksy GIN, kolumna `akty.brzmienie.tsv` i wyzwalacz `brzmienie_tsv_odswiez`.

**Usługa odpowiada i ma odpowiadać dalej** — sprawdzone po zmianie: zapytanie
„przedawnienie roszczeń majątkowych" zwraca na pierwszej pozycji art. 117 Kodeksu
cywilnego. Zwraca natomiast **mniej pozycji niż przed zmianą** i to jest stan
zamierzony na czas przebudowy.

**Nie przywracać toru pełnotekstowego.** Pomiar, dla którego zapadła ta decyzja
(sam tor trafia na pozycji 1 w 4,7 % pytań opisowych i obniża wynik złożenia),
stoi w `dokumentacja/WYSZUKIWANIE-ZALOZENIA-OPERATORA.md`, rozdział „Tor
pełnotekstowy zdjęty". Przywrócenie wymaga nowego pomiaru na zbiorze odniesienia,
nie zgłoszenia „usługa zwraca mniej niż kiedyś".

# Jednostki miejscowe o powtórzonym oznaczeniu — znalezisko do zmierzenia

| | |
|---|---|
| Stan | otwarte, nie naprawiane |
| Wykryte | 17 września 2026 r., przy nadawaniu numerów DanacoLex |

## Co widać

Ścieżka jednostki nie jest w akcie jednoznaczna:

| | par |
|---|---:|
| jednostek dzielących ścieżkę z inną jednostką tego samego aktu | **94 680** |
| w tym załączniki | 84 381 |
| w tym paragrafy | 10 299 |
| **z tą samą ścieżką i tą samą kolejnością** | **14 624** |

Pierwsza liczba nie musi być wadą. Uchwała bywa nośnikiem dwóch załączników
o tym samym numerze: własnego i załącznika uchwały zmienianej, wklejonego
w treść. Przykład zmierzony: akt `/akty-miejscowe/lubelskie/2025/105` ma sześć
załączników o oznaczeniach 3, 4, 1, 2, 3, 4 — pierwsza para pochodzi z uchwały
zmienianej, druga jest własna.

**Druga liczba to już sygnał.** 14 624 jednostki mają nie tylko tę samą ścieżkę,
ale i tę samą kolejność w akcie — a kolejność nadaje rozbiór, nie wydawca. Dwie
jednostki na tym samym miejscu w tym samym akcie znaczą, że rozbiór przeszedł po
tym akcie dwa razy albo że cięcie zdublowało blok.

## Czego to nie blokuje

Numerów: adres trwały drugiego i dalszego wystąpienia dostaje przyrostek
z identyfikatorem wiersza, więc wszystkie 9 673 083 jednostki mają numer,
a adresów zdublowanych w rejestrze jest zero.

## Co trzeba zmierzyć, zanim cokolwiek się ruszy

1. Czy w parach o tej samej kolejności treści są identyczne co do bajtu — wtedy
   to duplikat rozbioru i wolno jeden zdjąć.
2. Czy różne — wtedy to dwa różne przepisy o jednym oznaczeniu i zdjęcie
   któregokolwiek zabrałoby treść.

Bez tego pomiaru nie wolno usunąć ani jednego wiersza.

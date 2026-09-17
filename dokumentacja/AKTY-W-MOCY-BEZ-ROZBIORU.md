# 10 952 akty w mocy bez rozbioru — co naprawdę je blokuje

| | |
|---|---|
| Stan | zmierzone 17 września 2026, **niedomknięte** |
| Pozycja w rejestrze luk | „Akty obowiązujące z tekstem, typu mającego jednostki redakcyjne, bez rozbioru" — waga krytyczna |

## Powód zapisany w kolejce mówi o objawie, nie o przyczynie

Kolejka ręczna podaje dla tych aktów powody: `brak-znacznika` 9 226,
`n6-mniej-niz-dwie-jednostki` 7 374, `n6-numeracja-nieciagla` 2 707,
`pierwszy-znacznik-nie-jest-1` 1 689 (akt bywa w kilku grupach naraz).

Brzmi to jak wada rozbioru. Sprawdzenie treści mówi co innego.

## Co widać w treści

| miara na 10 952 aktach | wynik |
|---|---:|
| ma w pierwszych 3 000 znaków znacznik `Art. 1` albo `§ 1` | **0** |
| niesie żywą paginę dziennika („Dziennik Ustaw", „Monitor Polski") | **4 633** |
| niesie nagłówek obejmujący **dwie pozycje naraz** (`Poz. 282 i 283`) | **1 320** |
| ma gdziekolwiek w treści `§ 1` | 3 412 |
| ma gdziekolwiek w treści `Art. 1` | 296 |

Przykład, `DU/1955/283` (rozporządzenie, 8 135 znaków) — plik zaczyna się tak:

```
Dziennik Ustaw Nr 44 pesa
416 —
Poz. 282 i 283
2) powiat rycki z siedzibą powiatowej rady narodowej w Rykach;
```

Tekst zaczyna się **w środku wyliczenia** poprzedniej pozycji (282) i niesie
stronę dziennika, na której stoją dwie pozycje. Rozbiór nie ma czego ciąć nie
dlatego, że akt nie ma paragrafów, tylko dlatego, że **to nie jest ten akt** —
to strona dziennika przypisana adresowi pozycji.

## Wniosek

Ani jeden z 10 952 aktów nie zaczyna się od znacznika pierwszej jednostki.
Przy prawdziwym akcie byłoby to nieprawdopodobne. To ta sama wada, którą
zamknięto dla 5 780 aktów centralnych biegiem rozcinania stron dziennika —
tu został ogon, którego tamten bieg nie objął.

Kolejność pracy jest więc odwrotna niż zapisana w rejestrze luk: **najpierw
rozciąć strony na pozycje, dopiero potem rozbierać na jednostki**. Rozszerzanie
bramek rozbioru na tym materiale nic nie da, bo materiał nie jest aktem.

Zapisane jako ustalenie, nie jako wykonana naprawa — samo cięcie wymaga biegu
z rejestrem cofnięcia i sprawdzianem całości, jak poprzednio.

## Dlaczego bieg rozcinania stron ich nie bierze

Puściłem na tym materiale istniejący bieg `32_rozciecie_stron_dziennika.py`
na sucho. Wynik: **aktów do rozcięcia 0**. Wszystkie 20 105 aktów ze znacznikiem
`tekst-strony-dziennika-nie-aktu` odpada na bramkach, każdy z nazwanym powodem:

| powód odrzutu bramki | aktów |
|---|---:|
| brak samodzielnego nagłówka numeru pozycji w treści | 8 546 |
| nagłówki nie zgadzają się z żywą paginą | 6 518 |
| Monitor międzywojenny (inny układ strony) | 2 361 |
| część nie jest domknięta | 1 387 |
| strona bez paginy | 1 123 |
| żadna część nie jest domknięta | 159 |
| dwa nagłówki tej samej pozycji | 11 |

Bieg bierze granice pozycji **wyłącznie z tego, co wydawca wydrukował**: z żywej
paginy i z samodzielnego nagłówka numeru pozycji. Gdy strona nie ma jednego albo
drugiego, bieg nie zgaduje — i słusznie.

Wniosek: ogona nie domknie ta metoda. Potrzebne jest inne źródło granicy, a jest
nim **spis treści zeszytu**: pierwsza strona każdego zeszytu podaje numer
pozycji, organ, datę i **stronę początkową**. Mając stronę początkową kolejnej
pozycji, granicę da się postawić bez zgadywania nawet tam, gdzie nagłówka
pozycji nie wydrukowano.

To jest następna robota na tym materiale — z własnym rejestrem cofnięcia
i sprawdzianem, że suma części odtwarza stronę co do znaku.

---
name: USTALENIA-WERSJONOWANIE-AKTOW
description: Pomiar kompletności wersjonowania aktów w bazie zastanej — czego w niej nie ma
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: ustalenia z pomiaru
---

# Wersjonowanie aktów — czego w bazie zastanej nie ma

Wymóg Operatora brzmi: repozytorium ma nieść **nie tylko akt obowiązujący, lecz
wszystkie brzmienia — uchylone i nieaktualne — z pełnym zakresem obowiązywania od–do**.

Pomiar na wyciągu z migawki rozstrzyga, ile z tego wymogu baza zastana pokrywa.

## Wynik

| Miara | Wartość | Udział |
|---|---:|---:|
| akty razem | 43 004 | 100 % |
| `wersja_od` wypełniona | 42 987 | 99 % |
| **`wersja_do` wypełniona** | **12** | **0,03 %** |
| akty z wpisem w tabeli wersji | 314 | 0,7 % |
| akty z więcej niż jedną wersją | 292 | 0,7 % |
| **akty z historycznymi brzmieniami jednostek** | **287** | **0,7 %** |
| akty z jakimkolwiek śladem wersjonowania | 11 463 | 26 % |

## Co to znaczy

**Osi czasu w tej bazie praktycznie nie ma.** Data początku obowiązywania jest wszędzie,
ale data końca — **przy dwunastu aktach na czterdzieści trzy tysiące**. Bez niej nie da
się odpowiedzieć na pytanie „jak brzmiał ten przepis 14 marca 2019 roku", a to jest
pytanie, dla którego repozytorium wersji w ogóle powstaje.

**Historia brzmień istnieje wyłącznie dla kodeksów.** 370 964 historyczne brzmienia
jednostek redakcyjnych rozkładają się na **287 aktów**:

| Akt | Brzmień historycznych |
|---|---:|
| Kodeks postępowania cywilnego | 18 640 |
| Kodeks cywilny | 14 137 |
| Kodeks postępowania karnego | 8 400 |
| Ordynacja podatkowa | 7 692 |
| Prawo upadłościowe | 6 272 |
| Prawo o postępowaniu przed sądami administracyjnymi | 5 900 |
| Ustawa o funduszach inwestycyjnych | 5 836 |
| Kodeks spółek handlowych | 5 443 |
| Prawo bankowe | 5 043 |
| Postępowanie egzekucyjne w administracji | 4 794 |

Dla pozostałych **42 717 aktów historii brzmień nie ma w ogóle** — jest tylko stan
bieżący.

**Warstwa tekstów jednolitych to nie to samo co wersjonowanie.** 11 426 aktów ma rolę
w łańcuchu tekstu jednolitego: 5 177 kopii tekstu jednolitego, 3 871 reprezentantów,
2 297 brzmień pierwotnych, 81 duplikatów skrótu. To mówi, że ten sam akt leży w bazie
kilka razy pod różnymi kluczami — czyli jest źródłem zawyżenia liczby aktów, a nie
gotową osią czasu.

## Wniosek

Wymogu pełnego wersjonowania **nie da się spełnić z tej bazy**. Trzeba go zbudować
z rejestru ELI Sejmu, który publikuje kolejne brzmienia i daty ich obowiązywania —
i to jest osobne zadanie zasilania, nie kwestia przełożenia danych.

Baza zastana wnosi do tego zadania dwie rzeczy wartościowe: **komplet brzmień
kodeksów** (287 aktów, 370 964 jednostki) oraz **mapę łańcuchów tekstów jednolitych**
(11 326 powiązań), która pozwala rozpoznać, które pozycje rejestru są tym samym aktem
w kolejnych brzmieniach.

## Co z tego wynika dla modelu danych

1. Zakres obowiązywania musi być **wymuszany przez bazę**, nie pilnowany audytem —
   typ zakresu dat z ograniczeniem wykluczającym nakładanie się wersji tej samej
   jednostki. Kolumna tekstowa bez kontroli dała 12 wypełnień na 43 004.
2. Akt i jego brzmienia to **jeden byt z wieloma wersjami**, nie kilka bytów pod
   różnymi kluczami. Obecny układ, gdzie tekst jednolity jest osobnym „aktem",
   jest źródłem rozszczepienia tożsamości opisanego osobno.
3. Brak daty końca musi być **stanem jawnym** („obowiązuje nadal"), a nie pustką
   nieodróżnialną od braku danych.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

---
name: KATEGORIE-I-FILTRY
description: Przeglądanie w układzie serwisu prawniczego — kategorie dokumentów, podkategorie aktów i filtry z licznikami
product: Danaco LEX
version: 1.0.0
date: 17.09.2026
mark: zbudowane
---

# Kategorie i filtry — układ, który wskazał Operator

Wzorzec: SIP LEX. **Nie drzewo katalogów, tylko kategorie dokumentów plus filtry
z licznikami.** Zbudowane na naszych danych, liczniki wyliczone z góry
(`wspolne.filtr`), więc odpowiedź nie liczy niczego po dwóch milionach wierszy.

## Kategorie — `GET /kategorie`

| kategoria | pozycji |
|---|---:|
| Orzeczenia i pisma urzędowe | 2 871 304 |
| **Akty prawne** | **1 990 153** |
| ├ Akty prawa miejscowego | 1 677 681 |
| ├ Dz.U. i M.P. | 164 434 |
| ├ Dzienniki UE | 108 209 |
| ├ Dzienniki resortowe | 28 409 |
| └ Akty korporacyjne | 11 420 |
| Tezy z piśmiennictwa | 908 464 |
| Linie orzecznicze | 553 466 |
| Interpretacje podatkowe | 29 176 |
| Komentarze i publikacje | 8 049 |
| **Wzory pism** | **92** |

Czego u nas nie ma wobec wzorca: Strefa szkoleń, Procedury, Prawo.pl,
Pomniki prawa, Projekty ustaw.

## Wzory pism — z książki na pozycje

W składzie leżał **jeden plik EPUB** („Wzory pism procesowych w sprawach karnych
dla obrońców i pełnomocników z objaśnieniami") i nic z niego nie wchodziło do
bazy — kategoria była pusta, choć materiał był.

Granicy wzoru nie zgadujemy: bierzemy ją **ze spisu treści wydawcy**, tak samo
jak granicę pozycji dziennika bierzemy z paginy. dawny ładowacz wzorów pism (zdjęty 21.09.2026)
czyta kotwice spisu i tnie treść od kotwicy wzoru do kotwicy następnego.

| | |
|---|---:|
| wzorów | **92** |
| z podstawą prawną w tytule (`art. 23a k.p.k.`) | **87** |
| znaków treści | 544 265 |

Tabela `wzory_budowa.wzor`; filtry kategorii: podstawa prawna i zbiór.
Pozycje typu „1. Wniosek o zawieszenie postępowania — art. 22 k.p.k.",
„2. Wniosek o skierowanie sprawy do mediacji — art. 23a k.p.k.".

## Filtry — `GET /kategorie/akty-prawne`

| wymiar | pozycje |
|---|---|
| **Obowiązywanie** | Akt nieoceniany 78 044 · Akt utracił moc 65 913 · Akt obowiązujący 20 410 · Akt oczekujący 67 |
| **Rodzaj** | Rozporządzenie 66 883 · Obwieszczenie 19 011 · Zarządzenie 18 843 · Postanowienie 17 161 … (46) |
| **Wydawnictwo** | Dziennik Ustaw 97 788 · Monitor Polski 66 646 · dzienniki województw · Dz.U. UE · dzienniki resortowe · samorządy |
| **Autorzy** | Prezydent RP 14 302 · Rada Ministrów 13 378 · Minister Finansów 9 112 … (60) |
| **Dziedziny** | 30 pól w układzie LEX — niżej |
| **Dekada** | 1918–2026 |

## Dziedziny — 30 pól, nazwa w nazwę jak u wzorca

Słownik ISAP jest płaski (2 476 haseł bez nadrzędności), więc piętro „dziedzina"
zrobiliśmy sami: `baza/indeksy/mapa_haslo_dziedzina.py` — cała mapa w jednym
pliku, hasło rozpoznaje wzorzec nazwy, wzorce czytane od najwęższego do
najszerszego, `wyjątki` zdejmują zachłanność rdzenia.

**675 haseł ma dziedzinę (138 371 przypisań); 688 haseł zostaje bez niej
(39 636).** Hasło bez dopasowania nie dostaje dziedziny na siłę.

### Trzy pułapki złapane po drodze

| pułapka | szkoda | poprawka |
|---|---|---|
| `umow` w prawie cywilnym | „umowy międzynarodowe", 9 418 aktów, szło do cywilnego | prawo międzynarodowe czytane wcześniej |
| `rodo` bez granicy wyrazu | łapało „naRODOwe", „międzynaRODOwe", „ochrona śRODOwiska" — **11 976 aktów w Ochronie danych osobowych** | wzorce dopasowywane od początku wyrazu (`\b`) |
| `sad` bez granicy wyrazu | łapało „zaSADy" | jak wyżej |

Sprawdzian jest jawny: `--diagnoza` wypisuje 25 najcięższych wzorców razem
z tym, co złapały — tak znaleziono wszystkie trzy.


## Filtry orzeczeń — `GET /kategorie/orzeczenia`

Organ orzekający w tym samym układzie co u wzorca, liczby nasze:

| organ | orzeczeń |
|---|---:|
| Wojewódzkie sądy administracyjne | 1 468 131 |
| Sądy powszechne — szczebel nierozpoznany | 453 738 |
| Naczelny Sąd Administracyjny | 307 617 |
| Sąd Najwyższy | 204 213 |
| Sądy okręgowe | 160 855 |
| Sądy apelacyjne | 94 238 |
| Inne organy | 58 115 |
| Krajowa Izba Odwoławcza | 47 713 |
| Sądy rejonowe | 37 105 |
| Trybunał Sprawiedliwości | 18 019 |
| Trybunał Konstytucyjny | 11 984 |
| Europejski Trybunał Praw Człowieka | 9 576 |

Drugi wymiar to **konkretny sąd** (80 pozycji z rejestru `wspolne.sad`):
WSA w Warszawie 430 221, NSA 307 430, SN 204 239, WSA w Gliwicach 130 049…
Trzeci i czwarty: dekada orzeczenia i rodzaj orzeczenia.

**453 738 orzeczeń ma tylko kategorię „powszechny" bez szczebla** — to ta sama
luka, co 506 506 orzeczeń bez przypisanego sądu. Wzorzec rozbija je na sądy
okręgowe, rejonowe i apelacyjne; u nas czekają na rozpoznanie po sygnaturze.

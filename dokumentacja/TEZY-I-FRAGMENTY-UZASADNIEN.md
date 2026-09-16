---
name: TEZY-I-FRAGMENTY-UZASADNIEN
description: Dlaczego „760 tysięcy tez bez normy" to liczba myląca — rozdział tez właściwych od fragmentów uzasadnień
product: Danaco LEX
version: 1.0.0
date: 16.09.2026
mark: przebudowa LEX
---

# Tezy a fragmenty uzasadnień — rozdział pojęć i liczb

## Rzecz do sprostowania

W audytach i planach powtarza się liczba **760 554 tezy bez przypisanej normy prawnej**
z wnioskiem, że „wyszukiwanie po przepisie sięga do jednej tezy na sześć". Liczba jest
prawdziwa arytmetycznie i myląca merytorycznie: bierze mianownik z całej tabeli
`pismiennictwo.teza`, w której **82 % pozycji to nie tezy**.

## Co naprawdę stoi w tabeli

`pismiennictwo.teza.postac` rozróżnia dwie rzeczy zupełnie różnej natury.

| `postac` | pozycji | co to jest |
|---|---:|---|
| `teza` | 161 102 | teza właściwa — zdanie prawne z nagłówkiem normy |
| `fragment-uzasadnienia` | 747 362 | urywek uzasadnienia wyjęty z bazy zastanej |
| **razem** | **908 464** | |

**Fragment uzasadnienia nie ma normy tezy i mieć jej nie może.** Nie jest tezą, tylko
kawałkiem tekstu orzeczenia; nie poprzedza go nagłówek „art. … ustawy …", bo nagłówka
tam nigdy nie było. Z 747 362 fragmentów zaledwie **258** w ogóle zaczyna się od „Art.".
Przypisanie im normy wymagałoby albo modelu, albo sięgnięcia po `orzecznictwo.powolanie`
— a to przepisy powołane w całym orzeczeniu, nie norma tezy; projekt tego zabrania
(zasada: lepiej zostawić nieprzypisane niż przypisać błędnie).

Decyzja 43 Operatora już to przesądziła po stronie wyszukiwania: do kolekcji
wektorowej `lex_tezy_v3` wchodzą **wyłącznie** pozycje `postac = 'teza'`.
Fragmenty uzasadnień nie pokazują się w wynikach. Metryka powinna liczyć to samo,
co widzi użytkownik.

## Pokrycie normą tam, gdzie norma ma sens

| pochodzenie | postać | z normą | razem | pokrycie |
|---|---|---:|---:|---:|
| `autoteza-ai-baza` | teza | 89 349 | 89 360 | 99,99 % |
| `autoteza-gpu` | teza | 23 086 | 23 088 | 99,99 % |
| `portal-orzeczen` | teza | 33 127 | 43 887 | 75,5 % |
| `baza-zastana` | teza | 2 348 | 4 767 | 49,3 % |
| `baza-zastana` | fragment uzasadnienia | 0 | 747 362 | — (z natury) |
| **tezy właściwe razem** | | **147 910** | **161 102** | **91,8 %** |

Osobno `pismiennictwo.autoteza`: **66 764 z 67 532** mają normę, czyli **98,9 %**.

## Ile realnie zostaje otwarte

Nie 760 tysięcy, tylko **13 192 tezy właściwe**:

* **10 760 tez Portalu Orzeczeń** — rekord Portalu nie niesie `<legalBasis>`.
  Portalowe `<references>` to przepisy całego orzeczenia, nie norma tezy, i CHECK
  na `pismiennictwo.norma_tezy.zrodlo_normy` świadomie ich nie dopuszcza.
* **2 419 tez bazy zastanej** — brak odpowiednika w `orzeczenie_przepisy.*.jsonl.zst`.
  Tor `teza-yaml` wykorzystał wszystko, co to źródło miało: zawiera ono dokładnie
  2 348 orzeczeń i wszystkie 2 348 zostały przypięte.
* **13 autotez** bez normy w zapisie modelu.

Żadnej z tych pozycji nie domknie kolejny bieg istniejącym narzędziem. Domknięcie
wymagałoby generowania modelem — do osobnej decyzji Operatora, nie po drodze.

## Jak to liczyć od teraz

`kontrola/metryka_bazy.py` rozdziela te pozycje w tabeli „Pozostałe zasoby bazy":
tezy łącznie, tezy właściwe, fragmenty uzasadnień, tezy właściwe z normą, autotezy
i autotezy z normą. Wskaźnik pokrycia normą liczy się **wobec tez właściwych**,
nie wobec całej tabeli.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

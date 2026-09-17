---
name: JEDNOSTKI-GALEZI
description: Podział redakcyjny dzienników resortowych i samorządów zawodowych — ta sama reguła co w prawie miejscowym
product: Danaco LEX
version: 1.0.0
date: 17.09.2026
mark: bieg wykonany
---

# Dzienniki resortowe i samorządy zawodowe dostają jednostki redakcyjne

## Co było

Obie gałęzie stały w bazie z pełną treścią i **zerem jednostek** — tak samo jak
prawo UE przed biegiem `jednostki-ue-2026-09-17`. Filtr „numer artykułu" ich nie
widział, a wynik wyszukiwania mógł wskazać najwyżej cały akt.

## Reguła: nie pisać nowej, wziąć dowiedzioną

Zarządzenie ministra i uchwała krajowej rady mają **tę samą budowę co uchwała
rady gminy**: `§ 1.`, ustęp, punkt, litera, załącznik. Rozbiór bierzemy więc
gotowy z `baza/segmentacja/lokalne_jednostki.py` — razem z jego bramkami
(znacznik w treści, pokrycie korpusu, gęstość cyfr, próg długości) i trzema
przebiegami (tabela wycięta, dopisanie `§`). `galezie_jednostki.py` jest samym
ładowaczem: czyta treść, woła `segmentuj`, zapisuje.

## Wynik

| gałąź | aktów | pociętych | jednostek |
|---|---:|---:|---:|
| dzienniki resortowe | 28 409 | **19 743 (69 %)** | **331 996** |
| samorządy zawodowe | 11 420 | **1 736 (15 %)** | **12 731** |

Największy odrzut w obu: `brak znacznika paragrafu w korpusie` — 8 195 aktów
resortowych i większość samorządowych. To nie wada: komunikat prezesa GUS,
obwieszczenie o wysokości stawki czy uchwała o nadaniu odznaki nie mają
paragrafów, bo nie mają czego dzielić.

## Numery i adresy

`baza/indeksy/numery_jednostek_galezi.py --galaz resortowe|samorzady|ue` nadaje
numery z jednej sekwencji składu. Adres trwały ujednolicony z konwencją aktów
centralnych: `§ 4` → `par-4`, `art. 12` → `art-12`.

**Ponumerowanych: 331 996 z 331 996 i 12 731 z 12 731 — bez reszty.**

Rodzaje `jednostka_resortowa` i `jednostka_samorzadu` dopisane do ograniczenia
`wspolne.indeks_rodzaj_check`.

## Zostaje

Indeks pełnotekstowy nad treścią obu tabel i tor w usłudze — do dołożenia razem
z pozostałymi indeksami gałęzi, po zakończeniu biegu wektorowego.

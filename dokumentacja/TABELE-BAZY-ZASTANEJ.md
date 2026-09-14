---
name: TABELE-BAZY-ZASTANEJ
description: Wykaz 101 tabel migawki lex.db z podzialem na tresc zrodlowa i warstwe pochodna
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: inwentarz
---

# Tabele migawki `lex.db`

Migawka z 14.09.2026 ma **101 tabel**. Dzielą się na trzy warstwy.

## 1. Treść źródłowa — 23 tabele, przenosimy

| Tabela | Wierszy | Kolumn | Co niesie |
|---|---:|---:|---|
| `akty` | 43 004 | 17 | akty prawne — metryka, status, wersja, akt macierzysty |
| `akty_zrodlo` | 43 004 | 10 | kwalifikacja zrodla kazdego aktu (tor A/B/C/D) |
| `akty_wersje` | 2 477 | 13 | wersje aktow: zakres obowiazywania, typ tekstu, zrodlo ELI |
| `akty_tj_powiazania` | 11 326 | 8 | teksty jednolite wiazane z aktem macierzystym |
| `akty_aliasy` | 408 | 3 | alternatywne skroty aktow |
| `akty_bez_rejestru` | 28 | 3 | akty spoza katalogu rejestru |
| `akty_subskrypcje` | 18 444 | 7 | pozycje sledzone pod katem zmian |
| `jednostki_struktury` | 3 014 | 8 | hierarchia aktu: ksiega, tytul, dzial, rozdzial |
| `artykuly` | 982 284 | 16 | jednostki redakcyjne z trescia |
| `artykuly_historyczne` | 370 964 | 9 | brzmienia historyczne jednostek |
| `orzeczenia` | 3 181 383 | 24 | orzeczenia z pelna trescia i metryka |
| `orzeczenia_publikacje` | 4 898 | 15 | publikacje w zbiorach urzedowych |
| `orzeczenia_ranga` | 3 172 321 | 3 | ranga orzeczenia |
| `orzeczenia_sad_norm` | 3 158 271 | 3 | znormalizowana nazwa sadu |
| `orzeczenia_wersje` | 0 | 11 | wersje orzeczen |
| `orzeczenie_przepisy` | 17 413 384 | 7 | powiazanie orzeczenie - przepis |
| `orzeczenie_cytuje` | 6 400 764 | 7 | cytowania miedzy orzeczeniami |
| `komentarze` | 3 378 | 15 | komentarze do przepisow |
| `linie` | 1 115 | 13 | linie orzecznicze |
| `linia_orzeczenia` | 9 723 | 3 | powiazanie linii z orzeczeniami |
| `autotezy_ai` | 89 360 | 15 | tezy generowane modelem |
| `klauzule_niedozwolone` | 7 463 | 13 | rejestr klauzul niedozwolonych |
| `klauzula_orzeczenia` | 2 318 | 3 | powiazanie klauzul z orzeczeniami |
| **razem** | **34 919 331** | | |

## 2. Warstwa pochodna — 15 tabel, pomijamy

Wszystko tutaj powstaje z treści i zostanie policzone od nowa na innym modelu.

| Tabela | Wierszy | Dlaczego pomijamy |
|---|---:|---|
| `chunki` | 38 619 584 | fragmenty do wektorowania — liczone od nowa |
| `chunki_int8` | 38 301 429 | wektory skwantowane int8 — model e5-small  384 wymiary |
| `vec_chunki_bin` | 0 | indeks binarny sqlite-vec — nieczytelny bez rozszerzenia vec0 |
| `semantyka_wektory` | 840 786 | wektory pojeciowe LSA  150 wymiarow |
| `semantyka_model` | 4 | model LSA: slownik, idf, macierz U |
| `kolejka_wektorow` | 326 269 | kolejka fragmentow do przeliczenia |
| `ranking_cytowan` | 15 000 | ranking wyliczany z cytowan |
| `naprawy_log` | 1 745 565 | dziennik napraw — 1,7 mln wstecznych uzupelnien |
| `przebudowa_do_wykonania` | 2 712 | kolejka zadan przebudowy |
| `sn_widziane` | 1 880 | znacznik przetworzonych pozycji SN |
| `lex_konfig` | 95 | konfiguracja silnika |
| `lex_api_klucze` | 4 | klucze API produkcji |
| `lex_api_uzycie` | 15 | liczniki uzycia API |
| `lex_subskrypcje` | 1 | subskrypcje uzytkownikow |
| `lex_subskrypcje_punkt` | 1 | punkty kontrolne subskrypcji |

## 3. Indeksy pełnotekstowe — 57 tabel, pomijamy

Sześć indeksów FTS5, każdy w dwóch odmianach — zwykłej i trygramowej — a każda
odmiana to pięć tabel pomocniczych SQLite (`_data`, `_idx`, `_docsize`, `_config`,
`_content`). Stąd 57 pozycji. Indeksy odtwarza się z treści jednym poleceniem,
więc ich przenoszenie byłoby przenoszeniem tego samego dwa razy.

Indeksowane zbiory: `orzeczenia`, `artykuly`, `komentarze`, `linie`, `autotezy`, `klauzule`.

## Bilans

| Warstwa | Tabel |
|---|---:|
| treść źródłowa | 23 |
| warstwa pochodna | 15 |
| indeksy pełnotekstowe | 57 |
| tabele systemowe SQLite | 6 |
| **razem** | **101** |

Danaco Core CRS v1.1.0 / © Danaco Holding Group

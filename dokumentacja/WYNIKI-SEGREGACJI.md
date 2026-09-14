---
name: WYNIKI-SEGREGACJI
description: Co powstało z rozebrania bazy zastanej — źródła pierwotne z pełną treścią, w podziale na grupy
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: wyniki
---

# Skatalogowane źródła pierwotne

Materiał wyciągnięty z migawki `lex.db` i rozłożony na grupy. Wszystko z **pełną
treścią**, nie samą metryką. Liczby zgodne z bazą źródłową co do wiersza.

## 1. Orzecznictwo

`zrodla/wyciag/orzeczenia/<organ>/<rocznik>.jsonl.zst` — **3 181 383 pełne teksty**
orzeczeń z metryką, 9,5 GB, 400 plików w dwunastu katalogach organów.

| Organ | Orzeczeń |
|---|---:|
| WSA | 1 802 498 |
| NSA | 445 968 |
| SN | 203 454 |
| interpretacja | 198 254 |
| SO | 160 855 |
| powszechny | 144 503 |
| SA | 94 238 |
| inny | 58 115 |
| SR | 37 105 |
| KIO | 22 094 |
| TK | 10 374 |
| TSUE | 3 925 |

### Gałąź prawa — przypisana dla 97 %

`zrodla/wyciag/galezie-orzeczen.jsonl.zst` — po wierszu na orzeczenie, z kodem
repertorium, gałęzią i **źródłem przypisania**.

| Gałąź | Orzeczeń |
|---|---:|
| administracyjne | 1 992 464 |
| cywilne | 315 621 |
| **poza orzecznictwem (interpretacje podatkowe)** | **198 254** |
| gospodarcze | 164 136 |
| finansowe i podatkowe | 141 941 |
| karne | 141 739 |
| pracy i ubezpieczeń | 128 958 |
| konstytucyjne | 11 013 |
| rodzinne | 8 714 |
| międzynarodowe i europejskie | 3 926 |
| zawodowe i dyscyplinarne | 1 225 |
| **nieprzypisane** | **73 392** |

Baza zastana miała gałąź przy **34 %** orzeczeń. Teraz jest przy **97 %**, a każda
pozycja bez przypisania ma **zapisany powód**: 72 903 kod nierozpoznany, 489 brak
sygnatury. Cichej pustki nie ma nigdzie.

### Konkretny sąd — przypięty dla 88 %

`zrodla/wyciag/indeks-sadow.jsonl` — 701 różnych nazw sądów z orzeczeń, dopasowanych
do jednostek z bazy instytucji. **2 797 828 orzeczeń (88 %)** wskazuje konkretną
jednostkę: nie „sąd okręgowy", lecz Sąd Okręgowy w Białymstoku.

Największe grupy bez dopasowania i ich przyczyny:

| Nazwa | Orzeczeń | Dlaczego |
|---|---:|---|
| Dyrektorzy izb skarbowych i KIS | ~196 000 | **to nie są sądy** — organy wydające interpretacje |
| Sąd powszechny | 51 643 | nazwa rodzajowa zamiast jednostki |
| WSA w Gorzowie Wlkp. | 48 702 | zapis skrótowy „Wlkp." wobec pełnego w rejestrze |
| Krajowa Izba Odwoławcza | 22 094 | organ pozasądowy, ma własną pozycję |
| Sąd Okręgowy / Sąd Rejonowy | 26 647 | nazwa rodzajowa bez miejscowości |
| TSUE | 3 925 | poza krajowym rejestrem sądów |

## 2. Akty prawne

`zrodla/wyciag/akty-segregacja/`

| Przekrój | Plików | Pozycji |
|---|---:|---:|
| `jednostki/` — **treść, jeden plik na akt** | 43 006 | 982 284 jednostki redakcyjne |
| `wg-publikatora/<DU\|MP>/<rok>` | 107 | 43 004 |
| `wg-statusu/` | 6 | 43 004 |
| `wg-dziedziny/` | 12 | 43 004 |

Rozkład statusów: 17 926 obowiązujących, 9 123 uchylone, 5 704 wygasłe, 5 370 objętych
tekstem jednolitym, 3 544 jednorazowe, 1 337 archiwalnych.

### Łańcuchy wersji

`zrodla/wyciag/akty/lancuchy-wersji.jsonl.zst` — **43 004 pozycje tabeli aktów to
35 446 rzeczywistych aktów**. 7 558 pozycji to kolejne brzmienia tego samego aktu,
leżące w bazie zastanej obok siebie jako osobne byty. 2 977 łańcuchów ma więcej niż
jedną pozycję, najdłuższy ma 18.

## 3. Piśmiennictwo

`zrodla/wyciag/pismiennictwo-segregacja/`

**Komentarze — 3 378, podzielone na 18 kodeksów i 47 publikacji.** Rozkład pokazuje
lukę materiałową wprost:

| Kodeks | Komentarzy |
|---|---:|
| Kodeks cywilny | 1 017 |
| Kodeks postępowania cywilnego | 586 |
| Kodeks karny | 449 |
| Kodeks postępowania karnego | 405 |
| Kodeks karny wykonawczy | 395 |
| Kodeks postępowania administracyjnego | 226 |
| ustawa o systemie ubezpieczeń społecznych | 201 |

Poza tym pojedyncze pozycje. **Kodeksu spółek handlowych, rodzinnego i pracy nie ma
w ogóle** — to potwierdza ustalenie o braku materiału, nie o wadzie importu.

**Linie orzecznicze — 1 115**, podzielone na 6 dziedzin i 8 autorów: 539
administracyjne, 327 cywilne, 117 nieprzypisanych, 74 karne, 31 zamówienia publiczne,
27 pracy i ubezpieczeń. **118 linii nie ma ani jednego powiązanego orzeczenia.**

## 4. Powiązania i taksonomia

| Zbiór | Pozycji |
|---|---:|
| orzeczenie – przepis | 17 413 384 |
| cytowania między orzeczeniami | 6 400 764 |
| rangi orzeczeń | 3 172 321 |
| znormalizowane nazwy sądów | 3 158 271 |
| autotezy | 89 360 |
| klauzule niedozwolone | 7 463 |
| sądy w drzewie | 396 |
| wydziały z właściwością rzeczową | 2 191 |
| wpisy właściwości miejscowej | 10 074 |

## Czego w tym jeszcze nie ma

- **Gałęzi prawa przy aktach** — wymaga słownika, który czeka na rozstrzygnięcie.
  Cztery drogi wyprowadzenia są zmierzone i opisane osobno.
- **Pełnego wersjonowania** — w bazie zastanej go nie ma; trzeba je zbudować z ELI.
- **Warstwy etykiet tematycznych i wektorów** — etap po ustaleniu słownika.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

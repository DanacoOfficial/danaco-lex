---
name: STAN-POSIADANIA-I-LUKI-ZRODEL
description: Audyt posiadanych źródeł aktów i orzecznictwa oraz wykaz luk do pełnego kompletu poprawnych źródeł
product: Danaco LEX
version: 1.2.0
date: 14.09.2026
mark: audyt na 22:50 UTC, liczby policzone na wykazie v2
---

# Stan posiadania i luki źródeł LEX

Wersja 1.2 — audyt policzony skryptem na obecnych plikach (wykaz aktów, wykaz orzeczeń v2
po deduplikacji WSA/NSA i korektach dat, katalogi nowego materiału). Zastępuje wersję 1.1.

## 1. Akty prawne

| Miara | Liczba |
|---|---:|
| Akty w rejestrze (łańcuchy tożsamości) | **155 039** — Dz.U. 88 689, M.P. 66 350 |
| Obowiązujące / nieobowiązujące | 77 290 / 77 749 |
| **Z tekstem odpowiadającym stanowi bieżącemu** | **35 302** |
| Z tekstem nieaktualnym | 3 654 |
| Bez tekstu w wykazie | 116 082 |
| **PDF postaci O Dz.U. ≥ 2002 (pobrane)** | 14 192 pliki, 13 946 aktów |
| — tekst wydobyty i skorygowany kodowaniem | 13 946 plików `.txt` (`eli-O-tekst/`) |

**Akty normatywne Dz.U. obowiązujące (27 327):** tekst aktualny 21 883 (80 %), nieaktualny 1 764,
bez tekstu w wykazie 3 680.

**Rozwiązanie „bez tekstu” zrobione częściowo (pliki korekt, do wczytania do wykazu):**
- `korekty-akty-O-tekst.jsonl` — **13 946 aktów** dostaje tekst z PDF O: 12 055 bieżący
  (nienowelizowane), 1 891 nieustalone (nowelizowane, do parsera nowelizacji), 702 z załącznikami-skanami,
  150 tekst niepewnej jakości. To domyka 1 435 obowiązujących rozporządzeń od 2002 r.
- Zostają **2 245 aktów sprzed 2002 r.** (2 194 rozporządzenia, 50 dekretów, 1 ustawa) — tylko skan,
  OCR do wykonania; wiele obowiązuje jedynie formalnie (terminy, akty jednorazowe).

### Przepisy i wersjonowanie

| Miara | Liczba |
|---|---:|
| Jednostki redakcyjne | 982 284 — **z tekstu ogłoszonego, do przebudowy** |
| Oś czasu: brzmienia rozłączne | 167 141 (0 nakładek), kopie skrótów 28 504, nierozstrzygalne 962 |
| Historia brzmień na poziomie przepisu | ok. 290 aktów (kodeksy) |

## 2. Orzecznictwo — wykaz v2

| Organ | Unikalne | Pełna treść | Kadłubek | Bez treści | Data pewna | Z tezą |
|---|---:|---:|---:|---:|---:|---:|
| WSA | 1 400 630 | 1 297 182 | 103 448 | 0 | 1 332 295 | 511 970 |
| NSA | 302 494 | 299 953 | 2 541 | 0 | 279 858 | 131 549 |
| SN | 202 839 | 179 028 | 21 363 | 2 448 | 171 918 | 11 913 |
| „powszechny” | 187 557 | 143 021 | 100 | 44 436 | 123 471 | 3 553 |
| SO | 152 369 | 149 744 | 2 624 | 1 | 129 675 | 29 415 |
| SA | 92 219 | 89 364 | 1 058 | 1 797 | 88 971 | 19 973 |
| „inny” | 57 911 | 57 737 | 174 | 0 | 47 069 | 487 |
| SR | 36 401 | 34 907 | 1 494 | 0 | 26 145 | 3 339 |
| KIO | 22 094 | 22 094 | 0 | 0 | 21 861 | 0 |
| TK | 10 374 | 10 372 | 2 | 0 | 10 193 | 1 |
| TSUE | 3 883 | 3 883 | 0 | 0 | 3 463 | 388 |
| **razem** | **2 468 771** | **2 287 285** | **132 804** | **48 682** | **2 234 919** | **712 588** |

Plus 86 076 oznaczonych duplikatów i 198 010 interpretacji podatkowych (osobny zbiór).

**44 436 pozycji „niepobranych” rozwiązanych (plik korekt):** `korekty-portal-tresc.jsonl` —
**44 319 dostaje treść** z Portalu Orzeczeń, 117 bez treści u źródła.

## 3. Materiał pozyskany, do włączenia do wykazu

| Źródło | Na dysku | Uwaga |
|---|---|---|
| Portal Orzeczeń (SA, SO, SR) | 468 062 pozycji, 447 613 z treścią | treść dopięta plikiem korekt |
| SN 2024–2026 | 49 256, komplet | |
| **KIO 2019–2026** | **25 618 (wykaz scalony przebudowany)**; 25 604 PDF | dziura 2019–2026 domknięta, brak 9 z błędu pobrania |
| TK IPO | 1 612 orzeczeń (1 379 nowych sygnatur), lata 2016–2023 częściowo | serwer IPO padł ~21:50, reszta 2016–2021 do wznowienia |
| TSUE CELLAR | 19 589 plików (19 372 CELEX) | kanał wyczerpany |

## 4. Czego brakuje do pełnego kompletu

### 4.1 Nie do zdobycia drogą techniczną
- **WSA i NSA od 2021 r.** — w wykazie kilkaset rocznie zamiast dziesiątek tysięcy; CBOSA
  zamknięta dla pobierania maszynowego. Jedyna droga: wniosek do Prezesa NSA. **Największa luka.**
- **TSUE bez polskiej treści** — 23 642 CELEX; nie istnieje po polsku.
- **WSA — kadłubki** 103 448; brak źródła (CBOSA).
- **Pełne wydania 46 komentarzy** — nie ma na żadnym serwerze.

### 4.2 Do pozyskania (zgoda / rozpoznanie)
| Nr | Brak | Skala | Źródło |
|---|---|---:|---|
| P-1 | TK 2016–2021 | ~950 | IPO (serwer padł, wznowić) |
| P-2 | SN kadłubki i brak treści 1995–2023 | 21 363 + 2 448 | sn.pl |
| P-3 | SA bez treści | 1 797 | Portal |
| P-4 | Interpretacje podatkowe 2022–2026 | cały okres | Eureka KIS |
| P-5 | ETPCz | 9 576 spraw przeciw Polsce | HUDOC |
| P-6 | Monitor Polski ≥ 2002 bez tekstu | 28 092 | ELI `/text/O` |
| P-7 | Dz.U. i M.P. sprzed 2002 — skan | 36 129 + 37 914 | OCR na vGPU |
| P-8 | Akty prawa miejscowego | brak źródła | dzienniki wojewódzkie |
| P-9 | Prawo UE (dyrektywy, rozporządzenia) | brak | EUR-Lex/CELLAR |
| P-10 | Komentarze: KSH, KRO, KP i ustawy szczególne | brak kanału | zakup / licencja |

### 4.3 Naprawy jakości (dane są, ale niepoprawne)
| Nr | Wada | Skala | Stan |
|---|---|---:|---|
| Q-1 | **Włączyć 4 pliki korekt do wykazów** | Portal 44 319, akty-O 13 946, daty 286 233, KIO 25 618 | korekty gotowe, wczytanie do wykazu zostaje |
| Q-2 | Sygnatura w metryce ≠ nagłówek | SO 16 530, SA 15 859, powszechny 9 353, WSA 4 471 | reguła W6c gotowa |
| Q-3 | Sąd bez dopasowania do rejestru | ~177 tys. | do naprawy |
| Q-4 | Organ „powszechny”/„inny” bez szczebla | 245 468 | rozbiór gotowy |
| Q-5 | Rekordy w pliku złego rocznika | 93 836 | do przeniesienia |
| Q-6 | Duplikaty oznaczone pozostałe | 86 076 (19 664 pewne do usunięcia, 66 412 do sprawdzenia treścią) | raport + lista kandydatów gotowe |
| Q-7 | Przepięcie zbiorów zależnych wg mapy deduplikacji | tezy, powiązania, gałęzie | mapa gotowa |
| Q-8 | Przepisy z tekstu aktualnego | 982 284 | do przebudowy |
| Q-9 | Parser nowelizacji | 1 764 aktów | do budowy |
| Q-10 | Graf cytowań: cytowania bez celu | 676 390 z 6,4 mln | częściowa naprawa |
| Q-11 | Kod tez się nie kompiluje | commit b970389 | do naprawy |

## 5. Bilans kompletności

| Obszar | Kompletność |
|---|---|
| Akty normatywne Dz.U. obowiązujące — tekst aktualny | 80 %; z korektami O ~85 %, z parserem nowelizacji ~95 % |
| SN | ~100 % kanału |
| SA / SO / SR | ~95 % po włączeniu Portalu |
| NSA / WSA do 2020 | wysoka |
| **NSA / WSA od 2021** | **~0 %, brak drogi** |
| TK | ~90 % po dokończeniu |
| KIO | ~99,9 % (25 618 / 25 627) |
| TSUE po polsku | ~100 % istniejącego |
| Prawo miejscowe, UE, ETPCz | 0 % |

Danaco Core CRS v1.1.0 / © Danaco Holding Group

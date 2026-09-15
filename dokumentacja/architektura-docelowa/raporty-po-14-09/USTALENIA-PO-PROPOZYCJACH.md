---
name: USTALENIA-PO-PROPOZYCJACH
description: Ustalenia z weryfikacji i napraw, które zapadły 14.09.2026 w trakcie lub po powstaniu propozycji architektury A i B
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: wejście dla Weryfikatora / Architekta Głównego
---

# Ustalenia po propozycjach A i B

Zespoły A i B nie znały poniższych wyników. Weryfikator uwzględnia je przy ocenie obu propozycji
na równych prawach.

## 1. Graf cytowań orzeczeń — werdykt: NADAJE SIĘ PO NAPRAWIE

- 6 400 764 krawędzi; `zrodlo_id`/`cel_id` to `orzeczenia.id` z lex.db, **nie `danaco_id`** —
  łączenie po samym numerze daje błędne pary; mapowanie id→danaco_id jest w plikach treści.
- Cel nierozwiązany: 1 472 236 (23 %), z tego 1 056 977 z sygnaturą obecną w zbiorze.
- 31 % rozwiązanych celów to sygnatura przypisana do ≥ 2 rekordów; 10,7 % celów to duplikaty.
- Precyzja (próba 300): cel właściwy ok. 98 %; ok. 8 % krawędzi to historia sprawy, nie powołanie
  precedensu; brak kontekstu cytowania w danych.
- Kompletność (próba 80 orzeczeń): ok. 75–78 % powołań precedensów; Portal pokryty w 11–19 %;
  rekordy o id > 3 173 080 (SN, TK 2026) bez krawędzi.
- Ranking po surowej liczbie cytowań zdominowany przez postanowienia procesowe (GZ 71/04, FZ 478/04).
- `orzeczenia_ranga` = stały szczebel organu; `lex_autorytet.db` w całości wtórna wobec grafu.
- Naprawa: tożsamość i przepięcie duplikatów → ponowne rozwiązanie celów → rozstrzyganie sądem
  i datą → kontekst ±300 zn. i podział precedens/historia → tłumienie cytowań szablonowych →
  wydobycie z nowego materiału. Szacunek: 2–4 dni pracy, zbiór wzorcowy ~500 cytowań.
- Wyniki: `scratchpad/weryfikacja-graf-cytowan/` sesji z 14.09 (pliki `probka_*.json`, `analiza1.log`).

## 2. Produkt „orzecznictwo wyższe” — werdykt: ZASTRZEŻENIA

Treść i metryka wierne źródłu w 100 % próby 438; wady w grupach brzegowych:
W1 334 rekordy zgubione; W2 ok. 3 307 NSA sprzed 2004 jako WSA, 1 173 sygnatury w obu organach;
W3 ok. 180 spraw sądów powszechnych jako TK/KIO/TSUE/SN; W4 44 „interpretacje” to wyroki;
W5 pisma urzędowe w złych plikach; W6 1 459 rekordów WSA z sygnaturą NSA, fałszywe znaczniki
kodowania TSUE (696). Poprawki: pół dnia do dnia.

## 3. Daty WSA/NSA — naprawione (plik korekt)

Mechanizm: stary parser brał pierwszą datę z treści — datę cudzego dokumentu. Korekty w
`zrodla/wyciag/naprawa/korekty-dat-WSA-NSA.jsonl` (358 212): popraw 279 185, zachowaj 76 369
(ogłoszenie po rozprawie), nierozstrzygnięte 2 658. Kontrola dosłowna 200/200, fałszywe zmiany
0,006 %. Wejdą do wykazu po deduplikacji.

## 4. Oś czasu przepisów — przyczyna ustalona, naprawa w toku

Brak jednej daty przejścia między brzmieniami i klucz spłaszczający indeks górny (`art. 22¹` =
`art. 221`; rozróżnienie jest w polu `numer_kanon`). Po poprawce: 0 nakładek, 0 pustych okresów;
962 jednostki nierozstrzygalne (brzmienie obowiązujące i odroczone obok siebie w TJ), 2 574 luki
materiału oznaczone flagą, 148 prawdopodobnie rozszczepionych historii.

## 5. Deduplikacja WSA/NSA — w toku

Duplikaty usuwane fizycznie ze zbioru roboczego (decyzja Operatora), usunięte rekordy w koszu;
kryterium: ten sam sąd i ta sama treść; kontrola precyzji ≥ 99,5 %. `danaco_id` = null dla 44 436
nowych pozycji Portalu.

## 6. Pozyskanie 14.09 wieczorem

| Źródło | Wynik |
|---|---|
| TSUE (CELLAR) | +6 637 plików; 19 372 z 43 014 CELEX ma polską treść; 23 642 potwierdzony brak PL; 1 275 to tylko streszczenia |
| TK (IPO) | +938 orzeczeń 2016–2023 (832 nowe sygnatury); zostało ~1 200–1 300 (20–35 min) |
| KIO (UZP) | +1 255 z 2026; zostało ~24 358 (ok. 6,5 h) |
| ELI postać O Dz.U. ≥ 2002 | 2004–2011 i 2020–2026 pobrane (10 746 aktów); roczniki 2004–2009 mają podmienione polskie litery (kodowanie Mac CE/MacRoman) — odwracalne tablicą; ok. 40–50 % stron to załączniki-obrazy (OCR) |
| Instytucje | agent w toku: uzupełnienie braków, urzędy i organy administracji |

## 7. Paczka startowa do Auto-Tez

310 485 orzeczeń (SN 117 906, SO 79 523, SA 65 360, KIO 20 881, SR 19 140, TK 4 756, TSUE 2 919)
wg ścisłych kryteriów; WSA/NSA ok. 1,38 mln dojdą po deduplikacji. Generowanie na vGPU (decyzja 17).

Danaco Core CRS v1.1.0 / © Danaco Holding Group

---
name: RODZAJ-AKTU-PRAWO-UE
description: Rodzaj aktu prawa UE przepisany z kodu CELEX na nazwę polską — 108 209 aktów
product: Danaco LEX
version: 1.0.0
date: 17.09.2026
mark: naprawa wykonana
---

# Rodzaj aktu prawa Unii Europejskiej

## Co było

Wszystkie **108 209** aktów prawa UE miały pole `rodzaj` puste. Wypełniony był
wyłącznie `rodzaj_kod` — kod z rejestru EUR-Lex (`REG`, `DIR`, `DEC_IMPL`,
`CONS_TEXT`). Filtr „rodzaj aktu" w kaskadzie Operatora nie widział ani jednego
aktu unijnego, a lista wyników nie odróżniała rozporządzenia od zalecenia.

## Co zrobiono

Kod przepisany na nazwę polską wprost, bez wnioskowania — kod wydawcy jest
faktem, nie hipotezą. Zapis addytywny, rejestr cofnięcia
`naprawy.rodzaj_ue_przed_20260917`.

| rodzaj | aktów |
|---|---:|
| tekst skonsolidowany | 21 445 |
| rozporządzenie | 21 149 |
| decyzja | 20 556 |
| rozporządzenie wykonawcze | 12 651 |
| decyzja — przyjęcie umowy międzynarodowej | 7 666 |
| decyzja wykonawcza | 4 980 |
| dyrektywa | 3 465 |
| traktat | 3 406 |
| rozporządzenie delegowane | 2 060 |
| pozostałe nazwane rodzaje | ok. 10 800 |
| **zapisanych** | **108 209** |

## Co zostaje

**1 030 aktów** ma kod spoza tablicy: `PROC_RULES` 115, `ANNOUNC` 103,
`PROC_INTERNAL` 102, `CONVENTION` 99, `STAT` 83 i dalszy ogon. Nazw nie zgaduję
— każdy z tych kodów trzeba obejrzeć w rejestrze EUR-Lex, zanim dostanie nazwę
polską. To jedno zdanie pracy na kod, nie bieg.

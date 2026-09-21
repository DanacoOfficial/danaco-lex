# Drzewo składu źródeł — Danaco LEX

Stan na 2026-09-21 19:55 UTC, policzony z dysku (`kontrola/drzewo_zrodel.py`). Zasada: w `zrodla_biblioteka/` wyłącznie dokumenty `.txt`; wykazy w `ewidencja/`.

| Kategoria | Plików | Objętość | Zawartość |
|---|---:|---:|---|
| `akty/` | 2 035 863 | 78,7 GB | akty prawne wedle publikatora i roku: `<publikator>_<rok>_<pozycja>.txt` |
| `interpretacje-podatkowe/` | 190 482 | 4,5 GB | interpretacje podatkowe wedle roku: `<sygnatura>_<data>_<DanacoLex>.txt` (eureka 1982–2016 bez numeru) |
| `komentarze/` | 8 049 | 0,1 GB | komentarze do przepisów wedle aktu: `art-<nr>_<autor>_<DanacoLex>.txt` |
| `linie-orzecznicze/` | 1 115 | 0,0 GB | linie orzecznicze redakcji wedle dziedziny |
| `orzeczenia/` | 2 600 157 | 72,7 GB | orzeczenia wedle instancji i roku: `<sygnatura>_<data>_<DanacoLex>.txt` z tezami i autotezami; obok resztki kanałów (paczki z rekordami spoza bazy) |
| `pismiennictwo/` | 45 732 | 3,5 GB | pozostałe piśmiennictwo: zbiory otwarte, Legalis, surowiec autotez GPU (poza bazą), tezy urzędowe Portalu MS |
| `wzory-pism/` | 95 | 0,0 GB | wzory pism wedle zbioru: `<nr>_<tytuł>.txt` |

## `akty/`

Rozszerzenia: .txt 2 035 863

- `dzienniki-urzedowe-wojewodztw/` — 1 723 281
- `dziennik-urzedowy-unii-europejskiej/` — 108 309
- `dziennik-ustaw/` — 97 794
- `monitor-polski/` — 66 644
- `dzienniki-urzedowe-ministrow/` — 19 445
- `samorzady-zawodowe/` — 11 420
- `dzienniki-urzedowe-urzedow-centralnych/` — 8 970

## `interpretacje-podatkowe/`

Rozszerzenia: .txt 190 482

- `2012/` — 26 765
- `2009/` — 25 016
- `2008/` — 24 089
- `2010/` — 22 542
- `2026/` — 21 175
- `2011/` — 19 152
- `2025/` — 15 782
- `2013/` — 9 274
- `2024/` — 9 220
- `2022/` — 7 366
- `2023/` — 5 530
- `2007/` — 4 024
- `rok-nieustalony/` — 203
- `2014/` — 135
- `2015/` — 102
- `2016/` — 86
- `2004/` — 8
- `2003/` — 5
- `2006/` — 4
- `2002/` — 1
- `1999/` — 1
- `2005/` — 1
- `1998/` — 1

## `komentarze/`

Rozszerzenia: .txt 8 049

- `kodeks-cywilny/` — 2 259
- `kodeks-postepowania-cywilnego/` — 1 416
- `kodeks-karny/` — 913
- `ordynacja-podatkowa/` — 702
- `kodeks-karny-wykonawczy/` — 690
- `ustawa-o-systemie-ubezpieczen-spolecznych/` — 423
- `kodeks-postepowania-karnego/` — 414
- `prawo-o-prokuraturze/` — 390
- `warunki-techniczne-budynkow/` — 342
- `kodeks-postepowania-administracyjnego/` — 226
- `ustawa-o-podatkach-i-oplatach-lokalnych/` — 74
- `ustawa-o-ochronie-sygnalistow/` — 65
- `ustawa-o-rachunkowosci/` — 51
- `ustawa-o-skardze-na-przewleklosc-postepowania/` — 43
- `przepisy-wprowadzajace-kodeks-karny-skarbowy/` — 11
- `ustawa-o-kosztach-sadowych-w-sprawach-cywilnych/` — 7
- `ustawa-o-doreczeniach-elektronicznych/` — 6
- `prawo-autorskie/` — 3
- `kodeks-karny-skarbowy/` — 3
- `ustawa-o-ksiegach-wieczystych-i-hipotece/` — 3
- `kodeks-spolek-handlowych/` — 3
- `ustawa-o-ochronie-danych-osobowych/` — 3
- `ustawa-o-przeciwdzialaniu-nadmiernym-opoznieniom-w-transakcjach-handlowych/` — 1
- `przepisy-wprowadzajace-kodeks-karny/` — 1

## `linie-orzecznicze/`

Rozszerzenia: .txt 1 115

- `administracyjne/` — 539
- `cywilne/` — 327
- `bez-dziedziny/` — 117
- `karne/` — 74
- `zamowienia-publiczne/` — 31
- `pracy-i-ubezpieczen/` — 27

## `orzeczenia/`

Rozszerzenia: .txt 2 599 354, .jsonl 658, .zst 145

- `wojewodzkie-sady-administracyjne/` — 1 453 693
- `naczelny-sad-administracyjny/` — 307 111
- `sady-okregowe/` — 262 297
- `sad-najwyzszy/` — 236 767
- `sady-rejonowe/` — 135 187
- `sady-apelacyjne/` — 94 807
- `krajowa-izba-odwolawcza/` — 48 018
- `sady-powszechne-szczebel-nieustalony/` — 21 818
- `trybunal-sprawiedliwosci-ue/` — 17 772
- `trybunal-konstytucyjny/` — 12 000
- `europejski-trybunal-praw-czlowieka/` — 6 259
- `inne-organy/` — 3 625
- `standardyprawa/` — 343
- `portal-ms-tresc/` — 208
- `korpus/` — 145
- `portal-ms-brakujace/` — 57
- `sn/` — 33
- `sn-p2-uzupelnienia/` — 17

## `pismiennictwo/`

Rozszerzenia: .txt 45 730, .zst 1, .jsonl 1

- `otwarte/` — 32 405
- `tezy/` — 10 913
- `komentarze-zrodlowe/` — 2 397
- `biuletyny-sn/` — 17

## `wzory-pism/`

Rozszerzenia: .txt 95

- `wzory-pism-procesowych-w-sprawach-karnych/` — 95

## Kontrola zasady składu

Plików innych niż `.txt` poza kwarantanną: **805**.
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2021.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2017.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2018.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2020.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2022.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2023.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2016.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2019.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SR/2025.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2024.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2021.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2018.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2020.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2026.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2022.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2023.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2016.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2019.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SO/2025.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SA/2024.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SA/2021.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SA/2017.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SA/2020.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SA/2022.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SA/2014.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/nowe/SA/2023.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2024.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2021.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2017.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2018.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2020.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2026.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2022.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2023.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2016.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2019.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SR/2025.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2024.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2021.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2017.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2018.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2020.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2026.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2022.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2023.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2016.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2019.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SO/2025.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SA/2024.jsonl`
- `zrodla_biblioteka/orzeczenia/portal-ms-brakujace/do-podniesienia/SA/2021.jsonl`

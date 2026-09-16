---
name: STAN-WEKTORY-AUTOTEZ
description: Wektory autotez dla kolekcji lex_tezy_v3 — co gotowe, czego brakuje, czym wznowić
product: Danaco LEX
version: 1.0.0
date: 16.09.2026
mark: przebudowa LEX
---

# Wektory autotez — stan wstrzymania

Odpis roboczy leży przy danych: `zrodla/wyciag/wektory/STAN-WEKTORY-AUTOTEZ.md`
(katalog `zrodla/` nie wchodzi do repozytorium). Rozstrzyga ten plik.

**Pozycja wstrzymana decyzją Operatora 16.09.2026.** Powód: zbiór źródeł jeszcze
rośnie (prawo miejscowe, prawo UE, dzienniki resortowe), więc wektory policzone teraz
i tak trzeba by uzupełniać, a liczenie na procesorze zabiera rdzenie pobieraniu.
Wznowić po zamknięciu bazy źródeł.

## Dziura

`pismiennictwo.autoteza` ma 67 532 wiersze. Kolekcja `lex_tezy_v3` w Qdrancie ma
147 003 punkty i **ani jednego punktu autotezy** — powstała 15.09 z samych tez,
zanim autotezy weszły do bazy. Wyszukiwanie znaczeniowe ich nie widzi.

## Co jest gotowe

| pozycja | stan |
|---|---|
| `etykiety-autotezy3-v2.jsonl` | **gotowe, 66 304 etykiety**, 51,5 MB |
| rozbiór normy w etykiecie | 64 646 z rozbioru, 1 655 z zapisu surowego, 3 bez normy |
| `wektory-autotezy3-v2.f32` | **0 wektorów** — bieg zatrzymany przed pierwszą partią |
| dosypka do Qdranta | nie wykonana |

Z 67 532 autotez do etykiet weszło 66 304; 1 228 odpadło: bez numeru w `wspolne.indeks`,
wstrzymane (`do_ponownej_ekstrakcji`), o statusie innym niż `gotowa` albo bez treści.

## Czym wznowić

Etykiet nie trzeba budować od nowa, chyba że autotez przybyło — wtedy krok 1.

    # 1 (tylko gdy przybyło autotez) — ok. 9 s
    python-lex baza/wektory/buduj_etykiety_autotez.py

    # 2 — wektory ONNX, BGE-M3, okno 128; bieg jest wznawialny (liczy z rozmiaru pliku)
    /danaco/programy/srodowiska/wiedza/bin/python3 \
        baza/wektory/licz_wektory_onnx.py autotezy3 8 128

    # 3 — dosypka do istniejącej kolekcji; identyfikator punktu = autoteza.nr
    /danaco/programy/srodowiska/wiedza/bin/python3 \
        baza/wektory/zasil_autotezy_v3.py --wykonaj

    # cofnięcie dosypki
    /danaco/programy/srodowiska/wiedza/bin/python3 \
        baza/wektory/zasil_autotezy_v3.py --usun-dosypke

## Czego pilnować przy wznowieniu

* **Kolekcji nie zakłada się na nowo.** Dosypka wysyła wyłącznie punkty
  o identyfikatorach `autoteza.nr` z `wspolne.indeks`, rozłącznych z numerami tez,
  więc 147 003 istniejące punkty zostają nietknięte.
* **Obciążenie procesora.** Przy load average powyżej 100 na 24 rdzeniach bieg dostaje
  ok. 2 rdzeni z 6 żądanych i nie kończy nawet pierwszej partii 2 048 etykiet.
  Liczyć przy wolnej maszynie albo na VPS-ie. Uwaga: **VPS-y mają Pythona 3.14
  i nie mają `pip`; kół `onnxruntime` dla 3.14 nie ma** — postawienie tam środowiska
  to osobne zadanie, nie wykonuje się go po drodze.
* **Etykieta ma ten sam kształt co etykieta tezy v3** (`buduj_etykiety_tez_v3.py`),
  więc punkty autotez leżą w tej samej przestrzeni co punkty tez. Zmiana kształtu
  etykiety wymaga przeliczenia obu zbiorów, nie jednego.

## Poprawki wykonane przy okazji tej pozycji (zostają)

* `pismiennictwo.norma_tezy_jednostka` nie miała indeksu na kluczu obcym
  `norma_tezy_id`. Budowanie etykiet szło 42 s na 2 000 wierszy. Po
  `CREATE INDEX CONCURRENTLY norma_tezy_jednostka_norma_idx (norma_tezy_id, czlon, id)`
  całe 66 304 etykiety liczą się **8,8 s**. Ten sam indeks przyspiesza
  `buduj_etykiety_tez_v3.py`.
* `baza/wektory/buduj_etykiety_tez_v3.py`, `licz_wektory_onnx.py` i `zasil_qdrant.py`
  wskazywały korzeń repozytorium jako `parents[1]`, czyli `baza/` — po przeniesieniu
  kodu do repozytorium żadna ścieżka do `zrodla/wyciag/wektory` nie istniała.
  Poprawione na `parents[2]`.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

---
name: ZRODLA-AKTY-KANALY-HURTOWE
description: Zbadane kanały hurtowego pozyskania polskich aktów prawnych — pomiary, licencje, odrzucenia
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: ustalenia z badania
---

# Hurtowe pozyskanie aktów prawnych — kanały zbadane

Badanie wykonane 14.09.2026. Każda pozycja oznaczona jako sprawdzona została pobrana
albo odpytana naprawdę; pozycje niesprawdzone są oznaczone wprost.

## Rozstrzygnięcie

Dwa zrzuty naraz, pobierane w około **25 sekund**:

1. **`nalegalu` (GitHub Releases)** — 20 278 aktów w czystym Markdownie, licencja
   **CC0-1.0**, 227 MB w archiwum, 962 MB po rozpakowaniu, 81 015 plików. Baza tekstowa.
2. **`endomorphosis/ipfs_poland_laws` (Hugging Face)** — 39 298 aktów i 533 538
   artykułów w plikach Parquet, 283 MB. Warstwa metryki i wykaz pokrycia.

Razem dają **39 408 różnych adresów ISAP**. Wymóg „komplet w godzinę" jest spełniony
z zapasem trzech rzędów wielkości.

## Kanały zbadane

| Źródło | Postać | Aktów | Rozmiar | Licencja | Historia wersji | Sprawdzone |
|---|---|---:|---|---|---|---|
| `nalegalu` | ZIP z Markdownem | 20 278 | 227 MB | CC0-1.0 | **nie** | tak, suma zgodna |
| `ipfs_poland_laws` | Parquet | 39 298 | 283 MB | art. 4 pr. aut. | **nie** | tak |
| EUR-Lex / CELLAR | SPARQL + REST | 556 720 ekspresji polskich | — | dec. 2011/833/UE | częściowo | tak |
| `eli.gov.pl` | API po akcie | — | — | — | **tak** | tak |
| MARCELL-PL | jsonl.xz | korpus | 38 MB | **CC-BY-NC-SA** | nie | tak |
| dane.gov.pl | portal | **0** | — | — | — | tak |
| data.europa.eu | portal | **0** | — | — | — | tak |
| Zenodo | repozytorium | **0** | — | — | — | tak |
| N-Lex | portal | — | — | — | — | **nie działa (404)** |
| CLARIN-PL DSpace | repozytorium | — | — | — | — | **niedostępne** |
| ELRC-SHARE | repozytorium | — | — | — | — | **serwis wyłączony** |

## Ostrzeżenie, które wchodzi do planu

**Historii wersji nie ma w żadnym kanale hurtowym.** `nalegalu` niesie stan na dzień
wydania, a wszystkie 39 298 wierszy Parquet mają `law_status=current` bez wyjątku.
Kolejne wydania `nalegalu` dają historię migawek repozytorium, nie historię brzmień aktu.

Wymóg pełnego wersjonowania da się spełnić **wyłącznie przez punkty końcowe ELI, po
akcie** — i tylko tę część zadania liczy się w żądaniach, nie cały komplet.

## Jakość tekstu — pomiar, który rozstrzyga o wyborze

Zrzut Parquet ma pełniejsze pokrycie, ale **42,6 % jego aktów (16 725) pochodzi z PDF**,
a dla roczników przedelektronicznych to odczyt warstwy OCR ze skanu. Zmierzony udział
tekstów, w których ponad 3 % wyrazów zawiera znaki spoza alfabetu:

| Dekada | Aktów z PDF | Śmieciowych |
|---|---:|---:|
| 1960 | 1 216 | 81,7 % |
| 1970 | 1 065 | 79,9 % |
| 1980 | 416 | 85,1 % |
| **2000** | **4 509** | **98,9 %** |
| 2010 | 1 066 | 4,5 % |
| 2020 | 2 989 | 11,7 % |

Przykład uszkodzenia — dwie kolumny skanu przeplecione, litery pogubione:

```
o zniesieniu obszaru dwor skiego Pawłowo w powie-
    denta Rze czypospolitej z dnia 19 styc znia 1928 r.
```

Te same śmieci wchodzą do wykazu artykułów jako ich tytuły. Dlatego Parquet wchodzi jako
**warstwa metryki i wykaz pokrycia, nie jako źródło treści**.

`nalegalu` postępuje odwrotnie i to jest jego zaleta: ma jawną bramkę jakości i
**świadomie odrzuca 6 118 aktów**, w tym 6 094 jako „tylko skan", zamiast wpuszczać
tekst z OCR. Wykaz odrzuceń jest w paczce.

## Odrzucone i dlaczego

| Źródło | Powód |
|---|---|
| MARCELL-PL | licencja **NonCommercial** — wyklucza repozytorium komercyjne |
| `Multi_Legal_Pile_Commercial` | repozytorium puste, same skrypty |
| ELRC-SHARE | serwis wyłączony |
| CLARIN-PL | repozytorium w przebudowie, wyszukiwarka zwraca 404 |
| N-Lex | 404; był routerem zapytań, nigdy nie oddawał danych hurtowo |
| dane.gov.pl | 18 119 zbiorów, **żadnego z aktami Dziennika Ustaw** |
| dziennikustaw.gov.pl | `robots.txt` zabrania wszystkim poza Googlebotem |
| LEX, Legalis, prawo.pl, Lexlege, Arslege, infor.pl | brak kanału maszynowego; treść pod regulaminem i prawem autorskim wydawcy |

## Luka do domknięcia

**19 130 adresów ISAP jest w Parquet, a nie ma ich w `nalegalu`** — to niemal wyłącznie
akty przedelektroniczne, dostępne tylko jako skan. Ich tekstu nie da żaden zrzut.
Drogi: pobranie po akcie z ELI albo własne rozpoznanie treści ze skanu.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

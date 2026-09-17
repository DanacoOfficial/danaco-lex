---
name: JEDNOSTKI-PRAWA-UE
description: Rozbiór aktów prawa Unii Europejskiej na artykuły — pierwszy podział redakcyjny tej gałęzi
product: Danaco LEX
version: 1.0.0
date: 17.09.2026
mark: bieg wykonany
---

# Rozbiór prawa UE na artykuły

## Co było

108 209 aktów prawa UE z pełną treścią i **zerem jednostek redakcyjnych**.
Kaskada Operatora zaczyna się od filtru „numer artykułu" — dla prawa unijnego
nie działała w ogóle, bo nie było czego filtrować. Gałąź miała tylko akty.

## Reguła

Granica bierze się wyłącznie z wiersza, który drukuje wydawca:

```
PRZYJMUJE NINIEJSZE ROZPORZĄDZENIE:

Artykuł 1

W celu umożliwienia wspólnej organizacji rynków rolnych …
```

Bramki — akt przyjęty tylko, gdy **wszystkie** spełnione:

- co najmniej dwa znaczniki (jeden artykuł to nie podział);
- pierwszy znacznik ma numer 1 (inaczej plik zaczyna się w połowie aktu);
- numeracja rosnąca bez dziur po części całkowitej (1, 2, 2a, 3 …);
- każdy artykuł ma litery w treści;
- artykuł nie dłuższy niż próg.

## Zmierzone na próbce 3 000 aktów

| | aktów |
|---|---:|
| pociętych | **1 988 (66 %)** |
| jednostek | 34 857 |
| odrzut: luka albo powrót w numeracji | 558 |
| odrzut: mniej niż dwa znaczniki | 418 |
| odrzut: pierwszy artykuł nie ma numeru 1 | 22 |
| odrzut: artykuł dłuższy niż próg | 15 |

Sprawdzone w treści na trzech aktach: granice trafiają dokładnie w wiersz
`Artykuł N`, preambuła zostaje poza jednostkami, znaczniki zmian (`►M3`)
zostają w treści artykułu, do którego należą.

## Zapis

Nowa tabela `prawo_ue_budowa.jednostka_ue` (akt_id, poziom, oznaczenie, ścieżka
`art. N`, treść, kolejność, bieg), klucz jednoznaczności `(akt_id, sciezka)`.
Zapis addytywny, cofnięcie: `DELETE … WHERE bieg = 'jednostki-ue-2026-09-17'`.

Bez klucza obcego do `akt_ue` — jego założenie wymaga zamka na tabeli aktów,
a ta stała wtedy pod budową indeksu `CONCURRENTLY`. Spójność pilnuje bieg,
który jako jedyny wstawia wiersze.

## Bieg na całości — wykonany 17 września

| | |
|---|---:|
| aktów zbadanych | 107 209 |
| **aktów pociętych** | **78 709 (73 %)** |
| **artykułów** | **568 072** |
| odrzut: mniej niż dwa znaczniki | 21 440 |
| odrzut: luka albo powrót w numeracji | 6 684 |
| odrzut: pierwszy artykuł nie ma numeru 1 | 210 |
| odrzut: artykuł dłuższy niż próg | 157 |
| odrzut: artykuł bez treści | 9 |

**Jednostek w bazie: 583 394, ponumerowanych: 583 394 — bez reszty.**
Adresy trwałe przestawione na postać `/prawo-ue/<celex>/art-12`.

Numery DanacoLex nadaje `baza/indeksy/numery_jednostek_ue.py` z tej samej
sekwencji co reszta składu; rodzaj `jednostka_ue` dopisany do ograniczenia
`wspolne.indeks_rodzaj_check`. Adres trwały idzie konwencją aktów centralnych
(`/prawo-ue/<celex>/art-12`), nie miejscową (`§ 4` ze spacją).

## Co zostaje do zrobienia

1. **Indeks pełnotekstowy** nad `jednostka_ue.tekst` — zakłada go pętla
   `baza/robocze/indeksy-pelnotekstowe-galezi.sh` po zakończeniu biegu
   wektorowego (CONCURRENTLY czeka na starsze migawki).
2. Akty odrzucone przez bramkę numeracji — sprawdzić, ile z nich to teksty
   skonsolidowane, w których numeracja wraca przez kolejne wersje.

## Pułapka zapamiętana: `ANALYZE` po wsadzie

Nadawanie numerów stanęło po 296 880 wierszach — jedna partia liczyła ponad
dwadzieścia minut zamiast minuty. Przyczyna nie była w obciążeniu maszyny, tylko
w statystykach: świeżo wsadzona tabela `jednostka_ue` nie była jeszcze
zanalizowana, więc planista szacował wynik złączenia na **3 wiersze** i wybierał
`Materialize` całej strony rejestru, przeglądaną dla każdego wiersza z osobna.

Po `ANALYZE prawo_ue_budowa.jednostka_ue; ANALYZE wspolne.indeks;` plan zmienia
się na `Index Only Scan` po kluczu rejestru dla każdego wiersza — czyli to, co
powinno być od początku.

**Reguła:** po każdym wsadzie do nowej tabeli `ANALYZE` przed pierwszym biegiem,
który tę tabelę łączy z rejestrem. Autovacuum zrobi to sam, ale dopiero po progu
i zwykle za późno.

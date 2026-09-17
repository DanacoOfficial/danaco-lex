# Dowód z jednego zeszytu: co naprawdę leży pod adresem pozycji

Czytanie pliku po pliku, bez narzędzi. Plik:
`zrodla/00-tekst-jednolity/DzUrzWoj/podlaskie/2010/DzUrzWoj-podlaskie_2010_21-00400.txt`,
**646 806 bajtów**, adres mówi: pozycja **400** zeszytu Nr 21 z 2010 r.

## Co jest w środku

Pierwsza strona to **spis treści całego zeszytu**, od pozycji 394 do 413:

| pozycja | akt | strona |
|---|---|---:|
| 394 | Rady Miasta Grajewo nr XXXVII/218/09 — zmiany w budżecie | 1752 |
| 395 | Rady Miasta Zambrów nr 159/XXXV/09 | 1762 |
| 396 | Rady Miejskiej w Choroszczy nr XXIV/185/09 | 1767 |
| 397 | Rady Miasta Siemiatycze nr XXXIV/155/09 | 1775 |
| 398 | Rady Miejskiej w Kleszczelach nr XXIII/189/09 | 1782 |
| 399 | Rady Miejskiej w Kleszczelach nr XXIII/190/09 | 1792 |
| **400** | **Rady Miejskiej w Surażu nr XXXV/189/09** | **1793** |
| 401 | Rady Miejskiej w Wasilkowie nr XXXVI/198/09 | 1797 |
| 402 | Rady Miejskiej w Mońkach nr XXXVI/193/09 | 1804 |
| 403 | Rady Miejskiej w Rajgrodzie nr XXXII/206/10 | 1816 |
| 404–409 | uchwały rad gmin (Grodzisk, Hajnówka, Boćki, Czyże, Miastkowo, Trzcianne) | 1817–1850 |
| 410–413 | zarządzenia wójtów i burmistrza (Kuźnica, Siemiatycze, Białowieża, Bielsk Podlaski) | 1863–1871 |

Po spisie treści zaczyna się **pozycja 394**, nie 400 — sprawdzone w treści:
zaraz za spisem stoi samodzielny numer `394`, a pod nim

```
UCHWAŁA NR XXXVII/218/09 RADY MIASTA GRAJEWO
z dnia 22 września 2009 r.
w sprawie zmian w budżecie miasta Grajewo na 2009 r.
```

Plik pod adresem pozycji 400 niesie więc **dwadzieścia aktów naraz**, a ten
właściwy — uchwała Rady Miejskiej w Surażu — zaczyna się dopiero na stronie 1793.

## Dlaczego to jest wada, a nie drobiazg

1. Ktoś pytający o uchwałę Rady Miejskiej w Surażu dostanie 646 kilobajtów,
   w których jego uchwała jest jedną dwudziestą.
2. Wyszukiwanie po numerze artykułu nie ma czego znaleźć — paragrafy
   dwudziestu różnych aktów leżą w jednym worku.
3. Rozbiór na jednostki musi taki plik odrzucić, bo numeracja paragrafów
   zaczyna się w nim dwadzieścia razy od nowa. Stąd biorą się odrzuty
   `znacznik paragrafu został w treści jednostki` i `numeracja nieciągła`.
4. Ten sam plik leży pod adresem **kilku pozycji naraz** — w podlaskim 2010
   znalazłem grupę plików o identycznej treści (m.in. `…_21-00400.txt`
   i `…_21-00405.txt`), więc jeden zeszyt podszywa się pod wiele aktów.

## Co z tego wynika dla rozcięcia

Spis treści daje **stronę początkową każdej pozycji** (1752, 1762, 1767, 1775,
1782, 1792, 1793, 1797, 1804, 1816, 1817, 1824, 1832, 1840, 1845, 1850, 1863,
1864, 1867, 1871). Żywa pagina w treści powtarza numer strony i numer pozycji
(`Województwa Podlaskiego Nr 21 – 1752 – Poz. 394`). Te dwa elementy razem
wystarczą, żeby postawić granicę bez zgadywania:

- początek pozycji N = pierwsza strona o numerze równym stronie ze spisu treści,
- koniec pozycji N = strona poprzedzająca początek pozycji N+1.

Sprawdzian całości jest wtedy arytmetyczny: suma długości części ma się równać
długości zeszytu, a każda część musi zaczynać się nagłówkiem swojej pozycji.

To jest metoda dla ogona 20 105 aktów centralnych i dla zeszytów wojewódzkich
sprzed 2012 r., których dotychczasowy bieg rozcinania nie objął, bo szukał
wyłącznie samodzielnego nagłówka pozycji w treści.

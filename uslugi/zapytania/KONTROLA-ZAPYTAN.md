# Kontrola warstwy zapytań (rozdz. 13)

Pomiar z 15.09.2026 02:43. Skład danych: **pliki**. Mierzone przez usługę http://127.0.0.1:8713. Progu nie deklarujemy — zapisujemy wynik.

## Rozbiór zapytania (13.1)

| Zapytanie | Rozpoznano | Oczekiwano | Zgodne |
|---|---|---|---|
| `art. 415 kc` | przepis | przepis | tak |
| `[DanacoLex nr 0000922791]` | numer | numer | tak |
| `III CZP 34/20` | sygnatura | sygnatura | tak |
| `ELI DU/1964/93` | eli | eli | tak |
| `DU/1964/93 art. 415` | przepis | przepis | tak |
| `ustawa o ochronie danych osobowych` | akt | akt | tak |
| `przedawnienie roszczeń majątkowych` | opisowe | opisowe | tak |

**Rozbiór: 7/7**

## Trafienie adresowane — tor dosłowny zwiera obwód

| Zapytanie | Pozycja 1 | Tor | Czas | Trafione |
|---|---|---|---|---|
| `art. 415 kc` | Art. 415 · Kodeks cywilny · Odpowiedzialność ex delicto - zasada winy | dosłowny | 0.2 ms | tak |
| `art. 233 kpc` | Art. 233 · Kodeks postępowania cywilnego · Zasada swobodnej oceny dowo | dosłowny | 0.0 ms | tak |
| `art. 7 kpk` | Art. 7 · Kodeks postępowania karnego · Zasada swobodnej oceny dowodów | dosłowny | 0.0 ms | tak |
| `art. 178a kk` | Art. 178a · Kodeks karny · Prowadzenie pojazdu w stanie nietrzeźwości  | dosłowny | 0.0 ms | tak |

## Trafienie opisowe — RRF po torze pełnotekstowym i wektorowym

| Zapytanie | Pozycja 1 | Tory | Czas | Akt zgodny |
|---|---|---|---|---|
| `odpowiedzialność za szkodę wyrządzoną z winy własnej` | art. 415 · Kodeks cywilny · Kto z winy swej wyrządził drugiemu szkodę, | pełnotekstowy+wektorowy | 200.5 ms | tak |
| `swobodna ocena dowodów przez sąd` | Art. 233 · Kodeks postępowania cywilnego · Zasada swobodnej oceny dowo | pełnotekstowy+wektorowy | 225.7 ms | tak |
| `jazda samochodem po pijanemu` | Art. 87 · Kodeks wykroczeń · Prowadzenie pojazdu w stanie po użyciu al | wektorowy | 169.4 ms | nie |
| `rozwiązanie umowy o pracę bez wypowiedzenia` | Art. 55 · Kodeks pracy · Rozwiązanie bez wypowiedzenia umowy o pracę p | pełnotekstowy+wektorowy | 145.9 ms | tak |
| `zachowek dla pominiętego w testamencie` | Art. 994 · Kodeks cywilny · Pominięcie przy zachowku drobnych darowizn | pełnotekstowy+wektorowy | 368.6 ms | tak |
| `przedawnienie roszczeń majątkowych` | Art. 117 · Kodeks cywilny · Przedawnienie roszczeń majątkowych | pełnotekstowy+wektorowy | 139.7 ms | tak |

**Adresowane: 4/4 · Opisowe: 5/6**

## Złożenie RAG (13.2)

| Zapytanie | Orzeczeń razem | Linii | Komentarzy | Czas złożenia |
|---|---:|---:|---:|---:|
| `art. 415 kc` | 564 | 0 | 2 | 4.3 ms |
| `art. 233 kpc` | 14909 | 0 | 0 | 43.2 ms |
| `art. 7 kpk` | 5589 | 0 | 1 | 18.5 ms |
| `art. 178a kk` | 1754 | 0 | 2 | 7.8 ms |

## Budżet czasu (13.1, 13.3)

| Rodzaj | Budżet planu | Mediana pomiaru | Dotrzymany |
|---|---|---|---|
| adresowane, bez złożenia | 10 ms | 0.0 ms | tak |
| opisowe, bez złożenia | 90–120 ms | 184.9 ms | NIE |
| złożenie RAG na jednostkę | rząd 20 ms | 13.2 ms | tak |

## Stan torów

- tor dosłowny: gotowy
- tor pełnotekstowy: częściowy — etykiety przepisów, bez brzmień (PostgreSQL nie stoi)
- tor wektorowy: gotowy
- skład danych: pliki


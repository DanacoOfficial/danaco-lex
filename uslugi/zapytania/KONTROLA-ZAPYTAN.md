# Kontrola warstwy zapytań (rozdz. 13)

Pomiar z 15.09.2026 05:11. Skład danych: **postgresql**. Mierzone przez usługę http://127.0.0.1:8713. Progu nie deklarujemy — zapisujemy wynik.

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
| `art. 415 kc` | Art. 415 · Kodeks cywilny · Kto z winy swej wyrządził drugiemu szkodę, | dosłowny | 0.7 ms | tak |
| `art. 233 kpc` | Art. 233 · Kodeks postępowania cywilnego | dosłowny | 0.6 ms | tak |
| `art. 7 kpk` | Art. 7 · Kodeks postępowania karnego | dosłowny | 0.5 ms | tak |
| `art. 178a kk` | Art. 178a · Kodeks karny | dosłowny | 0.5 ms | tak |

## Trafienie opisowe — RRF po torze pełnotekstowym i wektorowym

| Zapytanie | Pozycja 1 | Tory | Czas | Akt zgodny |
|---|---|---|---|---|
| `odpowiedzialność za szkodę wyrządzoną z winy własnej` | Art. 122 · Kodeks pracy · Odpowiedzialność pracownika za szkodę wyrząd | pełnotekstowy+wektorowy | 494.2 ms | nie |
| `swobodna ocena dowodów przez sąd` | Art. 233 · Kodeks postępowania cywilnego · Zasada swobodnej oceny dowo | wektorowy | 350.0 ms | tak |
| `jazda samochodem po pijanemu` | Art. 87 · Kodeks wykroczeń · Prowadzenie pojazdu w stanie po użyciu al | wektorowy | 115.2 ms | nie |
| `rozwiązanie umowy o pracę bez wypowiedzenia` | Art. 55 · Kodeks pracy · Rozwiązanie bez wypowiedzenia umowy o pracę p | pełnotekstowy+wektorowy | 368.9 ms | tak |
| `zachowek dla pominiętego w testamencie` | Art. 1009 · Kodeks cywilny · Wymóg ujęcia w testamencie przyczyny wydz | pełnotekstowy+wektorowy | 56.2 ms | tak |
| `przedawnienie roszczeń majątkowych` | Art. 117 · Kodeks cywilny · Przedawnienie roszczeń majątkowych | pełnotekstowy+wektorowy | 185.0 ms | tak |

**Adresowane: 4/4 · Opisowe: 4/6**

## Złożenie RAG (13.2)

| Zapytanie | Orzeczeń razem | Linii | Komentarzy | Czas złożenia |
|---|---:|---:|---:|---:|
| `art. 415 kc` | 2057 | 10 | 2 | 1.9 ms |
| `art. 233 kpc` | 21899 | 10 | 0 | 2.2 ms |
| `art. 7 kpk` | 1359 | 10 | 1 | 2.0 ms |
| `art. 178a kk` | 4936 | 10 | 2 | 2.5 ms |

## Budżet czasu (13.1, 13.3)

| Rodzaj | Budżet planu | Mediana pomiaru | Dotrzymany |
|---|---|---|---|
| adresowane, bez złożenia | 10 ms | 0.5 ms | tak |
| opisowe, bez złożenia | 90–120 ms | 267.5 ms | NIE |
| złożenie RAG na jednostkę | rząd 20 ms | 2.1 ms | tak |

## Stan torów

- tor dosłowny: gotowy
- tor pełnotekstowy: pełny — brzmienia, tezy i orzeczenia w PostgreSQL
- tor wektorowy: gotowy
- skład danych: postgresql


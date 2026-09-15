# Kontrola warstwy zapytań (rozdz. 13)

Pomiar z 15.09.2026 05:52. Skład danych: **postgresql**. Mierzone przez usługę http://127.0.0.1:8713. Progu nie deklarujemy — zapisujemy wynik.

Obciążenie maszyny w chwili pomiaru: **1.67 · 3.46 · 3.00** (rdzeni: 24).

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
| `art. 415 kc` | Art. 415 · Kodeks cywilny · Kto z winy swej wyrządził drugiemu szkodę, | dosłowny | 0.5 ms | tak |
| `art. 233 kpc` | Art. 233 · Kodeks postępowania cywilnego | dosłowny | 0.3 ms | tak |
| `art. 7 kpk` | Art. 7 · Kodeks postępowania karnego | dosłowny | 0.5 ms | tak |
| `art. 178a kk` | Art. 178a · Kodeks karny | dosłowny | 0.3 ms | tak |

## Rozwiązywanie skrótów aktów (13.1)

Słownik skrótów: **1974** kluczy porównawczych (964 skrótów z `akty.akt`, 137 z wykazu skróconego, 873 nazw potocznych, 19 aliasów), **3** skróty przekierowane warstwą poprawki v3.

| Zapytanie | Pozycja 1 | Tor | ELI | Oczekiwany ELI | Zgodne |
|---|---|---|---|---|---|
| `art. 415 kc` | Art. 415 · Kodeks cywilny · Kto z winy swej wyrządzi | dosłowny | DU/1964/93 | DU/1964/93 | tak |
| `art. 233 kpc` | Art. 233 · Kodeks postępowania cywilnego | dosłowny | DU/1964/296 | DU/1964/296 | tak |
| `art. 148 kk` | Art. 148 · Kodeks karny | dosłowny | DU/1997/553 | DU/1997/553 | tak |
| `art. 7 kpk` | Art. 7 · Kodeks postępowania karnego | dosłowny | DU/1997/555 | DU/1997/555 | tak |
| `art. 7 kpa` | Art. 7 · Kodeks postępowania administracyjnego | dosłowny | DU/1960/168 | DU/1960/168 | tak |
| `art. 145 ppsa` | Art. 145 · Prawo o postępowaniu przed sądami adminis | dosłowny | DU/2002/1270 | DU/2002/1270 | tak |
| `art. 201 ksh` | Art. 201 · Kodeks spółek handlowych | dosłowny | DU/2000/1037 | DU/2000/1037 | tak |
| `art. 23 kro` | Art. 23 · Kodeks rodzinny i opiekuńczy | dosłowny | DU/1964/59 | DU/1964/59 | tak |
| `art. 52 kp` | Art. 52 · Kodeks pracy | dosłowny | DU/1974/141 | DU/1974/141 | tak |
| `art. 21 OrdPod` | Art. 21 · Ordynacja podatkowa | dosłowny | DU/1997/926 | DU/1997/926 | tak |
| `art. 69 PrBank` | Art. 69 · Prawo bankowe | dosłowny | DU/1997/939 | DU/1997/939 | tak |
| `art. 4 kkw` | Art. 4 · Kodeks karny wykonawczy | dosłowny | DU/1997/557 | DU/1997/557 | tak |
| `art. 51 kw` | Art. 51 · Kodeks wykroczeń | dosłowny | DU/1971/114 | DU/1971/114 | tak |
| `art. 54 kks` | Art. 54 · Kodeks karny skarbowy | dosłowny | DU/1999/930 | DU/1999/930 | tak |
| `art. 11 PrUpad` | Art. 11 · Prawo upadłościowe | dosłowny | DU/2003/535 | DU/2003/535 | tak |
| `art. 1 PrSpółdz` | Art. 1 · Prawo spółdzielcze | dosłowny | DU/1982/210 | DU/1982/210 | tak |
| `art. 1 UoDO` | Art. 1 · ustawa o ochronie danych osobowych | dosłowny | DU/2018/1000 | DU/2018/1000 | tak |
| `art. 6 RODO` | art. 6 · ustawa o sporcie · Związki sportowe | pełnotekstowy+wektorowy | DU/2010/857 | poza korpusem | tak |

**Skróty: 18/18**

## Trafienie opisowe — RRF po torze pełnotekstowym i wektorowym

| Zapytanie | Pozycja 1 | Tory | Czas | Akt zgodny |
|---|---|---|---|---|
| `odpowiedzialność za szkodę wyrządzoną z winy własnej` | Art. 122 · Kodeks pracy · Odpowiedzialność pracownika za szkodę wyrząd | pełnotekstowy+wektorowy | 132.6 ms | nie |
| `swobodna ocena dowodów przez sąd` | Art. 233 · Kodeks postępowania cywilnego · Zasada swobodnej oceny dowo | wektorowy | 252.4 ms | tak |
| `jazda samochodem po pijanemu` | Art. 87 · Kodeks wykroczeń · Prowadzenie pojazdu w stanie po użyciu al | wektorowy | 69.6 ms | nie |
| `rozwiązanie umowy o pracę bez wypowiedzenia` | Art. 55 · Kodeks pracy · Rozwiązanie bez wypowiedzenia umowy o pracę p | pełnotekstowy+wektorowy | 464.4 ms | tak |
| `zachowek dla pominiętego w testamencie` | Art. 1009 · Kodeks cywilny · Wymóg ujęcia w testamencie przyczyny wydz | pełnotekstowy+wektorowy | 55.5 ms | tak |
| `przedawnienie roszczeń majątkowych` | Art. 117 · Kodeks cywilny · Przedawnienie roszczeń majątkowych | pełnotekstowy+wektorowy | 74.2 ms | tak |

**Adresowane: 4/4 · Opisowe: 4/6**

## Złożenie RAG (13.2)

| Zapytanie | Orzeczeń razem | Linii | Komentarzy | Czas złożenia |
|---|---:|---:|---:|---:|
| `art. 415 kc` | 2057 | 10 | 2 | 2.2 ms |
| `art. 233 kpc` | 21899 | 10 | 0 | 7.7 ms |
| `art. 7 kpk` | 1359 | 10 | 1 | 2.1 ms |
| `art. 178a kk` | 4936 | 10 | 2 | 1.9 ms |

## Oś czasu brzmień — `GET /akty/{eli}/{jednostka}/brzmienia`

| Adres | Brzmień | Porządek czasowy | Zakresy rozłączne | Bieżących |
|---|---:|---|---|---:|
| `/akty/DU/1964/93/art-415/brzmienia` | 3 | rosnący | tak | 1 |
| `/akty/DU/1997/741/art-37/brzmienia` | 16 | rosnący | tak | 1 |
| `/akty/DU/2002/1270/art-145/brzmienia` | 6 | rosnący | tak | 1 |
| `/akty/DU/2004/593/art-145/brzmienia` | 4 | rosnący | tak | 1 |

**Oś czasu: 4/4**


## Budżet czasu (13.1, 13.3)

| Rodzaj | Budżet planu | Mediana pomiaru | Dotrzymany |
|---|---|---|---|
| adresowane, bez złożenia | 10 ms | 0.4 ms | tak |
| opisowe, bez złożenia | 90–120 ms | 103.4 ms | tak |
| złożenie RAG na jednostkę | rząd 20 ms | 2.1 ms | tak |

## Stan torów

- tor dosłowny: gotowy
- tor pełnotekstowy: pełny — brzmienia, tezy i orzeczenia w PostgreSQL
- tor wektorowy: gotowy
- skład danych: postgresql


# Źródła: czy etap jest zamknięty i gdzie co leży

> **21.09.2026 — rozstrzygnięcie Operatora.** Biblioteka zostaje zamknięta z brakami:
> mazowieckiego (88 269) i interpretacji 2022–2025 (71 676) nie dociągamy, bo w godzinę
> tego nie da się pobrać. Wykazy wydawców (`poza-baza` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem), 7,7 GB) skasowane —
> były zdjęciem katalogu z dnia pobrania. Spis braków stoi na trwałe
> w `zrodla_biblioteka/README.md`.

Stan na 21.09.2026. Liczby pochodzą z pomiaru `kontrola/zamkniecie_zrodel.py`
(pełna tabela: `dokumentacja/ZAMKNIECIE-ZRODEL.md`) — nie są przepisane z pamięci ani
z wcześniejszych opracowań.

---

## 1. Odpowiedź krótka

**Etap źródeł nie jest zamknięty.** Zamknięte są cztery kategorie, pięć ma dziury,
a dwie są niesprawdzalne, bo nie mamy wykazu, wobec którego można by je sprawdzić.

| Kategoria | Stan |
|---|---|
| Dziennik Ustaw i Monitor Polski | **zamknięte** — brakuje 3 pozycji, których wydawca nie ma |
| Prawo Unii Europejskiej | **zamknięte** — 7 300 sygnatur wydawca ma tylko po innych językach |
| Komentarze (rozbiór na artykuły) | **zamknięte** — 8 049 plików = 8 049 wpisów w bazie |
| Linie orzecznicze redakcyjne | **zamknięte** — 1 115 = 1 115 |
| Wzory pism | **zamknięte** — 95 = 95 |
| Dzienniki wojewódzkie | **dziura: 88 269 pozycji mazowieckiego** + 334 pozycje w ośmiu innych województwach |
| Interpretacje podatkowe | **dziura: 71 676 pozycji z lat 2022–2025** |
| Tezy do orzeczeń | **domknięte w bibliotece 21.09** — 16 878 pism podatkowych do interpretacji, 57 012 tez dopisanych do plików orzeczeń, 452 689 tez bez orzeczenia jako własne pliki; do bazy wejdą przy jej budowie |
| Piśmiennictwo otwarte | **w bibliotece komplet** (31 828 tekstów); 19 449 czeka na wczytanie przy budowie bazy |
| Dzienniki resortowe | **dziura: 1 242 pozycje** wobec wykazów 41 publikatorów |
| Orzeczenia | **prawie zamknięte** — 492 pozycje wobec horyzontu, 1 900 w bazie bez treści |
| Akty samorządów zawodowych | **niesprawdzalne** — 11 420 plików, ale nie ma wykazu wydawcy |
| Akty nadzoru (rozstrzygnięcia i RIO) | **niesprawdzalne w całości** — 57 880 w bazie, 1 pozycja RIO nierozcięta |

---

## 2. Co dokładnie brakuje i co trzeba zrobić, żeby zamknąć

### Dzienniki wojewódzkie — mazowieckie

Wykaz wydawcy ma 215 529 pozycji, w składzie stoi 127 260. Brakuje **88 269**, i nie
są to pojedyncze pozycje, tylko całe roczniki:

| Rocznik | W wykazie | W składzie |
|---|---:|---:|
| 2009 | 7 117 | 0 |
| 2010 | 7 683 | 0 |
| 2011 | 8 622 | 0 |
| 2012 | 10 303 | 79 |
| 2013 | 13 737 | 3 227 |
| 2014 | 12 080 | 1 073 |
| 2016 | 12 002 | 1 148 |
| 2023 | 15 117 | 7 335 |

Pozostałe roczniki mazowieckiego są niemal pełne. Osiem innych województw ma razem
334 brakujące pozycje (najwięcej pomorskie 143, zachodniopomorskie 94, podlaskie 38).

**Zamknięcie wymaga pobrania od wydawcy.** Innej drogi nie ma — tego materiału nie ma
w żadnym kanale na dysku.

Uwaga do wykazów: dla dziewięciu województw wykaz jest **krótszy** niż skład (np.
kujawsko-pomorskie: wykaz 48 953, skład 100 211). Tam pomiar nie potwierdza
kompletności — potwierdza tylko, że nie brakuje nic z tego, co wykaz zna. Żeby te
województwa dały się sprawdzić, trzeba dociągnąć same wykazy.

### Interpretacje podatkowe

Wykaz wydawcy na lata 2022–2026 ma 130 749 pozycji, w bazie stoi 59 073 z tych lat.
Brakuje **71 676**: 2022 — 19 686, 2023 — 20 246, 2024 — 19 444, 2025 — 12 300.
Rocznik 2026 jest pełny (21 175). Poza wykazem w bazie stoi 114 531 interpretacji
eureki z lat 1998–2016 — te wczytano 19.09.

**Zamknięcie wymaga pobrania** treści tych 71 676 pozycji; sam wykaz mamy.

### Tezy

Źródło (`tezy-zebrane.jsonl`) ma 1 107 478 rekordów, w bazie stoi 908 464 tezy
i 67 532 autotezy. Różnica to w większości **181 348 tez, które wskazują orzeczenia,
których w składzie nie ma** — nie ma ich do czego przypiąć. Osobno leży
**17 266 plików tez urzędowych Portalu MS, w ogóle niewczytanych**, bo dotyczą
orzeczeń spoza bazy.

**Zamknięcie: albo dociągnąć brakujące orzeczenia** (pobranie), **albo uznać te tezy
za materiał bez podstawy** i tak je oznaczyć. To decyzja, nie robota.

### Piśmiennictwo otwarte

W składzie leży 31 828 pełnych tekstów z pięciu repozytoriów, w bazie jest 12 379.
Niewczytane: bibliotekanauki 18 543, doaj 577, oai-ul 329. **Zamknięcie nie wymaga
pobierania — wystarczy wczytanie** tego, co już mamy na dysku.

### Dzienniki resortowe

Wykazy 41 publikatorów mają 29 657 pozycji, skład 28 415. Brakuje **1 242** — do
rozpisania po publikatorach i pozycjach; część to prawdopodobnie pozycje, których
wydawcy nie mają (dwa serwery były nieosiągalne 19.09).

### Orzeczenia

Horyzont kompletności (co miało wejść, wedle źródeł i dat granicznych z 15.09) to
2 871 304 pozycje; w bazie stoi 2 870 812 — brakuje **492**. Poza tym w bazie jest
**1 900 orzeczeń głównych bez treści** i 17 761 spraw seryjnych, które noszą treść
orzeczenia głównego, bo własnej nie ma ani w bazie, ani w kanałach. W paczkach
kanałowych siedzi jeszcze ok. 20 tys. rekordów orzeczeń, którym nie odpowiada nic
w składzie (korpus starej bazy 8,5 tys., standardyprawa 7,8 tys., Portal MS ok. 2 tys.)
— do rozstrzygnięcia, czy to nowe orzeczenia, czy powtórzenia pod inną sygnaturą.

### Czego nie da się dziś sprawdzić

- **Akty samorządów zawodowych** — 11 420 plików z 12 samorządów, żaden wykaz wydawcy
  nie został zachowany. Bez wykazu zdanie „mamy wszystko" jest niesprawdzalne.
- **Akty nadzoru** — 57 880 w bazie (41 222 rozstrzygnięcia nadzorcze, 16 658 uchwał RIO).
  Wykazy ksiąg są tylko dla części województw.

---

## 3. Dlaczego część materiału leży „poza bazą"

Nazwa `poza-baza` nie znaczy „poza bazą danych" w sensie utraty. Znaczy: **materiał,
który nie jest dokumentem źródłowym**. Są to trzy rzeczy:

1. **Wyciąg ze starej bazy** (`wyciag/`) — treść rozebrana z migawki `lex.db` z VPS-a
   na pliki JSONL. To surowiec, z którego zbudowano dzisiejsze pliki `.txt`. 43 864 pliki.
2. **Paczki kanałów pobierania** (`kanaly/`) — to, co pobrano od wydawców, zanim
   przepisano z tego dokumenty do składu: ELI, EUR-Lex, Portal MS, HUDOC, CELLAR,
   nalegalu, wykazy dzienników wojewódzkich.
3. **Półprodukty rozbioru** — jednostki redakcyjne aktów w JSONL, segregacje, teryt.

Strumień sprawdzający przeszedł **1 725 004 pliki kanałów** i dla każdego rozstrzygnął,
co z nim zrobić: 1 297 312 do kosza (treść jest już w składzie, pokrycie 1.000),
177 724 zostaje, 125 875 do naprawy, 123 760 to wykazy (poszły do `ewidencja/`),
333 do kwarantanny. Wykaz tych decyzji: `PRZENIESIENIA-kanaly.tsv` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem).

Osobno stoi wykaz rekordów, którym nie odpowiada nic w składzie —
`BEZ-PIERWOWZORU-kanaly.tsv` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem), 574 731 wierszy. Rozkład powodów:

| Powód | Rekordów | Co to znaczy |
|---|---:|---|
| tekst jednostki nie mieści się w pliku aktu | 218 247 | jednostki redakcyjne — z natury nie są osobnym plikiem |
| orzeczenia nie ma w składzie | 201 806 | z tego 181 348 to tezy wskazujące cudze orzeczenia, ok. 20 tys. to orzeczenia |
| treść nie mieści się w pliku składu | 80 514 | fragmenty i warianty tej samej treści |
| aktu nie ma w składzie | 71 840 | jednostki aktów rozpoznawanych nazwą, nie oznaczeniem publikacyjnym |
| teza nie występuje w sekcjach pliku | 2 216 | tezy, których plik orzeczenia nie niesie |

**Odpowiedź na pytanie „czy mamy przepisy, których w bazie nie ma": nie w tym
znaczeniu.** Te 71 840 to jednostki (paragrafy, artykuły) aktów, których rekord nosi
nazwę opisową („ROZPORZADZENIE-...-W-SPRAWIE-BIEGLYCH-SADOWYCH") zamiast oznaczenia
publikacyjnego, więc nie dało się ich dopasować do pliku. Prawdziwe braki aktów to te
z rozdziału 2: mazowieckie i dzienniki resortowe.

---

## 4. Gdzie dziś czego szukać

Dopóki układ się nie zmieni, obowiązuje to:

| Czego szukasz | Gdzie leży |
|---|---|
| akty prawne — wszystkie publikatory | `zrodla_biblioteka/akty/<publikator>/<rok>/` |
| orzeczenia | `zrodla_biblioteka/orzeczenia/<instancja>/<rok>/` — plus 21 gałęzi kanałowych obok |
| interpretacje podatkowe | `zrodla_biblioteka/interpretacje-podatkowe/<rok>/` |
| komentarze, linie, wzory | `zrodla_biblioteka/komentarze/`, `zrodla_biblioteka/linie-orzecznicze/`, `zrodla_biblioteka/wzory-pism/` |
| tezy i piśmiennictwo | `zrodla_biblioteka/pismiennictwo/` — gałąź spoza ustalonego układu |
| wykazy wydawców (czym sprawdzać kompletność) | `poza-baza/kanaly/akty-prawne/` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem) |
| pliki odłożone przed naprawą | `zrodla_biblioteka/kwarantanna/<data>-<naprawa>/` |
| surowiec starej bazy i paczki pobrań | `zrodla_biblioteka/poza-baza/` i `poza-baza/` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem) |
| baza danych | `bazy-danych/postgresql-18` (PostgreSQL), `bazy-danych/qdrant` (wektory) |
| kopie | `bazy-danych/kopie` (pełna kopia bazy 18.09, 46 GB), `bazy-danych/qdrant-migawki` (15.09, dwie kolekcje z sześciu), `bazy-danych/wal-archiwum` (19 GB) |
| kod | `baza/` (budowa), `kontrola/` (pomiary), `uslugi/` i `most/` (silnik i API), `produkcja/` |

### Co jest nie na swoim miejscu

1. **40 482 dokumenty `.txt` leżą w `poza-baza/kanaly` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem)** — dokumenty mają być
   wyłącznie w `zrodla_biblioteka/`.
2. **`zrodla_biblioteka/orzeczenia/` ma 21 gałęzi kanałowych** (ok. 59 tys. plików) obok 13 gałęzi
   instancji, a w środku 933 pliki `.jsonl`/`.zst`, czyli wykazy w składzie.
3. **`zrodla_biblioteka/pismiennictwo/`** (62 978 plików) nie jest gałęzią ustalonego układu.
4. **`zrodla_biblioteka/poza-baza/`** (89 559 plików) to nie źródła, a stoi w katalogu źródeł.
5. **`ewidencja/` waży 16 GB**, w tym 1,45 GB na trzy kopie tego samego wykazu
   (`PRZENIESIENIA-kanaly.tsv.przed-111`, `.przed-112`, `.przed-112-2`).
6. **100 plików kodu wskazuje gałęzie źródeł, których nie ma** (`zrodla_biblioteka/wyciag`,
   `zrodla_biblioteka/akty-prawne`, `zrodla_biblioteka/orzecznictwo`, `zrodla_biblioteka/teksty`, `zrodla_biblioteka/tezy`,
   `zrodla_biblioteka/przepisy`). Dlatego pętla wczytywania prawa miejscowego umiera na
   `zrodla_biblioteka/teksty/DzUrzWoj`.
7. **`SamorzadZaw/`** nie ma poziomu rocznika, choć układ go przewiduje.

---

## 5. Układ docelowy — wzorem danaco-lex-instytucje

Wzór z projektu obok: jedno zadanie na katalog, materiał źródłowy nietykalny, wytwór
odtwarzalny, produkcja zmieniana wyłącznie przez przedsionek, obok produkcji stoi
droga odwrotu.

```
robocze/  →  zrodla_biblioteka/  →  wytwor/  →  przedsionek/  →  produkcja/biezaca/
 praca      pierwotne    postać       kandydat          to, co odpowiada
 w toku     .txt         bazy         pod testem        na 8713
                         .json                                │
                                                              ↓
                                            produkcja/kopia-bezpieczenstwa/
                                              ostatni sprawdzony stan
```

Dla danaco-lex to znaczy:

| Katalog | Co w nim staje | Skąd się bierze dziś |
|---|---|---|
| `kod/` | programy, katalog na zadanie: `skladanie/`, `naprawy/`, `kontrola/`, `silniki/`, `aktualizacja/` | `baza/`, `kontrola/`, `uslugi/`, `most/` |
| `zrodla_biblioteka/` | **wyłącznie dokumenty `.txt`**, sześć gałęzi wedle ustalenia z 19.09 | `zrodla_biblioteka/` po wyprowadzeniu kanałów, piśmiennictwa i `poza-baza` |
| `ewidencja/` | wykazy wydawców, metryki, mapy identyfikatorów — **żadnych dokumentów** | `ewidencja/` po wyprowadzeniu 40 482 plików `.txt` |
| `wytwor/` | postać bazy (`.json`/`.jsonl`), zbudowane indeksy i wektory — w całości odtwarzalne | dzisiejsze schematy `*_budowa`, `uslugi/indeksy` |
| `przedsionek/` | baza kandydująca z manifestem i werdyktem testu | dziś nie istnieje |
| `produkcja/biezaca/` | schematy i kolekcje, na których odpowiada usługa | klaster i Qdrant |
| `produkcja/kopia-bezpieczenstwa/` | ostatni sprawdzony stan z manifestem — droga odwrotu | `bazy-danych/kopie` |
| `odniesienie/` | surowiec starej bazy i paczki kanałów — materiał, nie źródło | `zrodla_biblioteka/poza-baza`, `poza-baza` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem) |
| `kwarantanna/` | pliki odłożone przy naprawach | `zrodla_biblioteka/kwarantanna` |

Trzy rzeczy do rozstrzygnięcia przed przełożeniem:

1. **Kolejność.** Najpierw domknąć źródła (rozdział 2), potem przekładać katalogi —
   albo odwrotnie. Przełożenie katalogów wymaga poprawienia 100 plików kodu.
2. **Kanały orzecznicze.** 59 tys. plików w gałęziach kanałowych `zrodla_biblioteka/orzeczenia/`:
   sprawdzić każdy wobec składu i albo wciągnąć do gałęzi instancji, albo odłożyć
   do `odniesienie/`.
3. **Pobierania.** Mazowieckie (88 269) i interpretacje (71 676) da się zamknąć
   wyłącznie pobraniem od wydawcy. Pobierania są wstrzymane decyzją z 18.09; wyjątek
   z 19.09 dopuszcza domykanie braków dzienników wojewódzkich.

Danaco Core CRS v1.1.0 / © Danaco Holding Group

# Wstrzymane biegi prawa miejscowego — stan i sposób wznowienia

Data wstrzymania: 2026-09-16, godz. 15:20.
Powód: rozstrzygnięcie Operatora — pierwszeństwo ma pobranie i skatalogowanie zbioru
źródeł. Postgres stał na czele obciążenia (load average 105 przy 24 rdzeniach), a do
ściągnięcia z serwerów wojewódzkich zostało ok. 560 tysięcy aktów. Warstwy wyliczane
z tekstu odtworzy się w każdej chwili, materiału źródłowego już nie.

**Nic nie zostało skasowane.** Obie warstwy stoją w bazie w takim stanie, w jakim je
przerwano, i dokładają się przyrostowo — wznowienie to uruchomienie polecenia, nie
odtwarzanie pracy.

## Stan liczbowy w chwili wstrzymania

| Pozycja | Stan |
|---|---|
| Akty w `prawo_miejscowe_budowa.akt_miejscowy` | 974 182 |
| Teksty w `tekst_aktu` | 974 182 |
| Jednostki redakcyjne | 19 124 277 |
| Numery DanacoLex w `wspolne.indeks` (rodzaj `akt_miejscowy`) | 974 182 |
| Kolejka ręczna — pozycje otwarte | 193 609 |
| Największy `akt_id` w `tekst_aktu` | 976 797 |

## 1. Segmentacja na jednostki redakcyjne — WSTRZYMANA

Zrobione: wszystkie akty o `akt_id` poniżej **969 657** (wartość ze znacznika biegu).
Zostaje: akty od 969 657 wzwyż oraz cały materiał, który dojdzie później.

Bieg jest idempotentny — zapytanie pomija akty, które już mają jednostki albo wpis
w kolejce z przedrostkiem `segmentacja:`. Zakres wolno powtórzyć bez szkody.

Wznowienie jednego przebiegu:

```
source /danaco/programy/postgresql-18/srodowisko.sh
export PGUSER=lex_budowa PGDATABASE=lex
cd /danaco/projekty/danaco-lex
python-lex baza/segmentacja/bieg_lokalne_jednostki.py \
  --bieg segmentacja-prawo-miejscowe-2026-09-16-dobor \
  --procesow 8 --partia 3000 --od 969657 \
  --do $(psql -tAc "select max(akt_id)+1 from prawo_miejscowe_budowa.tekst_aktu")
```

Po udanym przebiegu podnieś znacznik do użytej wartości `--do`; pętla powtarzająca
przebiegi stoi w `tmp/.../scratchpad/ciecie.sh`, znacznik w `scratchpad/znacznik-segmentacji`.

Cofnięcie całości:

```
DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna
 WHERE bieg IN ('segmentacja-prawo-miejscowe-2026-09-16-dobor',
                'segmentacja-prawo-miejscowe-2026-09-16-cytaty');
```

## 2. Numery DanacoLex — WSTRZYMANE

Zrobione: wszystkie akty wczytane do chwili wstrzymania mają numer — 974 182 wierszy
rodzaju `akt_miejscowy`. Zostaje: akty, które dojdą po wznowieniu ładowania.

Numer akt dostaje już przy wczytaniu (kolumna `nr` z `wspolne.danacolex_nr_seq`);
wstrzymany bieg dokłada tylko brakujące wiersze rejestru. Zapis idzie partiami
z `ON CONFLICT DO NOTHING`, więc równoległe biegi `akt_ue` i `akt_resortowy` mu nie wadzą.

Wznowienie:

```
source /danaco/programy/postgresql-18/srodowisko.sh
export PGUSER=lex_budowa PGDATABASE=lex
cd /danaco/projekty/danaco-lex
python-lex baza/indeksy/prawo_miejscowe_indeks.py --partia 3000
```

Skrypt sam kończy, gdy nie ma czego dopisać. Pętla: `scratchpad/numery.sh`.

Cofnięcie:

```
DELETE FROM wspolne.indeks
 WHERE rodzaj = 'akt_miejscowy'
   AND klucz IN (SELECT id FROM prawo_miejscowe_budowa.akt_miejscowy
                  WHERE bieg = 'prawo-miejscowe-2026-09-16-dobor');
```

## 3. Ładowanie aktów — PRACUJE DALEJ, w trybie łagodnym

Ładowanie jest katalogowaniem źródeł, więc należy do zadania, które ma pierwszeństwo.
Zeszło z równoległości: **3 procesy zamiast 10, partia 1500 zamiast 4000, dwie minuty
przerwy między przebiegami**, całość pod `nice -n 15 ionice -c 3`.

Pętla: `scratchpad/wczytywanie-lagodne.sh`. Pojedynczy przebieg:

```
python-lex baza/ladowanie/prawo_miejscowe_wczytaj.py \
  --bieg prawo-miejscowe-2026-09-16-dobor --partia 1500 --procesy 3
```

Bieg jest wznawialny — porównuje skład z bazą po trójce (województwo, rok, pozycja),
więc powtórne uruchomienie dobiera wyłącznie to, czego w bazie nie ma.

#!/usr/bin/env bash
# Pełny przebieg weryfikacji zbioru aktów prawnych, od skanu plików do metryki.
# Kolejność jest wiążąca: krok 3 czyta łańcuchy policzone w kroku 2, a krok 4
# czyta wykaz złożony w kroku 3.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p dziennik wynik

python3 01-indeks-plikow.py   > dziennik/01-indeks.log     2>&1
python3 01b-indeks-starych.py > dziennik/01b-stare.log     2>&1
python3 02-duplikaty.py       > dziennik/02-duplikaty.log  2>&1
python3 03-wykaz.py           > dziennik/03-wykaz.log      2>&1
python3 04-metryka.py         > dziennik/04-metryka.log    2>&1

echo "przebieg zakończony $(date -Is)"

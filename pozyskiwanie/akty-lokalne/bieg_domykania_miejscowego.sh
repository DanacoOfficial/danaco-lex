#!/bin/bash
# Doprowadzenie pobranego tekstu do bazy, w kolko, dopoki biegi pobierania pracuja.
#
# Sam bieg pobierania konczy prace na przechowalni `lokalne-tekst` — tekst nie
# trafia stamtad do bazy bez tych trzech krokow. Petla powtarza je co kwadrans,
# zeby material ladowal na biezaco, a nie dopiero po zakonczeniu pobierania.
#
# Kazdy krok jest wznawialny i pomija to, co juz zrobione, wiec powtarzanie
# niczego nie dubluje ani nie nadpisuje.
cd /danaco/projekty/danaco-lex || exit 1
PYTHON=/danaco/programy/srodowiska/lex/bin/python

for i in $(seq 1 96); do
  echo "=== obieg $i · $(date '+%F %T') ==="
  $PYTHON pozyskiwanie/akty-lokalne/lokalne_tekst_do_skladu.py
  $PYTHON baza/ladowanie/prawo_miejscowe_wczytaj.py \
      --bieg prawo-miejscowe-2026-09-17 --partia 500 --procesy 8 \
      --metryka dzienniki/prawo-miejscowe-domykanie.json
  $PYTHON kontrola/sprzatanie_pdf_aktow.py --wykonaj
  # Biegi pobierania zywe? Jesli nie, jeszcze jeden obieg domykajacy i koniec.
  if ! pgrep -f "maz_tekst.js" > /dev/null && ! pgrep -f "maz_pobierz.js" > /dev/null; then
    echo "=== biegi pobierania zakonczone, domykam ==="
    $PYTHON pozyskiwanie/akty-lokalne/lokalne_tekst_do_skladu.py
    $PYTHON baza/ladowanie/prawo_miejscowe_wczytaj.py \
        --bieg prawo-miejscowe-2026-09-17 --partia 500 --procesy 8 \
        --metryka dzienniki/prawo-miejscowe-domykanie.json
    break
  fi
  sleep 900
done
echo "=== BIEG-DOMYKANIA-ZAKONCZONY $(date '+%F %T') ==="

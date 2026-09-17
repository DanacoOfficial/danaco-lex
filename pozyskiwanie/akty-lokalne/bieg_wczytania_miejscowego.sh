#!/bin/bash
# Wczytanie zaleglych tekstow prawa miejscowego. Ladowacz sam pomija to, co juz
# w bazie jest, wiec ponowienie po przerwaniu jest bezpieczne i wznawialne.
cd /danaco/projekty/danaco-lex || exit 1
for i in $(seq 1 20); do
  /danaco/programy/srodowiska/lex/bin/python \
    baza/ladowanie/prawo_miejscowe_wczytaj.py \
    --bieg prawo-miejscowe-2026-09-17 --partia 500 --procesy 8 && break
  echo "=== wznowienie $i po przerwaniu, przerwa 60 s ==="
  sleep 60
done

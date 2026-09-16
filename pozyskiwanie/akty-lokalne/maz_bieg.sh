#!/bin/bash
# Mazowieckie: rocznik po roczniku, po kazdym wyciag tekstu wprost do skladu.
# Rocznik ponawiany do trzech razy - pobieracz jest wznawialny, wiec ponowienie
# podejmuje od miejsca, w ktorym przerwal. Bez tego ubicie przegladarki przez
# jadro (brak pamieci) cicho pomijalo caly rocznik.
set -u
D=/danaco/projekty/danaco-lex/pozyskiwanie/akty-lokalne
KORZEN=/danaco/projekty/danaco-lex
LATA="${*:-2026 2025 2024 2023 2022 2021 2020 2019 2018 2017 2016 2015 2014 2013 2012 2011 2010 2009}"
for ROK in $LATA; do
  echo "=== ROCZNIK $ROK start $(date '+%F %T') wolne $(df -BG --output=avail /danaco | tail -1) ==="
  for PROBA in 1 2 3; do
    KARTY="${KARTY:-4}" PORCJA="${PORCJA:-500}" node "$D/maz_pobierz.js" "$ROK" && break
    echo "=== ROCZNIK $ROK proba $PROBA nieudana, ponawiam $(date '+%F %T') ==="
    sleep 20
  done
  echo "=== SKLAD po roczniku $ROK $(date '+%F %T') ==="
  ( cd "$KORZEN" && python3 baza/segmentacja/lokalne_do_skladu.py )
  echo "=== ROCZNIK $ROK koniec $(date '+%F %T') wolne $(df -BG --output=avail /danaco | tail -1) ==="
done
echo "=== MAZOWIECKIE CALOSC ZAKONCZONA $(date '+%F %T') ==="

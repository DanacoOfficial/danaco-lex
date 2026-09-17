#!/bin/bash
# Bieg mazowiecki na rocznikach, ktorych nie ruszyl bieg glowny (idzie 2026->2009).
# Petla wznawiajaca: po przerwaniu skrypt startuje ponownie, pobrane pliki sa pomijane.
cd /danaco/projekty/danaco-lex || exit 1
for i in $(seq 1 200); do
  START=3 MAX=6 PARTIA=120 \
    node pozyskiwanie/akty-lokalne/maz_tekst.js 2013 2017 2012 2015 2016 && break
  echo "=== wznowienie $i po przerwaniu, przerwa 120 s ==="
  sleep 120
done

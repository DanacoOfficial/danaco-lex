#!/usr/bin/env bash
# Petla domykajaca urwane orzeczenia: co 10 minut wciaga do bazy to, co dociag
# zdazyl polozyc na dysku. Biegi CBOSA i sn.pl pisza pliki przez wiele godzin,
# wiec wczytywanie musi chodzic obok nich, a nie czekac na ich koniec.
set -u
cd /danaco/projekty/danaco-lex || exit 1
for _ in $(seq 1 144); do   # doba
  /danaco/programy/srodowiska/lex/bin/python \
      baza/ladowanie/orzeczenia_urwane_wczytaj.py --wykonaj
  sleep 600
done

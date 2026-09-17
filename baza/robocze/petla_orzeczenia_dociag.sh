#!/usr/bin/env bash
# Petla wciagajaca do bazy teksty orzeczen, ktore dociag polozyl na dysku.
# Obejmuje oba ladowacze: pozycje bez tresci i pozycje urwane. Biegi CBOSA
# i sn.pl pisza pliki godzinami, wiec wczytywanie chodzi obok nich.
set -u
cd /danaco/projekty/danaco-lex || exit 1
P=/danaco/programy/srodowiska/lex/bin/python
for _ in $(seq 1 144); do   # doba przy odstepie dziesieciominutowym
  $P baza/ladowanie/orzeczenia_dociag_tresci.py --wykonaj
  $P baza/ladowanie/orzeczenia_urwane_wczytaj.py --wykonaj
  sleep 600
done

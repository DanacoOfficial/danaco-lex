#!/usr/bin/env bash
# Bieg tekstowy prawa miejscowego: PDF idzie do bufora, na dysk trafia sam tekst.
# Jedno wywolanie = jedno wojewodztwo, roczniki od najnowszego w dol do zasiegu serwisu.
# Bieg wznawialny: pozycja obecna w skladzie albo w _puste.txt jest pomijana.
set -u
KORZEN=/danaco/projekty/danaco-lex
WOJ=$1
WATKI=${2:-12}
DZIENNIK=$KORZEN/dzienniki/prawo-miejscowe-tekst-$WOJ.log
echo "$(date '+%F %T') START $WOJ watkow=$WATKI" >> "$DZIENNIK"
python3 "$KORZEN/pozyskiwanie/akty-lokalne/pobierz_tekst_vps.py" "$WOJ" "" "$WATKI" >> "$DZIENNIK" 2>&1
echo "$(date '+%F %T') KONIEC $WOJ" >> "$DZIENNIK"

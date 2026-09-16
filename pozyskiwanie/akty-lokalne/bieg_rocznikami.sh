#!/usr/bin/env bash
# Jeden proces na rocznik zamiast jednego na wojewodztwo.
# Bieg sekwencyjny po rocznikach zostawia ogon: kazdy rocznik to kilka minut,
# a przy kilkunastu brakujacych rocznikach wojewodztwo konczy godzine po reszcie.
set -u
KORZEN=/danaco/projekty/danaco-lex
WYKAZ=${DANACO_WYKAZ_BRAKOW:-$KORZEN/dzienniki/prawo-miejscowe-braki-swieze.tsv}
WATKI=${DANACO_WATKI:-16}
PROG=${DANACO_PROG_BRAKU:-500}
NARZEDZIE=$KORZEN/pozyskiwanie/akty-lokalne/pobierz_tekst_vps.py
FILTR=${1:-}

awk -F'\t' -v f="$FILTR" -v p="$PROG" 'NR>1 && $5>=p && (f=="" || $1==f) {print $1"\t"$2}' "$WYKAZ" |
while IFS=$'\t' read -r WOJ ROK; do
  setsid nohup python3 -u "$NARZEDZIE" "$WOJ" "$ROK" "$WATKI" \
    >> "$KORZEN/dzienniki/prawo-miejscowe-rocznik-$WOJ-$ROK.log" 2>&1 < /dev/null &
  echo "$WOJ $ROK @$WATKI"
done

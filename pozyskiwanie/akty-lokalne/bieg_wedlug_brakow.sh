#!/usr/bin/env bash
# Bieg wedlug wykazu brakow: kazde wojewodztwo dostaje wylacznie roczniki, ktorych
# w skladzie brakuje, a nie przemarsz wstecz przez lata juz domkniete.
# Liczba watkow wedle zmierzonego sufitu danego dziennika.
set -u
KORZEN=/danaco/projekty/danaco-lex
WYKAZ=${DANACO_WYKAZ_BRAKOW:-$KORZEN/dzienniki/prawo-miejscowe-braki-swieze.tsv}
NARZEDZIE=$KORZEN/pozyskiwanie/akty-lokalne/pobierz_tekst_vps.py

watki_dla() {
  case "$1" in
    malopolskie) echo 64 ;;
    lubelskie|warminsko-mazurskie) echo 48 ;;
    slaskie|wielkopolskie) echo 32 ;;
    *) echo 32 ;;
  esac
}

[ -s "$WYKAZ" ] || { echo "brak wykazu $WYKAZ"; exit 1; }
awk -F'\t' 'NR>1 && $5>0 {print $1}' "$WYKAZ" | sort -u | while read -r WOJ; do
  LATA=$(awk -F'\t' -v w="$WOJ" 'NR>1 && $1==w && $5>0 {print $2}' "$WYKAZ" | sort -rn | paste -sd,)
  [ -n "$LATA" ] || continue
  N=$(watki_dla "$WOJ")
  setsid nohup python3 -u "$NARZEDZIE" "$WOJ" "$LATA" "$N" \
    >> "$KORZEN/dzienniki/prawo-miejscowe-braki-$WOJ.log" 2>&1 < /dev/null &
  echo "$WOJ @$N roczniki: $LATA"
done

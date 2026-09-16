#!/usr/bin/env bash
# Petla domykajaca: co ODSTEP przelicza wykaz brakow ze stanu skladu i dorzuca
# proces na kazdy rocznik, ktory jeszcze nie jest pelny. Konczy, gdy brakow nie ma.
set -u
KORZEN=/danaco/projekty/danaco-lex
DZIENNIK=$KORZEN/dzienniki/prawo-miejscowe-domykanie.log
ODSTEP=${DANACO_ODSTEP:-600}
PROG=${DANACO_PROG_BRAKU:-20}

while true; do
  python3 "$KORZEN/pozyskiwanie/akty-lokalne/przelicz_braki.py" >> "$DZIENNIK" 2>&1
  WYKAZ_SW=$KORZEN/dzienniki/prawo-miejscowe-braki-swieze.tsv
  if [ ! -s "$WYKAZ_SW" ]; then
    # Pusty albo nieodczytany wykaz to blad przeliczenia, nie komplet.
    echo "$(date '+%F %T') BLAD: brak wykazu swiezego, ponawiam za 60 s" >> "$DZIENNIK"
    sleep 60
    continue
  fi
  BRAK=$(awk -F'\t' 'NR>1 {s+=$5} END {print s+0}' "$WYKAZ_SW")
  BIEGI=$(pgrep -cf pobierz_tekst_vps.py || true)
  echo "$(date '+%F %T') brakuje=$BRAK biegow=$BIEGI" >> "$DZIENNIK"
  if [ "$BRAK" -le 0 ]; then
    echo "$(date '+%F %T') KOMPLET - brakow brak" >> "$DZIENNIK"
    break
  fi
  if [ "$BIEGI" -lt 24 ]; then
    DANACO_PROG_BRAKU=$PROG DANACO_WATKI=16 "$KORZEN/pozyskiwanie/akty-lokalne/bieg_rocznikami.sh" \
      >> "$DZIENNIK" 2>&1
  fi
  sleep "$ODSTEP"
done

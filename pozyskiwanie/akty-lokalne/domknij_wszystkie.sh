#!/usr/bin/env bash
# Domkniecie ogonow: rocznik po roczniku, najwyzej ILE procesow naraz.
# Mazowieckie pomijane - prowadzi je osobna sesja.
set -u
KORZEN=/danaco/projekty/danaco-lex
D=$KORZEN/dzienniki/braki-domykanie
ILE=${DANACO_PROCESOW:-6}
WATKI=${DANACO_WATKI:-3}
mkdir -p "$D"
python3 "$KORZEN/pozyskiwanie/akty-lokalne/przelicz_braki.py" > "$D/przeliczenie.log" 2>&1
awk -F'\t' 'NR>1 && $1!="mazowieckie" {print $1" "$2}' \
  "$KORZEN/dzienniki/prawo-miejscowe-braki-swieze.tsv" \
  | xargs -P "$ILE" -n 2 bash -c \
    'python3 -u '"$KORZEN"'/pozyskiwanie/akty-lokalne/domknij_braki.py "$0" "$1" '"$WATKI"' \
       >> '"$D"'/"$0"-"$1".log 2>&1'
python3 "$KORZEN/pozyskiwanie/akty-lokalne/przelicz_braki.py"

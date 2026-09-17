#!/bin/bash
# Petla wyciagu tekstu: powtarza przebiegi, az w zrodlach nie zostanie zaden przerabialny PDF.
set -u
KORZEN=/danaco/projekty/danaco-lex
LISTA=$KORZEN/dzienniki/wyciag-pdf-lista.txt
NIEUDANE=$KORZEN/dzienniki/wyciag-pdf-nieudane.tsv
KOLEJKA=$KORZEN/dzienniki/wyciag-pdf-ocr-kolejka.txt
cd "$KORZEN" || exit 1
for runda in 1 2 3 4 5; do
  touch "$NIEUDANE" "$KOLEJKA"
  cut -f1 "$NIEUDANE" | sort -u > /tmp/wyciag-odpadki.$$
  sort -u "$KOLEJKA" >> /tmp/wyciag-odpadki.$$
  sort -u /tmp/wyciag-odpadki.$$ -o /tmp/wyciag-odpadki.$$
  find zrodla -type f -iname '*.pdf' | sort -u > /tmp/wyciag-wszystkie.$$
  comm -23 /tmp/wyciag-wszystkie.$$ /tmp/wyciag-odpadki.$$ > "$LISTA"
  ILE=$(wc -l < "$LISTA")
  echo "=== runda $runda: do obrobki $ILE  ($(date -Is))"
  [ "$ILE" -eq 0 ] && { echo "=== nic nie zostalo, koniec"; break; }
  python3 kontrola/wyciag-pdf/wyciag.py "$LISTA"
  rm -f /tmp/wyciag-odpadki.$$ /tmp/wyciag-wszystkie.$$
done
echo "=== BIEG ZAKONCZONY $(date -Is); PDF-ow w zrodlach: $(find zrodla -type f -iname '*.pdf' | wc -l)"

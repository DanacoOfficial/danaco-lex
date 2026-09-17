#!/bin/bash
# Bieg OCR o nizszym pierwszenstwie: konsumuje kolejke skanow zostawiona przez bieg glowny.
set -u
KORZEN=/danaco/projekty/danaco-lex
KOLEJKA=$KORZEN/dzienniki/wyciag-pdf-ocr-kolejka.txt
ZROBIONE=$KORZEN/dzienniki/wyciag-pdf-ocr-zrobione.txt
cd "$KORZEN" || exit 1
touch "$KOLEJKA" "$ZROBIONE"
PUSTE=0
while [ "$PUSTE" -lt 20 ]; do
  sort -u "$KOLEJKA" > /tmp/ocr-k.$$
  sort -u "$ZROBIONE" > /tmp/ocr-z.$$
  comm -23 /tmp/ocr-k.$$ /tmp/ocr-z.$$ > /tmp/ocr-do.$$
  ILE=$(wc -l < /tmp/ocr-do.$$)
  echo "=== OCR: w kolejce $ILE ($(date -Is))"
  if [ "$ILE" -eq 0 ]; then PUSTE=$((PUSTE+1)); sleep 30; continue; fi
  PUSTE=0
  nice -n 10 python3 kontrola/wyciag-pdf/ocr.py /tmp/ocr-do.$$
  rm -f /tmp/ocr-k.$$ /tmp/ocr-z.$$ /tmp/ocr-do.$$
done
echo "=== OCR ZAKONCZONY $(date -Is)"

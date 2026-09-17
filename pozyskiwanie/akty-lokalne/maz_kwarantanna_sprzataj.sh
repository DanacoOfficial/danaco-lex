#!/bin/bash
# Kasuje z kwarantanny te PDF-y mazowieckiego, dla ktorych na dysku lezy juz
# zastepnik tekstowy o niezerowej objetosci. Kasowanie idzie przez kosz.
# Skrypt jest bezpieczny do powtarzania — pomija to, czego juz nie ma.
set -u
KWAR=/danaco/projekty/danaco-lex/zrodla/kwarantanna/2026-09-17-pdf-uszkodzone
TEKST=/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne-tekst/mazowieckie
EWID=/danaco/projekty/danaco-lex/dzienniki/maz-kwarantanna-skasowane.tsv
skas=0; zostaje=0
for f in "$KWAR"/mazowieckie-*.pdf; do
  [ -e "$f" ] || continue
  b=$(basename "$f" .pdf)
  rok=${b#mazowieckie-}; poz=${rok#*-}; rok=${rok%%-*}
  t=$(find "$TEKST/$rok" -maxdepth 1 -name "*$poz.txt" -size +0 2>/dev/null | head -1)
  if [ -n "$t" ]; then
    printf '%s\t%s\t%s\t%s\n' "$(date -Is)" "$f" "$(stat -c %s "$f")" "$t" >> "$EWID"
    /danaco/programy/bin/rm "$f" && skas=$((skas+1))
  else
    zostaje=$((zostaje+1))
  fi
done
echo "skasowano $skas, zostaje $zostaje"

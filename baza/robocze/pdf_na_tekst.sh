#!/usr/bin/env bash
# Wyciag tekstu z PDF-ow aktow prawnych, ktore go jeszcze nie maja.
#
# Bieg jest wznawialny i moze isc w kolko: pliki wciaz przychodza z pobierania
# (mazowieckie idzie przez VPS), wiec wykaz buduje sie przy kazdym przebiegu
# od nowa, a gotowy `.txt` obok PDF-u jest pomijany.
set -u
cd /danaco/projekty/danaco-lex || exit 1
ok=0; zle=0
while read -r f; do
  t="${f%.pdf}.txt"
  [ -f "$t" ] && continue
  if pdftotext -layout "$f" "$t.part" 2>/dev/null && [ -s "$t.part" ]; then
    mv "$t.part" "$t"; ok=$((ok + 1))
  else
    rm -f "$t.part"; zle=$((zle + 1))
  fi
done < <(find zrodla/01-akty-prawne -name '*.pdf')
echo "$(date -Is) przerobione: $ok, nieudane: $zle"

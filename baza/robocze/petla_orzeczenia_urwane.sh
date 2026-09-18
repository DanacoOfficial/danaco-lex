#!/usr/bin/env bash
# Petla domykajaca urwane orzeczenia: co 10 minut wciaga do bazy to, co dociag
# zdazyl polozyc na dysku. Biegi CBOSA i sn.pl pisza pliki przez wiele godzin,
# wiec wczytywanie musi chodzic obok nich, a nie czekac na ich koniec.
set -u
cd /danaco/projekty/danaco-lex || exit 1
# Biegi puszczone przed przebudowa drzewa zrodel pisza jeszcze pod stare
# sciezki (`zrodla/03-orzecznictwo`). Przenosimy to, co tam wyladuje, zanim
# wczytamy — inaczej material zostaje w katalogu, ktorego nikt juz nie czyta.
STARE=/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/dociag-bez-tresci/tresc
NOWE=/danaco/projekty/danaco-lex/zrodla/orzecznictwo/dociag-bez-tresci/tresc

for _ in $(seq 1 144); do   # doba
  if [ -d "$STARE" ]; then
    for K in "$STARE"/*/; do
      [ -d "$K" ] || continue
      mkdir -p "$NOWE/$(basename "$K")"
      cp -n "$K"*.txt "$NOWE/$(basename "$K")/" 2>/dev/null
    done
  fi
  /danaco/programy/srodowiska/lex/bin/python \
      baza/ladowanie/orzeczenia_urwane_wczytaj.py --wykonaj
  sleep 600
done

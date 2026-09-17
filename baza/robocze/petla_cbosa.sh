#!/usr/bin/env bash
# Dozorca biegu CBOSA. Wydawca odcina adres po serii zadan, a bieg po odmowie
# czeka kwadrans — ale gdy proces padnie (zerwane polaczenie, wyjatek), nikt go
# nie podniesie. Ta petla wznawia go co pol godziny, jesli nie zyje. Pobieranie
# jest wznawialne: gotowy plik jest pomijany, wiec wznowienie nic nie traci.
set -u
cd /danaco/projekty/danaco-lex || exit 1
for _ in $(seq 1 96); do   # dwie doby
  if ! pgrep -f "pobierz_cbosa.py" > /dev/null; then
    echo "$(date -Is) bieg nie zyje — wznawiam"
    setsid nohup /danaco/programy/srodowiska/lex/bin/python -u \
      pozyskiwanie/dociag-orzeczen/pobierz_cbosa.py \
      >> dzienniki/orzeczenia-cbosa.log 2>&1 < /dev/null &
  fi
  sleep 1800
done

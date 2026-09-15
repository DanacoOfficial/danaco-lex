#!/bin/bash
# Pelny skan TK (wszystkie lata, caly zakres dokument=N), z automatycznym
# wznowieniem po blokadzie serwisu (kod wyjscia 3 = blokada wykryta w skrypcie).
# Log zadania: dzienniki/AGENT-orzeczenia-pozyskanie-tk.log (dopisywany).
cd /danaco/projekty/danaco-lex/pozyskiwanie/tk
LOG=/danaco/projekty/danaco-lex/dzienniki/AGENT-orzeczenia-pozyskanie-tk.log
START=27000
KONIEC=1
STOP_ISO="2026-09-16T13:00:00+00:00"
echo "$(date -u +%FT%TZ) start nadzorcy: zakres $START->$KONIEC, stop $STOP_ISO" >> "$LOG"
while true; do
  k=$(curl -s -o /dev/null -m 60 -w '%{http_code}' -A 'Mozilla/5.0 (danaco-lex)' 'https://ipo.trybunal.gov.pl/ipo/Sprawa?dokument=21301')
  echo "$(date -u +%FT%TZ) kontrola HTTP $k" >> "$LOG"
  if [ "$k" = "200" ]; then
    echo "$(date -u +%FT%TZ) start/wznowienie pobierania" >> "$LOG"
    python3 pobierz_tk_ipo_pelny.py "$START" "$KONIEC" "$STOP_ISO" >> pobierz_tk_ipo_pelny.out 2>&1
    kod=$?
    echo "$(date -u +%FT%TZ) proces zakonczony kod $kod" >> "$LOG"
    if [ "$kod" = "3" ]; then
      echo "$(date -u +%FT%TZ) blokada - czekam 20 min i wznawiam" >> "$LOG"
      sleep 1200
      continue
    fi
    break
  fi
  sleep 1200
done
echo "$(date -u +%FT%TZ) nadzorca zakonczony" >> "$LOG"

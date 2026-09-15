#!/bin/bash
# Co 20 min jedno zapytanie kontrolne (dokument 21301 istnieje); po zdjeciu blokady pobieranie listy P=4.
cd /danaco/projekty/danaco-lex/pozyskiwanie/tk
while true; do
 k=$(curl -s -o /dev/null -m 60 -w '%{http_code}' -A 'Mozilla/5.0 (danaco-lex)' 'https://ipo.trybunal.gov.pl/ipo/Sprawa?dokument=21301')
 echo "$(date -u +%FT%TZ) kontrola HTTP $k" >> kontrola.log
 if [ "$k" = 200 ]; then
  echo "$(date -u +%FT%TZ) blokada zdjeta - start pobierania" >> kontrola.log
  python3 pobierz_tk_ipo_lista.py ids-do-pobrania.txt >> pobierz_tk_ipo_lista.out 2>&1
  echo "$(date -u +%FT%TZ) pobieranie zakonczone kod $?" >> kontrola.log; exit 0
 fi
 sleep 1200
done

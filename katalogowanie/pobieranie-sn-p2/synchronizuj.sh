#!/bin/bash
# Co 2 min sciaga wyniki z trzech VPS do zrodla/orzeczenia/sn-p2-uzupelnienia/<host>/ oraz ich logi.
K=/danaco/projekty/danaco-lex/katalogowanie/pobieranie-sn-p2; Z=/danaco/projekty/danaco-lex/zrodla/orzeczenia/sn-p2-uzupelnienia
while true; do
 for h in danaco-data danaco-system danaco-web; do
  mkdir -p $Z/$h; timeout 300 rsync -a -e "ssh -o BatchMode=yes" $h:sn-p2/wynik/ $Z/$h/ </dev/null; timeout 60 rsync -a $h:sn-p2/bieg.log $K/$h.log </dev/null
 done
 date '+%F %T sync'; sleep 120
done

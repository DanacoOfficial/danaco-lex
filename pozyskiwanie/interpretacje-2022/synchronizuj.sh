#!/bin/bash
# Co 5 min ściąga z VPS-ów to, co doszło. Bez nadpisywania, bez kasowania.
CEL=/danaco/projekty/danaco-lex/zrodla/90-poza-baza/interpretacje/interpretacje-eureka
for h in danaco-data danaco-system danaco-web; do
  rsync -a --ignore-existing --exclude '*.tmp' \
    -e 'ssh -o BatchMode=yes -i /danaco/uzytkownik/danaco-root/.ssh/id_ed25519_vps' \
    $h:eureka-2022/cel/dokumenty/ $CEL/dokumenty/ 2>/dev/null
done
n=$(find $CEL/dokumenty -name '*.json.gz' | wc -l)
echo "$(date '+%F %T') sync: $n dokumentow lokalnie / 130749" >> $CEL/../sync.log

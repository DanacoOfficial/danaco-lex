#!/bin/bash
# Co 2 min ściąga pobrane dokumenty z VPS (bez nadpisywania, bez kasowania).
CEL=/danaco/projekty/danaco-lex/zrodla/interpretacje-eureka
while true; do
  for h in danaco-data danaco-system danaco-web; do
    rsync -a --ignore-existing --exclude '*.tmp' -e 'ssh -o BatchMode=yes' $h:eureka-2022/cel/dokumenty/ $CEL/dokumenty/
    rsync -a -e 'ssh -o BatchMode=yes' $h:eureka-2022/cel/bledy.tsv $CEL/bledy-$h.tsv 2>/dev/null
  done
  n=$(find $CEL/dokumenty -name '*.json.gz' | wc -l)
  echo "$(date '+%F %T') sync: $n dokumentow lokalnie / 130749"
  sleep 120
done

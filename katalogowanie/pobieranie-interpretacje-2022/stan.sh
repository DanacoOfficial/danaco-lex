#!/bin/bash
for h in danaco-data danaco-system danaco-web; do
  echo "$h $(ssh -o BatchMode=yes $h 'find ~/eureka-2022/cel -name "*.json.gz" | wc -l; cat ~/eureka-2022/cel/bledy.tsv 2>/dev/null | wc -l; pgrep -fc "python3 -u pobierz"' | tr '\n' ' ')"
done

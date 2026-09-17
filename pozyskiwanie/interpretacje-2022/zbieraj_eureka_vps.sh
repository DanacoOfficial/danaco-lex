#!/bin/bash
# Zbieranie pobranych dokumentow z VPS-a na serwer. Rsync zapisuje przez plik
# tymczasowy i przemianowanie, wiec w katalogu docelowym nie ma plikow urwanych.
CEL=/danaco/projekty/danaco-lex/zrodla/90-poza-baza/interpretacje/interpretacje-eureka/dokumenty
while true; do
  rsync -a --ignore-existing --partial-dir=.rsync-czesciowe \
    -e 'ssh -o BatchMode=yes -o ServerAliveInterval=30' \
    danaco-data:/danaco-root/eureka/dokumenty/ "$CEL/"
  echo "$(date -Is) zebrano, na dysku $(find "$CEL" -name '*.json.gz' | wc -l)"
  sleep 120
done

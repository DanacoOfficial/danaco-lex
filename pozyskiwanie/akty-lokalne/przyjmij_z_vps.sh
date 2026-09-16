#!/usr/bin/env bash
# Przerzut tekstu z VPS-ow do skladu na serwerze glownym.
# --ignore-existing chroni akty juz zlozone, --remove-source-files zostawia VPS pusty,
# wiec kazdy plik ma jedno miejsce przechowania zgodnie z regula skladu.
set -u
SKLAD=/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity/DzUrzWoj/
DZIENNIK=/danaco/projekty/danaco-lex/dzienniki/prawo-miejscowe-przyjecie.log
while true; do
  for ZRODLO in danaco-data:/danaco-root/lokalne/sklad/DzUrzWoj/ \
                danaco-data:/danaco-root/sklad/DzUrzWoj/ \
                danaco-web:/danaco-root/sklad/DzUrzWoj/ \
                danaco-web:/danaco-root/lokalne/sklad/DzUrzWoj/; do
    LICZ=$(rsync -a --ignore-existing --remove-source-files --stats \
      -e "ssh -o BatchMode=yes -o ConnectTimeout=20" "$ZRODLO" "$SKLAD" 2>/dev/null \
      | awk '/Number of regular files transferred/ {print $NF}')
    [ -n "${LICZ:-}" ] && [ "$LICZ" != "0" ] && \
      echo "$(date '+%F %T') $ZRODLO -> sklad: $LICZ plikow" >> "$DZIENNIK"
  done
  sleep 180
done

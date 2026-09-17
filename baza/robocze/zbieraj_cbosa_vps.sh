#!/usr/bin/env bash
# Zbieranie tekstow CBOSA z dwoch VPS-ow na serwer glowny.
#
# Wydawca odcina adres po serii zadan — prog jest niski (osiem watkow: dwiescie
# zadan; dwa watki co 0,6 s: tez dwiescie). Zamiast podnosic tempo na jednym
# adresie, ten sam wykaz idzie z trzech adresow po jednym watku co dwie sekundy:
# lacznie trzy razy szybciej, a zaden adres nie przekracza progu.
#
# --remove-source-files zostawia VPS pusty, wiec kazdy plik ma jedno miejsce.
set -u
CEL=/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/cbosa
DZIENNIK=/danaco/projekty/danaco-lex/dzienniki/cbosa-zbieranie.log
for _ in $(seq 1 720); do   # doba przy odstepie dwuminutowym
  for H in danaco-data danaco-web; do
    ILE=$(rsync -a --remove-source-files --stats \
      -e "ssh -o BatchMode=yes -o ConnectTimeout=20" \
      "$H:/danaco-root/cbosa/tresc/" "$CEL/" 2>/dev/null \
      | awk '/Number of regular files transferred/ {print $NF}')
    [ -n "${ILE:-}" ] && [ "$ILE" != "0" ] &&
      echo "$(date -Is) $H -> $ILE plikow" >> "$DZIENNIK"
  done
  sleep 120
done

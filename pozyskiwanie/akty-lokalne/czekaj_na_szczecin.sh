#!/usr/bin/env bash
# Serwis szczecinski nie odpowiada z zadnego z czterech adresow. Petla czeka na jego
# powrot i dopiero wtedy puszcza brakujace roczniki zachodniopomorskiego.
set -u
KORZEN=/danaco/projekty/danaco-lex
DZIENNIK=$KORZEN/dzienniki/prawo-miejscowe-szczecin.log
while true; do
  KOD=$(curl -sS -o /dev/null -m 25 -w '%{http_code}' https://e-dziennik.szczecin.uw.gov.pl/api/eli/acts 2>/dev/null || echo 000)
  echo "$(date '+%F %T') odpowiedz=$KOD" >> "$DZIENNIK"
  if [ "$KOD" = "200" ]; then
    echo "$(date '+%F %T') serwis wrocil, puszczam roczniki" >> "$DZIENNIK"
    DANACO_PROG_BRAKU=20 DANACO_WATKI=24 "$KORZEN/pozyskiwanie/akty-lokalne/bieg_rocznikami.sh" zachodniopomorskie >> "$DZIENNIK" 2>&1
    break
  fi
  sleep 300
done

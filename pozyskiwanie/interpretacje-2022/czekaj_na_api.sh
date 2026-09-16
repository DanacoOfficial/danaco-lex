#!/bin/bash
# Wartownik API Eureki. Co 15 min jedno zapytanie; gdy backend wróci — wznawia pobieranie.
# Stan na 2026-09-16: /api/public/v1 nie odpowiada (HTTP 000, timeout) z czterech adresów,
# strona główna i /api (odbicie SPA) dają 200 — awaria po stronie MF, nie nasza blokada.
# Ścieżki poprawione po przeniesieniu źródeł do zrodla/90-poza-baza (commit 42d237d skasował
# katalog roboczy, na który wskazywała poprzednia wersja).
set -u
KORZEN=/danaco/projekty/danaco-lex
SKRYPT=$KORZEN/pozyskiwanie/interpretacje-2022
export CEL=${CEL:-$KORZEN/zrodla/90-poza-baza/interpretacje/interpretacje-eureka}
PROBA=https://eureka.mf.gov.pl/api/public/v1/informacje/706650
cd "$SKRYPT" || exit 1
while true; do
  kod=$(curl -s -m 30 -o /dev/null -w "%{http_code}" "$PROBA")
  echo "$(date '+%F %T') proba API: $kod" >> czekanie.log
  if [ "$kod" = "200" ]; then
    echo "$(date '+%F %T') API odpowiada - wznawiam pobieranie P=4, ODSTEP=0.2" >> czekanie.log
    ROWNOLEGLE=4 ODSTEP=0.2 python3 -u pobierz_eureka.py >> przebieg.log 2>&1
    echo "$(date '+%F %T') bieg zakonczony (kod $?)" >> czekanie.log
    exit 0
  fi
  sleep 900
done

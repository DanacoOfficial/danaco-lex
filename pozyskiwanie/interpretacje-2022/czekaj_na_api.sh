#!/bin/bash
# Co 20 min jedno zapytanie do API Eureki; po odblokowaniu wznawia pobieranie (P=4, odstęp 0,2 s).
cd /danaco/projekty/danaco-lex/katalogowanie/pobieranie-interpretacje-2022
while true; do
  kod=$(curl -s -m 30 -o /dev/null -w "%{http_code}" https://eureka.mf.gov.pl/api/public/v1/informacje/706650)
  echo "$(date '+%F %T') proba API: $kod"
  if [ "$kod" = "200" ]; then
    echo "$(date '+%F %T') API odpowiada - wznawiam pobieranie P=4, ODSTEP=0.2"
    ROWNOLEGLE=4 ODSTEP=0.2 python3 -u pobierz_eureka.py >> przebieg.log 2>&1
    echo "$(date '+%F %T') bieg zakonczony (kod $?)"
    exit 0
  fi
  sleep 1200
done

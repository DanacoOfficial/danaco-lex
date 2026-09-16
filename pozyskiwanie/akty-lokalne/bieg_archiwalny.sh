#!/usr/bin/env bash
# Bieg archiwalny prawa miejscowego: roczniki od najnowszego archiwalnego w dol,
# partia = jeden rocznik. Po kazdej partii wyciag tekstu i dopisanie PDF-ow do
# listy do usuniecia. Skrypt niczego nie kasuje. Zatrzymuje sie przy malym dysku.
set -u
KORZEN=/danaco/projekty/danaco-lex
WOJ=dolnoslaskie,lubelskie,lubuskie,lodzkie,malopolskie,opolskie,podkarpackie,podlaskie,pomorskie,slaskie,swietokrzyskie,warminsko-mazurskie,wielkopolskie,zachodniopomorskie
DZIENNIK=$KORZEN/dzienniki/prawo-miejscowe-archiwum.log
PROG_GIB=105
export DANACO_MIN_WOLNE_GIB=100

zapisz() { echo "$(date '+%F %T') $*" >> "$DZIENNIK"; }
wolne_gib() { df -B1 --output=avail "$KORZEN" | tail -1 | awk '{print int($1/1073741824)}'; }

zapisz "START biegu archiwalnego, wolne=$(wolne_gib) GiB"
# Przerabianie idzie rownolegle z pobieraniem - PDF ma znikac jak najszybciej.
python3 "$KORZEN/pozyskiwanie/akty-lokalne/przerabiaj_na_biezaco.py" >> "$DZIENNIK" 2>&1 &
for ROK in $(seq "${1:-2022}" -1 "${2:-1999}"); do
  W=$(wolne_gib)
  if [ "$W" -lt "$PROG_GIB" ]; then
    zapisz "STOP przed rocznikiem $ROK: wolne $W GiB ponizej progu $PROG_GIB GiB"
    break
  fi
  zapisz "ROCZNIK $ROK start, wolne=$W GiB"
  python3 "$KORZEN/pozyskiwanie/akty-lokalne/pobierz.py" --wojewodztwa "$WOJ" --roczniki "$ROK" \
    >> "$KORZEN/dzienniki/prawo-miejscowe-pobieranie.log" 2>&1
  POBRANE=$(find "$KORZEN/zrodla/01-akty-prawne/lokalne" -mindepth 2 -maxdepth 2 -type d -name "$ROK" -exec find {} -name '*.pdf' \; | wc -l)
  zapisz "ROCZNIK $ROK pobrano PDF=$POBRANE, wolne=$(wolne_gib) GiB"
  python3 "$KORZEN/baza/segmentacja/lokalne_do_skladu.py" >> "$DZIENNIK" 2>&1
  TEKSTY=$(find "$KORZEN/zrodla/00-tekst-jednolity/DzUrzWoj" -path "*/$ROK/*" -name '*.txt' | wc -l)
  zapisz "ROCZNIK $ROK koniec: pdf=$POBRANE txt=$TEKSTY wolne=$(wolne_gib) GiB"
done
zapisz "KONIEC biegu, wolne=$(wolne_gib) GiB"

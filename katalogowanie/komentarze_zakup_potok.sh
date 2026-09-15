#!/bin/bash
# Potok: segmentacja zakupionych komentarzy (max 6 procesów) -> scalenie -> zst + METRYKA.
# Użycie: nohup katalogowanie/komentarze_zakup_potok.sh KATALOG_ROBOCZY &
set -u
P=/danaco/projekty/danaco-lex
export SEG="$P/katalogowanie/segmentuj_komentarze.py"
export LOG="$P/dzienniki/komentarze-zakup.log"
POSTEP="$P/dzienniki/komentarze-zakup-postep.txt"
LISTA="$P/katalogowanie/komentarze-zakup-lista.tsv"
export WYNIK="$1"
mkdir -p "$WYNIK" "$P/dzienniki"
cd "$P" || exit 1
RAZEM=$(grep -cv '^#' "$LISTA")

postep() {
	echo "$(date +%FT%T) publikacji gotowych: $(ls "$WYNIK"/*.meta.json 2>/dev/null | wc -l)/$RAZEM, jednostek: $(cat "$WYNIK"/*.jsonl 2>/dev/null | wc -l)" >>"$POSTEP"
}
(while true; do
	postep
	sleep 600
done) &
PETLA=$!
trap 'kill $PETLA 2>/dev/null' EXIT

echo "$(date +%FT%T) START potok, $RAZEM publikacji, wynik: $WYNIK" >>"$LOG"
grep -v '^#' "$LISTA" | grep . |
	while IFS=$'\t' read -r plik kod slug typ; do
		printf '%s\0%s\0%s\0%s\0' "$plik" "$kod" "$slug" "$typ"
	done |
	xargs -0 -n 4 -P 6 sh -c 'python3 "$SEG" "$1" "$2" "$3" "$WYNIK" "$4" >>"$LOG" 2>&1 || echo "BLAD: $1" >>"$LOG"' _
echo "$(date +%FT%T) segmentacja zakończona, scalanie" >>"$LOG"
python3 "$P/katalogowanie/scal_komentarze_zakup.py" "$WYNIK" >>"$LOG" 2>&1
postep
echo "$(date +%FT%T) KONIEC" >>"$LOG"
echo "$(date +%FT%T) KONIEC potoku" >>"$POSTEP"

#!/usr/bin/env bash
# Rozdz. 10 i 11 w tle — etap trwa rzędu 90 minut (15 min numery, 75 min indeksy),
# więc nie ma go po co trzymać na pierwszym planie.
#
#   ./uruchom-w-tle.sh numery     — rozdz. 10
#   ./uruchom-w-tle.sh indeksy    — rozdz. 11
#   ./uruchom-w-tle.sh wszystko   — 10, potem 11 (11 rusza tylko, gdy 10 się udało)
#   ./uruchom-w-tle.sh gotowosc   — sprawdzenie na pierwszym planie, nic nie zmienia
#
# Dziennik trafia do katalogu biegów (baza/miejsca.py): <etap>-RRRRMMDD-GGMM.log.
set -euo pipefail

INDEKSY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DZIENNIKI="${DANACO_LEX_ROBOCZE:-${TMPDIR:-/tmp}}/danaco-lex-biegi/dzienniki"
ZNACZNIK="$(date +%Y%m%d-%H%M)"

mkdir -p "$DZIENNIKI"

w_tle() {
  local etap="$1"
  shift
  local dziennik="$DZIENNIKI/${etap}-${ZNACZNIK}.log"
  nohup "$@" >"$dziennik" 2>&1 &
  local numer=$!
  echo "$etap: proces $numer, dziennik $dziennik"
  echo "  podgląd:  tail -f $dziennik"
}

case "${1:-}" in
  gotowosc)
    python3 "$INDEKSY/danacolex_nr.py" --sprawdz-schemat
    python3 "$INDEKSY/buduj_indeksy.py" --sprawdz-schemat
    ;;
  numery)
    w_tle danacolex-nr python3 "$INDEKSY/danacolex_nr.py" --nadaj
    ;;
  indeksy)
    w_tle indeksy python3 "$INDEKSY/buduj_indeksy.py" --buduj
    ;;
  wszystko)
    w_tle rozdz-10-11 bash -c \
      "python3 '$INDEKSY/danacolex_nr.py' --nadaj && python3 '$INDEKSY/buduj_indeksy.py' --buduj"
    ;;
  *)
    sed -n '2,10p' "${BASH_SOURCE[0]}"
    exit 1
    ;;
esac

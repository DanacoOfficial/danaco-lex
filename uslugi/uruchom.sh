#!/usr/bin/env bash
# Usługa zapytań Danaco LEX (plan rozdz. 13) — jedno polecenie startu.
#
#   ./uslugi/uruchom.sh start      # podnieś w tle, jeżeli jeszcze nie stoi
#   ./uslugi/uruchom.sh stan       # sprawdzenie zdrowia: proces, port, GET /stan
#   ./uslugi/uruchom.sh zapytanie "art. 415 kc"
#   ./uslugi/uruchom.sh stop       # zatrzymaj (SIGTERM)
#   ./uslugi/uruchom.sh restart
#   ./uslugi/uruchom.sh dziennik   # ogon dziennika
#
# Usługa nasłuchuje wyłącznie na pętli zwrotnej 127.0.0.1:8713 i nie ma
# interfejsu dla człowieka — wejście i wyjście to JSON, odbiorcą jest agent.
# Skład danych wybiera sama: PostgreSQL, gdy `akty.jednostka`
# i `orzecznictwo.orzeczenie` są zapełnione, inaczej indeks przejściowy.

set -euo pipefail

KORZEN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTON="${LEX_PYTHON:-/danaco/programy/srodowiska/wiedza/bin/python}"
ADRES="${LEX_ADRES:-127.0.0.1}"
PORT="${LEX_PORT:-8713}"
DZIENNIK="${LEX_DZIENNIK:-${DANACO_LEX_ROBOCZE:-${TMPDIR:-/tmp}}/danaco-lex-biegi/dzienniki/usluga-zapytan.log}"
PODSTAWA="http://$ADRES:$PORT"

pid_uslugi() { pgrep -f "uslugi\.zapytania\.usluga" || true; }

case "${1:-stan}" in
start)
	PID="$(pid_uslugi)"
	if [[ -n "$PID" ]]; then
		echo "usługa już stoi (pid $PID) na $PODSTAWA — drugiej nie podnoszę"
		exit 0
	fi
	cd "$KORZEN"
	nohup "$PYTON" -m uslugi.zapytania.usluga --adres "$ADRES" --port "$PORT" \
		>>"$DZIENNIK" 2>&1 &
	echo "start pid $! · $PODSTAWA · dziennik $DZIENNIK"
	# Gniazdo otwiera się od razu; model zanurzeń dogrzewa się w tle (~5 s).
	for _ in $(seq 30); do
		if curl -sf -m 2 "$PODSTAWA/stan" >/dev/null 2>&1; then
			echo "odpowiada"
			exit 0
		fi
		sleep 1
	done
	echo "nie odpowiedziała w 30 s — zajrzyj do $DZIENNIK" >&2
	exit 1
	;;
stop)
	PID="$(pid_uslugi)"
	[[ -z "$PID" ]] && {
		echo "usługa nie stoi"
		exit 0
	}
	# shellcheck disable=SC2086  # pgrep może zwrócić więcej niż jeden pid
	kill $PID && echo "zatrzymana (pid $PID)"
	;;
restart)
	"$0" stop
	sleep 2
	"$0" start
	;;
stan)
	PID="$(pid_uslugi)"
	echo "proces: ${PID:-brak}"
	ss -ltn 2>/dev/null | grep -q ":$PORT " && echo "port:   $ADRES:$PORT nasłuchuje" ||
		echo "port:   $ADRES:$PORT cisza"
	curl -s -m 30 "$PODSTAWA/stan" | head -c 1200
	echo
	;;
zapytanie)
	curl -s -m 180 -X POST "$PODSTAWA/zapytanie" \
		-H 'content-type: application/json' \
		-d "{\"tekst\": \"${2:-art. 415 kc}\", \"limit\": ${3:-3}}"
	echo
	;;
dziennik)
	tail -n "${2:-40}" "$DZIENNIK"
	;;
*)
	sed -n '2,15p' "${BASH_SOURCE[0]}"
	exit 1
	;;
esac

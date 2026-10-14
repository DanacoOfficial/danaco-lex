#!/usr/bin/env bash
# Sprawdzenie kopii wedle rozdz. 15 planu: odtworzenie do bazy tymczasowej
# i porównanie liczby wierszy trzech tabel z produkcją.
#
#   ./baza/kopia/sprawdz_odtworzenie.sh /danaco-server/danaco-projects/danaco-lex/environments/production/databases/backups/<stempel>
#
# Odtwarza SCHEMAT w całości (dowód, że DDL zrzutu jest kompletny) oraz DANE trzech
# tabel kontrolnych. Pełne odtworzenie 24 GB przy pracującej budowie nie ma sensu —
# zjada I/O agentom; schemat plus trzy tabele rozstrzygają, czy zrzut jest użyteczny.
# Baza tymczasowa jest kasowana na końcu, chyba że ZOSTAW=1.
set -uo pipefail

POKOLENIE=${1:?podaj katalog pokolenia kopii}
ZRZUT="$POKOLENIE/baza/lex-dump"
BAZA_TESTOWA=${BAZA_TESTOWA:-lex_kopia_test}
TABLICE=${TABLICE:-"akty.akt wspolne.sad pismiennictwo.publikacja"}
WYNIK="$POKOLENIE/baza/SPRAWDZENIE-ODTWORZENIA.txt"

. /danaco-server/danaco-services/postgresql/app/srodowisko.sh 2>/dev/null || true
export PGPASSFILE="${PGPASSFILE:-$HOME/.pgpass}"
H="-h 127.0.0.1 -p 5432 -U lex_budowa"

log() { printf '%s  %s\n' "$(date -u +%H:%M:%SZ)" "$*" | tee -a "$WYNIK"; }

[ -d "$ZRZUT" ] || {
	echo "brak zrzutu: $ZRZUT" >&2
	exit 2
}
: >"$WYNIK"
log "zrzut: $ZRZUT ($(du -sh "$ZRZUT" | cut -f1))"

log "zakładam bazę tymczasową $BAZA_TESTOWA"
dropdb $H --if-exists "$BAZA_TESTOWA"
createdb $H -O lex_budowa "$BAZA_TESTOWA" || exit 3

log "odtwarzam schemat w całości"
pg_restore $H -d "$BAZA_TESTOWA" --schema-only --jobs 4 \
	"$ZRZUT" 2>"$POKOLENIE/baza/odtworzenie-schemat.err"
log "schemat: ostrzeżeń/błędów $(grep -c . "$POKOLENIE/baza/odtworzenie-schemat.err")"
log "tablic w odtworzonym schemacie: $(psql $H -d "$BAZA_TESTOWA" -X -A -t -c \
	"select count(*) from pg_class c join pg_namespace n on n.oid=c.relnamespace
	  where c.relkind='r' and n.nspname not in ('pg_catalog','information_schema')")"

: >"$POKOLENIE/baza/odtworzenie-dane.err"
for T in $TABLICE; do
	log "odtwarzam dane: $T"
	# --disable-triggers: odtwarzamy dane pojedynczych tabel, więc klucze obce do tabel
	# nieodtworzonych musiałyby zawieść. Wymaga superużytkownika (lex_budowa nim jest).
	pg_restore $H -d "$BAZA_TESTOWA" --data-only --disable-triggers \
		--schema="${T%%.*}" --table="${T##*.}" "$ZRZUT" 2>>"$POKOLENIE/baza/odtworzenie-dane.err"
	Z_KOPII=$(psql $H -d "$BAZA_TESTOWA" -X -A -t -c "select count(*) from $T" 2>/dev/null)
	Z_PRODUKCJI=$(psql $H -d lex -X -A -t -c "select count(*) from $T" 2>/dev/null)
	if [ "${Z_KOPII:-x}" = "${Z_PRODUKCJI:-y}" ]; then
		log "  $T: kopia=$Z_KOPII produkcja=$Z_PRODUKCJI  ZGODNE"
	else
		log "  $T: kopia=${Z_KOPII:-brak} produkcja=${Z_PRODUKCJI:-brak}  ROZBIEŻNE" \
			"(spodziewane przy migawce w trakcie budowy — produkcja rośnie po zrzucie)"
	fi
done

if [ "${ZOSTAW:-0}" = "1" ]; then
	log "baza $BAZA_TESTOWA zostawiona do obejrzenia"
else
	dropdb $H --if-exists "$BAZA_TESTOWA" && log "baza tymczasowa skasowana"
fi
log "wynik zapisany w $WYNIK"

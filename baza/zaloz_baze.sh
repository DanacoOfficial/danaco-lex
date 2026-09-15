#!/bin/bash
# ---------------------------------------------------------------------------
# danaco-lex — założenie bazy `lex`: role, rozszerzenia, sześć schematów,
# rejestr numerów DanacoLex, słowniki wspólne, kolejka ręczna i dziennik biegów.
#
# Źródło ustaleń: dokumentacja/PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 3–4.
# Skrypt jest powtarzalny: każdy krok jest idempotentny.
#
#   ./baza/zaloz_baze.sh            — założenie i sprawdzenie
#   ./baza/zaloz_baze.sh --sprawdz  — samo sprawdzenie
# ---------------------------------------------------------------------------
set -euo pipefail

PG=/danaco/programy/postgresql-18
PGDATA=/danaco/bazy-danych/postgresql-18/lex
SEKRETY=/danaco/bazy-danych/sekrety
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SQL="$REPO/baza/schematy"

export PATH="$PG/bin:$PATH"
export LD_LIBRARY_PATH="$PG/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PGHOST=127.0.0.1 PGPORT=5432 PGUSER=lex_budowa

psql_p() { psql -v ON_ERROR_STOP=1 -X -q "$@"; }

# --- serwer ---------------------------------------------------------------
if ! pg_ctl -D "$PGDATA" status >/dev/null 2>&1; then
  echo "== uruchamiam serwer =="
  pg_ctl -D "$PGDATA" -l /danaco/bazy-danych/postgresql-18/dzienniki/start.log -w -t 60 start
fi

if [[ "${1:-}" != "--sprawdz" ]]; then
  # --- hasło roli odczytu -------------------------------------------------
  mkdir -p "$SEKRETY"; chmod 700 "$SEKRETY"
  if [[ ! -s "$SEKRETY/lex_odczyt.haslo" ]]; then
    openssl rand -base64 24 | tr -d '/+=' | head -c 28 > "$SEKRETY/lex_odczyt.haslo"
    chmod 600 "$SEKRETY/lex_odczyt.haslo"
  fi
  HASLO_ODCZYT="$(cat "$SEKRETY/lex_odczyt.haslo")"

  echo "== 00 baza i role =="
  psql_p -d postgres -v haslo_odczyt="$HASLO_ODCZYT" -f "$SQL/00_baza_i_role.sql"

  for plik in 01_rozszerzenia 02_schematy 03_wspolne_indeks \
              04_wspolne_slowniki 05_wspolne_kolejka_dziennik 06_uprawnienia; do
    echo "== ${plik//_/ } =="
    psql_p -d lex -f "$SQL/${plik}.sql"
  done

  echo "== 07 słownik polszczyzny =="
  "$REPO/baza/przygotuj_slownik_polski.sh"
  psql_p -d lex -f "$SQL/07_slownik_polski.sql"
fi

# --- sprawdzenia z rozdz. 3.1 i 4 -----------------------------------------
echo "== sprawdzenia =="
psql_p -d lex -f "$REPO/baza/sprawdzenia.sql"
echo "== gotowe =="

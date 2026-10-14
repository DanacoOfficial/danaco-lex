#!/usr/bin/env bash
# Nadaje (albo odbiera) role administratora kontu witryny danaco-lex.pl.
# Uzycie: sudo bash nadaj-administratora.sh <adres> [uzytkownik|administrator]
set -euo pipefail
ADRES="${1:?podaj adres poczty konta}"; ROLA="${2:-administrator}"
case "$ROLA" in uzytkownik|administrator) ;; *) echo "rola: uzytkownik albo administrator"; exit 1;; esac
BAZA=/var/lib/danaco-lex-konta/konta.db
N=$(sudo -u danaco-lex-accounts python3 - "$ADRES" "$ROLA" <<'PY'
import sqlite3, sys
c = sqlite3.connect("/var/lib/danaco-lex-konta/konta.db", timeout=30)
c.execute("PRAGMA busy_timeout=20000")
n = c.execute("UPDATE uzytkownicy SET rola=? WHERE email=? AND usunieto IS NULL", (sys.argv[2], sys.argv[1].lower())).rowcount
c.execute("INSERT INTO dziennik(kiedy, rodzaj, uzytkownik_id, szczegoly) VALUES (datetime('now'), 'rola_zmieniona', (SELECT id FROM uzytkownicy WHERE email=?), ?)", (sys.argv[1].lower(), '{"rola": "%s"}' % sys.argv[2]))
c.commit(); print(n)
PY
)
[ "$N" = "1" ] && echo "rola $ROLA nadana: $ADRES" || { echo "brak takiego konta: $ADRES"; exit 2; }

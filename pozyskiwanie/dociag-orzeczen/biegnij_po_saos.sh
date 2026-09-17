#!/bin/bash
# Drugi kanal SN rusza dopiero po biegu SAOS. Czekamy na slad w dzienniku,
# nie na numer procesu: numer bywa mylacy, bo w wierszu polecen powlok
# pomocniczych stoi ta sama nazwa skryptu, a setsid tworzy proces posredni.
set -u
PROJEKT=/danaco/projekty/danaco-lex
PYTHON=/danaco/programy/srodowiska/lex/bin/python
DZIENNIK="$PROJEKT/dzienniki/orzeczenia-saos-braki.log"

until grep -q 'wyciag-starej-bazy-SN KONIEC' "$DZIENNIK"; do
	sleep 30
done

GRUPA=wyciag-starej-bazy-SN "$PYTHON" \
	"$PROJEKT/pozyskiwanie/dociag-orzeczen/pobierz_sn_braki.py"
"$PYTHON" "$PROJEKT/pozyskiwanie/dociag-orzeczen/zbierz_wynik.py"

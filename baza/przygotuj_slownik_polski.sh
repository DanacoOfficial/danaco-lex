#!/bin/bash
# ---------------------------------------------------------------------------
# danaco-lex — słownik polszczyzny dla wyszukiwania pełnotekstowego.
# Źródło ustaleń: dokumentacja/PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 3.2
#
# Bierze Hunspella pl_PL z systemu, przekłada go na UTF-8, usuwa regułę
# przedrostka `PFX b` (przedrostek „nie") i kładzie w katalogu tsearch_data
# serwera. Poprawka jest konieczna: bez niej „czyn dozwolony" trafia na
# zapytanie „czyn niedozwolony" — pomiar z projektu.
#
# Lista wyrazów pomijanych świadomie NIE zawiera „nie", „lub", „albo",
# „oraz", „ani", „i", „bez", „jeżeli" ani „niż" — w tekście ustawy to
# operatory o skutku prawnym, nie wypełniacze.
# ---------------------------------------------------------------------------
set -euo pipefail

PG=/danaco/programy/postgresql-18
TS="$PG/usr/share/postgresql/18/tsearch_data"
ZRODLO=/usr/share/hunspell
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

for plik in "$ZRODLO/pl_PL.aff" "$ZRODLO/pl_PL.dic"; do
  [[ -f "$plik" ]] || { echo "ODMOWA — brak $plik (pakiet hunspell-pl)" >&2; exit 1; }
done

mkdir -p "$TS"

# --- plik afiksów: ISO-8859-2 → UTF-8, bez reguły PFX b ---------------------
iconv -f ISO8859-2 -t UTF-8 "$ZRODLO/pl_PL.aff" \
  | sed -e 's/^SET ISO8859-2$/SET UTF-8/' -e '/^PFX b /d' \
  > "$TS/pl_pl.affix"

if grep -q '^PFX b ' "$TS/pl_pl.affix"; then
  echo "BŁĄD — reguła PFX b została w pliku afiksów" >&2
  exit 1
fi

# --- słownik: ISO-8859-2 → UTF-8 -------------------------------------------
iconv -f ISO8859-2 -t UTF-8 "$ZRODLO/pl_PL.dic" > "$TS/pl_pl.dict"

# --- wyrazy pomijane --------------------------------------------------------
cp "$REPO/baza/konfiguracja/polski.stop" "$TS/polski.stop"

chmod 644 "$TS/pl_pl.affix" "$TS/pl_pl.dict" "$TS/polski.stop"

printf 'afiksy: %s reguł\nsłownik: %s haseł\npomijane: %s wyrazów\n' \
  "$(grep -c '^[PS]FX' "$TS/pl_pl.affix")" \
  "$(wc -l < "$TS/pl_pl.dict")" \
  "$(wc -l < "$TS/polski.stop")"

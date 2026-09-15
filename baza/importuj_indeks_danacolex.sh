#!/bin/bash
# ---------------------------------------------------------------------------
# danaco-lex — import gotowego rejestru numerów DanacoLex do wspolne.indeks.
# Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 4.2 i 10;
#                 dokumentacja/STAN-BUDOWY.md — numery policzone bez bazy.
#
# Plik `zrodla/wyciag/indeks-danacolex.tsv` powstał ze skryptu
# baza/segmentacja/rejestr_danacolex.py i ma kolejność powtarzalną, więc numery
# są te same, co z sekwencji. Etap 10 nie liczy ich od nowa.
#
# Całość w jednej transakcji: TRUNCATE, COPY, ustawienie sekwencji.
# Bez ustawienia sekwencji kolejne nadania zderzyłyby się z numerami
# zaimportowanymi.
# ---------------------------------------------------------------------------
set -euo pipefail

PG=/danaco/programy/postgresql-18
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TSV="$REPO/zrodla/wyciag/indeks-danacolex.tsv"
METRYKA="$REPO/zrodla/wyciag/METRYKA-indeks-danacolex.json"

export PATH="$PG/bin:$PATH"
export LD_LIBRARY_PATH="$PG/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PGHOST=127.0.0.1 PGPORT=5432 PGUSER=lex_budowa

for plik in "$TSV" "$METRYKA"; do
  [[ -s "$plik" ]] || { echo "ODMOWA STARTU — brak $plik" >&2; exit 1; }
done

# Ten skrypt zakłada pustą bazę bytów: robi TRUNCATE całego rejestru.
# Gdy tablice bytów są już wczytane, TRUNCATE nie przejdzie przez więzy obce
# (sześć tablic wskazuje `wspolne.indeks`), a z CASCADE wyczyściłby bazę.
# Skasowałby też zmiany wprowadzone w rejestrze po imporcie — m.in. wycofanie
# numerów wstrzymanym autotezom (decyzja 35) i przeliczone adresy jednostek.
# Naprawy na wczytanej bazie robi się punktowo: `baza/napraw_adresy_jednostek.py`.
BYTOW=$(psql -X -Atc "SELECT count(*) FROM akty.akt" 2>/dev/null || echo 0)
if [[ "${BYTOW:-0}" -gt 0 && "${WYMUS_IMPORT:-}" != "tak" ]]; then
  echo "ODMOWA STARTU — akty.akt ma $BYTOW wierszy, baza bytów jest wczytana." >&2
  echo "TRUNCATE wspolne.indeks zniszczyłby wczytaną bazę. Napraw punktowo." >&2
  echo "Świadome wymuszenie: WYMUS_IMPORT=tak $0" >&2
  exit 1
fi

OSTATNI=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['ostatni_nadany'])" "$METRYKA")
BYTOW=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['bytow'])" "$METRYKA")

echo "import $BYTOW numerów; sekwencja stanie na $((OSTATNI + 1))"

psql -v ON_ERROR_STOP=1 -X -q -d lex <<SQL
BEGIN;

SELECT wspolne.bieg_start('rejestr-danacolex', 'baza/importuj_indeks_danacolex.sh') AS bieg \gset

TRUNCATE wspolne.indeks;

\copy wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly) FROM '$TSV' WITH (FORMAT csv, DELIMITER E'\t', HEADER true, QUOTE E'\b')

SELECT setval('wspolne.danacolex_nr_seq', $OSTATNI, true);

DO \$\$
DECLARE v_ile bigint;
BEGIN
  SELECT count(*) INTO v_ile FROM wspolne.indeks;
  IF v_ile <> $BYTOW THEN
    RAISE EXCEPTION 'Wczytano % wierszy, metryka mówi o %', v_ile, $BYTOW;
  END IF;
  RAISE NOTICE 'wspolne.indeks: % numerów', v_ile;
END \$\$;

SELECT wspolne.bieg_koniec(:bieg, 'ok', $BYTOW, (SELECT count(*) FROM wspolne.indeks), 0,
                           jsonb_build_object('zrodlo', '$TSV', 'ostatni_nadany', $OSTATNI));

COMMIT;
SQL

psql -X -d lex -c "SELECT rodzaj, count(*) FROM wspolne.indeks GROUP BY rodzaj ORDER BY 2 DESC;"
psql -X -d lex -Atc "SELECT 'próba: ' || etykieta FROM wspolne.indeks ORDER BY nr LIMIT 1;"

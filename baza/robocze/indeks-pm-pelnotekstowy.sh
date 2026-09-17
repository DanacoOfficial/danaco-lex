#!/usr/bin/env bash
# Indeks pelnotekstowy jednostek prawa miejscowego — 31,2 mln wierszy.
#
# Bez niego tor pelnotekstowy liczy to_tsvector w locie przy kazdym pytaniu
# i zajmuje wszystkie watki uslugi na kilkadziesiat minut (17.09.2026 usluga
# stanela w ten sposob na 35 minut). Indeks jest **wyrazeniowy**, nie na
# kolumnie generowanej: kolumna wymusilaby przepisanie tabeli i zamkniecie jej
# na kilkadziesiat minut, czego na zywej bazie robic nie wolno.
#
# Wyrazenie musi byc **dokladnie takie samo** jak w zapytaniu uslugi, inaczej
# planista indeksu nie uzyje: to_tsvector('polski', left(tekst, 200000)).
set -u
export PGHOST=127.0.0.1 PGDATABASE=lex PGUSER=lex_budowa
source /danaco/programy/postgresql-18/srodowisko.sh
PSQL=psql

echo "$(date -Is) start budowy indeksu"
# Dwa osobne polecenia: psql zlepia wiele polecen w jedna transakcje,
# a CREATE INDEX CONCURRENTLY w transakcji dziala odmowa.
$PSQL -v ON_ERROR_STOP=1 -c "ALTER ROLE lex_budowa SET maintenance_work_mem = '2GB'"
$PSQL -v ON_ERROR_STOP=1 -c "CREATE INDEX CONCURRENTLY IF NOT EXISTS jednostka_miejscowa_tekst_gin
      ON prawo_miejscowe_budowa.jednostka_redakcyjna
   USING gin (to_tsvector('polski', left(tekst, 200000)))" && echo "$(date -Is) indeks zbudowany"

# Indeks zbudowany rownolegle bywa niewazny, gdy w trakcie zerwie sie sesja.
# Sprawdzamy i przy niepowodzeniu zdejmujemy, zeby nastepny bieg zaczal czysto.
$PSQL -tA -c "SELECT indisvalid FROM pg_index
               WHERE indexrelid = 'prawo_miejscowe_budowa.jednostka_miejscowa_tekst_gin'::regclass"
$PSQL -c "ANALYZE prawo_miejscowe_budowa.jednostka_redakcyjna"
echo "$(date -Is) koniec"

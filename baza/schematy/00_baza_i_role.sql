-- ---------------------------------------------------------------------------
-- danaco-lex · 00 · baza i role
-- Uruchamiane w bazie `postgres` rolą nadrzędną (lex_budowa).
-- Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 3.1
--
-- Hasło roli lex_odczyt podstawia skrypt zakładający przez zmienną :haslo_odczyt.
-- W repozytorium haseł nie ma — leżą w /danaco-server/danaco-projects/danaco-lex/bazy-danych/sekrety/.
-- ---------------------------------------------------------------------------

-- Rola odczytu dla usługi zapytań (rozdz. 13). Bez prawa zapisu.
SELECT format('CREATE ROLE lex_odczyt LOGIN PASSWORD %L', :'haslo_odczyt')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lex_odczyt')
\gexec

ALTER ROLE lex_odczyt SET default_transaction_read_only = on;

-- Jedna baza dla całości: lex.
SELECT 'CREATE DATABASE lex OWNER lex_budowa ENCODING ''UTF8'''
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'lex')
\gexec

COMMENT ON DATABASE lex IS
  'danaco-lex — jedna baza całej biblioteki prawa: akty, orzecznictwo, piśmiennictwo, repozytorium.';

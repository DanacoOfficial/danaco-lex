-- ---------------------------------------------------------------------------
-- danaco-lex · 01 · rozszerzenia
-- Uruchamiane w bazie `lex`.
-- Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 3.1 — dziesięć rozszerzeń.
-- Wszystkie idą do `public`, żeby operatory i typy były widoczne bez zmiany
-- ścieżki wyszukiwania w każdym ładowaczu.
-- ---------------------------------------------------------------------------

CREATE EXTENSION IF NOT EXISTS btree_gist          SCHEMA public;  -- EXCLUDE na zakresach dat
CREATE EXTENSION IF NOT EXISTS btree_gin           SCHEMA public;  -- indeks mieszany: tekst + atrybut
CREATE EXTENSION IF NOT EXISTS pg_trgm             SCHEMA public;  -- podobieństwo sygnatur i nazw
CREATE EXTENSION IF NOT EXISTS unaccent            SCHEMA public;  -- zapytania bez znaków diakrytycznych
CREATE EXTENSION IF NOT EXISTS ltree               SCHEMA public;  -- ścieżki jednostek redakcyjnych i drzew
CREATE EXTENSION IF NOT EXISTS intarray            SCHEMA public;  -- działania na wykazach identyfikatorów
CREATE EXTENSION IF NOT EXISTS pgcrypto            SCHEMA public;  -- skróty i sumy kontrolne treści
CREATE EXTENSION IF NOT EXISTS pg_stat_statements  SCHEMA public;  -- pomiar zapytań
CREATE EXTENSION IF NOT EXISTS bloom               SCHEMA public;  -- indeks wielokolumnowy dla przekrojów
CREATE EXTENSION IF NOT EXISTS citext              SCHEMA public;  -- sygnatury bez rozróżnienia wielkości liter

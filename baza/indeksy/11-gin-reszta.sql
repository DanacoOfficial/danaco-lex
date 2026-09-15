-- Rozdz. 11 — indeksy, które pierwszy bieg `11-gin.sql` pominął, bo przerwał się
-- na `akt_tekst_tsv` (dokument dłuższy niż 1 048 575 B nie mieści się w tsvector).
-- `CONCURRENTLY`: tabele są już produkcyjne i piszą do nich inne etapy.
\timing on
SET maintenance_work_mem = '2GB';
SET statement_timeout = 0;

CREATE INDEX CONCURRENTLY IF NOT EXISTS akt_tekst_tsv
  ON akty.akt_tekst USING gin (to_tsvector('polski', left(tekst, 1000000)));

CREATE INDEX CONCURRENTLY IF NOT EXISTS akt_tytul_tsv
  ON akty.akt USING gin (to_tsvector('polski', tytul || ' ' || coalesce(nazwa_potoczna,'')));

CREATE INDEX CONCURRENTLY IF NOT EXISTS jednostka_tytul_tsv
  ON akty.jednostka USING gin (to_tsvector('polski', coalesce(tytul,'')));

CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX CONCURRENTLY IF NOT EXISTS orzeczenie_sygnatura_trgm
  ON orzecznictwo.orzeczenie USING gin (sygnatura_norm gin_trgm_ops);

ANALYZE akty.akt_tekst;
ANALYZE akty.akt;
ANALYZE akty.jednostka;

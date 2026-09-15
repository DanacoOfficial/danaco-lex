-- Rozdz. 11, druga część: kolumna `tsv` tam, gdzie liczy się **ranking**.
--
-- Indeks po wyrażeniu (`11-gin.sql`) wystarcza do pytania „czy pasuje”, ale nie
-- do pytania „jak dobrze pasuje”: `ts_rank_cd` musi dostać tsvector, więc przy
-- indeksie wyrażeniowym PostgreSQL rozbiera tekst drugi raz, w czasie zapytania.
-- Pomiar: ranking 2 000 brzmień zajmował 7,3 s.
--
-- Kolumna GENERATED STORED przepisuje tabelę pod wyłącznym zamkiem. Na
-- `akty.brzmienie` (843 MB) trwało to ~15 minut przy obciążonej maszynie
-- i przez ten czas usługa zapytań nie mogła czytać brzmień. Dlatego:
--
-- * kolumna powstaje **tylko na brzmieniach** — po nich porządkuje tor
--   pełnotekstowy;
-- * `pismiennictwo.teza` jej **nie dostaje**: tezy dochodzą do wyniku przy
--   orzeczeniu (`zlozenie.tezy`), nie jako trafienia rankingowane, a przepisanie
--   2 GB tabeli zamknęłoby tezy dla usługi na dłużej niż brzmienia;
-- * indeks nad kolumną budujemy `CONCURRENTLY`, żeby nie blokować zapisu.

\timing on
SET maintenance_work_mem = '4GB';
SET max_parallel_maintenance_workers = 8;
SET statement_timeout = 0;

ALTER TABLE akty.brzmienie
  ADD COLUMN IF NOT EXISTS tsv tsvector
  GENERATED ALWAYS AS (to_tsvector('polski', tekst)) STORED;

CREATE INDEX CONCURRENTLY IF NOT EXISTS brzmienie_tsv_kol
  ON akty.brzmienie USING gin (tsv);

-- indeks wyrażeniowy staje się zbędny, gdy stoi indeks nad kolumną
DROP INDEX CONCURRENTLY IF EXISTS akty.brzmienie_tsv;

ANALYZE akty.brzmienie;

SELECT indexrelid::regclass AS indeks,
       pg_size_pretty(pg_relation_size(indexrelid)) AS rozmiar
  FROM pg_index
 WHERE indexrelid::regclass::text LIKE '%tsv%'
 ORDER BY pg_relation_size(indexrelid) DESC;

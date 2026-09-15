-- Rozdz. 11, druga część: kolumna `tsv` tam, gdzie liczy się **ranking**.
--
-- Indeks po wyrażeniu (`11-gin.sql`) wystarcza do pytania „czy pasuje”, ale nie
-- do pytania „jak dobrze pasuje”: `ts_rank_cd` musi dostać tsvector, więc przy
-- indeksie wyrażeniowym PostgreSQL rozbiera tekst drugi raz, w czasie zapytania.
-- Pomiar: ranking 2 000 brzmień zajmował 7,3 s — tyle, co nic dla wyszukiwarki.
--
-- Kolumna GENERATED STORED przepisuje tabelę, i dlatego **nie** zakładamy jej
-- wszędzie: tylko na brzmieniach (922 MB tekstu) i tezach (1,98 GB), po których
-- wyniki się porządkuje. Pełne teksty aktów (1,26 GB) zostają przy indeksie
-- wyrażeniowym — tam pytamy „czy pasuje”, a porządkuje co innego.
--
-- Treści orzeczeń w bazie nie ma (luka N6), więc największa tabela planu
-- nie jest tu ruszana.

\timing on
SET maintenance_work_mem = '4GB';
SET max_parallel_maintenance_workers = 8;
SET statement_timeout = 0;

ALTER TABLE akty.brzmienie
  ADD COLUMN IF NOT EXISTS tsv tsvector
  GENERATED ALWAYS AS (to_tsvector('polski', tekst)) STORED;

ALTER TABLE pismiennictwo.teza
  ADD COLUMN IF NOT EXISTS tsv tsvector
  GENERATED ALWAYS AS (to_tsvector('polski', teza)) STORED;

CREATE INDEX IF NOT EXISTS brzmienie_tsv_kol ON akty.brzmienie USING gin (tsv);
CREATE INDEX IF NOT EXISTS teza_tsv_kol ON pismiennictwo.teza USING gin (tsv);

DROP INDEX IF EXISTS akty.brzmienie_tsv;
DROP INDEX IF EXISTS pismiennictwo.teza_tsv;

ANALYZE akty.brzmienie;
ANALYZE pismiennictwo.teza;

SELECT indexrelid::regclass AS indeks,
       pg_size_pretty(pg_relation_size(indexrelid)) AS rozmiar
  FROM pg_index
 WHERE indexrelid::regclass::text LIKE '%tsv%'
 ORDER BY pg_relation_size(indexrelid) DESC;

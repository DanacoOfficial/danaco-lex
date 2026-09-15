-- Rozdz. 11 — indeksy GIN nad `tsv`. Budowane na końcu, na tabelach już pełnych
-- i z wypełnioną kolumną: budowa na pustej tabeli i dopisywanie do niej jest
-- wielokrotnie wolniejsze (plan 11, zdanie otwierające rozdział).
--
-- Plan przewiduje 7,6 GB na GIN treści orzeczeń (0,1684 B na znak × 45,3 mld znaków).
-- Rzeczywistą objętość wypisuje buduj_indeksy.py po budowie.

SET maintenance_work_mem = '4GB';
SET max_parallel_maintenance_workers = 8;

CREATE INDEX IF NOT EXISTS orzeczenie_tsv ON orzecznictwo.orzeczenie USING gin (tsv);
CREATE INDEX IF NOT EXISTS brzmienie_tsv  ON akty.brzmienie          USING gin (tsv);
CREATE INDEX IF NOT EXISTS teza_tsv       ON pismiennictwo.teza      USING gin (tsv);
CREATE INDEX IF NOT EXISTS autoteza_tsv   ON pismiennictwo.autoteza  USING gin (tsv);
CREATE INDEX IF NOT EXISTS komentarz_tsv  ON pismiennictwo.komentarz USING gin (tsv);
CREATE INDEX IF NOT EXISTS linia_tsv      ON pismiennictwo.linia     USING gin (tsv);

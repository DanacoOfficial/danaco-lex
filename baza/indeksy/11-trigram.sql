-- Rozdz. 11 — podobieństwo trigramowe. Tytuł aktu i nazwa sądu wpisywane z pamięci,
-- sygnatura bywa niepełna albo z literówką (projekt architektury 5.3).

SET maintenance_work_mem = '4GB';

CREATE INDEX IF NOT EXISTS akt_tytul_trgm
  ON akty.akt USING gin (tytul gin_trgm_ops);
CREATE INDEX IF NOT EXISTS sad_nazwa_trgm
  ON wspolne.sad USING gin (nazwa gin_trgm_ops);
CREATE INDEX IF NOT EXISTS orzeczenie_sygnatura_trgm
  ON orzecznictwo.orzeczenie USING gin (sygnatura_norm gin_trgm_ops);

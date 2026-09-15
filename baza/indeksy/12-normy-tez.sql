-- Indeksy warstwy 1 (etap 2). Wyłącznie CONCURRENTLY — usługa produkcyjna 8713 pracuje.
-- Uruchamiać poza transakcją, każde polecenie osobno.
CREATE INDEX CONCURRENTLY IF NOT EXISTS norma_tezy_jedn_warstwa1_idx
  ON pismiennictwo.norma_tezy_jednostka (jednostka_id) WHERE do_warstwy_1;
CREATE INDEX CONCURRENTLY IF NOT EXISTS norma_tezy_jedn_norma_idx
  ON pismiennictwo.norma_tezy_jednostka (norma_tezy_id);
CREATE INDEX CONCURRENTLY IF NOT EXISTS norma_tezy_orzeczenie_idx
  ON pismiennictwo.norma_tezy (orzeczenie_nr);
CREATE INDEX CONCURRENTLY IF NOT EXISTS norma_tezy_teza_id_idx
  ON pismiennictwo.norma_tezy (teza_id) WHERE teza_id IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS norma_tezy_autoteza_id_idx
  ON pismiennictwo.norma_tezy (autoteza_id) WHERE autoteza_id IS NOT NULL;

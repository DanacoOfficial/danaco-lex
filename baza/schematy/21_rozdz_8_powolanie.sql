-- Rozdz. 8.2 — powiązania orzeczenie–przepis (powołania).
-- Źródło: zrodla/03-orzecznictwo/naprawy/N14-v1/powiazania-v2 (przepięte, 15 414 678),
-- klucz obcy orzeczenia to STARE `id`, odwzorowane przez zrodla/03-orzecznictwo/mapa-id-danaco.tsv.

CREATE TABLE IF NOT EXISTS orzecznictwo.powolanie (
  orzeczenie_nr bigint  NOT NULL REFERENCES orzecznictwo.orzeczenie(nr) ON DELETE CASCADE,
  jednostka_id  bigint  NOT NULL REFERENCES akty.jednostka(id),
  zrodlo        text    NOT NULL DEFAULT '',
  pewnosc       numeric(3,2),
  powolan       integer NOT NULL DEFAULT 1,
  PRIMARY KEY (orzeczenie_nr, jednostka_id, zrodlo)
);
COMMENT ON TABLE orzecznictwo.powolanie IS
  'Powołanie przepisu w orzeczeniu. Jednostka wiązana kluczem naturalnym '
  '(akt.eli, jednostka.numer_kanon) przez indeks baza/dane-posrednie/jednostka_klucz.tsv; '
  'orzeczenie — numerem DanacoLex z mapy stare id → danaco_id.';

CREATE INDEX IF NOT EXISTS powolanie_jednostka_idx ON orzecznictwo.powolanie (jednostka_id);

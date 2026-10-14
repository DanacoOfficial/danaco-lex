-- ---------------------------------------------------------------------------
-- danaco-lex · 30 · słownik aliasów skrótów aktów
-- Uruchamiane w bazie `lex`.
-- Zadanie: rozbiór zapytania ma rozpoznawać wszystkie formy tej samej nazwy
-- aktu — „KC", „k.c.", „kc", „kodeks cywilny", „kodeksu cywilnego" — i
-- sprowadzać je do jednego akt_id.
--
-- Tabela jest DODATKOWA (additive). Nie rusza `akty.akt` ani żadnej istniejącej
-- tabeli. `akty.akt.skrot` trzyma najwyżej jedną postać skrótu na akt; ta
-- tabela rozwija ją w rodzinę wariantów pisowni i odmiany.
--
-- To słownik toru ROZBIORU zapytania, nie wektor. Model wektorowy nie wie, że
-- „KC" = „kodeks cywilny" (skrót to dla niego przypadkowe litery), więc
-- rozpoznanie form musi iść przez dopasowanie słownikowe, zanim zapytanie
-- pójdzie na tor wektorowy.
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS wspolne.alias_skrotu (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id       bigint NOT NULL REFERENCES akty.akt(id) ON DELETE CASCADE,
  wariant      text   NOT NULL,
  wariant_norm text   NOT NULL,
  rodzaj       text   NOT NULL,
  zrodlo       text   NOT NULL,
  CONSTRAINT alias_skrotu_rodzaj_check CHECK (rodzaj = ANY (ARRAY[
    'skrot-wersalik'::text,
    'skrot-kropki'::text,
    'nazwa-mianownik'::text,
    'nazwa-odmiana'::text
  ])),
  CONSTRAINT alias_skrotu_akt_wariant_norm UNIQUE (akt_id, wariant_norm)
);
COMMENT ON TABLE  wspolne.alias_skrotu IS 'Warianty pisowni i odmiany skrótu oraz nazwy aktu → akt_id. Słownik toru rozbioru zapytania, nie wektor. Additive, generowany z akty.akt.skrot i nazwa_potoczna.';
COMMENT ON COLUMN wspolne.alias_skrotu.wariant      IS 'Postać, jak ją pisze prawnik: „KC", „k.c.", „kodeksu cywilnego".';
COMMENT ON COLUMN wspolne.alias_skrotu.wariant_norm IS 'Klucz porównawczy: małe litery, bez diakrytyków, bez kropek i spacji. Zgodny z uslugi.zapytania.skroty.klucz.';
COMMENT ON COLUMN wspolne.alias_skrotu.rodzaj       IS 'skrot-wersalik | skrot-kropki | nazwa-mianownik | nazwa-odmiana.';
COMMENT ON COLUMN wspolne.alias_skrotu.zrodlo       IS 'Skąd wariant: akt-skrot | akt-nazwa-potoczna | generator-fleksja.';

-- Wyszukiwanie w torze rozbioru idzie po znormalizowanym kluczu.
CREATE INDEX IF NOT EXISTS alias_skrotu_norm_idx ON wspolne.alias_skrotu (wariant_norm);
CREATE INDEX IF NOT EXISTS alias_skrotu_akt_idx  ON wspolne.alias_skrotu (akt_id);

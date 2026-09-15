-- ---------------------------------------------------------------------------
-- danaco-lex · 03 · rejestr numerów DanacoLex
-- Uruchamiane w bazie `lex`.
-- Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 4.2
--
-- Numer jest jedyną tożsamością bytu na zewnątrz: w wynikach agenta,
-- w adresie repozytorium, w aktach spraw klientów.
-- Postać wyświetlana generuje baza — nigdy nie składa jej kod usługi.
-- ---------------------------------------------------------------------------

CREATE SEQUENCE IF NOT EXISTS wspolne.danacolex_nr_seq
  AS bigint START WITH 170512181 INCREMENT BY 1 NO CYCLE;

COMMENT ON SEQUENCE wspolne.danacolex_nr_seq IS
  'Numery nadawane w rozdz. 10. Start powyżej najwyższego numeru zastanego (170 020 553), żeby nie nadpisać danaco_id orzeczeń z wykazu v4.';

CREATE TABLE IF NOT EXISTS wspolne.indeks (
  nr            bigint PRIMARY KEY
                CHECK (nr BETWEEN 100001 AND 9999999999),
  rodzaj        text   NOT NULL
                CHECK (rodzaj IN ('orzeczenie','akt','jednostka','teza','autoteza',
                                  'linia','komentarz')),
  schemat       text   NOT NULL,
  tabela        text   NOT NULL,
  klucz         bigint NOT NULL,
  adres_trwaly  text   NOT NULL UNIQUE,
  etykieta      text   GENERATED ALWAYS AS
                ('[DanacoLex nr ' || lpad(nr::text, 10, '0') || ']') STORED,
  nadano        timestamptz NOT NULL DEFAULT now(),
  UNIQUE (schemat, tabela, klucz)
);

COMMENT ON TABLE  wspolne.indeks IS 'Jeden rejestr dla całej bazy. Rozwiązanie numeru: SELECT schemat, tabela, klucz FROM wspolne.indeks WHERE nr = :nr.';
COMMENT ON COLUMN wspolne.indeks.nr           IS 'Numer DanacoLex. Orzeczenia zachowują danaco_id z wykazu v4 (100 001 – 170 020 553); pozostałe byty biorą numer z wspolne.danacolex_nr_seq.';
COMMENT ON COLUMN wspolne.indeks.etykieta     IS 'Postać wyświetlana, np. [DanacoLex nr 0000922791] — dziesięć cyfr z zerami wiodącymi, generowana przez bazę.';
COMMENT ON COLUMN wspolne.indeks.adres_trwaly IS 'Adres trwały bytu w repozytorium; jednoznaczny w całej bazie.';

CREATE INDEX IF NOT EXISTS indeks_rodzaj_idx   ON wspolne.indeks (rodzaj);
CREATE INDEX IF NOT EXISTS indeks_etykieta_idx ON wspolne.indeks (etykieta);

-- --- nadawanie i rozwiązywanie numerów -------------------------------------
-- Kod usługi woła te funkcje; nie składa numeru ani etykiety samodzielnie.

CREATE OR REPLACE FUNCTION wspolne.nadaj_nr(
  p_rodzaj       text,
  p_schemat      text,
  p_tabela       text,
  p_klucz        bigint,
  p_adres_trwaly text
) RETURNS bigint
LANGUAGE plpgsql AS $$
DECLARE
  v_nr bigint;
BEGIN
  SELECT nr INTO v_nr FROM wspolne.indeks
   WHERE schemat = p_schemat AND tabela = p_tabela AND klucz = p_klucz;
  IF FOUND THEN
    RETURN v_nr;
  END IF;

  v_nr := nextval('wspolne.danacolex_nr_seq');
  INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
  VALUES (v_nr, p_rodzaj, p_schemat, p_tabela, p_klucz, p_adres_trwaly);
  RETURN v_nr;
END;
$$;

COMMENT ON FUNCTION wspolne.nadaj_nr IS 'Nadaje numer z sekwencji albo zwraca już nadany dla tej samej trójki (schemat, tabela, klucz).';

-- Numer zastany — orzeczenia z wykazu v4 wchodzą ze swoim danaco_id.
CREATE OR REPLACE FUNCTION wspolne.wpisz_nr_zastany(
  p_nr           bigint,
  p_rodzaj       text,
  p_schemat      text,
  p_tabela       text,
  p_klucz        bigint,
  p_adres_trwaly text
) RETURNS bigint
LANGUAGE sql AS $$
  INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
  VALUES (p_nr, p_rodzaj, p_schemat, p_tabela, p_klucz, p_adres_trwaly)
  ON CONFLICT (nr) DO NOTHING
  RETURNING nr;
$$;

COMMENT ON FUNCTION wspolne.wpisz_nr_zastany IS 'Wpisuje numer zastany (danaco_id orzeczenia) bez sięgania po sekwencję.';

CREATE OR REPLACE FUNCTION wspolne.etykieta_nr(p_nr bigint)
RETURNS text
LANGUAGE sql IMMUTABLE STRICT AS $$
  SELECT '[DanacoLex nr ' || lpad(p_nr::text, 10, '0') || ']';
$$;

COMMENT ON FUNCTION wspolne.etykieta_nr IS 'Postać wyświetlana numeru dla bytu jeszcze niewpisanego do rejestru.';

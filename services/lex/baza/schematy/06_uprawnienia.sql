-- ---------------------------------------------------------------------------
-- danaco-lex · 06 · uprawnienia
-- Uruchamiane w bazie `lex`.
-- Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 3.1
--
-- lex_budowa  — właściciel, pisze wszystko.
-- lex_odczyt  — usługa zapytań (rozdz. 13), wyłącznie odczyt.
-- ---------------------------------------------------------------------------

REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO lex_odczyt;

DO $$
DECLARE s text;
BEGIN
  FOREACH s IN ARRAY ARRAY['wspolne','akty','orzecznictwo','pismiennictwo',
                           'repozytorium','orzecznictwo_budowa',
                           'interpretacje','instytucje']
  LOOP
    EXECUTE format('GRANT USAGE ON SCHEMA %I TO lex_odczyt', s);
    EXECUTE format('GRANT SELECT ON ALL TABLES IN SCHEMA %I TO lex_odczyt', s);
    EXECUTE format('GRANT SELECT ON ALL SEQUENCES IN SCHEMA %I TO lex_odczyt', s);
    EXECUTE format('ALTER DEFAULT PRIVILEGES FOR ROLE lex_budowa IN SCHEMA %I '
                   'GRANT SELECT ON TABLES TO lex_odczyt', s);
    EXECUTE format('ALTER DEFAULT PRIVILEGES FOR ROLE lex_budowa IN SCHEMA %I '
                   'GRANT SELECT ON SEQUENCES TO lex_odczyt', s);
  END LOOP;
END $$;

-- Ścieżka wyszukiwania ładowaczy: schematy wspólne i dziedzinowe, na końcu public
-- (tam mieszkają operatory rozszerzeń).
ALTER DATABASE lex SET search_path =
  wspolne, akty, orzecznictwo, pismiennictwo, repozytorium, public;

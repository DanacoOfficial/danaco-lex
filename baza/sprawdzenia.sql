-- ---------------------------------------------------------------------------
-- danaco-lex — sprawdzenia etapu rozdz. 3–4.
-- Każde sprawdzenie albo przechodzi, albo przerywa skrypt wyjątkiem.
-- ---------------------------------------------------------------------------
\set ON_ERROR_STOP on

-- 3.1 — SELECT version() zwraca 18
DO $$
BEGIN
  IF current_setting('server_version_num')::int < 180000 THEN
    RAISE EXCEPTION 'Oczekiwano PostgreSQL 18, jest %', version();
  END IF;
  RAISE NOTICE 'wersja serwera: %', current_setting('server_version');
END $$;

-- 3.1 — dziesięć rozszerzeń założonych bez błędu
DO $$
DECLARE brak text[];
BEGIN
  SELECT array_agg(e) INTO brak
    FROM unnest(ARRAY['btree_gist','btree_gin','pg_trgm','unaccent','ltree',
                      'intarray','pgcrypto','pg_stat_statements','bloom','citext']) e
   WHERE e NOT IN (SELECT extname FROM pg_extension);
  IF brak IS NOT NULL THEN
    RAISE EXCEPTION 'Brakuje rozszerzeń: %', brak;
  END IF;
  RAISE NOTICE 'rozszerzenia: 10/10';
END $$;

-- 3.1 — EXCLUDE USING gist na tabeli próbnej odrzuca nachodzące zakresy
DO $$
DECLARE zadzialalo boolean := false;
BEGIN
  CREATE TEMP TABLE probny_zakres (
    akt_id bigint NOT NULL,
    obowiazuje daterange NOT NULL,
    EXCLUDE USING gist (akt_id WITH =, obowiazuje WITH &&)
  ) ON COMMIT DROP;
  INSERT INTO probny_zakres VALUES (1, daterange('2020-01-01','2021-01-01'));
  BEGIN
    INSERT INTO probny_zakres VALUES (1, daterange('2020-06-01','2022-01-01'));
  EXCEPTION WHEN exclusion_violation THEN
    zadzialalo := true;
  END;
  IF NOT zadzialalo THEN
    RAISE EXCEPTION 'EXCLUDE USING gist nie odrzucił nachodzących zakresów';
  END IF;
  RAISE NOTICE 'EXCLUDE USING gist: nachodzące zakresy odrzucone';
END $$;

-- 3.1 — nastawy z planu
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT * FROM (VALUES
      ('shared_buffers','12GB'), ('maintenance_work_mem','4GB'),
      ('max_parallel_workers','16'), ('wal_level','replica'),
      ('listen_addresses','127.0.0.1'), ('password_encryption','scram-sha-256'),
      ('archive_mode','on')
    ) AS t(nazwa, oczekiwane)
  LOOP
    IF current_setting(r.nazwa) <> r.oczekiwane THEN
      RAISE EXCEPTION 'Nastawa % = %, oczekiwano %',
        r.nazwa, current_setting(r.nazwa), r.oczekiwane;
    END IF;
  END LOOP;
  RAISE NOTICE 'nastawy serwera zgodne z planem';
END $$;

-- 4.1 — sześć schematów budowy plus dwa puste
DO $$
DECLARE brak text[];
BEGIN
  SELECT array_agg(s) INTO brak
    FROM unnest(ARRAY['wspolne','akty','orzecznictwo','pismiennictwo',
                      'repozytorium','orzecznictwo_budowa',
                      'interpretacje','instytucje']) s
   WHERE s NOT IN (SELECT nspname FROM pg_namespace);
  IF brak IS NOT NULL THEN
    RAISE EXCEPTION 'Brakuje schematów: %', brak;
  END IF;
  RAISE NOTICE 'schematy: 6 budowy + 2 puste';
END $$;

-- 4.2 — postać wyświetlana numeru generuje baza
DO $$
DECLARE v_etykieta text;
BEGIN
  IF (SELECT last_value FROM wspolne.danacolex_nr_seq) IS NULL THEN
    RAISE EXCEPTION 'Brak sekwencji wspolne.danacolex_nr_seq';
  END IF;
  SELECT wspolne.etykieta_nr(922791) INTO v_etykieta;
  IF v_etykieta <> '[DanacoLex nr 0000922791]' THEN
    RAISE EXCEPTION 'Zła postać numeru: %', v_etykieta;
  END IF;
  RAISE NOTICE 'rejestr numerów: postać % poprawna', v_etykieta;
END $$;

-- 4.4 — kolejka ręczna nie przyjmuje pustego powodu
DO $$
DECLARE odrzucone boolean := false;
BEGIN
  BEGIN
    INSERT INTO wspolne.kolejka_reczna (etap, schemat, tabela, klucz, powod, dane)
    VALUES ('probny','wspolne','probny',1,'   ','{}'::jsonb);
  EXCEPTION WHEN check_violation THEN
    odrzucone := true;
  END;
  IF NOT odrzucone THEN
    RAISE EXCEPTION 'Kolejka ręczna przyjęła pusty powód';
  END IF;
  RAISE NOTICE 'kolejka ręczna: pusty powód odrzucony';
END $$;

-- 3.2 — słownik polszczyzny
DO $$
DECLARE v_wektor tsvector;
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_ts_config WHERE cfgname = 'polski') THEN
    RAISE EXCEPTION 'Brak konfiguracji wyszukiwania polski';
  END IF;
  IF to_tsvector('polski', 'czyn niedozwolony') @@ to_tsquery('polski', 'dozwolony') THEN
    RAISE EXCEPTION 'Zapytanie „dozwolony" trafia na „czyn niedozwolony" — reguła PFX b została w pliku afiksów';
  END IF;
  SELECT to_tsvector('polski', 'zobowiązania') INTO v_wektor;
  IF NOT (v_wektor @@ to_tsquery('polski', 'zobowiązanie')) THEN
    RAISE EXCEPTION '„zobowiązania" nie sprowadza się do tematu „zobowiązanie": %', v_wektor;
  END IF;
  RAISE NOTICE 'słownik polszczyzny: przedrostek „nie" nie skleja, temat sprowadzany poprawnie';
END $$;

-- 4.3 — stan słowników
SELECT slownik, rekordow, wersja, wczytano FROM wspolne.slownik_meta ORDER BY slownik;

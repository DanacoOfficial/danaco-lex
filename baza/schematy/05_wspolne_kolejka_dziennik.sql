-- ---------------------------------------------------------------------------
-- danaco-lex · 05 · kolejka ręczna i dziennik biegów
-- Uruchamiane w bazie `lex`.
-- Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 4.4
--
-- Zasada z projektu architektury obowiązuje w każdym etapie: pozycja bez
-- rozstrzygnięcia trafia do kolejki ręcznej z powodem, nigdy do NULL po cichu.
-- ---------------------------------------------------------------------------

CREATE TABLE IF NOT EXISTS wspolne.kolejka_reczna (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  etap        text NOT NULL,          -- nazwa etapu planu: 'przepis-glowny'
  schemat     text NOT NULL, tabela text NOT NULL, klucz bigint,
  powod       text NOT NULL,          -- jawny powód, nigdy pusty
  dane        jsonb NOT NULL,
  zgloszono   timestamptz NOT NULL DEFAULT now(),
  rozstrzygnieto timestamptz, rozstrzygniecie jsonb,
  CONSTRAINT kolejka_powod_niepusty CHECK (btrim(powod) <> '')
);

COMMENT ON TABLE  wspolne.kolejka_reczna IS 'Pozycje, których etap nie rozstrzygnął. Powód jest zawsze jawny.';
COMMENT ON COLUMN wspolne.kolejka_reczna.etap  IS 'Nazwa etapu planu, np. przepis-glowny, galaz-orzeczenia, wersja-aktu.';
COMMENT ON COLUMN wspolne.kolejka_reczna.powod IS 'Jawny powód wstrzymania; pusty łańcuch jest odrzucany więzem.';

CREATE INDEX IF NOT EXISTS kolejka_etap_idx      ON wspolne.kolejka_reczna (etap);
CREATE INDEX IF NOT EXISTS kolejka_otwarte_idx   ON wspolne.kolejka_reczna (etap, zgloszono)
                                                  WHERE rozstrzygnieto IS NULL;
CREATE INDEX IF NOT EXISTS kolejka_byt_idx       ON wspolne.kolejka_reczna (schemat, tabela, klucz);

CREATE TABLE IF NOT EXISTS wspolne.dziennik_biegow (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  etap      text NOT NULL, skrypt text NOT NULL,
  start     timestamptz NOT NULL, koniec timestamptz,
  wejscie   bigint, wyjscie bigint, odrzucone bigint,
  metryka   jsonb NOT NULL, wynik text CHECK (wynik IN ('ok','blad'))
);

COMMENT ON TABLE wspolne.dziennik_biegow IS 'Jeden wiersz na bieg ładowacza: co wczytano, ile weszło, ile wyszło, ile odrzucono i z jakim wynikiem.';

CREATE INDEX IF NOT EXISTS dziennik_etap_idx  ON wspolne.dziennik_biegow (etap, start DESC);
CREATE INDEX IF NOT EXISTS dziennik_wynik_idx ON wspolne.dziennik_biegow (wynik);

-- --- obsługa dziennika z ładowaczy -----------------------------------------

CREATE OR REPLACE FUNCTION wspolne.bieg_start(p_etap text, p_skrypt text)
RETURNS bigint
LANGUAGE sql AS $$
  INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, metryka)
  VALUES (p_etap, p_skrypt, now(), '{}'::jsonb)
  RETURNING id;
$$;

CREATE OR REPLACE FUNCTION wspolne.bieg_koniec(
  p_id        bigint,
  p_wynik     text,
  p_wejscie   bigint DEFAULT NULL,
  p_wyjscie   bigint DEFAULT NULL,
  p_odrzucone bigint DEFAULT NULL,
  p_metryka   jsonb  DEFAULT '{}'::jsonb
) RETURNS void
LANGUAGE sql AS $$
  UPDATE wspolne.dziennik_biegow
     SET koniec = now(), wynik = p_wynik, wejscie = p_wejscie,
         wyjscie = p_wyjscie, odrzucone = p_odrzucone, metryka = p_metryka
   WHERE id = p_id;
$$;

COMMENT ON FUNCTION wspolne.bieg_start  IS 'Otwiera wiersz dziennika biegów i zwraca jego identyfikator.';
COMMENT ON FUNCTION wspolne.bieg_koniec IS 'Domyka wiersz dziennika: wynik, liczby wejścia/wyjścia/odrzuceń i metryka JSON.';

-- --- widok stanu dla innych agentów ----------------------------------------
CREATE OR REPLACE VIEW wspolne.stan_budowy AS
SELECT d.etap,
       count(*)                                        AS biegow,
       max(d.start)                                    AS ostatni_start,
       count(*) FILTER (WHERE d.wynik = 'blad')        AS biegow_z_bledem,
       sum(d.wyjscie)                                  AS wierszy_wyjscia,
       (SELECT count(*) FROM wspolne.kolejka_reczna k
         WHERE k.etap = d.etap AND k.rozstrzygnieto IS NULL) AS kolejka_otwarta
  FROM wspolne.dziennik_biegow d
 GROUP BY d.etap;

COMMENT ON VIEW wspolne.stan_budowy IS 'Przekrój dla zespołu: co się liczyło, kiedy ostatnio, ile błędów i ile pozycji czeka w kolejce ręcznej.';

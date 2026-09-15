-- ATRAPA schematów na sucha próbę rozdz. 10 i 11 — NIE jest to schemat produkcyjny.
--
-- Prawdziwe schematy stawia inny agent (rozdz. 3–9 planu). Ten plik odtwarza z nich
-- tylko tyle, ile potrzeba, żeby sprawdzić kod indeksacji bez czekania na dane:
-- nazwy tabel, nazwy i typy kolumn, na których stoją indeksy rozdz. 11, oraz garść
-- wierszy pozwalających wykonać zapytania wzorcowe. Kolumny są wzięte z planu
-- (4.2, 4.4, 5.1, 5.3, 6.1, 7.1, 8.1, 9.2, 9.3) i z projektu architektury (4.1, 4.4).
--
-- Uruchamia to wyłącznie sucha_proba.py, na własnym klastrze w katalogu roboczym.

CREATE EXTENSION IF NOT EXISTS ltree;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS btree_gin;

CREATE SCHEMA IF NOT EXISTS wspolne;
CREATE SCHEMA IF NOT EXISTS akty;
CREATE SCHEMA IF NOT EXISTS orzecznictwo;
CREATE SCHEMA IF NOT EXISTS pismiennictwo;
CREATE SCHEMA IF NOT EXISTS repozytorium;

-- Słownik polszczyzny z rozdz. 3.2 stawia agent środowiska, z Hunspellem pl_PL.
-- Na sucha próbę wystarczy konfiguracja o tej nazwie — sprawdzamy składnię i plany
-- zapytań, nie jakość sprowadzania do tematu.
DO $polski$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_ts_config WHERE cfgname = 'polski') THEN
    CREATE TEXT SEARCH CONFIGURATION polski (COPY = simple);
  END IF;
END
$polski$;

-- --- wspolne (plan 4.2 i 4.4) ---------------------------------------------
CREATE SEQUENCE IF NOT EXISTS wspolne.danacolex_nr_seq
  AS bigint START WITH 170512181 INCREMENT BY 1 NO CYCLE;

CREATE TABLE IF NOT EXISTS wspolne.indeks (
  nr            bigint PRIMARY KEY CHECK (nr BETWEEN 100001 AND 9999999999),
  rodzaj        text NOT NULL CHECK (rodzaj IN ('orzeczenie','akt','jednostka','teza',
                                                'autoteza','linia','komentarz')),
  schemat       text NOT NULL,
  tabela        text NOT NULL,
  klucz         bigint NOT NULL,
  adres_trwaly  text NOT NULL UNIQUE,
  etykieta      text GENERATED ALWAYS AS ('[DanacoLex nr ' || lpad(nr::text, 10, '0') || ']') STORED,
  nadano        timestamptz NOT NULL DEFAULT now(),
  UNIQUE (schemat, tabela, klucz)
);

CREATE TABLE IF NOT EXISTS wspolne.dziennik_biegow (
  id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  etap      text NOT NULL, skrypt text NOT NULL,
  start     timestamptz NOT NULL, koniec timestamptz,
  wejscie   bigint, wyjscie bigint, odrzucone bigint,
  metryka   jsonb NOT NULL, wynik text CHECK (wynik IN ('ok','blad'))
);

CREATE TABLE IF NOT EXISTS wspolne.kolejka_reczna (
  id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  etap    text NOT NULL, schemat text NOT NULL, tabela text NOT NULL, klucz bigint,
  powod   text NOT NULL, dane jsonb NOT NULL,
  zgloszono timestamptz NOT NULL DEFAULT now(),
  rozstrzygnieto timestamptz, rozstrzygniecie jsonb
);

CREATE TABLE IF NOT EXISTS wspolne.sad (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nazwa text NOT NULL, rodzaj text NOT NULL DEFAULT 'powszechny'
);

-- --- akty (plan 5.1 i 5.3) ------------------------------------------------
CREATE TABLE IF NOT EXISTS akty.akt (
  id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  eli        text NOT NULL UNIQUE,
  publikator text NOT NULL, rok int NOT NULL, pozycja int NOT NULL,
  tytul      text NOT NULL, nazwa_potoczna text, rodzaj text NOT NULL,
  UNIQUE (publikator, rok, pozycja),
  CHECK (eli ~ '^(DU|MP)/[0-9]{4}/[0-9]+$')
);

CREATE TABLE IF NOT EXISTS akty.akt_oznaczenie (
  akt_id     bigint NOT NULL REFERENCES akty.akt(id) ON DELETE CASCADE,
  oznaczenie text NOT NULL, rodzaj text NOT NULL,
  urzedowe   boolean NOT NULL DEFAULT false,
  PRIMARY KEY (oznaczenie, rodzaj)
);

CREATE TABLE IF NOT EXISTS akty.jednostka (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id      bigint NOT NULL REFERENCES akty.akt(id) ON DELETE CASCADE,
  sciezka     ltree NOT NULL,
  oznaczenie  text NOT NULL, numer_kanon text NOT NULL, tytul text,
  poziom      text NOT NULL, pozycja int NOT NULL,
  UNIQUE (akt_id, sciezka)
);

CREATE TABLE IF NOT EXISTS akty.brzmienie (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jednostka_id bigint NOT NULL REFERENCES akty.jednostka(id) ON DELETE CASCADE,
  obowiazuje   daterange NOT NULL, tekst text NOT NULL, zrodlo text NOT NULL
);

-- --- orzecznictwo (plan 6.1 i 8.1) ----------------------------------------
CREATE TABLE IF NOT EXISTS orzecznictwo.orzeczenie (
  nr              bigint PRIMARY KEY CHECK (nr BETWEEN 100001 AND 9999999999),
  sygnatura       text NOT NULL, sygnatura_norm text NOT NULL,
  data_orzeczenia date, data_pewna boolean NOT NULL DEFAULT true,
  organ           text NOT NULL,
  sad_id          bigint REFERENCES wspolne.sad(id),
  wydzial_id      bigint, galaz text, rodzaj text,
  tresc           text, stan_tezy text NOT NULL DEFAULT 'bez-tezy',
  przepis_glowny_id bigint REFERENCES akty.jednostka(id),
  przepis_glowny_zrodlo text NOT NULL DEFAULT 'brak'
);

-- --- pismiennictwo (plan 7.1, 9.2, 9.3) -----------------------------------
CREATE TABLE IF NOT EXISTS pismiennictwo.teza (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  orzeczenie_nr bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(nr),
  postac        text NOT NULL DEFAULT 'teza', norma text, teza text NOT NULL,
  cytat         text, duplikat_do bigint
);

CREATE TABLE IF NOT EXISTS pismiennictwo.autoteza (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  orzeczenie_nr bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(nr),
  norma text, teza text NOT NULL, status text NOT NULL DEFAULT 'zaakceptowana'
);

CREATE TABLE IF NOT EXISTS pismiennictwo.linia (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  rodzaj       text NOT NULL DEFAULT 'zrodlowa',
  jednostka_id bigint REFERENCES akty.jednostka(id), tresc text NOT NULL
);

CREATE TABLE IF NOT EXISTS pismiennictwo.komentarz (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jednostka_id  bigint REFERENCES akty.jednostka(id),
  publikacja_id bigint, tresc text NOT NULL,
  stan_prawny date, licencja text
);

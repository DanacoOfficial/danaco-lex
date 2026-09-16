-- ---------------------------------------------------------------------------
-- danaco-lex · 41 · prawo Unii Europejskiej
-- Uruchamiane w bazie `lex`.
--
-- Prawodawstwo UE stoi w osobnym schemacie, nie w `akty.akt`: inny wydawca
-- (Urząd Publikacji UE), inny publikator (Dziennik Urzędowy UE), inny
-- identyfikator (CELEX) i inne życie prawne. Wspólne jest wyszukiwanie,
-- nie tabele — tak samo jak dla prawa miejscowego (plik 40).
--
-- Budowa idzie w `prawo_ue_budowa`. Wejście na produkcję to przemianowanie
-- schematu, nie przepisanie danych (CLAUDE.md, „Wejście na produkcję”):
--
--   ALTER SCHEMA prawo_ue        RENAME TO prawo_ue_pop_<data>;
--   ALTER SCHEMA prawo_ue_budowa RENAME TO prawo_ue;
--
-- Zapisy addytywne: każdy wiersz niesie `bieg`, więc bieg cofa się jednym
-- DELETE ... WHERE bieg = '…' na tabelach tego schematu.
--
-- Klucz aktu to CELEX — oznaczenie nadane przez wydawcę. Wersja skonsolidowana
-- ma własny CELEX (sektor 0 z datą konsolidacji), więc jest osobnym wierszem,
-- tak jak tekst jednolity jest osobną pozycją Dziennika Ustaw.
--
-- Klasyfikacji własnej nie ma. Rodzaj aktu to wykaz `resource-type` wydawcy,
-- przedmiot to deskryptory EuroVoc — jedno i drugie przepisane, nie wymyślone.
-- ---------------------------------------------------------------------------

SET lock_timeout = '5s';

CREATE SCHEMA IF NOT EXISTS prawo_ue_budowa AUTHORIZATION lex_budowa;

COMMENT ON SCHEMA prawo_ue_budowa IS
  'Prawo Unii Europejskiej po polsku: akty spod CELEX, ich teksty, deskryptory EuroVoc, powiązania między aktami i odesłania polskich aktów do dyrektyw. Schemat budowy; publikacja przez przemianowanie na prawo_ue.';

-- @blok: akt-ue
-- Akt prawodawstwa UE w polskiej wersji językowej. `celex` jest kluczem
-- naturalnym; `sektor` to pierwszy znak CELEX-u wedle podziału wydawcy:
--   0 wersje skonsolidowane, 1 traktaty, 2 umowy międzynarodowe,
--   3 prawodawstwo wtórne (rozporządzenia, dyrektywy, decyzje, zalecenia, opinie),
--   4 konwencje i umowy między państwami członkowskimi,
--   E akty Europejskiego Obszaru Gospodarczego.
CREATE TABLE IF NOT EXISTS prawo_ue_budowa.akt_ue (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nr             bigint,                     -- numer DanacoLex z wspolne.indeks
  celex          text        NOT NULL,
  sektor         text        NOT NULL,
  rodzaj_kod     text,                       -- resource-type wydawcy: REG, DIR, DEC, RECO, OPIN, TREATY…
  rodzaj         text,                       -- brzmienie polskie, gdy wydawca je podaje
  data_dokumentu date,
  rok            integer,
  tytul          text,
  wersja_skonsolidowana boolean NOT NULL DEFAULT false,
  data_konsolidacji date,                    -- dla sektora 0: data, na którą tekst jest ujednolicony
  plik_zrodlowy  text,                       -- ścieżka w zrodla/00-tekst-jednolity/DzUrzUE
  postac_zrodla  text,                       -- xhtml | html | pdf-wyciag
  bieg           text        NOT NULL,
  CONSTRAINT akt_ue_sektor_chk CHECK (sektor IN ('0','1','2','3','4','E'))
);

CREATE UNIQUE INDEX IF NOT EXISTS akt_ue_celex_idx ON prawo_ue_budowa.akt_ue (celex);
CREATE INDEX IF NOT EXISTS akt_ue_rodzaj_idx ON prawo_ue_budowa.akt_ue (rodzaj_kod);
CREATE INDEX IF NOT EXISTS akt_ue_rok_idx ON prawo_ue_budowa.akt_ue (rok);
CREATE INDEX IF NOT EXISTS akt_ue_bieg_idx ON prawo_ue_budowa.akt_ue (bieg);

-- @blok: tekst-aktu
-- Treść w osobnej tabeli, bo bywa wielomegabajtowa, a większość zapytań
-- katalogowych jej nie potrzebuje.
CREATE TABLE IF NOT EXISTS prawo_ue_budowa.tekst_aktu (
  akt_id         bigint      NOT NULL REFERENCES prawo_ue_budowa.akt_ue(id),
  tresc          text        NOT NULL,
  znakow         integer     NOT NULL,
  bieg           text        NOT NULL,
  PRIMARY KEY (akt_id)
);

-- @blok: deskryptor-eurovoc
-- Klasyfikacja przedmiotowa wydawcy. `pojecie` to identyfikator EuroVoc
-- (np. 5595 z http://eurovoc.europa.eu/5595) — nasza dziedzina tu nie powstaje.
CREATE TABLE IF NOT EXISTS prawo_ue_budowa.deskryptor_eurovoc (
  akt_id         bigint      NOT NULL REFERENCES prawo_ue_budowa.akt_ue(id),
  pojecie        text        NOT NULL,
  bieg           text        NOT NULL,
  PRIMARY KEY (akt_id, pojecie)
);

CREATE INDEX IF NOT EXISTS deskryptor_pojecie_idx
  ON prawo_ue_budowa.deskryptor_eurovoc (pojecie);

-- @blok: powiazanie
-- Orzeczenia predykatów CDM wydawcy: zmienia, uchyla, przyjmuje, jest podstawą,
-- jest wersją skonsolidowaną. `celex_docelowy` bywa aktem spoza naszego zbioru
-- (np. bez wersji polskiej), więc nie jest kluczem obcym.
CREATE TABLE IF NOT EXISTS prawo_ue_budowa.powiazanie_ue (
  akt_id         bigint      NOT NULL REFERENCES prawo_ue_budowa.akt_ue(id),
  predykat       text        NOT NULL,       -- np. resource_legal_repeals_resource_legal
  celex_docelowy text        NOT NULL,
  bieg           text        NOT NULL,
  PRIMARY KEY (akt_id, predykat, celex_docelowy)
);

CREATE INDEX IF NOT EXISTS powiazanie_cel_idx
  ON prawo_ue_budowa.powiazanie_ue (celex_docelowy);

-- @blok: odeslanie-polskie
-- Spięcie prawa polskiego z unijnym. Źródłem jest pole `directives` rejestru
-- ELI Sejmu — czyli deklaracja polskiego wydawcy, że akt wdraża daną dyrektywę.
-- `eli` wskazuje akt w akty.akt (np. 'DU/2018/1000'); klucza obcego nie ma,
-- bo rejestr wymienia też akty spoza naszego zbioru.
CREATE TABLE IF NOT EXISTS prawo_ue_budowa.odeslanie_polskie (
  eli            text        NOT NULL,
  celex          text        NOT NULL,
  data_dyrektywy date,
  tytul_dyrektywy text,
  bieg           text        NOT NULL,
  PRIMARY KEY (eli, celex)
);

CREATE INDEX IF NOT EXISTS odeslanie_celex_idx
  ON prawo_ue_budowa.odeslanie_polskie (celex);

GRANT USAGE ON SCHEMA prawo_ue_budowa TO lex_budowa;

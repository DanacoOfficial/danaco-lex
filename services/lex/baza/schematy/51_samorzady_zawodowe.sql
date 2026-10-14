-- ---------------------------------------------------------------------------
-- danaco-lex · 51 · akty samorządów zawodowych
--
-- Uchwały, stanowiska, apele, obwieszczenia i zarządzenia organów samorządów
-- zawodów zaufania publicznego — tych, których samorząd utworzono ustawą
-- (art. 17 ust. 1 Konstytucji). Wykaz kodów wraz z ustawą ustrojową każdego
-- samorządu stoi w `baza/naprawy/18_samorzady_wszystkie_zawody.sql`.
-- Do `akty.akt` nie
-- są dokładane: inny publikator — a ściślej jego brak, bo te samorządy nie wydają
-- dziennika urzędowego — inny organ i inny zasięg związania. Akty te wiążą
-- członków samorządu i mają delegację ustawową, więc do zasobu należą.
--
-- Budowa idzie w `samorzady_budowa`. Wejście na produkcję to przemianowanie
-- schematu, nie przepisanie danych (CLAUDE.md, „Wejście na produkcję”):
--
--   ALTER SCHEMA samorzady        RENAME TO samorzady_pop_<data>;
--   ALTER SCHEMA samorzady_budowa RENAME TO samorzady;
--
-- Zapisy addytywne: każdy wiersz niesie `bieg`, cofnięcie to jeden DELETE.
--
-- Klucz aktu to jego oznaczenie u wydawcy — samorząd, organ, kadencja, rok,
-- numer — czyli dokładnie to, co niesie nazwa pliku w gałęzi `SamorzadZaw`.
-- Własnej klasyfikacji nie zakładamy: rodzaj aktu bierze się z tytułu wydawcy.
--
-- Treść części aktów powstała z OCR, bo wydawcy wystawiają skany. Kolumny
-- `zrodlo_tresci` i miary jakości mówią wprost, skąd tekst pochodzi i jak został
-- sprawdzony — akt bez treści jest tu stanem jawnym, nie luką po cichu.
-- ---------------------------------------------------------------------------

SET lock_timeout = '5s';

CREATE SCHEMA IF NOT EXISTS samorzady_budowa AUTHORIZATION lex_budowa;

COMMENT ON SCHEMA samorzady_budowa IS
  'Akty samorządów zawodów zaufania publicznego. Oznaczenie wydawcy jako klucz, treść z warstwy tekstowej albo z OCR. Schemat budowy; publikacja przez przemianowanie na samorzady.';

-- @blok: akt
-- `nr` to numer DanacoLex z tej samej sekwencji, co akty i orzeczenia.
CREATE TABLE IF NOT EXISTS samorzady_budowa.akt (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nr             bigint      NOT NULL,
  oznaczenie     text        NOT NULL,       -- nazwa pliku składu, bez rozszerzenia
  samorzad       text        NOT NULL,       -- skrót izby krajowej; wykaz w ograniczeniu akt_samorzad_chk
  organ          text        NOT NULL,       -- kza, nra, pnrl, nrl, kzl, prezes…
  kadencja       text,                       -- rzymska, jeżeli wydawca ją podaje
  rodzaj         text,                       -- uchwala | stanowisko | apel | …
  rok            integer     NOT NULL,
  numer          text        NOT NULL,       -- numer wydawcy, z literą włącznie
  tytul          text,
  data_aktu      date,
  plik_skladu    text        NOT NULL,
  bieg           text        NOT NULL,
  CONSTRAINT akt_oznaczenie_bieg UNIQUE (oznaczenie, bieg),
  CONSTRAINT akt_samorzad_chk
    CHECK (samorzad IN ('nra', 'kirp', 'krn', 'krk', 'kidp', 'pibr',
                        'iarp', 'piib', 'nil', 'kilw', 'nia', 'kidl',
                        'pirp', 'nipip', 'kif', 'kirm'))
);

CREATE INDEX IF NOT EXISTS samorzad_akt_nr_idx ON samorzady_budowa.akt (nr);
CREATE INDEX IF NOT EXISTS samorzad_akt_klucz_idx
  ON samorzady_budowa.akt (samorzad, organ, rok, numer);
CREATE INDEX IF NOT EXISTS samorzad_akt_rodzaj_idx ON samorzady_budowa.akt (rodzaj);
CREATE INDEX IF NOT EXISTS samorzad_akt_bieg_idx ON samorzady_budowa.akt (bieg);

-- @blok: tresc
-- `zrodlo_tresci` rozróżnia tekst wydawcy od naszego OCR. Miary jakości są te
-- same, którymi bramka wpuszczała tekst do składu — dzięki temu widać w bazie,
-- na czym oparte jest wyszukiwanie po danym akcie.
CREATE TABLE IF NOT EXISTS samorzady_budowa.tresc (
  akt_id            bigint   NOT NULL REFERENCES samorzady_budowa.akt(id) ON DELETE CASCADE,
  tresc             text     NOT NULL,
  znakow            integer  NOT NULL,
  zrodlo_tresci     text     NOT NULL,       -- warstwa-tekstowa-wydawcy | ocr-tesseract-pol
  udzial_liter      real,
  udzial_diakrytyki real,
  kodowanie_naprawione boolean NOT NULL DEFAULT false,
  bieg              text     NOT NULL,
  PRIMARY KEY (akt_id),
  CONSTRAINT tresc_zrodlo_chk
    CHECK (zrodlo_tresci IN ('warstwa-tekstowa-wydawcy', 'ocr-tesseract-pol'))
);

-- @blok: kolejka-reczna
-- Akt, którego treść nie przeszła bramki jakości albo którego nie dało się
-- rozebrać. Nie ginie po cichu — stoi tu z powodem.
CREATE TABLE IF NOT EXISTS samorzady_budowa.kolejka_reczna (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  oznaczenie     text,
  plik_zrodlowy  text,
  powod          text        NOT NULL,
  szczegoly      jsonb,
  bieg           text        NOT NULL
);

CREATE INDEX IF NOT EXISTS samorzad_kolejka_powod_idx
  ON samorzady_budowa.kolejka_reczna (powod);

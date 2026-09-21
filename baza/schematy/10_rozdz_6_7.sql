-- ---------------------------------------------------------------------------
-- danaco-lex · 10 · rozdz. 6–7: orzeczenia, tezy, autotezy
-- Uruchamiane w bazie `lex`. Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md 6.1–7.2
--
-- Kolejność: po 04 (słowniki wspólne), przed 20 (rozdz. 8–9 dokłada do
-- `orzecznictwo.orzeczenie` kolumny przepisu głównego).
-- ---------------------------------------------------------------------------

-- @blok: orzeczenie

CREATE TABLE IF NOT EXISTS orzecznictwo.orzeczenie (
  -- Numer DanacoLex zastany: `danaco_id` z wykazu v4, bez zmian (rozdz. 4.2).
  -- Odwołania w aktach spraw klientów mają zostać ważne.
  nr              bigint PRIMARY KEY
                  CHECK (nr BETWEEN 100001 AND 9999999999),
  sygnatura       text,
  sygnatura_norm  text,
  data_orzeczenia date,
  -- `data_pewna = false` jest zachowywane, nigdy zastępowane (rozdz. 6.2).
  data_pewna      boolean NOT NULL DEFAULT false,
  data_zrodlo     text NOT NULL
                  CHECK (data_zrodlo IN ('naglowek-tresci','kolumna-zastana',
                                         'nazwa-pliku')),
  organ           text NOT NULL,
  sad_id          bigint REFERENCES wspolne.sad(id),
  wydzial_id      bigint REFERENCES wspolne.wydzial(id),
  galaz           text REFERENCES wspolne.galaz(kod) ON UPDATE CASCADE,
  galaz_zrodlo    text,
  rodzaj          text,
  -- Treść pełna, bez skracania. Brak treści to NULL z powodem w `wady`.
  tresc           text,
  znakow_tresci   integer NOT NULL DEFAULT 0,
  zrodlo_pozycji  text NOT NULL,
  wady            text[] NOT NULL DEFAULT '{}',
  duplikat_do     bigint REFERENCES orzecznictwo.orzeczenie(nr),
  stan_tezy       text
                  CHECK (stan_tezy IN ('bez-tezy','z-teza','z-autoteza')),
  CONSTRAINT orzeczenie_tresc_spojna_chk
    CHECK ((tresc IS NULL) = (znakow_tresci = 0)),
  CONSTRAINT orzeczenie_brak_tresci_ma_powod_chk
    CHECK (tresc IS NOT NULL OR array_length(wady, 1) IS NOT NULL)
);

COMMENT ON TABLE orzecznictwo.orzeczenie IS
  'Orzeczenia z wykazu v4 (2 871 304) wraz z pełną treścią. `nr` to zastany '
  'danaco_id, nie numer z sekwencji — rozdz. 4.2.';
COMMENT ON COLUMN orzecznictwo.orzeczenie.duplikat_do IS
  'Numer orzeczenia, którego ta pozycja jest duplikatem. Duplikaty są '
  'oznaczane, nie kasowane — decyzja Operatora.';
COMMENT ON COLUMN orzecznictwo.orzeczenie.wady IS
  'Jawne powody braków: brak-u-zrodla, kadlubek, sad-bez-dopasowania-do-rejestru, '
  'brak-galezi i dalsze z wykazu v4. Nigdy NULL po cichu.';

-- Klucz naturalny rozdz. 6.1: (sygnatura_norm, data_orzeczenia, sad_id)
-- z wyłączeniem wierszy oznaczonych duplikatem. Zakładany osobno, po
-- wczytaniu: klucz naturalny orzeczenia to (sygnatura_norm, data_orzeczenia, organ).

CREATE INDEX IF NOT EXISTS orzeczenie_sygnatura_norm_idx
  ON orzecznictwo.orzeczenie (sygnatura_norm);
CREATE INDEX IF NOT EXISTS orzeczenie_data_idx
  ON orzecznictwo.orzeczenie (data_orzeczenia);
CREATE INDEX IF NOT EXISTS orzeczenie_sad_idx
  ON orzecznictwo.orzeczenie (sad_id) WHERE sad_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS orzeczenie_organ_galaz_idx
  ON orzecznictwo.orzeczenie (organ, galaz);
CREATE INDEX IF NOT EXISTS orzeczenie_stan_tezy_idx
  ON orzecznictwo.orzeczenie (stan_tezy);
CREATE INDEX IF NOT EXISTS orzeczenie_duplikat_idx
  ON orzecznictwo.orzeczenie (duplikat_do) WHERE duplikat_do IS NOT NULL;

-- @blok: teza

CREATE TABLE IF NOT EXISTS pismiennictwo.teza (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  -- Identyfikator ze źródła. NIE jest unikatowy: 1 193 pozycji Portalu
  -- powtarza się przy identycznej treści i dostaje `duplikat_do`.
  teza_id        text NOT NULL,
  pochodzenie    text NOT NULL
                 CHECK (pochodzenie IN ('baza-zastana','portal-orzeczen',
                                        'autoteza-ai-baza','autoteza-gpu')),
  pewnosc        text,
  orzeczenie_nr  bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(nr)
                 ON DELETE CASCADE,
  -- `teza` liczy się do stanu z rozdz. 7.2; `fragment-uzasadnienia` nie.
  postac         text CHECK (postac IN ('teza','fragment-uzasadnienia')),
  norma          text,
  teza           text NOT NULL,
  cytat          text,
  pokrycie       numeric(4,3),
  bramka         text,
  powod_bramki   text,
  sygnatura      text,
  data_orzeczenia date,
  dziedzina      text,
  zrodlo_techniczne text,
  flagi          text[] NOT NULL DEFAULT '{}',
  duplikat_do    text
);

COMMENT ON TABLE pismiennictwo.teza IS
  'Tezy z `tezy-zebrane.jsonl` (1 107 478). Zbiory `tezy-odrzucone.jsonl` '
  '(33 840) i `autotezy_ai.0001` (89 360) są już wewnątrz tego pliku — '
  'wczytanie ich osobno podwoiłoby wiersze.';
COMMENT ON COLUMN pismiennictwo.teza.bramka IS
  'nie-przeszla = przywrócona po zdjęciu bramki pokrycia cytatem; bramka nie '
  'odrzuca, kieruje do przeglądu.';

CREATE INDEX IF NOT EXISTS teza_orzeczenie_idx  ON pismiennictwo.teza (orzeczenie_nr);
CREATE INDEX IF NOT EXISTS teza_postac_idx      ON pismiennictwo.teza (postac)
                                                 WHERE duplikat_do IS NULL;
CREATE INDEX IF NOT EXISTS teza_pochodzenie_idx ON pismiennictwo.teza (pochodzenie);
CREATE INDEX IF NOT EXISTS teza_teza_id_idx     ON pismiennictwo.teza (teza_id);

-- @blok: autoteza

CREATE TABLE IF NOT EXISTS pismiennictwo.autoteza (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  orzeczenie_nr  bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(nr)
                 ON DELETE CASCADE,
  pozycja        integer,
  norma          text,
  akt_prawny     text,
  teza           text,
  status         text NOT NULL CHECK (status IN ('gotowa','blad-formatu')),
  model          text,
  flagi          text[] NOT NULL DEFAULT '{}',
  -- Decyzja 35: 446 autotez z błędem gałęzi zostaje w komplecie, oznaczonych,
  -- ale poza publikacją. Budowa ma je widzieć.
  do_publikacji  boolean NOT NULL DEFAULT true,
  powod_wstrzymania text,
  -- Każde wstrzymanie ma jawny powód. Więzu „status gotowa ⇒ jest teza"
  -- NIE zakładamy: 3 autotezy mają `status = 'gotowa'` przy pustym polu
  -- `teza` (flagi `brak-pola:*`). Zamiast poprawiać status w źródle,
  -- zostawiamy je oznaczone i poza publikacją.
  CONSTRAINT autoteza_wstrzymanie_ma_powod_chk
    CHECK (do_publikacji OR powod_wstrzymania IS NOT NULL),
  CONSTRAINT autoteza_publikowana_ma_teze_chk
    CHECK (NOT do_publikacji OR teza IS NOT NULL)
);

COMMENT ON TABLE pismiennictwo.autoteza IS
  'Autotezy z podów (46 967, model pan-paragraf). Zbiór zamknięty decyzją '
  'Operatora z 14.09.2026 — nowe nie powstają.';

CREATE INDEX IF NOT EXISTS autoteza_orzeczenie_idx ON pismiennictwo.autoteza (orzeczenie_nr);
CREATE INDEX IF NOT EXISTS autoteza_publikacja_idx ON pismiennictwo.autoteza (orzeczenie_nr)
                                                    WHERE do_publikacji;

-- @blok: uprawnienia
GRANT SELECT ON orzecznictwo.orzeczenie, pismiennictwo.teza,
                pismiennictwo.autoteza TO lex_odczyt;

-- Rozdz. 8–9 planu budowy: przepis główny, graf cytowań, linie, komentarze.
-- Zakłada, że rozdz. 5 zasilił akty.jednostka, a rozdz. 6 orzecznictwo.orzeczenie.

-- @blok: przepis-glowny
ALTER TABLE orzecznictwo.orzeczenie
  ADD COLUMN IF NOT EXISTS przepis_glowny_id     bigint REFERENCES akty.jednostka(id),
  ADD COLUMN IF NOT EXISTS przepis_glowny_zrodlo text,
  ADD COLUMN IF NOT EXISTS przepis_glowny_pewnosc numeric(3,2);

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'orzeczenie_przepis_glowny_zrodlo_chk') THEN
    ALTER TABLE orzecznictwo.orzeczenie
      ADD CONSTRAINT orzeczenie_przepis_glowny_zrodlo_chk
      CHECK (przepis_glowny_zrodlo IN
        ('norma-tezy','norma-autotezy','powolanie-teza-yaml',
         'powolanie-najczestsze','brak'));
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'orzeczenie_przepis_glowny_spojny_chk') THEN
    -- Przepis jest albo wskazany, albo jawnie zgłoszony jako brak. Nigdy NULL po cichu.
    ALTER TABLE orzecznictwo.orzeczenie
      ADD CONSTRAINT orzeczenie_przepis_glowny_spojny_chk
      CHECK (przepis_glowny_zrodlo IS NULL
             OR (przepis_glowny_zrodlo = 'brak') = (przepis_glowny_id IS NULL));
  END IF;
END $$;

CREATE INDEX IF NOT EXISTS orzeczenie_przepis_glowny_idx
  ON orzecznictwo.orzeczenie (przepis_glowny_id)
  WHERE przepis_glowny_id IS NOT NULL;

-- @blok: cytowanie
CREATE TABLE IF NOT EXISTS orzecznictwo.cytowanie (
  cytujace_nr bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(nr) ON DELETE CASCADE,
  cytowane_nr bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(nr) ON DELETE CASCADE,
  pewnosc     numeric(3,2) NOT NULL CHECK (pewnosc > 0 AND pewnosc <= 1),
  zrodlo      text NOT NULL CHECK (zrodlo IN ('graf-v3','surowe')),
  PRIMARY KEY (cytujace_nr, cytowane_nr),
  CHECK (cytujace_nr <> cytowane_nr)
);
COMMENT ON TABLE orzecznictwo.cytowanie IS
  'Graf cytowań orzeczenie–orzeczenie. zrodlo=graf-v3 to krawędzie rozstrzygnięte '
  'kontekstem o przesłance wiodącej data-pelna, rodzaj albo jedyny-wyrok-lub-uchwala '
  '(precyzja ~78 %); przesłanki słabsze nie wchodzą.';

CREATE INDEX IF NOT EXISTS cytowanie_cytowane_idx ON orzecznictwo.cytowanie (cytowane_nr);

-- @blok: pismiennictwo
CREATE TABLE IF NOT EXISTS pismiennictwo.publikacja (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tytul       text NOT NULL,
  wydawnictwo text NOT NULL DEFAULT '',
  rok         text NOT NULL DEFAULT '',
  UNIQUE (tytul, wydawnictwo, rok)
);

CREATE TABLE IF NOT EXISTS pismiennictwo.komentarz (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jednostka_id   bigint NOT NULL REFERENCES akty.jednostka(id),
  publikacja_id  bigint NOT NULL REFERENCES pismiennictwo.publikacja(id),
  zrodlo         text NOT NULL CHECK (zrodlo IN ('stara-baza','zakup-2026')),
  id_zrodlowe    bigint NOT NULL,
  kodeks         text NOT NULL DEFAULT '',
  numer_artykulu text NOT NULL DEFAULT '',
  stan_prawny    text NOT NULL DEFAULT '',
  kompletnosc    text NOT NULL DEFAULT '',
  licencja       text NOT NULL DEFAULT '',
  znakow         integer NOT NULL DEFAULT 0,
  tresc          text NOT NULL DEFAULT '',
  UNIQUE (zrodlo, id_zrodlowe)
);
CREATE INDEX IF NOT EXISTS komentarz_jednostka_idx ON pismiennictwo.komentarz (jednostka_id);

CREATE TABLE IF NOT EXISTS pismiennictwo.linia (
  id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  klucz             text NOT NULL UNIQUE,
  rodzaj            text NOT NULL CHECK (rodzaj IN ('zrodlowa','budowana')),
  tytul             text NOT NULL DEFAULT '',
  autor             text NOT NULL DEFAULT '',
  rok               text NOT NULL DEFAULT '',
  status            text NOT NULL DEFAULT '',
  dziedzina         text NOT NULL DEFAULT '',
  jednostka_id      bigint REFERENCES akty.jednostka(id),
  orzeczenie_wiodace bigint REFERENCES orzecznictwo.orzeczenie(nr),
  orzeczen          integer NOT NULL DEFAULT 0,
  plik_tekstu       text NOT NULL DEFAULT '',
  tresc             text NOT NULL DEFAULT ''
);
COMMENT ON TABLE pismiennictwo.linia IS
  'Linia źródłowa niesie pełną treść. Linia budowana jest wynikiem zapytania '
  'zapisanym w tabeli: numery orzeczeń, daty i krawędzie, bez opisu słownego.';
CREATE INDEX IF NOT EXISTS linia_jednostka_idx ON pismiennictwo.linia (jednostka_id);

CREATE TABLE IF NOT EXISTS pismiennictwo.linia_orzeczenie (
  linia_id      bigint NOT NULL REFERENCES pismiennictwo.linia(id) ON DELETE CASCADE,
  orzeczenie_nr bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(nr) ON DELETE CASCADE,
  pozycja       integer NOT NULL,
  PRIMARY KEY (linia_id, orzeczenie_nr)
);

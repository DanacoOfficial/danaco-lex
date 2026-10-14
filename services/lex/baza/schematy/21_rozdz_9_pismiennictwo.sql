-- Rozdz. 9 — piśmiennictwo: komentarze i linie orzecznicze.
--
-- Uzupełnia `20_rozdz_8_9.sql` o to, czego tamten kształt nie przewidywał:
--
--  1. `komentarz.jednostka_id` **może być NULL**. Wymóg etapu brzmi 8 049 wierszy
--     i zero utraconych rekordów, a 927 skrótów aktów (`OrdPod`, `PrProk`,
--     `WarTechR`, `UoOS`, …) nie ma jeszcze odpowiednika w `akty.akt_oznaczenie`.
--     Komentarz bez przypięcia zostaje w tabeli z powodem w `wspolne.kolejka_reczna`;
--     odrzucenie go byłoby utratą treści, której nikt później nie odtworzy.
--  2. Pola własne zakupu 2026: `duplikat_starej_bazy` (997 pozycji), `wady`,
--     `tezy`, `jednostka_typ`, `pozycja_w_ksiedze`. Duplikatów **nie usuwamy** —
--     oznaczamy, bo rozstrzygnięcie, które brzmienie jest lepsze, należy do Operatora.
--  3. Metryka pozycji: `autor`, `tytul_artykulu`, `hash`, `sciezka` — bez nich
--     komentarza nie da się wskazać w materiale źródłowym.

BEGIN;

CREATE TABLE IF NOT EXISTS pismiennictwo.publikacja (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tytul       text NOT NULL,
  wydawnictwo text NOT NULL DEFAULT '',
  rok         text NOT NULL DEFAULT '',
  UNIQUE (tytul, wydawnictwo, rok)
);

CREATE TABLE IF NOT EXISTS pismiennictwo.komentarz (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jednostka_id   bigint REFERENCES akty.jednostka(id),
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

-- Gdy tabela powstała z `20_rozdz_8_9.sql`, zdejmujemy NOT NULL i dokładamy kolumny.
ALTER TABLE pismiennictwo.komentarz ALTER COLUMN jednostka_id DROP NOT NULL;

ALTER TABLE pismiennictwo.komentarz
  ADD COLUMN IF NOT EXISTS autor                text   NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS tytul_artykulu       text   NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS hash                 text   NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS sciezka              text   NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS jednostka_typ        text   NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS pozycja_w_ksiedze    integer,
  ADD COLUMN IF NOT EXISTS tezy                 jsonb  NOT NULL DEFAULT '[]'::jsonb,
  ADD COLUMN IF NOT EXISTS wady                 text[] NOT NULL DEFAULT '{}'::text[],
  ADD COLUMN IF NOT EXISTS duplikat_starej_bazy boolean NOT NULL DEFAULT false;

COMMENT ON COLUMN pismiennictwo.komentarz.jednostka_id IS
  'NULL = komentarz bez przypięcia do jednostki (brak oznaczenia aktu albo '
  'pozycja nieartykułowa: wstęp, wykaz skrótów). Powód w wspolne.kolejka_reczna.';
COMMENT ON COLUMN pismiennictwo.komentarz.duplikat_starej_bazy IS
  'Zakup 2026 powiela pozycję ze starej bazy. Oznaczamy, nie usuwamy (decyzja Operatora).';

CREATE INDEX IF NOT EXISTS komentarz_jednostka_idx
  ON pismiennictwo.komentarz (jednostka_id);
CREATE INDEX IF NOT EXISTS komentarz_duplikat_idx
  ON pismiennictwo.komentarz (duplikat_starej_bazy) WHERE duplikat_starej_bazy;

CREATE TABLE IF NOT EXISTS pismiennictwo.linia (
  id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  klucz              text NOT NULL UNIQUE,
  rodzaj             text NOT NULL CHECK (rodzaj IN ('zrodlowa','budowana')),
  tytul              text NOT NULL DEFAULT '',
  autor              text NOT NULL DEFAULT '',
  rok                text NOT NULL DEFAULT '',
  status             text NOT NULL DEFAULT '',
  dziedzina          text NOT NULL DEFAULT '',
  jednostka_id       bigint REFERENCES akty.jednostka(id),
  orzeczenie_wiodace bigint REFERENCES orzecznictwo.orzeczenie(nr),
  orzeczen           integer NOT NULL DEFAULT 0,
  plik_tekstu        text NOT NULL DEFAULT '',
  tresc              text NOT NULL DEFAULT ''
);

ALTER TABLE pismiennictwo.linia
  ADD COLUMN IF NOT EXISTS id_zrodlowe bigint,
  ADD COLUMN IF NOT EXISTS zagadnienie text NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS publikator  text NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS licencja    text NOT NULL DEFAULT '';

CREATE INDEX IF NOT EXISTS linia_jednostka_idx ON pismiennictwo.linia (jednostka_id);
CREATE INDEX IF NOT EXISTS linia_rodzaj_idx    ON pismiennictwo.linia (rodzaj);

CREATE TABLE IF NOT EXISTS pismiennictwo.linia_orzeczenie (
  linia_id      bigint NOT NULL REFERENCES pismiennictwo.linia(id) ON DELETE CASCADE,
  orzeczenie_nr bigint NOT NULL REFERENCES orzecznictwo.orzeczenie(nr) ON DELETE CASCADE,
  pozycja       integer NOT NULL,
  PRIMARY KEY (linia_id, orzeczenie_nr)
);

ALTER TABLE pismiennictwo.linia_orzeczenie
  ADD COLUMN IF NOT EXISTS sygnatura text NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS lex_nr    text NOT NULL DEFAULT '';

COMMIT;

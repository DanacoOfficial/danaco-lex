-- Norma tezy → jednostki aktu. Etap 2 projektu „orzeczenia po normie i sygnaturze”.
--
-- Wymaganie Operatora z 15.09.2026: na zapytanie o artykuł przychodzą orzeczenia, których
-- NORMA TEZY (artykuł i akt stojące przed tezą) wskazuje ten artykuł. Te dwie tabele są
-- warstwą 1 wyniku orzeczeń.
--
-- Twarde zasady biegu: wyłącznie CREATE TABLE (zero ALTER/UPDATE/DELETE na tabelach
-- zastanych), lock_timeout 5 s z ponowieniem po stronie ładowacza, indeksy osobno
-- w `baza/indeksy/12-normy-tez.sql` (CONCURRENTLY). Każdy wiersz ma kolumnę `bieg`,
-- więc bieg cofa się jednym DELETE ... WHERE bieg = '…' na nowej tabeli.

SET lock_timeout = '5s';

-- @blok: pokolenie-aktywne
-- Które pokolenie (bieg) obowiązuje w wyniku. Usługa czyta stąd, ładowacz dopisuje nowy
-- wiersz i dopiero po sprawdzeniach przestawia `aktywne`.
CREATE TABLE IF NOT EXISTS wspolne.pokolenie_aktywne (
  obszar      text        NOT NULL,          -- np. 'norma-tezy'
  bieg        text        NOT NULL,
  aktywne     boolean     NOT NULL DEFAULT false,
  zalozone    timestamptz NOT NULL DEFAULT now(),
  uwaga       text,
  PRIMARY KEY (obszar, bieg)
);

-- Najwyżej jedno aktywne pokolenie na obszar.
CREATE UNIQUE INDEX IF NOT EXISTS pokolenie_aktywne_jedno_idx
  ON wspolne.pokolenie_aktywne (obszar) WHERE aktywne;

-- @blok: norma-tezy
-- Wiersz na tezę albo autotezę, która ma normę. Dokładnie jedno z teza_id / autoteza_id.
CREATE TABLE IF NOT EXISTS pismiennictwo.norma_tezy (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  bieg           text   NOT NULL,
  teza_id        bigint REFERENCES pismiennictwo.teza(id),
  autoteza_id    bigint REFERENCES pismiennictwo.autoteza(id),
  orzeczenie_nr  bigint NOT NULL,
  -- norma do wyświetlenia: dokładnie ten napis, który stoi przed tezą
  norma_tekst    text   NOT NULL,
  akt_prawny     text,                       -- osobne pole autotezy, gdy było
  zrodlo_normy   text   NOT NULL,
  stan           text   NOT NULL,            -- rozwiazana | czesciowo | nierozwiazana
  powod          text,                       -- przyczyna nierozwiązania z rozbioru
  flagi          text[] NOT NULL DEFAULT '{}',   -- np. 'kontrola-cytatu'
  publikowalna   boolean NOT NULL,           -- filtr warstwy 1 (teza_publikowalna / autoteza_publikowalna)
  zgodna_z_powolaniem boolean,
  CONSTRAINT norma_tezy_dokladnie_jedno_zrodlo_chk
    CHECK ((teza_id IS NULL) <> (autoteza_id IS NULL)),
  CONSTRAINT norma_tezy_stan_chk
    CHECK (stan IN ('rozwiazana','czesciowo','nierozwiazana')),
  -- Portal <references> to przepisy całego orzeczenia, NIE norma tezy. CHECK ma to
  -- wykluczyć na trwałe, a nie tylko w kodzie ładowacza.
  CONSTRAINT norma_tezy_zrodlo_chk
    CHECK (zrodlo_normy IN ('autoteza-ai-baza','autoteza-gpu','autoteza',
                            'portal-legalbasis','teza-yaml'))
);

CREATE UNIQUE INDEX IF NOT EXISTS norma_tezy_teza_idx
  ON pismiennictwo.norma_tezy (bieg, zrodlo_normy, teza_id) WHERE teza_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS norma_tezy_autoteza_idx
  ON pismiennictwo.norma_tezy (bieg, zrodlo_normy, autoteza_id) WHERE autoteza_id IS NOT NULL;

-- @blok: norma-tezy-jednostka
-- Przypięcia normy do konkretnych jednostek aktu. `do_warstwy_1` zapisuje wynik
-- weryfikacji metod (próg ≥ 98 % trafnych): wiersz metody poniżej progu ZOSTAJE
-- w tabeli, ale nie wchodzi do wyniku.
CREATE TABLE IF NOT EXISTS pismiennictwo.norma_tezy_jednostka (
  id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  norma_tezy_id  bigint NOT NULL REFERENCES pismiennictwo.norma_tezy(id) ON DELETE CASCADE,
  bieg           text   NOT NULL,
  jednostka_id   bigint NOT NULL REFERENCES akty.jednostka(id),
  eli            text   NOT NULL,
  numer_kanon    text   NOT NULL,
  dopisek        text,                       -- § / ust. / pkt z normy (ziarnistość na artykule)
  metoda         text   NOT NULL,            -- dokladny albo złożenie metod heurystycznych
  droga_aktu     text,
  czlon          integer NOT NULL,
  czlon_wiodacy  boolean NOT NULL,
  do_warstwy_1   boolean NOT NULL
);

-- @blok: uprawnienia
GRANT SELECT ON pismiennictwo.norma_tezy TO lex_odczyt;
GRANT SELECT ON pismiennictwo.norma_tezy_jednostka TO lex_odczyt;
GRANT SELECT ON wspolne.pokolenie_aktywne TO lex_odczyt;

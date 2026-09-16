-- ---------------------------------------------------------------------------
-- danaco-lex · 41 · dzienniki urzędowe ministrów i urzędów centralnych
-- Uruchamiane w bazie `lex`. Wzór budowy: `40_prawo_miejscowe.sql`.
--
-- Akty ogłaszane w dziennikach urzędowych ministrów kierujących działami
-- administracji rządowej oraz urzędów centralnych (art. 22 ustawy z dnia
-- 20 lipca 2000 r. o ogłaszaniu aktów normatywnych). Każdy resort i urząd
-- prowadzi własny publikator, więc adres publikacyjny jest trójką
-- publikator-rok-pozycja i tylko ona jest kluczem naturalnym.
--
-- Osobny schemat, nie `akty.akt`: inny publikator, inny organ i inny zasięg
-- obowiązywania — to akty kierownictwa wewnętrznego i akty wykonawcze resortu,
-- nie prawo powszechnie obowiązujące. Wspólne jest wyszukiwanie, nie tabele.
--
-- Budowa idzie w `dzienniki_resortowe_budowa`. Wejście na produkcję to
-- przemianowanie schematu, nie przepisanie danych (CLAUDE.md):
--
--   ALTER SCHEMA dzienniki_resortowe        RENAME TO dzienniki_resortowe_pop_<data>;
--   ALTER SCHEMA dzienniki_resortowe_budowa RENAME TO dzienniki_resortowe;
--
-- Poprzednie pokolenie zostaje — dopóki stoi, cofnięcie trwa sekundy.
--
-- Zapisy addytywne: każdy wiersz niesie `bieg`, więc bieg cofa się jednym
-- DELETE ... WHERE bieg = '…' na tabelach tego schematu. Kopii bazy nie ma.
--
-- Nic tu nie rusza tabel już istniejących: same CREATE ... IF NOT EXISTS.
-- Indeksy pełnotekstowe zakłada osobny plik, z CONCURRENTLY.
-- ---------------------------------------------------------------------------

SET lock_timeout = '5s';

CREATE SCHEMA IF NOT EXISTS dzienniki_resortowe_budowa AUTHORIZATION lex_budowa;

COMMENT ON SCHEMA dzienniki_resortowe_budowa IS
  'Dzienniki urzędowe ministrów i urzędów centralnych: publikatory, akty, teksty. Schemat budowy; publikacja przez przemianowanie na dzienniki_resortowe.';

-- @blok: publikator
-- Dziennik urzędowy jednego ministra albo urzędu centralnego. `kod_eli` to
-- oznaczenie wydawcy z punktu dostępowego ELI (np. 'DUM_MZ') — identyfikator
-- nadany przez wydawcę, nie nasz. `katalog` wiąże wiersz z gałęzią składu.
CREATE TABLE IF NOT EXISTS dzienniki_resortowe_budowa.publikator (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kod_eli        text        NOT NULL,       -- 'DUM_MZ', 'DU_KGP'
  skrot          text        NOT NULL,       -- 'mz', 'kgp' — człon nazwy pliku w składzie
  katalog        text        NOT NULL,       -- 'ministra-zdrowia'
  galaz          text        NOT NULL,       -- 'DzUrzMin' | 'DzUrzCentr'
  nazwa          text        NOT NULL,       -- pełna nazwa urzędowa publikatora
  rodzaj         text        NOT NULL,       -- 'minister' | 'urzad-centralny'
  host           text,                       -- punkt dostępowy, z którego pobrano
  bieg           text        NOT NULL,
  CONSTRAINT publikator_rodzaj_chk CHECK (rodzaj IN ('minister', 'urzad-centralny')),
  CONSTRAINT publikator_galaz_chk CHECK (galaz IN ('DzUrzMin', 'DzUrzCentr'))
);

CREATE UNIQUE INDEX IF NOT EXISTS publikator_kod_idx
  ON dzienniki_resortowe_budowa.publikator (kod_eli, bieg);
CREATE UNIQUE INDEX IF NOT EXISTS publikator_katalog_idx
  ON dzienniki_resortowe_budowa.publikator (katalog, bieg);

-- @blok: akt-resortowy
-- Akt ogłoszony w dzienniku resortowym. Adres publikacyjny — trójka
-- publikator-rok-pozycja — jest jedynym kluczem naturalnym; nazwa pliku nim nie jest.
CREATE TABLE IF NOT EXISTS dzienniki_resortowe_budowa.akt_resortowy (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  danacolex_nr   text,                       -- numer DanacoLex, nadawany po wczytaniu
  klucz          text        NOT NULL,       -- 'mz-2024-1'
  publikator_id  bigint      NOT NULL REFERENCES dzienniki_resortowe_budowa.publikator(id),
  eli            text,                       -- 'DUM_MZ/2024/1' — oznaczenie wydawcy
  rok            integer     NOT NULL,
  pozycja        integer     NOT NULL,
  adres_publikacyjny text,                   -- 'DZ. URZ. Min. Zdr. 2024.1'
  typ            text,                       -- zarządzenie | obwieszczenie | komunikat | ...
  tytul          text,
  data_ogloszenia date,
  stan_prawny    text        NOT NULL DEFAULT 'nieustalony',
  plik_zrodlowy  text,                       -- ścieżka w składzie, względem korzenia
  bieg           text        NOT NULL,
  utworzono      timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT akt_resortowy_stan_chk
    CHECK (stan_prawny IN ('obowiazuje', 'zmieniony', 'uchylony', 'nieustalony')),
  CONSTRAINT akt_resortowy_rok_chk CHECK (rok BETWEEN 1990 AND 2100),
  CONSTRAINT akt_resortowy_pozycja_chk CHECK (pozycja > 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS akt_resortowy_adres_idx
  ON dzienniki_resortowe_budowa.akt_resortowy (publikator_id, rok, pozycja, bieg);
CREATE UNIQUE INDEX IF NOT EXISTS akt_resortowy_klucz_idx
  ON dzienniki_resortowe_budowa.akt_resortowy (klucz, bieg);
CREATE INDEX IF NOT EXISTS akt_resortowy_rok_idx
  ON dzienniki_resortowe_budowa.akt_resortowy (rok, publikator_id);
CREATE INDEX IF NOT EXISTS akt_resortowy_danacolex_idx
  ON dzienniki_resortowe_budowa.akt_resortowy (danacolex_nr);

-- @blok: tekst-aktu
-- Pełny tekst aktu. Jeden wiersz na akt. Źródłem jest warstwa tekstowa oddawana
-- przez punkt `text.html` wydawcy — PDF-a nie pobieramy w ogóle.
CREATE TABLE IF NOT EXISTS dzienniki_resortowe_budowa.tekst_aktu (
  akt_id         bigint      PRIMARY KEY REFERENCES dzienniki_resortowe_budowa.akt_resortowy(id),
  tekst          text        NOT NULL,
  liczba_znakow  integer     NOT NULL,
  zrodlo         text        NOT NULL DEFAULT 'api/eli/acts/.../text.html',
  bieg           text        NOT NULL,
  CONSTRAINT tekst_aktu_dlugosc_chk CHECK (liczba_znakow > 0)
);

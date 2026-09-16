-- ---------------------------------------------------------------------------
-- danaco-lex · 50 · interpretacje podatkowe (Eureka, eureka.mf.gov.pl)
--
-- Interpretacje indywidualne, wiążące informacje stawkowe i akcyzowe, opinie
-- zabezpieczające i pozostałe informacje publikowane przez Ministerstwo Finansów
-- w systemie Eureka. Do `akty.akt` nie są dokładane: to nie źródło prawa, tylko
-- urzędowa wykładnia w sprawie indywidualnej. Wspólne jest wyszukiwanie i numer
-- DanacoLex, nie tabele.
--
-- Budowa idzie w `interpretacje_budowa`. Wejście na produkcję to przemianowanie
-- schematu, nie przepisanie danych (CLAUDE.md, „Wejście na produkcję”):
--
--   ALTER SCHEMA interpretacje        RENAME TO interpretacje_pop_<data>;
--   ALTER SCHEMA interpretacje_budowa RENAME TO interpretacje;
--
-- Zapisy addytywne: każdy wiersz niesie `bieg`, więc bieg cofa się jednym
-- DELETE ... WHERE bieg = '…'. Kopii bazy nie ma (decyzja Operatora).
--
-- Klucz dokumentu to ID_INFORMACJI nadany przez wydawcę, nie nasz wymysł.
-- Własnej klasyfikacji nie zakładamy: kategoria, status, autor, słowa kluczowe,
-- przepisy i zagadnienia idą kodami wydawcy, a rozwinięcia nazw biorą się
-- z wykazu wydawcy (`pozycja_wykazu`). Pola spoza rdzenia — a wydawca używa ich
-- kilkunastu, nierównomiernie — trafiają w całości do `pola` (jsonb), żeby nic
-- ze źródła nie ginęło i żeby nowe pole nie wymagało migracji.
--
-- Indeksy pełnotekstowe zakłada osobny plik, z CONCURRENTLY. Tu klucze i wiązania.
-- ---------------------------------------------------------------------------

SET lock_timeout = '5s';

CREATE SCHEMA IF NOT EXISTS interpretacje_budowa AUTHORIZATION lex_budowa;

COMMENT ON SCHEMA interpretacje_budowa IS
  'Interpretacje podatkowe i pokrewne informacje MF z systemu Eureka: wykaz wydawcy, dokumenty, ich treść i słowniki kodów. Schemat budowy; publikacja przez przemianowanie na interpretacje.';

-- @blok: pozycja-wykazu
-- Wykaz wydawcy: co w Eurece w ogóle istnieje. Ładowany niezależnie od dokumentów,
-- bo wykaz mamy kompletny (130 749 pozycji), a dokumenty tylko w części — różnica
-- między tymi tabelami to dokładna miara luki, nie domysł.
CREATE TABLE IF NOT EXISTS interpretacje_budowa.pozycja_wykazu (
  id_informacji  text        NOT NULL,
  sygnatura      text,
  teza           text,
  data_wydania   date,
  data_publikacji date,
  kategoria      text[],                     -- KATEGORIA_INFORMACJI, nazwy wydawcy
  status         text[],                     -- STATUS_INFORMACJI, nazwy wydawcy
  autor          text[],                     -- AUTOR, nazwy organów wydawcy
  plik_wykazu    text        NOT NULL,
  bieg           text        NOT NULL,
  PRIMARY KEY (id_informacji, bieg)
);

CREATE INDEX IF NOT EXISTS pozycja_wykazu_sygnatura_idx
  ON interpretacje_budowa.pozycja_wykazu (sygnatura);
CREATE INDEX IF NOT EXISTS pozycja_wykazu_data_idx
  ON interpretacje_budowa.pozycja_wykazu (data_wydania);

-- @blok: interpretacja
-- Dokument pobrany w całości. `nr` to numer DanacoLex z tej samej sekwencji,
-- co akty i orzeczenia — rodzaj bytu daje `wspolne.indeks`, nie numer.
CREATE TABLE IF NOT EXISTS interpretacje_budowa.interpretacja (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nr             bigint      NOT NULL,
  id_informacji  text        NOT NULL,       -- ID_INFORMACJI: identyfikator wydawcy
  wersja_id      bigint,                     -- versionId wydawcy
  sygnatura      text,                       -- SYG
  rodzaj         text,                       -- `nazwa` wydawcy: rodzaj dokumentu
  szablon_id     integer,
  kategoria_kod  text,                       -- KATEGORIA_INFORMACJI (kod)
  status_kod     text,                       -- STATUS_INFORMACJI (kod)
  autor_kody     text[],                     -- AUTOR (kody)
  data_wydania   date,                       -- DT_WYD
  data_publikacji date,                      -- DATA_PUBLIKACJI
  teza           text,                       -- TEZA wydawcy, nie nasze streszczenie
  slowa_kluczowe_kody text[],                -- SLOWA_KLUCZOWE
  przepisy_kody  text[],                     -- PRZEPISY
  zagadnienia_kody text[],                   -- ZAGADNIENIA
  ma_zalaczniki  boolean     NOT NULL DEFAULT false,
  znakow_tresci  integer,
  pola           jsonb       NOT NULL DEFAULT '{}'::jsonb,  -- pola wydawcy spoza rdzenia
  plik_zrodlowy  text        NOT NULL,
  bieg           text        NOT NULL,
  CONSTRAINT interpretacja_id_informacji_bieg UNIQUE (id_informacji, bieg)
);

CREATE INDEX IF NOT EXISTS interpretacja_nr_idx
  ON interpretacje_budowa.interpretacja (nr);
CREATE INDEX IF NOT EXISTS interpretacja_sygnatura_idx
  ON interpretacje_budowa.interpretacja (sygnatura);
CREATE INDEX IF NOT EXISTS interpretacja_data_idx
  ON interpretacje_budowa.interpretacja (data_wydania);
CREATE INDEX IF NOT EXISTS interpretacja_rodzaj_idx
  ON interpretacje_budowa.interpretacja (rodzaj);
CREATE INDEX IF NOT EXISTS interpretacja_bieg_idx
  ON interpretacje_budowa.interpretacja (bieg);

-- @blok: tresc
-- Treść osobno, bo bywa gruba (kilkadziesiąt tysięcy znaków) i nie jest potrzebna
-- przy przeglądaniu wykazu. `tresc_html` to postać wydawcy, `tresc` to tekst
-- wydobyty ze znaczników — oba, bo HTML niesie podział na akapity i tabele.
CREATE TABLE IF NOT EXISTS interpretacje_budowa.tresc (
  interpretacja_id bigint    NOT NULL REFERENCES interpretacje_budowa.interpretacja(id) ON DELETE CASCADE,
  tresc_html     text,
  tresc          text,
  znakow         integer,
  bieg           text        NOT NULL,
  PRIMARY KEY (interpretacja_id)
);

-- @blok: slownik-kodu
-- Rozwinięcia kodów wydawcy (autor, słowo kluczowe, przepis, zagadnienie).
-- Zapełniane tym, co da się odczytać z wykazu wydawcy; reszta czeka na słownik
-- z API. Pusty słownik nie psuje ładowania — kody stoją w tabeli dokumentu.
CREATE TABLE IF NOT EXISTS interpretacje_budowa.slownik_kodu (
  dziedzina      text        NOT NULL,       -- AUTOR | SLOWA_KLUCZOWE | PRZEPISY | ZAGADNIENIA | KATEGORIA_INFORMACJI | STATUS_INFORMACJI
  kod            text        NOT NULL,
  nazwa          text        NOT NULL,
  zrodlo         text        NOT NULL,       -- skąd wzięte rozwinięcie
  bieg           text        NOT NULL,
  PRIMARY KEY (dziedzina, kod, bieg)
);

-- @blok: kolejka-reczna
-- Dokument, którego nie dało się rozebrać. Nie jest pomijany po cichu.
CREATE TABLE IF NOT EXISTS interpretacje_budowa.kolejka_reczna (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_informacji  text,
  plik_zrodlowy  text,
  powod          text        NOT NULL,
  szczegoly      jsonb,
  bieg           text        NOT NULL
);

CREATE INDEX IF NOT EXISTS kolejka_reczna_powod_idx
  ON interpretacje_budowa.kolejka_reczna (powod);

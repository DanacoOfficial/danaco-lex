-- ---------------------------------------------------------------------------
-- danaco-lex · 40 · prawo miejscowe
-- Uruchamiane w bazie `lex`. Etap 4 z `dokumentacja/PLAN-PRAWO-MIEJSCOWE.md`.
--
-- Akty prawa miejscowego z dzienników urzędowych województw stoją w osobnym
-- schemacie. Do `akty.akt` nie są dokładane: inny publikator, inny organ, inny
-- zasięg obowiązywania i inne życie prawne. Wspólne jest wyszukiwanie, nie tabele.
--
-- Budowa idzie w `prawo_miejscowe_budowa`. Wejście na produkcję to przemianowanie
-- schematu, nie przepisanie danych (CLAUDE.md, „Wejście na produkcję”):
--
--   ALTER SCHEMA prawo_miejscowe        RENAME TO prawo_miejscowe_pop_<data>;
--   ALTER SCHEMA prawo_miejscowe_budowa RENAME TO prawo_miejscowe;
--
-- Poprzednie pokolenie zostaje — dopóki stoi, cofnięcie trwa sekundy.
--
-- Zapisy addytywne: każdy wiersz niesie `bieg`, więc bieg cofa się jednym
-- DELETE ... WHERE bieg = '…' na tabelach tego schematu. Kopii bazy nie ma.
--
-- Klucz aktu to trójka województwo-rok-pozycja, nie nazwa pliku.
-- Indeksy wyszukiwania zakłada osobny plik etapu 6 (tor pełnotekstowy zdjęty 18.09.2026),
-- z CONCURRENTLY. Tu stoją tylko klucze i indeksy wiążące.
-- ---------------------------------------------------------------------------

SET lock_timeout = '5s';

CREATE SCHEMA IF NOT EXISTS prawo_miejscowe_budowa AUTHORIZATION lex_budowa;

COMMENT ON SCHEMA prawo_miejscowe_budowa IS
  'Prawo miejscowe: drzewo terytorialne z TERYT, organy, akty miejscowe, ich teksty i jednostki redakcyjne, powiązania z ustawami z akty.akt. Schemat budowy; publikacja przez przemianowanie na prawo_miejscowe.';

-- @blok: jednostka-terytorialna
-- Drzewo podziału terytorialnego z rejestru TERC (GUS). Województwo → powiat → gmina.
-- Identyfikatorem jest kod TERYT: 2 znaki województwo, 4 powiat, 7 gmina z rodzajem.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.jednostka_terytorialna (
  teryt          text        PRIMARY KEY,
  poziom         text        NOT NULL,
  nazwa          text        NOT NULL,
  rodzaj_kod     text,                       -- RODZ z TERC: 1 miejska, 2 wiejska, 3 miejsko-wiejska
  rodzaj         text,                       -- NAZWA_DOD z TERC
  woj            text        NOT NULL,
  pow            text,
  gmi            text,
  rodzic_teryt   text        REFERENCES prawo_miejscowe_budowa.jednostka_terytorialna(teryt),
  stan_na        date,                       -- STAN_NA z rejestru
  zrodlo         text        NOT NULL DEFAULT 'TERC',
  bieg           text        NOT NULL,
  CONSTRAINT jednostka_poziom_chk
    CHECK (poziom IN ('wojewodztwo','powiat','gmina')),
  CONSTRAINT jednostka_rodzic_bez_petli CHECK (rodzic_teryt IS NULL OR rodzic_teryt <> teryt)
);

CREATE INDEX IF NOT EXISTS jednostka_rodzic_idx
  ON prawo_miejscowe_budowa.jednostka_terytorialna (rodzic_teryt);
CREATE INDEX IF NOT EXISTS jednostka_nazwa_idx
  ON prawo_miejscowe_budowa.jednostka_terytorialna (woj, poziom, nazwa);

-- @blok: miejscowosc
-- Czwarty poziom drzewa: miejscowość z rejestru SIMC. Osobna tabela, bo miejscowość
-- nie jest jednostką samorządu — akt jej dotyczy (plan zagospodarowania, nazwa ulicy),
-- ale nie jest przez nią wydawany.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.miejscowosc (
  sym            text        PRIMARY KEY,    -- SYM z SIMC
  sym_pod        text,                       -- SYMPOD: miejscowość nadrzędna
  gmina_teryt    text        NOT NULL REFERENCES prawo_miejscowe_budowa.jednostka_terytorialna(teryt),
  nazwa          text        NOT NULL,
  rodzaj_kod     text,                       -- RM z SIMC
  stan_na        date,
  bieg           text        NOT NULL
);

CREATE INDEX IF NOT EXISTS miejscowosc_gmina_idx
  ON prawo_miejscowe_budowa.miejscowosc (gmina_teryt);
CREATE INDEX IF NOT EXISTS miejscowosc_nazwa_idx
  ON prawo_miejscowe_budowa.miejscowosc (nazwa);

-- @blok: organ
-- Organ wydający, wyprowadzony z nagłówka aktu. `jednostka_teryt` puste znaczy:
-- organ nierozpoznany albo spoza samorządu (kolegium RIO, sąd, komisarz wyborczy) —
-- taki akt czeka w kolejce ręcznej, nie jest przypinany na domysł.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.organ (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nazwa_urzedowa text        NOT NULL,       -- brzmienie z nagłówka, np. 'RADY GMINY ZAWOJA'
  nazwa_klucz    text        NOT NULL,       -- postać znormalizowana do porównań
  rodzaj         text,                       -- rada-gminy | wojt | zarzad-powiatu | wojewoda | ...
  jednostka_teryt text       REFERENCES prawo_miejscowe_budowa.jednostka_terytorialna(teryt),
  poziom         text,                       -- poziom obszaru działania organu
  bieg           text        NOT NULL,
  CONSTRAINT organ_poziom_chk
    CHECK (poziom IS NULL OR poziom IN ('wojewodztwo','powiat','gmina'))
);

CREATE UNIQUE INDEX IF NOT EXISTS organ_klucz_idx
  ON prawo_miejscowe_budowa.organ (nazwa_klucz, bieg);
CREATE INDEX IF NOT EXISTS organ_jednostka_idx
  ON prawo_miejscowe_budowa.organ (jednostka_teryt);

-- @blok: akt-miejscowy
-- Akt ogłoszony w dzienniku urzędowym województwa. Adres publikacyjny — trójka
-- województwo-rok-pozycja — jest jedynym kluczem naturalnym; nazwa pliku nim nie jest.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.akt_miejscowy (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  klucz          text        NOT NULL,       -- 'malopolskie-2026-1932'
  wojewodztwo    text        NOT NULL,
  rok            integer     NOT NULL,
  pozycja        integer     NOT NULL,
  publikator     text,
  data_ogloszenia date,
  typ            text,                       -- uchwała | zarządzenie | obwieszczenie | ...
  typ_surowy     text,                       -- brzmienie z nagłówka
  numer_aktu     text,
  organ_id       bigint      REFERENCES prawo_miejscowe_budowa.organ(id),
  organ_surowy   text,                       -- nazwa organu prosto z nagłówka
  data_podjecia  date,
  przedmiot      text,                       -- treść po 'w sprawie'
  jednostka_teryt text       REFERENCES prawo_miejscowe_budowa.jednostka_terytorialna(teryt),
  poziom_obowiazywania text,
  stan_prawny    text        NOT NULL DEFAULT 'nieustalony',
  naglowek_kompletny boolean NOT NULL DEFAULT false,
  plik_zrodlowy  text,
  bieg           text        NOT NULL,
  utworzono      timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT akt_miejscowy_poziom_chk
    CHECK (poziom_obowiazywania IS NULL OR poziom_obowiazywania IN
           ('wojewodztwo','powiat','gmina','miejscowosc')),
  CONSTRAINT akt_miejscowy_stan_chk
    CHECK (stan_prawny IN ('obowiazuje','zmieniony','uchylony','nieustalony')),
  CONSTRAINT akt_miejscowy_rok_chk CHECK (rok BETWEEN 1999 AND 2100),
  CONSTRAINT akt_miejscowy_pozycja_chk CHECK (pozycja > 0)
);

CREATE UNIQUE INDEX IF NOT EXISTS akt_miejscowy_adres_idx
  ON prawo_miejscowe_budowa.akt_miejscowy (wojewodztwo, rok, pozycja, bieg);
CREATE UNIQUE INDEX IF NOT EXISTS akt_miejscowy_klucz_idx
  ON prawo_miejscowe_budowa.akt_miejscowy (klucz, bieg);
CREATE INDEX IF NOT EXISTS akt_miejscowy_jednostka_idx
  ON prawo_miejscowe_budowa.akt_miejscowy (jednostka_teryt, rok);
CREATE INDEX IF NOT EXISTS akt_miejscowy_organ_idx
  ON prawo_miejscowe_budowa.akt_miejscowy (organ_id);

-- @blok: akt-miejscowosc
-- Miejscowości, których akt dotyczy. Wiele do wielu — plan zagospodarowania bywa
-- uchwalany dla kilku miejscowości naraz.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.akt_miejscowosc (
  akt_id         bigint      NOT NULL REFERENCES prawo_miejscowe_budowa.akt_miejscowy(id),
  sym            text        NOT NULL REFERENCES prawo_miejscowe_budowa.miejscowosc(sym),
  zrodlo         text        NOT NULL,       -- 'przedmiot' | 'tresc'
  pewnosc        numeric(4,3) NOT NULL DEFAULT 1.000,
  PRIMARY KEY (akt_id, sym)
);

-- @blok: tekst-aktu
-- Pełny tekst wyciągnięty z PDF-a. Jeden wiersz na akt.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.tekst_aktu (
  akt_id         bigint      PRIMARY KEY REFERENCES prawo_miejscowe_budowa.akt_miejscowy(id),
  tekst          text        NOT NULL,
  liczba_znakow  integer     NOT NULL,
  liczba_stron   integer,
  zrodlo         text        NOT NULL DEFAULT 'pdftotext -layout',
  bieg           text        NOT NULL,
  CONSTRAINT tekst_aktu_dlugosc_chk CHECK (liczba_znakow > 0)
);

-- @blok: jednostka-redakcyjna
-- Podział tekstu na paragrafy, ustępy, punkty i litery (etap 5).
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.jednostka_redakcyjna (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id         bigint      NOT NULL REFERENCES prawo_miejscowe_budowa.akt_miejscowy(id),
  rodzic_id      bigint      REFERENCES prawo_miejscowe_budowa.jednostka_redakcyjna(id),
  poziom         text        NOT NULL,       -- paragraf | ustep | punkt | litera | tiret
  oznaczenie     text        NOT NULL,       -- '1', '2a', 'b'
  sciezka        text        NOT NULL,       -- '§ 1 ust. 2 pkt 3'
  tekst          text        NOT NULL,
  kolejnosc      integer     NOT NULL,
  bieg           text        NOT NULL,
  CONSTRAINT jednostka_red_poziom_chk
    CHECK (poziom IN ('paragraf','ustep','punkt','litera','tiret','zalacznik')),
  CONSTRAINT jednostka_red_bez_petli CHECK (rodzic_id IS NULL OR rodzic_id <> id)
);

CREATE INDEX IF NOT EXISTS jednostka_red_akt_idx
  ON prawo_miejscowe_budowa.jednostka_redakcyjna (akt_id, kolejnosc);
CREATE INDEX IF NOT EXISTS jednostka_red_rodzic_idx
  ON prawo_miejscowe_budowa.jednostka_redakcyjna (rodzic_id);

-- @blok: podstawa-prawna
-- Ustawa albo rozporządzenie powołane w nagłówku („Na podstawie …”). `akt_powszechny_id`
-- wiąże z aktem powszechnym z `akty.akt` po adresie Dziennika Ustaw; puste, dopóki
-- adres nie został rozwiązany — nic nie jest zgadywane.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.podstawa_prawna (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id         bigint      NOT NULL REFERENCES prawo_miejscowe_budowa.akt_miejscowy(id),
  rodzaj         text        NOT NULL,       -- ustawa | rozporzadzenie
  wydawca        text,                       -- przy rozporządzeniu
  tytul          text,
  data_aktu      date,
  adres_surowy   text,                       -- treść nawiasu z nagłówka
  dziennik       text,                       -- 'Dz.U.'
  dzu_rok        integer,
  dzu_pozycja    integer,
  akt_powszechny_id bigint   REFERENCES akty.akt(id),
  pewnosc        numeric(4,3) NOT NULL DEFAULT 1.000,
  kolejnosc      integer     NOT NULL DEFAULT 0,
  bieg           text        NOT NULL,
  CONSTRAINT podstawa_rodzaj_chk CHECK (rodzaj IN ('ustawa','rozporzadzenie'))
);

CREATE INDEX IF NOT EXISTS podstawa_akt_idx
  ON prawo_miejscowe_budowa.podstawa_prawna (akt_id);
CREATE INDEX IF NOT EXISTS podstawa_akt_powszechny_idx
  ON prawo_miejscowe_budowa.podstawa_prawna (akt_powszechny_id);
CREATE INDEX IF NOT EXISTS podstawa_adres_idx
  ON prawo_miejscowe_budowa.podstawa_prawna (dzu_rok, dzu_pozycja);

-- @blok: powiazanie-aktu
-- Krawędź między aktami miejscowymi: akt zmieniający → zmieniany, rozstrzygnięcie
-- nadzorcze wojewody → uchwała, której dotyczy, obwieszczenie → tekst jednolity.
-- `akt_docelowy_id` puste, gdy akt wskazany w treści nie został jeszcze odnaleziony;
-- wtedy zostaje sam opis w kolumnach `docelowy_*`.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.powiazanie_aktu (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id         bigint      NOT NULL REFERENCES prawo_miejscowe_budowa.akt_miejscowy(id),
  akt_docelowy_id bigint     REFERENCES prawo_miejscowe_budowa.akt_miejscowy(id),
  rola           text        NOT NULL,
  docelowy_numer text,                       -- numer aktu wskazanego w treści
  docelowy_organ text,
  docelowy_data_podjecia date,
  zrodlo_odnosnika text,                     -- 'naglowek' | 'tresc:stwierdzam-niewaznosc'
  pewnosc        numeric(4,3) NOT NULL DEFAULT 1.000,
  bieg           text        NOT NULL,
  CONSTRAINT powiazanie_rola_chk
    CHECK (rola IN ('zmienia','uchyla','stwierdza-niewaznosc','tekst-jednolity','dotyczy')),
  CONSTRAINT powiazanie_bez_petli
    CHECK (akt_docelowy_id IS NULL OR akt_docelowy_id <> akt_id)
);

CREATE INDEX IF NOT EXISTS powiazanie_akt_idx
  ON prawo_miejscowe_budowa.powiazanie_aktu (akt_id);
CREATE INDEX IF NOT EXISTS powiazanie_docelowy_idx
  ON prawo_miejscowe_budowa.powiazanie_aktu (akt_docelowy_id);

-- @blok: kolejka-reczna
-- Czego rozbiór nie rozstrzygnął: organ nierozpoznany, nazwa gminy niejednoznaczna,
-- nagłówek niepełny. Nie zgadujemy — odkładamy tutaj z powodem.
CREATE TABLE IF NOT EXISTS prawo_miejscowe_budowa.kolejka_reczna (
  id             bigint      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  klucz          text,                       -- adres publikacyjny, gdy znany
  plik_zrodlowy  text,
  obszar         text        NOT NULL,       -- naglowek | terytorium | powiazanie
  powod          text        NOT NULL,
  szczegoly      jsonb,
  stan           text        NOT NULL DEFAULT 'otwarte',
  bieg           text        NOT NULL,
  utworzono      timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT kolejka_obszar_chk CHECK (obszar IN ('naglowek','terytorium','powiazanie','tekst')),
  CONSTRAINT kolejka_stan_chk CHECK (stan IN ('otwarte','rozstrzygniete','odrzucone'))
);

CREATE INDEX IF NOT EXISTS kolejka_stan_idx
  ON prawo_miejscowe_budowa.kolejka_reczna (obszar, stan);

COMMENT ON TABLE prawo_miejscowe_budowa.jednostka_terytorialna IS
  'Drzewo podziału terytorialnego z rejestru TERC (GUS). Własne, niezależne od wspolne.wlasciwosc_miejscowa, która wisi przy sądach i nie ma kodów TERYT.';
COMMENT ON TABLE prawo_miejscowe_budowa.akt_miejscowy IS
  'Akt prawa miejscowego. Klucz naturalny: województwo-rok-pozycja.';
COMMENT ON COLUMN prawo_miejscowe_budowa.akt_miejscowy.bieg IS
  'Oznaczenie biegu ładowania. Cofnięcie: DELETE ... WHERE bieg = ''…''.';

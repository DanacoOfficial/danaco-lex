-- ---------------------------------------------------------------------------
-- danaco-lex · 04 · słownik gałęzi prawa i taksonomia sądów
-- Uruchamiane w bazie `lex`.
-- Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 4.3
--
-- Słownik gałęzi NIE JEST zatwierdzony przez Operatora. Ładowacz wczytuje
-- dziesięć gałęzi z pliku roboczego z flagą zatwierdzony = false; publikacja
-- z rozdz. 15 odmawia zmiany nazw schematów, dopóki flaga nie jest prawdziwa
-- dla wszystkich gałęzi.
-- ---------------------------------------------------------------------------

-- --- metryka słowników -----------------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.slownik_meta (
  slownik     text PRIMARY KEY,
  plik        text NOT NULL,
  wersja      text,
  rekordow    bigint NOT NULL,
  wczytano    timestamptz NOT NULL DEFAULT now(),
  uwagi       jsonb NOT NULL DEFAULT '{}'::jsonb
);
COMMENT ON TABLE wspolne.slownik_meta IS 'Co, skąd i ile wczytano do każdego słownika wspólnego — metryka etapu rozdz. 4.3.';

-- --- gałęzie prawa ---------------------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.galaz (
  kod          text PRIMARY KEY,
  nazwa        text NOT NULL,
  kolejnosc    int  NOT NULL,
  zatwierdzony boolean NOT NULL DEFAULT false,
  zrodlo       text NOT NULL,
  wersja       text NOT NULL
);
COMMENT ON TABLE  wspolne.galaz IS 'Dziesięć gałęzi prawa. [DO DECYZJI OPERATORA] — słownik nie jest zatwierdzony, blokuje drzewo aktów (rozdz. 14.1) i przekrój gałęzi orzeczeń.';
COMMENT ON COLUMN wspolne.galaz.zatwierdzony IS 'Fałsz do czasu decyzji Operatora. Publikacja z rozdz. 15 sprawdza tę flagę.';

-- --- dziedziny (poziom drugi) ---------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.dziedzina (
  kod          text PRIMARY KEY,
  galaz_kod    text NOT NULL REFERENCES wspolne.galaz(kod) ON UPDATE CASCADE,
  nazwa        text NOT NULL,
  kolejnosc    int  NOT NULL,
  zatwierdzony boolean NOT NULL DEFAULT false
);
CREATE INDEX IF NOT EXISTS dziedzina_galaz_idx ON wspolne.dziedzina (galaz_kod);
COMMENT ON TABLE wspolne.dziedzina IS 'Poziom drugi słownika: 60 dziedzin. Zależne od zatwierdzenia gałęzi.';

-- --- kody repertorium ------------------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.kod_repertorium (
  kod      text PRIMARY KEY,
  orzeczen bigint NOT NULL DEFAULT 0,
  organy   jsonb  NOT NULL DEFAULT '{}'::jsonb
);
COMMENT ON TABLE wspolne.kod_repertorium IS 'Kody repertorium z sygnatur wraz z rozkładem na organy. Dają gałąź dla 98 % orzeczeń.';

-- Jeden kod repertorium może wskazywać więcej niż jedną dziedzinę (np. RC).
CREATE TABLE IF NOT EXISTS wspolne.dziedzina_kod_repertorium (
  dziedzina_kod text NOT NULL REFERENCES wspolne.dziedzina(kod) ON UPDATE CASCADE ON DELETE CASCADE,
  kod           text NOT NULL,
  PRIMARY KEY (dziedzina_kod, kod)
);
CREATE INDEX IF NOT EXISTS dziedzina_kod_rep_kod_idx ON wspolne.dziedzina_kod_repertorium (kod);

-- Sygnał drugiego poziomu: akty powoływane w orzeczeniach danej dziedziny.
CREATE TABLE IF NOT EXISTS wspolne.dziedzina_akt_sygnal (
  dziedzina_kod         text NOT NULL REFERENCES wspolne.dziedzina(kod) ON UPDATE CASCADE ON DELETE CASCADE,
  akt_skrot             text NOT NULL,
  orzeczen_powolujacych bigint NOT NULL,
  PRIMARY KEY (dziedzina_kod, akt_skrot)
);
COMMENT ON TABLE wspolne.dziedzina_akt_sygnal IS 'Rozkład aktów powoływanych, liczony na 17 413 384 powiązaniach orzeczenie-przepis. Sygnał średniej pewności: podnosi gałąź poboczną do wiodącej tylko przy zgodzie z kodem organu.';

-- --- progi pewności przypisania -------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.prog_pewnosci (
  zrodlo   text PRIMARY KEY,
  pewnosc  text NOT NULL CHECK (pewnosc IN ('wysoka','srednia','niska')),
  tryb     text NOT NULL
);
COMMENT ON TABLE wspolne.prog_pewnosci IS 'Kiedy przypisanie gałęzi idzie automatem, kiedy na przegląd wyrywkowy, a kiedy zawsze do człowieka.';

-- --- właściwość rzeczowa ---------------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.wlasciwosc_rzeczowa (
  kod               text PRIMARY KEY,
  nazwa             text NOT NULL,
  opis              text,
  galaz_kod         text REFERENCES wspolne.galaz(kod) ON UPDATE CASCADE,
  poza_podzialem    boolean NOT NULL DEFAULT false,
  powod             text,
  wydzialow_w_bazie int,
  CHECK (poza_podzialem OR galaz_kod IS NOT NULL)
);
COMMENT ON TABLE  wspolne.wlasciwosc_rzeczowa IS '26 pozycji właściwości rzeczowej wydziałów; 22 przypisane do gałęzi, 4 poza podziałem (komórki nieorzecznicze).';
COMMENT ON COLUMN wspolne.wlasciwosc_rzeczowa.poza_podzialem IS 'Prawda dla komórek, które nie rozpoznają spraw — nie mają gałęzi z definicji, nie przez brak rozstrzygnięcia.';

-- --- sądy ------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.sad (
  id                    bigint PRIMARY KEY,
  klucz                 text   NOT NULL UNIQUE,
  rodzaj                text   NOT NULL,
  szczebel              text   NOT NULL
                        CHECK (szczebel IN ('rejonowy','okregowy','apelacyjny',
                                            'wojewodzki','najwyzszy','inny')),
  nazwa                 text   NOT NULL,
  nazwa_skrocona        text,
  ulica                 text,
  nr_domu               text,
  kod_pocztowy          text,
  miejscowosc           text,
  wojewodztwo           text,
  telefon               text,
  faks                  text,
  email                 text,
  www                   text,
  nip                   text,
  regon                 text,
  epuap                 text,
  jednostka_nadrzedna_id bigint,
  -- z drzewo-sadow.json: przodek szczebla apelacyjnego i okręgowego
  apelacja_id           bigint REFERENCES wspolne.sad(id) ON UPDATE CASCADE,
  okreg_id              bigint REFERENCES wspolne.sad(id) ON UPDATE CASCADE,
  aktywna               boolean NOT NULL DEFAULT true,
  zrodlo_url            text,
  pobrano               timestamptz
);
CREATE INDEX IF NOT EXISTS sad_szczebel_idx    ON wspolne.sad (szczebel);
CREATE INDEX IF NOT EXISTS sad_apelacja_idx    ON wspolne.sad (apelacja_id);
CREATE INDEX IF NOT EXISTS sad_okreg_idx       ON wspolne.sad (okreg_id);
CREATE INDEX IF NOT EXISTS sad_nazwa_trgm_idx  ON wspolne.sad USING gin (nazwa gin_trgm_ops);
COMMENT ON TABLE  wspolne.sad IS '396 sądów z apelacją i okręgiem wyliczonymi z drzewo-sadow.json.';
COMMENT ON COLUMN wspolne.sad.apelacja_id IS 'Sąd apelacyjny będący przodkiem w drzewie; NULL dla sądów najwyższych szczebli i Trybunału.';

-- --- wydziały --------------------------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.wydzial (
  id             bigint PRIMARY KEY,
  jednostka_id   bigint NOT NULL,
  sad_id         bigint REFERENCES wspolne.sad(id) ON UPDATE CASCADE,
  klucz          text,
  numer          text,
  numer_arabski  int,
  nazwa          text NOT NULL,
  rodzaj_spraw   text REFERENCES wspolne.wlasciwosc_rzeczowa(kod) ON UPDATE CASCADE,
  ulica          text,
  nr_domu        text,
  kod_pocztowy   text,
  miejscowosc    text,
  telefon        text,
  faks           text,
  email          text,
  przewodniczacy text,
  aktywna        boolean NOT NULL DEFAULT true,
  zrodlo_url     text,
  pobrano        timestamptz
);
CREATE INDEX IF NOT EXISTS wydzial_sad_idx    ON wspolne.wydzial (sad_id);
CREATE INDEX IF NOT EXISTS wydzial_rodzaj_idx ON wspolne.wydzial (rodzaj_spraw);
COMMENT ON TABLE  wspolne.wydzial IS '2 191 wydziałów. Część wskazuje jednostki spoza wykazu sądów (prokuratury) — wtedy sad_id jest puste, a jednostka_id zostaje.';
COMMENT ON COLUMN wspolne.wydzial.sad_id IS 'Wypełnione tylko wtedy, gdy jednostka_id wskazuje sąd z wspolne.sad.';

-- --- właściwość miejscowa --------------------------------------------------
CREATE TABLE IF NOT EXISTS wspolne.wlasciwosc_miejscowa (
  id             bigint PRIMARY KEY,
  jednostka_id   bigint NOT NULL,
  sad_id         bigint REFERENCES wspolne.sad(id) ON UPDATE CASCADE,
  wydzial_id     bigint REFERENCES wspolne.wydzial(id) ON UPDATE CASCADE,
  rodzaj_obszaru text NOT NULL CHECK (rodzaj_obszaru IN ('gmina','miejscowosc','dzielnica')),
  nazwa_obszaru  text NOT NULL,
  nazwa_norm     text NOT NULL,
  teryt          text,
  aktywna        boolean NOT NULL DEFAULT true,
  zrodlo_url     text,
  pobrano        timestamptz
);
CREATE INDEX IF NOT EXISTS wlasc_miejsc_sad_idx   ON wspolne.wlasciwosc_miejscowa (sad_id);
CREATE INDEX IF NOT EXISTS wlasc_miejsc_norm_idx  ON wspolne.wlasciwosc_miejscowa (nazwa_norm);
CREATE INDEX IF NOT EXISTS wlasc_miejsc_teryt_idx ON wspolne.wlasciwosc_miejscowa (teryt);
COMMENT ON TABLE wspolne.wlasciwosc_miejscowa IS '10 074 pozycji właściwości miejscowej. Jak w wydziałach: sad_id puste, gdy jednostka to prokuratura.';

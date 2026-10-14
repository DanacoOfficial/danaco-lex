-- Akty nadzoru nad samorzadem: rozstrzygniecia nadzorcze wojewodow i uchwaly
-- kolegiow regionalnych izb obrachunkowych.
--
-- Osobny schemat, nie prawo miejscowe: to nie sa akty prawa miejscowego, tylko
-- rozstrzygniecia organu nadzoru **o** aktach prawa miejscowego. Laczy je z nim
-- kanal ogloszenia (wojewodzki dziennik urzedowy), nie charakter.
CREATE SCHEMA IF NOT EXISTS nadzor_budowa;

CREATE TABLE IF NOT EXISTS nadzor_budowa.akt_nadzoru (
    id              bigserial PRIMARY KEY,
    nr              bigint UNIQUE,              -- numer DanacoLex, nadawany osobnym biegiem
    rodzaj          text NOT NULL,              -- rozstrzygniecie_nadzorcze | uchwala_rio
    wojewodztwo     text NOT NULL,
    organ           text,                       -- wojewoda albo kolegium izby
    sygnatura       text,
    tytul           text,
    przedmiot       text,
    data_aktu       date,
    data_publikacji date,
    rok             integer NOT NULL,
    pozycja         integer NOT NULL,
    publikator      text,
    plik_zrodlowy   text,
    znakow_tresci   integer DEFAULT 0,
    bieg            text NOT NULL,
    UNIQUE (rodzaj, wojewodztwo, rok, pozycja)
);

CREATE TABLE IF NOT EXISTS nadzor_budowa.tresc (
    akt_id bigint PRIMARY KEY REFERENCES nadzor_budowa.akt_nadzoru(id),
    tekst  text NOT NULL
);

GRANT USAGE ON SCHEMA nadzor_budowa TO lex_odczyt;
GRANT SELECT ON ALL TABLES IN SCHEMA nadzor_budowa TO lex_odczyt;

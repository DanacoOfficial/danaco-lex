-- Pismiennictwo prawnicze z otwartych repozytoriow: Biblioteka Nauki, DOAJ,
-- repozytoria uczelniane (AMUR, UŁ, CEON).
--
-- Osobny schemat, nie `pismiennictwo.publikacja`: tamta tabela trzyma pozycje
-- **cytowane** przez komentarze (autor, wydawnictwo, rok) i ma cztery kolumny.
-- Tutaj wchodza pelne teksty artykulow na licencjach otwartych — inny byt,
-- inna metryka, inne prawa do uzytku.
CREATE SCHEMA IF NOT EXISTS pismiennictwo_otwarte_budowa;

CREATE TABLE IF NOT EXISTS pismiennictwo_otwarte_budowa.artykul (
    id            bigserial PRIMARY KEY,
    nr            bigint UNIQUE,          -- numer DanacoLex
    zrodlo        text NOT NULL,          -- bibliotekanauki | doaj | oai-amur | oai-ul | oai-ceon
    klucz_zrodla  text NOT NULL,
    tytul         text,
    autorzy       text,
    rok           integer,
    czasopismo    text,
    doi           text,
    licencja      text,                   -- bierzemy wylacznie licencje otwarte
    slowa_kluczowe text[],
    jezyk         text,
    znakow_tresci integer DEFAULT 0,
    bieg          text NOT NULL,
    UNIQUE (zrodlo, klucz_zrodla)
);

CREATE TABLE IF NOT EXISTS pismiennictwo_otwarte_budowa.tresc (
    artykul_id bigint PRIMARY KEY REFERENCES pismiennictwo_otwarte_budowa.artykul(id),
    tekst      text NOT NULL
);

GRANT USAGE ON SCHEMA pismiennictwo_otwarte_budowa TO lex_odczyt;
GRANT SELECT ON ALL TABLES IN SCHEMA pismiennictwo_otwarte_budowa TO lex_odczyt;

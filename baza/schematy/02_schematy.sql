-- ---------------------------------------------------------------------------
-- danaco-lex · 02 · schematy
-- Uruchamiane w bazie `lex`.
-- Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 4.1 — sześć schematów.
--
-- Klucze obce między schematami działają, bo to jeden klaster i jedna baza.
-- Kolejność zależności: wspolne ← akty ← orzecznictwo ← pismiennictwo ← repozytorium.
-- ---------------------------------------------------------------------------

CREATE SCHEMA IF NOT EXISTS wspolne       AUTHORIZATION lex_budowa;
CREATE SCHEMA IF NOT EXISTS akty          AUTHORIZATION lex_budowa;
CREATE SCHEMA IF NOT EXISTS orzecznictwo  AUTHORIZATION lex_budowa;
CREATE SCHEMA IF NOT EXISTS pismiennictwo AUTHORIZATION lex_budowa;
CREATE SCHEMA IF NOT EXISTS repozytorium  AUTHORIZATION lex_budowa;

-- Schemat roboczy budowy orzecznictwa. Publikacja z rozdz. 15 przenosi
-- zawartość do `orzecznictwo` i ten schemat znika.
CREATE SCHEMA IF NOT EXISTS orzecznictwo_budowa AUTHORIZATION lex_budowa;

-- Założone puste; zasilane w osobnym zleceniu (rozdz. 4.1).
CREATE SCHEMA IF NOT EXISTS interpretacje AUTHORIZATION lex_budowa;
CREATE SCHEMA IF NOT EXISTS instytucje    AUTHORIZATION lex_budowa;

COMMENT ON SCHEMA wspolne       IS 'Rejestr numerów DanacoLex, słownik gałęzi i dziedzin, taksonomia sądów, kolejka ręczna, dziennik biegów. Zależy od niczego.';
COMMENT ON SCHEMA akty          IS 'Akt, oznaczenia, wersje, jednostki redakcyjne, brzmienia, pełny tekst aktu (rozdz. 5). Zależy od: wspolne.';
COMMENT ON SCHEMA orzecznictwo  IS 'Orzeczenie z treścią, przepis główny, cytowania (rozdz. 6, 8, 9). Zależy od: wspolne, akty.';
COMMENT ON SCHEMA pismiennictwo IS 'Tezy, autotezy, linie orzecznicze źródłowe i budowane, komentarze (rozdz. 7, 9). Zależy od: orzecznictwo, akty.';
COMMENT ON SCHEMA repozytorium  IS 'Węzły dwóch drzew z licznikami (rozdz. 14). Zależy od wszystkich powyższych.';
COMMENT ON SCHEMA orzecznictwo_budowa IS 'Schemat roboczy budowy orzecznictwa; publikacja z rozdz. 15 przenosi zawartość do orzecznictwo.';
COMMENT ON SCHEMA interpretacje IS 'Założony pusty — interpretacje podatkowe, osobne zlecenie (rozdz. 4.1).';
COMMENT ON SCHEMA instytucje    IS 'Założony pusty — instytucje, osobne zlecenie (rozdz. 4.1).';

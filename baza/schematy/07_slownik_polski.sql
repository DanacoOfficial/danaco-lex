-- ---------------------------------------------------------------------------
-- danaco-lex · 07 · konfiguracja wyszukiwania pełnotekstowego `polski`
-- Uruchamiane w bazie `lex`, po baza/przygotuj_slownik_polski.sh.
-- Źródło ustaleń: PLAN-BUDOWY-I-INDEKSACJI.md, rozdz. 3.2
--
-- Słowa idą przez słownik Hunspella, a czego on nie rozpozna — przez `simple`,
-- żeby żaden wyraz nie wypadł z indeksu.
-- ---------------------------------------------------------------------------

DROP TEXT SEARCH CONFIGURATION IF EXISTS public.polski CASCADE;
DROP TEXT SEARCH DICTIONARY   IF EXISTS public.hunspell_pl;

CREATE TEXT SEARCH DICTIONARY public.hunspell_pl (
  TEMPLATE  = ispell,
  DictFile  = pl_pl,
  AffFile   = pl_pl,
  StopWords = polski
);

COMMENT ON TEXT SEARCH DICTIONARY public.hunspell_pl IS
  'Hunspell pl_PL bez reguły przedrostka PFX b — bez niej „czyn dozwolony" trafiał na zapytanie „czyn niedozwolony".';

CREATE TEXT SEARCH CONFIGURATION public.polski (COPY = simple);

ALTER TEXT SEARCH CONFIGURATION public.polski
  ALTER MAPPING FOR asciiword, asciihword, hword_asciipart,
                    word, hword, hword_part
  WITH hunspell_pl, simple;

COMMENT ON TEXT SEARCH CONFIGURATION public.polski IS
  'Polszczyzna: temat z Hunspella, domknięcie przez simple. Konfiguracja domyślna bazy lex.';

ALTER DATABASE lex SET default_text_search_config = 'public.polski';

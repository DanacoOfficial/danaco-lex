-- Funkcje wspólne dla rozdz. 10 i 11 planu budowy i indeksacji.
-- Wszystkie IMMUTABLE i PARALLEL SAFE, bo stoją pod indeksami funkcyjnymi.
-- Wczytywane przez danacolex_nr.py i buduj_indeksy.py przed czymkolwiek innym.

-- Normalizacja numeru przepisu — jedna reguła dla toru dosłownego w bazie i poza nią.
-- Wzorzec: katalogowanie/tor_doslowny.py::norm_numer oraz baza/indeksy/normalizacja.py.
--   „ Art. 398⁹ ” → „art.398_9”… nie: wejściem jest sam numer, nie oznaczenie,
--   więc „398⁹” → „398_9”, „415 ” → „415”, „12.” → „12”.
CREATE OR REPLACE FUNCTION wspolne.numer_doslowny(w text) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $funkcja$
  SELECT regexp_replace(
           translate(
             regexp_replace(
               replace(lower(btrim(w, E' \t\n\r\f\v')), ' ', ''),
               '([⁰¹²³⁴⁵⁶⁷⁸⁹])', '_\1', 'g'),
             '⁰¹²³⁴⁵⁶⁷⁸⁹', '0123456789'),
           '[.[:space:]]+$', '');
$funkcja$;

COMMENT ON FUNCTION wspolne.numer_doslowny(text) IS
  'Numer przepisu w postaci dosłownej: małe litery, bez spacji, indeks górny jako _cyfra, bez kropki końcowej. Zgodna z katalogowanie/tor_doslowny.py.';

-- Numer artykułu wyjęty z oznaczenia („art. 415 § 1” → „415”).
-- Odpowiednik RX_NUM z toru dosłownego; NULL, gdy oznaczenie numeru nie niesie.
CREATE OR REPLACE FUNCTION wspolne.numer_z_oznaczenia(w text) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $funkcja$
  SELECT wspolne.numer_doslowny(
           (regexp_match(w, '(?:art\.?|§)\s*([0-9]+[a-z]*(?:\s*[⁰¹²³⁴⁵⁶⁷⁸⁹]|\^[0-9]+|_[0-9]+)?)', 'i'))[1]);
$funkcja$;

-- Segment adresu trwałego jednostki redakcyjnej: „/akty/DU/1964/93/art-415” (plan 10.2).
-- Poziom daje przedrostek, numer kanoniczny — resztę. Paragraf zapisany słowem,
-- żeby adres dawał się wpisać z klawiatury i przeszedł przez adres URL bez ucieczek.
CREATE OR REPLACE FUNCTION wspolne.adres_segment(poziom text, numer_kanon text) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $funkcja$
  SELECT btrim(
           CASE lower(coalesce(poziom, ''))
             WHEN 'artykul'  THEN 'art'
             WHEN 'paragraf' THEN 'par'
             WHEN 'ustep'    THEN 'ust'
             WHEN 'punkt'    THEN 'pkt'
             WHEN 'litera'   THEN 'lit'
             WHEN 'ksiega'   THEN 'ks'
             WHEN 'tytul'    THEN 'tyt'
             WHEN 'dzial'    THEN 'dz'
             WHEN 'rozdzial' THEN 'rozdz'
             WHEN 'oddzial'  THEN 'oddz'
             WHEN 'czesc'    THEN 'cz'
             WHEN ''         THEN 'jedn'
             ELSE left(regexp_replace(lower(poziom), '[^a-z0-9]+', '', 'g'), 6)
           END
           || '-' ||
           regexp_replace(
             regexp_replace(
               replace(wspolne.numer_doslowny(numer_kanon), '§', '-par-'),
               '[^a-z0-9_-]+', '-', 'g'),
             '(^-+)|(-+$)', '', 'g'),
         '-');
$funkcja$;

COMMENT ON FUNCTION wspolne.adres_segment(text, text) IS
  'Ostatni segment adresu trwałego jednostki redakcyjnej — plan 10.2.';

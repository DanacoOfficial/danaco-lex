-- Rozdz. 11 — tor dosłowny w bazie, w miejsce pliku
-- `zrodla/wyciag/wektory/indeks-doslowny.json` (55 164 klucze, adresowane 4/4).
--
-- Klucz tamtego indeksu ma postać `skrót_aktu|numer`, z numerem znormalizowanym
-- tak samo jak tutaj (`398⁹` → `398_9`). Zgodność wyników sprawdza
-- porownaj_tor_doslowny.py, porównując zbiory kluczy jeden do jednego.

-- @blok: funkcja
-- Wejście: skrót aktu z zapytania i numer przepisu. Wyjście: jednostki redakcyjne
-- z numerem DanacoLex i adresem trwałym, uporządkowane jak w akcie.
CREATE OR REPLACE FUNCTION wspolne.przepis_doslownie(skrot text, numer text)
RETURNS TABLE (nr bigint, jednostka_id bigint, eli text, oznaczenie text,
               tytul text, adres_trwaly text)
LANGUAGE sql STABLE PARALLEL SAFE AS $funkcja$
  SELECT j.nr, j.id, a.eli, j.oznaczenie, j.tytul, i.adres_trwaly
    FROM akty.akt_oznaczenie ao
    JOIN akty.akt a       ON a.id = ao.akt_id
    JOIN akty.jednostka j ON j.akt_id = ao.akt_id
    LEFT JOIN wspolne.indeks i ON i.nr = j.nr
   WHERE lower(ao.oznaczenie) = lower(btrim(skrot))
     AND wspolne.numer_doslowny(j.numer_kanon) = wspolne.numer_doslowny(numer)
   ORDER BY a.eli, j.pozycja;
$funkcja$;

COMMENT ON FUNCTION wspolne.przepis_doslownie(text, text) IS
  'Tor dosłowny dla zapytania adresowanego („art. 415 kc”) — zastępuje indeks-doslowny.json.';

-- @blok: wykaz-kluczy
-- Ten sam zbiór kluczy, co w pliku poza bazą, do porównania jeden do jednego.
COPY (
  SELECT lower(ao.oznaczenie) || '|' || wspolne.numer_doslowny(j.numer_kanon) AS klucz,
         count(*) AS jednostek
    FROM akty.akt_oznaczenie ao
    JOIN akty.jednostka j ON j.akt_id = ao.akt_id
   WHERE wspolne.numer_doslowny(j.numer_kanon) <> ''
   GROUP BY 1
) TO STDOUT WITH (FORMAT csv, HEADER);

-- @blok: wzorce
-- Cztery zapytania adresowane, na których zmierzono 4/4 poza bazą.
SELECT 'art. 415 kc'      AS zapytanie, count(*) AS trafien FROM wspolne.przepis_doslownie('KC', '415')
UNION ALL
SELECT 'art. 233 kpc',    count(*) FROM wspolne.przepis_doslownie('KPC', '233')
UNION ALL
SELECT 'art. 7 kpa',      count(*) FROM wspolne.przepis_doslownie('KPA', '7')
UNION ALL
SELECT 'art. 398⁹ kpc',   count(*) FROM wspolne.przepis_doslownie('KPC', '398⁹');

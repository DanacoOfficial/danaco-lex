-- Tytuł linii budowanej (decyzja 44). Linia powstaje wokół orzeczenia cytowanego
-- przez inne sądy, więc tytułem jest adres przepisu plus sygnatura tego orzeczenia.
-- Bez tytułu linia nie daje się pokazać w wynikach wyszukiwania.
\timing on
BEGIN;

UPDATE pismiennictwo.linia l
   SET tytul = z.tytul,
       dziedzina = CASE WHEN l.dziedzina = '' THEN z.galaz ELSE l.dziedzina END,
       zagadnienie = CASE WHEN l.zagadnienie = '' THEN z.zagadnienie ELSE l.zagadnienie END
  FROM (
    SELECT l2.id,
           trim(
             CASE WHEN j.numer_kanon IS NOT NULL AND a.skrot IS NOT NULL
                  THEN 'art. ' || j.numer_kanon || ' ' || a.skrot || ' — ' ELSE '' END
             || 'linia wokół ' || o.sygnatura
             || CASE WHEN nullif(o.organ,'') IS NOT NULL OR o.data_orzeczenia IS NOT NULL
                     THEN ' (' || concat_ws(', ', nullif(o.organ,''),
                            to_char(o.data_orzeczenia,'YYYY-MM-DD')) || ')'
                     ELSE '' END
           ) AS tytul,
           coalesce(o.galaz,'') AS galaz,
           coalesce(left(j.tytul, 300),'') AS zagadnienie
      FROM pismiennictwo.linia l2
      JOIN orzecznictwo.orzeczenie o ON o.nr = l2.orzeczenie_wiodace
      LEFT JOIN akty.jednostka j ON j.id = l2.jednostka_id
      LEFT JOIN akty.akt a ON a.id = j.akt_id
     WHERE l2.pochodzenie = 'linia_z_cytowan' AND l2.tytul = ''
  ) z
 WHERE l.id = z.id;

-- linie bez orzeczenia wiodącego (800 sztuk) — tytuł z klucza, żeby nie zostały puste
UPDATE pismiennictwo.linia
   SET tytul = 'linia budowana ' || klucz
 WHERE pochodzenie = 'linia_z_cytowan' AND tytul = '';

COMMIT;

SELECT count(*) AS bez_tytulu FROM pismiennictwo.linia WHERE tytul = '';
SELECT tytul, cytowan, wiazan_mocnych, ugruntowana
  FROM pismiennictwo.linia WHERE pochodzenie = 'linia_z_cytowan'
 ORDER BY cytowan DESC LIMIT 8;

-- Poprawka 15.09 04:40: 2 313 linii ma jednostkę, ale akt bez skrótu — tytuł wyszedł
-- bez adresu przepisu. Dla nich adresem jest oznaczenie jednostki („art. 99 DU/2025/636”).
UPDATE pismiennictwo.linia l
   SET tytul = j.oznaczenie || ' — ' || l.tytul
  FROM akty.jednostka j
 WHERE j.id = l.jednostka_id
   AND l.pochodzenie = 'linia_z_cytowan'
   AND l.tytul LIKE 'linia wokół%'
   AND j.oznaczenie IS NOT NULL;

-- Pomiary do dokumentacja/KASKADA-FILTROW.md
-- Stan: 16.09.2026, baza lex, uzytkownik lex_budowa

-- === 10.1 Stan haseł wydawcy ===
SELECT count(*) FROM wspolne.haslo_przedmiotowe;                   -- 2 476
SELECT count(*) AS powiazan, count(DISTINCT akt_id) AS aktow
  FROM akty.akt_haslo;                                             -- 362 516 / 136 561
SELECT count(*) AS bez_hasla FROM akty.akt a
 WHERE NOT EXISTS (SELECT 1 FROM akty.akt_haslo h WHERE h.akt_id = a.id);  -- 27 873
SELECT round(avg(n),2), max(n) FROM (
  SELECT akt_id, count(*) n FROM akty.akt_haslo GROUP BY 1) t;     -- 2,65 / 107

-- === 10.2 Akty bez hasła — struktura grupy ===
SELECT a.typ, count(*) n, count(*) FILTER (WHERE a.w_mocy) w_mocy
  FROM akty.akt a
 WHERE NOT EXISTS (SELECT 1 FROM akty.akt_haslo ah WHERE ah.akt_id = a.id)
 GROUP BY 1 ORDER BY 2 DESC;

-- === 10.3 Jednostki bez dziedziny ===
SELECT count(*) AS jedn_bez_dziedziny,
       round(100.0*count(*)/(SELECT count(*) FROM akty.jednostka), 2) AS proc
  FROM akty.jednostka j
 WHERE NOT EXISTS (SELECT 1 FROM akty.akt_haslo ah WHERE ah.akt_id = j.akt_id);
                                                                   -- 66 084 / 3,37 %

-- === 10.4 Hasła o postaci nazwy gałęzi ===
SELECT h.nazwa, count(*) n
  FROM wspolne.haslo_przedmiotowe h
  JOIN akty.akt_haslo ah ON ah.haslo_id = h.id
 WHERE h.nazwa LIKE '% prawo' OR h.nazwa LIKE 'prawo %'
 GROUP BY 1 ORDER BY 2 DESC;                                       -- 35 haseł

-- === 10.5 Człon pierwszy — numer jednostki ===
SELECT poziom, count(*),
       count(*) FILTER (WHERE tytul IS NOT NULL AND tytul <> '') AS z_tytulem
  FROM akty.jednostka GROUP BY 1 ORDER BY 2 DESC;

WITH t AS (SELECT numer_kanon, count(*) n
             FROM akty.jednostka WHERE poziom = 'art' GROUP BY 1)
SELECT count(*) AS roznych, sum(n) AS razem, round(avg(n),1) AS sr,
       percentile_disc(0.5) WITHIN GROUP (ORDER BY n) AS mediana, max(n) AS maks
  FROM t;                                                          -- 11 476 / 370 675 / 32,3 / 1 / 12 448

SELECT count(*) FILTER (WHERE numer_kanon ~ '^[0-9]+$')              AS czyste_cyfry,
       count(*) FILTER (WHERE numer_kanon ~ '^[0-9]+[a-ząćęłńóśźż]+$') AS z_litera,
       count(*) FILTER (WHERE numer_kanon ~ '-')                      AS zakres
  FROM akty.jednostka WHERE poziom IN ('art','par');               -- 589 252 / 53 806 / 1 291

-- === 10.6 Człon trzeci — dowód, że `tytul` to incipit ===
SELECT poziom, count(*) n, round(avg(length(tytul))) sr,
       min(length(tytul)) mn, max(length(tytul)) mx,
       count(*) FILTER (WHERE length(tytul) <= 60)   AS do60,
       count(*) FILTER (WHERE tytul ~ '[.:;,]$')     AS konczy_interpunkcja
  FROM akty.jednostka
 WHERE tytul IS NOT NULL AND tytul <> ''
 GROUP BY 1;                                        -- art: 30 385/70/1/1322/12 601/7 755

SELECT oznaczenie, tytul FROM akty.jednostka
 WHERE poziom = 'art' AND tytul IS NOT NULL AND tytul <> '' LIMIT 8;

-- === 10.7 Kaskada — zbiór wzorcowy i kontrolny ===
WITH kand AS (
  SELECT j.id, a.id AS akt_id, a.typ, a.w_mocy
    FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
   WHERE j.poziom = 'art' AND j.numer_kanon = '286')
SELECT (SELECT count(*) FROM kand)                             AS po_numerze,
       (SELECT count(*) FROM kand WHERE typ = 'Ustawa')        AS po_rodzaju,
       (SELECT count(*) FROM kand WHERE typ = 'Ustawa' AND w_mocy) AS po_w_mocy,
       (SELECT count(*) FROM kand k WHERE k.typ = 'Ustawa' AND EXISTS (
          SELECT 1 FROM akty.akt_haslo ah
            JOIN wspolne.haslo_przedmiotowe h ON h.id = ah.haslo_id
           WHERE ah.akt_id = k.akt_id AND h.nazwa = 'karne prawo')) AS po_hasle_karne,
       (SELECT count(*) FROM kand k WHERE NOT EXISTS (
          SELECT 1 FROM akty.akt_haslo ah WHERE ah.akt_id = k.akt_id)) AS bez_hasla;
                                                    -- 70 / 39 / 31 / 4 / 0

-- === 10.8 Składy pozostałe ===
SELECT count(*), count(*) FILTER (WHERE typ IS NOT NULL)                AS z_typem,
       count(*) FILTER (WHERE przedmiot IS NOT NULL AND przedmiot <> '') AS z_przedmiotem,
       count(*) FILTER (WHERE podzial_redakcyjny IS NOT NULL)           AS z_podzialem
  FROM prawo_miejscowe_budowa.akt_miejscowy;        -- 1 637 472 / 1 407 867 / 1 595 076 / 243 556

SELECT count(*) AS ani_jedno FROM prawo_miejscowe_budowa.akt_miejscowy a
 WHERE podzial_redakcyjny IS NULL AND NOT EXISTS (
   SELECT 1 FROM prawo_miejscowe_budowa.jednostka_redakcyjna j WHERE j.akt_id = a.id);
                                                    -- 103 893 (16.09; wartosc ruchoma - petla ciecia prawa miejscowego biegnie)

SELECT count(*), count(*) FILTER (WHERE rodzaj IS NOT NULL)     AS z_rodzajem,
       count(*) FILTER (WHERE rodzaj_kod IS NOT NULL)           AS z_kodem
  FROM prawo_ue_budowa.akt_ue;                      -- 105 446 / 0 / 105 446

SELECT count(*), count(DISTINCT akt_id) FROM prawo_ue_budowa.deskryptor_eurovoc;
                                                    -- 650 076 / 100 127

SELECT count(*), count(*) FILTER (WHERE typ IS NOT NULL) AS z_typem,
       count(*) FILTER (WHERE tytul IS NOT NULL)         AS z_tytulem
  FROM dzienniki_resortowe_budowa.akt_resortowy;    -- 28 409 / 21 176 / 26 524

-- === 10.9 Długość tekstu wektora ===
WITH p AS (
  SELECT a.typ, coalesce(a.skrot, left(a.tytul,90)) AS nazwa, j.oznaczenie,
         left(coalesce(j.tytul,''),120) AS incipit,
         (SELECT string_agg(h.nazwa, ', ')
            FROM akty.akt_haslo ah
            JOIN wspolne.haslo_przedmiotowe h ON h.id = ah.haslo_id
           WHERE ah.akt_id = a.id) AS hasla
    FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
   WHERE j.poziom IN ('art','par')
   ORDER BY random() LIMIT 300)
SELECT round(avg(length(typ||' '||nazwa||' '||oznaczenie||' '||incipit||' '||coalesce(hasla,'')))) AS sr,
       min(length(typ||' '||nazwa||' '||oznaczenie||' '||incipit||' '||coalesce(hasla,'')))        AS mn,
       max(length(typ||' '||nazwa||' '||oznaczenie||' '||incipit||' '||coalesce(hasla,'')))        AS mx
  FROM p;                                           -- 209 / 59 / 1 264

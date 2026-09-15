-- Garść danych na sucha próbę: tyle, żeby zapytania wzorcowe rozdz. 11 miały co zwrócić.

INSERT INTO wspolne.sad (nazwa, rodzaj) VALUES
  ('Sąd Najwyższy', 'SN'), ('Sąd Apelacyjny w Krakowie', 'SA'),
  ('Wojewódzki Sąd Administracyjny we Wrocławiu', 'WSA')
ON CONFLICT DO NOTHING;

INSERT INTO akty.akt (eli, publikator, rok, pozycja, tytul, nazwa_potoczna, rodzaj) VALUES
  ('DU/1964/93',  'DU', 1964, 93,  'Ustawa z dnia 23 kwietnia 1964 r. — Kodeks cywilny',
   'Kodeks cywilny', 'kodeks'),
  ('DU/1964/43',  'DU', 1964, 43,  'Ustawa z dnia 17 listopada 1964 r. — Kodeks postępowania cywilnego',
   'Kodeks postępowania cywilnego', 'kodeks'),
  ('DU/1960/30',  'DU', 1960, 30,  'Ustawa z dnia 14 czerwca 1960 r. — Kodeks postępowania administracyjnego',
   'Kodeks postępowania administracyjnego', 'kodeks'),
  ('DU/2001/112', 'DU', 2001, 112, 'Ustawa z dnia 6 września 2001 r. o dostępie do informacji publicznej',
   'ustawa o dostępie do informacji publicznej', 'ustawa')
ON CONFLICT DO NOTHING;

INSERT INTO akty.akt_oznaczenie (akt_id, oznaczenie, rodzaj, urzedowe)
SELECT a.id, o.oznaczenie, o.rodzaj, o.urzedowe
  FROM akty.akt a JOIN (VALUES
    ('DU/1964/93',  'KC',   'skrot-urzedowy', true),
    ('DU/1964/93',  'k.c.', 'skrot-potoczny', false),
    ('DU/1964/43',  'KPC',  'skrot-urzedowy', true),
    ('DU/1964/43',  'k.p.c.','skrot-potoczny', false),
    ('DU/1960/30',  'KPA',  'skrot-urzedowy', true),
    ('DU/2001/112', 'udip', 'skrot-potoczny', false)
  ) AS o(eli, oznaczenie, rodzaj, urzedowe) ON o.eli = a.eli
ON CONFLICT DO NOTHING;

-- Artykuły 1–450 w każdym akcie (art. 415 k.c. musi się w tym zmieścić); art. 398 z indeksem górnym tam, gdzie k.p.c. go ma.
INSERT INTO akty.jednostka (akt_id, sciezka, oznaczenie, numer_kanon, tytul, poziom, pozycja)
SELECT a.id,
       ('art_' || i)::ltree,
       'art. ' || i,
       i::text,
       'Tytuł jednostki ' || i,
       'artykul',
       i
  FROM akty.akt a, generate_series(1, 450) AS i
ON CONFLICT DO NOTHING;

INSERT INTO akty.jednostka (akt_id, sciezka, oznaczenie, numer_kanon, tytul, poziom, pozycja)
SELECT a.id, ('art_398_' || i)::ltree,
       'art. 398' || (ARRAY['¹','²','³','⁴','⁵','⁶','⁷','⁸','⁹'])[i],
       '398' || (ARRAY['¹','²','³','⁴','⁵','⁶','⁷','⁸','⁹'])[i],
       'Skarga kasacyjna — jednostka ' || i, 'artykul', 1000 + i
  FROM akty.akt a, generate_series(1, 9) AS i
 WHERE a.eli = 'DU/1964/43'
ON CONFLICT DO NOTHING;

INSERT INTO akty.brzmienie (jednostka_id, obowiazuje, tekst, zrodlo)
SELECT j.id, daterange('1965-01-01', NULL),
       'Kto z winy swej wyrządził drugiemu szkodę, obowiązany jest do jej naprawienia. '
       || 'Jednostka ' || j.oznaczenie || ' aktu ' || j.akt_id || '.', 'biezace'
  FROM akty.jednostka j;

INSERT INTO orzecznictwo.orzeczenie
  (nr, sygnatura, sygnatura_norm, data_orzeczenia, organ, sad_id, wydzial_id,
   galaz, rodzaj, tresc, stan_tezy, przepis_glowny_id, przepis_glowny_zrodlo)
SELECT 100000 + i,
       'III CZP ' || i || '/20',
       'III CZP ' || i || '/20',
       DATE '2020-01-01' + i,
       'SN', 1, 100 + (i % 5), 'cywilne', 'uchwała',
       'Odpowiedzialność za zwierzęta i za szkodę wyrządzoną przez zwierzę. '
       || 'Uzasadnienie numer ' || i || ' dotyczące czynu niedozwolonego.',
       CASE WHEN i % 3 = 0 THEN 'z-teza' WHEN i % 3 = 1 THEN 'z-autoteza' ELSE 'bez-tezy' END,
       (SELECT j.id FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
         WHERE a.eli = 'DU/1964/93' AND j.numer_kanon = '415'),
       'norma-tezy'
  FROM generate_series(1, 500) AS i
ON CONFLICT DO NOTHING;

-- Numer wzorcowy z planu 10.3: etykieta ma wyjść [DanacoLex nr 0000922791].
INSERT INTO orzecznictwo.orzeczenie
  (nr, sygnatura, sygnatura_norm, data_orzeczenia, organ, sad_id, galaz, rodzaj, tresc, stan_tezy)
VALUES (922791, 'III CZP 34/20', 'III CZP 34/20', DATE '2020-06-11', 'SN', 1,
        'cywilne', 'uchwała',
        'Odpowiedzialność za zwierzęta domowe. Uchwała wzorcowa dla sprawdzenia planu.',
        'z-teza')
ON CONFLICT DO NOTHING;

INSERT INTO pismiennictwo.teza (orzeczenie_nr, postac, norma, teza, cytat)
SELECT o.nr, 'teza', 'art. 415 k.c.',
       'Teza do orzeczenia ' || o.sygnatura || ' o odpowiedzialności za zwierzęta.',
       'cytat z uzasadnienia'
  FROM orzecznictwo.orzeczenie o WHERE o.nr % 3 = 0;

INSERT INTO pismiennictwo.autoteza (orzeczenie_nr, norma, teza, status)
SELECT o.nr, 'art. 415 k.c.', 'Autoteza do ' || o.sygnatura || '.', 'zaakceptowana'
  FROM orzecznictwo.orzeczenie o WHERE o.nr % 3 = 1;

INSERT INTO pismiennictwo.linia (rodzaj, jednostka_id, tresc)
SELECT 'zrodlowa', j.id, 'Linia orzecznicza do ' || j.oznaczenie || '.'
  FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
 WHERE a.eli = 'DU/1964/93' AND j.pozycja <= 20;

INSERT INTO pismiennictwo.komentarz (jednostka_id, publikacja_id, tresc, stan_prawny, licencja)
SELECT j.id, 1 + (j.pozycja % 3), 'Komentarz do ' || j.oznaczenie || '.',
       DATE '2024-01-01', 'zakupiona'
  FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
 WHERE a.eli = 'DU/1964/93' AND j.pozycja <= 30;

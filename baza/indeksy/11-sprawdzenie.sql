-- Rozdz. 11, sprawdzenie etapu: EXPLAIN ANALYZE trzech zapytań wzorcowych
-- (numer, art. 415 k.c., sygnatura III CZP 34/20) ma pokazać użycie indeksu
-- i czas poniżej 5 ms; zapytanie pełnotekstowe „odpowiedzialność za zwierzęta”
-- ma zwrócić wyniki poniżej 200 ms.

-- @blok: plan-numer
EXPLAIN (ANALYZE, BUFFERS)
SELECT nr, rodzaj, schemat, tabela, klucz, adres_trwaly, etykieta
  FROM wspolne.indeks WHERE nr = 922791;

-- @blok: plan-przepis
EXPLAIN (ANALYZE, BUFFERS)
SELECT j.nr, j.oznaczenie, j.tytul
  FROM akty.akt_oznaczenie ao
  JOIN akty.jednostka j ON j.akt_id = ao.akt_id
 WHERE lower(ao.oznaczenie) = 'k.c.'
   AND wspolne.numer_doslowny(j.numer_kanon) = '415';

-- @blok: plan-sygnatura
EXPLAIN (ANALYZE, BUFFERS)
SELECT nr, sygnatura, data_orzeczenia
  FROM orzecznictwo.orzeczenie
 WHERE sygnatura_norm = 'III CZP 34/20';

-- @blok: plan-przepis-glowny
EXPLAIN (ANALYZE, BUFFERS)
SELECT o.nr, o.sygnatura, o.data_orzeczenia
  FROM orzecznictwo.orzeczenie o
  JOIN akty.jednostka j ON j.id = o.przepis_glowny_id
  JOIN akty.akt a ON a.id = j.akt_id
 WHERE a.eli = 'DU/1964/93' AND wspolne.numer_doslowny(j.numer_kanon) = '415'
 ORDER BY o.data_orzeczenia DESC
 LIMIT 50;

-- @blok: plan-pelnotekstowe
EXPLAIN (ANALYZE, BUFFERS)
SELECT nr, sygnatura
  FROM orzecznictwo.orzeczenie
 WHERE tsv @@ plainto_tsquery('polski', 'odpowiedzialność za zwierzęta')
 LIMIT 50;

-- @blok: plan-stan-tezy
EXPLAIN (ANALYZE, BUFFERS)
SELECT nr, sygnatura, data_orzeczenia
  FROM orzecznictwo.orzeczenie
 WHERE stan_tezy = 'z-teza' AND sad_id IS NOT NULL
 ORDER BY sad_id, data_orzeczenia DESC
 LIMIT 50;

-- @blok: objetosc
SELECT c.relname AS indeks,
       pg_size_pretty(pg_relation_size(c.oid)) AS objetosc,
       pg_relation_size(c.oid) AS bajtow,
       n.nspname AS schemat
  FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
 WHERE c.relkind = 'i'
   AND n.nspname IN ('wspolne','akty','orzecznictwo','pismiennictwo','repozytorium')
 ORDER BY pg_relation_size(c.oid) DESC;

-- @blok: obecnosc
-- Indeksy wymagane tabelą rozdz. 11 — te, których ten etap nie zakłada,
-- bo powstają wcześniej jako klucze i ograniczenia.
SELECT w.nazwa, (to_regclass(w.nazwa) IS NOT NULL) AS jest
  FROM (VALUES
    ('wspolne.indeks_pkey'), ('akty.jednostka_akt_numer'),
    ('akty.jednostka_akt_numer_doslowny'), ('akty.akt_oznaczenie_male_litery'),
    ('orzecznictwo.orzeczenie_sygnatura'), ('orzecznictwo.orzeczenie_przepis_glowny'),
    ('orzecznictwo.orzeczenie_sad'), ('orzecznictwo.orzeczenie_wydzial'),
    ('orzecznictwo.orzeczenie_galaz_organ'), ('orzecznictwo.orzeczenie_stan_tezy'),
    ('orzecznictwo.orzeczenie_tsv'), ('akty.brzmienie_tsv'),
    ('pismiennictwo.teza_tsv'), ('pismiennictwo.autoteza_tsv'),
    ('pismiennictwo.komentarz_tsv'), ('pismiennictwo.linia_tsv'),
    ('akty.akt_tytul_trgm'), ('wspolne.sad_nazwa_trgm'),
    ('orzecznictwo.orzeczenie_sygnatura_trgm'), ('wspolne.indeks_rodzaj'),
    -- dołożone po rozdz. 11: indeksy wyrażeniowe aktów i porządek linii
    ('akty.akt_tekst_tsv'), ('akty.akt_tytul_tsv'), ('akty.jednostka_tytul_tsv'),
    ('orzecznictwo.kolejka_przepis_glowny_akt'), ('pismiennictwo.linia_jednostka_porzadek')
  ) AS w(nazwa);

-- @blok: slownik
-- Słownik polszczyzny z rozdz. 3.2 — bez niego tor pełnotekstowy nie ma sensu.
SELECT (SELECT count(*) FROM pg_ts_config WHERE cfgname = 'polski') AS konfiguracja,
       to_tsvector('polski', 'zobowiązania')::text AS temat_zobowiazania,
       (to_tsvector('polski', 'czyn niedozwolony') @@ to_tsquery('polski', 'dozwolony')) AS wada_przedrostka;

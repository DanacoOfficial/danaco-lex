-- Rozdz. 10.2 — nadanie numerów DanacoLex i adresów trwałych.
-- Jeden blok na rodzaj bytu. Bloki wołane przez danacolex_nr.py w tej kolejności,
-- z parametrem :baza — pierwszym numerem zarezerwowanego bloku sekwencji.
--
-- Kolejność nadawania jest rozstrzygnięta w planie i musi być powtarzalna, więc
-- każde sortowanie ma domknięcie jednoznaczne, a teksty sortują się COLLATE "C"
-- (porządek bajtowy, niezależny od ustawień językowych klastra).
--
-- Każdy blok jest wznawialny: bierze wyłącznie wiersze z `nr IS NULL`, więc
-- przerwany bieg wznawia się bez podwajania numerów.
--
-- DWIE DROGI DO NUMERU, W TEJ KOLEJNOŚCI
-- Rejestr `wspolne.indeks` bywa zapełniony wcześniej, wprost ze źródeł, zanim
-- powstaną tabele bytów (tak zrobił to agent schematów 15.09: 5 131 624 wpisy
-- przed wczytaniem aktów i orzeczeń). Wtedy numer już istnieje i nie wolno nadać
-- drugiego — blok `przejmij-<byt>` przepisuje numer z rejestru do kolumny zwrotnej
-- po kluczu `(schemat, tabela, klucz)`. Blok `<byt>` nadaje numer z sekwencji
-- wyłącznie bytom, których w rejestrze nie ma.

-- @blok: orzeczenie
-- Orzeczenia zachowują `danaco_id` z wykazu v4 bez zmian (plan 10.1) — sekwencja
-- ich nie dotyczy, numer jest już kluczem głównym tabeli.
INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
SELECT o.nr, 'orzeczenie', 'orzecznictwo', 'orzeczenie', o.nr, '/orzeczenia/' || o.nr
  FROM orzecznictwo.orzeczenie o
 WHERE NOT EXISTS (SELECT 1 FROM wspolne.indeks i WHERE i.nr = o.nr);

-- @blok: kolizje-jednostka
-- Adres trwały jednostki wyprowadza się z `numer_kanon`, ale ten sam artykuł w kilku
-- brzmieniach daje ten sam adres — na pełnych danych 33 867 adresów powtórzyło się
-- (jeden 99 razy), co odrzuciło 40 166 wierszy rejestru. Blok liczy takie przypadki
-- PRZED nadaniem; rozstrzyga je blok `jednostka` przyrostkiem `/j-<id>`, tą samą
-- konwencją, co `katalogowanie/rejestr_danacolex.py`.
SELECT n.adres, count(*) AS ile,
       string_agg(n.id::text, ', ' ORDER BY n.id) AS jednostki
  FROM (SELECT j.id,
               '/akty/' || a.eli || '/'
                 || wspolne.adres_segment(j.poziom, j.numer_kanon) AS adres
          FROM akty.jednostka j
          JOIN akty.akt a ON a.id = j.akt_id
         WHERE j.nr IS NULL) n
 GROUP BY n.adres
HAVING count(*) > 1
    OR EXISTS (SELECT 1 FROM wspolne.indeks i WHERE i.adres_trwaly = n.adres)
 ORDER BY 2 DESC
 LIMIT 50;

-- @blok: akt
-- Kolejność: według `eli`.
WITH ponumerowane AS (
  SELECT a.id,
         :baza + row_number() OVER (ORDER BY a.eli COLLATE "C") - 1 AS nr,
         '/akty/' || a.eli AS adres
    FROM akty.akt a
   WHERE a.nr IS NULL
), wstawione AS (
  INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
  SELECT p.nr, 'akt', 'akty', 'akt', p.id, p.adres FROM ponumerowane p
  RETURNING nr, klucz
)
UPDATE akty.akt a SET nr = w.nr FROM wstawione w WHERE a.id = w.klucz;

-- @blok: jednostka
-- Kolejność: według (`eli`, pozycja w akcie); ścieżka domyka jednoznaczność.
-- Adres: pierwsze wystąpienie zachowuje postać czystą, kolejne dostają `/j-<id>` —
-- ta sama konwencja, co w `katalogowanie/rejestr_danacolex.py`, żeby w jednej bazie
-- nie było dwóch sposobów zapisu adresu. Adres zajęty już w rejestrze też ustępuje.
WITH kandydaci AS (
  SELECT j.id, a.eli, j.pozycja, j.sciezka,
         '/akty/' || a.eli || '/' || wspolne.adres_segment(j.poziom, j.numer_kanon) AS czysty
    FROM akty.jednostka j
    JOIN akty.akt a ON a.id = j.akt_id
   WHERE j.nr IS NULL
), rozstrzygniete AS (
  SELECT k.id, k.eli, k.pozycja, k.sciezka,
         CASE WHEN row_number() OVER (PARTITION BY k.czysty ORDER BY k.id) = 1
                   AND NOT EXISTS (SELECT 1 FROM wspolne.indeks i
                                    WHERE i.adres_trwaly = k.czysty)
              THEN k.czysty
              ELSE k.czysty || '/j-' || k.id
         END AS adres
    FROM kandydaci k
), ponumerowane AS (
  SELECT r.id,
         :baza + row_number() OVER (
           ORDER BY r.eli COLLATE "C", r.pozycja, r.sciezka) - 1 AS nr,
         r.adres
    FROM rozstrzygniete r
), wstawione AS (
  INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
  SELECT p.nr, 'jednostka', 'akty', 'jednostka', p.id, p.adres FROM ponumerowane p
  RETURNING nr, klucz
)
UPDATE akty.jednostka j SET nr = w.nr FROM wstawione w WHERE j.id = w.klucz;

-- @blok: teza
-- Kolejność: według `orzeczenie_nr`; identyfikator wiersza domyka jednoznaczność.
WITH ponumerowane AS (
  SELECT t.id,
         :baza + row_number() OVER (ORDER BY t.orzeczenie_nr, t.id) - 1 AS nr
    FROM pismiennictwo.teza t
   WHERE t.nr IS NULL
), wstawione AS (
  INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
  SELECT p.nr, 'teza', 'pismiennictwo', 'teza', p.id, '/tezy/' || p.nr FROM ponumerowane p
  RETURNING nr, klucz
)
UPDATE pismiennictwo.teza t SET nr = w.nr FROM wstawione w WHERE t.id = w.klucz;

-- @blok: autoteza
-- Decyzja 35: 446 autotez z błędem gałęzi (`do_ponownej_ekstrakcji` w źródle,
-- w bazie `powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia'`) NIE wchodzi do
-- publikacji i numeru DanacoLex nie dostaje. Zostają w tablicy, oznaczone,
-- z `nr IS NULL`. Wyłączenie jest tutaj, a nie w skrypcie wołającym, bo blok
-- jest wznawialny i bez tego warunku każdy kolejny bieg nadałby im numer.
WITH ponumerowane AS (
  SELECT t.id,
         :baza + row_number() OVER (ORDER BY t.orzeczenie_nr, t.id) - 1 AS nr
    FROM pismiennictwo.autoteza t
   WHERE t.nr IS NULL
     AND t.powod_wstrzymania IS DISTINCT FROM 'blad-galezi-bez-zakotwiczenia'
), wstawione AS (
  INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
  SELECT p.nr, 'autoteza', 'pismiennictwo', 'autoteza', p.id, '/autotezy/' || p.nr
    FROM ponumerowane p
  RETURNING nr, klucz
)
UPDATE pismiennictwo.autoteza t SET nr = w.nr FROM wstawione w WHERE t.id = w.klucz;

-- @blok: linia
-- Kolejność: według identyfikatora źródłowego.
WITH ponumerowane AS (
  SELECT l.id,
         :baza + row_number() OVER (ORDER BY l.id) - 1 AS nr
    FROM pismiennictwo.linia l
   WHERE l.nr IS NULL
), wstawione AS (
  INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
  SELECT p.nr, 'linia', 'pismiennictwo', 'linia', p.id, '/linie/' || p.nr FROM ponumerowane p
  RETURNING nr, klucz
)
UPDATE pismiennictwo.linia l SET nr = w.nr FROM wstawione w WHERE l.id = w.klucz;

-- @blok: komentarz
-- Kolejność: według (`jednostka_id`, publikacja).
WITH ponumerowane AS (
  SELECT k.id,
         :baza + row_number() OVER (
           ORDER BY k.jednostka_id NULLS LAST, k.publikacja_id NULLS LAST, k.id) - 1 AS nr
    FROM pismiennictwo.komentarz k
   WHERE k.nr IS NULL
), wstawione AS (
  INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
  SELECT p.nr, 'komentarz', 'pismiennictwo', 'komentarz', p.id, '/komentarze/' || p.nr
    FROM ponumerowane p
  RETURNING nr, klucz
)
UPDATE pismiennictwo.komentarz k SET nr = w.nr FROM wstawione w WHERE k.id = w.klucz;

-- --- przejęcie numerów już zapisanych w rejestrze -------------------------
-- Kolumna zwrotna dostaje numer z rejestru; rejestr zostaje nietknięty.

-- @blok: przejmij-akt
UPDATE akty.akt t SET nr = i.nr FROM wspolne.indeks i
 WHERE i.schemat = 'akty' AND i.tabela = 'akt' AND i.klucz = t.id AND t.nr IS NULL;

-- @blok: przejmij-jednostka
UPDATE akty.jednostka t SET nr = i.nr FROM wspolne.indeks i
 WHERE i.schemat = 'akty' AND i.tabela = 'jednostka' AND i.klucz = t.id AND t.nr IS NULL;

-- @blok: przejmij-teza
UPDATE pismiennictwo.teza t SET nr = i.nr FROM wspolne.indeks i
 WHERE i.schemat = 'pismiennictwo' AND i.tabela = 'teza' AND i.klucz = t.id AND t.nr IS NULL;

-- @blok: przejmij-autoteza
-- Ten sam wyjątek decyzji 35, co w bloku `autoteza`: wstrzymana autoteza nie
-- przejmuje numeru nawet wtedy, gdy rejestr zapełniono wcześniej ze źródeł.
UPDATE pismiennictwo.autoteza t SET nr = i.nr FROM wspolne.indeks i
 WHERE i.schemat = 'pismiennictwo' AND i.tabela = 'autoteza' AND i.klucz = t.id AND t.nr IS NULL
   AND t.powod_wstrzymania IS DISTINCT FROM 'blad-galezi-bez-zakotwiczenia';

-- @blok: przejmij-linia
UPDATE pismiennictwo.linia t SET nr = i.nr FROM wspolne.indeks i
 WHERE i.schemat = 'pismiennictwo' AND i.tabela = 'linia' AND i.klucz = t.id AND t.nr IS NULL;

-- @blok: przejmij-komentarz
UPDATE pismiennictwo.komentarz t SET nr = i.nr FROM wspolne.indeks i
 WHERE i.schemat = 'pismiennictwo' AND i.tabela = 'komentarz' AND i.klucz = t.id AND t.nr IS NULL;

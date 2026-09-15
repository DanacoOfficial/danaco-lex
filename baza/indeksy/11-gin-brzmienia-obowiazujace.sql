-- Tor pełnotekstowy pyta wyłącznie o brzmienia obowiązujące (`upper_inf(obowiazuje)`).
-- Pełny indeks nad `tsv` zwracał kandydatów także z brzmień historycznych, które
-- filtr odrzucał dopiero na stercie: przy „rozwiązanie umowy o pracę bez
-- wypowiedzenia" 24 112 z 37 167 pobrań sterty szło do kosza, 878 ms zapytania.
-- Indeks częściowy obejmuje 386 052 z 703 665 brzmień i odpada ten koszt.
\timing on
SET maintenance_work_mem = '2GB';
CREATE INDEX CONCURRENTLY IF NOT EXISTS brzmienie_tsv_obowiazujace
  ON akty.brzmienie USING gin (tsv) WHERE upper_inf(obowiazuje);
ANALYZE akty.brzmienie;

-- Indeks pełny nad `tsv` nie ma już żadnego pytającego: tor pełnotekstowy filtruje
-- `upper_inf(obowiazuje)` i planista bierze indeks częściowy. Zdejmujemy go, żeby
-- nie utrzymywać 221 MB przy każdym zapisie brzmienia.
DROP INDEX CONCURRENTLY IF EXISTS akty.brzmienie_tsv_kol;

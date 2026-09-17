-- Rozdz. 11 — pełny tekst. Indeksy GIN nad wyrażeniem `to_tsvector('polski', …)`,
-- nie nad kolumną `tsv`.
--
-- Dlaczego bez kolumny: dołożenie kolumny GENERATED STORED przepisuje całą tabelę
-- jednym wątkiem (orzeczenia + brzmienia + akty to ponad 6 GB) i podwaja miejsce
-- na dysku. Wyzwalacz robi to samo, tylko ręcznie. Indeks po wyrażeniu nie rusza
-- tabeli w ogóle, buduje się równolegle i sam utrzymuje się przy UPDATE.
-- Warunek: zapytanie musi użyć dokładnie tego samego wyrażenia — usługa zapytań
-- składa je z jednego miejsca (`uslugi/zapytania/pelny_tekst.py`).
--
-- Konfiguracja `polski` — Hunspell bez reguły `PFX b`, stoplista bez operatorów
-- prawnych (`nie`, `lub`, `albo`, `oraz`, `ani`, `i`, `bez`, `jeżeli`).

\timing on
SET maintenance_work_mem = '4GB';
SET max_parallel_maintenance_workers = 8;
SET statement_timeout = 0;

-- 1. Tezy — 887 679 wierszy, najważniejszy zbiór w wyszukiwaniu opisowym.
CREATE INDEX IF NOT EXISTS teza_tsv
  ON pismiennictwo.teza USING gin (to_tsvector('polski', teza));

-- 2. Brzmienia przepisów — 673 751 wierszy, 922 MB tekstu.
CREATE INDEX IF NOT EXISTS brzmienie_tsv
  ON akty.brzmienie USING gin (to_tsvector('polski', tekst));

-- 3. Autotezy.
CREATE INDEX IF NOT EXISTS autoteza_tsv
  ON pismiennictwo.autoteza USING gin (to_tsvector('polski', coalesce(teza,'')));

-- 4. Komentarze — 8 049 jednostek, 73 MB.
CREATE INDEX IF NOT EXISTS komentarz_tsv
  ON pismiennictwo.komentarz USING gin (to_tsvector('polski', coalesce(tresc,'')));

-- 5. Linie orzecznicze — tytuł i zagadnienie (treści linia nie ma).
CREATE INDEX IF NOT EXISTS linia_tsv
  ON pismiennictwo.linia
  USING gin (to_tsvector('polski', tytul || ' ' || coalesce(zagadnienie,'')));

-- 6. Pełne teksty aktów — 90 278 aktów, 1 259 MB.
-- `tsvector` nie przyjmuje dokumentu dłuższego niż 1 048 575 bajtów, a kilka
-- kodeksów je przekracza (najdłuższy 1 285 656 B). Indeksujemy pierwszy milion
-- znaków: dalej w akcie jest już tylko koniec załączników.
CREATE INDEX IF NOT EXISTS akt_tekst_tsv
  ON akty.akt_tekst USING gin (to_tsvector('polski', left(tekst, 1000000)));

-- 7. Tytuły aktów — krótkie, ale to po nich prawnik trafia w akt.
CREATE INDEX IF NOT EXISTS akt_tytul_tsv
  ON akty.akt USING gin (to_tsvector('polski', tytul || ' ' || coalesce(nazwa_potoczna,'')));

-- 8. Tytuły jednostek redakcyjnych.
CREATE INDEX IF NOT EXISTS jednostka_tytul_tsv
  ON akty.jednostka USING gin (to_tsvector('polski', coalesce(tytul,'')));

-- 9. Sygnatury orzeczeń — trigram, bo prawnik pisze sygnaturę z literówką.
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE INDEX IF NOT EXISTS orzeczenie_sygnatura_trgm
  ON orzecznictwo.orzeczenie USING gin (sygnatura_norm gin_trgm_ops);

-- Treść orzeczeń (`orzecznictwo.orzeczenie.tresc`) jest w bazie pusta: teksty
-- leżą w plikach źródłowych i nie zostały wczytane. Indeks nad nią powstanie
-- dopiero po wczytaniu tekstów — patrz dokumentacja/STAN-BUDOWY.md, luka N6.

ANALYZE pismiennictwo.teza;
ANALYZE akty.brzmienie;
ANALYZE akty.akt_tekst;
ANALYZE akty.akt;
ANALYZE akty.jednostka;
ANALYZE pismiennictwo.linia;
ANALYZE orzecznictwo.orzeczenie;

SELECT indexrelid::regclass AS indeks, pg_size_pretty(pg_relation_size(indexrelid)) AS rozmiar
  FROM pg_index WHERE indexrelid::regclass::text LIKE '%tsv'
     OR indexrelid::regclass::text LIKE '%trgm'
 ORDER BY pg_relation_size(indexrelid) DESC;

-- 9. Orzeczenia — treść. 2,87 mln orzeczeń, 45,3 mld znaków: największy zbiór
-- w bazie i jedyny cel z rozdz. 11, który do 17.09.2026 nie miał indeksu
-- pełnotekstowego w ogóle. Wyszukiwanie po treści orzeczenia szło dotąd wyłącznie
-- przez tezy (`teza_tsv`, `autoteza_tsv`), więc orzeczenie bez tezy było
-- niewidoczne. Indeks po wyrażeniu, bez kolumny `tsv` — przepisanie tej tabeli
-- zamknęłoby usługę na godziny.
CREATE INDEX CONCURRENTLY IF NOT EXISTS orzeczenie_tsv
  ON orzecznictwo.orzeczenie USING gin (to_tsvector('polski', left(tresc, 1000000)));

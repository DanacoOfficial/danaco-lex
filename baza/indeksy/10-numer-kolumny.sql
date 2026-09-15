-- Rozdz. 10.2, kolumna zwrotna: każda z sześciu tabel dostaje `nr` wskazujący rejestr.
-- Dla orzeczeń `nr` jest już kluczem głównym (rozdz. 6.1), więc tabeli orzeczeń tu nie ma.
--
-- Kolumna powstaje jako NULLable i bez klucza obcego — NOT NULL i REFERENCES zakłada
-- 10-numer-domkniecie.sql po nadaniu numerów. Odwrotna kolejność wymagałaby
-- przepisania pełnych tabel przy każdym ALTER-ze.

DO $kolumny$
DECLARE
  cel record;
BEGIN
  FOR cel IN
    SELECT * FROM (VALUES
      ('akty',          'akt'),
      ('akty',          'jednostka'),
      ('pismiennictwo', 'teza'),
      ('pismiennictwo', 'autoteza'),
      ('pismiennictwo', 'linia'),
      ('pismiennictwo', 'komentarz')
    ) AS t(schemat, tabela)
  LOOP
    -- Tabele bytów powstają w różnych etapach i przez różnych agentów. Kolumnę
    -- zwrotną zakładamy tam, gdzie tabela już stoi; brakującą pomijamy z ostrzeżeniem,
    -- żeby etap 10 dało się domknąć częściowo, zamiast czekać na ostatni ładowacz.
    IF to_regclass(format('%I.%I', cel.schemat, cel.tabela)) IS NULL THEN
      RAISE WARNING 'pominięta kolumna zwrotna — brak tabeli %.%', cel.schemat, cel.tabela;
      CONTINUE;
    END IF;

    EXECUTE format('ALTER TABLE %I.%I ADD COLUMN IF NOT EXISTS nr bigint',
                   cel.schemat, cel.tabela);
    EXECUTE format('CREATE UNIQUE INDEX IF NOT EXISTS %I ON %I.%I (nr)',
                   cel.tabela || '_nr_jednoznaczny', cel.schemat, cel.tabela);
    RAISE NOTICE 'kolumna zwrotna gotowa: %.%', cel.schemat, cel.tabela;
  END LOOP;
END
$kolumny$;

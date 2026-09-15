-- Sucha próba, druga droga do numeru: kolumny zwrotne wyzerowane, rejestr nietknięty.
-- Po tym `danacolex_nr.py --nadaj` ma numery PRZEJĄĆ z rejestru, a nie nadać nowych —
-- zrzut rejestru i jego suma SHA-256 mają wyjść identyczne.
DO $zeruj$
DECLARE cel record;
BEGIN
  FOR cel IN SELECT * FROM (VALUES
      ('akty','akt'), ('akty','jednostka'), ('pismiennictwo','teza'),
      ('pismiennictwo','autoteza'), ('pismiennictwo','linia'), ('pismiennictwo','komentarz')
    ) AS t(schemat, tabela)
  LOOP
    EXECUTE format('ALTER TABLE %I.%I ALTER COLUMN nr DROP NOT NULL', cel.schemat, cel.tabela);
    EXECUTE format('UPDATE %I.%I SET nr = NULL', cel.schemat, cel.tabela);
  END LOOP;
END
$zeruj$;

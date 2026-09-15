-- Rozdz. 10.2, domknięcie po nadaniu numerów: NOT NULL i klucz obcy do rejestru.
-- Uruchamiane dopiero wtedy, gdy sprawdzenia z 10.3 pokazują zero bytów bez numeru —
-- inaczej ALTER i tak by nie przeszedł, a komunikat bazy byłby mniej czytelny
-- niż wykaz sierot, który wypisuje danacolex_nr.py.

DO $domkniecie$
DECLARE
  cel record;
  sierot bigint;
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
    EXECUTE format('SELECT count(*) FROM %I.%I WHERE nr IS NULL', cel.schemat, cel.tabela)
      INTO sierot;
    IF sierot > 0 THEN
      RAISE EXCEPTION 'byty bez numeru DanacoLex w %.%: %', cel.schemat, cel.tabela, sierot;
    END IF;

    EXECUTE format('ALTER TABLE %I.%I ALTER COLUMN nr SET NOT NULL', cel.schemat, cel.tabela);

    IF NOT EXISTS (
      SELECT 1 FROM pg_constraint
       WHERE conname = cel.tabela || '_nr_w_rejestrze'
         AND conrelid = format('%I.%I', cel.schemat, cel.tabela)::regclass
    ) THEN
      EXECUTE format(
        'ALTER TABLE %I.%I ADD CONSTRAINT %I FOREIGN KEY (nr) REFERENCES wspolne.indeks(nr)',
        cel.schemat, cel.tabela, cel.tabela || '_nr_w_rejestrze');
    END IF;
    RAISE NOTICE 'domknięte: %.%', cel.schemat, cel.tabela;
  END LOOP;
END
$domkniecie$;

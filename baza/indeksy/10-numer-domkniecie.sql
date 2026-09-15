-- Rozdz. 10.2, domknięcie po nadaniu numerów: NOT NULL i klucz obcy do rejestru.
-- Uruchamiane dopiero wtedy, gdy sprawdzenia z 10.3 pokazują zero bytów bez numeru —
-- inaczej ALTER i tak by nie przeszedł, a komunikat bazy byłby mniej czytelny
-- niż wykaz sierot, który wypisuje danacolex_nr.py.

-- WYJĄTEK DECYZJI 35. `pismiennictwo.autoteza` nie dostaje NOT NULL: 446 autotez
-- z błędem gałęzi zostaje w tablicy bez numeru DanacoLex. Kolumna `wyjatek`
-- podaje, które wiersze wolno zostawić puste — w sprawdzeniu sierot i zamiast
-- NOT NULL. Klucz obcy do rejestru zakładamy tak samo: NULL go nie narusza.

DO $domkniecie$
DECLARE
  cel record;
  sierot bigint;
BEGIN
  FOR cel IN
    SELECT * FROM (VALUES
      ('akty',          'akt',       NULL),
      ('akty',          'jednostka', NULL),
      ('pismiennictwo', 'teza',      NULL),
      ('pismiennictwo', 'autoteza',
       'powod_wstrzymania IS DISTINCT FROM ''blad-galezi-bez-zakotwiczenia'''),
      ('pismiennictwo', 'linia',     NULL),
      ('pismiennictwo', 'komentarz', NULL)
    ) AS t(schemat, tabela, wyjatek)
  LOOP
    EXECUTE format('SELECT count(*) FROM %I.%I WHERE nr IS NULL AND %s',
                   cel.schemat, cel.tabela, coalesce(cel.wyjatek, 'true'))
      INTO sierot;
    IF sierot > 0 THEN
      RAISE EXCEPTION 'byty bez numeru DanacoLex w %.%: %', cel.schemat, cel.tabela, sierot;
    END IF;

    IF cel.wyjatek IS NULL THEN
      EXECUTE format('ALTER TABLE %I.%I ALTER COLUMN nr SET NOT NULL', cel.schemat, cel.tabela);
    ELSE
      -- Bieg bywa powtarzany po budowie, w której NOT NULL już stanął.
      EXECUTE format('ALTER TABLE %I.%I ALTER COLUMN nr DROP NOT NULL', cel.schemat, cel.tabela);
      RAISE NOTICE 'NOT NULL pominięty (wyjątek decyzji 35): %.%', cel.schemat, cel.tabela;
    END IF;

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

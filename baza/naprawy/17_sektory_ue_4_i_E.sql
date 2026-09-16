-- ---------------------------------------------------------------------------
-- danaco-lex · naprawa 17 · sektory CELEX 4 i E w prawo_ue_budowa
--
-- Pierwszy bieg prawa UE wziął sektory 0, 1, 2 i 3, a ograniczenie tabeli
-- utrwaliło ten zakres. Poza zbiorem zostały dwa sektory prawa wiążącego
-- w Polsce:
--   4  konwencje i umowy między państwami członkowskimi
--   E  akty Europejskiego Obszaru Gospodarczego
--
-- Na żywej bazie ograniczenie wymieniamy w dwóch krokach: DROP + ADD NOT VALID
-- nie czyta tabeli i nie blokuje jej na czas przeglądu, a VALIDATE CONSTRAINT
-- bierze tylko blokadę współbieżną. Przepisania tabeli nie ma.
-- ---------------------------------------------------------------------------

SET lock_timeout = '5s';

ALTER TABLE prawo_ue_budowa.akt_ue DROP CONSTRAINT IF EXISTS akt_ue_sektor_chk;

ALTER TABLE prawo_ue_budowa.akt_ue
  ADD CONSTRAINT akt_ue_sektor_chk
  CHECK (sektor IN ('0', '1', '2', '3', '4', 'E')) NOT VALID;

ALTER TABLE prawo_ue_budowa.akt_ue VALIDATE CONSTRAINT akt_ue_sektor_chk;

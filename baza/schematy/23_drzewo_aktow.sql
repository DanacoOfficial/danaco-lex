-- Drzewo aktów prawnych: klasyfikacja macierzysty/satelita i krawędzie powiązań.
-- Zmiany wyłącznie addytywne: nowa kolumna na akcie + nowa tabela krawędzi.
-- Cofnięcie: DROP TABLE akty.powiazanie_aktu; ALTER TABLE akty.akt
--   DROP COLUMN drzewo_klasa, DROP COLUMN drzewo_rola, DROP COLUMN drzewo_dziedzina_kod.

-- 1. Klasyfikacja aktu w drzewie.
ALTER TABLE akty.akt ADD COLUMN IF NOT EXISTS drzewo_klasa text;      -- 'macierzysty' | 'satelita'
ALTER TABLE akty.akt ADD COLUMN IF NOT EXISTS drzewo_rola text;       -- rola satelity, np. 'zmienia'
ALTER TABLE akty.akt ADD COLUMN IF NOT EXISTS drzewo_dziedzina_kod text; -- przypisana dziedzina prawa

-- 2. Krawędzie satelita -> macierzysty.
CREATE TABLE IF NOT EXISTS akty.powiazanie_aktu (
    id                    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    akt_id                bigint NOT NULL REFERENCES akty.akt(id),  -- satelita
    akt_macierzysty_id    bigint NOT NULL REFERENCES akty.akt(id),  -- ustawa/akt macierzysty
    rola                  text NOT NULL,   -- zmienia | wydany-na-podstawie | tekst-jednolity | dotyczy
    pewnosc               numeric(4,3) NOT NULL DEFAULT 1.000,
    zrodlo_odnosnika      text,            -- np. 'tytul', 'tresc:na-podstawie', 'brzmienie.akt_zmieniajacy'
    adres_surowy          text,            -- odnośnik Dz.U. wydobyty z treści
    eli_odnosnika         text,            -- ELI wyliczony z adresu (przed normalizacją łańcucha)
    utworzono             timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT powiazanie_rola_chk CHECK (rola IN
        ('zmienia','wydany-na-podstawie','tekst-jednolity','dotyczy')),
    CONSTRAINT powiazanie_bez_petli CHECK (akt_id <> akt_macierzysty_id)
);

CREATE INDEX IF NOT EXISTS powiazanie_akt_idx      ON akty.powiazanie_aktu(akt_id);
CREATE INDEX IF NOT EXISTS powiazanie_macierz_idx  ON akty.powiazanie_aktu(akt_macierzysty_id);
CREATE UNIQUE INDEX IF NOT EXISTS powiazanie_unik_idx
    ON akty.powiazanie_aktu(akt_id, akt_macierzysty_id, rola);

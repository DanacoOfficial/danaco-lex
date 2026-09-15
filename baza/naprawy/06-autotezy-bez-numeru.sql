-- Decyzja 35: autoteza wstrzymana błędem gałęzi nie dostaje numeru DanacoLex.
-- Ładowacz nadał numer wszystkim 46 967 — walidacja rozdz. 15 zgłasza nadmiar 446.
-- Kolumna `nr` była NOT NULL, więc najpierw zdejmujemy więz; pozycja wstrzymana
-- ma go nie mieć aż do regeneracji, a nie mieć zapasowy.
\timing on
BEGIN;

ALTER TABLE pismiennictwo.autoteza ALTER COLUMN nr DROP NOT NULL;

CREATE TEMP TABLE zdejmowane ON COMMIT DROP AS
SELECT id, nr FROM pismiennictwo.autoteza
 WHERE powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia' AND nr IS NOT NULL;

UPDATE pismiennictwo.autoteza a SET nr = NULL
  FROM zdejmowane z WHERE a.id = z.id;

DELETE FROM wspolne.indeks i USING zdejmowane z WHERE i.nr = z.nr;

COMMIT;

SELECT count(*) FILTER (WHERE nr IS NULL) AS bez_numeru,
       count(*) FILTER (WHERE nr IS NOT NULL) AS z_numerem,
       count(*) AS razem
  FROM pismiennictwo.autoteza;
SELECT count(*) AS w_rejestrze FROM wspolne.indeks WHERE rodzaj = 'autoteza';

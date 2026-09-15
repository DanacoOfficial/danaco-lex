-- Rejestr numerow: usuniecie wpisow, ktore nie wskazuja na zaden byt w bazie.
-- Powod: pierwszy rejestr (z plikow) nadawal `klucz` jako kolejny numer z pliku,
-- a nie klucz glowny z bazy, wiec te wpisy nie rozwiazuja sie w obie strony.
-- Numery faktycznie uzyte przez tabele bytow zostaja nietkniete.
BEGIN;
DELETE FROM wspolne.indeks i
 WHERE i.rodzaj = 'akt'
   AND NOT EXISTS (SELECT 1 FROM akty.akt t WHERE t.nr = i.nr);
DELETE FROM wspolne.indeks i
 WHERE i.rodzaj = 'jednostka'
   AND NOT EXISTS (SELECT 1 FROM akty.jednostka t WHERE t.nr = i.nr);
DELETE FROM wspolne.indeks i
 WHERE i.rodzaj = 'teza'
   AND NOT EXISTS (SELECT 1 FROM pismiennictwo.teza t WHERE t.nr = i.nr);
DELETE FROM wspolne.indeks i
 WHERE i.rodzaj = 'autoteza'
   AND NOT EXISTS (SELECT 1 FROM pismiennictwo.autoteza t WHERE t.nr = i.nr);
DELETE FROM wspolne.indeks i
 WHERE i.rodzaj = 'komentarz'
   AND NOT EXISTS (SELECT 1 FROM pismiennictwo.komentarz t WHERE t.nr = i.nr);
DELETE FROM wspolne.indeks i
 WHERE i.rodzaj = 'linia'
   AND NOT EXISTS (SELECT 1 FROM pismiennictwo.linia t WHERE t.nr = i.nr);
COMMIT;
SELECT rodzaj, count(*) FROM wspolne.indeks GROUP BY rodzaj ORDER BY count(*) DESC;
SELECT 'razem', count(*) FROM wspolne.indeks;

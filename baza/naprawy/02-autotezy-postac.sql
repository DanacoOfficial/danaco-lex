-- Autotezy w pismiennictwo.teza nie miały `postac`. Więz dopuszcza 'teza' i
-- 'fragment-uzasadnienia'. Autoteza jest zdaniem normatywnym wygenerowanym
-- z uzasadnienia, nie cytatem z niego — więc 'teza'. Proweniencję niesie
-- kolumna `pochodzenie`, nie trzeba jej dublować w `postac`.
BEGIN;
UPDATE pismiennictwo.teza
   SET postac = 'teza'
 WHERE postac IS NULL
   AND pochodzenie IN ('autoteza-ai-baza','autoteza-gpu');
COMMIT;
SELECT postac, pochodzenie, count(*) FROM pismiennictwo.teza GROUP BY 1,2 ORDER BY 3 DESC;
SELECT count(*) AS bez_postaci FROM pismiennictwo.teza WHERE postac IS NULL;

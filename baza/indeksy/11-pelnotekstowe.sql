-- Rozdz. 11 — tor pełnotekstowy: mechanizm utrzymania kolumn `tsv`.
--
-- ODSTĘPSTWO OD LITERY PLANU, ZE WSKAZANIEM POWODU
-- Plan 11 zapisuje kolumnę jako
--     tsv tsvector GENERATED ALWAYS AS (to_tsvector('polski', tresc)) STORED
-- i zarazem (projekt architektury 5.3) wymaga pierwszego wypełnienia szesnastoma
-- połączeniami po rozłącznych zakresach klucza, bo jedno połączenie przerabia
-- 781 tys. znaków na sekundę, a korpus ma 45,3 mld znaków — 16,1 godziny szeregowo.
-- Tych dwóch rzeczy nie da się pogodzić: PostgreSQL 18 nie umie przyjąć gotowych
-- wartości do kolumny generowanej. `ADD COLUMN ... GENERATED` liczy wszystko od razu
-- w jednym wątku, a `ALTER COLUMN ... SET EXPRESSION AS` przepisuje tabelę i liczy
-- od nowa. Kolumna generowana wirtualnie (nowość PG 18) nie daje się zindeksować.
--
-- Rozwiązanie daje tę samą gwarancję, co kolumna generowana — treść i indeks nie
-- mogą się rozjechać — a pozwala wypełnić kolumnę równolegle:
--   1. kolumna zwykła `tsv tsvector` (bez wartości domyślnej, więc bez przepisania tabeli),
--   2. wypełnienie w zakresach klucza, po jednym połączeniu na zakres,
--   3. DOPIERO POTEM wyzwalacz `wspolne.tsv_odswiez`, który przy każdym INSERT i UPDATE
--      nadpisuje `tsv` wartością wyliczoną z kolumn źródłowych i nie pozwala wpisać tam
--      niczego innego; gdy kolumny źródłowe się nie zmieniły, przepisuje starą wartość,
--      więc liczniki repozytorium nie płacą za przeliczanie tekstu,
--   4. na końcu indeks GIN.
-- Kolejność 2 przed 3 jest konieczna: wyzwalacz założony wcześniej liczyłby tsvector
-- dwa razy dla każdego wiersza wypełnienia.

CREATE OR REPLACE FUNCTION wspolne.tsv_odswiez() RETURNS trigger
LANGUAGE plpgsql AS $wyzwalacz$
DECLARE
  nowy   jsonb := to_jsonb(NEW);
  stary  jsonb;
  bez_zmian boolean := TG_OP = 'UPDATE';
  kolumna text;
  tekst  text := '';
BEGIN
  IF TG_OP = 'UPDATE' THEN
    stary := to_jsonb(OLD);
    FOREACH kolumna IN ARRAY TG_ARGV LOOP
      IF (nowy ->> kolumna) IS DISTINCT FROM (stary ->> kolumna) THEN
        bez_zmian := false;
      END IF;
    END LOOP;
    IF bez_zmian THEN
      NEW.tsv := OLD.tsv;          -- treść ta sama: indeks też ten sam, bez liczenia
      RETURN NEW;
    END IF;
  END IF;

  FOREACH kolumna IN ARRAY TG_ARGV LOOP
    tekst := tekst || ' ' || coalesce(nowy ->> kolumna, '');
  END LOOP;
  NEW.tsv := to_tsvector('polski', tekst);
  RETURN NEW;
END
$wyzwalacz$;

COMMENT ON FUNCTION wspolne.tsv_odswiez() IS
  'Utrzymuje kolumnę tsv z kolumn podanych jako argumenty wyzwalacza. Zastępuje kolumnę generowaną z planu 11 — powód w 11-pelnotekstowe.sql.';

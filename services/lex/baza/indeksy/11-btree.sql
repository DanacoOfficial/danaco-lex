-- Rozdz. 11 — indeksy dosłowne (btree). Budowane jako pierwsze, bo są tanie
-- (minuty) i bo tor pełnotekstowy z nich korzysta przy zawężaniu.
--
-- Czego tu nie ma, choć jest w tabeli rozdz. 11:
--   · `wspolne.indeks(nr)` — klucz główny rejestru, powstaje w rozdz. 4.2,
--   · `akty.akt(eli)` — UNIQUE w definicji tabeli (rozdz. 5.1),
--   · `akty.akt_oznaczenie(oznaczenie, rodzaj)` — klucz główny tabeli (rozdz. 5.1).
-- Ich obecność sprawdza buduj_indeksy.py, nie zakłada ich drugi raz.

SET maintenance_work_mem = '4GB';

-- Dosłowny — przepis. Jednoznaczność (akt, numer kanoniczny) jest wymogiem planu 5.3;
-- gdyby dane jej nie spełniały, budowa ma stanąć tutaj, a nie przy pierwszym zapytaniu.
CREATE UNIQUE INDEX IF NOT EXISTS jednostka_akt_numer
  ON akty.jednostka (akt_id, numer_kanon);

-- Ten sam tor po numerze znormalizowanym — `398⁹` i `398_9` trafiają w ten sam wiersz.
-- Indeks funkcyjny, bo `numer_kanon` bywa zapisany indeksem górnym, a zapytanie nigdy.
CREATE INDEX IF NOT EXISTS jednostka_akt_numer_doslowny
  ON akty.jednostka (akt_id, wspolne.numer_doslowny(numer_kanon));

-- Skrót aktu z zapytania („KC”, „k.c.”, „kc”) wpada bez względu na wielkość liter.
CREATE INDEX IF NOT EXISTS akt_oznaczenie_male_litery
  ON akty.akt_oznaczenie (lower(oznaczenie));

-- Dosłowny — sygnatura.
CREATE INDEX IF NOT EXISTS orzeczenie_sygnatura
  ON orzecznictwo.orzeczenie (sygnatura_norm, data_orzeczenia);

-- Przepis główny → orzeczenia („komplet orzecznictwa do art. 415 k.c.”).
CREATE INDEX IF NOT EXISTS orzeczenie_przepis_glowny
  ON orzecznictwo.orzeczenie (przepis_glowny_id, data_orzeczenia DESC);

-- Repozytorium — liście drzewa orzecznictwa (rozdz. 14.2 i 14.3).
CREATE INDEX IF NOT EXISTS orzeczenie_sad
  ON orzecznictwo.orzeczenie (sad_id, data_orzeczenia DESC, sygnatura);
CREATE INDEX IF NOT EXISTS orzeczenie_wydzial
  ON orzecznictwo.orzeczenie (wydzial_id, data_orzeczenia DESC, sygnatura);
CREATE INDEX IF NOT EXISTS orzeczenie_galaz_organ
  ON orzecznictwo.orzeczenie (galaz, organ, data_orzeczenia DESC);
CREATE INDEX IF NOT EXISTS orzeczenie_stan_tezy
  ON orzecznictwo.orzeczenie (stan_tezy, sad_id, data_orzeczenia DESC);

-- Rejestr → byt po adresie trwałym (wejście z repozytorium i z akt spraw klientów).
CREATE INDEX IF NOT EXISTS indeks_rodzaj
  ON wspolne.indeks (rodzaj, nr);

-- ── pod złożenie RAG z rozdz. 13.2 (budżet 20 ms na jednostkę) ───────────────

-- Czołówka linii orzeczniczych jednostki (decyzja 45: do odpowiedzi idzie 10).
-- Bez tego `art. 138 KPA` sortował wszystkie 17 839 linii, żeby oddać dziesięć.
CREATE INDEX IF NOT EXISTS linia_jednostka_porzadek
  ON pismiennictwo.linia
     (jednostka_id, ugruntowana DESC, wiazan_mocnych DESC, orzeczen DESC, nr);

-- Licznik kolejki ręcznej **na akt** (pole `kolejka` z rozdz. 13.2). Pozycje
-- etapu `przepis-glowny` wskazują akt w `dane->>'eli'`; bez indeksu liczenie
-- szło pełnym przejściem po 1,69 mln wierszy przy każdej odpowiedzi.
CREATE INDEX IF NOT EXISTS kolejka_przepis_glowny_akt
  ON wspolne.kolejka_reczna ((dane->>'eli'))
  WHERE etap = 'przepis-glowny' AND rozstrzygnieto IS NULL;

-- Trzeciego indeksu tej grupy — `orzeczenie_porzadek_13_2`, całego porządku
-- orzeczeń przepisu — tutaj nie ma **celowo**: jego wyrażenia (ranga organu,
-- kolejność stanu tezy) muszą być co do znaku takie same, jak `ORDER BY`
-- w usłudze, więc zakłada go `baza/naprawy/10_budzet_zlozenia.py`, składając
-- DDL z `uslugi/zapytania/zlozenie.py`. Jedno źródło prawdy, sprawdzane planem.

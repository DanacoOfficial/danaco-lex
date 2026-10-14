-- Rozdz. 10.3 — sprawdzenie etapu nadania numerów. Bloki wołane przez danacolex_nr.py.

-- @blok: sieroty
-- „Każdy byt ma numer”: dla ośmiu rodzajów bytów liczba wierszy bez wpisu w rejestrze.
-- Warunek odbioru: w każdym wierszu `bez_numeru = 0`.
  SELECT 'orzeczenie' AS rodzaj, count(*) AS bez_numeru
    FROM orzecznictwo.orzeczenie o LEFT JOIN wspolne.indeks i ON i.nr = o.nr WHERE i.nr IS NULL
UNION ALL SELECT 'akt', count(*)
    FROM akty.akt t LEFT JOIN wspolne.indeks i ON i.nr = t.nr WHERE i.nr IS NULL
UNION ALL SELECT 'jednostka', count(*)
    FROM akty.jednostka t LEFT JOIN wspolne.indeks i ON i.nr = t.nr WHERE i.nr IS NULL
UNION ALL SELECT 'teza', count(*)
    FROM pismiennictwo.teza t LEFT JOIN wspolne.indeks i ON i.nr = t.nr WHERE i.nr IS NULL
-- Decyzja 35: 446 autotez wstrzymanych błędem gałęzi numeru nie ma i mieć nie
-- może — nie są sierotami rejestru, tylko bytami świadomie poza publikacją.
UNION ALL SELECT 'autoteza', count(*)
    FROM pismiennictwo.autoteza t LEFT JOIN wspolne.indeks i ON i.nr = t.nr
   WHERE i.nr IS NULL
     AND t.powod_wstrzymania IS DISTINCT FROM 'blad-galezi-bez-zakotwiczenia'
UNION ALL SELECT 'linia', count(*)
    FROM pismiennictwo.linia t LEFT JOIN wspolne.indeks i ON i.nr = t.nr WHERE i.nr IS NULL
UNION ALL SELECT 'komentarz', count(*)
    FROM pismiennictwo.komentarz t LEFT JOIN wspolne.indeks i ON i.nr = t.nr WHERE i.nr IS NULL
-- Prawo miejscowe: numer nadaje ładowacz biegu, rejestr domyka bieg scalenia.
UNION ALL SELECT 'akt_miejscowy', count(*)
    FROM prawo_miejscowe.akt_miejscowy t LEFT JOIN wspolne.indeks i ON i.nr = t.nr
   WHERE i.nr IS NULL;

-- @blok: rozklad
-- Rozkład rejestru: ile bytów każdego rodzaju i w jakim zakresie numerów (plan 10.1).
SELECT rodzaj, count(*) AS bytow, min(nr) AS najmniejszy, max(nr) AS najwiekszy
  FROM wspolne.indeks GROUP BY rodzaj ORDER BY min(nr);

-- @blok: zakres-orzeczen
-- Orzeczenia mają zostać w zakresie bazy zastanej i numerów scalenia (plan 10.1).
SELECT count(*) AS poza_zakresem
  FROM wspolne.indeks
 WHERE rodzaj = 'orzeczenie' AND nr NOT BETWEEN 100001 AND 170512180;

-- @blok: zakres-pozostalych
-- Pozostałe byty biorą numer z sekwencji, czyli od 170 512 181 wzwyż.
SELECT count(*) AS ponizej_sekwencji
  FROM wspolne.indeks
 WHERE rodzaj <> 'orzeczenie' AND nr < 170512181;

-- @blok: etykieta-wzorcowa
-- Postać zewnętrzna: dziesięć cyfr z zerami wiodącymi, składana przez bazę.
SELECT etykieta FROM wspolne.indeks WHERE nr = 922791;

-- @blok: etykieta-postac
-- Żadna etykieta nie wypada ze wzorca `[DanacoLex nr 0000000000]`.
SELECT count(*) AS zla_postac
  FROM wspolne.indeks WHERE etykieta !~ '^\[DanacoLex nr [0-9]{10}\]$';

-- @blok: adres-jednoznaczny
-- Jednoznaczność adresu trwałego jest wymuszona przez UNIQUE; tu liczba kontrolna.
SELECT count(*) AS adresow, count(DISTINCT adres_trwaly) AS roznych FROM wspolne.indeks;

-- @blok: wskazanie-spojne
-- Wpis rejestru wskazuje ten schemat i tę tabelę, w której byt naprawdę leży.
SELECT count(*) AS zle_wskazanie
  FROM wspolne.indeks
 WHERE (rodzaj, schemat, tabela) NOT IN (
   ('orzeczenie','orzecznictwo','orzeczenie'), ('akt','akty','akt'),
   ('jednostka','akty','jednostka'), ('teza','pismiennictwo','teza'),
   ('autoteza','pismiennictwo','autoteza'), ('linia','pismiennictwo','linia'),
   ('komentarz','pismiennictwo','komentarz'),
   ('akt_miejscowy','prawo_miejscowe','akt_miejscowy'));

-- @blok: sieroty-rejestru
-- Odwrotna strona sprawdzenia „każdy byt ma numer": czy każdy numer ma byt.
-- Rejestr bywa zapełniany wprost ze źródeł, więc może wskazywać wiersz, którego
-- ładowacz ostatecznie nie wczytał — to nie jest błąd bazy, tylko pozycja do
-- rozstrzygnięcia, i ma być policzona, a nie przemilczana.
  SELECT 'orzeczenie' AS rodzaj, count(*) AS bez_bytu FROM wspolne.indeks i
   WHERE i.rodzaj = 'orzeczenie'
     AND NOT EXISTS (SELECT 1 FROM orzecznictwo.orzeczenie t WHERE t.nr = i.klucz)
UNION ALL SELECT 'akt', count(*) FROM wspolne.indeks i WHERE i.rodzaj = 'akt'
     AND NOT EXISTS (SELECT 1 FROM akty.akt t WHERE t.id = i.klucz)
UNION ALL SELECT 'jednostka', count(*) FROM wspolne.indeks i WHERE i.rodzaj = 'jednostka'
     AND NOT EXISTS (SELECT 1 FROM akty.jednostka t WHERE t.id = i.klucz)
UNION ALL SELECT 'teza', count(*) FROM wspolne.indeks i WHERE i.rodzaj = 'teza'
     AND NOT EXISTS (SELECT 1 FROM pismiennictwo.teza t WHERE t.id = i.klucz)
UNION ALL SELECT 'autoteza', count(*) FROM wspolne.indeks i WHERE i.rodzaj = 'autoteza'
     AND NOT EXISTS (SELECT 1 FROM pismiennictwo.autoteza t WHERE t.id = i.klucz)
UNION ALL SELECT 'linia', count(*) FROM wspolne.indeks i WHERE i.rodzaj = 'linia'
     AND NOT EXISTS (SELECT 1 FROM pismiennictwo.linia t WHERE t.id = i.klucz)
UNION ALL SELECT 'komentarz', count(*) FROM wspolne.indeks i WHERE i.rodzaj = 'komentarz'
     AND NOT EXISTS (SELECT 1 FROM pismiennictwo.komentarz t WHERE t.id = i.klucz)
UNION ALL SELECT 'akt_miejscowy', count(*) FROM wspolne.indeks i WHERE i.rodzaj = 'akt_miejscowy'
     AND NOT EXISTS (SELECT 1 FROM prawo_miejscowe.akt_miejscowy t WHERE t.id = i.klucz);

-- @blok: probka-losowa
-- Tysiąc losowych numerów do sprawdzenia rozwiązania w obie strony (danacolex_nr.py
-- dopytuje o nie tabelę po tabeli, bo `schemat.tabela` jest w danych, nie w zapytaniu).
SELECT nr, rodzaj, schemat, tabela, klucz, adres_trwaly
  FROM wspolne.indeks ORDER BY random() LIMIT 1000;

-- @blok: zrzut
-- Zrzut rejestru do porównania powtarzalności (suma SHA-256 dwóch budów).
COPY (SELECT nr, rodzaj, schemat, tabela, klucz, adres_trwaly
        FROM wspolne.indeks ORDER BY nr) TO STDOUT WITH (FORMAT csv);

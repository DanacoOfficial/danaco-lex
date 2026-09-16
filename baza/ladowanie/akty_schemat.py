"""Schemat `akty` — rozdz. 5.1–5.3 planu budowy.

DDL stoi w kodzie ładowacza, bo tablice aktów należą do rozdz. 5, a nie do
rozdz. 3–4 (`baza/schematy/` prowadzi agent środowiska bazy). Ładowacz zakłada
je sam, gdy schemat `wspolne` już stoi.

Budowa idzie do schematu `akty` (4.1); publikacja z rozdz. 15 zmienia nazwy.
"""

DDL = """
CREATE SCHEMA IF NOT EXISTS akty;

-- 5.1 Tożsamość aktu: adres rejestru ELI, jedna pozycja na łańcuch tożsamości.
CREATE TABLE IF NOT EXISTS akty.akt (
  id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  eli                text NOT NULL UNIQUE
                     CHECK (eli ~ '^(DU|MP)/[0-9]{4}/[0-9]+$'),
  publikator         text NOT NULL CHECK (publikator IN ('DU','MP')),
  rok                int  NOT NULL,
  pozycja            int  NOT NULL,
  adres_publikacyjny text,
  tytul              text NOT NULL,
  -- Nazwa potoczna: tytuł po odcięciu formuły „Ustawa z dnia … r.".
  -- Wchodzi do etykiety wektora (12.1). Nazwy się nie tnie (decyzja 38).
  nazwa_potoczna     text,
  typ                text,
  status             text,
  w_mocy             boolean NOT NULL,
  data_aktu          date,
  wejscie_w_zycie    date,
  wazny_od           date,
  data_uchylenia     date,
  czy_nowelizowany   boolean NOT NULL,
  aktow_zmieniajacych int,
  data_ostatniej_nowelizacji   date,
  najblizsza_nowelizacja_przyszla date,
  pozycje_lancucha   jsonb NOT NULL DEFAULT '[]'::jsonb,
  -- Akt bez tekstu jest widoczny w repozytorium z jawnym powodem i nie
  -- dostaje wektora. Powód nigdy nie jest pusty po cichu (4.4).
  brak_tekstu_powod  text
                     CHECK (brak_tekstu_powod IS NULL OR brak_tekstu_powod IN
                            ('tylko-skan','brak-w-eli','ocr-nieuzyteczny',
                             'nie-wczytano','tylko-brzmienie-oglaszane')),
  wady               text[] NOT NULL DEFAULT '{}'
);

-- 5.1 Oznaczenia aktu: skróty schodzą do tablicy, tożsamością zostaje ELI.
CREATE TABLE IF NOT EXISTS akty.akt_oznaczenie (
  oznaczenie text   NOT NULL,
  rodzaj     text   NOT NULL
             CHECK (rodzaj IN ('skrot-urzedowy','skrot-potoczny',
                               'tytul-wersalikami','adres-isap','adres-rejestru')),
  akt_id     bigint NOT NULL REFERENCES akty.akt(id),
  zrodlo     text   NOT NULL,
  PRIMARY KEY (oznaczenie, rodzaj)
);
CREATE INDEX IF NOT EXISTS akt_oznaczenie_akt ON akty.akt_oznaczenie (akt_id);

-- 5.2 Pełny tekst aktu. Skrótów, wycinków i podsumowań nie ma w tej tablicy.
CREATE TABLE IF NOT EXISTS akty.akt_tekst (
  akt_id        bigint PRIMARY KEY REFERENCES akty.akt(id),
  -- Wylacznie postaci urzedowe. Tekst ujednolicony stoi w akty.akt_tekst_zlozony;
  -- zasada: dokumentacja/POSTACIE-TEKSTU.md.
  postac        text NOT NULL CHECK (postac IN ('tekst ogloszony','tekst jednolity')),
  sposob_wydobycia text,
  stan_na       date,
  tekst         text NOT NULL,
  znakow        int  GENERATED ALWAYS AS (length(tekst)) STORED,
  zrodlo_plik   text NOT NULL,
  odpowiada_stanowi_biezacemu boolean NOT NULL,
  powod_oceny   text NOT NULL
);

-- 5.3 Jednostki redakcyjne.
CREATE TABLE IF NOT EXISTS akty.jednostka (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  akt_id       bigint NOT NULL REFERENCES akty.akt(id),
  numer_kanon  text   NOT NULL,
  oznaczenie   text,
  tytul        text,
  sciezka      ltree,
  uchylony     boolean NOT NULL DEFAULT false,
  zrodlowy_id  bigint,
  UNIQUE (akt_id, numer_kanon)
);
CREATE INDEX IF NOT EXISTS jednostka_sciezka ON akty.jednostka USING gist (sciezka);

-- 5.3 Brzmienia z osią czasu. Zakresy jednej jednostki nie mogą nachodzić —
-- wymusza to ograniczenie EXCLUDE, a nie sprawdzenie w kodzie ładowacza.
CREATE TABLE IF NOT EXISTS akty.brzmienie (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jednostka_id  bigint NOT NULL REFERENCES akty.jednostka(id),
  obowiazuje    daterange NOT NULL,
  tekst         text NOT NULL,
  zrodlo        text NOT NULL CHECK (zrodlo IN ('biezace','historyczne','os-czasu')),
  pewnosc       text,
  akt_zmieniajacy text[] NOT NULL DEFAULT '{}',
  EXCLUDE USING gist (jednostka_id WITH =, obowiazuje WITH &&)
);
CREATE INDEX IF NOT EXISTS brzmienie_jednostka ON akty.brzmienie (jednostka_id);
"""

# Kolejność opróżniania przy powtórzonym biegu — od tablic zależnych.
TRUNCATE = """
TRUNCATE akty.brzmienie, akty.jednostka, akty.akt_tekst,
         akty.akt_oznaczenie, akty.akt RESTART IDENTITY CASCADE;
"""

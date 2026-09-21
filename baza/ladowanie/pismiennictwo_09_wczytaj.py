#!/usr/bin/env python3
"""Rozdz. 9 — piśmiennictwo: komentarze i linie orzecznicze do PostgreSQL.

Ładuje **prosto ze źródeł**, nie z półproduktów w ``baza/dane-posrednie/``. Powód:
``baza/dane-posrednie/komentarz.tsv.zst`` niesie 7 894 z 8 049 pozycji (155 odpadło
przy rozwiązywaniu przepisu) i **nie niesie treści komentarza** ani flag
``duplikat_starej_bazy`` i ``wady``. Wymóg etapu to 8 049 wierszy i zero
utraconych rekordów, więc półprodukt go nie spełnia.

Wejście
  zrodla_biblioteka/komentarze/jednostki/komentarze.0001.jsonl.zst        3 378
  zrodla_biblioteka/komentarze/jednostki/komentarze-zakup-2026.jsonl.zst  4 671
  zrodla_biblioteka/linie-orzecznicze/jednostki/linie.0001.jsonl.zst      1 115
  zrodla_biblioteka/linie-orzecznicze/jednostki/linia_orzeczenia.0001.jsonl.zst  9 723
  zrodla/orzecznictwo/mapa-id-danaco.tsv    stare ``lex_nr`` → ``danaco_id``

Przypięcie do przepisu: ``kodeks`` → ``akty.akt_oznaczenie`` (tylko oznaczenia
jednoznaczne), ``numer_artykulu`` → ``akty.jednostka.numer_kanon``. Brak
przypięcia **nie odrzuca wiersza** — zostaje ``jednostka_id IS NULL`` i wpis
w ``wspolne.kolejka_reczna`` z powodem.

Powiązania linia→orzeczenie wiążemy przez ``lex_nr`` (stare ``id``) i mapę,
z odwrotem na ``sygnatura_norm``. Gdy ``orzecznictwo.orzeczenie`` jest jeszcze
w ładowaniu, ``--bez-powiazan`` pomija ten krok, a ``--tylko-powiazania``
dokłada go później, bez ruszania komentarzy.

Użycie
  python3 baza/ladowanie/pismiennictwo_09_wczytaj.py            # całość
  python3 baza/ladowanie/pismiennictwo_09_wczytaj.py --sucho    # bez bazy
  python3 baza/ladowanie/pismiennictwo_09_wczytaj.py --bez-powiazan
  python3 baza/ladowanie/pismiennictwo_09_wczytaj.py --tylko-powiazania
"""

from __future__ import annotations

import argparse
import collections
import datetime
import io
import json
import os
import re
import subprocess
import sys
from datetime import timezone as _strefa
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLA = KORZEN / "zrodla_biblioteka"
DZIENNIKI = KORZEN / "dzienniki"
SCHEMAT_SQL = KORZEN / "baza" / "schematy" / "21_rozdz_9_pismiennictwo.sql"

PLIK_KOMENTARZE = {
    "stara-baza": ZRODLA / "komentarze" / "jednostki" / "komentarze.0001.jsonl.zst",
    "zakup-2026": ZRODLA
    / "komentarze"
    / "jednostki"
    / "komentarze-zakup-2026.jsonl.zst",
}
PLIK_LINIE = ZRODLA / "linie-orzecznicze" / "jednostki" / "linie.0001.jsonl.zst"
PLIK_POWIAZANIA = (
    ZRODLA / "linie-orzecznicze" / "jednostki" / "linia_orzeczenia.0001.jsonl.zst"
)
PLIK_MAPA = ZRODLA / "wyciag" / "mapa-id-danaco.tsv"

DSN = os.environ.get(
    "DANACO_LEX_DSN", "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
)

# Oczekiwania etapu — sprawdzenie na końcu porównuje z nimi stan tabel.
OCZEKIWANE_KOMENTARZE = 8049
OCZEKIWANE_LINIE = 1115
OCZEKIWANE_POWIAZANIA = 9723
OCZEKIWANE_DUPLIKATY = 997


# ── czytanie źródeł ───────────────────────────────────────────────────────────


def czytaj_jsonl_zst(sciezka: Path):
    """Strumień rekordów z pliku ``.jsonl.zst``; ``zstd`` jako podproces."""
    proc = subprocess.Popen(
        ["zstd", "-dcq", str(sciezka)], stdout=subprocess.PIPE, bufsize=1 << 20
    )
    assert proc.stdout is not None
    with io.TextIOWrapper(proc.stdout, encoding="utf-8") as strumien:
        for wiersz in strumien:
            wiersz = wiersz.strip()
            if wiersz:
                yield json.loads(wiersz)
    proc.wait()
    if proc.returncode:
        raise RuntimeError(f"zstd zwrócił {proc.returncode} dla {sciezka}")


def tekst(wartosc) -> str:
    """``None`` i literalne ``"None"`` ze źródła traktujemy jako brak."""
    if wartosc is None:
        return ""
    s = str(wartosc).strip()
    return "" if s in {"None", "null", "NULL"} else s


PRZEDROSTEK = re.compile(r"^(?:art\.?|artykuł|§)\s*", re.IGNORECASE)


def numer_kanon(surowy: str) -> str:
    """Numer artykułu w postaci z ``akty.jednostka.numer_kanon``.

    Źródło podaje zwykle sam numer (``415``, ``7a``), czasem całe ``art. 415``.
    Znaki niełamiące i indeksy górne sprowadzamy do postaci płaskiej.
    """
    s = tekst(surowy)
    if not s:
        return ""
    s = s.replace(" ", " ").replace("‑", "-")
    s = PRZEDROSTEK.sub("", s).strip()
    # indeksy górne (art. 398⁹) → zapis płaski, zgodnie z baza/indeksy
    gorne = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
    s = s.translate(gorne)
    s = s.replace("^", "").replace(" ", "")
    return s.lower()


def klucz_publikacji(rek: dict) -> tuple[str, str, str]:
    """Publikacja bez tytułu bierze nazwę księgi ze ścieżki — to ona rozdziela materiał."""
    tytul = tekst(rek.get("publikacja"))
    if not tytul:
        czlony = tekst(rek.get("sciezka")).split("/")
        tytul = czlony[2] if len(czlony) > 2 else (tekst(rek.get("autor")) or "bez-tytulu")
    return tytul, tekst(rek.get("wydawnictwo")), tekst(rek.get("rok_wydania"))


def jako_liczba(wartosc) -> int:
    try:
        return int(float(tekst(wartosc) or 0))
    except (TypeError, ValueError):
        return 0


def lista_tekstow(wartosc) -> list[str]:
    """``wady`` i ``tezy`` przychodzą raz listą, raz jej zapisem tekstowym."""
    if wartosc is None:
        return []
    if isinstance(wartosc, list):
        return [str(x) for x in wartosc]
    s = tekst(wartosc)
    if not s or s in {"[]"}:
        return []
    try:
        wynik = json.loads(s.replace("'", '"'))
        return [str(x) for x in wynik] if isinstance(wynik, list) else [s]
    except json.JSONDecodeError:
        return [s]


def prawda(wartosc) -> bool:
    if isinstance(wartosc, bool):
        return wartosc
    return tekst(wartosc).lower() in {"true", "1", "tak", "t"}


# ── zbieranie wsadu ───────────────────────────────────────────────────────────


def zbierz_komentarze() -> tuple[list[dict], dict[tuple[str, str, str], int], dict]:
    wiersze: list[dict] = []
    publikacje: dict[tuple[str, str, str], int] = {}
    licz: collections.Counter[str] = collections.Counter()

    for zrodlo, sciezka in PLIK_KOMENTARZE.items():
        for rek in czytaj_jsonl_zst(sciezka):
            licz[f"{zrodlo}-wierszy"] += 1
            klucz = klucz_publikacji(rek)
            pub_id = publikacje.setdefault(klucz, len(publikacje) + 1)

            numer = numer_kanon(rek.get("numer_artykulu"))
            if not numer:
                licz[f"{zrodlo}-bez-numeru-artykulu"] += 1
            tezy = lista_tekstow(rek.get("tezy"))
            wady = lista_tekstow(rek.get("wady"))
            dubel = prawda(rek.get("duplikat_starej_bazy"))
            if dubel:
                licz["duplikatow-starej-bazy"] += 1
            licz["tez-w-polu-tezy"] += len(tezy)

            wiersze.append(
                {
                    "zrodlo": zrodlo,
                    "id_zrodlowe": jako_liczba(rek.get("id")),
                    "pub_id": pub_id,
                    "kodeks": tekst(rek.get("kodeks")),
                    "numer_artykulu": tekst(rek.get("numer_artykulu")),
                    "numer_kanon": numer,
                    "autor": tekst(rek.get("autor")),
                    "tytul_artykulu": tekst(rek.get("tytul_artykulu")),
                    "stan_prawny": tekst(rek.get("stan_prawny")),
                    "kompletnosc": tekst(rek.get("kompletnosc")),
                    "licencja": tekst(rek.get("licencja")),
                    "znakow": jako_liczba(rek.get("liczba_znakow")),
                    "tresc": tekst(rek.get("tresc")),
                    "hash": tekst(rek.get("hash")),
                    "sciezka": tekst(rek.get("sciezka")),
                    "jednostka_typ": tekst(rek.get("jednostka_typ")),
                    "pozycja_w_ksiedze": (
                        jako_liczba(rek.get("pozycja_w_ksiedze"))
                        if tekst(rek.get("pozycja_w_ksiedze"))
                        else None
                    ),
                    "tezy": json.dumps(tezy, ensure_ascii=False),
                    "wady": wady,
                    "duplikat": dubel,
                }
            )
    return wiersze, publikacje, dict(licz)


def zbierz_linie() -> list[dict]:
    wynik = []
    for rek in czytaj_jsonl_zst(PLIK_LINIE):
        id_zr = jako_liczba(rek.get("id"))
        wynik.append(
            {
                "klucz": f"zrodlowa-{id_zr}",
                "id_zrodlowe": id_zr,
                "rodzaj": "zrodlowa",
                "tytul": tekst(rek.get("tytul")),
                "autor": tekst(rek.get("autor")),
                "rok": tekst(rek.get("rok")),
                "status": tekst(rek.get("status")),
                "dziedzina": tekst(rek.get("dziedzina")),
                "zagadnienie": tekst(rek.get("zagadnienie")),
                "publikator": tekst(rek.get("publikator")),
                "licencja": tekst(rek.get("licencja")),
                "plik_tekstu": tekst(rek.get("sciezka")),
                "tresc": tekst(rek.get("tresc")),
            }
        )
    return wynik


def zbierz_powiazania() -> list[dict]:
    pozycje: collections.Counter[int] = collections.Counter()
    wynik = []
    for rek in czytaj_jsonl_zst(PLIK_POWIAZANIA):
        lid = jako_liczba(rek.get("linia_id"))
        pozycje[lid] += 1
        wynik.append(
            {
                "klucz": f"zrodlowa-{lid}",
                "sygnatura": tekst(rek.get("sygnatura")),
                "lex_nr": tekst(rek.get("lex_nr")),
                "pozycja": pozycje[lid],
            }
        )
    return wynik


# ── baza ──────────────────────────────────────────────────────────────────────


def polacz():
    import psycopg

    return psycopg.connect(DSN, autocommit=False)


def zastosuj_schemat() -> None:
    """DDL idempotentny — wołamy psql, żeby nie powielać parsera SQL."""
    srodowisko = dict(os.environ)
    wynik = subprocess.run(
        [
            "psql",
            "-h",
            "127.0.0.1",
            "-U",
            "lex_budowa",
            "-d",
            "lex",
            "-v",
            "ON_ERROR_STOP=1",
            "-q",
            "-f",
            str(SCHEMAT_SQL),
        ],
        env=srodowisko,
        capture_output=True,
        text=True,
    )
    if wynik.returncode:
        raise RuntimeError(f"DDL nie przeszedł:\n{wynik.stderr}")


SQL_WSAD = """
CREATE UNLOGGED TABLE IF NOT EXISTS pismiennictwo.komentarz_wsad (
  zrodlo text, id_zrodlowe bigint, pub_id int, kodeks text, numer_artykulu text,
  numer_kanon text, autor text, tytul_artykulu text, stan_prawny text,
  kompletnosc text, licencja text, znakow int, tresc text, hash text,
  sciezka text, jednostka_typ text, pozycja_w_ksiedze int, tezy jsonb,
  wady text[], duplikat boolean);
CREATE UNLOGGED TABLE IF NOT EXISTS pismiennictwo.publikacja_wsad (
  pub_id int, tytul text, wydawnictwo text, rok text);
CREATE UNLOGGED TABLE IF NOT EXISTS pismiennictwo.linia_wsad (
  klucz text, id_zrodlowe bigint, rodzaj text, tytul text, autor text, rok text,
  status text, dziedzina text, zagadnienie text, publikator text, licencja text,
  plik_tekstu text, tresc text);
CREATE UNLOGGED TABLE IF NOT EXISTS pismiennictwo.powiazanie_wsad (
  klucz text, sygnatura text, lex_nr text, pozycja int);
TRUNCATE pismiennictwo.komentarz_wsad, pismiennictwo.publikacja_wsad,
         pismiennictwo.linia_wsad, pismiennictwo.powiazanie_wsad;
"""

# Oznaczenie aktu bierzemy tylko wtedy, gdy wskazuje jeden akt. Wieloznaczne
# odrzucamy — komentarz przypięty do złego aktu jest gorszy niż nieprzypięty.
SQL_KOMENTARZE = """
INSERT INTO pismiennictwo.publikacja (tytul, wydawnictwo, rok)
SELECT DISTINCT tytul, wydawnictwo, rok FROM pismiennictwo.publikacja_wsad
ON CONFLICT (tytul, wydawnictwo, rok) DO NOTHING;

WITH ozn AS (
  SELECT oznaczenie, min(akt_id) AS akt_id
    FROM akty.akt_oznaczenie
   GROUP BY oznaczenie
  HAVING count(DISTINCT akt_id) = 1
)
INSERT INTO pismiennictwo.komentarz
  (jednostka_id, publikacja_id, zrodlo, id_zrodlowe, kodeks, numer_artykulu,
   stan_prawny, kompletnosc, licencja, znakow, tresc, autor, tytul_artykulu,
   hash, sciezka, jednostka_typ, pozycja_w_ksiedze, tezy, wady,
   duplikat_starej_bazy)
SELECT j.id, p.id, w.zrodlo, w.id_zrodlowe, w.kodeks, w.numer_artykulu,
       w.stan_prawny, w.kompletnosc, w.licencja, w.znakow, w.tresc, w.autor,
       w.tytul_artykulu, w.hash, w.sciezka, w.jednostka_typ,
       w.pozycja_w_ksiedze, w.tezy, w.wady, w.duplikat
  FROM pismiennictwo.komentarz_wsad w
  JOIN pismiennictwo.publikacja_wsad pw ON pw.pub_id = w.pub_id
  JOIN pismiennictwo.publikacja p
    ON p.tytul = pw.tytul AND p.wydawnictwo = pw.wydawnictwo AND p.rok = pw.rok
  LEFT JOIN ozn o ON o.oznaczenie = w.kodeks
  LEFT JOIN akty.jednostka j
    ON j.akt_id = o.akt_id AND lower(j.numer_kanon) = w.numer_kanon
 WHERE w.numer_kanon IS NOT NULL
ON CONFLICT (zrodlo, id_zrodlowe) DO NOTHING;
"""

SQL_LINIE = """
INSERT INTO pismiennictwo.linia
  (klucz, id_zrodlowe, rodzaj, tytul, autor, rok, status, dziedzina,
   zagadnienie, publikator, licencja, plik_tekstu, tresc)
SELECT klucz, id_zrodlowe, rodzaj, tytul, autor, rok, status, dziedzina,
       zagadnienie, publikator, licencja, plik_tekstu, tresc
  FROM pismiennictwo.linia_wsad
ON CONFLICT (klucz) DO NOTHING;
"""

# ``lex_nr`` to stare ``id`` (reguła tablicy). Mapa jest pierwszą drogą,
# ``sygnatura_norm`` odwrotem, gdy mapa nie zna numeru.
SQL_POWIAZANIA = """
CREATE UNLOGGED TABLE IF NOT EXISTS pismiennictwo.mapa_wsad (
  id bigint, danaco_id bigint);
"""

SQL_POWIAZANIA_WSTAW = """
INSERT INTO pismiennictwo.linia_orzeczenie (linia_id, orzeczenie_nr, pozycja,
                                            sygnatura, lex_nr)
SELECT l.id, o.nr, min(w.pozycja), min(w.sygnatura), min(w.lex_nr)
  FROM pismiennictwo.powiazanie_wsad w
  JOIN pismiennictwo.linia l ON l.klucz = w.klucz
  LEFT JOIN pismiennictwo.mapa_wsad m ON m.id = w.lex_nr::bigint
  JOIN orzecznictwo.orzeczenie o
    ON o.nr = COALESCE(m.danaco_id, w.lex_nr::bigint)
 GROUP BY l.id, o.nr
ON CONFLICT (linia_id, orzeczenie_nr) DO NOTHING;
"""

SQL_ORZECZEN_W_LINII = """
UPDATE pismiennictwo.linia l
   SET orzeczen = z.ile
  FROM (SELECT linia_id, count(*) AS ile
          FROM pismiennictwo.linia_orzeczenie GROUP BY linia_id) z
 WHERE z.linia_id = l.id AND l.orzeczen <> z.ile;
"""


def kopiuj(kur, tabela: str, kolumny: list[str], wiersze: list[dict]) -> None:
    with kur.copy(
        f"COPY {tabela} ({', '.join(kolumny)}) FROM STDIN"
    ) as kopia:
        for w in wiersze:
            kopia.write_row([w[k] for k in kolumny])


def kopiuj_mape(kur) -> int:
    """3,18 mln par — COPY z pliku, nie przez pamięć Pythona."""
    kur.execute("TRUNCATE pismiennictwo.mapa_wsad")
    with open(PLIK_MAPA, "rb") as plik:
        plik.readline()  # nagłówek
        with kur.copy(
            "COPY pismiennictwo.mapa_wsad (id, danaco_id) FROM STDIN "
            "WITH (FORMAT csv, DELIMITER E'\\t')"
        ) as kopia:
            while blok := plik.read(1 << 22):
                kopia.write(blok)
    kur.execute("CREATE INDEX IF NOT EXISTS mapa_wsad_id ON pismiennictwo.mapa_wsad (id)")
    kur.execute("SELECT count(*) FROM pismiennictwo.mapa_wsad")
    return kur.fetchone()[0]


def kolejka(kur, komentarze: list[dict]) -> int:
    """Pozycja bez przypięcia dostaje jawny powód. Nigdy NULL po cichu."""
    kur.execute(
        "DELETE FROM wspolne.kolejka_reczna WHERE etap IN "
        "('komentarz-bez-przepisu','linia-bez-orzeczen')"
    )
    # Rozstrzygamy, na czym naprawdę stanęło: na skrócie czy na numerze artykułu.
    # Dotąd powód zawsze obwiniał skrót, gdy tylko `kodeks` było niepuste — a 540
    # z 1 667 takich pozycji miało skrót rozwiązywalny i brakowało im wyłącznie
    # jednostki. Komunikat wysyłał czytającego pod zły adres.
    kur.execute(
        """
        WITH jedn AS (
          SELECT oznaczenie, min(akt_id) AS akt_id FROM akty.akt_oznaczenie
           GROUP BY oznaczenie HAVING count(DISTINCT akt_id) = 1
        )
        SELECT k.id, k.zrodlo, k.id_zrodlowe, k.kodeks, k.numer_artykulu,
               k.jednostka_typ, o.akt_id IS NOT NULL AS skrot_ok
          FROM pismiennictwo.komentarz k
          LEFT JOIN jedn o ON o.oznaczenie = k.kodeks
         WHERE k.jednostka_id IS NULL
        """
    )
    braki = kur.fetchall()
    for kid, zrodlo, id_zr, kodeks, numer, typ, skrot_ok in braki:
        powod = (
            "pozycja nieartykułowa (wstęp, wykaz skrótów, preambuła)"
            if not numer or typ in {"preambula", "wstep"}
            else f"skrót '{kodeks}' rozwiązany, ale aktu nie ma jednostki "
                 f"o numerze '{numer}' (luka segmentacji)"
            if skrot_ok
            else f"skrót aktu '{kodeks}' bez jednoznacznego oznaczenia w akty.akt_oznaczenie"
            if kodeks
            else "brak skrótu aktu w źródle"
        )
        kur.execute(
            "INSERT INTO wspolne.kolejka_reczna "
            "(etap, schemat, tabela, klucz, powod, dane) "
            "VALUES ('komentarz-bez-przepisu', 'pismiennictwo', 'komentarz', "
            "%s, %s, %s)",
            (
                kid,
                powod,
                json.dumps(
                    {
                        "zrodlo": zrodlo,
                        "id_zrodlowe": id_zr,
                        "kodeks": kodeks,
                        "numer_artykulu": numer,
                    },
                    ensure_ascii=False,
                ),
            ),
        )
    return len(braki)


def liczba(kur, sql: str) -> int:
    kur.execute(sql)
    wiersz = kur.fetchone()
    return int(wiersz[0]) if wiersz and wiersz[0] is not None else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sucho", action="store_true", help="policz na plikach, nie dotykaj bazy")
    parser.add_argument("--bez-powiazan", action="store_true", help="pomiń linia_orzeczenie")
    parser.add_argument("--tylko-powiazania", action="store_true", help="dołóż same powiązania")
    args = parser.parse_args()

    start = datetime.datetime.now(_strefa.utc)
    print(f"[{start:%H:%M:%S}] rozdz. 9 — piśmiennictwo: start", flush=True)

    komentarze, publikacje, licz = ([], {}, {})
    if not args.tylko_powiazania:
        komentarze, publikacje, licz = zbierz_komentarze()
        print(
            f"  komentarze ze źródeł: {len(komentarze)}, publikacji {len(publikacje)}",
            flush=True,
        )
        if len(komentarze) != OCZEKIWANE_KOMENTARZE:
            print(
                f"  UWAGA: oczekiwano {OCZEKIWANE_KOMENTARZE}, źródła dały {len(komentarze)}",
                flush=True,
            )
    linie = zbierz_linie() if not args.tylko_powiazania else []
    powiazania = [] if args.bez_powiazan else zbierz_powiazania()
    if linie:
        print(f"  linie źródłowe: {len(linie)}", flush=True)
    if powiazania:
        print(f"  powiązania: {len(powiazania)}", flush=True)

    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "9",
        "komentarzy_ze_zrodel": len(komentarze),
        "publikacji_ze_zrodel": len(publikacje),
        "linii_ze_zrodel": len(linie),
        "powiazan_ze_zrodel": len(powiazania),
        "liczniki_zrodel": licz,
    }

    if args.sucho:
        DZIENNIKI.mkdir(parents=True, exist_ok=True)
        (DZIENNIKI / "pismiennictwo-09.json").write_text(
            json.dumps(dane, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print("  tryb na sucho — bazy nie dotykam", flush=True)
        return 0

    zastosuj_schemat()
    print("  DDL zastosowany", flush=True)

    with polacz() as pol:
        kur = pol.cursor()
        kur.execute(
            "SELECT wspolne.bieg_start('pismiennictwo-09', "
            "'baza/ladowanie/pismiennictwo_09_wczytaj.py')"
        )
        bieg = kur.fetchone()[0]
        pol.commit()

        try:
            kur.execute(SQL_WSAD)

            if not args.tylko_powiazania:
                kopiuj(
                    kur,
                    "pismiennictwo.publikacja_wsad",
                    ["pub_id", "tytul", "wydawnictwo", "rok"],
                    [
                        {"pub_id": pid, "tytul": t, "wydawnictwo": w, "rok": r}
                        for (t, w, r), pid in sorted(publikacje.items(), key=lambda p: p[1])
                    ],
                )
                kopiuj(
                    kur,
                    "pismiennictwo.komentarz_wsad",
                    [
                        "zrodlo", "id_zrodlowe", "pub_id", "kodeks", "numer_artykulu",
                        "numer_kanon", "autor", "tytul_artykulu", "stan_prawny",
                        "kompletnosc", "licencja", "znakow", "tresc", "hash",
                        "sciezka", "jednostka_typ", "pozycja_w_ksiedze", "tezy",
                        "wady", "duplikat",
                    ],
                    komentarze,
                )
                kopiuj(
                    kur,
                    "pismiennictwo.linia_wsad",
                    [
                        "klucz", "id_zrodlowe", "rodzaj", "tytul", "autor", "rok",
                        "status", "dziedzina", "zagadnienie", "publikator",
                        "licencja", "plik_tekstu", "tresc",
                    ],
                    linie,
                )
                print("  wsad skopiowany", flush=True)

                # Komentarze domykamy osobną transakcją. Nie zależą od
                # `orzecznictwo.orzeczenie`, a linie owszem (klucz obcy
                # `orzeczenie_wiodace`) — gdy tamta tabela jest właśnie
                # przebudowywana przez inny etap, komentarze nie mają
                # powodu czekać razem z nimi.
                kur.execute("TRUNCATE pismiennictwo.komentarz")
                kur.execute(SQL_KOMENTARZE)
                pol.commit()
                kur.execute("SELECT count(*) FROM pismiennictwo.komentarz")
                print(f"  komentarze wstawione: {kur.fetchone()[0]}", flush=True)

                # Na linie czekamy najwyżej 5 minut; blokada cudzego ALTER-a
                # nie może zatrzymać całego etapu bez śladu.
                try:
                    kur.execute("SET lock_timeout = '300s'")
                    kur.execute(
                        "TRUNCATE pismiennictwo.linia_orzeczenie, pismiennictwo.linia"
                    )
                    kur.execute(SQL_LINIE)
                    pol.commit()
                    kur.execute("SELECT count(*) FROM pismiennictwo.linia")
                    print(f"  linie wstawione: {kur.fetchone()[0]}", flush=True)
                except Exception as blad:  # noqa: BLE001
                    pol.rollback()
                    print(f"  LINIE NIEWCZYTANE (blokada): {blad}", flush=True)
                    dane["linie_blad"] = str(blad)
                finally:
                    kur.execute("SET lock_timeout = 0")
                    pol.commit()

            par = 0
            mapy = 0
            if powiazania:
                try:
                    kur.execute("SET lock_timeout = '300s'")
                    kur.execute(SQL_POWIAZANIA)
                    mapy = kopiuj_mape(kur)
                    print(f"  mapa id→danaco_id: {mapy}", flush=True)
                    kopiuj(
                        kur,
                        "pismiennictwo.powiazanie_wsad",
                        ["klucz", "sygnatura", "lex_nr", "pozycja"],
                        powiazania,
                    )
                    kur.execute(SQL_POWIAZANIA_WSTAW)
                    par = kur.rowcount
                    kur.execute(SQL_ORZECZEN_W_LINII)
                    pol.commit()
                    print(f"  powiązania wstawione: {par}", flush=True)
                except Exception as blad:  # noqa: BLE001
                    pol.rollback()
                    print(f"  POWIĄZANIA NIEWCZYTANE (blokada): {blad}", flush=True)
                    dane["powiazania_blad"] = str(blad)
                finally:
                    kur.execute("SET lock_timeout = 0")
                    pol.commit()

            w_kolejce = kolejka(kur, komentarze)
            pol.commit()

            # ── sprawdzenie etapu ─────────────────────────────────────────────
            pomiar = {
                "komentarzy": liczba(kur, "SELECT count(*) FROM pismiennictwo.komentarz"),
                "komentarzy_przypietych": liczba(
                    kur,
                    "SELECT count(*) FROM pismiennictwo.komentarz "
                    "WHERE jednostka_id IS NOT NULL",
                ),
                "komentarzy_z_trescia": liczba(
                    kur,
                    "SELECT count(*) FROM pismiennictwo.komentarz WHERE tresc <> ''",
                ),
                "znakow_tresci": liczba(
                    kur, "SELECT coalesce(sum(length(tresc)),0) FROM pismiennictwo.komentarz"
                ),
                "duplikatow_oznaczonych": liczba(
                    kur,
                    "SELECT count(*) FROM pismiennictwo.komentarz "
                    "WHERE duplikat_starej_bazy",
                ),
                "z_wadami": liczba(
                    kur,
                    "SELECT count(*) FROM pismiennictwo.komentarz "
                    "WHERE cardinality(wady) > 0",
                ),
                "tez_w_polu_tezy": liczba(
                    kur,
                    "SELECT coalesce(sum(jsonb_array_length(tezy)),0) "
                    "FROM pismiennictwo.komentarz",
                ),
                "jednostek_z_komentarzem": liczba(
                    kur,
                    "SELECT count(DISTINCT jednostka_id) FROM pismiennictwo.komentarz "
                    "WHERE jednostka_id IS NOT NULL",
                ),
                "publikacji": liczba(kur, "SELECT count(*) FROM pismiennictwo.publikacja"),
                "linii": liczba(kur, "SELECT count(*) FROM pismiennictwo.linia"),
                "linii_zrodlowych": liczba(
                    kur,
                    "SELECT count(*) FROM pismiennictwo.linia WHERE rodzaj = 'zrodlowa'",
                ),
                "par_linia_orzeczenie": liczba(
                    kur, "SELECT count(*) FROM pismiennictwo.linia_orzeczenie"
                ),
                "linii_z_orzeczeniami": liczba(
                    kur, "SELECT count(*) FROM pismiennictwo.linia WHERE orzeczen > 0"
                ),
                "w_kolejce": w_kolejce,
                "mapa_par": mapy,
            }
            dane["pomiar"] = pomiar
            for k, v in pomiar.items():
                print(f"    {k}: {v}", flush=True)

            zastrzezenia = []
            if pomiar["komentarzy"] != OCZEKIWANE_KOMENTARZE:
                zastrzezenia.append(
                    f"komentarzy {pomiar['komentarzy']} ≠ {OCZEKIWANE_KOMENTARZE}"
                )
            if pomiar["linii_zrodlowych"] != OCZEKIWANE_LINIE:
                zastrzezenia.append(
                    f"linii źródłowych {pomiar['linii_zrodlowych']} ≠ {OCZEKIWANE_LINIE}"
                )
            if pomiar["duplikatow_oznaczonych"] != OCZEKIWANE_DUPLIKATY:
                zastrzezenia.append(
                    f"duplikatów {pomiar['duplikatow_oznaczonych']} ≠ {OCZEKIWANE_DUPLIKATY}"
                )
            if pomiar["komentarzy_przypietych"] + pomiar["w_kolejce"] != pomiar["komentarzy"]:
                zastrzezenia.append("przypięte + kolejka ≠ wszystkie komentarze")
            dane["zastrzezenia"] = zastrzezenia

            kur.execute("DROP TABLE IF EXISTS pismiennictwo.komentarz_wsad")
            kur.execute("DROP TABLE IF EXISTS pismiennictwo.publikacja_wsad")
            kur.execute("DROP TABLE IF EXISTS pismiennictwo.linia_wsad")
            kur.execute("DROP TABLE IF EXISTS pismiennictwo.powiazanie_wsad")
            kur.execute("DROP TABLE IF EXISTS pismiennictwo.mapa_wsad")

            dane["sekund"] = (datetime.datetime.now(_strefa.utc) - start).total_seconds()
            kur.execute(
                "SELECT wspolne.bieg_koniec(%s, %s, %s, %s, %s, %s)",
                (
                    bieg,
                    "blad" if zastrzezenia else "ok",
                    len(komentarze) + len(linie) + len(powiazania),
                    pomiar["komentarzy"] + pomiar["linii"] + pomiar["par_linia_orzeczenie"],
                    w_kolejce,
                    json.dumps(dane, ensure_ascii=False),
                ),
            )
            pol.commit()
        except Exception as blad:  # noqa: BLE001 — bieg musi się domknąć
            pol.rollback()
            with polacz() as awaryjne:
                awaryjne.execute(
                    "SELECT wspolne.bieg_koniec(%s, 'blad', 0, 0, 0, %s)",
                    (bieg, json.dumps({"blad": str(blad)}, ensure_ascii=False)),
                )
                awaryjne.commit()
            raise

    DZIENNIKI.mkdir(parents=True, exist_ok=True)
    (DZIENNIKI / "pismiennictwo-09.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    if dane["zastrzezenia"]:
        print("SPRAWDZENIE ETAPU ZAWIODŁO: " + "; ".join(dane["zastrzezenia"]), flush=True)
        return 1
    print(f"[{datetime.datetime.now(_strefa.utc):%H:%M:%S}] rozdz. 9 gotowe", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

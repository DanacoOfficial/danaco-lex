#!/usr/bin/env python
"""Hasla przedmiotowe wydawcy (ELI Sejmu) - slownik i przypisanie do aktow.

Po co to jest
-------------
Klasyfikacja aktow pochodzi od wydawcy, nie od nas. Sejmowe API ELI prowadzi
urzedowy slownik hasel przedmiotowych (``/eli/keywords``) i nadaje kazdemu
aktowi zestaw hasel w polu ``keywords`` jego metryki. Ten skrypt odwzorowuje
jedno i drugie: slownik wiernie, bez poprawiania pisowni i bez naszych dodatkow,
oraz powiazanie akt-haslo jako relacje wiele-do-wielu, bo akt ma zwykle kilka
hasel i nie trzeba wybierac jednego wiodacego.

Skad brane sa hasla aktow
-------------------------
Z rejestru lezacego juz na dysku:
``zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json``. Rejestr
powstal z pelnego przebiegu API i niesie pole ``keywords`` przy kazdym akcie,
wiec 164 tys. zapytan do API jest zbedne. Akty, ktorych w rejestrze nie ma,
doczytywane sa z ``/eli/acts/<publikator>/<rok>/<pozycja>`` rownolegle, z
ponowieniami.

Czego skrypt nie robi
---------------------
Nie tworzy wlasnych hasel, nie scala hasel podobnych, nie zgaduje hasla dla
aktu, ktoremu wydawca zadnego nie nadal. Akt bez hasla u wydawcy zostaje bez
hasla u nas i trafia do ``wspolne.kolejka_dziedzin``.

Uruchomienie
------------
    python3 baza/ladowanie/hasla_wydawcy.py slownik   - pobiera i wczytuje slownik
    python3 baza/ladowanie/hasla_wydawcy.py przypisz  - wczytuje powiazania akt-haslo
    python3 baza/ladowanie/hasla_wydawcy.py policz    - podsumowanie bez zapisu
"""
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
REJESTR = KORZEN / "zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json"
API_SLOWNIK = "https://api.sejm.gov.pl/eli/keywords"
API_AKT = "https://api.sejm.gov.pl/eli/acts/{}"
PARTIA = 5000
SKRYPT = "baza/ladowanie/hasla_wydawcy.py"


def pobierz(url, prob=4):
    """Odpowiedz API jako JSON; ponawia przy bledzie sieci."""
    ostatni = None
    for i in range(prob):
        try:
            with urllib.request.urlopen(url, timeout=45) as o:
                return json.loads(o.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001 - kazdy blad sieci wart ponowienia
            ostatni = e
    raise RuntimeError(f"{url}: {ostatni}")


def schemat(cur, con):
    cur.execute(
        """CREATE TABLE IF NOT EXISTS wspolne.haslo_przedmiotowe (
               id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
               nazwa text NOT NULL UNIQUE,
               rodzaj text NOT NULL DEFAULT 'przedmiotowe',
               zrodlo text NOT NULL,
               pobrano timestamptz NOT NULL DEFAULT now())"""
    )
    cur.execute(
        """CREATE TABLE IF NOT EXISTS akty.akt_haslo (
               akt_id bigint NOT NULL REFERENCES akty.akt(id),
               haslo_id bigint NOT NULL REFERENCES wspolne.haslo_przedmiotowe(id),
               zrodlo text NOT NULL,
               wczytano timestamptz NOT NULL DEFAULT now(),
               PRIMARY KEY (akt_id, haslo_id))"""
    )
    cur.execute("CREATE INDEX IF NOT EXISTS akt_haslo_haslo_idx ON akty.akt_haslo (haslo_id)")
    cur.execute(
        "COMMENT ON TABLE wspolne.haslo_przedmiotowe IS "
        "'Urzedowy slownik hasel przedmiotowych ELI Sejmu, odwzorowany wiernie. "
        "Nie dopisywac wlasnych hasel ani nie poprawiac pisowni.'"
    )
    cur.execute(
        "COMMENT ON TABLE akty.akt_haslo IS "
        "'Hasla przedmiotowe nadane aktowi przez wydawcu (pole keywords metryki ELI).'"
    )
    con.commit()


def tryb_slownik(cur, con):
    schemat(cur, con)
    hasla = pobierz(API_SLOWNIK)
    if not isinstance(hasla, list):
        raise SystemExit("slownik hasel nie jest lista - sprawdz ksztalt odpowiedzi API")
    with con.transaction():
        for nazwa in hasla:
            cur.execute(
                """INSERT INTO wspolne.haslo_przedmiotowe (nazwa, rodzaj, zrodlo)
                   VALUES (%s,'przedmiotowe',%s) ON CONFLICT (nazwa) DO NOTHING""",
                (nazwa, API_SLOWNIK),
            )
    con.commit()
    cur.execute("SELECT count(*) FROM wspolne.haslo_przedmiotowe")
    print(f"slownik wydawcy: {len(hasla)} hasel; w bazie: {cur.fetchone()[0]}")


def hasla_aktow(cur):
    """{eli: [hasla]} z rejestru na dysku; brakujace doczytane z API."""
    rej = json.loads(REJESTR.read_text(encoding="utf-8"))
    cur.execute("SELECT id, eli FROM akty.akt")
    akty = cur.fetchall()
    z_dysku, brak = {}, []
    for aid, eli in akty:
        if eli in rej:
            z_dysku[aid] = (rej[eli].get("keywords") or [], "eli-rejestr-2026")
        else:
            brak.append((aid, eli))
    if brak:
        print(f"doczytanie z API: {len(brak)} aktow", file=sys.stderr)

        def jedno(para):
            aid, eli = para
            d = pobierz(API_AKT.format(eli))
            return aid, (d.get("keywords") or [], "api-eli")

        with ThreadPoolExecutor(max_workers=12) as pula:
            for aid, wynik in pula.map(jedno, brak):
                z_dysku[aid] = wynik
    return z_dysku


def tryb_przypisz(cur, con):
    start = datetime.now(timezone.utc)
    schemat(cur, con)
    cur.execute("SELECT nazwa, id FROM wspolne.haslo_przedmiotowe")
    slownik = dict(cur.fetchall())
    mapa = hasla_aktow(cur)

    pary, bez_hasla, obce = [], 0, set()
    for aid, (hasla, zrodlo) in mapa.items():
        if not hasla:
            bez_hasla += 1
            continue
        for h in hasla:
            if h not in slownik:
                obce.add(h)
                continue
            pary.append((aid, slownik[h], zrodlo))
    if obce:
        # Haslo uzyte przy akcie, ktorego nie ma w /eli/keywords - dopisujemy je
        # do slownika, bo pochodzi od wydawcy, nie od nas.
        with con.transaction():
            for h in sorted(obce):
                cur.execute(
                    """INSERT INTO wspolne.haslo_przedmiotowe (nazwa, rodzaj, zrodlo)
                       VALUES (%s,'przedmiotowe',%s) ON CONFLICT (nazwa) DO NOTHING""",
                    (h, "metryka aktu ELI"),
                )
        con.commit()
        cur.execute("SELECT nazwa, id FROM wspolne.haslo_przedmiotowe")
        slownik = dict(cur.fetchall())
        for aid, (hasla, zrodlo) in mapa.items():
            for h in hasla:
                if h in obce:
                    pary.append((aid, slownik[h], zrodlo))

    wpisano = 0
    for i in range(0, len(pary), PARTIA):
        with con.transaction():
            for p in pary[i : i + PARTIA]:
                cur.execute(
                    """INSERT INTO akty.akt_haslo (akt_id, haslo_id, zrodlo)
                       VALUES (%s,%s,%s) ON CONFLICT DO NOTHING""",
                    p,
                )
                wpisano += cur.rowcount
        con.commit()
        print(f"  wpisano lacznie {wpisano}", file=sys.stderr)

    cur.execute(
        """INSERT INTO wspolne.dziennik_biegow
           (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)
           VALUES ('hasla-wydawcy',%s,%s,%s,%s,%s,%s,%s,'ok')""",
        (SKRYPT, start, datetime.now(timezone.utc), len(mapa), wpisano, bez_hasla,
         json.dumps({"hasel_w_slowniku": len(slownik),
                     "hasla_spoza_slownika_wydawcy": sorted(obce),
                     "aktow_bez_hasla_u_wydawcy": bez_hasla,
                     "zrodlo": str(REJESTR.relative_to(KORZEN))}, ensure_ascii=False)),
    )
    con.commit()
    print(f"powiazan akt-haslo: {wpisano}; aktow bez hasla u wydawcy: {bez_hasla}")


def tryb_policz(cur):
    cur.execute("SELECT count(*) FROM wspolne.haslo_przedmiotowe")
    print("hasel w slowniku:", cur.fetchone()[0])
    cur.execute(
        """SELECT count(DISTINCT akt_id), count(*) FROM akty.akt_haslo"""
    )
    aktow, par = cur.fetchone()
    print(f"aktow z haslami: {aktow}; powiazan: {par}")
    if aktow:
        print(f"srednio hasel na akt: {par / aktow:.2f}")


def main():
    tryb = sys.argv[1] if len(sys.argv) > 1 else "policz"
    con = psycopg.connect(DSN)
    cur = con.cursor()
    if tryb == "slownik":
        tryb_slownik(cur, con)
    elif tryb == "przypisz":
        tryb_przypisz(cur, con)
    elif tryb == "policz":
        tryb_policz(cur)
    else:
        raise SystemExit("tryby: slownik | przypisz | policz")
    con.close()


if __name__ == "__main__":
    main()

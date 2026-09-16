#!/usr/bin/env python3
"""Poziom LITER (poziom 'lit') z cięcia brzmienia PUNKTU.

Decyzja Operatora: podjednostki budujemy z własnego brzmienia bazy, nie z
segmentacji zewnętrznej (N6). Poziomy 'ust' i 'pkt' już istnieją (cięcie brzmień,
skrypty 13/15); poziom 'lit' jest pusty. Ten skrypt DOKŁADA litery podpięte pod
punkt przez `zrodlowy_id` i `sciezka`; brzmienie rodzica-punktu, jego id, nr, numer
i adres pozostają NIETKNIĘTE (twarda reguła: zero UPDATE/DELETE na istniejących).

Zakres cięcia — najostrożniejszy, wzór § 56 ZTP: litery wyliczenia wprowadzonego
w punkcie dwukropkiem:

    „2) wzory:  a) …,  b) …,  c) …"

Rodzica-punkt bierzemy TYLKO, gdy:
  * brzmienie bieżące (upper_inf(obowiazuje)), akt nie jest OCR (sposob_wydobycia 'ocr')
    ani Monitorem Polskim sprzed 2000 r.;
  * po zdjęciu własnego znacznika punktu („2)") zapowiedź (tekst do pierwszego
    „a)") kończy się dwukropkiem;
  * zapowiedź NIE zawiera zagnieżdżonego znacznika punktu („N)") — inaczej litery
    należą do innego punktu, nie tego (budujemy pierwszy pewny poziom);
  * znaczniki „x)" są ciągłe i rosnące a, b, c, … (litery łacińskie jednoliterowe,
    k≥2), bez dziur, restartów i liter dwuznakowych (te odrzucamy dla precyzji);
  * każdy fragment po znaczniku jest niepusty (ma litery);
  * sklejenie znaczników z fragmentami odtwarza dosłownie ogon oryginału.

    /danaco/programy/bin/python-lex baza/naprawy/20_litery_z_brzmien.py --na-sucho
    /danaco/programy/bin/python-lex baza/naprawy/20_litery_z_brzmien.py --wczytaj [--partia N] [--max-nr N]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import string
import sys
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
PEWNOSC = "ciecie-brzmienia"
DZIENNIK = KORZEN / "dzienniki"

# Znacznik litery: „x)" jedno- lub dwuliterowy na granicy słowa; przed literą nie
# stoi cyfra/litera/§ (nie łapiemy „art. 5a)" ani „ust. 1a)").
RE_LIT = re.compile(r"(?:(?<=\n)|(?<=\s)|(?<=^))(?<![0-9A-Za-z§])([a-z]{1,2})\)")
# Własny znacznik punktu na początku brzmienia rodzica.
RE_LEAD_PKT = re.compile(r"^\s*\d{1,3}[a-z]?\)\s*")
# Zagnieżdżony znacznik punktu w zapowiedzi (odrzuca).
RE_PKT = re.compile(r"(?:(?<=\n)|(?<=\s)|(?<=^))(?<![0-9A-Za-z§])(\d{1,3})\)")
RE_LITERY = re.compile(r"[A-Za-zĄąĆćĘęŁłŃńÓóŚśŹźŻż]")

# ciąg oczekiwanych liter jednoznakowych a, b, c, …
ALFABET = list(string.ascii_lowercase)


class Odrzut(Exception):
    def __init__(self, powod):
        self.powod = powod


def kandydaci(tekst: str):
    """(litera, start, koniec_znacznika) wszystkich „x)" wyglądających na znacznik."""
    out = []
    for m in RE_LIT.finditer(tekst):
        out.append((m.group(1), m.start(1), m.end()))
    return out


def potnij_litery(tekst: str):
    """Zwraca [(litera, fragment_ze_znacznikiem)] albo rzuca Odrzut(powod)."""
    m = RE_LEAD_PKT.match(tekst)
    tresc = tekst[m.end():] if m else tekst

    kand = kandydaci(tresc)
    if not kand:
        raise Odrzut("brak-znacznika-litery")
    pierwsze_a = next((k for k in kand if k[0] == "a"), None)
    if pierwsze_a is None:
        raise Odrzut("brak-litery-a")
    zapowiedz = tresc[:pierwsze_a[1]].rstrip()
    if not zapowiedz.endswith(":"):
        raise Odrzut("zapowiedz-bez-dwukropka")
    if RE_PKT.search(zapowiedz):
        raise Odrzut("zapowiedz-ma-punkt")

    # marsz po ciągłej numeracji a, b, c, …; litery dwuznakowe odrzucamy
    wybrane = [pierwsze_a]
    oczek = 1  # indeks następnej oczekiwanej litery: 'b'
    poz = kand.index(pierwsze_a) + 1
    while poz < len(kand):
        lit, s, e = kand[poz]
        if len(lit) != 1:
            raise Odrzut("litera-dwuznakowa")
        if oczek >= len(ALFABET):
            raise Odrzut("poza-alfabetem")
        if lit == ALFABET[oczek]:
            wybrane.append(kand[poz])
            oczek += 1
        elif lit < ALFABET[oczek]:
            raise Odrzut("numeracja-nierosnaca-lub-restart")
        else:
            raise Odrzut("numeracja-nieciagla")
        poz += 1
    if len(wybrane) < 2:
        raise Odrzut("mniej-niz-dwie-litery")

    fragmenty = []
    for i, (lit, s, e) in enumerate(wybrane):
        koniec = wybrane[i + 1][1] if i + 1 < len(wybrane) else len(tresc)
        frag = tresc[s:koniec].rstrip()
        tresc_po = tresc[e:koniec].strip()
        if not RE_LITERY.search(tresc_po):
            raise Odrzut("fragment-pusty")
        fragmenty.append((lit, frag))

    # kontrola sklejenia: łańcuch fragmentów = ogon treści od pierwszego znacznika
    sklej = tresc[wybrane[0][1]:].rstrip()
    zlozone = "".join(
        tresc[w[1]:(wybrane[i + 1][1] if i + 1 < len(wybrane) else len(tresc))]
        for i, w in enumerate(wybrane)).rstrip()
    if zlozone != sklej:
        raise Odrzut("sklejenie-niezgodne")
    return fragmenty


def pobierz(pol, max_nr=None):
    warunek_nr = "AND j.nr <= %(max_nr)s" if max_nr is not None else ""
    with pol.cursor(name="kursor_lit") as k:
        k.itersize = 2000
        k.execute(f"""
            SELECT j.id, j.akt_id, j.numer_kanon, j.sciezka::text, j.poziom,
                   j.uchylony, j.pozycja, j.oznaczenie,
                   a.eli, b.tekst, b.zrodlo,
                   lower(b.obowiazuje) AS od, upper(b.obowiazuje) AS do_
              FROM akty.jednostka j
              JOIN akty.akt a ON a.id = j.akt_id
              JOIN akty.brzmienie b ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
              LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id
             WHERE j.poziom = 'pkt'
               AND j.sciezka IS NOT NULL
               AND coalesce(t.sposob_wydobycia,'') <> 'ocr'
               AND NOT (left(a.eli,3) = 'MP/' AND a.rok < 2000)
               AND b.tekst ~ '(^|[[:space:]])a\\)'
               AND NOT EXISTS (SELECT 1 FROM akty.jednostka c
                                WHERE c.zrodlowy_id = j.id AND c.poziom = 'lit')
               {warunek_nr}
        """, {"max_nr": max_nr})
        kol = [c.name for c in k.description]
        for r in k:
            yield dict(zip(kol, r))


def analiza(pol, max_nr=None, zbieraj=False):
    licz = {"kandydatow": 0, "zakwalifikowanych": 0}
    odrzuty = {}
    liter = 0
    przyklady = []
    zebrane = []
    for row in pobierz(pol, max_nr):
        licz["kandydatow"] += 1
        try:
            frag = potnij_litery(row["tekst"])
        except Odrzut as o:
            odrzuty[o.powod] = odrzuty.get(o.powod, 0) + 1
            continue
        licz["zakwalifikowanych"] += 1
        liter += len(frag)
        if zbieraj:
            row["_frag"] = frag
            zebrane.append(row)
        wpis = {"id": row["id"], "eli": row["eli"], "numer_kanon": row["numer_kanon"],
                "litery": [f"{l}: {t[:70]}" for l, t in frag]}
        if len(przyklady) < 80:
            przyklady.append(wpis)
        elif random.random() < 80 / licz["zakwalifikowanych"]:
            przyklady[random.randrange(80)] = wpis
    return licz, odrzuty, liter, przyklady, zebrane


def na_sucho(pol):
    t0 = time.time()
    licz, odrzuty, liter, przyklady, _ = analiza(pol)
    metr = {
        "tryb": "na-sucho",
        "kandydatow_pkt_z_a)": licz["kandydatow"],
        "punktow_zakwalifikowanych": licz["zakwalifikowanych"],
        "liter_spodziewanych": liter,
        "odrzuty": dict(sorted(odrzuty.items(), key=lambda x: -x[1])),
        "przyklady": przyklady,
        "sekund": round(time.time() - t0, 1),
    }
    (DZIENNIK / "METRYKA-litery-sucho.json").write_text(
        json.dumps(metr, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in metr.items() if k != "przyklady"},
                     ensure_ascii=False, indent=1))
    print("PRZYKŁADY:", json.dumps(przyklady[:15], ensure_ascii=False, indent=1))
    return 0


def wczytaj(pol, partia, max_nr, limit_rodzicow=None):
    bieg = "lit-" + time.strftime("%Y%m%dT%H%M%S")
    log = (DZIENNIK / f"litery-wczytanie-{bieg}.log").open("w", encoding="utf-8")

    def wpisz(x):
        log.write(x + "\n"); log.flush(); print(x, flush=True)

    with pol.cursor() as k:
        k.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
        k.execute("""CREATE TABLE IF NOT EXISTS naprawy.podjednostki_wstawione (
                       id bigint, nr bigint, rodzaj text, bieg text,
                       wstawiono timestamptz default now())""")
    pol.commit()

    wpisz(f"bieg={bieg} max_nr={max_nr} start={time.strftime('%FT%T')}")
    _, _, _, _, zebrane = analiza(pol, max_nr, zbieraj=True)
    if limit_rodzicow is not None:
        zebrane = zebrane[:limit_rodzicow]
        wpisz(f"TEST: ograniczono do {len(zebrane)} rodziców")
    dzieci = []
    for row in zebrane:
        for lit, frag in row["_frag"]:
            dzieci.append((
                row["akt_id"], f"{row['numer_kanon']}_lit{lit}",
                f"lit {lit}", f"{row['sciezka']}.lit.{lit}",
                row["uchylony"], row["id"], ord(lit) - 96,
                row["eli"], row["od"], row["do_"], frag, row["zrodlo"]))
    wpisz(f"rodziców-punktów: {len(zebrane)}, liter do wstawienia: {len(dzieci)}")

    CTE = f"""
      WITH nowe AS (
        INSERT INTO akty.jednostka
          (akt_id,numer_kanon,oznaczenie,sciezka,uchylony,zrodlowy_id,poziom,pozycja,nr)
        SELECT akt_id,numer_kanon,oznaczenie,sciezka::ltree,uchylony,zrodlowy_id,
               'lit',pozycja,nextval('wspolne.danacolex_nr_seq')
          FROM wsad
        ON CONFLICT (akt_id,numer_kanon) DO NOTHING
        RETURNING id,nr,akt_id,numer_kanon
      ), adresy AS (
        SELECT n.id,n.nr,w.eli,w.od,w.do_,w.tekst,w.zrodlo,
               '/akty/'||w.eli||'/'||wspolne.adres_segment('lit',n.numer_kanon) AS podstawa
          FROM nowe n JOIN wsad w ON w.akt_id=n.akt_id AND w.numer_kanon=n.numer_kanon
      ), ii AS (
        INSERT INTO wspolne.indeks (nr,rodzaj,schemat,tabela,klucz,adres_trwaly)
        SELECT a.nr,'jednostka','akty','jednostka',a.id,
               CASE WHEN EXISTS (SELECT 1 FROM wspolne.indeks i WHERE i.adres_trwaly=a.podstawa)
                      OR count(*) OVER (PARTITION BY a.podstawa) > 1
                    THEN a.podstawa||'/j-'||a.id ELSE a.podstawa END
          FROM adresy a
        RETURNING nr
      ), ib AS (
        INSERT INTO akty.brzmienie (jednostka_id,obowiazuje,tekst,zrodlo,pewnosc)
        SELECT a.id, daterange(a.od,a.do_,'[)'), a.tekst, a.zrodlo, '{PEWNOSC}'
          FROM adresy a
        RETURNING jednostka_id
      )
      INSERT INTO naprawy.podjednostki_wstawione (id,nr,rodzaj,bieg)
      SELECT a.id,a.nr,'jednostka','{bieg}' FROM adresy a
    """
    razem = 0
    for i in range(0, len(dzieci), partia):
        blok = dzieci[i:i + partia]
        with pol.cursor() as k:
            k.execute("""CREATE TEMP TABLE wsad (
                           akt_id bigint, numer_kanon text, oznaczenie text,
                           sciezka text, uchylony boolean, zrodlowy_id bigint,
                           pozycja int, eli text, od date, do_ date,
                           tekst text, zrodlo text) ON COMMIT DROP""")
            with k.copy("COPY wsad FROM STDIN") as kopia:
                for w in blok:
                    kopia.write_row(w)
            k.execute("ANALYZE wsad")
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
            przed = k.fetchone()[0]
            k.execute(CTE)
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
            razem = k.fetchone()[0]
        pol.commit()
        wpisz(f"partia {i//partia + 1}: +{razem-przed}, łącznie {razem} ({time.strftime('%T')})")
    dane = {"bieg": bieg, "liter_wstawionych": razem, "rodzicow": len(zebrane)}
    (DZIENNIK / "METRYKA-litery.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    wpisz(json.dumps(dane, ensure_ascii=False))
    log.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--partia", type=int, default=3000)
    ap.add_argument("--max-nr", type=int, default=None)
    ap.add_argument("--limit-rodzicow", type=int, default=None)
    a = ap.parse_args()
    random.seed(20)
    pol = psycopg.connect(DSN)
    pol.execute("SET statement_timeout = 0")
    if a.wczytaj:
        return wczytaj(pol, a.partia, a.max_nr, a.limit_rodzicow)
    return na_sucho(pol)


if __name__ == "__main__":
    raise SystemExit(main())

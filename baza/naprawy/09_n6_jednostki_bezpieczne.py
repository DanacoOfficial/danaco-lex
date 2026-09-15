#!/usr/bin/env python3
"""N6 — wczytanie jednostek pełnej segmentacji tam, gdzie nie ma ryzyka cudzego tekstu.

Agent N6 oddał 543 932 jednostki z 90 557 aktów i zastrzegł, że produktu **nie wolno
wczytać w całości**: plik postaci `O` bywa zakresem stron z kilkoma pozycjami
Dziennika, więc w aktach z restartem numeracji część jednostek należy do sąsiedniej
pozycji. Warunkiem pełnego wczytania jest przycięcie tekstu do granicy pozycji.

Ten skrypt nie czeka na przycięcie, tylko bierze podzbiór, którego zastrzeżenie
nie dotyczy. Akt wchodzi, gdy spełnia **wszystkie** warunki:

* w bazie nie ma dziś **żadnej** jednostki tego aktu — niczego nie nadpisujemy
  i nie mieszamy numeracji dwóch źródeł;
* żadna jego jednostka nie niesie wady (`numeracja-nierosnaca`,
  `numeracja-nieciagla`, `indeks-gorny-splaszczony`) — brak restartu numeracji
  to dokładnie ten sygnał, którym N6 wykrywał cudzą pozycję w pliku;
* data aktu z wykazu pada w nagłówku tekstu (akt nie jest na liście
  `KONTROLA-dopasowanie-tekstu.jsonl`);
* akt jest w `akty.akt`;
* tekst nie pochodzi z OCR (`O-ocr`) — próbka pokazała, że w skanach Monitora
  Polskiego zgubiony nagłówek `§ 1` następnego aktu nie daje restartu numeracji,
  więc filtr wad go nie łapie;
* nie jest to Monitor Polski sprzed 2000 r. (skany z warstwą tekstu o jakości OCR);
* w żadnej jednostce nie zaczyna się nowy akt: nagłówek wersalikami
  („ZARZĄDZENIE”, „ROZPORZĄDZENIE”, „UCHWAŁA”…) albo znacznik „Poz. 123” w środku
  tekstu jednostki oznacza, że plik niesie sąsiednią pozycję Dziennika.

Pomiar przed zaostrzeniem: 18 082 akty, 91 716 jednostek; po zaostrzeniu — w metryce.

Brzmienie dostaje `pewnosc = 'n6-segmentacja-pelna'` — po tym znaczniku całą
dostawę da się znaleźć, sprawdzić i w razie potrzeby zdjąć jednym zapytaniem.
Oś czasu: od wejścia w życie (albo daty aktu) do uchylenia; `zrodlo = 'biezace'`,
gdy tekst aktu odpowiada stanowi bieżącemu, inaczej `historyczne`.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/09_n6_jednostki_bezpieczne.py [--na-sucho]
"""
from __future__ import annotations

import collections
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
N6 = KORZEN / "zrodla/02-przepisy/przepisy-v2/pelny"
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
ZNACZNIK = "n6-segmentacja-pelna"
RODZAJ = {"art": "art", "par": "par", "§": "par", "paragraf": "par"}
# Początek kolejnego aktu wewnątrz tekstu jednostki: nagłówek wersalikami od nowej
# linii albo znacznik pozycji Dziennika. Pierwsze 40 znaków pomijamy — tam bywa
# nagłówek własnego aktu przyklejony do pierwszej jednostki.
RE_NOWY_AKT = re.compile(
    r"\n\s*(?:USTAWA|ROZPORZĄDZENIE|ZARZĄDZENIE|UCHWAŁA|OBWIESZCZENIE|POSTANOWIENIE"
    r"|KOMUNIKAT|DECYZJA|DEKRET|OKÓLNIK|INSTRUKCJA)\b"
    r"|\n\s*Poz\.\s*\d+")


def sciezka_ltree(typ: str, kanon: str) -> str | None:
    czlon = re.sub(r"[^0-9A-Za-z_]", "_", kanon or "")
    if not czlon:
        return None
    return f"{RODZAJ.get(typ, 'art')}.{czlon}"


def oznaczenie(typ: str, numer: str) -> str:
    return f"§ {numer}" if RODZAJ.get(typ) == "par" else f"art. {numer}"


def bezpieczne_akty(z_jednostkami: set[str], w_rejestrze: set[str]) -> tuple[set[str], collections.Counter]:
    rozjazd = set()
    for linia in (N6 / "KONTROLA-dopasowanie-tekstu.jsonl").open(encoding="utf-8"):
        if linia.strip():
            rozjazd.add(json.loads(linia)["eli"])
    licz = collections.Counter()
    wynik = set()
    for linia in (N6 / "akty.jsonl").open(encoding="utf-8"):
        r = json.loads(linia)
        eli = r["eli"]
        if not r.get("jednostek"):
            continue
        if eli in z_jednostkami:
            licz["pominiete:juz-ma-jednostki"] += 1
        elif any(v for v in (r.get("wady") or {}).values()):
            licz["pominiete:wady-numeracji"] += 1
        elif eli in rozjazd:
            licz["pominiete:rozjazd-daty"] += 1
        elif eli not in w_rejestrze:
            licz["pominiete:spoza-rejestru"] += 1
        else:
            licz["bezpieczne"] += 1
            wynik.add(eli)
    return wynik, licz


def main() -> int:
    na_sucho = "--na-sucho" in sys.argv
    polacz = psycopg.connect(DSN)
    with polacz.cursor() as k:
        k.execute("SELECT DISTINCT a.eli FROM akty.akt a "
                  "JOIN akty.jednostka j ON j.akt_id = a.id")
        z_jednostkami = {r[0] for r in k}
        k.execute("""SELECT a.eli, a.id,
                            coalesce(a.wejscie_w_zycie, a.data_aktu),
                            a.data_uchylenia,
                            coalesce(t.odpowiada_stanowi_biezacemu, false)
                       FROM akty.akt a LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id""")
        akt = {e: (i, od, do, biez) for e, i, od, do, biez in k}
    akty, licz = bezpieczne_akty(z_jednostkami, set(akt))
    print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False), flush=True)

    grupy: dict[str, list[dict]] = collections.defaultdict(list)
    for plik in sorted(N6.glob("jednostki.000*.jsonl.zst")):
        proc = subprocess.Popen(["zstdcat", str(plik)], stdout=subprocess.PIPE)
        assert proc.stdout is not None
        for bajty in proc.stdout:
            r = json.loads(bajty)
            if r["eli"] in akty:
                grupy[r["eli"]].append(r)
        proc.wait()

    wiersze = []
    for eli, jednostki in grupy.items():
        if any(str(j.get("postac")) == "O-ocr" for j in jednostki):
            licz["pominiete:ocr"] += 1
            continue
        # Monitor Polski sprzed 2000 r. to skany z warstwą tekstu: postać `O`, ale
        # jakość OCR — w próbce ostatni paragraf aktu z 1930 r. wchłonął notkę prasową
        if eli.startswith("MP/") and int(eli.split("/")[1]) < 2000:
            licz["pominiete:monitor-polski-sprzed-2000"] += 1
            continue
        if any(RE_NOWY_AKT.search((j.get("tekst") or "")[40:]) for j in jednostki):
            licz["pominiete:w-tekscie-zaczyna-sie-inny-akt"] += 1
            continue
        akt_id, od, do, biez = akt[eli]
        if od is None:
            licz["pominiete:akt-bez-daty"] += 1
            continue
        widziane = set()
        for r in jednostki:
            kanon = str(r.get("numer_kanon") or "")
            if not kanon or kanon in widziane or not r.get("tekst"):
                licz["jednostka-pominieta:pusta-albo-powtorzona"] += 1
                continue
            widziane.add(kanon)
            typ = str(r.get("typ") or "art")
            wiersze.append((
                akt_id, eli, int(r.get("kolejnosc") or 0), kanon,
                oznaczenie(typ, str(r.get("numer") or kanon)),
                sciezka_ltree(typ, kanon), RODZAJ.get(typ, "art"),
                str(r.get("uchylony")).lower() == "true",
                r["tekst"], od, do, "biezace" if biez else "historyczne",
            ))
    licz["jednostek-do-wczytania"] = len(wiersze)
    licz["aktow-do-wczytania"] = len({w[1] for w in wiersze})
    print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False), flush=True)
    if na_sucho:
        return 0

    with polacz.cursor() as k:
        k.execute("""CREATE TEMP TABLE n6_wsad (
                       akt_id bigint, eli text, kolejnosc int, numer_kanon text,
                       oznaczenie text, sciezka text, poziom text, uchylony boolean,
                       tekst text, od date, do_ date, zrodlo text) ON COMMIT DROP""")
        with k.copy("COPY n6_wsad FROM STDIN") as kopia:
            for w in wiersze:
                kopia.write_row(w)
        k.execute("ANALYZE n6_wsad")
        # jednostka + numer DanacoLex w jednym poleceniu: klucz obcy jednostka.nr →
        # indeks.nr sprawdza się na końcu polecenia, więc oba wiersze muszą wejść razem
        k.execute("""
            WITH nowe AS (
              INSERT INTO akty.jednostka (akt_id, numer_kanon, oznaczenie, sciezka,
                                          uchylony, poziom, pozycja, nr)
              SELECT w.akt_id, w.numer_kanon, w.oznaczenie, w.sciezka::ltree,
                     w.uchylony, w.poziom,
                     row_number() OVER (PARTITION BY w.akt_id ORDER BY w.kolejnosc),
                     nextval('wspolne.danacolex_nr_seq')
                FROM n6_wsad w
               WHERE NOT EXISTS (SELECT 1 FROM akty.jednostka j WHERE j.akt_id = w.akt_id)
              ON CONFLICT DO NOTHING
              RETURNING id, nr, akt_id, numer_kanon, poziom
            ), adresy AS (
              SELECT n.*, '/akty/' || w.eli || '/' ||
                     CASE WHEN n.poziom = 'par' THEN 'par-' ELSE 'art-' END ||
                     n.numer_kanon AS podstawa
                FROM nowe n
                JOIN n6_wsad w ON w.akt_id = n.akt_id AND w.numer_kanon = n.numer_kanon
            )
            INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
            SELECT a.nr, 'jednostka', 'akty', 'jednostka', a.id,
                   CASE WHEN EXISTS (SELECT 1 FROM wspolne.indeks i
                                      WHERE i.adres_trwaly = a.podstawa)
                          OR count(*) OVER (PARTITION BY a.podstawa) > 1
                        THEN a.podstawa || '/j-' || a.id ELSE a.podstawa END
              FROM adresy a
        """)
        jednostek = k.rowcount
        k.execute(f"""
            INSERT INTO akty.brzmienie (jednostka_id, obowiazuje, tekst, zrodlo,
                                        pewnosc, akt_zmieniajacy)
            SELECT j.id, daterange(w.od, w.do_, '[)'), w.tekst, w.zrodlo,
                   '{ZNACZNIK}', '{{}}'
              FROM n6_wsad w
              JOIN akty.jednostka j ON j.akt_id = w.akt_id AND j.numer_kanon = w.numer_kanon
             WHERE NOT EXISTS (SELECT 1 FROM akty.brzmienie b WHERE b.jednostka_id = j.id)
               AND (w.do_ IS NULL OR w.do_ > w.od)
        """)
        brzmien = k.rowcount
        # Jednostka bez brzmienia: akt uchylony nie później niż wszedł w życie, więc
        # oś czasu byłaby pusta. Daty nie zgadujemy — pozycja idzie do kolejki.
        k.execute("""
            INSERT INTO wspolne.kolejka_reczna (etap, schemat, tabela, klucz, powod, dane)
            SELECT 'n6-jednostki', 'akty', 'jednostka', j.id,
                   'jednostka-bez-brzmienia:uchylenie-nie-pozniej-niz-wejscie-w-zycie',
                   jsonb_build_object('eli', w.eli, 'numer_kanon', j.numer_kanon,
                                      'od', w.od, 'do', w.do_)
              FROM n6_wsad w
              JOIN akty.jednostka j ON j.akt_id = w.akt_id AND j.numer_kanon = w.numer_kanon
             WHERE NOT EXISTS (SELECT 1 FROM akty.brzmienie b WHERE b.jednostka_id = j.id)
               AND NOT EXISTS (SELECT 1 FROM wspolne.kolejka_reczna q
                                WHERE q.etap = 'n6-jednostki' AND q.klucz = j.id)
        """)
        licz["jednostek-do-kolejki-bez-brzmienia"] = k.rowcount
    polacz.commit()
    with polacz.cursor() as k:
        k.execute("SELECT count(*) FROM akty.jednostka")
        razem_j = k.fetchone()[0]
        k.execute("SELECT count(*) FROM akty.brzmienie")
        razem_b = k.fetchone()[0]
    dane = {"liczniki": dict(sorted(licz.items())), "jednostek_wstawionych": jednostek,
            "brzmien_wstawionych": brzmien, "jednostek_w_bazie": razem_j,
            "brzmien_w_bazie": razem_b, "znacznik": ZNACZNIK}
    print(json.dumps(dane, ensure_ascii=False, indent=1), flush=True)
    (KORZEN / "dzienniki" / "METRYKA-n6-jednostki-bezpieczne.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

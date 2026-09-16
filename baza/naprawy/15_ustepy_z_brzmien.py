#!/usr/bin/env python3
"""Poziom USTĘPU z cięcia własnego brzmienia artykułu.

Hierarchia jednostek ma dziś artykuł, paragraf i punkt. Ustępu nie ma wcale,
choć w ustawach polskich to podstawowa jednostka redakcyjna po artykule:
„art. 6 ust. 2" jest adresem, którego baza nie umie wskazać, a prawnik pisze go
codziennie.

Metoda jest ta sama, co przy punktach (`13_podjednostki_z_brzmien.py`): cięcie
własnego, sprawdzonego brzmienia bazy. Skrypt DOKŁADA jednostki poziomu 'ust'
podpięte pod artykuł przez `zrodlowy_id` i `sciezka`; brzmienie rodzica, jego
id, nr i adres pozostają nietknięte.

Zakres cięcia — najostrożniejszy, wzorzec § 55 ZTP:

    „Art. 6. 1. … 2. … 3. …"

Artykuł bierzemy TYLKO, gdy:
  * brzmienie jest bieżące, akt nie jest OCR ani Monitorem Polskim sprzed 2000 r.;
  * po zdjęciu własnego znacznika („Art. 6.") treść zaczyna się **wprost** od
    „1." — ustęp pierwszy nigdy nie jest dopisywany domysłem;
  * znaczniki są ciągłe i rosnące 1,2,…,k (k ≥ 2), bez dziur i restartów;
  * każdy fragment ma litery;
  * sklejenie fragmentów odtwarza dosłownie ogon oryginału;
  * artykuł nie ma jeszcze wstawionych podjednostek — inaczej punkty wstawione
    biegiem punktów zawisłyby obok ustępów zamiast pod nimi.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/15_ustepy_z_brzmien.py --na-sucho
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/15_ustepy_z_brzmien.py --wczytaj [--partia N]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
PEWNOSC = "ciecie-brzmienia"
DZIENNIK = KORZEN / "dzienniki"

RE_LEAD_ART = re.compile(r"^\s*(?:Art\.?|art\.?)\s*[0-9][0-9A-Za-z^]*\.?\s*")
# Znacznik ustępu: „N." na początku treści albo na początku wiersza; przed cyfrą
# nie stoi cyfra ani litera, za kropką musi być odstęp.
RE_UST = re.compile(r"(?:(?<=\n)|(?<=^))[ \t]*(?<![0-9A-Za-z])(\d{1,3})([a-z]?)\.[ \t]")
RE_LITERY = re.compile(r"[A-Za-z]")


class Odrzut(Exception):
    def __init__(self, powod):
        self.powod = powod


def potnij_ustepy(tekst: str) -> list[tuple[int, str]]:
    """[(numer, fragment ze znacznikiem)] albo Odrzut(powod)."""
    m = RE_LEAD_ART.match(tekst)
    if not m:
        raise Odrzut("brak-znacznika-artykulu")
    tresc = tekst[m.end():]

    kand = [(int(x.group(1)), x.group(2), x.start(), x.end()) for x in RE_UST.finditer(tresc)]
    if not kand:
        raise Odrzut("brak-znacznika-ustepu")
    if kand[0][0] != 1 or kand[0][1] or tresc[: kand[0][2]].strip():
        # Treść przed „1." oznacza artykuł bez ustępów albo redakcję, której ten
        # wzorzec nie obejmuje. Domysłu tu nie ma.
        raise Odrzut("tresc-przed-ustepem-1")

    wybrane = [kand[0]]
    oczek = 2
    for num, litera, s, e in kand[1:]:
        if litera:
            # Ustęp oznaczony literą (2a) należy do numeracji nowelizacyjnej;
            # ten bieg jej nie obejmuje.
            raise Odrzut("ustep-z-litera")
        if num == oczek:
            wybrane.append((num, litera, s, e))
            oczek += 1
        elif num < oczek:
            raise Odrzut("numeracja-nierosnaca-lub-restart")
        else:
            raise Odrzut("numeracja-nieciagla")
    if len(wybrane) < 2:
        raise Odrzut("mniej-niz-dwa-ustepy")

    fragmenty = []
    for i, (num, _, s, e) in enumerate(wybrane):
        koniec = wybrane[i + 1][2] if i + 1 < len(wybrane) else len(tresc)
        frag = tresc[s:koniec].rstrip()
        if not RE_LITERY.search(tresc[e:koniec]):
            raise Odrzut("fragment-pusty")
        fragmenty.append((num, frag))

    sklej = tresc[wybrane[0][2]:].rstrip()
    zlozone = "".join(
        tresc[w[2]:(wybrane[i + 1][2] if i + 1 < len(wybrane) else len(tresc))]
        for i, w in enumerate(wybrane)
    ).rstrip()
    if zlozone != sklej:
        raise Odrzut("sklejenie-niezgodne")
    return fragmenty


def pobierz(pol):
    with pol.cursor() as k:
        k.execute("""
            SELECT j.id, j.akt_id, j.numer_kanon, j.sciezka::text, j.uchylony,
                   a.eli, b.tekst, b.zrodlo,
                   lower(b.obowiazuje) AS od, upper(b.obowiazuje) AS do_
              FROM akty.jednostka j
              JOIN akty.akt a ON a.id = j.akt_id
              JOIN akty.brzmienie b ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
              LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id
             WHERE j.poziom = 'art'
               AND j.sciezka IS NOT NULL
               AND coalesce(t.sposob_wydobycia,'') <> 'ocr'
               AND NOT (left(a.eli,3) = 'MP/' AND a.rok < 2000)
               AND NOT EXISTS (SELECT 1 FROM akty.jednostka d WHERE d.zrodlowy_id = j.id)
        """)
        kol = [c.name for c in k.description]
        for r in k:
            yield dict(zip(kol, r))


def analiza(pol):
    licz = {"kandydatow": 0, "zakwalifikowanych": 0}
    odrzuty: dict[str, int] = {}
    ustepow = 0
    przyklady: list[dict] = []
    zebrane = []
    for row in pobierz(pol):
        licz["kandydatow"] += 1
        try:
            frag = potnij_ustepy(row["tekst"])
        except Odrzut as o:
            odrzuty[o.powod] = odrzuty.get(o.powod, 0) + 1
            continue
        licz["zakwalifikowanych"] += 1
        ustepow += len(frag)
        row["_frag"] = frag
        zebrane.append(row)
        wpis = {"id": row["id"], "eli": row["eli"], "numer_kanon": row["numer_kanon"],
                "ustepy": [f"{n}: {t[:70]}" for n, t in frag]}
        if len(przyklady) < 60:
            przyklady.append(wpis)
        elif random.random() < 60 / licz["zakwalifikowanych"]:
            przyklady[random.randrange(60)] = wpis
    return licz, odrzuty, ustepow, przyklady, zebrane


def na_sucho(pol):
    t0 = time.time()
    licz, odrzuty, ustepow, przyklady, _ = analiza(pol)
    metr = {
        "tryb": "na-sucho",
        "artykulow_sprawdzonych": licz["kandydatow"],
        "artykulow_zakwalifikowanych": licz["zakwalifikowanych"],
        "ustepow_spodziewanych": ustepow,
        "odrzuty": dict(sorted(odrzuty.items(), key=lambda x: -x[1])),
        "przyklady": przyklady,
        "sekund": round(time.time() - t0, 1),
    }
    (DZIENNIK / "METRYKA-ustepy-sucho.json").write_text(
        json.dumps(metr, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in metr.items() if k != "przyklady"},
                     ensure_ascii=False, indent=1))
    print("PRZYKŁADY:", json.dumps(przyklady[:10], ensure_ascii=False, indent=1))
    return 0


def wczytaj(pol, partia):
    bieg = time.strftime("%Y%m%dT%H%M%S")
    log = (DZIENNIK / f"ustepy-wczytanie-{bieg}.log").open("w", encoding="utf-8")

    def wpisz(x):
        log.write(x + "\n"); log.flush(); print(x, flush=True)

    with pol.cursor() as k:
        k.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
        k.execute("""CREATE TABLE IF NOT EXISTS naprawy.podjednostki_wstawione (
                       id bigint, nr bigint, rodzaj text, bieg text,
                       wstawiono timestamptz default now())""")
    pol.commit()

    _, _, _, _, zebrane = analiza(pol)
    dzieci = []
    for row in zebrane:
        for num, frag in row["_frag"]:
            dzieci.append((
                row["akt_id"], f"{row['numer_kanon']}_ust{num}", f"ust. {num}",
                f"{row['sciezka']}.ust.{num}", row["uchylony"], row["id"], num,
                row["eli"], row["od"], row["do_"], frag, row["zrodlo"]))
    wpisz(f"artykułów: {len(zebrane)}, ustępów do wstawienia: {len(dzieci)}")

    CTE = f"""
      WITH nowe AS (
        INSERT INTO akty.jednostka
          (akt_id,numer_kanon,oznaczenie,sciezka,uchylony,zrodlowy_id,poziom,pozycja,nr)
        SELECT akt_id,numer_kanon,oznaczenie,sciezka::ltree,uchylony,zrodlowy_id,
               'ust',pozycja,nextval('wspolne.danacolex_nr_seq')
          FROM wsad
        ON CONFLICT (akt_id,numer_kanon) DO NOTHING
        RETURNING id,nr,akt_id,numer_kanon
      ), adresy AS (
        SELECT n.id,n.nr,w.eli,w.od,w.do_,w.tekst,w.zrodlo,
               '/akty/'||w.eli||'/'||wspolne.adres_segment('ust',n.numer_kanon) AS podstawa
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
                           tekst text, zrodlo text)
                         ON COMMIT DROP""")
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
        wpisz(f"partia {i//partia + 1}: +{razem-przed}, łącznie {razem}")

    dane = {"bieg": bieg, "ustepow_wstawionych": razem, "artykulow": len(zebrane)}
    (DZIENNIK / "METRYKA-ustepy.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    wpisz(json.dumps(dane, ensure_ascii=False))
    log.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--partia", type=int, default=3000)
    a = ap.parse_args()
    random.seed(15)
    pol = psycopg.connect(DSN)
    pol.execute("SET statement_timeout = 0")
    if a.wczytaj:
        return wczytaj(pol, a.partia)
    return na_sucho(pol)


if __name__ == "__main__":
    raise SystemExit(main())

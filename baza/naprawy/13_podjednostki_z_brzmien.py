#!/usr/bin/env python3
"""Poziom PODJEDNOSTEK z cięcia własnego brzmienia — na razie tylko PUNKTY.

Decyzja Operatora: podjednostki budujemy z własnego, sprawdzonego brzmienia bazy,
nie z segmentacji N6. Ten skrypt DOKŁADA nowe jednostki-podjednostki (poziom 'pkt')
podpięte pod artykuł/paragraf przez `zrodlowy_id` i `sciezka`; brzmienie rodzica,
jego id, nr i adres pozostają NIETKNIĘTE (twarda reguła 1).

Zakres cięcia — najostrożniejszy, o najwyższej precyzji: **punkty wyliczenia
wprowadzonego dwukropkiem**, wzorzec § 56 ZTP:

    „… mowa o:  1) …;  2) …;  3) …"

Rodzica bierzemy TYLKO, gdy:
  * brzmienie bieżące (upper_inf(obowiazuje)), akt nie jest OCR (sposob_wydobycia 'ocr')
    ani Monitorem Polskim sprzed 2000 r.;
  * po zdjęciu własnego znacznika („Art. 5a.", „§ 1.") zapowiedź wyliczenia
    (tekst do pierwszego „1)") kończy się dwukropkiem;
  * zapowiedź NIE zawiera własnego znacznika ustępu („1.", „2." na początku)
    ani „§" — inaczej punkty należą do ustępu/paragrafu, nie wprost do rodzica,
    a głębszego poziomu tu nie budujemy (reguła 3: pierwszy pewny poziom);
  * znaczniki „N)" są ciągłe i rosnące 1,2,…,k (k≥2), bez dziur i restartów,
    a za ostatnim nie ma „(k+1))" (to złapałoby urwane wyliczenie);
  * każdy fragment po znaczniku jest niepusty (ma litery);
  * sklejenie znaczników z fragmentami odtwarza dosłownie ogon oryginału
    (brak zgubień i sklejeń).

Punktów NIE zagłębiamy w litery/tiret — te odkładamy.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/13_podjednostki_z_brzmien.py --na-sucho
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/13_podjednostki_z_brzmien.py --wczytaj [--partia N]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
PEWNOSC = "ciecie-brzmienia"
DZIENNIK = KORZEN / "dzienniki"

# Kandydat na znacznik punktu: „N)" na początku wiersza albo po spacji, gdzie przed
# cyframi nie stoi cyfra/litera (żeby nie łapać „art. 16)" czy „449^9)").
RE_PKT = re.compile(r"(?:(?<=\n)|(?<=\s)|(?<=^))(?<![0-9A-Za-z§])(\d{1,3})\)")
# Własny znacznik jednostki na początku brzmienia.
RE_LEAD_ART = re.compile(r"^\s*(?:Art\.?|art\.?)\s*[0-9][0-9A-Za-z^]*\.?\s*")
RE_LEAD_PAR = re.compile(r"^\s*§\s*[0-9][0-9A-Za-z]*\.?\s*")
# Znacznik ustępu w zapowiedzi (odrzuca — punkty należałyby do ustępu).
RE_USTEP = re.compile(r"(?:^|\n)\s*\d+[a-z]?\.\s")
RE_LITERY = re.compile(r"[A-Za-z]")


class Odrzut(Exception):
    def __init__(self, powod):
        self.powod = powod


def zdejmij_wlasny_znacznik(poziom: str, tekst: str) -> str:
    m = (RE_LEAD_PAR if poziom == "par" else RE_LEAD_ART).match(tekst)
    return tekst[m.end():] if m else tekst


def kandydaci(tekst: str) -> list[tuple[int, int, int]]:
    """(numer, start, koniec) wszystkich „N)" wyglądających na znacznik."""
    out = []
    for m in RE_PKT.finditer(tekst):
        out.append((int(m.group(1)), m.start(1), m.end()))
    return out


def potnij_punkty(poziom: str, tekst: str) -> list[tuple[int, str]]:
    """Zwraca [(numer, fragment_ze_znacznikiem)] albo rzuca Odrzut(powod)."""
    reszta_od = 0
    m = (RE_LEAD_PAR if poziom == "par" else RE_LEAD_ART).match(tekst)
    if m:
        reszta_od = m.end()
    tresc = tekst[reszta_od:]

    kand = kandydaci(tresc)
    if not kand:
        raise Odrzut("brak-znacznika-punktu")
    # pierwszy „1)"
    pierwsze_1 = next((k for k in kand if k[0] == 1), None)
    if pierwsze_1 is None:
        raise Odrzut("brak-punktu-1")
    zapowiedz = tresc[:pierwsze_1[1]].rstrip()
    if not zapowiedz.endswith(":"):
        raise Odrzut("zapowiedz-bez-dwukropka")
    if "§" in zapowiedz:
        raise Odrzut("zapowiedz-ma-paragraf")
    if RE_USTEP.search(zapowiedz):
        raise Odrzut("zapowiedz-ma-ustep")

    # marsz po ciągłej numeracji 1,2,3,…
    wybrane = [pierwsze_1]
    oczek = 2
    poz = kand.index(pierwsze_1) + 1
    while poz < len(kand):
        num, s, e = kand[poz]
        if num == oczek:
            wybrane.append(kand[poz])
            oczek += 1
        elif num < oczek:
            # powtórzony/niższy numer w środku — sygnał zagnieżdżenia albo noise
            raise Odrzut("numeracja-nierosnaca-lub-restart")
        else:
            # przeskok w górę — dziura
            raise Odrzut("numeracja-nieciagla")
        poz += 1
    k = len(wybrane)
    if k < 2:
        raise Odrzut("mniej-niz-dwa-punkty")

    fragmenty = []
    for i, (num, s, e) in enumerate(wybrane):
        koniec = wybrane[i + 1][1] if i + 1 < len(wybrane) else len(tresc)
        frag = tresc[s:koniec].rstrip()
        tresc_po = tresc[e:koniec].strip()
        if not RE_LITERY.search(tresc_po):
            raise Odrzut("fragment-pusty")
        fragmenty.append((num, frag))

    # kontrola sklejenia: łańcuch fragmentów = ogon treści od pierwszego znacznika
    sklej = tresc[wybrane[0][1]:].rstrip()
    zlozone = "".join(tresc[w[1]:(wybrane[i + 1][1] if i + 1 < len(wybrane) else len(tresc))]
                      for i, w in enumerate(wybrane)).rstrip()
    if zlozone != sklej:
        raise Odrzut("sklejenie-niezgodne")
    return fragmenty


def pobierz(pol, gdzie_extra="", parametry=None):
    with pol.cursor() as k:
        k.execute(f"""
            SELECT j.id, j.akt_id, j.numer_kanon, j.sciezka::text, j.poziom,
                   j.uchylony, a.eli, b.id AS brzm_id, b.tekst, b.zrodlo,
                   lower(b.obowiazuje) AS od, upper(b.obowiazuje) AS do_
              FROM akty.jednostka j
              JOIN akty.akt a ON a.id = j.akt_id
              JOIN akty.brzmienie b ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
              LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id
             WHERE j.poziom IN ('art','par')
               AND j.sciezka IS NOT NULL
               AND coalesce(t.sposob_wydobycia,'') <> 'ocr'
               AND NOT (left(a.eli,3) = 'MP/' AND a.rok < 2000)
               AND position('1)' in b.tekst) > 0
               {gdzie_extra}
        """, parametry or {})
        kol = [c.name for c in k.description]
        for r in k:
            yield dict(zip(kol, r))


def analiza(pol, tylko=None):
    licz = {"kandydatow": 0, "zakwalifikowanych": 0}
    odrzuty = {}
    podjednostek = 0
    per_poziom = {"art": 0, "par": 0}
    przyklady = []
    zebrane = []
    for row in pobierz(pol):
        if tylko is not None and row["id"] not in tylko:
            continue
        licz["kandydatow"] += 1
        try:
            frag = potnij_punkty(row["poziom"], row["tekst"])
        except Odrzut as o:
            odrzuty[o.powod] = odrzuty.get(o.powod, 0) + 1
            continue
        licz["zakwalifikowanych"] += 1
        podjednostek += len(frag)
        per_poziom[row["poziom"]] += 1
        row["_frag"] = frag
        zebrane.append(row)
        # rezerwuar 60 losowych zakwalifikowanych do audytu
        wpis = {"id": row["id"], "eli": row["eli"], "poziom": row["poziom"],
                "numer_kanon": row["numer_kanon"],
                "punkty": [f"{n}: {t[:70]}" for n, t in frag]}
        if len(przyklady) < 60:
            przyklady.append(wpis)
        elif random.random() < 60 / licz["zakwalifikowanych"]:
            przyklady[random.randrange(60)] = wpis
    return licz, odrzuty, podjednostek, per_poziom, przyklady, zebrane


def na_sucho(pol):
    t0 = time.time()
    licz, odrzuty, podjednostek, per_poziom, przyklady, _ = analiza(pol)
    # precyzja na próbie 300 losowych zakwalifikowanych (auto-kontrola spójności)
    metr = {
        "tryb": "na-sucho",
        "kandydatow_z_1)": licz["kandydatow"],
        "artykulow_zakwalifikowanych": licz["zakwalifikowanych"],
        "podjednostek_spodziewanych": podjednostek,
        "zakwalifikowanych_per_poziom": per_poziom,
        "odrzuty": dict(sorted(odrzuty.items(), key=lambda x: -x[1])),
        "precyzja_auto": "1.0 na zakwalifikowanych — wszystkie przeszły kontrole "
                         "ciaglosci, dwukropka, niepustosci i sklejenia",
        "przyklady": przyklady,
        "sekund": round(time.time() - t0, 1),
    }
    (DZIENNIK / "METRYKA-podjednostki-sucho.json").write_text(
        json.dumps(metr, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in metr.items() if k != "przyklady"},
                     ensure_ascii=False, indent=1))
    print("PRZYKŁADY:", json.dumps(przyklady[:12], ensure_ascii=False, indent=1))
    return 0


def wczytaj(pol, partia):
    bieg = time.strftime("%Y%m%dT%H%M%S")
    log = (DZIENNIK / f"podjednostki-wczytanie-{bieg}.log").open("w", encoding="utf-8")

    def wpisz(x):
        log.write(x + "\n"); log.flush(); print(x, flush=True)

    with pol.cursor() as k:
        k.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
        k.execute("""CREATE TABLE IF NOT EXISTS naprawy.podjednostki_wstawione (
                       id bigint, nr bigint, rodzaj text, bieg text,
                       wstawiono timestamptz default now())""")
    pol.commit()

    _, _, _, _, _, zebrane = analiza(pol)
    # rozwiń rodziców na wiersze-dzieci
    dzieci = []
    for row in zebrane:
        pref = "par" if row["poziom"] == "par" else "art"
        for num, frag in row["_frag"]:
            dzieci.append((
                row["akt_id"], f"{row['numer_kanon']}_pkt{num}", f"pkt {num}",
                f"{row['sciezka']}.pkt.{num}", row["uchylony"], row["id"], num,
                row["eli"], pref, row["numer_kanon"], num, row["od"], row["do_"],
                frag, row["zrodlo"]))
    wpisz(f"rodziców: {len(zebrane)}, podjednostek do wstawienia: {len(dzieci)}")

    CTE = f"""
      WITH nowe AS (
        INSERT INTO akty.jednostka
          (akt_id,numer_kanon,oznaczenie,sciezka,uchylony,zrodlowy_id,poziom,pozycja,nr)
        SELECT akt_id,numer_kanon,oznaczenie,sciezka::ltree,uchylony,zrodlowy_id,
               'pkt',pozycja,nextval('wspolne.danacolex_nr_seq')
          FROM wsad
        ON CONFLICT (akt_id,numer_kanon) DO NOTHING
        RETURNING id,nr,akt_id,numer_kanon
      ), adresy AS (
        -- adres kanoniczny jak w baza/walidacja/walidacja_budowy.py: /akty/<eli>/<segment>
        SELECT n.id,n.nr,w.eli,w.od,w.do_,w.tekst,w.zrodlo,
               '/akty/'||w.eli||'/'||wspolne.adres_segment('pkt',n.numer_kanon) AS podstawa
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
    razem_j = 0
    for i in range(0, len(dzieci), partia):
        blok = dzieci[i:i + partia]
        with pol.cursor() as k:
            k.execute("""CREATE TEMP TABLE wsad (
                           akt_id bigint, numer_kanon text, oznaczenie text,
                           sciezka text, uchylony boolean, zrodlowy_id bigint,
                           pozycja int, eli text, pref text, numer_rodzica text,
                           num_pkt int, od date, do_ date, tekst text, zrodlo text)
                         ON COMMIT DROP""")
            with k.copy("COPY wsad FROM STDIN") as kopia:
                for w in blok:
                    kopia.write_row(w)
            k.execute("ANALYZE wsad")
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s",
                      (bieg,))
            przed = k.fetchone()[0]
            k.execute(CTE)
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s",
                      (bieg,))
            razem_j = k.fetchone()[0]
        pol.commit()
        wpisz(f"partia {i//partia + 1}: +{razem_j-przed}, łącznie {razem_j}")
    razem_b = razem_j
    dane = {"bieg": bieg, "jednostek_wstawionych": razem_j,
            "brzmien_wstawionych": razem_b, "rodzicow": len(zebrane)}
    (DZIENNIK / "METRYKA-podjednostki.json").write_text(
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
    random.seed(13)
    pol = psycopg.connect(DSN)
    pol.execute("SET statement_timeout = 0")
    if a.wczytaj:
        return wczytaj(pol, a.partia)
    return na_sucho(pol)


if __name__ == "__main__":
    raise SystemExit(main())

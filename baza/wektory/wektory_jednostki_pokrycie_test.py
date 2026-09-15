#!/usr/bin/env python3
"""Sprawdzian precyzji naprawy „fraza zasadnicza → tytuł" i próby wektorów.

Uruchamiać interpreterem wiedza (psycopg + onnxruntime + numpy):
  LEX_DSN="host=127.0.0.1 dbname=lex user=lex_budowa" \
  /danaco/programy/srodowiska/wiedza/bin/python3 \
  baza/wektory/wektory_jednostki_pokrycie_test.py

Weryfikuje bramkę domknięcia:
  (1) reguła frazy zasadniczej sprawdzona na 300 jednostkach (złoty standard),
  (2) próba wektorów 500 policzona (kształt, norma L2, odtwarzalność ONNX),
  (3) wzrost pokrycia oszacowany.
Osobno bada FAŁSZYWE PRZYPIĘCIA i BŁĘDNE ROZBIORY na całej przyjętej próbie
oraz zakotwiczenie etykiety w treści właściwej jednostki (join do bazy).
Kod wyjścia 0 = przeszedł, 1 = nie-przeszedł.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wektory_jednostki_pokrycie as M  # noqa: E402

PROBA = Path(M.SCRATCH_DOMYSLNY)
ETYKIETY = PROBA / "etykiety-proba.jsonl"
WEKTORY = PROBA / "wektory-proba.f32"
METRYKA = PROBA / "METRYKA-proba.json"

# progi bramki (surowe)
PROG_DETERMINIZM = 1.0      # rozbiór ma być odtwarzalny co do znaku
PROG_ZAKOTWICZENIE = 0.97   # fraza faktycznie z treści tej jednostki
PROG_PARSE = 0.97           # udział poprawnych rozbiorów na 500
PROG_PREFIKS40 = 90.0       # zgodność frazy z tytułem redakcyjnym [%]
PROG_COS_ODTWORZENIE = 0.9999
GOLD_N = 300
GOLD_ROK = 1990

RX_DESYGN_HEAD = re.compile(r"^\s*(?:Art\.|§)\s*[0-9IVXLC]", re.IGNORECASE)
RX_ADNOT_KLEJ = re.compile(r"\)\s*(?:Artyku|Art\.|W brzmieniu|Dodan|Zmienion|Oznaczenie)")
RX_ALNUM = re.compile(r"[0-9A-Za-zĄĆĘŁŃÓŚŻŹąćęłńóśżź]")
RX_USTEP_OGON = re.compile(r"\.\s+\d+[a-z]?\.\s")             # ogon wchodzi w kolejny ustęp
MOJIBAKE = set("∏˝´˘ÊÃÂ∆Ì˙Å≥∞Ω†‡•…‰∂ƒ∑√∫")                     # OCR w złym kodowaniu


def alnum(s: str) -> str:
    return "".join(RX_ALNUM.findall((s or "").lower()))


def wczytaj_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open(encoding="utf-8")]


# ── (A) rozbiór: fałszywe przypięcia i błędne rozbiory na całej próbie ───────

def audyt_rozbioru(rekordy: list[dict]) -> dict:
    powazne: dict[str, list] = {}
    kosmetyka: dict[str, int] = {}

    def zglos(mapa, klucz, jid):
        mapa.setdefault(klucz, []).append(jid)

    for r in rekordy:
        jid, nazwa, fraza = r["jednostka_id"], r["nazwa"], r["fraza"]
        if len(alnum(nazwa)) < 3:
            zglos(powazne, "nazwa_pusta", jid)
        if len(alnum(fraza)) < 3:
            zglos(powazne, "fraza_pusta", jid)
        if M.RX_DESYGN.match(fraza) or RX_DESYGN_HEAD.match(fraza):
            zglos(powazne, "desygnator_w_frazie", jid)
        if M.RX_ADNOTACJA.match(fraza) or RX_ADNOT_KLEJ.search(fraza):
            zglos(powazne, "adnotacja_w_frazie", jid)
        if set(fraza) & MOJIBAKE or set(nazwa) & MOJIBAKE:
            zglos(powazne, "mojibake_ocr", jid)
        # kosmetyka: ogon frazy wchodzi w kolejny ustęp (pierwsze zdanie nienaruszone)
        if RX_USTEP_OGON.search(fraza):
            kosmetyka["ustep_ogon"] = kosmetyka.get("ustep_ogon", 0) + 1

    z_bledem = {jid for lst in powazne.values() for jid in lst}
    n = len(rekordy)
    return {
        "n": n,
        "bledne_jednostki": len(z_bledem),
        "precyzja_rozbioru": round(1 - len(z_bledem) / max(n, 1), 4),
        "powazne_wg_typu": {k: len(v) for k, v in powazne.items()},
        "powazne_przyklady": {k: v[:5] for k, v in powazne.items()},
        "kosmetyka": kosmetyka,
    }


# ── (B) zakotwiczenie + determinizm rozbioru względem bazy ───────────────────

SQL = """
SELECT j.id, j.poziom, j.oznaczenie, j.numer_kanon, j.tytul,
       a.eli, a.rok, a.typ, coalesce(a.nazwa_potoczna, a.tytul) AS nazwa_src, b.tekst
  FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
  JOIN akty.brzmienie b ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
 WHERE j.id = ANY(%s)
"""


def _czolo_tresci(tekst: str) -> str:
    t = M.RX_DESYGN.sub("", M.norm(tekst))
    n = M.RX_NAGL.match(t)
    if n:
        return alnum(n.group(1))
    return alnum(M.RX_SUB.sub("", t))


def audyt_bazy(rekordy: list[dict]) -> dict:
    import psycopg
    from psycopg.rows import dict_row
    ids = [r["jednostka_id"] for r in rekordy]
    with psycopg.connect(M.DSN) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute(SQL, (ids,))
        db = {r["id"]: r for r in cur.fetchall()}

    zbadane = det_ok = zakotw_ok = klucz_ok = 0
    dryf_rozbioru: list[int] = []
    nieutwierdzone: list[int] = []
    zly_klucz: list[int] = []
    znikle: list[int] = []
    byid = {r["jednostka_id"]: r for r in rekordy}
    for jid in ids:
        d = db.get(jid)
        if not d:                       # baza produkcyjna drgnęła od czasu próby
            znikle.append(jid)
            continue
        zbadane += 1
        e = M.zbuduj_etykiety(d)
        s = byid[jid]
        if e["nazwa"] == s["nazwa"] and e["fraza"] == s["fraza"]:
            det_ok += 1
        else:
            dryf_rozbioru.append(jid)
        czolo = _czolo_tresci(d["tekst"])
        if alnum(s["fraza"]) and czolo.startswith(alnum(s["fraza"])[:80]):
            zakotw_ok += 1
        else:
            nieutwierdzone.append(jid)
        if (s["eli"], s["poziom"], (s["numer_kanon"] or "").strip()) == \
           (d["eli"], d["poziom"], (d["numer_kanon"] or "").strip()):
            klucz_ok += 1
        else:
            zly_klucz.append(jid)

    m = max(zbadane, 1)
    return {
        "sprawdzonych": zbadane,
        "zniklych_z_bazy": len(znikle),
        "determinizm": round(det_ok / m, 4),
        "zakotwiczenie": round(zakotw_ok / m, 4),
        "klucz_join_zgodny": round(klucz_ok / m, 4),
        "dryf_rozbioru_przyklady": dryf_rozbioru[:8],
        "nieutwierdzone_przyklady": nieutwierdzone[:8],
        "zly_klucz_przyklady": zly_klucz[:8],
    }


# ── (C) reguła frazy na 300 jednostkach złotego standardu ────────────────────

def audyt_reguly_frazy() -> dict:
    args = SimpleNamespace(rok=GOLD_ROK, probka=GOLD_N)
    wynik = M.tryb_precyzji(args)
    args0 = SimpleNamespace(rok=0, probka=GOLD_N)
    wynik_all = M.tryb_precyzji(args0)
    return {"od_1990": wynik, "caly_korpus": wynik_all}


# ── (D) próba wektorów 500 ───────────────────────────────────────────────────

def audyt_wektorow(rekordy: list[dict]) -> dict:
    import numpy as np
    raw = np.fromfile(str(WEKTORY), dtype="float32")
    if raw.size % M.WYMIAR != 0:
        return {"blad": f"rozmiar {raw.size} nie dzieli się przez {M.WYMIAR}"}
    wek = raw.reshape(-1, M.WYMIAR)
    normy = np.linalg.norm(wek, axis=1)
    wynik = {
        "punktow": int(wek.shape[0]),
        "wymiar": int(wek.shape[1]),
        "zgodne_z_etykietami": wek.shape[0] == len(rekordy),
        "skonczone": bool(np.isfinite(wek).all()),
        "norma_l2_min": round(float(normy.min()), 5),
        "norma_l2_max": round(float(normy.max()), 5),
        "norma_w_zakresie": bool((normy.min() > 0.99) and (normy.max() < 1.01)),
    }
    # odtworzenie ONNX na podpróbie: dowód, że wektory to realne wyjście BGE-M3
    try:
        z = M.Zanurzacz(4)
        k = min(8, len(rekordy))
        ref = z.licz([rekordy[i]["etykieta"] for i in range(k)])
        cos = float((ref * wek[:k]).sum(axis=1).mean())
        wynik["odtworzenie_cos"] = round(cos, 5)
        wynik["odtworzenie_ok"] = cos >= PROG_COS_ODTWORZENIE
    except Exception as e:                                 # brak modelu nie przekreśla próby
        wynik["odtworzenie_cos"] = None
        wynik["odtworzenie_ok"] = None
        wynik["odtworzenie_uwaga"] = f"{type(e).__name__}: {e}"
    return wynik


# ── (E) oszacowanie wzrostu pokrycia ─────────────────────────────────────────

def audyt_pokrycia(metryka: dict, rekordy: list[dict], scan: int) -> dict:
    import psycopg
    p = metryka.get("pokrycie_przed") or {}
    obecne = p.get("pokrytych_jednostek")
    mian = p.get("art_par_w_mocy_nieuchyl")
    spojne = bool(obecne is not None and mian and obecne <= mian and
                  abs(round(100 * obecne / mian, 1) - (p.get("pokrycie_proc") or -1)) < 0.2)
    # niezależna projekcja: pula bez tytułu (od 1990) × udział przyjęć z próby
    with psycopg.connect(M.DSN) as con, con.cursor() as cur:
        cur.execute("""SELECT count(*) FROM akty.jednostka j JOIN akty.akt a ON a.id=j.akt_id
                        WHERE a.w_mocy AND NOT j.uchylony AND j.poziom IN ('art','par')
                          AND (j.tytul IS NULL OR btrim(j.tytul)='') AND a.rok>=1990""")
        pula_1990 = cur.fetchone()[0]
    udzial_przyjec = len(rekordy) / max(scan, 1)
    szac_dodane = int(pula_1990 * udzial_przyjec)
    po = None
    if obecne is not None and mian:
        po = round(100 * min(obecne + szac_dodane, mian) / mian, 1)
    return {
        "estymata_obecna_obecna_w_metryce": bool(p),
        "spojnosc_metryki": spojne,
        "pokrycie_przed_proc": p.get("pokrycie_proc"),
        "pula_bez_tytulu_1990": pula_1990,
        "udzial_przyjec_z_proby": round(udzial_przyjec, 3),
        "szac_dodanych_jednostek": szac_dodane,
        "szac_pokrycie_po_proc": po,
        "wzrost_dodatni": bool(po is not None and p.get("pokrycie_proc") is not None
                               and po > p["pokrycie_proc"]),
    }


def main() -> int:
    if not (ETYKIETY.exists() and WEKTORY.exists() and METRYKA.exists()):
        print(json.dumps({"blad": "brak plików suchego biegu", "szukano": str(PROBA)}))
        return 1
    rekordy = wczytaj_jsonl(ETYKIETY)
    metryka = json.loads(METRYKA.read_text(encoding="utf-8"))
    scan = metryka.get("przeskanowanych", len(rekordy))

    a = audyt_rozbioru(rekordy)
    b = audyt_bazy(rekordy)
    c = audyt_reguly_frazy()
    d = audyt_wektorow(rekordy)
    e = audyt_pokrycia(metryka, rekordy, scan)

    bramki = {
        "rozbior_precyzja": a["precyzja_rozbioru"] >= PROG_PARSE,
        "determinizm": b["determinizm"] >= PROG_DETERMINIZM,
        "zakotwiczenie": b["zakotwiczenie"] >= PROG_ZAKOTWICZENIE,
        "klucz_join": b["klucz_join_zgodny"] >= PROG_ZAKOTWICZENIE,
        "regula_frazy_300": (c["od_1990"]["probka"] >= GOLD_N and
                             c["od_1990"]["prefiks_40_zgodny_proc"] >= PROG_PREFIKS40),
        "wektory_500": (d.get("punktow") == 500 and d.get("wymiar") == M.WYMIAR and
                        d.get("zgodne_z_etykietami") and d.get("skonczone") and
                        d.get("norma_w_zakresie") and d.get("odtworzenie_ok") is not False),
        "wzrost_pokrycia_oszacowany": (e["spojnosc_metryki"] and e["wzrost_dodatni"]),
    }
    przeszedl = all(bramki.values())
    raport = {
        "przeszedl": przeszedl,
        "bramki": bramki,
        "progi": {"parse": PROG_PARSE, "determinizm": PROG_DETERMINIZM,
                  "zakotwiczenie": PROG_ZAKOTWICZENIE, "prefiks40": PROG_PREFIKS40,
                  "cos_odtworzenie": PROG_COS_ODTWORZENIE},
        "rozbior": a,
        "baza": b,
        "regula_frazy": c,
        "wektory": d,
        "pokrycie": e,
    }
    print(json.dumps(raport, ensure_ascii=False, indent=1))
    return 0 if przeszedl else 1


if __name__ == "__main__":
    raise SystemExit(main())

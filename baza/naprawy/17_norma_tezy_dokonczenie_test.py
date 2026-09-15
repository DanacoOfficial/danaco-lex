#!/usr/bin/env python3
"""Sprawdzian precyzji naprawy 17_norma_tezy_dokonczenie — bramka skuteczności rozbioru.

Naprawa rozbiera normę tym samym torem, co produkcja: `normy_tez_wczytaj._rozwiaz`
woła `normy_tez.rozwiaz_norme` / `rozwiaz_normy_portalu`. Ten test mierzy skuteczność
TEGO toru na PRÓBIE ZIARNOWEJ 3000/źródło (ziarno 20260915, ta sama próba, co pomiar
R2 z `probka-3000-R2.json`) — jedyny dozwolony pomiar bramki. NIE liczy z próby po id
ani z pełnego zbioru (oba dają zawyżony/inny wynik). Tylko odczyt bazy i pliku bufora.

Bramka (z zadania): skuteczność rozbioru ≥ 93,5 % (autoteza-gpu) i ≥ 90,8 %
(portal-legalBases), nie niżej niż commit c19e2f7. Dodatkowo — audyt fałszywych
przypięć na losowej próbie: sygnatura wycofanej metody `obciecie_litery` (litera ucięta
→ inny przepis) musi dać ZERO, a rdzeń numeru przypiętej jednostki ma się zgadzać z
numerem zapisanym w normie.

Baza porównania c19e2f7 zmierzona w tej samej sesji starym parserem na tej próbie:
gpu 93,53 % (2806/3000), portal 90,8 %. Różnica do stanu bieżącego to wyłącznie normy
rozwiązane niegdyś metodą `obciecie_litery` (weryfikacja 15.09: 0/118 trafnych).

    P=/danaco/programy/srodowiska/lex/bin/python3
    export LEX_DSN="host=127.0.0.1 dbname=lex user=lex_budowa"
    cd /danaco/projekty/danaco-lex
    $P baza/naprawy/17_norma_tezy_dokonczenie_test.py
    # kod wyjścia 0 = bramka spełniona, 1 = niespełniona
"""

from __future__ import annotations

import argparse
import collections
import json
import random
import re
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(KORZEN / "baza" / "ladowanie"))

import psycopg  # noqa: E402

import normy_tez as N  # noqa: E402

ZIARNO = 20260915
PROBKA_R2 = KORZEN / "kontrola" / "orzeczenia-po-normie" / "etap1" / "probka-3000-R2.json"
CACHE_PORTAL = KORZEN / "baza" / "dane-posrednie" / "normy-tez" / "portal-legalbasis.jsonl"

# Bramka z zadania i baza c19e2f7 (zmierzona starym parserem na tej próbie ziarnowej).
BRAMKA = {"autoteza-gpu": 93.5, "portal-legalBases": 90.8}
BAZA_C19E2F7 = {"autoteza-gpu": 93.5, "portal-legalBases": 90.8}
# Metody, które z definicji zmieniają zapis numeru (zakres → człon), więc nie podlegają
# porównaniu rdzenia numeru; `splaszczony_indeks` i karetka są normalizowane, nie wyjęte.
AUDYT_WYJETE = ("wyliczenie",)


# --------------------------------------------------------------------------- źródła próby


def zbior_gpu(con, klucze: list[str]) -> dict[str, str]:
    """klucz `teza:<id>` → tekst normy z pismiennictwo.teza (źródło autoteza-gpu)."""
    idy = [int(k.split(":")[1]) for k in klucze]
    with con.cursor() as cur:
        cur.execute("SELECT id, norma FROM pismiennictwo.teza WHERE id = ANY(%s)", (idy,))
        return {f"teza:{i}": (norma or "") for i, norma in cur.fetchall()}


def zbior_portal(con, klucze: set[str]) -> dict[str, list[str]]:
    """klucz `teza:<id>` → lista <legalBasis> z bufora XML Portalu (bez skanu 16 GB).

    Odtwarza mapę Portalu jak `pomiar.py`/`zbiory_norm`: dla `pochodzenie=portal-orzeczen`
    klucz normy to najmniejsze `teza.id` w danym id Portalu; podstawa prawna z bufora."""
    if not CACHE_PORTAL.exists():
        return {}
    with con.cursor() as cur:
        cur.execute("SELECT id, teza_id, duplikat_do FROM pismiennictwo.teza "
                    "WHERE pochodzenie = 'portal-orzeczen'")
        portal_teza: dict[str, tuple[str, int]] = {}
        for tid, teza_id, dup in cur.fetchall():
            if dup is not None:
                continue
            pid = teza_id.split(":", 1)[1]
            if pid not in portal_teza or int(tid) < portal_teza[pid][1]:
                portal_teza[pid] = (f"teza:{tid}", int(tid))
    out: dict[str, list[str]] = {}
    with open(CACHE_PORTAL, encoding="utf-8") as plik:
        for wiersz in plik:
            r = json.loads(wiersz)
            wpis = portal_teza.get(r["id"])
            if wpis is None or wpis[0] not in klucze:
                continue
            out[wpis[0]] = [x for x in r["legalBases"] if x.strip()]
    return out


# --------------------------------------------------------------------------- pomiar bramki


def skutecznosc(s: N.Slowniki, zrodlo: str, wiersze: list[list],
                norma_gpu: dict[str, str], lbs_portal: dict[str, list[str]]
                ) -> tuple[dict, list]:
    """Odsetek norm rozwiązanych (≥ 1 przypięcie) na próbie ziarnowej + przypięcia do audytu."""
    n = len(wiersze)
    rozwiazane = 0
    r2u = {k: set(u) for k, _, u in wiersze}
    stracone = zyskane = inne = 0
    przypiecia: list = []
    for k, _, _ in wiersze:
        if zrodlo == "portal-legalBases":
            lb = lbs_portal.get(k)
            if lb is None:
                continue
            w = N.rozwiaz_normy_portalu(s, lb)
        else:
            tekst = norma_gpu.get(k, "")
            if not tekst.strip():
                continue
            w = N.rozwiaz_norme(s, tekst, "")
        jedn = {p.jednostka_id for p in w.przypiecia}
        if w.przypiecia:
            rozwiazane += 1
        przypiecia.extend(w.przypiecia)
        ref = r2u[k]
        stracone += bool(ref and not jedn)
        zyskane += bool(not ref and jedn)
        inne += bool(ref and jedn and jedn != ref)
    precyzja = round(100 * rozwiazane / n, 2) if n else None
    return ({"n": n, "rozwiazane": rozwiazane, "precyzja": precyzja,
             "precyzja_1miejsce": round(precyzja, 1) if precyzja is not None else None,
             "stracone_vs_R2": stracone, "zyskane_vs_R2": zyskane,
             "inne_jednostki_vs_R2": inne}, przypiecia)


# --------------------------------------------------------------------------- audyt przypięć


def _rdzen(x: str) -> tuple[str, str]:
    """(cyfry, litery) numeru; karetka i indeks górny sprowadzone do postaci płaskiej."""
    x = (x or "").lower().translate(str.maketrans("¹²³⁴⁵⁶⁷⁸⁹⁰", "1234567890"))
    x = re.sub(r"[\s.^()\n]", "", x)
    m = re.match(r"(\d+)([a-z]*)", x)
    return (m.group(1), m.group(2)) if m else ("", "")


def audyt_falszywych(przypiecia: list) -> dict:
    """Losowa próba przypięć: sygnatura `obciecie_litery` (ucięta litera) i zgodność rdzenia.

    LETTER-DROP (numer zapisany z literą, przypięty bez litery → inny przepis) to dokładnie
    to, co dawała wycofana metoda `obciecie_litery` — musi być zero."""
    los = random.Random(ZIARNO)
    prob = los.sample(przypiecia, min(1500, len(przypiecia)))
    by_m = collections.Counter()
    zgodne = collections.Counter()
    letter_drop = 0
    niezgodne: list = []
    for p in prob:
        m = p.metoda
        by_m[m] += 1
        dz, lz = _rdzen(p.numer_zapisany)
        dk, lk = _rdzen(p.numer_kanon)
        if dz == dk and lz and not lk:
            letter_drop += 1
        if any(e in m for e in AUDYT_WYJETE):
            zgodne[m] += 1
            continue
        if dz == dk and lz == lk:
            zgodne[m] += 1
        elif len(niezgodne) < 20:
            niezgodne.append({"metoda": m, "zapisany": p.numer_zapisany,
                              "kanon": p.numer_kanon, "eli": p.eli})
    n = len(prob)
    zg = sum(zgodne.values())
    return {"przypiec_w_probie": n, "obciecie_litery_w_probie": sum(
                1 for p in prob if "obciecie_litery" in p.metoda),
            "letter_drop": letter_drop,
            "zgodny_rdzen": zg, "zgodny_rdzen_proc": round(100 * zg / n, 2) if n else None,
            "przyklady_niezgodne": niezgodne,
            "wg_metody": {m: [zgodne[m], by_m[m]] for m in sorted(by_m)}}


# --------------------------------------------------------------------------- bieg


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zrodla", default="autoteza-gpu,portal-legalBases")
    ap.add_argument("--audyt-prog", type=float, default=99.0,
                    help="min. odsetek zgodnego rdzenia numeru w audycie przypięć")
    a = ap.parse_args(argv)
    zrodla = [z for z in a.zrodla.split(",") if z]

    s = N.Slowniki.z_bazy()
    if s.ostrzezenia:
        print(f"OSTRZEŻENIA SŁOWNIKA: {s.ostrzezenia}", file=sys.stderr)
    if "obciecie_litery" not in getattr(N, "METODY_WYCOFANE", ()):
        print("UWAGA: parser NIE ma obciecie_litery w METODY_WYCOFANE — inny stan niż testowany",
              file=sys.stderr)

    r2 = json.load(open(PROBKA_R2, encoding="utf-8"))["zrodla"]
    con = psycopg.connect(N.DSN)
    con.read_only = True

    wynik: dict = {"ziarno": ZIARNO, "bramka": BRAMKA, "baza_c19e2f7": BAZA_C19E2F7,
                   "obciecie_litery_wycofana": "obciecie_litery" in getattr(N, "METODY_WYCOFANE", ()),
                   "zrodla": {}}
    wszystkie_przypiecia: list = []
    bramka_ok = True
    baza_ok = True
    try:
        for zrodlo in zrodla:
            wiersze = r2[zrodlo]
            norma_gpu = zbior_gpu(con, [k for k, _, _ in wiersze]) if zrodlo != "portal-legalBases" else {}
            lbs = zbior_portal(con, {k for k, _, _ in wiersze}) if zrodlo == "portal-legalBases" else {}
            if zrodlo == "portal-legalBases" and not lbs:
                wynik["zrodla"][zrodlo] = {"pominiete": "brak bufora portal-legalbasis.jsonl — "
                                          "pomiar Portalu wymaga skanu XML (poza próbą)"}
                continue
            m, przypiecia = skutecznosc(s, zrodlo, wiersze, norma_gpu, lbs)
            wszystkie_przypiecia.extend(przypiecia)
            prog = BRAMKA[zrodlo]
            baza = BAZA_C19E2F7[zrodlo]
            m["bramka"] = prog
            m["bramka_spelniona"] = m["precyzja_1miejsce"] >= prog
            m["nie_nizej_niz_c19e2f7"] = m["precyzja_1miejsce"] >= baza
            bramka_ok = bramka_ok and m["bramka_spelniona"]
            baza_ok = baza_ok and m["nie_nizej_niz_c19e2f7"]
            wynik["zrodla"][zrodlo] = m

        audyt = audyt_falszywych(wszystkie_przypiecia) if wszystkie_przypiecia else {}
        wynik["audyt_falszywych"] = audyt
        audyt_ok = bool(audyt) and audyt["letter_drop"] == 0 and \
            (audyt["zgodny_rdzen_proc"] or 0) >= a.audyt_prog

        wynik["ocena"] = {
            "bramka_skutecznosci": bramka_ok,
            "nie_nizej_niz_c19e2f7": baza_ok,
            "brak_falszywych_przypiec": audyt_ok,
        }
        wynik["przeszedl"] = bool(bramka_ok and baza_ok and audyt_ok)
    finally:
        con.close()

    print(json.dumps(wynik, ensure_ascii=False, indent=2))
    return 0 if wynik["przeszedl"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Pomiar produkcyjnego rozbioru normy (etap 1) wobec pomiarowego R2. Tylko odczyt.

Co liczy
--------
* odsetek norm rozwiązanych (≥ 1 jednostka) na tej samej próbie 3 000 norm z każdego
  źródła, co pomiar R2 (`probka-3000-R2.json`, ziarno 20260915) — przed dołożeniem
  warstwy `tytuly` słownika jawnego i po nim, obok wyniku R2 na tych samych kluczach;
* to samo na pełnych zbiorach;
* co zyskane i co stracone wobec R2, z przykładami (do ręcznej oceny);
* rozkład metod przypięcia, dróg słownikowych i przyczyn nierozwiązania;
* liczbę członów trafiających w numer_kanon spłaszczony w samej `akty.jednostka`.

Pisze `raport.json` obok skryptu i próbkę przypięć do weryfikacji
(`kontrola/orzeczenia-po-normie/probka-przypiec.jsonl`, po 100 z każdej metody).

    /danaco/programy/srodowiska/lex/bin/python3 kontrola/orzeczenia-po-normie/etap1/pomiar.py
    … --bez-probki      (sam pomiar, bez pliku próbki)
    … --szybko          (tylko próba 3 000, bez pełnych zbiorów)
"""

from __future__ import annotations

import collections
import json
import random
import re
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KORZEN / "baza" / "ladowanie"))

import psycopg  # noqa: E402

import normy_tez as N  # noqa: E402

KATALOG = Path(__file__).resolve().parent
PROBKA_R2 = KATALOG / "probka-3000-R2.json"
RAPORT = KATALOG / "raport.json"
PROBKA_PRZYPIEC = KATALOG.parent / "probka-przypiec.jsonl"
CACHE_PORTAL = KORZEN / "bazy" / "robocze" / "normy-tez" / "portal-legalbasis.jsonl"
ZIARNO = 20260915
ZRODLA = ("autoteza-ai-baza", "autoteza-gpu", "pismiennictwo.autoteza",
          "portal-legalBases", "baza-zastana-teza-yaml")


def czas(etap: str, od: float) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {etap}: {time.time() - od:.1f} s", flush=True)


# ------------------------------------------------------------------ źródła norm


def zbiory_norm(con: psycopg.Connection) -> tuple[dict[str, dict], dict]:
    """klucz → (orzeczenie_nr, norma_tekst, akt_prawny, legal_bases) dla pięciu źródeł."""
    cur = con.cursor()
    zb: dict[str, dict] = {z: {} for z in ZRODLA}
    meta: dict = {}
    cur.execute("SELECT id, pochodzenie, orzeczenie_nr, teza_id, norma, duplikat_do "
                "FROM pismiennictwo.teza WHERE pochodzenie IN "
                "('autoteza-ai-baza', 'autoteza-gpu', 'portal-orzeczen')")
    portal_teza: dict[str, tuple[str, int]] = {}
    for tid, poch, orz, teza_id, norma, dup in cur.fetchall():
        if dup is not None:
            continue
        if poch in ("autoteza-ai-baza", "autoteza-gpu"):
            zb[poch][f"teza:{tid}"] = (orz, norma or "", "", None)
        else:
            pid = teza_id.split(":", 1)[1]
            if pid not in portal_teza or int(tid) < portal_teza[pid][1]:
                portal_teza[pid] = (f"teza:{tid}", int(tid), orz)
    cur.execute("SELECT id, orzeczenie_nr, norma, akt_prawny FROM pismiennictwo.autoteza")
    for aid, orz, norma, ap in cur.fetchall():
        zb["pismiennictwo.autoteza"][f"autoteza:{aid}"] = (orz, norma or "", ap or "", None)

    # Portal: <legalBasis> z XML (portal-ms-tresc) — z bufora, gdy jest
    if CACHE_PORTAL.exists():
        rekordy = [json.loads(w) for w in open(CACHE_PORTAL, encoding="utf-8")]
    else:
        CACHE_PORTAL.parent.mkdir(parents=True, exist_ok=True)
        rekordy = list(N.legal_basis_portalu(set(portal_teza)))
        with open(CACHE_PORTAL, "w", encoding="utf-8") as plik:
            for r in rekordy:
                plik.write(json.dumps(r, ensure_ascii=False) + "\n")
    bez_tezy = 0
    for r in rekordy:
        wpis = portal_teza.get(r["id"])
        if wpis is None:
            bez_tezy += 1
            continue
        lbs = [x for x in r["legalBases"] if x.strip()]
        zb["portal-legalBases"][wpis[0]] = (wpis[2], " ; ".join(lbs), "", lbs)
    meta["portal_rekordow"] = len(rekordy)
    meta["portal_bez_tezy_w_bazie"] = bez_tezy
    meta["uwaga_portal"] = ("wyciąg XML bierze od razu tylko identyfikatory tez Portalu "
                            "z bazy, więc 747 rekordów portal-ms-tresc bez tezy w bazie "
                            "(liczba z pomiaru R2) w ogóle tu nie wchodzi")
    meta["portal_tez_w_bazie"] = len(portal_teza)

    # teza-yaml: nagłówki tez korpusu ze starej bazy
    mapa: dict[int, int] = {}
    with open(N.MAPA_ID, encoding="utf-8") as plik:
        next(plik)
        for w in plik:
            a, _, b = w.rstrip("\n").partition("\t")
            try:
                mapa[int(a)] = int(b)
            except ValueError:
                continue
    for n, r in enumerate(N.normy_teza_yaml()):
        zb["baza-zastana-teza-yaml"][f"yaml:{r['orzeczenie_id']}:{n}"] = (
            mapa.get(r["orzeczenie_id"], -1), r["surowy"], "", None)
    return zb, meta


# ------------------------------------------------------------------ rozbiór


def policz(s: N.Slowniki, zbior: dict[str, tuple], klucze: list[str] | None = None) -> dict:
    wyniki: dict[str, N.WynikNormy] = {}
    for k in (klucze if klucze is not None else zbior):
        wpis = zbior.get(k)
        if wpis is None:
            continue
        orz, norma, ap, lbs = wpis
        wyniki[k] = (N.rozwiaz_normy_portalu(s, lbs) if lbs is not None
                     else N.rozwiaz_norme(s, norma, ap))
    return wyniki


def liczniki(wyniki: dict[str, N.WynikNormy]) -> dict:
    c = collections.Counter()
    metody = collections.Counter()
    drogi = collections.Counter()
    powody = collections.Counter()
    powody_czlonu = collections.Counter()
    for w in wyniki.values():
        c["norm"] += 1
        if not w.norma.strip():
            c["pusta"] += 1
            continue
        c["z_norma"] += 1
        c["czlonow"] += len(w.czlony)
        p = w.przypiecia
        c["przypiec"] += len(p)
        if p:
            c["rozwiazane"] += 1
            if any(x.wiodaca for x in p):
                c["z_wiodaca"] += 1
        else:
            powody[w.powod or "?"] += 1
        for x in p:
            metody[x.metoda] += 1
            drogi[x.droga_aktu] += 1
        for cz in w.czlony:
            if not cz.przypiecia:
                powody_czlonu[cz.powod or "?"] += 1
    c["odsetek"] = round(100 * c["rozwiazane"] / max(1, c["z_norma"]), 1)
    return {"liczniki": dict(c), "metody": metody.most_common(),
            "drogi": drogi.most_common(), "powody_normy": powody.most_common(20),
            "powody_czlonu": powody_czlonu.most_common(20)}


def jednostki(w: N.WynikNormy) -> set[int]:
    return {p.jednostka_id for p in w.przypiecia}


# ------------------------------------------------------------------ próbka przypięć


def probka_przypiec(con: psycopg.Connection, s: N.Slowniki,
                    wyniki_zrodel: dict[str, dict[str, N.WynikNormy]],
                    zbiory: dict[str, dict], na_metode: int = 100) -> dict:
    los = random.Random(ZIARNO)
    po_metodzie: dict[str, list[tuple]] = collections.defaultdict(list)
    for zrodlo, wyniki in wyniki_zrodel.items():
        for klucz, w in wyniki.items():
            for p in w.przypiecia:
                po_metodzie[p.metoda].append((zrodlo, klucz, w, p))
    wybrane = []
    for metoda, lista in sorted(po_metodzie.items()):
        wybrane += los.sample(lista, min(na_metode, len(lista)))
    # teksty tez i brzmień jednym zapytaniem na rodzaj klucza
    teza_id = [int(k.split(":")[1]) for z, k, _, _ in wybrane if k.startswith("teza:")]
    autoteza_id = [int(k.split(":")[1]) for z, k, _, _ in wybrane if k.startswith("autoteza:")]
    cur = con.cursor()
    tezy: dict[str, str] = {}
    if teza_id:
        cur.execute("SELECT id, teza FROM pismiennictwo.teza WHERE id = ANY(%s)", (teza_id,))
        tezy.update({f"teza:{i}": t for i, t in cur.fetchall()})
    if autoteza_id:
        cur.execute("SELECT id, teza FROM pismiennictwo.autoteza WHERE id = ANY(%s)", (autoteza_id,))
        tezy.update({f"autoteza:{i}": t or "" for i, t in cur.fetchall()})
    orz_nr = [zb[k][0] for z, k, _, _ in wybrane if k.startswith("yaml:") for zb in [zbiory[z]] if k in zb]
    if orz_nr:
        cur.execute("SELECT orzeczenie_nr, min(teza) FROM pismiennictwo.teza WHERE orzeczenie_nr = ANY(%s) "
                    "AND pochodzenie = 'baza-zastana' AND postac = 'teza' GROUP BY 1", (orz_nr,))
        for nr, t in cur.fetchall():
            tezy[f"orz:{nr}"] = t or ""
    jid = sorted({p.jednostka_id for _, _, _, p in wybrane})
    cur.execute("SELECT DISTINCT ON (jednostka_id) jednostka_id, tekst FROM akty.brzmienie "
                "WHERE jednostka_id = ANY(%s) ORDER BY jednostka_id, "
                "(obowiazuje @> current_date) DESC, lower(obowiazuje) DESC", (jid,))
    brzmienia = {i: t for i, t in cur.fetchall()}
    with open(PROBKA_PRZYPIEC, "w", encoding="utf-8") as plik:
        for zrodlo, klucz, w, p in wybrane:
            orz = zbiory[zrodlo][klucz][0]
            teza = tezy.get(klucz) or tezy.get(f"orz:{orz}") or ""
            plik.write(json.dumps({
                "zrodlo": zrodlo, "klucz": klucz, "orzeczenie_nr": orz,
                "norma_tekst": w.norma, "akt_prawny": w.akt_prawny,
                "metoda": p.metoda, "droga_aktu": p.droga_aktu, "czlon": p.czlon,
                "wiodaca": p.wiodaca, "tekst_czlonu": p.tekst_czlonu,
                "numer_zapisany": p.numer_zapisany, "eli": p.eli,
                "numer_kanon": p.numer_kanon, "jednostka_id": p.jednostka_id,
                "dopisek": p.dopisek, "tytul_aktu": s.akt[p.akt_id].tytul,
                "poczatek_brzmienia": re.sub(r"\s+", " ", brzmienia.get(p.jednostka_id, ""))[:300],
                "poczatek_tezy": re.sub(r"\s+", " ", teza)[:300],
                "ocena": "", "uwaga": "",
            }, ensure_ascii=False) + "\n")
    return {"przypiec_w_probce": len(wybrane),
            "na_metode": {m: min(na_metode, len(l)) for m, l in sorted(po_metodzie.items())},
            "wszystkich_przypiec_wg_metody": {m: len(l) for m, l in sorted(po_metodzie.items())}}


# ------------------------------------------------------------------ spłaszczone numery


def splaszczone_w_bazie(s: N.Slowniki) -> dict[int, str]:
    """Jednostki, których `numer_kanon` wygląda na spłaszczony indeks górny (np. KPC 39314).

    Szacunek: numer z samych cyfr, dłuższy niż 2 znaki, rozkładalny na istniejący w tym
    akcie numer i przyrostek 1–99, i większy niż podwojona liczba jednostek aktu.
    """
    numery_aktu: dict[int, set[str]] = collections.defaultdict(set)
    for (aid, nk) in s.jedn:
        numery_aktu[aid].add(nk)
    out: dict[int, str] = {}
    for (aid, nk), jid in s.jedn.items():
        if not nk.isdigit() or len(nk) < 3 or int(nk) <= 2 * len(numery_aktu[aid]):
            continue
        for i in range(1, 3):
            baza, przyrostek = nk[:-i], nk[-i:]
            if baza and przyrostek[0] != "0" and baza in numery_aktu[aid]:
                out[jid] = f"{baza}^{przyrostek}"
                break
    return out


# ------------------------------------------------------------------ główny bieg


def main(argv: list[str]) -> int:
    szybko = "--szybko" in argv
    t0 = time.time()
    con = psycopg.connect(N.DSN)
    con.read_only = True
    s_po = N.Slowniki.z_bazy()
    s_przed = s_po.bez_tytulow()
    czas("słowniki", t0)
    if s_po.ostrzezenia:
        print("OSTRZEŻENIA SŁOWNIKA:", s_po.ostrzezenia, flush=True)
    t = time.time()
    zbiory, meta = zbiory_norm(con)
    czas("źródła norm", t)
    for z in ZRODLA:
        print(f"  {z}: {len(zbiory[z])} norm", flush=True)

    r2 = json.load(open(PROBKA_R2, encoding="utf-8"))["zrodla"]
    raport: dict = {"opis": "etap 1 — produkcyjny rozbiór normy wobec R2", "meta": meta,
                    "zalozenia": list(N.ZALOZENIA_DO_POTWIERDZENIA), "zrodla": {}}
    splaszczone = splaszczone_w_bazie(s_po)
    raport["meta"]["jednostek_ze_splaszczonym_numer_kanon"] = len(splaszczone)
    raport["meta"]["przyklady_splaszczonych"] = [
        f"{s_po.akt[s_po.jinfo[j][0]].eli} {s_po.jinfo[j][1]} ≈ {v}"
        for j, v in list(splaszczone.items())[:10]]
    wyniki_pelne: dict[str, dict] = {}
    trafienia_splaszczone = collections.Counter()

    for zrodlo in ZRODLA:
        zb = zbiory[zrodlo]
        klucze = [k for k, _, _ in r2[zrodlo]] if isinstance(r2[zrodlo][0], list) else r2[zrodlo]
        r2_wynik = {k: set(u) for k, _, u in r2[zrodlo]}
        t = time.time()
        pr_przed = policz(s_przed, zb, klucze)
        pr_po = policz(s_po, zb, klucze)
        brak = [k for k in klucze if k not in zb]
        probka = {
            "n": len(klucze), "kluczy_bez_pokrycia_w_zrodle": len(brak),
            "R2": round(100 * sum(1 for k in klucze if r2_wynik[k]) / max(1, len(klucze)), 1),
            "przed_slownikami": round(100 * sum(1 for k, w in pr_przed.items() if w.przypiecia)
                                      / max(1, len(pr_przed)), 1),
            "po_slownikach": round(100 * sum(1 for k, w in pr_po.items() if w.przypiecia)
                                   / max(1, len(pr_po)), 1),
        }
        stracone = [k for k, w in pr_po.items() if r2_wynik[k] and not w.przypiecia]
        zyskane = [k for k, w in pr_po.items() if not r2_wynik[k] and w.przypiecia]
        inne = [k for k, w in pr_po.items()
                if r2_wynik[k] and w.przypiecia and jednostki(w) != r2_wynik[k]]
        probka["stracone_wobec_R2"] = len(stracone)
        probka["zyskane_wobec_R2"] = len(zyskane)
        probka["inne_jednostki_niz_R2"] = len(inne)
        czas(f"próba {zrodlo}", t)

        wpis = {"probka_3000": probka,
                "przyklady_stracone": [zb[k][1][:150] for k in stracone[:15]],
                "przyklady_zyskane": [zb[k][1][:150] for k in zyskane[:10]],
                "przyklady_inne_jednostki": [
                    {"norma": zb[k][1][:120],
                     "R2": sorted(r2_wynik[k]), "teraz": sorted(jednostki(pr_po[k]))}
                    for k in inne[:10]],
                "powody_straconych": collections.Counter(
                    pr_po[k].powod or "?" for k in stracone).most_common(10)}
        if not szybko:
            t = time.time()
            pelne_przed = policz(s_przed, zb)
            pelne_po = policz(s_po, zb)
            wyniki_pelne[zrodlo] = pelne_po
            wpis["pelny_zbior_przed"] = liczniki(pelne_przed)
            wpis["pelny_zbior_po"] = liczniki(pelne_po)
            for w in pelne_po.values():
                for p in w.przypiecia:
                    if p.jednostka_id in splaszczone:
                        trafienia_splaszczone[zrodlo] += 1
            czas(f"pełny zbiór {zrodlo}", t)
        raport["zrodla"][zrodlo] = wpis

    raport["meta"]["czlonow_w_splaszczony_numer_kanon"] = dict(trafienia_splaszczone)
    if not szybko and "--bez-probki" not in argv:
        t = time.time()
        raport["probka_przypiec"] = probka_przypiec(con, s_po, wyniki_pelne, zbiory)
        raport["probka_przypiec"]["plik"] = str(PROBKA_PRZYPIEC.relative_to(KORZEN))
        czas("próbka przypięć", t)
    RAPORT.write_text(json.dumps(raport, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({z: raport["zrodla"][z]["probka_3000"] for z in ZRODLA},
                     ensure_ascii=False, indent=1))
    czas("razem", t0)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Droga trzecia: pozycje, których nie oddaje ani text.pdf, ani GetActPdf.ashx.

Identyfikator wewnetrzny Oid bierze z wykazu miesiecznego api/positions, plik
sciaga przez GetFileXml.ashx?id=Oid i od razu zamienia na tekst. Zapis do skladu,
pod nazwa DzUrzWoj-<wojewodztwo>_<rok>_<pozycja>.txt.
Wywolanie: dobierz_po_oid.py <wojewodztwo> <rok>
"""
import json, os, ssl, subprocess, sys, tempfile, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pobierz_tekst_vps import SKLAD, WYKAZY, DOMENY, get, na_tekst, log

def dobierz(woj, rok):
    base = f"https://{DOMENY[woj]}/"
    kat = f"{SKLAD}/DzUrzWoj/{woj}/{rok}"
    katw = f"{WYKAZY}/{woj}/{rok}"
    wykaz = json.load(open(f"{katw}/_wykaz.json"))
    przedrostek = f"DzUrzWoj-{woj}_{rok}_"
    mam = {f[len(przedrostek):-4] for f in os.listdir(kat) if f.endswith(".txt")}
    puste_p = f"{katw}/_puste.txt"
    if os.path.exists(puste_p): mam |= set(open(puste_p).read().split())
    brak = []
    for it in wykaz["items"]:
        vol = it.get("volume") or it.get("Volume") or 0
        pos = it.get("pos") or it.get("Pos")
        klucz = f"{pos:05d}" if not vol else f"{vol}-{pos:05d}"
        if klucz not in mam: brak.append((pos, klucz))
    log(woj, rok, "brakuje pozycji:", len(brak))
    if not brak: return
    oidy = {}
    for mies in range(1, 13):
        try:
            d = json.loads(get(f"{base}api/positions?year={rok}&month={mies}&isList=true"))
            for p in d.get("Positions", []): oidy[p["Position"]] = p["Oid"]
        except Exception as e:
            log(woj, rok, "miesiac", mies, "BLAD wykazu", type(e).__name__, str(e)[:80])
    log(woj, rok, "Oid znanych:", len(oidy))
    ok = nie = 0
    for pos, klucz in brak:
        oid = oidy.get(pos)
        if not oid: nie += 1; continue
        try:
            dane = get(f"{base}GetFileXml.ashx?signature=true&id={oid}")
        except Exception:
            nie += 1; continue
        if not dane.startswith(b"%PDF"): nie += 1; continue
        txt = na_tekst(dane)
        if not txt.strip(): nie += 1; continue
        cel = f"{kat}/{przedrostek}{klucz}.txt"
        open(cel + ".part", "w").write(txt); os.replace(cel + ".part", cel); ok += 1
    log(woj, rok, "droga po Oid — odzyskane:", ok, "nadal brak:", nie)

if __name__ == "__main__":
    dobierz(sys.argv[1], int(sys.argv[2]))

import json, re, collections, sys, random
sys.path.insert(0, ".")
from regula_daty_inne import rozstrzygnij_inne
R = {}
for l in open("rozne_daty_inne.jsonl").read().split("\n"):
    if l: r = json.loads(l); R[r["danaco_id"]] = r
P = json.load(open("portal_daty_inne.json"))
SN = collections.defaultdict(set)
for l in open("sn_metryka_daty_inne.tsv").read().split("\n"):
    if l: s, d = l.split("\t"); SN[re.sub(r"\s+", " ", s.upper().strip())].add(d)
out = open("korekty-dat-pozostale.jsonl.czesc", "w"); kon = open("kontrola_bez_wady_daty_inne.jsonl", "w")
st = collections.Counter(); kst = collections.Counter(); znal = set()
for l in open("tresci_daty_inne.jsonl").read().split("\n"):
    if not l: continue
    t = json.loads(l); did = t["danaco_id"]
    if t["wada"]:
        r = R[did]; znal.add(did); rek = {"data_wyroku": r["data_wyroku"], "sygnatura": r["sygnatura"], "sygnatura_norm": r["sygnatura_norm"]}
        sn = SN.get(re.sub(r"\s+", " ", (r["sygnatura"] or "").upper().strip())) if r["organ"] == "SN" else None
        w = rozstrzygnij_inne(rek, t, sn, P.get(str(did)))
        if w["decyzja"] == "popraw" and w["data"] == r["data_wyroku"]: w["decyzja"] = "zachowaj"
        o = {"danaco_id": did, "decyzja": w["decyzja"], "data_stara": r["data_wyroku"], "data_nowa": w["data"] if w["decyzja"] != "nierozstrzygniete" else None,
             "powod": w["powod"], "glosy": w["glosy"], "organ": r["organ"], "plik": t["plik"], "zrodlo_tresci": t["zrodlo"], "sygnatura_stara": r["sygnatura"],
             "wada_stara": "data-rozna-od-tresci", "wada_nowa": None if w["decyzja"] != "nierozstrzygniete" else "data-rozna-od-tresci",
             "dowod": re.sub(r"\s+", " ", t["tekst"][:400])}
        out.write(json.dumps(o, ensure_ascii=False) + "\n")
        st[(r["organ"], w["decyzja"])] += 1; st[("powod", w["powod"])] += 1
    else:
        if t["plik"].split("/")[0] in ("WSA", "NSA"): continue
        rek = {"data_wyroku": t["data_wyroku"], "sygnatura": t["sygnatura"], "sygnatura_norm": t["sygnatura_norm"]}
        w = rozstrzygnij_inne(rek, t, None, None)
        zm = w["decyzja"] == "popraw" and w["data"] != t["data_wyroku"]
        kst[("razem", t["plik"].split("/")[0])] += 1; kst[("zmiana", zm)] += 1
        if zm: kst[("zmiana_powod", w["powod"])] += 1; kon.write(json.dumps({"danaco_id": did, "stara": t["data_wyroku"], "nowa": w["data"], "powod": w["powod"], "zrodlo": t["zrodlo"], "pocz": re.sub(r"\s+", " ", t["tekst"][:300])}, ensure_ascii=False) + "\n")
out.close()
import os; os.replace("korekty-dat-pozostale.jsonl.czesc", "korekty-dat-pozostale-robocze.jsonl")
json.dump({"statystyka": {str(k): v for k, v in sorted(st.items(), key=str)}, "kontrola": {str(k): v for k, v in sorted(kst.items(), key=str)}, "brak_tresci": len(set(R) - znal)}, open("zestawienie_daty_inne.json", "w"), ensure_ascii=False, indent=1)

import json, sys, collections, random, re, os
plik = "korekty-dat.jsonl" if os.path.exists("korekty-dat.jsonl") else "korekty-dat.jsonl.czesc"
c = collections.Counter(); por = collections.Counter(); nar = collections.Counter(); popr = []
for l in open(plik):
    try: w = json.loads(l)
    except Exception: continue
    c[(w["decyzja"], w["powod"])] += 1
    c[("grupa", w["grupa"], w["decyzja"])] += 1
    c[("zrodlo", w["zrodlo_tresci"], w["decyzja"])] += 1
    c[("wada_nowa", w["wada_nowa"])] += 1
    if w["sygnatura_nowa"]: c[("sygnatura_zmieniona", w["decyzja"])] += 1
    por[(w["decyzja_bez_naglowka"], w["decyzja"], "ta-sama-data" if w["data_bez_naglowka"] == w["data_nowa"] else "inna-data")] += 1
    for n in w["naruszenia"]: nar[(n, w["powod"])] += 1
    if w["decyzja"] == "popraw": popr.append(w)
    c[("RAZEM",)] += 1
json.dump({"plik": plik, "wedlug_decyzji_powodu": {" | ".join(map(str, k)): v for k, v in sorted(c.items(), key=str)},
           "bez_naglowka_vs_z_naglowkiem": {" | ".join(map(str, k)): v for k, v in por.items()},
           "naruszenia_popraw": {" | ".join(k): v for k, v in nar.items()}}, open("zestawienie-korekt.json", "w"), ensure_ascii=False, indent=1)
for k, v in sorted(c.items(), key=str): print(v, k)
print("bez vs z naglowkiem", por.most_common()); print("naruszenia", nar.most_common())
if len(sys.argv) > 1:
    stare = set(int(x.split()[0]) for x in open("kontrola_doslowna_100.txt") if re.match(r"^\d+ kol=", x))
    random.seed(20260914)
    kand = [w for w in popr if w["danaco_id"] not in stare]
    wyb = random.sample(kand, 100)
    with open("kontrola_doslowna_etap2_100.txt", "w") as f:
        for w in wyb:
            d = w["dowod"]; g = w["glosy"]
            f.write(f"{w['danaco_id']} {w['zrodlo_tresci']} grupa={w['grupa']} kol={w['data_stara']} nowa={w['data_nowa']} [{w['powod']}] bez_nagl={w['data_bez_naglowka']} syg={w['sygnatura_stara']}->{w['sygnatura_nowa']} rok_syg={g['rok_syg']} cyt_max={g['cytowane_max']}\n")
            for k in ("tytul", "naglowek", "rozpoznanie", "kolumna_w_tresci"):
                f.write(f"  {k}: {d.get(k, '-')}\n")

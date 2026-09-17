#!/usr/bin/env python3
"""Wykaz stron bez tekstu (<100 znaków) do OCR: postać O Dz.U. od 2002 oraz akty sprzed 2002 do ponownego OCR."""
import csv, glob, json, os, re
P = "/danaco/projekty/danaco-lex"
AP = f"{P}/zrodla/01-akty-prawne"
w_mocy = {}
for l in open(f"{P}/zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl"):
    d = json.loads(l); w_mocy[d["eli"]] = d.get("w_mocy")
def eli_z(nazwa):
    m = re.match(r"D(\d{4})(\d{4})", nazwa)
    return f"DU/{m.group(1)}/{int(m.group(2))}" if m else ""
wiersze = []
def puste(txt):
    st = open(txt, encoding="utf-8", errors="replace").read().split("\f")
    if len(st) > 1 and not st[-1].strip(): st = st[:-1]  # końcowy \f nie jest stroną
    return [i + 1 for i, s in enumerate(st)
            if len(re.sub(r"\s", "", s)) < 100]
for txt in sorted(glob.glob(f"{AP}/eli-O-tekst/DU/*/*.txt")):
    rok, nazwa = txt.split("/")[-2], os.path.basename(txt)[:-4]
    pdf = f"{AP}/eli-O/DU/{rok}/{nazwa}.pdf"
    if not os.path.exists(pdf): continue
    e = eli_z(nazwa)
    for s in puste(txt):
        wiersze.append((e, rok, nazwa, pdf, s, int(bool(w_mocy.get(e))), "bez-tekstu"))
# sprzed 2002
widziane = set()
for tsv in [f"{P}/katalogowanie/ocr-akty/agent-09/wykaz.tsv", f"{P}/katalogowanie/ocr-akty/agent-10/wykaz.tsv"]:
    for r in csv.DictReader(open(tsv), delimiter="\t"):
        pw = r["powod"] or ""
        if not pw or r["eli"] in widziane: continue
        pdf = r["plik_pdf"]; rok = pdf.split("/")[-2]; nazwa = os.path.basename(pdf)[:-4]
        txt = f"{AP}/eli-O-ocr/DU/{rok}/{nazwa}.txt"
        m = re.search(r"ocr dla porownania ([\d.]+)", pw)
        lepszy = r["metoda"] == "warstwa-tekstowa" and m and float(m.group(1)) > float(r["udzial_slownika"] or 0)
        pst = puste(txt) if os.path.exists(txt) else []
        if lepszy:
            strony = range(1, int(r["stron"]) + 1); powod = "ocr-lepszy-niz-warstwa"
        elif pst:
            strony = pst; powod = "bez-tekstu"
        else: continue
        widziane.add(r["eli"])
        for s in strony:
            wiersze.append((r["eli"], rok, nazwa, pdf, s, int(bool(w_mocy.get(r["eli"], True))), "przed2002-" + powod))
wiersze.append(("DU/1958/390", "1958", "D19580390", f"{AP}/eli-O-przed2002/DU/1958/D19580390.pdf", 3, int(bool(w_mocy.get("DU/1958/390", True))), "przed2002-bez-tekstu"))
wiersze.append(("DU/1958/390", "1958", "D19580390", f"{AP}/eli-O-przed2002/DU/1958/D19580390.pdf", 4, int(bool(w_mocy.get("DU/1958/390", True))), "przed2002-bez-tekstu"))
# priorytet: w mocy, potem sprzed 2002, potem rok malejąco
wiersze.sort(key=lambda w: (-w[5], 0 if w[6].startswith("przed") else 1, -int(w[1]), w[2], w[4]))
with open("strony-do-ocr.tsv", "w") as f:
    f.write("kolejnosc\teli\trok\tplik\tpdf\tstrona\tw_mocy\tpowod\n")
    for i, w in enumerate(wiersze):
        f.write("\t".join(map(str, (i,) + w)) + "\n")
print(len(wiersze), sum(w[5] for w in wiersze), sum(w[6].startswith("przed") for w in wiersze))

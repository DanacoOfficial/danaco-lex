import json,sys,subprocess,collections
from multiprocessing import Pool
KAT="/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus/"
cel=collections.defaultdict(set)
for l in open("rozne_daty_inne.jsonl"):
    r=json.loads(l); cel[r["plik"]].add(r["danaco_id"])
def praca(plik):
    out=[]; ids=cel[plik]
    p=subprocess.Popen(["zstdcat",KAT+plik],stdout=subprocess.PIPE)
    for linia in p.stdout:
        i=linia.rfind(b'"danaco_id": ')
        if i<0: continue
        j=i+13;k=j
        while k<len(linia) and 48<=linia[k]<=57: k+=1
        did=int(linia[j:k]); w=did in ids
        if not w and did%20: continue
        t=json.loads(linia); tx=t.get("tekst") or ""
        out.append({"danaco_id":did,"wada":w,"plik":plik,"zrodlo":t.get("zrodlo"),"sciezka":t.get("sciezka"),"data_wyroku":t.get("data_wyroku"),"sygnatura":t.get("sygnatura"),"sygnatura_norm":t.get("sygnatura_norm"),"tekst":tx[:8000],"koniec":tx[-1500:]})
    return out
with open("tresci_daty_inne.jsonl","w") as o, Pool(4) as pool:
    for res in pool.imap_unordered(praca, sorted(cel)):
        for x in res: o.write(json.dumps(x,ensure_ascii=False)+"\n")

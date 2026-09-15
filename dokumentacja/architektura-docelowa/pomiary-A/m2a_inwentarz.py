import json, subprocess, collections, glob
W="/danaco/projekty/danaco-lex/zrodla/wyciag"
akty={}
for l in subprocess.Popen(["zstd","-dcq",W+"/akty/akty.0001.jsonl.zst"],stdout=subprocess.PIPE).stdout:
    r=json.loads(l); akty[r["skrot"]]=r
jedn=collections.Counter(); ztyt=collections.Counter(); art=collections.defaultdict(set); dlug=collections.Counter()
for f in sorted(glob.glob(W+"/artykuly/artykuly.000*.jsonl.zst")):
    for l in subprocess.Popen(["zstd","-dcq",f],stdout=subprocess.PIPE).stdout:
        r=json.loads(l); s=r["akt_skrot"]; jedn[s]+=1
        if r.get("tytul"): ztyt[s]+=1
        art[s].add(r["numer"])
tot_art=sum(len(v) for v in art.values())
print("aktow_z_jednostkami",len(jedn),"jednostek",sum(jedn.values()),"kluczy_akt_numer",tot_art)
for s in ["KC","KPC","KK","KPK","KPA","KP","KSH","KRO","OP","PPSA","UPTU","KKW","UPDOF","PZP","UGN"]:
    a=akty.get(s,{})
    print(s, jedn[s], len(art[s]), ztyt[s], a.get("nazwa"), a.get("publikator"), a.get("status"))
print("najwiecej_tytulow", ztyt.most_common(15))

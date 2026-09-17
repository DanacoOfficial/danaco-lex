import json, glob, subprocess, collections, sys
pliki = sorted(glob.glob('/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/powiazania/orzeczenie_przepisy.*.jsonl.zst'))
zr = collections.Counter(); pew = collections.Counter(); akt = collections.Counter()
orz = set(); n = 0; orz_zr = collections.defaultdict(set); par = 0; brak_akt=0
for p in pliki:
    proc = subprocess.Popen(['zstd','-dc',p], stdout=subprocess.PIPE)
    for l in proc.stdout:
        d = json.loads(l); n += 1
        zr[d.get('zrodlo')] += 1
        pew[(d.get('zrodlo'), d.get('pewnosc'))] += 1
        akt[d.get('akt_skrot')] += 1
        orz.add(d['orzeczenie_id'])
        if d.get('paragraf'): par += 1
        if not d.get('akt_skrot'): brak_akt += 1
        orz_zr[d.get('zrodlo')].add(d['orzeczenie_id'])
    proc.wait()
wyn = {"wierszy": n, "pliki": len(pliki), "orzeczen_distinct": len(orz), "z_paragrafem": par, "bez_aktu": brak_akt,
       "zrodlo": dict(zr), "zrodlo_pewnosc": {f"{k[0]}|{k[1]}": v for k,v in pew.most_common(30)},
       "orzeczen_wg_zrodla": {k: len(v) for k,v in orz_zr.items()},
       "top_akty": akt.most_common(30)}
json.dump(wyn, open('/tmp/stara-baza-analiza/op.json','w'), ensure_ascii=False, indent=1)
print("gotowe")

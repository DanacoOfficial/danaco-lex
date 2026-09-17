import json, subprocess, glob, collections
# linki dla wybranych id
cele = {3,4,6,11,13,14,4301,4302,4311,4312}
linki = collections.defaultdict(list)
proc = subprocess.Popen(['zstd','-dc','/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/powiazania/orzeczenie_przepisy.0001.jsonl.zst'], stdout=subprocess.PIPE)
for l in proc.stdout:
    d = json.loads(l)
    if d['orzeczenie_id'] in cele: linki[d['orzeczenie_id']].append((d['surowy'], d['akt_skrot'], d['numer'], d['paragraf'], d['zrodlo'], d['pewnosc']))
proc.kill()
znal = {}
for plik in sorted(glob.glob('/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus/SA/*.zst')) + sorted(glob.glob('/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus/SN/*.zst')):
    p = subprocess.Popen(['zstd','-dc',plik], stdout=subprocess.PIPE)
    for l in p.stdout:
        if b'"id": ' not in l[:20]: continue
        d = json.loads(l)
        if d['id'] in cele:
            znal[d['id']] = {k: d.get(k) for k in ('id','danaco_id','sygnatura','sad','data_wyroku','zrodlo','teza_pochodna','tytul','teza')}
    p.wait()
    if len(znal) == len(cele): break
for i in sorted(cele):
    print(json.dumps({"orz": znal.get(i), "linki": linki.get(i)}, ensure_ascii=False))

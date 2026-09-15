import json, collections, sys
p='/danaco/projekty/danaco-lex/zrodla/04-tezy/tezy-zebrane.jsonl'
keys=collections.Counter(); poch=collections.Counter(); norma_nn=collections.Counter()
rodzaj=collections.defaultdict(collections.Counter); zt=collections.defaultdict(collections.Counter)
pew=collections.Counter(); bram=collections.Counter()
ex=collections.defaultdict(list)
n=0
with open(p) as f:
    for line in f:
        r=json.loads(line); n+=1
        keys.update(r.keys())
        po=r.get('pochodzenie'); poch[po]+=1
        if r.get('norma'): 
            norma_nn[po]+=1
            if len(ex[po])<8: ex[po].append(r['norma'])
        rodzaj[po][str(r.get('rodzaj'))[:40]]+=1
        zt[po][(r.get('zrodlo_techniczne') or '').split('/')[0]]+=1
        pew[(po,r.get('pewnosc'))]+=1
print('N',n); print(keys); print(poch); print('norma', norma_nn)
for k,v in ex.items(): print(k, v)
for k,v in rodzaj.items(): print('rodzaj',k, v.most_common(8))
for k,v in zt.items(): print('zt',k, v.most_common(8))
print(pew)

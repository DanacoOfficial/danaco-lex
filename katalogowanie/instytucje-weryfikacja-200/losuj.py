import csv,sys,random,json
csv.field_size_limit(10**9)
D='/danaco/projekty/danaco-lex/zrodla/instytucje/wykazy-20260914/'
SEED=20260914
rows=[]
for f in ['jednostki.tsv','urzedy.tsv']:
    for r in csv.DictReader(open(D+f,encoding='utf-8'),delimiter='\t'):
        if not r.get('rodzaj') or not r['id'].isdigit(): continue
        g={'sad':'sad','prokuratura':'prokuratura','kancelaria_komornicza':'kancelaria_komornicza','kancelaria_notarialna':'notariusz'}.get(r['rodzaj'],'urzad_organ')
        r['_plik']=f; r['_grupa']=g; rows.append(r)
from collections import defaultdict
G=defaultdict(list)
for r in rows: G[r['_grupa']].append(r)
N=len(rows); n=200
alloc={g:max(10,round(n*len(v)/N)) for g,v in G.items()}
small=[g for g in G if alloc[g]==10 and n*len(G[g])/N<10]
rest=n-10*len(small); big=[g for g in G if g not in small]; tb=sum(len(G[g]) for g in big)
alloc.update({g:round(rest*len(G[g])/tb) for g in big})
d=n-sum(alloc.values()); alloc['urzad_organ']+=d
rnd=random.Random(SEED); out=[]
for g in sorted(G):
    for r in rnd.sample(sorted(G[g],key=lambda x:int(x['id'])),alloc[g]): out.append(r)
print(N,{g:len(v) for g,v in G.items()},alloc,file=sys.stderr)
with open('proba.jsonl','w') as fo:
    for r in out: fo.write(json.dumps(r,ensure_ascii=False)+'\n')

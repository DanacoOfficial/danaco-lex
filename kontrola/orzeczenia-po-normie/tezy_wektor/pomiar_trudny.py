import json, random, statistics, collections, re, csv
import numpy as np, onnxruntime as ort
from transformers import AutoTokenizer
T='/tmp/tezy_wektor/'; MODEL='/danaco/programy/modele/embedder'
probka=[json.loads(l) for l in open(T+'etykiety_probka.jsonl')]
pelne=[json.loads(l) for l in open(T+'etykiety_pelne.jsonl')]
# ta sama trzydziestka co w pomiar30.py
rnd=random.Random(15092026)
kand=[r for r in probka if r['tytul_jednostki'] and r['tytul_jednostki'].lower()!='uchylony' and len(r['tytul_jednostki'])>=12 and r['nazwa_aktu']]
kwota={'autoteza-ai-baza':17,'autoteza-gpu':5,'autoteza-pan-paragraf':8}
rnd.shuffle(kand); wyb=[]; uzyte=set()
for r in kand:
    if kwota.get(r['zrodlo'],0)>0 and r['artykul_id'] not in uzyte:
        wyb.append(r); uzyte.add(r['artykul_id']); kwota[r['zrodlo']]-=1
# skróty potoczne z kropkami
skr={}
for row in open('/danaco/projekty/danaco-lex/baza/dane-posrednie/akt_oznaczenie.tsv', encoding='utf-8'):
    o,rodz,eli=row.rstrip('\n').split('\t')
    if rodz=='skrot-potoczny' and '.' in o and (eli not in skr or len(o)<len(skr[eli])): skr[eli]=o
def num(c1):
    m=re.search(r'(\d+)', c1 or ''); return int(m.group(1)) if m else None
wg_aktu=collections.defaultdict(list)
for r in pelne:
    if r['artykul_id'] and r['nazwa_aktu']: wg_aktu[r['nazwa_aktu']].append(r)
g=random.Random(3); pula={}; 
for r in wyb:
    pula[r['nr']]=r
    inne=[x for x in wg_aktu[r['nazwa_aktu']] if x['artykul_id']!=r['artykul_id']]
    n0=num(r['czlon1'])
    bliskie=[x for x in inne if n0 is not None and num(x['czlon1']) is not None and abs(num(x['czlon1'])-n0)<=30]
    for x in g.sample(bliskie, min(40,len(bliskie)))+g.sample(inne, min(40,len(inne))): pula[x['nr']]=x
    same=[x for x in wg_aktu[r['nazwa_aktu']] if x['artykul_id']==r['artykul_id'] and x['nr']!=r['nr']]
    for x in g.sample(same, min(5,len(same))): pula[x['nr']]=x
for x in g.sample([p for p in pelne if p['nazwa_aktu']], 1000): pula[x['nr']]=x
pula=list(pula.values())
for x in pula:
    x['et_C']=f"{x['et_N']} · {x['tytul_jednostki']} · {x['teza']}" if x['tytul_jednostki'] else x['et_A']
tok=AutoTokenizer.from_pretrained(MODEL)
o=ort.SessionOptions(); o.intra_op_num_threads=12; o.inter_op_num_threads=1
s=ort.InferenceSession(MODEL+'/onnx/model.onnx', o, providers=['CPUExecutionProvider'])
def emb(teksty, wsad=32):
    out=np.empty((len(teksty),1024),dtype=np.float32); kol=sorted(range(len(teksty)), key=lambda i: len(teksty[i]))
    for p in range(0,len(kol),wsad):
        idx=kol[p:p+wsad]
        b=tok([teksty[i] for i in idx], padding=True, truncation=True, max_length=128, return_tensors='np')
        e=s.run(['sentence_embedding'],{'input_ids':b['input_ids'],'attention_mask':b['attention_mask']})[0]
        e=e/np.linalg.norm(e,axis=1,keepdims=True)
        for m,i in enumerate(idx): out[i]=e[m]
    return out
warianty=['teza','et_A','et_B','et_C']
D={k: emb([x[k] for x in pula]) for k in warianty}
zap={'tytul':[r['tytul_jednostki'] for r in wyb],
     'adres_nazwa':[f"{r['czlon1']} {r['nazwa_aktu']}" for r in wyb],
     'adres_skrot':[f"{r['czlon1']} {skr.get(r['eli'], r['nazwa_aktu'])}" for r in wyb]}
Q={k: emb(v) for k,v in zap.items()}
wyn={'pula':len(pula),'rozpraszaczy_z_tego_samego_aktu':sum(1 for x in pula if any(x['nazwa_aktu']==r['nazwa_aktu'] and x['artykul_id']!=r['artykul_id'] for r in wyb))}
idx={x['nr']:i for i,x in enumerate(pula)}
for zk in Q:
    for k in warianty:
        rangi=[]; cos=[]
        for i,r in enumerate(wyb):
            sc=D[k]@Q[zk][i]; order=np.argsort(-sc)
            rangi.append(next(p+1 for p,j in enumerate(order) if pula[j]['artykul_id']==r['artykul_id']))
            cos.append(float(sc[idx[r['nr']]]))
        wyn[f'{zk}:{k}']={'cos_sr':round(statistics.mean(cos),3),'traf@1':sum(v==1 for v in rangi),'traf@5':sum(v<=5 for v in rangi),'traf@10':sum(v<=10 for v in rangi),'MRR':round(statistics.mean(1/v for v in rangi),3),'mediana_rangi':statistics.median(rangi)}
print(json.dumps(wyn,ensure_ascii=False,indent=1))
print([z for z in zap['adres_skrot']][:10])
json.dump(wyn,open(T+'pomiar_trudny.json','w'),ensure_ascii=False,indent=1)

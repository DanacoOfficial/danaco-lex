import json, random, statistics, collections
import numpy as np, onnxruntime as ort
from transformers import AutoTokenizer
T='/tmp/tezy_wektor/'; MODEL='/danaco/programy/modele/embedder'
w=[json.loads(l) for l in open(T+'etykiety_probka.jsonl')]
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
rnd=random.Random(15092026)
kand=[r for r in w if r['tytul_jednostki'] and r['tytul_jednostki'].lower()!='uchylony' and len(r['tytul_jednostki'])>=12 and r['nazwa_aktu']]
kwota={'autoteza-ai-baza':17,'autoteza-gpu':5,'autoteza-pan-paragraf':8}
rnd.shuffle(kand); wyb=[]; uzyte=set()
for r in kand:
    if kwota.get(r['zrodlo'],0)>0 and r['artykul_id'] not in uzyte:
        wyb.append(r); uzyte.add(r['artykul_id']); kwota[r['zrodlo']]-=1
assert len(wyb)==30, len(wyb)
# pula rozpraszaczy: 400 losowych tez z próby (inne teksty), plus 30 wybranych
reszta=[r for r in w if r['nr'] not in {x['nr'] for x in wyb} and r['nazwa_aktu']]
pula=wyb+random.Random(1).sample(reszta,400)
Q=emb([r['tytul_jednostki'] for r in wyb])
QA=emb([f"{r['czlon1']} {r['nazwa_aktu']}" for r in wyb])
D={k: emb([r[k] for r in pula]) for k in ['teza','et_A','et_B']}
P=emb([r['etykieta_przepisu'] for r in wyb]); N=emb([r['et_N'] for r in wyb])
wiersze=[]
for i,r in enumerate(wyb):
    c={k: float(Q[i]@D[k][i]) for k in D}; c['N']=float(Q[i]@N[i]); c['P']=float(Q[i]@P[i])
    ca={k: float(QA[i]@D[k][i]) for k in D}
    rangi={}; rangi_adr={}
    for k in D:
        for nazwa,qv,cel in (('tytul',Q[i],rangi),('adres',QA[i],rangi_adr)):
            sc=D[k]@qv; order=np.argsort(-sc)
            cel[k]=next(pos+1 for pos,j in enumerate(order) if pula[j]['artykul_id']==r['artykul_id'])
    wiersze.append({'zrodlo':r['zrodlo'],'norma':r['norma'],'etykieta_B':r['et_B'][:160],'zapytanie':r['tytul_jednostki'],
        'cos_teza':round(c['teza'],3),'cos_A':round(c['et_A'],3),'cos_B':round(c['et_B'],3),'cos_norma_akt':round(c['N'],3),'cos_etykieta_przepisu':round(c['P'],3),
        'adr_cos_teza':round(ca['teza'],3),'adr_cos_A':round(ca['et_A'],3),'adr_cos_B':round(ca['et_B'],3),
        'ranga_tytul':rangi,'ranga_adres':rangi_adr})
json.dump(wiersze,open(T+'pomiar30.json','w'),ensure_ascii=False,indent=1)
def sr(k): v=[x[k] for x in wiersze]; return round(statistics.mean(v),3), round(statistics.median(v),3)
pods={k: sr(k) for k in ['cos_teza','cos_A','cos_B','cos_norma_akt','cos_etykieta_przepisu','adr_cos_teza','adr_cos_A','adr_cos_B']}
pods['A>teza']=sum(x['cos_A']>x['cos_teza'] for x in wiersze); pods['B>teza']=sum(x['cos_B']>x['cos_teza'] for x in wiersze); pods['B>A']=sum(x['cos_B']>x['cos_A'] for x in wiersze)
pods['adr_A>teza']=sum(x['adr_cos_A']>x['adr_cos_teza'] for x in wiersze); pods['adr_B>teza']=sum(x['adr_cos_B']>x['adr_cos_teza'] for x in wiersze)
pods['delta_A_minus_teza_sr']=round(statistics.mean(x['cos_A']-x['cos_teza'] for x in wiersze),3)
pods['delta_B_minus_teza_sr']=round(statistics.mean(x['cos_B']-x['cos_teza'] for x in wiersze),3)
for tryb in ['ranga_tytul','ranga_adres']:
    for k in ['teza','et_A','et_B']:
        rr=[x[tryb][k] for x in wiersze]
        pods[f'{tryb}:{k}']={'traf@1':sum(v==1 for v in rr),'traf@5':sum(v<=5 for v in rr),'traf@10':sum(v<=10 for v in rr),'MRR':round(statistics.mean(1/v for v in rr),3),'mediana_rangi':statistics.median(rr)}
pods['pula']=len(pula)
print(json.dumps(pods,ensure_ascii=False,indent=1))
for x in wiersze:
    print(f"{x['cos_teza']:.3f} {x['cos_A']:.3f} {x['cos_B']:.3f} | adr {x['adr_cos_teza']:.3f} {x['adr_cos_A']:.3f} | r_t {x['ranga_tytul']} | q='{x['zapytanie'][:60]}' | {x['etykieta_B'][:90]}")

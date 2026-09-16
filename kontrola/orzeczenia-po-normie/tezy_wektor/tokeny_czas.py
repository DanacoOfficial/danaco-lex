import json, time, random, statistics, os, sys
import numpy as np, onnxruntime as ort
from transformers import AutoTokenizer
T='/tmp/tezy_wektor/'; MODEL='/danaco/programy/modele/embedder'
w=[json.loads(l) for l in open(T+'etykiety_probka.jsonl')]
tok=AutoTokenizer.from_pretrained(MODEL)
def n(s): return len(tok(s, add_special_tokens=True)['input_ids'])
wyn={}
for zr in ['autoteza-ai-baza','autoteza-gpu','autoteza-pan-paragraf','RAZEM']:
    x=[r for r in w if zr=='RAZEM' or r['zrodlo']==zr]
    A=[n(r['et_A']) for r in x]; B=[n(r['et_B']) for r in x]; N=[n(r['et_N']+' · ') for r in x]; Tz=[n(r['teza']) for r in x]
    zn=[len(r['et_A']) for r in x]
    q=lambda v,p: sorted(v)[int(p*(len(v)-1))]
    wyn[zr]={'n':len(x),'znakow_A_sr':round(statistics.mean(zn)),'tokeny_A_sr_bez_ciecia':round(statistics.mean(A),1),'tokeny_A_mediana':q(A,.5),'tokeny_A_p90':q(A,.9),
      'tokeny_A_sr_w_oknie128':round(statistics.mean(min(a,128) for a in A),1),'udzial_A_ucietych_128':round(sum(a>128 for a in A)/len(A),3),
      'tokeny_B_sr':round(statistics.mean(B),1),'tokeny_B_max':max(B),'udzial_B_ucietych_128':round(sum(b>128 for b in B)/len(B),3),
      'tokeny_prefiksu_norma_akt_sr':round(statistics.mean(N),1),'tokeny_prefiksu_p90':q(N,.9),
      'tokeny_tezy_sr':round(statistics.mean(Tz),1),'znakow_na_token_teza':round(sum(len(r['teza']) for r in x)/sum(Tz),2),
      'teza_miesci_sie_cala_w_A_128':round(sum(a<=128 for a in A)/len(A),3)}
print(json.dumps(wyn,ensure_ascii=False,indent=1))
json.dump(wyn,open(T+'tokeny.json','w'),ensure_ascii=False,indent=1)

# ---- czas na 200 prawdziwych etykietach A (okno 128)
rnd=random.Random(2026); probka=rnd.sample(w,232); rozgrzewka=[r['et_A'] for r in probka[:32]]; etyk=[r['et_A'] for r in probka[32:]]
json.dump([r['nr'] for r in probka[32:]], open(T+'czas_200_nr.json','w'))
def licz(sesja, teksty, wsad=32):
    kol=sorted(range(len(teksty)), key=lambda i: len(teksty[i])); out=np.empty((len(teksty),1024),dtype=np.float32)
    for p in range(0,len(kol),wsad):
        idx=kol[p:p+wsad]
        b=tok([teksty[i] for i in idx], padding=True, truncation=True, max_length=128, return_tensors='np')
        e=sesja.run(['sentence_embedding'],{'input_ids':b['input_ids'],'attention_mask':b['attention_mask']})[0]
        e=e/np.linalg.norm(e,axis=1,keepdims=True)
        for m,i in enumerate(idx): out[i]=e[m]
    return out
czasy={}
for watki in [int(a) for a in sys.argv[1:]] or [12]:
    o=ort.SessionOptions(); o.intra_op_num_threads=watki; o.inter_op_num_threads=1
    s=ort.InferenceSession(MODEL+'/onnx/model.onnx', o, providers=['CPUExecutionProvider'])
    licz(s, rozgrzewka)
    pom=[]
    for _ in range(2):
        t=time.perf_counter(); v=licz(s, etyk); pom.append(time.perf_counter()-t)
    czasy[watki]={'sekund_na_200':[round(p,2) for p in pom],'etykiet_na_s':round(200/min(pom),1),'load1':os.getloadavg()[0]}
    print(watki, czasy[watki], flush=True)
np.save(T+'wektory_200_A.npy', v)
json.dump(czasy,open(T+'czas.json','w'),indent=1)

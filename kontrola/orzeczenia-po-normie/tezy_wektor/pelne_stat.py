import json, collections, statistics, time
from transformers import AutoTokenizer
T='/tmp/tezy_wektor/'
w=[json.loads(l) for l in open(T+'etykiety_pelne.jsonl')]
tok=AutoTokenizer.from_pretrained('/danaco/programy/modele/embedder')
t=time.time()
def dl(teksty):
    out=[]
    for p in range(0,len(teksty),5000):
        out+= [len(x) for x in tok(teksty[p:p+5000], add_special_tokens=True)['input_ids']]
    return out
A=dl([r['et_A'] for r in w]); B=dl([r['et_B'] for r in w]); Tz=dl([r['teza'] for r in w]); N=dl([r['et_N']+' · ' for r in w])
q=lambda v,p: sorted(v)[int(p*(len(v)-1))]
wyn={'n':len(w),'tokenizacja_s':round(time.time()-t,1),
 'A_tokeny_sr':round(statistics.mean(A),1),'A_mediana':q(A,.5),'A_p90':q(A,.9),'A_sr_w_oknie_128':round(statistics.mean(min(a,128) for a in A),1),'A_ucietych_128':sum(a>128 for a in A),
 'B_tokeny_sr':round(statistics.mean(B),1),'B_max':max(B),'B_ucietych_128':sum(b>128 for b in B),
 'teza_tokeny_sr':round(statistics.mean(Tz),1),'prefiks_tokeny_sr':round(statistics.mean(N),1),'prefiks_p99':q(N,.99),
 'A_znaki_sr':round(statistics.mean(len(r['et_A']) for r in w)),'B_znaki_sr':round(statistics.mean(len(r['et_B']) for r in w)),'B_znaki_max':max(len(r['et_B']) for r in w),
 'prefiks_znaki_sr':round(statistics.mean(len(r['et_N']) for r in w)),'prefiks_znaki_max':max(len(r['et_N']) for r in w),
 'prefiks_ponad_150_zn':sum(len(r['et_N'])>150 for r in w)}
art=collections.Counter(r['artykul_id'] for r in w if r['artykul_id'])
wyn['roznych_artykulow']=len(art)
wyn['top10_artykulow']=[(next(x['etykieta_przepisu'] or (x['czlon1']+' · '+str(x['nazwa_aktu'])) for x in w if x['artykul_id']==a)[:70],c) for a,c in art.most_common(10)]
wyn['artykulow_z_1_teza']=sum(c==1 for c in art.values())
wyn['identycznych_etykiet_A']=len(w)-len(set(r['et_A'] for r in w))
wyn['identycznych_etykiet_B']=len(w)-len(set(r['et_B'] for r in w))
wyn['zlozonych_norm']=sum(1 for r in w if any(s in r['norma'] for s in [' w zw',' oraz ',' i art',', art',';']))
wyn['czlon1_z_utraconym_indeksem_gornym_3989_4241_itp']=sum(1 for r in w if __import__('re').search(r'art\. (398[0-9]{1,2}|4241|5051|4798|3701|1161|4778|4799)\b', r['czlon1']))
print(json.dumps(wyn,ensure_ascii=False,indent=1))
json.dump(wyn,open(T+'pelne_stat.json','w'),ensure_ascii=False,indent=1)

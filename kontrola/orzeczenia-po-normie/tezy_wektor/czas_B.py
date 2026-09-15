import json, time, random, os
import numpy as np, onnxruntime as ort
from transformers import AutoTokenizer
T='/tmp/tezy_wektor/'; MODEL='/danaco/programy/modele/embedder'
w=[json.loads(l) for l in open(T+'etykiety_probka.jsonl')]
tok=AutoTokenizer.from_pretrained(MODEL)
rnd=random.Random(2026); probka=rnd.sample(w,232)
o=ort.SessionOptions(); o.intra_op_num_threads=12; o.inter_op_num_threads=1
s=ort.InferenceSession(MODEL+'/onnx/model.onnx', o, providers=['CPUExecutionProvider'])
def licz(teksty, wsad=32):
    kol=sorted(range(len(teksty)), key=lambda i: len(teksty[i]))
    for p in range(0,len(kol),wsad):
        idx=kol[p:p+wsad]
        b=tok([teksty[i] for i in idx], padding=True, truncation=True, max_length=128, return_tensors='np')
        s.run(['sentence_embedding'],{'input_ids':b['input_ids'],'attention_mask':b['attention_mask']})
licz([r['et_B'] for r in probka[:32]])
for wariant in ['et_B','et_A','teza']:
    et=[r[wariant] for r in probka[32:]]
    t=time.perf_counter(); licz(et); d=time.perf_counter()-t
    print(wariant, round(d,2), 's/200 →', round(200/d,1), 'et/s, load1', os.getloadavg()[0], flush=True)

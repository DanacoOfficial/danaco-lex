import collections
import os
import pickle
import random
import re

SKLAD="/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity"
W=re.compile(r"[a-ząćęłńóśźż]{3,}")
pliki=[]
for k,_,f in os.walk(SKLAD):
    for n in f:
        if n.endswith(".txt"): pliki.append(os.path.join(k,n))
random.seed(7); prob=random.sample(pliki,min(25000,len(pliki)))
c=collections.Counter()
for p in prob:
    try: c.update(W.findall(open(p,encoding="utf-8",errors="replace").read(200000).lower()))
    except Exception: pass
# slowo uznane za polskie, gdy wystapilo w co najmniej 5 roznych probach korpusu
slow={w for w,n in c.items() if n>=12}
print("plikow w skladzie:",len(pliki),"proba:",len(prob),"slow w slowniku:",len(slow))
pickle.dump(slow,open("slownik.pkl","wb"))

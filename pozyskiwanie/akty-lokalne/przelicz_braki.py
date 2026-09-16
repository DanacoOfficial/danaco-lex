"""Przeliczenie strony skladu: deklaracje z wykazow, stan z katalogow tu i teraz."""
from pathlib import Path
K=Path('/danaco/projekty/danaco-lex'); S=K/'zrodla/00-tekst-jednolity/DzUrzWoj'
dekl={}
for f in (K/'kontrola/prawo-miejscowe-braki-przeliczone.tsv', K/'dzienniki/prawo-miejscowe-braki.tsv'):
    if not f.exists(): continue
    for w in f.read_text().splitlines()[1:]:
        c=w.split('\t')
        if len(c)<5 or not c[1].isdigit(): continue
        d=int(c[2])
        if d>0: dekl[(c[0],c[1])]=max(dekl.get((c[0],c[1]),0),d)
wiersze=[]
for (woj,rok),d in dekl.items():
    kat=S/woj/rok
    mam=sum(1 for _ in kat.glob('*.txt')) if kat.is_dir() else 0
    if d-mam>0: wiersze.append((woj,rok,d,mam,d-mam))
wiersze.sort(key=lambda x:-x[4])
out=K/'dzienniki/prawo-miejscowe-braki-swieze.tsv'
with out.open('w') as f:
    f.write("wojewodztwo\trok\tdeklarowane\tw_skladzie\tbrak\tuwaga\n")
    for w in wiersze: f.write("\t".join(map(str,w))+"\tprzeliczone-skladem\n")
print("rocznikow z brakiem:",len(wiersze),"brakuje:",sum(w[4] for w in wiersze))
for w in wiersze[:10]: print(f"  {w[0]:20} {w[1]} brak {w[4]:6d} z {w[2]:6d}")

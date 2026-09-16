import json, subprocess, collections, re
p='/danaco/projekty/danaco-lex/zrodla/04-tezy/autotezy_ai.0001.jsonl.zst'
proc=subprocess.Popen(['zstd','-dc',p],stdout=subprocess.PIPE)
n=0; norma=0; st=collections.Counter(); zr=collections.Counter(); forma=collections.Counter(); orz=set(); dl=[]
for l in proc.stdout:
    d=json.loads(l); n+=1
    if d.get('norma'): norma+=1
    st[d.get('status')]+=1; zr[d.get('zrodlo')]+=1; orz.add(d.get('danaco_id'))
    nm=d.get('norma') or ''
    if re.search(r'\b(k\.c\.|k\.p\.c\.|k\.k\.|k\.p\.k\.|k\.p\.a\.|k\.p\.)', nm): forma['skrot-kropkowy']+=1
    elif re.search(r'\b[A-Z][A-Za-z]{1,6}\b\s*$', nm): forma['skrot-wielkie']+=1
    elif re.search(r'[Uu]staw|[Kk]odeks|[Rr]ozporz', nm): forma['nazwa-opisowa']+=1
    elif nm: forma['inna']+=1
    dl.append(len(d.get('teza') or ''))
dl.sort()
print(json.dumps({"wierszy":n,"z_norma":norma,"orzeczen":len(orz),"status":st.most_common(),"zrodlo":zr.most_common(),"forma_normy":forma.most_common(),"mediana_dl_tezy":dl[len(dl)//2]},ensure_ascii=False))

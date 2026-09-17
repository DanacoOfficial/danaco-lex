import json, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
B='/danaco/projekty/danaco-lex/'
reg=json.load(open(B+'zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json'))
akty=[json.loads(l) for l in open(B+'katalogowanie/ocr-akty/paczki/paczka-10.jsonl')]
plan={}
for a in akty:
    names=[]
    for t in reg.get(a['eli'],{}).get('texts',[]):
        if t['type']=='O' and t['fileName'] not in names: names.append(t['fileName'])
    plan[a['eli']]=names
json.dump(plan,open('plan.json','w'),ensure_ascii=False,indent=0)
def get(url):
    r=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=120)
    return r.read()
def job(eli):
    names=plan[eli]
    if not names: return eli,'brak pliku O w rejestrze'
    rok,poz=eli.split('/')[1:]
    n=names[0]; stem=n[:-4] if n.lower().endswith('.pdf') else n
    out=f'{B}zrodla/01-akty-prawne/eli-O-przed2002/DU/{rok}/{stem}.pdf'
    if os.path.exists(out): return eli,'ok'
    os.makedirs(os.path.dirname(out),exist_ok=True)
    err=''
    for i in range(8):
        for base in ('https://api.sejm.gov.pl/eli','https://eli.gov.pl/api'):
            try:
                d=get(f'{base}/acts/DU/{rok}/{poz}/text/O/{n}')
                if d[:4]==b'%PDF':
                    open(out+'.part','wb').write(d); os.replace(out+'.part',out); return eli,'ok'
                err=f'nie-PDF {len(d)} B z {base}'
            except Exception as e: err=f'{base}: {e}'
        time.sleep(2+3*i)
    return eli,err
with ThreadPoolExecutor(4) as ex:
    res=dict(ex.map(job,plan))
json.dump(res,open('pobranie.json','w'),ensure_ascii=False,indent=0)
from collections import Counter; print(Counter(v if v=='ok' else 'blad' for v in res.values()))
print({k:v for k,v in res.items() if v!='ok'})

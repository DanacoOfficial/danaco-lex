import json,os,time,urllib.request,concurrent.futures as cf,sys
B='/danaco/projekty/danaco-lex/'
akty=[json.loads(l) for l in open(B+'katalogowanie/ocr-akty/paczki/paczka-07.jsonl')]
rej=json.load(open(B+'zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json'))
plan=[]
for a in akty:
    r=rej.get(a['eli'],{})
    names=[]
    for t in r.get('texts',[]):
        if t.get('type')=='O' and t['fileName'] not in names: names.append(t['fileName'])
    plan.append({'eli':a['eli'],'rok':a['rok'],'poz':a['pozycja'],'pliki':names})
json.dump(plan,open('plan.json','w'),ensure_ascii=False,indent=0)
def get(p):
    if not p['pliki']: return p['eli'],None,'brak pliku O w rejestrze'
    n=p['pliki'][0]
    base=n[:-4] if n.lower().endswith('.pdf') else n
    out=f"{B}zrodla/01-akty-prawne/eli-O-przed2002/DU/{p['rok']}/{base}.pdf"
    if os.path.exists(out) and os.path.getsize(out)>0: return p['eli'],out,'istnial'
    os.makedirs(os.path.dirname(out),exist_ok=True)
    err=''
    for i in range(8):
        for host in ('https://api.sejm.gov.pl/eli','https://eli.gov.pl/api'):
            url=f"{host}/acts/DU/{p['rok']}/{p['poz']}/text/O/{n}"
            try:
                d=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=120).read()
                if d[:4]==b'%PDF':
                    open(out+'.part','wb').write(d); os.replace(out+'.part',out); return p['eli'],out,'pobrano'
                err=f'nie-PDF {len(d)} B z {host}'
            except Exception as e: err=f'{host}: {e}'
        time.sleep(3*(i+1))
    return p['eli'],None,err
with cf.ThreadPoolExecutor(4) as ex, open('pobieranie.log','w') as log:
    for r in ex.map(get,plan): print(*r,sep='\t',file=log,flush=True)

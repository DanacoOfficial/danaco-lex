import json,os,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
P='/danaco/projekty/danaco-lex/'
reg=json.load(open(P+'zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json'))
akty=[json.loads(l) for l in open(P+'katalogowanie/ocr-akty/paczki/paczka-04.jsonl')]
plan=[]
for a in akty:
    r=reg.get(a['eli'],{})
    names=sorted({t['fileName'] for t in r.get('texts',[]) if t.get('type')=='O'})
    a['pliki']=names; plan.append(a)
json.dump(plan,open('plan.json','w'),ensure_ascii=False)
del reg
def get(a,name):
    out=f"{P}zrodla/01-akty-prawne/eli-O-przed2002/DU/{a['rok']}/{name}"
    if not out.endswith('.pdf'): out+='.pdf'
    if os.path.exists(out): return a['eli'],name,'jest'
    os.makedirs(os.path.dirname(out),exist_ok=True)
    for i in range(8):
        for base in ('https://api.sejm.gov.pl/eli','https://eli.gov.pl/api'):
            url=f"{base}/acts/DU/{a['rok']}/{a['pozycja']}/text/O/{name}"
            part=out+'.part'
            rc=subprocess.run(['curl','-sS','-L','--max-time','180','-o',part,url],capture_output=True).returncode
            if rc==0 and os.path.exists(part) and os.path.getsize(part)>10000 and open(part,'rb').read(4)==b'%PDF':
                os.replace(part,out); return a['eli'],name,'ok'
            if os.path.exists(part): os.remove(part)
        time.sleep(2+3*i)
    return a['eli'],name,'blad'
jobs=[]
with ThreadPoolExecutor(4) as ex:
    for a in plan:
        if a['pliki']: jobs.append(ex.submit(get,a,a['pliki'][0]))
    with open('pobieranie.log','a') as log:
        for j in jobs: print(*j.result(),sep='\t',file=log,flush=True)

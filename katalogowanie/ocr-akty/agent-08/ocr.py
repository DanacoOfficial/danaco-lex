import json, os, re, subprocess, sys, time, urllib.request, shutil, statistics
from concurrent.futures import ThreadPoolExecutor
P='/danaco/projekty/danaco-lex/'; A=P+'katalogowanie/ocr-akty/agent-08/'; B=P+'.narzedzia/ocr/env/bin/'
os.environ['OMP_THREAD_LIMIT']='1'
PDF=P+'zrodla/01-akty-prawne/eli-O-przed2002/'; TXT=P+'zrodla/01-akty-prawne/eli-O-ocr/'
PSM=os.environ.get('PSM','1')
def log(*a):
    with open(A+'dziennik.log','a') as f: print(time.strftime('%H:%M:%S'),*a,file=f,flush=True)
akty=[json.loads(l) for l in open(P+'katalogowanie/ocr-akty/paczki/paczka-08.jsonl')]
rej=json.load(open(P+'zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json'))
for a in akty:
    t=rej.get(a['eli'],{}).get('texts') or []
    a['nazwa']=next((re.sub(r'\.pdf$','',x['fileName']) for x in t if x.get('type')=='O'),None)
del rej
import ast
PRZED={}
if os.path.exists(A+'dziennik.log'):
    for l in open(A+'dziennik.log'):
        if "{'eli'" in l:
            d=ast.literal_eval(l[9:].strip())
            if d['metoda']!='blad': PRZED[d['eli']]=d
SL=set(open(A+'slowa.txt').read().split('\n'))
WRE=re.compile(r'[a-zA-ZąćęłńóśźżĄĆĘŁŃÓŚŹŻ]{2,}')
def udzial(t):
    ws=WRE.findall(t)
    if not ws: return 0.0
    ok=0
    for w in ws:
        w=w.lower()
        if w in SL or (w.startswith('nie') and w[3:] in SL): ok+=1
    return ok/len(ws)
def atom(path,data,mode='w'):
    os.makedirs(os.path.dirname(path),exist_ok=True)
    with open(path+'.part',mode) as f: f.write(data)
    os.replace(path+'.part',path)
def pobierz(a):
    if not a['nazwa']: return 'brak pliku O w rejestrze'
    dst=f"{PDF}DU/{a['rok']}/{a['nazwa']}.pdf"; a['pdf']=dst
    if os.path.exists(dst): return None
    err=''
    for i in range(8):
        for base in ('https://api.sejm.gov.pl/eli','https://eli.gov.pl/api'):
            u=f"{base}/acts/DU/{a['rok']}/{a['pozycja']}/text/O/{a['nazwa']}"
            try:
                d=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=120).read()
                if d[:4]==b'%PDF': atom(dst,d,'wb'); return None
                err=f'{base}: nie PDF ({len(d)} B)'
            except Exception as e: err=f'{base}: {e}'
        time.sleep(3*(i+1))
    return 'pobieranie: '+err
def strony(pdf):
    o=subprocess.run([B+'pdfinfo',pdf],capture_output=True,text=True).stdout
    m=re.search(r'Pages:\s+(\d+)',o); return int(m.group(1)) if m else 0
def ocr_strona(pdf,n,tmp,psm):
    base=f'{tmp}/s{n}'
    subprocess.run([B+'pdftoppm','-r','300','-gray','-f',str(n),'-l',str(n),'-png','-singlefile',pdf,base],check=True,capture_output=True)
    t=subprocess.run([B+'tesseract',base+'.png','-','-l','pol','--psm',psm],capture_output=True,text=True).stdout
    os.remove(base+'.png'); return t
def przetworz(a):
    w=dict(eli=a['eli'],plik_pdf=a.get('pdf',''),stron=0,metoda='blad',udzial_slownika='',znakow=0,powod=a.get('powod',''))
    if a.get('powod'): return w
    pdf=a['pdf']; n=strony(pdf); w['stron']=n
    out=f"{TXT}DU/{a['rok']}/{a['nazwa']}.txt"
    if a['eli'] in PRZED and os.path.exists(out):
        w=PRZED[a['eli']]; tekst=open(out).read()
        pust=sum(1 for s in tekst.rstrip('\f').split('\f') if len(s.strip())<30)
        w['powod']='; '.join([x for x in w['powod'].split('; ') if x and not x.startswith('stron bez')]+([f'stron bez tekstu: {pust}'] if pust else []))
        return w
    try:
        tl=subprocess.run([B+'pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
        u=udzial(tl)
        if len(WRE.findall(tl))>=20 and u>=0.80:
            tekst=tl; w['metoda']='warstwa-tekstowa'
        else:
            tmp=A+'tmp/'+a['eli'].replace('/','_'); os.makedirs(tmp,exist_ok=True)
            tekst='\f'.join(ocr_strona(pdf,i,tmp,PSM) for i in range(1,n+1))
            shutil.rmtree(tmp,ignore_errors=True); w['metoda']='ocr'
            if tl.strip(): w['powod']=f'warstwa tekstowa odrzucona (udzial {u:.2f})'
        atom(out,tekst)
        pust=sum(1 for s in tekst.rstrip('\f').split('\f') if len(s.strip())<30)
        w.update(udzial_slownika=f'{udzial(tekst):.3f}',znakow=len(tekst))
        if pust: w['powod']=(w['powod']+'; ' if w['powod'] else '')+f'stron bez tekstu: {pust}'
    except Exception as e:
        w['metoda']='blad'; w['powod']=f'{type(e).__name__}: {e}'
    log(w); return w
if __name__=='__main__':
    t0=time.time()
    with ThreadPoolExecutor(4) as ex:
        for a,r in zip(akty,ex.map(pobierz,akty)):
            if r: a['powod']=r; log('BLAD',a['eli'],r)
    log('pobieranie zakonczone',round(time.time()-t0))
    with ThreadPoolExecutor(2) as ex: wyn=list(ex.map(przetworz,akty))
    K=['eli','plik_pdf','stron','metoda','udzial_slownika','znakow','powod']
    atom(A+'wykaz.tsv','\t'.join(K)+'\n'+''.join('\t'.join(str(w[k]).replace('\t',' ') for k in K)+'\n' for w in wyn))
    log('koniec',round(time.time()-t0))

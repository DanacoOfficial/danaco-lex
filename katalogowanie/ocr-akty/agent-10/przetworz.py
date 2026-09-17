import json, os, re, subprocess, shutil, statistics, time
from concurrent.futures import ThreadPoolExecutor
B='/danaco/projekty/danaco-lex/'; E=B+'.narzedzia/ocr/env/bin/'
DIC='/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/pl_PL.dic'
S=set(l.split('/')[0].strip().lower() for l in open(DIC,encoding='utf-8',errors='ignore'))
plan=json.load(open('plan.json'))
MOJ=set('∏´Ê˝àæñÿ¿ì³¥œŸ'); PL=set('ąęłżźćńśóĄĘŁŻŹĆŃŚ')
def fix(ch):
    try: return ch.encode('mac_roman').decode('mac_latin2')
    except Exception: return ch
def score(t):
    w=re.findall(r'[^\W\d_]{2,}',t)
    if not w: return 0.0,0
    return sum(x.lower() in S for x in w)/len(w), len(w)
ENV=dict(os.environ,OMP_THREAD_LIMIT='1')
def run(c): return subprocess.run(c,capture_output=True,text=True,timeout=3600,env=ENV).stdout
def pages(pdf):
    m=re.search(r'Pages:\s+(\d+)',run([E+'pdfinfo',pdf])); return int(m.group(1)) if m else 0
def warstwa(pdf,n):
    ps=[run([E+'pdftotext','-f',str(i),'-l',str(i),pdf,'-']) for i in range(1,n+1)]
    t='\f'.join(ps)
    moj=sum(c in MOJ for c in t); pl=sum(c in PL for c in t)
    if moj>pl: ps=[''.join(fix(c) for c in p) for p in ps]; kod='mac-ce-odwrocone'
    else: kod='utf8'
    return ps,kod
def ocr(pdf,n,tmp,psm='1',only=None):
    os.makedirs(tmp,exist_ok=True); out=[]
    for i in (only or range(1,n+1)):
        base=f'{tmp}/s{i}'
        subprocess.run([E+'pdftoppm','-r','300','-gray','-png','-f',str(i),'-l',str(i),'-singlefile',pdf,base],check=True)
        out.append(run([E+'tesseract',base+'.png','-','-l','pol','--psm',psm])); os.remove(base+'.png')
    return out
def job(eli):
    rok=eli.split('/')[1]; names=plan[eli]
    stem=names[0][:-4]; pdf=f'{B}zrodla/01-akty-prawne/eli-O-przed2002/DU/{rok}/{stem}.pdf'
    outp=f'{B}zrodla/01-akty-prawne/eli-O-ocr/DU/{rok}/{stem}.txt'
    try:
        n=pages(pdf); ps,kod=warstwa(pdf,n); t='\f'.join(ps); sc,nw=score(t)
        if os.path.exists(f'wiersze/{stem}.json'): return json.load(open(f'wiersze/{stem}.json'))
        if sc<0.80 and os.path.exists(outp):
            ps=open(outp).read().split('\f'); t='\f'.join(ps); scw=sc; sc,nw=score(t); met='ocr'; pow=f'warstwa {scw:.2f}; ocr psm1/3 (wznowienie, wybor nieodtworzony)'
        elif sc>=0.80 and nw>=20:
            met='warstwa-tekstowa'; pow=kod
        else:
            tmp=f'tmp/{stem}'; pow=f'warstwa {sc:.2f}; psm1'
            ps=ocr(pdf,n,tmp); met='ocr'
            if n>=3:
                s1=score('\n'.join(ps[:3]))[0]; p3=ocr(pdf,n,tmp,'3',[1,2,3]); s3=score('\n'.join(p3))[0]
                if s3>s1+0.02: ps=p3+ocr(pdf,n,tmp,'3',range(4,n+1)); pow=f'warstwa {sc:.2f}; psm3 ({s3:.2f}>{s1:.2f})'
            shutil.rmtree(tmp,ignore_errors=True)
            t='\f'.join(ps); sc,nw=score(t)
        empty=sum(len(p.strip())<50 for p in ps)
        if empty: pow+=f'; puste strony {empty}'
        os.makedirs(os.path.dirname(outp),exist_ok=True)
        open(outp+'.part','w').write(t); os.replace(outp+'.part',outp)
        if len(names)>1: pow+=f'; czesci {len(names)} (ten sam plik)'
        r=[eli,pdf,n,met,f'{sc:.4f}',len(t),pow]; json.dump(r,open(f'wiersze/{stem}.json','w')); return r
    except Exception as e:
        return [eli,pdf,'',"blad",'',0,repr(e)[:200]]
os.makedirs('wiersze',exist_ok=True); t0=time.time()
with ThreadPoolExecutor(2) as ex: rows=list(ex.map(job,plan))
with open('wykaz.tsv','w') as f:
    f.write('eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n')
    for r in rows: f.write('\t'.join(map(str,r))+'\n')
print('czas',round(time.time()-t0))

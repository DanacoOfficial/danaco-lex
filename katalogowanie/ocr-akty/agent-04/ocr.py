import os
os.environ['OMP_THREAD_LIMIT']='1'
import json,os,subprocess,glob,shutil,tempfile,time
from concurrent.futures import ThreadPoolExecutor
from slownik import Slownik,udzial
P='/danaco/projekty/danaco-lex/'; E=P+'.narzedzia/ocr/env/bin/'
W=P+'katalogowanie/ocr-akty/agent-04/'
sl=Slownik()
plan=json.load(open(W+'plan.json'))
def run(a):
    name=a['pliki'][0] if a['pliki'] else ''
    if not name: return [a['eli'],'',0,'blad',0,0,'brak pliku O w rejestrze']
    pdf=f"{P}zrodla/01-akty-prawne/eli-O-przed2002/DU/{a['rok']}/{name}"
    out=f"{P}zrodla/01-akty-prawne/eli-O-ocr/DU/{a['rok']}/{name[:-4]}.txt"
    os.makedirs(os.path.dirname(out),exist_ok=True)
    if not os.path.exists(pdf): return [a['eli'],pdf,0,'blad',0,0,'brak pdf']
    try:
        info=subprocess.run([E+'pdfinfo',pdf],capture_output=True,text=True).stdout
        n=int([l.split()[1] for l in info.splitlines() if l.startswith('Pages:')][0])
        tl=subprocess.run([E+'pdftotext','-layout' if False else '-q',pdf,'-'],capture_output=True,text=True).stdout
        u,nw=udzial(sl,tl)
        if nw>=20 and u>=0.80:
            text=tl; met='warstwa-tekstowa'
            pages=text.split('\f')
        else:
            td=tempfile.mkdtemp(dir=W+'tmp')
            pages=[]
            for i in range(1,n+1):
                base=f'{td}/s'
                subprocess.run([E+'pdftoppm','-r','300','-gray','-png','-f',str(i),'-l',str(i),'-singlefile',pdf,base],check=True,capture_output=True)
                r=subprocess.run([E+'tesseract',base+'.png','-','-l','pol','--psm','1'],capture_output=True,text=True)
                pages.append(r.stdout); os.remove(base+'.png')
            shutil.rmtree(td)
            text='\f'.join(pages); met='ocr'
            u,nw=udzial(sl,text)
        with open(out+'.part','w') as f: f.write(text)
        os.replace(out+'.part',out)
        empty=sum(1 for p in pages[:n] if len(p.strip())<20)
        powod=(f'warstwa tekstowa odrzucona (udzial {udzial(sl,tl)[0]:.3f}); ' if met=='ocr' else '')+f'stron bez tekstu: {empty}'
        return [a['eli'],pdf,n,met,round(u,4),len(text),powod]
    except Exception as e:
        return [a['eli'],pdf,0,'blad',0,0,repr(e)[:200]]
os.makedirs(W+'tmp',exist_ok=True)
done=set()
if os.path.exists(W+'wykaz.tsv'): done={l.split('\t')[0] for l in open(W+'wykaz.tsv')}
else: open(W+'wykaz.tsv','w').write('eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n')
plan=[a for a in plan if a['eli'] not in done]
with ThreadPoolExecutor(2) as ex, open(W+'wykaz.tsv','a') as f:
    for row in ex.map(run,plan):
        f.write('\t'.join(map(str,row))+'\n'); f.flush()

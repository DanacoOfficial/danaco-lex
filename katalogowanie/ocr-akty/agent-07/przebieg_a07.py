import os,sys,json,subprocess,time,shutil,concurrent.futures as cf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from wspolne import *
A=os.path.dirname(os.path.abspath(__file__)); PSM=sys.argv[1] if len(sys.argv)>1 else '1'
plan=json.load(open(A+'/plan.json')); slownik()
def rob(p):
    t0=time.time()
    if not p['pliki']: return [p['eli'],'',0,'blad','','','brak pliku O w rejestrze']
    base=p['pliki'][0][:-4]; pdf=f"{B}zrodla/01-akty-prawne/eli-O-przed2002/DU/{p['rok']}/{base}.pdf"
    out=f"{B}zrodla/01-akty-prawne/eli-O-ocr/DU/{p['rok']}/{base}.txt"
    if not os.path.exists(pdf): return [p['eli'],'',0,'blad','','','brak PDF (pobieranie nieudane)']
    try:
        n=stron(pdf)
        warstwa=subprocess.run([E+'pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
        u,k=udzial(warstwa)
        if k>=20 and u>=0.80:
            tekst=warstwa.rstrip('\f'); metoda='warstwa-tekstowa'; powod=f'warstwa {u:.3f}'
        else:
            tmp=f"{A}/tmp/{base}"; os.makedirs(tmp,exist_ok=True)
            strony=[ocr_strona(pdf,i,tmp,PSM) for i in range(1,n+1)]
            shutil.rmtree(tmp,ignore_errors=True)
            tekst='\f'.join(strony); metoda='ocr'
            puste=[str(i+1) for i,s in enumerate(strony) if len(s.strip())<50]
            powod=f'warstwa {u:.3f}<0.80; psm {PSM}'+(f'; puste strony: {",".join(puste)}' if puste else '')
        os.makedirs(os.path.dirname(out),exist_ok=True)
        open(out+'.part','w').write(tekst); os.replace(out+'.part',out)
        uq,_=udzial(tekst)
        return [p['eli'],pdf,n,metoda,f'{uq:.4f}',len(tekst),powod+f'; {time.time()-t0:.0f}s']
    except Exception as e:
        return [p['eli'],pdf,'','blad','','',f'{type(e).__name__}: {e}'.replace('\t',' ').replace('\n',' ')]
gotowe=set()
if os.path.exists(A+'/wykaz.tsv'):
    gotowe={l.split('\t')[0] for l in open(A+'/wykaz.tsv') if '\tblad\t' not in l}
else: open(A+'/wykaz.tsv','w').write('eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n')
with cf.ThreadPoolExecutor(2) as ex, open(A+'/wykaz.tsv','a') as w:
    for r in ex.map(rob,[p for p in plan if p['eli'] not in gotowe]): print(*r,sep='\t',file=w,flush=True)

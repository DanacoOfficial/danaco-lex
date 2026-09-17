import json,os,re,subprocess
import slownik
exec(open('przetworz.py').read().split("def job")[0].replace("S=set(","_S=set("))
S=slownik.formy(); plan=json.load(open('plan.json'))
rows=[]
for eli,names in plan.items():
    stem=names[0][:-4]; rok=eli.split('/')[1]
    pdf=f'{B}zrodla/01-akty-prawne/eli-O-przed2002/DU/{rok}/{stem}.pdf'; outp=f'{B}zrodla/01-akty-prawne/eli-O-ocr/DU/{rok}/{stem}.txt'
    old=json.load(open(f'wiersze/{stem}.json'))
    n=pages(pdf); ps,kod=warstwa(pdf,n); lt='\f'.join(ps); sl,nl=score(lt)
    ot=open(outp).read(); so,_=score(ot)
    if sl>=0.80 and nl>=20:
        t=lt; met='warstwa-tekstowa'; pow=f'{kod}; ocr dla porownania {so:.2f}'; sc=sl
        open(outp+'.part','w').write(t); os.replace(outp+'.part',outp); pp=ps
    else:
        t=ot; met='ocr'; sc=so; pp=t.split('\f')
        psm=old[6].split('; ',1)[1] if '; ' in old[6] else old[6]
        pow=f'warstwa {kod} {sl:.2f}; {psm}'
    e=sum(len(p.strip())<50 for p in pp)
    if e: pow+=f'; strony bez tekstu {e}'
    if len(names)>1: pow+=f'; czesci {len(names)} (ten sam plik)'
    rows.append([eli,pdf,n,met,f'{sc:.4f}',len(t),pow])
with open('wykaz.tsv.part','w') as f:
    f.write('eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n')
    for r in rows: f.write('\t'.join(map(str,r))+'\n')
os.replace('wykaz.tsv.part','wykaz.tsv')

import os,sys; sys.path.insert(0,os.path.dirname(__file__)); from wspolne import *
tmp=os.path.dirname(os.path.abspath(__file__))+'/tmp-psm'; os.makedirs(tmp,exist_ok=True)
P=B+'zrodla/01-akty-prawne/eli-O-przed2002/DU/'
for f,n in [('1957/D19570300.pdf',1),('1954/D19540240.pdf',1),('1961/'+sorted(os.listdir(P+'1961'))[0],1)]:
    for psm in '13':
        t=ocr_strona(P+f,n,tmp,psm); u,k=udzial(t)
        open(f'{tmp}/{f.replace("/","_")}.psm{psm}.txt','w').write(t)
        print(f,psm,round(u,3),k,len(t))

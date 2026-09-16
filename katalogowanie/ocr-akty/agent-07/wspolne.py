import re,subprocess,os
B='/danaco/projekty/danaco-lex/'; E=B+'.narzedzia/ocr/env/bin/'
SL=None
def slownik():
    global SL
    if SL is None: SL=set(open(os.path.dirname(os.path.abspath(__file__))+'/slowa.txt').read().split('\n'))
    return SL
TOK=re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+")
def udzial(t):
    s=slownik(); w=[x.lower() for x in TOK.findall(t) if len(x)>=2]
    return (sum(x in s for x in w)/len(w) if w else 0.0), len(w)
def stron(pdf):
    o=subprocess.run([E+'pdfinfo',pdf],capture_output=True,text=True).stdout
    m=re.search(r'Pages:\s+(\d+)',o); return int(m.group(1)) if m else 0
def ocr_strona(pdf,n,tmp,psm='1'):
    base=f'{tmp}/s{n}'
    subprocess.run([E+'pdftoppm','-r','300','-gray','-f',str(n),'-l',str(n),'-png','-singlefile',pdf,base],check=True,capture_output=True)
    try:
        return subprocess.run([E+'tesseract',base+'.png','-','-l','pol','--psm',psm],capture_output=True,text=True,check=True,env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout
    finally:
        os.remove(base+'.png')

import re
D='/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/'
class Slownik:
    def __init__(s):
        s.stems={}
        with open(D+'pl_PL.dic',encoding='iso8859-2') as f:
            next(f)
            for l in f:
                l=l.rstrip('\n')
                w,_,fl=l.partition('/')
                s.stems.setdefault(w,set()).update(fl)
        s.sfx={}; s.pfx={}; s.cross={}
        for l in open(D+'pl_PL.aff',encoding='iso8859-2'):
            p=l.split()
            if len(p)>=4 and p[0] in('SFX','PFX') and p[2] in('Y','N') and len(p)==4:
                s.cross[(p[0],p[1])]=p[2]=='Y'; continue
            if len(p)>=5 and p[0] in('SFX','PFX'):
                strip='' if p[2]=='0' else p[2]; add='' if p[3]=='0' else p[3]
                cond=re.compile((p[4]+'$') if p[0]=='SFX' else ('^'+p[4]))
                (s.sfx if p[0]=='SFX' else s.pfx).setdefault(add,[]).append((p[1],strip,cond))
        s.memo={}
    def _base(s,w,need=None):
        if w in s.stems and (need is None or need in s.stems[w]): return True
        for i in range(0,len(w)):
            add=w[i:]
            for fl,strip,cond in s.sfx.get(add,()):
                st=w[:i]+strip
                if st in s.stems and fl in s.stems[st] and (need is None or need in s.stems[st]) and cond.search(st): return True
        return False
    def ok(s,w):
        if w in s.memo: return s.memo[w]
        r=s._base(w) or s._base(w.lower())
        if not r:
            lw=w.lower()
            for add,rules in s.pfx.items():
                if add and lw.startswith(add):
                    for fl,strip,cond in rules:
                        if s._base(strip+lw[len(add):],fl): r=True;break
                if r:break
        s.memo[w]=r; return r
WRE=re.compile(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,}')
def udzial(sl,text):
    ws=WRE.findall(text)
    if not ws: return 0.0,0
    return sum(sl.ok(w) for w in ws)/len(ws),len(ws)

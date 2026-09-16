import re
D='/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/'
enc='iso-8859-2'
pfx={};sfx={};cross={}
for l in open(D+'pl_PL.aff',encoding=enc):
    p=l.split()
    if len(p)>=4 and p[0] in('PFX','SFX'):
        if len(p)==4 and p[3].isdigit(): cross[(p[0],p[1])]=p[2]=='Y'; continue
        strip='' if p[2]=='0' else p[2]; add=p[3].split('/')[0]; add='' if add=='0' else add
        cond=p[4] if len(p)>4 else '.'
        (pfx if p[0]=='PFX' else sfx).setdefault(p[1],[]).append((strip,add,re.compile(('^' if p[0]=='PFX' else '')+cond+('$' if p[0]=='SFX' else ''))))
out=set()
f=open(D+'pl_PL.dic',encoding=enc,errors='replace'); next(f)
for l in f:
    w,_,fl=l.strip().partition('/')
    if not w: continue
    forms=[w]
    for c in fl:
        for s,a,r in sfx.get(c,[]):
            if r.search(w) and w.endswith(s): forms.append(w[:len(w)-len(s)]+a)
    for c in fl:
        for s,a,r in pfx.get(c,[]):
            base=forms if cross.get(('PFX',c)) else [w]
            for x in base:
                if r.search(x) and x.startswith(s): out.add(a+x[len(s):])
    out.update(forms)
open('slowa.txt','w').write('\n'.join(sorted({x.lower() for x in out})))
print(len(out))

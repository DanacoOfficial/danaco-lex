import re, sys
S='/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/'
def build(out):
    sfx={}
    for l in open(S+'pl_PL.aff',encoding='iso-8859-2'):
        p=l.split()
        if len(p)>=5 and p[0]=='SFX':
            strip='' if p[2]=='0' else p[2]; add='' if p[3]=='0' else p[3].split('/')[0]
            sfx.setdefault(p[1],[]).append((strip,add,re.compile('(?:'+p[4]+')$')))
    words=set()
    for i,l in enumerate(open(S+'pl_PL.dic',encoding='iso-8859-2')):
        if i==0: continue
        w,_,fl=l.strip().partition('/')
        words.add(w.lower())
        for f in fl:
            for strip,add,cond in sfx.get(f,()):
                if cond.search(w) and w.endswith(strip):
                    words.add((w[:len(w)-len(strip)]+add).lower())
    with open(out,'w') as o: o.write('\n'.join(sorted(words)))
    print(len(words))
if __name__=='__main__': build(sys.argv[1])

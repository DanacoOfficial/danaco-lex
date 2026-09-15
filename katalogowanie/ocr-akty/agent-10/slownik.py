"""Rozwinięcie słownika hunspell pl_PL do zbioru form (małe litery), z pamięcią podręczną."""
import os, re, pickle
SL = '/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/'
CACHE = '/danaco/projekty/danaco-lex/katalogowanie/ocr-akty/agent-10/formy.pkl'

def zbuduj():
    sfx, pfx = {}, {}
    for l in open(SL + 'pl_PL.aff', encoding='iso-8859-2'):
        p = l.split()
        if len(p) >= 5 and p[0] in ('SFX', 'PFX'):
            strip = '' if p[2] == '0' else p[2]
            add = p[3].split('/')[0]
            add = '' if add == '0' else add
            cond = p[4]
            rx = re.compile((cond + '$') if p[0] == 'SFX' else ('^' + cond))
            (sfx if p[0] == 'SFX' else pfx).setdefault(p[1], []).append((strip, add, rx))
    formy = set()
    with open(SL + 'pl_PL.dic', encoding='iso-8859-2') as f:
        next(f)
        for l in f:
            w, _, fl = l.strip().partition('/')
            if not w: continue
            formy.add(w.lower())
            forms = [w]
            for c in fl:
                for strip, add, rx in sfx.get(c, []):
                    if rx.search(w) and w.endswith(strip):
                        forms.append(w[:len(w) - len(strip)] + add)
            for c in fl:
                for strip, add, rx in pfx.get(c, []):
                    for x in list(forms):
                        if rx.search(x) and x.startswith(strip):
                            formy.add((add + x[len(strip):]).lower())
            formy.update(x.lower() for x in forms)
    return formy

def formy():
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, 'rb'))
    s = zbuduj(); pickle.dump(s, open(CACHE + '.part', 'wb')); os.replace(CACHE + '.part', CACHE); return s

WRX = re.compile(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,}')
def udzial(tekst, S):
    ws = WRX.findall(tekst)
    if not ws: return 0.0, 0
    return sum(1 for w in ws if w.lower() in S) / len(ws), len(ws)

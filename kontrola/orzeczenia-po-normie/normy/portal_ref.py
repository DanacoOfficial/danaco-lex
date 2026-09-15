import json, re, glob, collections, sys, os
from multiprocessing import Pool
ids=set()
with open('/danaco/projekty/danaco-lex/zrodla/04-tezy/tezy-zebrane.jsonl') as f:
    for line in f:
        if '"portal-orzeczen"' in line[:200] or line.startswith('{"teza_id": "portal:'):
            r=json.loads(line)
            if r['pochodzenie']=='portal-orzeczen':
                ids.add(r['teza_id'].split(':',1)[1])
RE_REF=re.compile(r'<reference>(.*?)</reference>', re.S)
RE_LB=re.compile(r'<legalBasis>(.*?)</legalBasis>', re.S)
RE_TH=re.compile(r'<thesis>(.*?)</thesis>', re.S)
def work(p):
    out=[]; c=collections.Counter()
    with open(p) as f:
        for line in f:
            c['rekordow']+=1
            m=re.match(r'\{"id": "([^"]+)"', line)
            if not m: c['bez-id']+=1; continue
            pid=m.group(1)
            s_i=line.find('"szczegoly": "')
            # quick detect without full parse
            has_ref='<reference>' in line
            has_lb='<legalBasis>' in line
            has_th='<thesis>' in line
            c['z-reference']+=has_ref; c['z-legalBasis']+=has_lb; c['z-thesis']+=has_th
            if pid in ids:
                r=json.loads(line); s=r.get('szczegoly') or ''
                refs=[x.strip() for x in RE_REF.findall(s)]
                lbs=[x.strip() for x in RE_LB.findall(s)]
                ths=[x.strip() for x in RE_TH.findall(s)]
                out.append({'id':pid,'references':refs,'legalBases':lbs,'thesis':ths})
    return p,c,out
if __name__=='__main__':
    files=sorted(glob.glob('/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/portal-ms-tresc/*.jsonl'))
    tot=collections.Counter()
    print('ids',len(ids),flush=True)
    with open('/tmp/normy/portal_ref.jsonl','w') as w, Pool(10) as pool:
        for p,c,out in pool.imap_unordered(work, files):
            tot.update(c)
            for o in out: w.write(json.dumps(o,ensure_ascii=False)+'\n')
    print(tot, flush=True)

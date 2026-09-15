import json,random,re,sys
sys.path.insert(0,"../daty-agent")
from regula_daty import RE_SLOWNA,_iso
R={json.loads(l)['danaco_id']:json.loads(l) for l in open('rozne_daty_inne.jsonl')}
P=json.load(open('portal_daty_inne.json'))
SN={}
for l in open('sn_metryka_daty_inne.tsv'):
  s,d=l.rstrip("\n").split("\t"); SN.setdefault(re.sub(r"\s+"," ",s.upper()),set()).add(d)
T=[json.loads(l) for l in open('tresci_daty_inne.jsonl')]
random.seed(int(sys.argv[2]))
org=sys.argv[1]; n=int(sys.argv[3])
w=[t for t in T if t['wada'] and R[t['danaco_id']]['organ']==org]
for t in random.sample(w,min(n,len(w))):
  r=R[t['danaco_id']]; tx=t['tekst']
  print("=====",t['danaco_id'],r['organ'],t['zrodlo'],r['sygnatura'],"kol",r['data_wyroku'],r['odczyty_daty'],"portal",P.get(str(t['danaco_id'])),"sn",SN.get(re.sub(r"\s+"," ",(r['sygnatura'] or '').upper())))
  print("  POCZ:",re.sub(r"\s+"," ",tx[:350]))
  for x in RE_SLOWNA.finditer(tx[:5000]):
    d=_iso(x)
    if d and d.isoformat() in (r['data_wyroku'],)+tuple(r['odczyty_daty'].values()):
      print("  ",d, "|",re.sub(r"\s+"," ",tx[max(0,x.start()-110):x.end()+10]))

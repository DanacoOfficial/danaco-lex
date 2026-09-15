import json, sys, collections, random, pickle
sys.path.insert(0, '.')
from regula_daty import rozstrzygnij, naglowek_dnia
wyk = {}
for l in open('wykaz_proba.jsonl'):
    r = json.loads(l); wyk[r['danaco_id']] = r
c = collections.Counter(); bledy = []; probki = []
for f in ['pelny_NSA_2008.jsonl', 'pelny_NSA_2012.jsonl', 'pelny_WSA_2019.jsonl', 'tresc_WSA_2010.jsonl']:
    for l in open(f):
        t = json.loads(l); r = wyk.get(t['danaco_id'])
        if r is None: continue
        roz = 'data-rozna-od-tresci' in r['wady']
        if not roz and random.random() > 0.05: continue
        w = rozstrzygnij(r, t['tekst'], t['sciezka'])
        ref = naglowek_dnia(t['tekst']); ref = ref.isoformat() if ref else None
        grupa = ('ROZNE' if roz else 'kontrola', r['organ'], t['zrodlo'])
        if ref:
            ok = (w['data'] == ref) if w['decyzja'] != 'nierozstrzygniete' else None
            c[grupa + (w['decyzja'], {True: 'trafna', False: 'BLEDNA', None: '-'}[ok])] += 1
            if ok is False and len(bledy) < 400: bledy.append((r['danaco_id'], ref, w, t['tekst'][:900]))
        else:
            c[grupa + (w['decyzja'], 'bez-wzorca')] += 1
        if roz:
            probki.append((r['danaco_id'], f, ref, w))
        c[('powod',) + grupa[:1] + (t['zrodlo'], w['powod'])] += 1
for k in sorted(c, key=str): print(c[k], k)
pickle.dump((bledy, probki), open('pomiar.pkl', 'wb'))

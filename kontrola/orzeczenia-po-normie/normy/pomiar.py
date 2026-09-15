import sys, json, re, collections, random, html
sys.path.insert(0, '/tmp/normy')
import rozwiaz as R
import wspolne_89 as W
T = '/tmp/normy/'
LOS = random.Random(20260915)

dup_orz = set(int(x) for x in open(T+'orz_dup.tsv'))
# ---- zbiory norm: (zrodlo, klucz_tezy, orzeczenie_nr, norma, akt_prawny)
zbiory = collections.defaultdict(list)
portal_teza = {}   # id portalu -> (klucz, orzeczenie_nr)
for w in open(T+'teza.tsv', encoding='utf-8'):
    i, poch, orz, tid, norma, dup = w.rstrip('\n').split('\t')
    if dup == 't': continue
    if poch in ('autoteza-ai-baza', 'autoteza-gpu'):
        zbiory[poch].append(('teza:'+i, int(orz), norma, ''))
    elif poch == 'portal-orzeczen':
        portal_teza.setdefault(tid.split(':', 1)[1], ('teza:'+i, int(orz)))
for w in open(T+'autoteza.tsv', encoding='utf-8'):
    i, orz, norma, ap, st, pub = w.rstrip('\n').split('\t')
    zbiory['pismiennictwo.autoteza'].append(('autoteza:'+i, int(orz), norma, ap))
widziane = set(); portal_bez_db = 0
portal_refs = {}
for l in open(T+'portal_ref.jsonl', encoding='utf-8'):
    r = json.loads(l)
    if r['id'] in widziane: continue
    widziane.add(r['id'])
    k = portal_teza.get(r['id'])
    if k is None: portal_bez_db += 1; continue
    lbs = [html.unescape(x) for x in r['legalBases'] if x.strip()]
    zbiory['portal-legalBases'].append((k[0], k[1], ' ; '.join(lbs), ''))
    portal_refs[k[0]] = (k[1], [html.unescape(x) for x in r['references'] if x.strip()])
mapa = {}
yaml_old = set()
tz = [json.loads(l) for l in open(T+'teza_yaml.jsonl')]
yaml_old = {r['orzeczenie_id'] for r in tz}
with open('/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/mapa-id-danaco.tsv') as f:
    next(f)
    for w in f:
        a, _, b = w.rstrip('\n').partition('\t')
        try:
            a = int(a)
            if a in yaml_old: mapa[a] = int(b)
        except ValueError: pass
for n, r in enumerate(tz):
    zbiory['baza-zastana-teza-yaml'].append(('yaml:%s:%d' % (r['orzeczenie_id'], n), mapa.get(r['orzeczenie_id'], -1), r['surowy'], ''))

def rozbij_portal_lb(tekst):
    return [x for x in tekst.split(' ; ') if x.strip()]

wyniki = {}
raport = {}
for zrodlo, lista in zbiory.items():
    c = collections.Counter(); przyczyny_normy = collections.Counter(); przyczyny_czlonu = collections.Counter()
    przyklady = collections.defaultdict(list); tryby = collections.Counter(); drogi = collections.Counter()
    ogony = collections.Counter(); r1_przyczyny = collections.Counter()
    wynik_tezy = {}
    for (klucz, orz, norma, ap) in lista:
        c['tez'] += 1
        if not norma.strip():
            c['pusta'] += 1; przyczyny_normy['pusta'] += 1
            wynik_tezy[klucz] = (orz, None, [], 0); continue
        c['z_norma'] += 1
        teksty = rozbij_portal_lb(norma) if zrodlo == 'portal-legalBases' else [norma]
        r1_ok = False; jids = []; nczl = 0; pierwsza_przyczyna = None; bez_art = True
        for t in teksty:
            p, cz = R.rozwiaz_norme(t, ap)
            if p['status'] == 'tak': r1_ok = True
            else: r1_przyczyny[p.get('przyczyna')] += 1
            if cz: bez_art = False
            for x in cz:
                nczl += 1
                if x['status'] == 'tak':
                    jids.append(x['jid']); tryby[x['tryb']] += 1; drogi[x['droga']] += 1
                else:
                    przyczyny_czlonu[x['przyczyna']] += 1
                    if x.get('ogon') is not None and x['przyczyna'] in ('tytul-nierozpoznany','skrot-nierozpoznany','konstytucja-nierozpoznana','akt-unijny-miedzynarodowy','akt-w-bazie-bez-jednostek','numer-poza-aktem'):
                        ogony[(x['przyczyna'], re.sub(r'\s+',' ',x['ogon'])[:70] + ('' if x['przyczyna']!='numer-poza-aktem' else ' #'+R.akt[x['akt']]['eli']+' '+','.join(x.get('aliasy',[]))))] += 1
                    if pierwsza_przyczyna is None: pierwsza_przyczyna = x['przyczyna']
            if not cz and pierwsza_przyczyna is None:
                pierwsza_przyczyna = p.get('przyczyna', 'bez-artykulu')
        c['czlonow'] += nczl
        c['czlonow_rozw'] += len(jids)
        if r1_ok: c['R1_rozw'] += 1
        uj = list(dict.fromkeys(jids))
        if uj:
            c['R2_rozw'] += 1
        else:
            pr = pierwsza_przyczyna or 'bez-artykulu'
            przyczyny_normy[pr] += 1
            if len(przyklady[pr]) < 6: przyklady[pr].append(norma[:160] + (' | ' + ap[:80] if ap else ''))
        wynik_tezy[klucz] = (orz, r1_ok, uj, nczl)
    wyniki[zrodlo] = wynik_tezy
    # próbka 3000 norm niepustych
    niepuste = [k for k, (o, r1, uj, n) in wynik_tezy.items() if r1 is not None]
    pr = LOS.sample(niepuste, min(3000, len(niepuste)))
    s_r1 = sum(1 for k in pr if wynik_tezy[k][1]); s_r2 = sum(1 for k in pr if wynik_tezy[k][2])
    raport[zrodlo] = dict(liczniki=dict(c), probka=dict(n=len(pr), R1=s_r1, R2=s_r2, R1_proc=round(100*s_r1/max(1,len(pr)),1), R2_proc=round(100*s_r2/max(1,len(pr)),1)),
                          przyczyny_normy_nierozwiazanej=przyczyny_normy.most_common(), przyczyny_czlonu=przyczyny_czlonu.most_common(),
                          tryb_numeru=dict(tryby), droga_aktu=dict(drogi), przyklady=dict(przyklady),
                          przyczyny_R1=r1_przyczyny.most_common(), top_nierozwiazane=[(a,b,n) for (a,b),n in ogony.most_common(40)])
raport['_portal_bez_tezy_w_bazie'] = portal_bez_db
json.dump(raport, open(T+'raport.json', 'w'), ensure_ascii=False, indent=1)
import pickle
pickle.dump((wyniki, portal_refs), open(T+'wyniki.pkl', 'wb'))
for z, r in raport.items():
    if z.startswith('_'): print(z, r); continue
    print('==', z, r['liczniki'], r['probka'])
    print('   przyczyny:', r['przyczyny_normy_nierozwiazanej'][:12])
    print('   tryb:', r['tryb_numeru'], 'droga:', r['droga_aktu'])

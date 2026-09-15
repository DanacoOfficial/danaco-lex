import pickle, collections, json, sys
sys.path.insert(0,'/tmp/normy')
import rozwiaz as R
wyniki, portal_refs = pickle.load(open('/tmp/normy/wyniki.pkl','rb'))
dup = set(int(x) for x in open('/tmp/normy/orz_dup.tsv'))
out = {}
def rozklad(lista, progi):
    c = collections.Counter()
    for v in lista:
        for etyk, lo, hi in progi:
            if lo <= v <= hi: c[etyk] += 1; break
    return [(e, c[e]) for e, _, _ in progi]
def zbierz(zrodla, nazwa):
    orz_any = set(); orz_r1 = set(); orz_z_norma = set(); orz_wszystkie = set()
    na_teze = []; na_teze_czl = []; jedn_tezy = collections.defaultdict(set); jedn_orz = collections.defaultdict(set)
    tez = 0; tez_z_norma = 0; tez_rozw = 0
    for z in zrodla:
        for k, (orz, r1, uj, n) in wyniki[z].items():
            tez += 1; orz_wszystkie.add(orz)
            if r1 is None: continue
            tez_z_norma += 1; orz_z_norma.add(orz)
            na_teze.append(len(uj)); na_teze_czl.append(n)
            if r1: orz_r1.add(orz)
            if uj:
                tez_rozw += 1; orz_any.add(orz)
                for j in uj: jedn_tezy[j].add(k); jedn_orz[j].add(orz)
    progi_t = [('0',0,0),('1',1,1),('2',2,2),('3',3,3),('4-5',4,5),('6-10',6,10),('11+',11,10**9)]
    tj = [len(v) for v in jedn_tezy.values()]
    progi_j = [('1',1,1),('2-5',2,5),('6-20',6,20),('21-100',21,100),('101-1000',101,1000),('1001+',1001,10**9)]
    top = sorted(jedn_tezy.items(), key=lambda kv: -len(kv[1]))[:10]
    def opis(j):
        aid, nk, poz = R.jinfo[j]; a = R.akt[aid]
        return f"{poz}. {nk} {a['skrot'] or a['tytul'][:60]} [{a['eli']}] (jednostka.id={j})"
    rozw = [v for v in na_teze if v]
    out[nazwa] = dict(
        tez=tez, tez_z_norma=tez_z_norma, tez_z_norma_rozwiazana=tez_rozw,
        orzeczen_z_teza=len(orz_wszystkie), orzeczen_z_norma=len(orz_z_norma),
        orzeczen_z_jednostka_R2=len(orz_any), orzeczen_z_jednostka_R2_bez_duplikatow=len(orz_any - dup),
        orzeczen_z_jednostka_R1_pierwszy_czlon=len(orz_r1), orzeczen_z_jednostka_R1_bez_duplikatow=len(orz_r1 - dup),
        jednostek_na_teze_rozklad=rozklad(na_teze, progi_t),
        jednostek_na_teze_srednio_wsrod_rozwiazanych=round(sum(rozw)/max(1,len(rozw)),3),
        czlonow_norm_na_teze_rozklad=rozklad(na_teze_czl, progi_t),
        roznych_jednostek=len(jedn_tezy), tez_na_jednostke_rozklad=rozklad(tj, progi_j),
        tez_na_jednostke_mediana=sorted(tj)[len(tj)//2] if tj else 0,
        top10=[(opis(j), len(v), len(jedn_orz[j])) for j, v in top],
        _orz=orz_any)
db_zr = ['autoteza-ai-baza', 'autoteza-gpu', 'pismiennictwo.autoteza']
for z in db_zr + ['portal-legalBases', 'baza-zastana-teza-yaml']:
    zbierz([z], z)
zbierz(db_zr, 'BAZA: teza.norma + autoteza (razem)')
zbierz(db_zr + ['portal-legalBases'], 'BAZA + Portal legalBases (potencjał)')
# Portal references (orzeczenie-level) — rozwiązanie struktury "Tytuł (Dz. U. z R r. Nr N, poz. P - art. X; art. Y)"
import re
RE_REF = re.compile(r'^(.*?)\((Dz\.\s*U\.|M\.\s*P\.)\s*z\s*(\d{4})\s*r\.\s*(?:Nr\s*(\d+),\s*)?poz\.\s*(\d+)\s*-\s*(.*)\)\s*$')
c = collections.Counter(); orz_ref = set(); jed_ref_teza = []
for k, (orz, refs) in portal_refs.items():
    js = set(); c['tez'] += 1
    if refs: c['tez_z_references'] += 1
    for ref in refs:
        c['references'] += 1
        m = RE_REF.match(ref)
        if not m: c['ref_nieparsowalne'] += 1; continue
        tytul, pub, rok, nr, poz, arty = m.groups()
        postacie = []
        if nr: postacie.append(f"W{'DU' if pub.startswith('Dz') else 'MP'}{int(rok):04d}{int(nr):03d}{int(poz):04d}")
        else: postacie.append(f"{'DU' if pub.startswith('Dz') else 'MP'}/{rok}/{poz}")
        postacie += R.W.oznaczenia_aktu_z_normy(tytul)
        aids, spoza, _ = R.akt_z_postaci(postacie)
        tokeny = [t.strip() for t in arty.split(';') if t.strip()]
        arts = [t for t in tokeny if t.lower().startswith('art')]
        if not aids: c['ref_akt_nierozwiazany' + ('_eli_spoza_bazy' if spoza else '')] += 1; continue
        c['ref_akt_rozwiazany'] += 1
        for t in arts:
            c['art_tokenow'] += 1
            rb = R.W.rozbierz_norme(t)
            if not rb: c['art_bez_numeru'] += 1; continue
            j, _ = R.jednostka(aids, rb[0])
            if j: js.add(j); c['art_rozwiazany'] += 1
            else: c['art_poza_aktem'] += 1
    if js: orz_ref.add(orz); c['tez_z_jednostka'] += 1
    jed_ref_teza.append(len(js))
out['Portal references (poziom orzeczenia)'] = dict(liczniki=dict(c), orzeczen_z_jednostka=len(orz_ref),
    jednostek_na_teze_rozklad=rozklad(jed_ref_teza, [('0',0,0),('1',1,1),('2',2,2),('3',3,3),('4-5',4,5),('6-10',6,10),('11+',11,10**9)]))
u = out['BAZA: teza.norma + autoteza (razem)']['_orz'] | out['portal-legalBases']['_orz'] | out['baza-zastana-teza-yaml']['_orz']
out['UNIA orzeczeń: baza + portal legalBases + teza-yaml'] = dict(orzeczen=len(u), bez_duplikatow=len(u - dup))
for v in out.values(): v.pop('_orz', None)
json.dump(out, open('/tmp/normy/agregaty.json','w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

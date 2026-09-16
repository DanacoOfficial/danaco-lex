"""Pomiar rozwiązywalności norm tez do akty.akt.eli + akty.jednostka.numer_kanon. Tylko odczyt."""
import sys, json, re, collections, random, csv
sys.path.insert(0, '/danaco/projekty/danaco-lex/baza/ladowanie')
sys.path.insert(0, '/danaco/projekty/danaco-lex')
import wspolne_89 as W
from uslugi.zapytania import skroty as S

T = '/tmp/normy/'
# ---------------- słowniki z bazy
akt = {}; eli2id = {}
for w in open(T+'akt.tsv', encoding='utf-8'):
    i, eli, skrot, nazwa, tytul, wm, nj = w.rstrip('\n').split('\t')
    i = int(i); akt[i] = dict(eli=eli, skrot=skrot, nazwa=nazwa, tytul=tytul, n=int(nj)); eli2id[eli] = i
jedn = {}; flat = collections.defaultdict(set); jinfo = {}
for w in open(T+'jednostka.tsv', encoding='utf-8'):
    jid, aid, nk, poz, uch = w.rstrip('\n').split('\t')
    jid = int(jid); aid = int(aid)
    jedn[(aid, nk)] = jid; jinfo[jid] = (aid, nk, poz)
    flat[(aid, nk.replace('^', '').replace('_', ''))].add(jid)
db_ozn = {}; db_ozn_low = collections.defaultdict(set)
for w in open(T+'akt_oznaczenie_db.tsv', encoding='utf-8'):
    o, r, aid = w.rstrip('\n').split('\t')
    db_ozn.setdefault(o, int(aid)); db_ozn_low[o.lower()].add(int(aid))
off_ozn = W.wczytaj_oznaczenia()            # słownik przepis_glowny_01 (baza/dane-posrednie/akt_oznaczenie.tsv)
off_jedn = W.wczytaj_jednostki()            # (eli, alias) -> artykul_id (offline)
# słownik skrótów usługi zapytań (skroty.py), odtworzony bez połączenia z bazą
po_skrocie = {}; nazwy = []
for a in akt.values():
    if a['skrot']:
        po_skrocie[a['skrot']] = a['eli']
        if a['nazwa']: nazwy.append((a['nazwa'], a['skrot']))
for s, e in (json.load(open(S.wspolne.P_SKROT_ELI, encoding='utf-8')) or {}).items():
    if e and s not in po_skrocie: po_skrocie[s] = e
for l in open(S.POPRAWKA_SKROTOW, encoding='utf-8'):
    if l.strip():
        r = json.loads(l)
        if r.get('skrot') and r.get('eli') and po_skrocie.get(r['skrot']) not in (None, r['eli']):
            po_skrocie[r['skrot']] = r['eli']
po_kluczu = {}
for s, e in po_skrocie.items():
    k = S.klucz(s)
    if k and k not in po_kluczu: po_kluczu[k] = e
for n, kod in nazwy:
    k = S.klucz(n)
    if k and k not in po_kluczu and po_skrocie.get(kod): po_kluczu[k] = po_skrocie[kod]
for al, kod in S.ALIASY.items():
    if S.klucz(kod) in po_kluczu: po_kluczu.setdefault(S.klucz(al), po_kluczu[S.klucz(kod)])
# popularne formy dopełniaczowe w normach (rozszerzenie pomiarowe, nie kod produkcyjny)

RE_EU = re.compile(r'\b(UE|WE|EWG|Unii|Parlamentu Europejskiego|dyrektyw|Konwencji|Traktatu|TFUE|EKPC|EKPCz|Karty Praw|Paktu)\b|\bRady\s*\(', re.I)
RE_GOLY = re.compile(r'^(ustawy|ustawa|rozporządzenia|rozporządzenie|dekretu|kodeksu|uchwały|u\.?)\s*[.,;]?\s*$', re.I)
RE_ADR_STARY = re.compile(r'Dz\.?\s*U\.?\s*(?:z\s*)?(\d{4})\s*r?\.?\s*(?:Nr|nr)\s*(\d+)\s*,?\s*poz\.?\s*(\d+)')
RE_ADR_NOWY = re.compile(r'(Dz\.?\s*U\.?|M\.?\s*P\.?)\s*(?:z\s*)?(\d{4})\s*r?\.?\s*,?\s*poz\.?\s*(\d+)')

def akt_z_postaci(postacie, rozszerz=True):
    """-> (lista akt_id w bazie, czy_eli_spoza_bazy, droga)"""
    wynik = []; spoza = False; drogi = []
    for p in postacie:
        cand = []
        e = W.rozwiaz_akt(off_ozn, p)
        if e: cand.append((e, 'oznaczenia-8.2'))
        if rozszerz:
            if p in db_ozn: cand.append((akt[db_ozn[p]]['eli'], 'akty.akt_oznaczenie'))
            k = S.klucz(p)
            if k in po_kluczu: cand.append((po_kluczu[k], 'skroty.py'))
        for e, d in cand:
            if e in eli2id:
                if eli2id[e] not in wynik: wynik.append(eli2id[e]); drogi.append(d)
            else:
                spoza = True
    return wynik, spoza, drogi

def jednostka(aids, aliasy):
    for aid in aids:
        for a in aliasy:
            for nk in (a, a.replace('_', '^')):
                if (aid, nk) in jedn: return jedn[(aid, nk)], 'dokladny'
        for a in aliasy:
            f = flat.get((aid, a.replace('^', '').replace('_', '')))
            if f and len(f) == 1: return next(iter(f)), 'splaszczony'
        for a in aliasy:   # `art. 6k.c.` — litera ze skrótu
            if a and a[-1].isalpha() and (aid, a[:-1]) in jedn: return jedn[(aid, a[:-1])], 'bez-litery'
    return None, None

def przyczyna_aktu(ogon, akt_prawny=''):
    t = (ogon or '') + ' ' + (akt_prawny or '')
    if not t.strip(): return 'bez-oznaczenia-aktu'
    if '[...]' in t or '[…]' in t: return 'nazwa-aktu-ucieta-[...]'
    if RE_EU.search(t): return 'akt-unijny-miedzynarodowy'
    if RE_GOLY.match((ogon or '').strip()) and not akt_prawny: return 'akt-ogolnikowy(ustawy/dekretu)'
    if re.match(r'^\s*\d', ogon or ''): return 'wyliczenie-lub-indeks-przed-aktem'
    if re.search(r'\bKonstytucj|Konst', t): return 'konstytucja-nierozpoznana'
    if len((ogon or '').replace('.', '').replace(' ', '')) <= 10: return 'skrot-nierozpoznany'
    return 'tytul-nierozpoznany'

RE_DATA_LUZNA = re.compile(r'\s*z\s+(?:dnia\s+)?(?:\d{1,2}\s+[a-ząćęłńóśżź]+\s+\d{4}|\d{1,2}\.\d{1,2}\.\d{4})\s*r?\.?\s*', re.I)
RE_LACZNIK_KONIEC = re.compile(r'(?:\s*(?:,|;|\bw\s+zw\.?\s*(?:z)?|\bw\s+związku\s+z|\boraz|\bi|\blub|\ba\s+także|\bw|\bi\s+inne))+\s*$', re.I)
def odmiana(t):
    """Dopełniacz nazwy aktu -> mianownik (Kodeksu cywilnego -> Kodeks cywilny, Prawa bankowego -> Prawo bankowe)."""
    def kod(m):
        slowa = m.group(2).split(); out = []
        for i, w in enumerate(slowa):
            if w.endswith('ego'): out.append(w[:-3] + ('y' if m.group(1).lower().startswith('kodeks') else 'e'))
            elif w == 'i' and i + 1 < len(slowa) and slowa[i+1].endswith('ego'): out.append(w)
            else: out.extend(slowa[i:]); break
        return ('Kodeks ' if m.group(1).lower().startswith('kodeks') else 'Prawo ') + ' '.join(out)
    t = re.sub(r'\b(Kodeksu|kodeksu|Prawa|prawa)\s+([^,;()]+)', kod, t)
    t = re.sub(r'\b[Oo]rdynacji\s+podatkowej', 'Ordynacja podatkowa', t)
    t = re.sub(r'\b[Kk]onstytucj[ia]\b(\s+RP\b)?', lambda m: 'Konstytucja Rzeczypospolitej Polskiej' if m.group(1) else 'Konstytucja Rzeczypospolitej Polskiej', t)
    return t

RE_WYLICZENIE = re.compile(r'^\s*(?:(?:i|oraz|lub|,|-|–)\s*)?(?:\d+[a-z]?(?:\^\d+)?(?=[\s,;]|$)|[a-z](?=\s))\s*(?:(?:§+\s*\d+[a-z]?|ust\.?\s*\d+[a-z]?|pkt\.?\s*\d+[a-z]?|lit\.?\s*[a-z]+|zd\.?\s*\d+)\s*)*', re.I)
RE_GORNY_SPACJA = re.compile(r'^\s*(\d{1,2})\s+(?=§|ust|pkt|k\.|kc\b|kpc\b|kk\b|kpk\b|kp\b|KC\b|KPC\b|KK\b|KPK\b|KP\b|ksh\b|KSH\b)')

def rozwiaz_czlon(tekst, akt_prawny='', rozszerz=True):
    """-> dict(status, przyczyna, jid, droga)"""
    if rozszerz:
        tekst = re.sub(r'(\d)\[(\d{1,3})\]', r'\1^\2', tekst)
        tekst = re.sub(r'\^\s*§', ' §', tekst)
        tekst = re.sub(r'\bpar\.?\s*(\d)', r'§ \1', tekst)
        if re.match(r'^\s*\d', tekst): tekst = 'art. ' + tekst.strip()
        tekst = RE_LACZNIK_KONIEC.sub('', tekst)
    rb = W.rozbierz_norme(tekst)
    if rb is None:
        return dict(status='nie', przyczyna='bez-artykulu' + ('(§)' if '§' in tekst else ''))
    aliasy, ogon, skl = rb
    if rozszerz:
        m = RE_GORNY_SPACJA.match(ogon)
        if m and len(aliasy) == 1 and aliasy[0].isdigit() and re.search(r'(?i)art\.?\s*' + aliasy[0] + r'\s+' + m.group(1) + r'\s', tekst):
            aliasy = [f"{aliasy[0]}^{m.group(1)}", f"{aliasy[0]}{m.group(1)}"]
            ogon = ogon[m.end():]
        poprz = None
        while ogon != poprz:
            poprz = ogon
            ogon = RE_WYLICZENIE.sub('', ogon, count=1)
            ogon = W.RE_OGON_JEDNOSTKI.sub('', ogon, count=1)
        ogon = re.sub(r'\s*\((?:w\s+brzmieniu|t\.\s*j\.|tekst\s+jedn)[^)]*\)', '', ogon).strip(' .,;')
    postacie = W.oznaczenia_aktu_z_normy(ogon, skl)
    if akt_prawny: postacie = postacie + W.oznaczenia_aktu_z_normy(akt_prawny)
    if rozszerz:
        for src in (ogon, akt_prawny):
            if not src: continue
            t = RE_DATA_LUZNA.sub(' ', src)
            t = re.sub(r'\([^)]*\)', ' ', t)
            t = re.sub(r'\b(ze?\s+zm\.?|z\s+późn\.?\s*zm\.?)', ' ', t)
            t = odmiana(t)
            t2 = re.sub(r'^\s*(ustawy|ustawa|rozporządzenia|rozporządzenie|dekretu|dekret|kodeksu)\b\s*', '', t, flags=re.I)
            t2 = re.sub(r'^\s*[-–—]\s*', '', t2).strip(' .,;')
            for x in (t, t2):
                x = re.sub(r'\s+', ' ', x).strip(' .,;')
                if x:
                    postacie += W.oznaczenia_aktu_z_normy(x) + [x]
        for src in (ogon, akt_prawny):
            m = RE_ADR_STARY.search(src or '')
            if m: postacie.append(f"WDU{int(m.group(1)):04d}{int(m.group(2)):03d}{int(m.group(3)):04d}")
            elif (m := RE_ADR_NOWY.search(src or '')):
                postacie.append(('MP' if m.group(1).upper().startswith('M') else 'DU') + f"/{m.group(2)}/{m.group(3)}")
    aids, spoza, drogi = akt_z_postaci(postacie, rozszerz)
    if not aids:
        return dict(status='nie', przyczyna='akt-spoza-bazy(eli)' if spoza else przyczyna_aktu(ogon, akt_prawny), ogon=ogon)
    jid, tryb = jednostka(aids, aliasy)
    if jid is None:
        if all(akt[a]['n'] == 0 for a in aids): return dict(status='nie', przyczyna='akt-w-bazie-bez-jednostek', ogon=ogon, akt=aids[0])
        return dict(status='nie', przyczyna='numer-poza-aktem', ogon=ogon, aliasy=aliasy, akt=aids[0])
    return dict(status='tak', jid=jid, tryb=tryb, droga=drogi[0])

RE_PODZIAL = re.compile(r'(?=\b[Aa]rt(?:ykuł|ykul|\.|\s+\d|\d))')
def czlony(norma):
    """Rozkłada normę na człony zaczynające się od „art” (albo gołego numeru po średniku); człon bez aktu dziedziczy akt następnego (potem poprzedniego)."""
    czesci = []
    for kawalek in re.split(r'\s*;\s*', norma):
        for c in RE_PODZIAL.split(kawalek):
            c = c.strip(' ,;')
            if not c: continue
            if re.match(r'(?i)art', c) or re.match(r'^\d+[a-z]?(\^\d+)?\s*(§|par|ust|k\.|kc|kk|kp|ksh|k\.s\.h)', c, re.I):
                czesci.append(c)
    return czesci

def rozwiaz_norme(norma, akt_prawny='', wszystkie=True):
    norma = (norma or '').strip()
    if not norma: return dict(status='nie', przyczyna='pusta'), []
    pierwszy = rozwiaz_czlon(norma, akt_prawny, rozszerz=False)  # jak przepis_glowny_04: pierwszy człon, słownik 8.2
    if not wszystkie: return pierwszy, []
    cz = czlony(norma)
    wyniki = []
    rozbiory = []
    for c in cz:
        rb = W.rozbierz_norme(c)
        rozbiory.append(rb)
    for i, c in enumerate(cz):
        r = rozwiaz_czlon(c, akt_prawny)
        if r['status'] != 'tak' and r.get('przyczyna') in ('bez-oznaczenia-aktu', 'wyliczenie-lub-indeks-przed-aktem', 'akt-ogolnikowy(ustawy/dekretu)', 'skrot-nierozpoznany'):
            # dziedziczenie aktu z kolejnego / poprzedniego członu
            kolej = list(range(i+1, len(cz))) + list(range(i-1, -1, -1))
            for j in kolej:
                rb = rozbiory[j]; rbi = rozbiory[i]
                if rb and rbi and rb[1] and j != i:
                    r2 = rozwiaz_czlon(f"art. {rbi[0][0].replace('_','^')} {rb[1]}", akt_prawny)
                    if r2['status'] == 'tak': r = r2; r['dziedziczony'] = True; break
        wyniki.append(r)
    return pierwszy, wyniki

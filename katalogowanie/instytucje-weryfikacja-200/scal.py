import json,re,unicodedata,csv
def norm(s): return re.sub(r'\s+',' ',''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c)).replace('ł','l')).strip()
def dg(s): return re.sub(r'\D','',s)
KRKURL='https://www.komornik.pl/wp-content/plugins/kancelarie_komornicze/SearchService2/search.php'
NURL='https://api.dane.gov.pl/resources/1010145,wykaz-zarejestrowanych-kancelarii-notarialnych/file'
def walk(x):
    if isinstance(x,list):
        for i in x: yield from walk(i)
    elif isinstance(x,dict):
        if 'Nazwa' in x and 'Adres' in x: yield x
        for v in x.values():
            if isinstance(v,(list,dict)): yield from walk(v)
KRK={norm(k['Nazwa']):k for k in walk(json.load(open('krk_odczyt.json')))}
NOT=[]
for row in csv.reader(open('notariusze_ms.csv',encoding='utf-8',errors='replace'),delimiter=';'):
    if len(row)>=3 and row[1].strip(): NOT.append((row[1].strip(),row[2].strip()))
P={json.loads(l)['id']:json.loads(l) for l in open('proba.jsonl')}
out=open('wyniki.jsonl','w')
for l in open('wyniki_auto.jsonl'):
    o=json.loads(l); r=P[o['id']]; F=o['pola']
    www_ok = F.get('istnieje',{}).get('werdykt')=='zgodne'
    if o['grupa']=='kancelaria_komornicza':
        k=KRK.get(norm(r['nazwa']))
        if k:
            D=k.get('Dane') or {}
            tels=[dg(t['numer'])[-9:] for t in (D.get('TelefonyKontaktowe') or []) if len(dg(t['numer']))>=9]
            ems=[e['wartosc'].lower() for e in (D.get('AdresyEmail') or [])]
            adr=norm(k['Adres'])
            def v(ok,real): return {'werdykt':'zgodne','dowod':KRKURL} if ok else {'werdykt':'rozbieżne','wartosc_baza':None,'wartosc_rzeczywista':real,'dowod':KRKURL}
            F['nazwa']=v(True,'')
            F['adres_ulica']=v(norm(r['ulica']) in adr,k['Adres']); F['adres_numer']=v(norm(r['nr_domu']) in adr,k['Adres'])
            F['adres_kod']=v(r['kod_pocztowy']==k['Kod'],k['Kod']); F['adres_miejscowosc']=v(norm(r['miejscowosc'])==norm(k['Miasto']),k['Miasto'])
            F['telefon']=v(dg(r['telefon'])[-9:] in tels,', '.join(t['numer'] for t in D.get('TelefonyKontaktowe') or [])) if r['telefon'] else {'werdykt':'niesprawdzalne','powod':'pole puste w bazie'}
            F['email']=v(r['email'].lower() in ems,', '.join(ems)) if r['email'] else {'werdykt':'niesprawdzalne','powod':'pole puste w bazie'}
            F['istnieje']={'werdykt':'zgodne' if not k.get('Status') else 'rozbieżne','status_krk':k.get('Status'),'dowod':KRKURL}
            for kk in list(F):
                if F[kk].get('wartosc_baza',1) is None: F[kk]['wartosc_baza']={'adres_ulica':r['ulica'],'adres_numer':r['nr_domu'],'adres_kod':r['kod_pocztowy'],'adres_miejscowosc':r['miejscowosc'],'telefon':r['telefon'],'email':r['email']}.get(kk,'')
            o['zrodlo_weryfikacji']='rejestr KRK (odczyt częściowy)'
        elif not www_ok:
            o['uwaga']='odczyt usługi KRK zwraca bez parametrów tylko Izbę w Białymstoku (138 kancelarii); kancelarii spoza niej nie dało się sprawdzić w terminie'
    if o['grupa']=='notariusz':
        nazwisko=r['nazwa'].split(':',1)[-1].strip()
        hit=[n for n in NOT if norm(n[0])==norm(nazwisko)]
        hitm=[n for n in hit if norm(n[1])==norm(r['miejscowosc'])]
        F['nazwa']={'werdykt':'zgodne','dowod':NURL} if hit else {'werdykt':'rozbieżne','wartosc_baza':nazwisko,'wartosc_rzeczywista':'brak w wykazie MS','dowod':NURL}
        F['adres_miejscowosc']={'werdykt':'zgodne','dowod':NURL} if hitm else ({'werdykt':'rozbieżne','wartosc_baza':r['miejscowosc'],'wartosc_rzeczywista':', '.join(h[1] for h in hit),'dowod':NURL} if hit else {'werdykt':'niesprawdzalne'})
        F['istnieje']={'werdykt':'zgodne' if hit else 'niesprawdzalne','dowod':NURL,'uwaga':'wykaz MS stan 2025-12-31 — to samo wydanie, z którego zasilono bazę; rejestr KRN niedostępny (brak odpowiedzi)'}
        o['zrodlo_weryfikacji']='wykaz kancelarii notarialnych MS (dane.gov.pl 22657)'
    out.write(json.dumps(o,ensure_ascii=False)+'\n')

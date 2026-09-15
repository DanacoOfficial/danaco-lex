import json,re,sys,unicodedata,urllib.request,urllib.parse,ssl,html,concurrent.futures as cf,time
ctx=ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
UA={'User-Agent':'Mozilla/5.0 (DanacoLEX weryfikacja; kontakt dnaharnowicz@danacogroup.com.pl)'}
def get(u,t=15):
    try:
        req=urllib.request.Request(u,headers=UA)
        with urllib.request.urlopen(req,timeout=t,context=ctx) as r:
            b=r.read(3_000_000); cs=r.headers.get_content_charset() or 'utf-8'
            return r.status,r.geturl(),b.decode(cs,'replace')
    except urllib.error.HTTPError as e: return e.code,u,''
    except Exception as e: return None,u,str(e)[:100]
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c)).replace('ł','l')
def text(h):
    h=re.sub(r'(?is)<(script|style).*?</\1>',' ',h)
    t=html.unescape(re.sub(r'<[^>]+>',' ',h)); return re.sub(r'\s+',' ',t)
KW=re.compile(r'kontakt|teleadres|dane-adres|adres|o-nas|dane-urzedu|dane-jednostki|contact',re.I)
def gather(r):
    pages=[]
    starts=[]
    if r.get('www'): starts.append(r['www'] if r['www'].startswith('http') else 'https://'+r['www'])
    zu=r.get('zrodlo_url','')
    if zu.startswith('https://www.gov.pl') or zu.startswith('https://bip') : starts.append(zu.split(' ')[0])
    for s in starts:
        st,fu,h=get(s); pages.append((s,st,fu,h))
        if st==200 and h and s==starts[0] and r.get('www'):
            links=[]
            for m in re.finditer(r'href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a',h,re.I|re.S):
                href,lab=m.group(1),m.group(2)
                if KW.search(href) or KW.search(lab):
                    u=urllib.parse.urljoin(fu,href)
                    if u.startswith('http') and u not in links: links.append(u)
            for u in links[:3]:
                time.sleep(0.3); st2,fu2,h2=get(u); pages.append((u,st2,fu2,h2))
    return pages
def digits(s): return re.sub(r'\D','',s)
def check(r):
    pages=gather(r)
    ok=[(u,fu,text(h)) for u,st,fu,h in pages if st==200 and h]
    alltxt=' '.join(t for _,_,t in ok); nt=norm(alltxt); dg=digits(alltxt)
    url0=ok[0][1] if ok else (pages[0][0] if pages else '')
    def ev(pat_fn): 
        for u,fu,t in ok:
            if pat_fn(t): return fu
        return url0
    res={}
    F={}
    if not ok:
        err=[f"{u}: {st or h}" for u,st,fu,h in pages]
        for k in ['nazwa','adres_ulica','adres_numer','adres_kod','adres_miejscowosc','telefon','email','www','nip','regon']:
            F[k]={'werdykt':'niesprawdzalne','powod':'brak dostępnej strony źródłowej' if not pages else 'strona nie odpowiada'}
        if r.get('www'):
            F['www']={'werdykt':'rozbieżne','wartosc_rzeczywista':'strona nie odpowiada: '+'; '.join(err)[:200],'dowod':pages[0][0]}
        F['istnieje']={'werdykt':'niesprawdzalne'}
        return F
    emails=sorted(set(e.lower() for e in re.findall(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+',alltxt)))
    kody=sorted(set(re.findall(r'\b\d{2}-\d{3}\b',alltxt)))
    phones=sorted(set(digits(p)[-9:] for p in re.findall(r'(?:\+?48[\s-]?)?\(?\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b|\b\d{3}[\s-]\d{3}[\s-]\d{3}\b',alltxt)))
    def verdict(val,found,cands,dowod):
        if not val: return {'werdykt':'niesprawdzalne','powod':'pole puste w bazie'}
        if found: return {'werdykt':'zgodne','dowod':dowod}
        if cands: return {'werdykt':'rozbieżne','wartosc_baza':val,'wartosc_rzeczywista':', '.join(cands[:4]),'dowod':url0}
        return {'werdykt':'niesprawdzalne','powod':'wartości tego typu brak na stronie źródłowej','dowod':url0}
    nm=norm(r['nazwa']); toks=[w for w in re.findall(r'\w{4,}',nm) if w not in ('przy','oraz')]
    hit=sum(1 for w in toks if w in nt)/max(1,len(toks))
    F['nazwa']={'werdykt':'zgodne','dowod':url0,'pokrycie_slow':round(hit,2)} if hit>=0.8 else {'werdykt':'niesprawdzalne' if hit>=0.5 else 'rozbieżne','pokrycie_slow':round(hit,2),'wartosc_baza':r['nazwa'],'wartosc_rzeczywista':(re.search(r'<title>(.*?)</title>',pages[0][3] or '',re.I|re.S) or [None,''])[1].strip()[:150] if pages else '','dowod':url0}
    ul=norm(re.sub(r'^(ul\.|al\.|pl\.|os\.)\s*','',r.get('ulica','')))
    ulw=[w for w in re.findall(r'\w{3,}',ul)]
    ulok=bool(ulw) and all(w in nt for w in ulw[-1:])
    F['adres_ulica']=verdict(r.get('ulica'),ulok,[],url0)
    nr=r.get('nr_domu','')
    F['adres_numer']=verdict(nr, bool(ulw) and re.search(re.escape(ulw[-1])+r'\W{1,3}(\w+\W{0,2}){0,1}'+re.escape(norm(nr.split('/')[0])),nt) is not None,[],url0) if nr else verdict('',0,[],url0)
    if nr and F['adres_numer']['werdykt']!='zgodne' and ulok:
        m=re.search(re.escape(ulw[-1])+r'\W{1,3}(\d+[a-z]?)',nt)
        if m: F['adres_numer']={'werdykt':'rozbieżne','wartosc_baza':nr,'wartosc_rzeczywista':m.group(1),'dowod':url0}
    kp=r.get('kod_pocztowy','')
    F['adres_kod']=verdict(kp,kp in alltxt,kody,url0)
    mi=norm(r.get('miejscowosc',''))
    F['adres_miejscowosc']=verdict(r.get('miejscowosc'),bool(mi) and mi in nt,[],url0)
    tel=digits(r.get('telefon',''))[-9:]
    F['telefon']=verdict(r.get('telefon'),bool(tel) and tel in dg,phones,url0)
    em=r.get('email','').lower()
    F['email']=verdict(em,bool(em) and (em in alltxt.lower() or em.replace('@','[at]') in alltxt.lower()),emails,url0)
    if r.get('www'):
        a=urllib.parse.urlparse(r['www'] if '//' in r['www'] else '//'+r['www']).netloc.lower().removeprefix('www.')
        b=urllib.parse.urlparse(ok[0][1]).netloc.lower().removeprefix('www.')
        F['www']={'werdykt':'zgodne','dowod':ok[0][1]} if a==b or a in b or b in a else {'werdykt':'rozbieżne','wartosc_baza':r['www'],'wartosc_rzeczywista':'przekierowanie na '+ok[0][1],'dowod':ok[0][1]}
    else: F['www']=verdict('',0,[],url0)
    for k in ['nip','regon']:
        v=digits(r.get(k,''))
        F[k]=verdict(v,bool(v) and v in dg,[],url0)
    F['istnieje']={'werdykt':'zgodne','dowod':url0,'uwaga':'strona instytucji odpowiada'}
    return F
R=[json.loads(l) for l in open('proba.jsonl')]
def run(r):
    try: F=check(r)
    except Exception as e: F={'blad':str(e)}
    return {'id':r['id'],'plik':r['_plik'],'grupa':r['_grupa'],'rodzaj':r['rodzaj'],'nazwa':r['nazwa'],'www':r.get('www',''),'pola':F}
with cf.ThreadPoolExecutor(4) as ex, open('wyniki_auto.jsonl','w') as fo:
    for i,o in enumerate(ex.map(run,R)):
        fo.write(json.dumps(o,ensure_ascii=False)+'\n'); fo.flush(); print(i,o['grupa'],o['id'],{k:v.get('werdykt','?')[0] for k,v in o['pola'].items()} if 'blad' not in o['pola'] else o['pola'],file=sys.stderr)

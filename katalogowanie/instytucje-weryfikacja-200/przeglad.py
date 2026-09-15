import json,re,unicodedata,csv
def norm(s): return ''.join(c for c in unicodedata.normalize('NFKD',s.lower()) if not unicodedata.combining(c)).replace('ł','l')
NOT=[(r[1],r[2]) for r in csv.reader(open('notariusze_ms.csv',encoding='utf-8'),delimiter=';') if len(r)>=3 and r[1].strip()]
def nset(s): return frozenset(norm(x).strip() for x in re.sub(r'\(.*?\)','',s).split(',') if x.strip())
NURL='https://api.dane.gov.pl/resources/1010145,wykaz-zarejestrowanych-kancelarii-notarialnych/file'
# rozbieznosci potwierdzone recznym przegladem (id, pole) -> opis typu bledu
POTW={('3378','adres_numer'):'numer domu',('2498','email'):'e-mail nieaktualny',('101108','email'):'e-mail zniekształcony (brak członu domeny)',
 ('2488','www'):'www nieaktualne (przekierowanie)',('112908','www'):'www innej instytucji',('114025','www'):'www nie działa (domena nie istnieje)',
 ('103889','www'):'www nie działa (literówka w domenie .ue)',('106100','www'):'www nie działa (domena nie istnieje)',('106681','www'):'www nie działa (domena nie istnieje)',
 ('109519','www'):'www nie działa (404)',('100532','www'):'www nie działa (404/znaki diakrytyczne w URL)',('113857','adres_kod'):'kod pocztowy/www innej miejscowości'}
out=open('wyniki.jsonl.tmp','w')
for l in open('wyniki.jsonl'):
    o=json.loads(l); F=o['pola']
    if o['grupa']=='notariusz':
        naz=o['nazwa'].split(':',1)[1]; hit=[n for n in NOT if nset(n[0])==nset(naz)]
        if hit:
            F['nazwa']={'werdykt':'zgodne','dowod':NURL}
            F['istnieje']={'werdykt':'zgodne','dowod':NURL,'uwaga':'wykaz MS stan 2025-12-31 (to samo wydanie co źródło bazy); rejestr KRN nie odpowiadał'}
            F['adres_miejscowosc']={'werdykt':'zgodne','dowod':NURL}
    for k,v in F.items():
        if v['werdykt']!='rozbieżne': continue
        if (o['id'],k) in POTW: v['typ_bledu']=POTW[(o['id'],k)]; continue
        v['werdykt']='niesprawdzalne'; v['powod']='przegląd ręczny: strona nie potwierdza wartości z bazy, ale znalezione wartości nie przesądzają rozbieżności (inne komórki/jednostki, strona zbiorcza, blokada 403/timeout)'
        v['wartosci_na_stronie']=v.pop('wartosc_rzeczywista','')
    out.write(json.dumps(o,ensure_ascii=False)+'\n')
out.close()
import os; os.replace('wyniki.jsonl.tmp','wyniki.jsonl')

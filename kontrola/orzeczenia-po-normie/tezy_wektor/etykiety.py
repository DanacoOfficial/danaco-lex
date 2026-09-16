"""Budowa etykiet tez „norma · akt · teza” na próbie — tylko odczyt, wynik do /tmp."""
import json, re, sys, random, collections
sys.path.insert(0, '/danaco/projekty/danaco-lex/baza/ladowanie')
import wspolne_89 as w

T = '/tmp/tezy_wektor/'
def czytaj(p, psql=False):
    for l in open(p, encoding='utf-8'):
        l = l.strip()
        if l:
            yield json.loads(l.replace('\\\\', '\\') if psql else l)

RXFORMULA = re.compile(
    r"^(?:Ustawa|Rozporządzenie|Dekret|Obwieszczenie|Uchwała|Zarządzenie|Postanowienie)"
    r"(?:\s+[^,]{0,80}?)?\s+z\s+dnia\s+\d{1,2}\s+\w+\s+\d{4}\s*r\.\s*[-–—]?\s*", re.IGNORECASE)
def nazwa_aktu(tytul, typ=''):
    bez = RXFORMULA.sub('', tytul or '').strip().rstrip('.').strip()
    if bez.lower().startswith('w sprawie'):
        bez = bez[len('w sprawie'):].strip()
    if bez.lower().startswith('o ') and typ:
        bez = f"{typ.lower()} {bez}"
    return bez or (tytul or '').rstrip('.')

akty = {r['eli']: r for r in czytaj(T + 'akty.jsonl', True)}
oznaczenia = w.wczytaj_oznaczenia()
jednostki = w.wczytaj_jednostki()
etyk = {}
for p in ['etykiety-przepisy-v2.jsonl', 'etykiety-przepisy-v2-uzupelnienie.jsonl']:
    for r in czytaj('/danaco/projekty/danaco-lex/zrodla/wyciag/wektory/' + p):
        etyk[r['id']] = r

RE_LEAD = re.compile(r"^\s*(art(?:\.|ykuł|ykul)?\s*\d+(?:[⁰¹²³⁴⁵⁶⁷⁸⁹]+|\^\d+|\(\d+\))?[a-z]?"
                     r"(?:\s*§\s*\d+[a-z]?)?(?:\s*(?:ust\.|pkt|zd\.|lit\.)\s*[\w]+)*|§\s*\d+[a-z]?(?:\s*(?:ust\.|pkt)\s*\w+)*)", re.I)
RE_PODZIAL = re.compile(r"\s+w\s+(?:zw\.|związku)\s+z\s+|\s+oraz\s+|;\s*|,\s*(?=art)|\s+i\s+(?=art)", re.I)
RE_SKROT = re.compile(r"(k\.\s?[a-ząćęłńóśźż]\.?(?:\s?[a-ząćęłńóśźż]{1,4}\.?){0,3}|\b[A-ZŁŚŻ][A-Za-złśżźćęąó]{1,9}\b)\.?\s*$")

def rozwiaz(norma, akt_prawny):
    """→ (czlon1, eli, artykul_id)"""
    pierwszy = RE_PODZIAL.split(norma, 1)[0].strip()
    m = RE_LEAD.match(pierwszy)
    czlon1 = m.group(1).strip() if m else pierwszy
    r = w.rozbierz_norme(norma)
    aliasy = r[0] if r else []
    postacie = []
    if akt_prawny:
        postacie += w.oznaczenia_aktu_z_normy(akt_prawny)
    reszta = pierwszy[m.end():] if m else ''
    reszta = re.sub(r"^[\s\d,i§]+(?=\D)", ' ', reszta)
    postacie += w.oznaczenia_aktu_z_normy(reszta)
    # skrót aktu w dowolnym miejscu normy (np. „art. 481 § 1 i 2 KC oraz art. 482 KC”)
    sk = re.search(r"\b(k\.\s?[a-z]\.(?:\s?[a-z]{1,3}\.){0,3}|K[A-Z]{1,4}|kc|kpc|kk|kpk|kp)\b\.?", norma)
    if sk:
        postacie += w.oznaczenia_aktu_z_normy(sk.group(1))
    postacie = list(dict.fromkeys(postacie))
    eli = None
    for p in postacie:
        eli = w.rozwiaz_akt(oznaczenia, p)
        if eli:
            break
    art_id = None
    if aliasy and postacie:
        t = w.rozwiaz_jednostke(oznaczenia, jednostki, postacie, aliasy)
        if t:
            eli, _, art_id = t
    return czlon1, eli, art_id

def nazwa(eli, art_id, akt_prawny, norma):
    if art_id in etyk:
        return etyk[art_id]['nazwa_aktu'], 'etykieta-przepisu'
    if eli in akty:
        a = akty[eli]
        return (a.get('nazwa_potoczna') or nazwa_aktu(a['tytul'], a.get('typ') or '')), 'rejestr-aktow'
    if akt_prawny:
        return nazwa_aktu(akt_prawny[0].upper() + akt_prawny[1:], ''), 'akt-prawny-autotezy'
    return None, 'brak'

def skroc(s, n=150):
    s = ' '.join((s or '').split())
    if len(s) <= n:
        return s
    c = s[:n]; sp = c.rfind(' ')
    return (c[:sp] if sp > 40 else c).rstrip(' ,;–-')

wyn = []
st = collections.Counter()
for plik in ['probka_teza.jsonl', 'probka_autoteza.jsonl']:
    for r in czytaj(T + plik, True):
        norma, ap, teza = r['norma'], r.get('akt_prawny'), ' '.join((r['teza'] or '').split())
        if not teza:
            st['bez_tezy'] += 1; continue
        c1, eli, art_id = rozwiaz(norma, ap)
        nz, droga = nazwa(eli, art_id, ap, norma)
        st['z_aktem' if nz else 'bez_aktu'] += 1
        st['z_jednostka' if art_id else 'bez_jednostki'] += 1
        st['jednostka_z_tytulem' if (art_id in etyk) else 'jednostka_bez_etykiety_przepisu'] += 1
        st[r['zrodlo'] + ':razem'] += 1
        st[r['zrodlo'] + (':z_aktem' if nz else ':bez_aktu')] += 1
        prefiks = f"{c1} · {nz}" if nz else norma
        wyn.append({
            'zrodlo': r['zrodlo'], 'nr': r['nr'], 'norma': norma, 'czlon1': c1, 'eli': eli,
            'artykul_id': art_id, 'nazwa_aktu': nz, 'droga_nazwy': droga,
            'tytul_jednostki': (etyk[art_id]['etykieta'].split(' · ')[-1] if art_id in etyk else None),
            'etykieta_przepisu': (etyk[art_id]['etykieta'] if art_id in etyk else None),
            'teza': teza,
            'et_A': f"{prefiks} · {teza}",
            'et_B': f"{prefiks} · {skroc(teza)}",
            'et_N': prefiks,
        })
json.dump(dict(st), open(T + 'metryka_rozwiazania.json', 'w'), ensure_ascii=False, indent=1)
with open(T + 'etykiety_probka.jsonl', 'w', encoding='utf-8') as f:
    for x in wyn:
        f.write(json.dumps(x, ensure_ascii=False) + '\n')
print(json.dumps(dict(st), ensure_ascii=False, indent=1))
for x in random.Random(7).sample(wyn, 8):
    print('-', x['zrodlo'], '|', x['norma'], '→', x['et_B'][:230])

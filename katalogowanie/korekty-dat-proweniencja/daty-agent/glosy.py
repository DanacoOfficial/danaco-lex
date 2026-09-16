import re, datetime
MIES = ["stycznia","lutego","marca","kwietnia","maja","czerwca","lipca","sierpnia","września","października","listopada","grudnia"]
RE_SLOWNA = re.compile(r"(\d{1,2})\s+(" + "|".join(MIES) + r")\s+((?:19|20)\d{2})", re.I)
RE_SCIEZKA = re.compile(r"-((?:19|20)\d{2})-(\d{2})-(\d{2})-")
RE_SYG_ROK = re.compile(r"/\s*(\d{2,4})\s*(?:[A-Za-z]{0,4})?\s*$")
RE_CYTAT_ORZ = re.compile(r"(wyrok\w*|postanowieni\w*|decyzj\w*|uchwa[łl]\w*|zarz[ąa]dzeni\w*|interpretacj\w*|wnios\w*|pism\w*|skarg\w*|orzeczeni\w*|nakaz\w*|protoko\w*)[^.;]{0,160}$", re.I)

def dzien(s):
    try: return datetime.date.fromisoformat(s)
    except Exception: return None

def daty_slowne(tekst):
    """Lista (data ISO, pozycja, kontekst przed) wszystkich dat słownych w tekście."""
    out = []
    for m in RE_SLOWNA.finditer(tekst):
        d, mi, r = int(m.group(1)), MIES.index(m.group(2).lower()) + 1, int(m.group(3))
        if 1 <= d <= 31:
            out.append((f"{r:04d}-{mi:02d}-{d:02d}", m.start(), tekst[max(0, m.start() - 170):m.start()]))
    return out

def rok_sygnatury(syg):
    if not syg: return None
    m = RE_SYG_ROK.search(syg.strip())
    if not m: return None
    y = int(m.group(1))
    if y < 100: y += 2000 if y < 50 else 1900
    return y

def data_ze_sciezki(sc):
    if not sc: return None
    m = RE_SCIEZKA.search(sc)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None

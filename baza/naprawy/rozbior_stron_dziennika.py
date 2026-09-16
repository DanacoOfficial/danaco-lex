"""Rozbior strony dziennika na pozycje wedle znacznikow wydawcy.

Granice bierzemy wylacznie z dwoch elementow skladu drukowanych przez wydawcu:
paginy strony (`Monitor Polski Nr 64 - 2606 - Poz. 558, 559 i 560`) oraz
samodzielnego naglowka numeru pozycji stojacego w osobnym wierszu. Pagina mowi,
ktore pozycje stoja na stronie i w jakiej kolejnosci; naglowek mowi, w ktorym
miejscu strony kazda z nich sie zaczyna. Ciecie wchodzi tylko wtedy, gdy oba
elementy mowia to samo.
"""
import itertools
import re

_LIT = 'A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż'

# warstwa A: zapis czytelny
POZ_A = re.compile(rf'(?<![{_LIT}])P[Oo][Zz]\s*[.,]?\s*(?=\d)')
# warstwa B: warianty OCR (Poi., Poz , Póz., PO,z., P0z., Poż.)
POZ_B = re.compile(rf'(?<![{_LIT}])[PĘ][OoÓó0Qq][,. ]{{0,2}}[zZżŹźiIіlj1]\s*[.,]?\s*(?=\d)')

# warstwa C: pagina zlozona malymi literami albo z zerem zamiast O — `poz. 1498`,
# `p0z. 517`. Ryzyko powolania w tresci (`(Dz. U. Nr 8, poz. 180)`) zdejmuje
# warunek ksztaltu paginy: krotki wiersz, bez nawiasu i bez `Dz.U` przed.
POZ_C = re.compile(rf'(?<![{_LIT}])[Pp][Oo0][Zz]\s*[.,]?\s*(?=\d)')

NUMERY = re.compile(r'\d+')
NAGLOWEK = re.compile(r'^[ \t]{0,24}(\d{1,4})[.,)]?[ \t]*$')


def _numery(ogon):
    """Odczytaj wykaz pozycji stojacy za znacznikiem."""
    m = re.match(r'[\d\s.,;\-–—iI]{1,40}', ogon)
    if not m:
        return []
    frag = m.group(0).split('\n')[0]
    sur = NUMERY.findall(frag)
    if not sur:
        return []
    n = [int(x) for x in sur]
    if re.search(r'\d\s*[-–—]\s*\d', frag) and len(n) == 2 and 0 < n[1] - n[0] <= 30:
        n = list(range(n[0], n[1] + 1))
    wyn = []
    for x in n:
        if x not in wyn:
            wyn.append(x)
    return wyn


def _jest_pagina(tekst, poczatek, start):
    """Czy znacznik stoi w wierszu paginy, a nie w powolaniu w tresci."""
    koniec = tekst.find('\n', start)
    koniec = len(tekst) if koniec == -1 else koniec
    if koniec - poczatek > 130:
        return False
    przed = tekst[poczatek:start]
    if '(' in przed:
        return False
    ogolony = re.sub(rf'[^{_LIT}]', '', przed[-30:]).lower()
    return not ogolony.endswith('dzu')


def znaczniki(tekst, warstwa_b=False, male_litery=False):
    """[(poczatek wiersza paginy, [numery pozycji])] w kolejnosci wystapienia."""
    wzor = POZ_C if male_litery else (POZ_B if warstwa_b else POZ_A)
    wyn = []
    for m in wzor.finditer(tekst):
        n = _numery(tekst[m.end():m.end() + 48])
        if not n:
            continue
        p = max(tekst.rfind('\n', 0, m.start()) + 1, tekst.rfind('\f', 0, m.start()) + 1)
        if not _jest_pagina(tekst, p, m.start()):
            continue
        wyn.append((p, n))
    return wyn


def strony(tekst, warstwa_b=False, scal_bez_paginy=False, male_litery=False):
    """[(poczatek, koniec, [numery pozycji z paginy])] — podzial na strony.

    `scal_bez_paginy` dolacza strone bez paginy do sasiadki, ktora ja ma —
    wydawca drukuje pagine naprzemiennie, a OCR gubi ja na pojedynczej stronie.
    """
    zn = znaczniki(tekst, warstwa_b, male_litery)
    if not zn:
        return []
    if '\f' in tekst:
        gran = [0]
        i = tekst.find('\f')
        while i != -1:
            gran.append(i + 1)
            i = tekst.find('\f', i + 1)
    else:
        gran = sorted({0} | {p for p, _ in zn})
    gran.append(len(tekst))
    gran = [x for i, x in enumerate(gran) if i == 0 or i == len(gran) - 1 or tekst[x:gran[i + 1]].strip()]
    wyn = []
    for a, b in itertools.pairwise(gran):
        nums = []
        for p, n in zn:
            if a <= p < b:
                for x in n:
                    if x not in nums:
                        nums.append(x)
        wyn.append((a, b, nums))
    if scal_bez_paginy:
        wyn = _scal_bez_paginy(wyn)
    return wyn


def _scal_bez_paginy(strony_pliku):
    """Dolacz strone bez paginy do poprzedniczki, a pierwsza do nastepniczki."""
    wyn = []
    for a, b, nums in strony_pliku:
        if not nums and wyn:
            wyn[-1] = (wyn[-1][0], b, wyn[-1][2])
        else:
            wyn.append((a, b, nums))
    while len(wyn) > 1 and not wyn[0][2]:
        wyn[1] = (wyn[0][0], wyn[1][1], wyn[1][2])
        wyn.pop(0)
    return wyn


def _naglowki(tekst, a, b):
    """[(offset poczatku wiersza, numer)] dla samodzielnych naglowkow pozycji."""
    wyn = []
    i = a
    while i < b:
        j = tekst.find('\n', i, b)
        j = b if j == -1 else j + 1
        wiersz = tekst[i:j].rstrip('\n').replace('\f', '')
        m = NAGLOWEK.match(wiersz)
        if m:
            wyn.append((i, int(m.group(1))))
        i = j
    return wyn


def podzial(tekst, warstwa_b=False, scal_bez_paginy=False, male_litery=False):
    """Podziel tekst na (numer pozycji, poczatek, koniec) albo zwroc (None, powod).

    Warunki przyjecia, wszystkie z zapisu wydawcy:
      - kazda strona ma pagine z co najmniej jednym numerem;
      - pozycje strony stoja w kolejnosci: przeniesienie z poprzedniej strony,
        potem te, ktore maja na tej stronie samodzielny naglowek numeru;
      - ta kolejnosc zgadza sie co do joty z wykazem z paginy;
      - pozycja ma na stronie najwyzej jeden naglowek, a jej strony stoja ciagiem.
    """
    st = strony(tekst, warstwa_b, scal_bez_paginy, male_litery)
    if not st:
        return None, 'brak-znacznika-poz'
    czesci = []
    niesiona = None
    for a, b, pag in st:
        if not pag:
            return None, 'strona-bez-paginy'
        nag = [(o, n) for o, n in _naglowki(tekst, a, b) if n in pag]
        if len(nag) != len({n for _, n in nag}):
            return None, 'dwa-naglowki-tej-samej-pozycji'
        oczekiwane = ([niesiona] if niesiona in pag else []) + [n for _, n in nag]
        if oczekiwane != pag:
            return None, 'naglowki-nie-zgadzaja-sie-z-pagina'
        odsylacze = [o for o, _ in nag]
        # bez przeniesienia z poprzedniej strony pagina nalezy do pierwszej pozycji
        granice = [a] + (odsylacze if niesiona in pag else odsylacze[1:]) + [b]
        for k, (p, q) in zip(oczekiwane, itertools.pairwise(granice)):
            czesci.append((k, p, q))
        niesiona = oczekiwane[-1]
    # strony jednej pozycji musza stac ciagiem
    kolejnosc = []
    for k, _, _ in czesci:
        if not kolejnosc or kolejnosc[-1] != k:
            kolejnosc.append(k)
    if len(kolejnosc) != len(set(kolejnosc)):
        return None, 'czesci-pozycji-nie-stoja-ciagiem'
    return czesci, None


def domkniete(czesci, tekst):
    """Numery pozycji, ktorych poczatek i koniec stoja w pliku.

    Poczatek jest dowiedziony samodzielnym naglowkiem numeru wewnatrz wlasnej
    czesci. Koniec - tym, ze po tej pozycji zaczyna sie w pliku nastepna.
    Pozycja ostatnia biegnie dalej na strone, ktorej plik nie obejmuje, a
    pozycja bez naglowka jest przeniesiona ze strony poprzedniej - obie sa
    urwane i nie wolno ich zapisac.
    """
    kolejnosc = []
    for k, _, _ in czesci:
        if not kolejnosc or kolejnosc[-1] != k:
            kolejnosc.append(k)
    if len(kolejnosc) < 2:
        return set()
    z_naglowkiem = set()
    for k, a, b in czesci:
        if any(n == k for _, n in _naglowki(tekst, a, b)):
            z_naglowkiem.add(k)
    return {k for k in kolejnosc[:-1] if k in z_naglowkiem}


def rozetnij(tekst, czlonkowie, warstwa_b=False, scal_bez_paginy=False, male_litery=False):
    """{numer pozycji: tekst} albo (None, powod). Podzial pokrywa caly plik."""
    cz, powod = podzial(tekst, warstwa_b, scal_bez_paginy, male_litery)
    if cz is None:
        return None, powod
    wyn = {}
    for k, a, b in cz:
        wyn[k] = wyn.get(k, '') + tekst[a:b]
    if sum(len(v) for v in wyn.values()) != len(tekst):
        return None, 'suma-czesci-nie-rowna-stronie'
    dom = domkniete(cz, tekst)
    wyn = {k: v for k, v in wyn.items() if k in dom and v.strip()}
    if not wyn:
        return None, 'zadna-czesc-nie-jest-domknieta'
    return wyn, None


def _podciag(a, b):
    it = iter(b)
    return all(x in it for x in a)


def rozetnij_luki(tekst, czlonkowie, warstwa_b=False, scal_bez_paginy=False, male_litery=False):
    """Warstwa dokladana: pagina wymienia pozycje, ktorej naglowek zzarl OCR.

    Granice bierzemy wylacznie z samodzielnych naglowkow; pozycja wymieniona
    w paginie, a pozbawiona naglowka, zostaje zlana z poprzedniczka. Zapisujemy
    wylacznie pozycje, ktorych poczatek i koniec sa dowiedzione naglowkiem
    wlasnym i naglowkiem nastepniczki z paginy - reszta byłaby zanieczyszczona
    tekstem pozycji, ktorej naglowka nie widac.
    """
    st = strony(tekst, warstwa_b, scal_bez_paginy, male_litery)
    if not st:
        return None, 'brak-znacznika-poz'
    porzadek, naglowki = [], []
    for a, b, pag in st:
        if not pag:
            return None, 'strona-bez-paginy'
        nag = [(o, n) for o, n in _naglowki(tekst, a, b) if n in pag]
        if not _podciag([n for _, n in nag], pag):
            return None, 'naglowki-nie-w-kolejnosci-paginy'
        for n in pag:
            if not porzadek or porzadek[-1] != n:
                porzadek.append(n)
        naglowki.extend(nag)
    if len(porzadek) != len(set(porzadek)):
        return None, 'pozycja-wraca-po-przerwie'
    z_nag = {n: o for o, n in naglowki}
    if len(z_nag) != len(naglowki):
        return None, 'dwa-naglowki-tej-samej-pozycji'
    granice = sorted(o for o, _ in naglowki) + [len(tekst)]
    wyn = {}
    for i, p in enumerate(porzadek[:-1]):
        if p not in z_nag or porzadek[i + 1] not in z_nag:
            continue
        o = z_nag[p]
        wyn[p] = tekst[o:granice[granice.index(o) + 1]]
    wyn = {k: v for k, v in wyn.items() if k in czlonkowie and v.strip()}
    if not wyn:
        return None, 'zadna-czesc-nie-jest-domknieta'
    return wyn, None


def rozetnij_krawedz(tekst, czlonkowie, warstwa_b=False, scal_bez_paginy=False, male_litery=False):
    """Warstwa dokladana: pagina rozstrzyga, gdzie naglowka brakuje na krawedzi.

    Pagina jest strona pewniejsza niz naglowki — OCR rzadziej psuje wiersz
    tytulowy strony niz numer wewnatrz lamu. Przyjmujemy plik, w ktorym wykaz
    z paginy ma naglowek dla kazdej pozycji **procz pierwszej**: poczatek
    pierwszej jest poczatkiem pliku, a koniec ostatniej koncem pliku, wiec
    liczba czesci zgadza sie z liczba pozycji wymienionych w paginie i podzial
    pokrywa plik bez reszty. Brak naglowka w srodku wykazu zlewalby dwie
    pozycje w jedna i tego nie przyjmujemy.
    """
    st = strony(tekst, warstwa_b, scal_bez_paginy, male_litery)
    if not st:
        return None, 'brak-znacznika-poz'
    porzadek, naglowki = [], []
    for a, b, pag in st:
        if not pag:
            return None, 'strona-bez-paginy'
        nag = [(o, n) for o, n in _naglowki(tekst, a, b) if n in pag]
        if not _podciag([n for _, n in nag], pag):
            return None, 'naglowki-nie-w-kolejnosci-paginy'
        for n in pag:
            if not porzadek or porzadek[-1] != n:
                porzadek.append(n)
        naglowki.extend(nag)
    if len(porzadek) != len(set(porzadek)) or len(porzadek) < 2:
        return None, 'pozycja-wraca-po-przerwie'
    z_nag = {n: o for o, n in naglowki}
    if len(z_nag) != len(naglowki):
        return None, 'dwa-naglowki-tej-samej-pozycji'
    brak = [n for n in porzadek if n not in z_nag]
    if brak != [porzadek[0]]:
        return None, 'naglowka-brakuje-nie-tylko-na-poczatku'
    granice = [0] + [z_nag[n] for n in porzadek[1:]] + [len(tekst)]
    if sorted(granice) != granice or len(granice) - 1 != len(porzadek):
        return None, 'liczba-czesci-nie-zgadza-sie-z-pagina'
    wyn = {p: tekst[a:b] for p, a, b in zip(porzadek, granice, granice[1:])}
    if sum(len(v) for v in wyn.values()) != len(tekst):
        return None, 'suma-czesci-nie-rowna-stronie'
    wyn = {k: v for k, v in wyn.items() if k in czlonkowie and v.strip()}
    if not wyn:
        return None, 'zadna-czesc-nie-nalezy-do-grupy'
    return wyn, None

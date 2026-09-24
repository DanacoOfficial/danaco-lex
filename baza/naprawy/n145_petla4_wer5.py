"""Naprawa 145, pętla 4 — poprawka po weryfikacji WER5 (tylko pliki wskazane w WER5-P1/P2/P3).

Zakres: suma wykazów WER5-P3-zniknely.tsv (bez wierszy „układ szpaltowy”), WER5-P2-prefiks-z-cudza-trescia.tsv,
WER5-P2-poczatek-bez-numeru-i-tytulu.tsv, WER5-P1-powod-niezgodny-z-dyskiem.tsv. Zmieniane są wyłącznie te pliki.

Dla każdego pliku z zakresu: własny początek (starty() z n145: numer w osobnym wierszu, pod nim rodzaj aktu; oba
detektory) i początek następnej pozycji ±10 liczone na ORYGINALE (kopia sprzed pętli 4). Treść wynikowa to ciągły
zakres wierszy oryginału [a, b), wyjściowo [własny początek, następna pozycja). Warunek zachowania: każdy odcinek
wiersza (szpalty rozdzielone ≥3 spacjami), który wypada poza [a, b), musi stać w treści któregoś pliku ±10 w postaci
KOŃCOWEJ (dysk po tej poprawce) — miarą weryfikatora WER5: ciąg wyrazów (dokładnie, rozdzielony na dwie-trzy części,
wyrazy przedzielone dowolnymi znakami niebędącymi literą) albo ten sam ciąg liter w układzie szpaltowym. Tak samo dla
odcinków wyciętych wcześniej z plików sąsiednich (dowolna pętla n145), które dziś mają miejsce tylko w plikach zakresu.
Odcinek bez miejsca wraca do pliku o NAJNIŻSZYM numerze z zakresu, który ma go w oryginale przed własnym początkiem
(bez cudzego początku po drodze) — pierwsza pozycja numeru; dopiero gdy takiego nie ma, do najbliższego pliku z nim
(także gdy trzeba zachować cudzy początek) — nic nie znika. Plik bez jednoznacznego własnego początku, zatrzymany
strażą pętli 4 albo taki, którego dysk nie jest ciągłym fragmentem oryginału, nie jest dalej cięty (tylko uzupełniany,
gdy trzeba oddać tekst).

Zapis: kopia bieżącej postaci do <katalog>/petla-4/akty/<ścieżka>, a gdy tam już leży oryginał sprzed pętli 4 —
do <katalog>/petla-4/poprawka-wer5/akty/<ścieżka>; nowa postać przez plik tymczasowy obok kopii i os.replace;
wiersz w MANIFEST.tsv z oznaczeniem „petla-4; poprawka WER5”. Bez --wykonaj: próba na sucho.
Użycie: python-lex n145_petla4_wer5.py [--wykonaj]
"""
import collections
import difflib
import json
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n145_ciecie_dzu_mp as n  # noqa: E402

KAT = n.KAT
AKTY = n.AKTY
OKNO = 10
WYNIKI = KAT + "/petla-4-wer5"
WYKAZY = ["WER5-P3-zniknely.tsv", "WER5-P2-prefiks-z-cudza-trescia.tsv",
          "WER5-P2-poczatek-bez-numeru-i-tytulu.tsv", "WER5-P1-powod-niezgodny-z-dyskiem.tsv"]
BACKUPY = ["akty", "petla-2/akty", "petla-3/akty", "petla-4/akty"]


# ── miara obecności jak w weryfikatorze WER5 (weryfikacja_p5.py, p5d, p5e) ──
def bo(t):
    return n.bez_ogonkow(t.lower()).replace("ł", "l")


def words(t):
    return re.findall(r"\w+", bo(t))


def odc(line):
    return [x for x in re.split(r"\s{3,}", line.strip()) if x.strip()]


class T:
    __slots__ = ("seq", "zb", "b", "cialo")

    def __init__(self, tekst, przed_cialem=""):
        ws = words(tekst)
        self.seq = " " + " ".join(ws) + " "
        self.zb = "".join(ws)
        self.b = bo(tekst)
        # indeks wyrazu, od którego idzie treść własnej pozycji (None: nie wiadomo — tekst nie służy za wzór treści)
        self.cialo = None if przed_cialem is None else len(words(przed_cialem))


def strict(ws, ts):
    if not ws:
        return True
    q = " " + " ".join(ws) + " "
    z = "".join(ws)
    return any(q in t.seq or z in t.zb for t in ts)


def split_ok(ws, ts):
    L = len(ws)
    if L < 4:
        return False
    for i in range(2, L - 1):
        if strict(ws[:i], ts) and strict(ws[i:], ts):
            return True
    for i in range(2, L - 3):
        if not strict(ws[:i], ts):
            continue
        for j in range(i + 2, L - 1):
            if strict(ws[i:j], ts) and strict(ws[j:], ts):
                return True
    return False


def _longest(z, T_, lo, hi):
    a, b = 0, len(z)

    def at(L):
        out = []
        pos = T_.find(z[:L], lo)
        while pos >= 0 and (hi is None or pos <= hi) and len(out) < 20:
            out.append(pos)
            pos = T_.find(z[:L], pos + 1)
        return out
    while a < b:
        m = (a + b + 1) // 2
        if at(m):
            a = m
        else:
            b = m - 1
    return a, at(a) if a else []


def fits(z, T_, lo, hi, k):
    if not z:
        return True
    if k == 0:
        return False
    L, poss = _longest(z, T_, lo, hi)
    if L < 12 and L != len(z):
        return False
    return any(fits(z[L:], T_, pos + L, pos + L + 2500, k - 1) for pos in poss)


def obecny(o, ts):
    ws = words(o)
    if not ws:
        return True
    if strict(ws, ts) or split_ok(ws, ts):
        return True
    rx = re.compile(r"\W*".join(re.escape(x) for x in ws))
    if any(rx.search(t.b) for t in ts):
        return True
    z = "".join(ws)
    return len(z) >= 12 and any(fits(z, t.zb, 0, None, 4) for t in ts)


def wariant(o, ts, cialo=False):
    """Wariant OCR: ≥0,8 wyrazów odcinka (najmniej 3 wyrazy) stoi w którymś tekście blisko siebie (okno 2×długość
    wokół najdłuższego wspólnego wyrazu; wyraz ucięty przeniesieniem pasuje do pełnego). Zwraca indeks tekstu albo None."""
    ws = words(o)
    L = len(ws)
    if L < 3:
        return None
    need = -(-4 * L // 5)

    def pasuje(a, pool):
        return a in pool or (len(a) >= 4 and any(b.startswith(a) for b in pool))
    kotwice = sorted(set(ws), key=len, reverse=True)[:3]
    for j, t in enumerate(ts):
        tw = t.seq.split()
        for k in kotwice:
            poz = [i for i, x in enumerate(tw) if x == k and (not cialo or (t.cialo is not None and i >= t.cialo))][:50]
            for p_ in poz:
                pool = collections.Counter(tw[max(0, p_ - 2 * L):p_ + 2 * L])
                trafione = 0
                for a in ws:
                    if pool[a] > 0:
                        pool[a] -= 1
                        trafione += 1
                    elif pasuje(a, [b for b, c in pool.items() if c > 0]):
                        trafione += 1
                if trafione >= need:
                    return j
    return None


def wariant_liter(o, ts, cialo=False):
    """Wariant OCR na poziomie liter: ≥0,8 liter odcinka (≥12 liter) pokrywają wspólne bloki (≥3 litery) z fragmentem
    tekstu wokół najdłuższego wspólnego wyrazu. Zwraca indeks tekstu albo None."""
    ws = words(o)
    z = "".join(ws)
    if len(z) < 12:
        return None
    L = len(ws)
    kotwice = [k for k in sorted(set(ws), key=len, reverse=True) if len(k) >= 4][:3]
    for j, t in enumerate(ts):
        tw = t.seq.split()
        for k in kotwice:
            for p_ in [i for i, x in enumerate(tw) if x == k and (not cialo or (t.cialo is not None and i >= t.cialo))][:50]:
                okno_ = "".join(tw[max(0, p_ - 2 * L - 2):p_ + 2 * L + 2])
                sm = difflib.SequenceMatcher(None, z, okno_, autojunk=False)
                if sum(b.size for b in sm.get_matching_blocks() if b.size >= 3) >= 0.8 * len(z):
                    return j
    return None


# tekst numeru (winieta, spis treści, nagłówek strony, stopka wydawcy) — nie treść żadnej pozycji
NUMEROWY = re.compile(r"(DZIENNIK|MONITOR|URZ.DOWY|RZECZYPOSPOLITEJ|Dziennik Ustaw|Monitor Polski|Warszawa,? dnia|"
                      r"^\W*Nr\.?\s*\d|r\.\s*Nr\.?\s*\d+\W*$|^\W*Poz\.|Poz\.\s*\d+\s*(i|,)\s*\d|TRE[SŚ][CĆ]|\.\s?\.\s?\.|"
                      r"[—–-]\s*\d+\s*[—–-]|^\s*\d{1,5}\s*[—–-]\s|[a-ząćęłńóśźż)]\s(?!19\d\d\b|20\d\d\b)\d{2,5}\s*$|\.\s?\.\s*\d{1,5}\s*$|Egzemplarze|prenumerat|Wydawnictw)")


SPIS = re.compile(r"^\s*[\dlIO'’]{1,5}\s*\W{0,4}\s*[-—–]")  # wpis spisu treści z zepsutym numerem („3'78 ,-- z”)


NUMEROWY2 = re.compile(r"(Op[lł]ata\s*\.?\s*pocztow|rycza[lł]t|arsza\s?wa,?\s*dnia|og[lł]osze|Cena\b|Redakcj|Administracj|"
                       r"WYCHODZI|Oddzia[lł]y|Telefon|Konto czekowe|DZIA[LŁ] URZ|[_~]{5,}|-{5,})")
NAGLOWEK_AKTU = re.compile(r"^\W*(ROZPORZ|USTAWA|OBWIESZ|ZARZ|UCHWA|DEKRET|POSTANOW|UMOWA|KONWENC|O[SŚ]WIADCZ|PROTOK|"
                           r"KOMUNIKAT|ORZECZ|WYROK|OG[LŁ]OSZ|SPROSTOW|ANEKS|POROZUM|KODEKS|REGULAMIN|STATUT|ZA[LŁ][AĄ]CZNIK)")


def numerowy(o):
    """Odcinek wygląda na tekst numeru: winietę, spis, nagłówek strony, stopkę wydawcy (także w zepsutym OCR)."""
    if NUMEROWY.search(o) or NUMEROWY2.search(o) or SPIS.match(o):
        return True
    litery = [c for c in o if c.isalpha()]
    return len(litery) >= 5 and sum(c.isupper() for c in litery) / len(litery) >= 0.6 and not NAGLOWEK_AKTU.match(o)


def tekst_numeru(wiersze):
    """Indeksy wierszy, które są tekstem numeru: wiersz „numerowy” albo wiersz wewnątrz skupiska takich wierszy
    (co najmniej dwa, przerwy nie dłuższe niż 3 niepuste wiersze) — winieta i spis treści z wierszami ciągu dalszego."""
    num = [i for i, w in enumerate(wiersze) if w.strip() and any(numerowy(o) for o in odc(w))]
    out = set(num)
    grupa = []
    for i in num + [None]:
        if grupa and (i is None or len([j for j in range(grupa[-1] + 1, i) if wiersze[j].strip()]) > 3):
            if len(grupa) >= 2:
                out |= set(range(grupa[0], grupa[-1] + 1))
            grupa = []
        if i is not None:
            grupa.append(i)
    return out


# ── pomocnicze ──
def tresc_wiersze(txt):
    d = n.podziel(txt)
    return (d[0], d[1]) if d else (None, None)


def zakres_w_oryginale(tresc_org, tresc_cur):
    """(a0, b0) — wiersze oryginału, których ciągłym fragmentem jest bieżąca treść; None, gdy nie jest."""
    t = tresc_cur.rstrip()
    if not t.strip():
        return None
    idx = tresc_org.find(t)
    while idx >= 0 and not (idx == 0 or tresc_org[idx - 1] == "\n"):
        idx = tresc_org.find(t, idx + 1)
    if idx < 0:
        return None
    a0 = tresc_org.count("\n", 0, idx)
    return a0, a0 + t.count("\n") + 1


def wczytaj_manifest():
    zm = collections.defaultdict(list)
    for w in open(KAT + "/MANIFEST.tsv", encoding="utf-8"):
        c = w.rstrip("\n").split("\t")
        if len(c) >= 4 and c[0] == "zmiana":
            zm[c[1].removeprefix("akty/")].append((c[2], c[3]))
    return zm


def zakres():
    out = set()
    for f in WYKAZY:
        for w in open(os.path.join(KAT, f), encoding="utf-8"):
            c = w.rstrip("\n").split("\t")
            if not c[0].startswith("akty/"):
                continue
            if f.startswith("WER5-P3") and len(c) > 2 and "szpaltowym" in c[2]:
                continue
            out.add(c[0].removeprefix("akty/"))
    return sorted(out)


def plan_rocznika(arg):
    katalog, zak, domy, zmiany = arg
    pliki = {}
    for e in os.scandir(os.path.join(AKTY, katalog)):
        m = re.match(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$", e.name)
        if m:
            pliki[int(m.group(3))] = e.path
    rok = int(katalog.split("/")[1])
    S = {}
    raport = []
    zak_q = {int(n.rok_katalog(p).group(5)) for p in zak}
    domy = [p for p in domy if any(abs(int(n.rok_katalog(p).group(5)) - q) <= OKNO for q in zak_q)]
    for p in zak + domy:
        tylko_dom = p not in zak
        q = int(n.rok_katalog(p).group(5))
        cur = open(pliki[q], encoding="utf-8").read()
        zm4 = [b for b, info in zmiany.get(p, []) if info.startswith("petla-4")]
        inne = [b for b, info in zmiany.get(p, []) if not info.startswith("petla-4")]
        org = open(zm4[0], encoding="utf-8").read() if zm4 else cur
        m_org, t_org = tresc_wiersze(org)
        m_cur, t_cur = tresc_wiersze(cur)
        rz = zakres_w_oryginale(t_org, t_cur) if t_cur is not None else None
        if inne or m_org != m_cur or rz is None:
            if not tylko_dom:
                raport.append((p, "pominiety", "dysk-nie-jest-fragmentem-oryginalu" if not inne else "wczesniejsza-zmiana-spoza-petli-4"))
            continue
        w = t_org.split("\n")
        st = n.starty(t_org)
        own = sorted({i for i, k in st if k == q})
        obce = sorted({i for i, k in st if k != q and 0 < abs(k - q) <= OKNO})
        d = {"p": p, "q": q, "org": org, "cur": cur, "metr": m_org, "tresc": t_org, "w": w, "obce": obce,
             "a0": rz[0], "b0": rz[1], "uwagi": [], "dom": tylko_dom}
        if tylko_dom:  # plik z wykazu pętli 4 spoza zakresu WER5: nie jest docinany, może tylko przyjąć tekst numeru
            d["s"] = own[0] if len(own) == 1 else None
            d["e"] = min([i for i in obce if d["s"] is not None and i > d["s"]], default=len(w))
            d["a"], d["b"] = rz
        elif len(own) != 1:
            d["s"] = None
            d["uwagi"].append("brak-jednoznacznego-poczatku" if not own else "wiele-poczatkow")
            d["a"], d["b"] = rz
        else:
            s = own[0]
            e = min([i for i in obce if i > s], default=len(w))
            d["s"], d["e"] = s, e
            straz = None
            if rok >= 2000 and n.gole_naglowki(w, st):
                straz = "tresc-przed-naglowkiem"
            elif n.slow_pod_naglowkiem(w, s, e) < 15:
                straz = "sam-naglowek-pozycji"
            elif n.drugi_akt(w, s, e):
                straz = "w-obszarze-drugi-akt"
            elif rok >= 2000 and not n.naglowek_z_trescia(w, s, e):
                straz = "tresc-nie-pod-naglowkiem"
            else:
                tyt = {x: n.tytul(open(pliki[x], encoding="utf-8").read()) for x in range(q - 3, q + 4) if x in pliki}
                zg = n.zgodnosc_tytulu(w[s:e], tyt.get(q, ""), {x: t for x, t in tyt.items() if x != q})
                if zg:
                    straz = "tresc-niezgodna-z-tytulem-" + zg
            if straz:
                d["uwagi"].append("straz:" + straz)
                d["a"], d["b"] = rz
            else:
                d["a"], d["b"] = s, e
        S[q] = d
    # teksty końcowe: pliki spoza zakresu = dysk; z zakresu = oryginał[a:b]
    cache_dysk = {}

    def dysk(x):
        if x not in cache_dysk:
            if x not in pliki:
                cache_dysk[x] = None
            else:
                t = tresc_wiersze(open(pliki[x], encoding="utf-8").read())[1] or ""
                own = sorted({i for i, k in n.starty(t) if k == x})
                if len(own) == 1:
                    pc = "\n".join(t.split("\n")[:own[0]])
                else:  # tekst bez numeru pozycji: treścią jest całość tylko wtedy, gdy zaczyna się nagłówkiem aktu
                    pierwszy = next((w for w in t.split("\n") if w.strip()), "")
                    pc = "" if NAGLOWEK_AKTU.match(pierwszy) or n.naglowek_rodzaju(pierwszy) else None
                cache_dysk[x] = T(t, pc)
        return cache_dysk[x]
    F = {}

    def fin(x):
        if x in S:
            if x not in F:
                d = S[x]
                pc = None if d["s"] is None else ("\n".join(d["w"][d["a"]:d["s"]]) if d["s"] > d["a"] else "")
                F[x] = T("\n".join(d["w"][d["a"]:d["b"]]), pc)
            return F[x]
        return dysk(x)

    def okno(c):
        return [x for x in range(c - OKNO, c + OKNO + 1) if x in pliki]

    # ograniczenia: (odcinek, środek okna, źródło, wiersz)
    ogr = []
    for q, d in S.items():
        if d["dom"]:
            continue
        tn = tekst_numeru(d["w"])
        for i, line in enumerate(d["w"]):
            for o in odc(line):
                ogr.append((o, q, q, i, i in tn))
    # pliki sąsiednie zmienione w n145: odcinki wycięte, które dziś stoją tylko w plikach zakresu
    blisko = {x for q in S if not S[q]["dom"] for x in range(q - OKNO, q + OKNO + 1)} - {q for q in S if not S[q]["dom"]}
    zal = 0
    for x in sorted(blisko):
        if x not in pliki:
            continue
        p = f"{katalog}/{os.path.basename(pliki[x])}"
        if p not in zmiany:
            continue
        kop = sorted(zmiany[p], key=lambda z: next((i for i, b in enumerate(BACKUPY) if f"/{b}/" in z[0]), 9))[0][0]
        try:
            t_o = tresc_wiersze(open(kop, encoding="utf-8").read())[1]
        except FileNotFoundError:
            continue
        t_c = tresc_wiersze(open(pliki[x], encoding="utf-8").read())[1]
        rz = zakres_w_oryginale(t_o, t_c)
        if rz is None:
            raport.append((p, "sasiad-poza-zakresem", "dysk-nie-jest-fragmentem-oryginalu (odcinki nie sprawdzane)"))
            continue
        wo = t_o.split("\n")
        tn = tekst_numeru(wo)
        okn = okno(x)
        stale = [dysk(y) for y in okn if y not in S or S[y]["dom"]]
        ruchome = [y for y in okn if y in S and not S[y]["dom"]]
        if not ruchome:
            continue
        for i in list(range(0, rz[0])) + list(range(rz[1], len(wo))):
            for o in odc(wo[i]):
                if obecny(o, stale):
                    continue
                if not obecny(o, [dysk(y) for y in okn]):
                    raport.append((p, "sasiad-poza-zakresem-juz-brak", o[:120]))
                    continue  # strata sprzed tej poprawki, poza zakresem — tylko w raporcie
                ogr.append((o, x, x, i, i in tn))
                zal += 1
    # punkt stały
    rundy = 0
    nierozw = []
    warianty = []
    while True:
        rundy += 1
        zmiana = False
        for o, c, src, i, numeru in ogr:
            okn = okno(c)
            if obecny(o, [fin(y) for y in okn]):
                continue
            ws = words(o)
            if not numeru:
                # treść aktu: wariant OCR (≥0,8), który stoi w treści WŁASNEJ pozycji sąsiada, nie wraca do obcego pliku
                tsw = [fin(y) for y in okn]
                j = wariant(o, tsw, cialo=True)
                j = wariant_liter(o, tsw, cialo=True) if j is None else j
                if j is not None:
                    if (src, i, o) not in [(v[1], v[2], v[3]) for v in warianty]:
                        warianty.append((c, src, i, o, okn[j]))
                    continue
            kand = []
            for g in sorted(y for y in okn if y in S):
                dg = S[g]
                ks = []
                for k in list(range(0, dg["a"])) + list(range(dg["b"], len(dg["w"]))):
                    if o in odc(dg["w"][k]) or strict(ws, [T(dg["w"][k])]):
                        ks.append(k)
                if not ks and g == src and src in S:
                    ks = [i]
                for k in ks:
                    if k < dg["a"]:  # przed zachowaną treścią: cudze początki w [k, własny początek)
                        s0 = dg["s"] if dg["s"] is not None else dg["a"]
                        nob = sum(1 for j in dg["obce"] if k <= j < s0)
                        dok = dg["a"] - k
                        strona = "a"
                    else:  # za zachowaną treścią: cudze początki w [b, k]
                        nob = sum(1 for j in dg["obce"] if dg["b"] <= j <= k)
                        dok = k + 1 - dg["b"]
                        strona = "b"
                    # czyste miejsce (bez cudzego początku) — najniższy numer, czyli pierwsza pozycja numeru;
                    # brudne — najmniej cudzych początków, potem najmniej dołożonych wierszy
                    klucz = (0, g, dok) if nob == 0 else (1, nob, dok, g)
                    kand.append((klucz, g, strona, k, nob))
            if not kand:
                if (c, src, i, o) not in nierozw:
                    nierozw.append((c, src, i, o))
                continue
            best = min(kand)
            if best[0][0] > 0:  # bez czystego miejsca: wariant OCR u sąsiada (≥0,8) wystarcza, cudzy początek nie wraca
                tsw = [fin(y) for y in okn]
                j = wariant(o, tsw)
                j = wariant_liter(o, tsw) if j is None else j
                if j is not None:
                    if (src, i, o) not in [(v[1], v[2], v[3]) for v in warianty]:
                        warianty.append((c, src, i, o, okn[j]))
                    continue
            _, g, strona, k, nob = best
            if strona == "a":
                S[g]["a"] = k
            else:
                S[g]["b"] = k + 1
            S[g]["uwagi"].append(f"oddany-tekst:{'przed' if strona == 'a' else 'za'}:{k}")
            S[g].setdefault("oddane", []).append((nob, src, i, o[:100]))
            F.pop(g, None)
            zmiana = True
        if not zmiana or rundy > 50:
            break
    wynik = []
    for q, d in sorted(S.items()):
        a, b = d["a"], d["b"]
        obce_w = [j for j in d["obce"] if a <= j < b]
        s = d["s"]
        pref = [d["w"][j].strip()[:80] for j in range(a, s) if d["w"][j].strip()] if s is not None else []
        if (a, b) == (d["a0"], d["b0"]):
            if d["dom"]:
                continue
            nowa = None
        elif (a, b) == (0, len(d["w"])):
            nowa = d["org"]
        else:
            t = "\n".join(d["w"][a:b])
            if not t.strip() or t not in d["tresc"]:
                wynik.append({"p": d["p"], "decyzja": "blad-ciaglosci", "uwagi": d["uwagi"]})
                continue
            nowa = d["metr"] + t.rstrip() + "\n"
        wynik.append({"p": d["p"], "decyzja": "bez-zmian" if nowa is None else "zmiana", "nowa": nowa, "cur": d["cur"],
                      "a": a, "b": b, "a0": d["a0"], "b0": d["b0"], "s": s, "e": d.get("e"), "n": len(d["w"]),
                      "obce_w_tresci": len(obce_w), "prefiks_niepustych": len(pref), "prefiks": pref[:4],
                      "uwagi": sorted(set(d["uwagi"]) | ({"dom-tekstu-numeru"} if d["dom"] else set())),
                      "oddane": d.get("oddane", []), "dom": d["dom"]})
    return {"katalog": katalog, "wynik": wynik, "raport": raport, "nierozw": nierozw, "rundy": rundy, "warianty": warianty,
            "ogr": len(ogr), "zalezne_sasiadow": zal}


def main():
    wykonaj = "--wykonaj" in sys.argv
    zak = zakres()
    zmiany = wczytaj_manifest()
    kol = n.wczytaj_kolizje()
    grupy = collections.defaultdict(list)
    pomin = []
    for p in zak:
        if p in kol:
            pomin.append((p, "kolizja z pierwszą orkiestrą"))
        elif not os.path.exists(os.path.join(AKTY, p)):
            pomin.append((p, "znikl"))
        else:
            grupy[os.path.dirname(p)].append(p)
    zm_g = {k: v for k, v in zmiany.items()}
    wer4 = [w.split("\t")[0].removeprefix("akty/") for w in open(KAT + "/WER4-P1-tekst-sasiada-watpliwy.tsv", encoding="utf-8") if w.strip()]
    domy = collections.defaultdict(list)
    for p in wer4:
        if p not in zak and p not in kol and os.path.exists(os.path.join(AKTY, p)):
            domy[os.path.dirname(p)].append(p)
    wyniki = []
    with ProcessPoolExecutor(10) as ex:
        for r in ex.map(plan_rocznika, [(k, v, domy.get(k, []), zm_g) for k, v in sorted(grupy.items())]):
            wyniki.append(r)
    os.makedirs(WYNIKI, exist_ok=True)
    dec = [x for r in wyniki for x in r["wynik"]]
    licz = collections.Counter(x["decyzja"] for x in dec)
    licz["zakres"] = len(zak)
    licz["pominiete"] = len(pomin) + sum(len([y for y in r["raport"] if y[1] == "pominiety"]) for r in wyniki)
    licz["nierozwiazane-odcinki"] = sum(len(r["nierozw"]) for r in wyniki)
    json.dump({"wyniki": [{**r, "wynik": [{k: v for k, v in x.items() if k not in ("nowa", "cur")} for x in r["wynik"]]}
                          for r in wyniki], "pomin": pomin},
              open(WYNIKI + ("/plan.json" if wykonaj else "/plan-na-sucho.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0)
    if wykonaj:
        kol2 = n.wczytaj_kolizje()
        mf = open(KAT + "/MANIFEST.tsv", "a", encoding="utf-8")
        zrobione = 0
        for x in dec:
            p = x["p"]
            if x["decyzja"] != "zmiana":
                mf.write(f"petla-4-bez-zmian\takty/{p}\t-\tpetla-4; poprawka WER5; {x['decyzja']}; "
                         f"{','.join(x['uwagi']) or '-'}; plik bez zmian\n")
                continue
            src = os.path.join(AKTY, p)
            teraz = open(src, encoding="utf-8").read()
            if p in kol2 or teraz != x["cur"]:
                mf.write(f"petla-4-bez-zmian\takty/{p}\t-\tpetla-4; poprawka WER5; kolizja: plik zmieniony w trakcie; plik bez zmian\n")
                licz["kolizja-w-trakcie"] += 1
                continue
            cel = os.path.join(KAT, "petla-4", "akty", p)
            if os.path.exists(cel):
                cel = os.path.join(KAT, "petla-4", "poprawka-wer5", "akty", p)
            if os.path.exists(cel):
                mf.write(f"petla-4-bez-zmian\takty/{p}\t-\tpetla-4; poprawka WER5; kopia juz istnieje: {cel}; plik bez zmian\n")
                licz["kopia-istnieje"] += 1
                continue
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            shutil.copy2(src, cel)
            tmp = cel + ".nowy.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(x["nowa"])
            os.replace(tmp, src)
            mf.write(f"zmiana\takty/{p}\t{cel}\tpetla-4; poprawka WER5; wiersze tresci oryginalu {x['a']}-{x['b']} z {x['n']} "
                     f"(poprzednio {x['a0']}-{x['b0']}; wlasny poczatek {x['s']}, nastepna pozycja {x['e']}); "
                     f"{','.join(x['uwagi']) or '-'}\n")
            mf.flush()
            zrobione += 1
        mf.close()
        licz["zmienionych"] = zrobione
        # wykaz pominiętych: wpisy plików zmienionych tu usunięte, pliki zakresu bez zmian z bieżącym powodem
        stary = KAT + "/POMINIETE.tsv"
        if not os.path.exists(KAT + "/POMINIETE-przed-petla-4-wer5.tsv"):
            shutil.copy2(stary, KAT + "/POMINIETE-przed-petla-4-wer5.tsv")
        zmienione = {x["p"] for x in dec if x["decyzja"] == "zmiana"}
        bez = {x["p"]: x for x in dec if x["decyzja"] != "zmiana"}
        wiersze = []
        for w in open(stary, encoding="utf-8"):
            c = w.rstrip("\n").split("\t")
            p = c[1].removeprefix("akty/") if len(c) > 1 else ""
            if p in zmienione:
                continue
            if p in bez and any(u.startswith("straz:") for u in bez[p]["uwagi"]):
                u = next(u for u in bez[p]["uwagi"] if u.startswith("straz:"))[6:]
                w = f"{u}\takty/{p}\tpetla-4; poprawka WER5; plik bez zmian\n"
            wiersze.append(w)
        tmp = stary + ".nowy.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.writelines(wiersze)
        os.replace(tmp, stary)
    # wykazy wyniku
    sfx = "" if wykonaj else "-na-sucho"
    with open(WYNIKI + f"/DECYZJE{sfx}.tsv", "w", encoding="utf-8") as f:
        f.write("sciezka\tdecyzja\twiersze_przed\twiersze_po\twlasny_poczatek\tprefiks_niepustych\tcudze_poczatki\tuwagi\n")
        for x in dec:
            f.write(f"akty/{x['p']}\t{x['decyzja']}{' (dom tekstu numeru)' if x.get('dom') else ''}\t{x['a0']}-{x['b0']}\t"
                    f"{x['a']}-{x['b']}\t{x['s']}\t{x['prefiks_niepustych']}\t{x['obce_w_tresci']}\t{','.join(x['uwagi'])}\n")
    with open(WYNIKI + f"/WARIANTY-OCR{sfx}.tsv", "w", encoding="utf-8") as f:
        f.write("sciezka\twiersz_oryginalu\todcinek_wyciety\twariant_w_poz\n")
        for r in wyniki:
            pre = "DzU" if r["katalog"].startswith("dziennik") else "MP"
            for c, src, i, o, gdzie in r["warianty"]:
                f.write(f"akty/{r['katalog']}/{pre}_{r['katalog'][-4:]}_{src}.txt\t{i}\t{o}\t{gdzie}\n")
    with open(WYNIKI + f"/STRATY-SPRZED-POPRAWKI{sfx}.tsv", "w", encoding="utf-8") as f:
        f.write("sciezka\todcinek (wyciety wczesniej z pliku spoza zakresu; nie stoi w zadnym obecnym pliku +-10)\n")
        for r in wyniki:
            for p, k, o in r["raport"]:
                if k == "sasiad-poza-zakresem-juz-brak":
                    f.write(f"akty/{p}\t{o}\n")
    print(json.dumps(licz, ensure_ascii=False, indent=1))
    for r in wyniki:
        for y in r["raport"]:
            print("RAPORT", *y, sep="\t")
        for y in r["nierozw"]:
            print("NIEROZW", r["katalog"], *y, sep="\t")


if __name__ == "__main__":
    main()

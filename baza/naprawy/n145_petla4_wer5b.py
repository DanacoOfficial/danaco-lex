"""Naprawa 145, pętla 4 — poprawka WER5b (tylko pliki wskazane po poprawce WER5).

Zakres: suma wykazów WER5-po-poprawce-P1-cudza-tresc-bez-wpisu-w-pominietych.tsv, WER5-po-poprawce-P2-winieta-spis-
przed-poczatkiem.tsv i WER5-po-poprawce-P3-wiersze-bez-miejsca.tsv. Zmieniane są wyłącznie te pliki.

Oryginał pliku to najwcześniejsza kopia z MANIFEST.tsv (postać sprzed n145); treść wynikowa to ciągły zakres jego
wierszy [a, b). Kroki:
  1. Plik pierwszej pozycji numeru (najniższa pozycja o tym samym „nr” w metryczce): winieta i spis numeru stoją
     w nim w całości — `a` wraca do pierwszego niepustego wiersza oryginału, o ile po drodze nie ma cudzego początku.
     Pętla 4 ucinała górę winiety („MONITOR POLSKI”, „Warszawa, dnia …”), bo te same słowa stały w winietach INNYCH
     numerów ±10; słowa numeru sąsiedniego nie są tekstem tego numeru.
  2. Cięcie prefiksu do własnego początku tam, gdzie prefiks to w całości treść pozycji sąsiedniej, która stoi na
     dysku w jej własnym pliku (CIECIA niżej; każdy wiersz sprawdzany przed zapisem).
  3. Wiersz wycięty wcześniej, którego nie ma nigdzie ±10 (ani dokładnie, ani ciągiem słów, ani w metryczce, ani jako
     wariant OCR), wraca do pliku zakresu, który ma go w oryginale tuż za/przed zachowaną treścią bez cudzego początku
     po drodze (najpierw pierwsza pozycja numeru, potem najmniej dołożonych wierszy).
  4. Plik, który po tym nadal niesie treść cudzej pozycji albo tekst numeru poza pierwszą pozycją, dostaje wiersz
     w POMINIETE.tsv z powodem.
Zapis: kopia bieżącej postaci do <katalog>/petla-4/poprawka-wer5b/akty/<ścieżka>; nowa postać przez plik tymczasowy na tym samym dysku i os.replace; wiersz
w MANIFEST.tsv z oznaczeniem „petla-4; poprawka WER5b”. Bez --wykonaj: próba na sucho.
Użycie: python-lex n145_petla4_wer5b.py [--wykonaj]
"""
import collections
import json
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n145_ciecie_dzu_mp as n  # noqa: E402
import n145_petla4_wer5 as w5  # noqa: E402

KAT = n.KAT
AKTY = n.AKTY + "/"
OKNO = 10
WYNIKI = KAT + "/petla-4-wer5b"
WYKAZY = ["WER5-po-poprawce-P1-cudza-tresc-bez-wpisu-w-pominietych.tsv",
          "WER5-po-poprawce-P2-winieta-spis-przed-poczatkiem.tsv",
          "WER5-po-poprawce-P3-wiersze-bez-miejsca.tsv"]
KOPIA = "petla-4/poprawka-wer5b/akty"  # osobny katalog kopii tego biegu (petla-4/akty i poprawka-wer5 zajęte)
ZNACZNIK = "petla-4; poprawka WER5b"

# Prefiks = treść pozycji sąsiedniej, która stoi w jej własnym pliku; odstępstwa to warianty OCR albo nagłówek druku,
# którego brzmienie niesie metryczka („Tytuł:”) pliku tej pozycji. Wiersze sprawdzane przed zapisem (sprawdz_ciecie).
CIECIA = {
    "dziennik-ustaw/2003/DzU_2003_62.txt": 61,   # wyrok TK K 24/01 — plik poz. 61 (tekst TK, „Szałygo”)
    "dziennik-ustaw/2005/DzU_2005_405.txt": 404,  # rozporządzenie poz. 404 („dźwignice” zamiast „dêwignice”)
}


# ── miara obecności weryfikatora WER5 (słowa bez ogonków, ciąg dokładny, podział szpalt, trójki słów) ──
class H:
    __slots__ = ("seq", "zb", "tri", "norm")

    def __init__(self, t):
        ws = w5.words(t)
        self.seq = " " + " ".join(ws) + " "
        self.zb = "".join(ws)
        self.tri = {tuple(ws[i:i + 3]) for i in range(len(ws) - 2)}
        self.norm = " ".join(t.split())


def fuzzy(ws, hs):
    if len(ws) < 3:
        return all(any((" " + x + " ") in h.seq for h in hs) for x in ws)
    tr = [tuple(ws[i:i + 3]) for i in range(len(ws) - 2)]
    return max((sum(x in h.tri for x in tr) / len(tr) for h in hs), default=0) >= 0.8


def check_line(ln, hs):
    """0 dokładnie (ciąg słów), 1 odcinki/podział szpalt, 2 tylko wariant (trójki ≥0,8), 3 brak."""
    ws = w5.words(ln)
    if not ws or w5.strict(ws, hs):
        return 0
    lvl = 1
    for o in w5.odc(ln):
        w2 = w5.words(o)
        if not w2 or w5.strict(w2, hs) or w5.split_ok(w2, hs):
            continue
        if fuzzy(w2, hs):
            lvl = 2
            continue
        return 3
    return lvl


def lev1(a, b):
    """Czy wyrazy różnią się najwyżej jedną literą (zamiana, wstawka, ubytek)."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


def wariant_slow(o, hs):
    """Ten sam ciąg wyrazów u sąsiada, w którym wyrazy od 5 liter mogą różnić się jedną literą (błąd OCR:
    „Szatygo”/„Szałygo”, „Ofechowski”/„Olechowski”); co najmniej 2 wyrazy, ≥60 % dokładnie równych."""
    ws = w5.words(o)
    L = len(ws)
    if L < 2:
        return False
    for h in hs:
        tw = h.seq.split()
        for i in range(len(tw) - L + 1):
            if tw[i] != ws[0] and not (len(ws[0]) >= 5 and lev1(ws[0], tw[i])):
                continue
            rowne = 0
            for a, b in zip(ws, tw[i:i + L]):
                if a == b:
                    rowne += 1
                elif not (len(a) >= 5 and len(b) >= 5 and lev1(a, b)):
                    break
            else:
                if rowne * 5 >= 3 * L:
                    return True
    return False


def status(ln, okn, tresci, pelne, wt):
    """(stan, gdzie): dokladnie | slowa | metryczka | szpalty | wariant | brak — wobec plików okna (treść na dysku)."""
    nl = " ".join(ln.split())
    if not nl:
        return "pusty", []
    g = [x for x in okn if nl in tresci[x].norm]
    if g:
        return "dokladnie", g
    lv = check_line(ln, [tresci[x] for x in okn])
    if lv <= 1:
        return "slowa", [x for x in okn if check_line(ln, [tresci[x]]) <= 1][:5]
    g = [x for x in okn if check_line(ln, [pelne[x]]) <= 1]
    if g:
        return "metryczka", g
    # układ szpaltowy: każdy odcinek wiersza stoi w pliku sąsiada ciągiem liter rozbitym szpaltą (miara p5e weryfikatora)
    g = [x for x in okn if all(w5.obecny(o, [wt[x]]) for o in w5.odc(ln))]
    if g:
        return "szpalty", g
    # wariant OCR: trójki słów ≥0,8 (miara weryfikatora), ≥0,8 słów odcinka blisko siebie u sąsiada albo ten sam ciąg
    # wyrazów z pojedynczymi literami przekłamanymi (wariant_slow); bez miary
    # literowej (wariant_liter), która brała „nadkomisarzom” za „podkomisarzowi”
    g = [x for x in okn if lv == 2 and check_line(ln, [tresci[x]]) <= 2]
    ok = lv == 2
    for o in w5.odc(ln):
        if check_line(o, [tresci[x] for x in okn]) <= 1:
            continue
        j = w5.wariant(o, [wt[x] for x in okn])
        if j is None:
            j = next((k for k, x in enumerate(okn) if wariant_slow(o, [tresci[x]])), None)
        if j is None and check_line(o, [tresci[x] for x in okn]) > 2:
            ok = False
            break
        if j is not None:
            g.append(okn[j])
        ok = True
    if ok:
        return "wariant", sorted(set(g))
    return "brak", []


# ── dane ──
def zakres():
    out = collections.defaultdict(set)
    for f in WYKAZY:
        for w in open(os.path.join(KAT, f), encoding="utf-8"):
            c = w.rstrip("\n").split("\t")
            if c[0].startswith("akty/"):
                out[c[0].removeprefix("akty/")].add(f.split("-")[3])
    return out


def wczytaj_manifest():
    zm = collections.defaultdict(list)
    for w in open(KAT + "/MANIFEST.tsv", encoding="utf-8"):
        c = w.rstrip("\n").split("\t")
        if len(c) >= 4 and c[0] == "zmiana":
            zm[c[1].removeprefix("akty/")].append(c[2])
    return zm


def nr(metr):
    m = re.search(r"(?m)^Oznaczenie:.*?\bnr\s*(\d+)", metr, re.I)
    return int(m.group(1)) if m else None


def zakres_w_oryginale(to, tc):
    t = tc.rstrip("\n")
    idx = to.find(t)
    while idx >= 0 and not (idx == 0 or to[idx - 1] == "\n"):
        idx = to.find(t, idx + 1)
    if idx < 0 or not t.strip():
        return None
    a = to.count("\n", 0, idx)
    return a, a + t.count("\n") + 1


def pliki_katalogu(kat):
    f = {}
    for e in os.scandir(AKTY + kat):
        m = re.match(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$", e.name)
        if m:
            f[int(m.group(3))] = e.path
    return f


# ── plan rocznika ──
def plan_rocznika(arg):
    kat, zak, zm = arg
    fl = pliki_katalogu(kat)
    nrs = {q: nr(open(p, encoding="utf-8").read(800)) for q, p in fl.items()}
    S, raport = {}, []
    for p, listy in zak:
        q = int(re.search(r"_(\d+)\.txt$", p).group(1))
        cur = open(fl[q], encoding="utf-8").read()
        org = open(zm[p][0], encoding="utf-8").read() if zm.get(p) else cur
        mo, to = n.podziel(org)
        mc, tc = n.podziel(cur)
        rz = zakres_w_oryginale(to, tc)
        w = to.split("\n")
        st = n.starty(to)
        own = sorted({i for i, k in st if k == q})
        obce = sorted({i for i, k in st if k != q and 0 < abs(k - q) <= OKNO})
        if mo != mc or rz is None or len(own) != 1:
            raport.append((p, "pominiety", "metryczka-inna" if mo != mc else "dysk-nie-jest-fragmentem-oryginalu"
                           if rz is None else ("brak-jednoznacznego-poczatku" if not own else "wiele-poczatkow")))
            continue
        s = own[0]
        e = min([i for i in obce if i > s], default=len(w))
        pierwsza = min(x for x, y in nrs.items() if y == nrs[q]) if nrs[q] is not None else None
        S[q] = dict(p=p, q=q, listy=sorted(listy), cur=cur, metr=mo, tresc=to, w=w, obce=obce, s=s, e=e,
                    a0=rz[0], b0=rz[1], a=rz[0], b=rz[1], pierwsza=pierwsza == q, nr=nrs[q], uwagi=[])
    okn_all = sorted({x for q in S for x in range(q - OKNO, q + OKNO + 1) if x in fl})
    dysk = {x: open(fl[x], encoding="utf-8").read() for x in okn_all}

    def teksty():
        tr, pe, wt = {}, {}, {}
        for x in okn_all:
            if x in S:
                d = S[x]
                t = "\n".join(d["w"][d["a"]:d["b"]])
                full = d["metr"] + t
            else:
                t = n.podziel(dysk[x])[1] if n.podziel(dysk[x]) else dysk[x]
                full = dysk[x]
            tr[x], pe[x], wt[x] = H(t), H(full), w5.T(t)
        return tr, pe, wt

    # 1. winieta i spis numeru w całości w pliku pierwszej pozycji
    for q, d in S.items():
        if not d["pierwsza"]:
            continue
        first = next(i for i, x in enumerate(d["w"]) if x.strip())
        if first < d["a"] and not [i for i in d["obce"] if first <= i < d["a"]]:
            d["uwagi"].append(f"winieta-numeru-przywrocona:{first}-{d['a']}")
            d["a"] = first
    # 2. cięcie prefiksu będącego treścią pozycji sąsiedniej
    tr, pe, wt = teksty()
    for q, d in S.items():
        dom = CIECIA.get(d["p"])
        if dom is None:
            continue
        okn = [x for x in range(q - OKNO, q + OKNO + 1) if x in fl and x != q]
        zle = []
        for i in range(d["a"], d["s"]):
            if not d["w"][i].strip():
                continue
            stn, gdzie = status(d["w"][i], okn, tr, pe, wt)
            if stn == "brak" or (stn in ("metryczka", "wariant") and dom not in gdzie):
                zle.append((i, stn, gdzie, d["w"][i].strip()[:80]))
        if zle:
            d["uwagi"].append("ciecie-wstrzymane:" + json.dumps(zle[:3], ensure_ascii=False))
            continue
        d["uwagi"].append(f"prefiks-to-tresc-poz-{dom}:{d['a']}-{d['s']}")
        d["a"] = d["s"]
    # 3. wiersze bez miejsca wracają (punkt stały)
    for _ in range(20):
        tr, pe, wt = teksty()
        zmiana = False
        for q, d in sorted(S.items()):
            okn = [x for x in range(q - OKNO, q + OKNO + 1) if x in fl]
            for i in list(range(0, d["a"])) + list(range(d["b"], len(d["w"]))):
                ln = d["w"][i]
                if not ln.strip() or status(ln, okn, tr, pe, wt)[0] != "brak":
                    continue
                kand = []
                for g in [x for x in okn if x in S]:
                    dg = S[g]
                    for k, l2 in enumerate(dg["w"]):
                        if l2 != ln or dg["a"] <= k < dg["b"]:
                            continue
                        lo, hi = (k, dg["a"]) if k < dg["a"] else (dg["b"], k + 1)
                        if [j for j in dg["obce"] if lo <= j < hi]:
                            continue
                        kand.append(((not dg["pierwsza"], hi - lo, g), g, k))
                if not kand:
                    raport.append((d["p"], "wiersz-bez-miejsca", f"{i}: {ln.strip()[:100]}"))
                    continue
                _, g, k = min(kand)
                dg = S[g]
                if k < dg["a"]:
                    dg["a"] = k
                else:
                    dg["b"] = k + 1
                dg["uwagi"].append(f"oddany-wiersz:{k}")
                zmiana = True
                break
            if zmiana:
                break
        if not zmiana:
            break
    # wynik
    tr, pe, wt = teksty()
    wynik = []
    for q, d in sorted(S.items()):
        a, b = d["a"], d["b"]
        obce_w = [i for i in d["obce"] if a <= i < b]
        pref = [i for i in range(a, d["s"]) if d["w"][i].strip()]
        tn = w5.tekst_numeru(d["w"])
        pref_obcy = [i for i in pref if i not in tn]
        # 4. powód dla pliku, który nie niesie wyłącznie swojej pozycji
        powod = None
        if obce_w:
            powod = "cudzy-poczatek-bez-miejsca"
        elif b > d["e"]:
            powod = "cudza-tresc-za-pozycja-bez-miejsca"
        elif pref and not d["pierwsza"]:
            powod = "cudza-tresc-przed-poczatkiem-bez-miejsca" if pref_obcy else "tekst-numeru-poza-pierwsza-pozycja-bez-miejsca"
        # plik pierwszej pozycji bez cudzego początku w prefiksie: przed nim stoi tylko winieta i spis numeru (reguła)
        t = "\n".join(d["w"][a:b])
        if (a, b) == (d["a0"], d["b0"]):
            nowa = None
        else:
            if not t.strip() or t not in d["tresc"]:
                raport.append((d["p"], "blad-ciaglosci", f"{a}-{b}"))
                continue
            nowa = d["metr"] + t.rstrip() + "\n"
        okn = [x for x in range(q - OKNO, q + OKNO + 1) if x in fl]
        wyc = []
        for i in list(range(0, a)) + list(range(b, len(d["w"]))):
            if d["w"][i].strip():
                stn, gdzie = status(d["w"][i], okn, tr, pe, wt)
                wyc.append((i, stn, gdzie, d["w"][i].strip()[:120]))
        wynik.append(dict(p=d["p"], listy=d["listy"], decyzja="zmiana" if nowa else "bez-zmian", nowa=nowa, cur=d["cur"],
                          a0=d["a0"], b0=d["b0"], a=a, b=b, s=d["s"], e=d["e"], n=len(d["w"]), pierwsza=d["pierwsza"],
                          nr=d["nr"], obce_w=len(obce_w), prefiks=len(pref), prefiks_obcy=len(pref_obcy),
                          prefiks_pierwszy=d["w"][pref[0]].strip()[:80] if pref else "", powod=powod,
                          zgodny="winieta-i-spis-numeru-w-pierwszej-pozycji" if pref and d["pierwsza"] and not powod else None,
                          uwagi=d["uwagi"], wyciete=wyc))
    return {"katalog": kat, "wynik": wynik, "raport": raport}


def kopia_dla(p):
    cel = os.path.join(KAT, KOPIA, p)
    return None if os.path.exists(cel) else cel


def main():
    wykonaj = "--wykonaj" in sys.argv
    zak = zakres()
    zm = wczytaj_manifest()
    kol = n.wczytaj_kolizje()
    grupy = collections.defaultdict(list)
    pomin = []
    for p, listy in sorted(zak.items()):
        if "akty/" + p in kol or p in kol:
            pomin.append((p, "kolizja z pierwszą orkiestrą"))
        elif not os.path.exists(AKTY + p):
            pomin.append((p, "znikl"))
        else:
            grupy[os.path.dirname(p)].append((p, listy))
    wyniki = []
    with ProcessPoolExecutor(10) as ex:
        for r in ex.map(plan_rocznika, [(k, v, {p: zm[p] for p, _ in v if p in zm}) for k, v in sorted(grupy.items())]):
            wyniki.append(r)
    dec = [x for r in wyniki for x in r["wynik"]]
    os.makedirs(WYNIKI, exist_ok=True)
    sfx = "" if wykonaj else "-na-sucho"
    licz = collections.Counter()
    licz["zakres"] = len(zak)
    licz["pominiete-przed-planem"] = len(pomin) + sum(1 for r in wyniki for y in r["raport"] if y[1] == "pominiety")
    for x in dec:
        licz[x["decyzja"]] += 1
        licz["powod:" + str(x["powod"] or x["zgodny"])] += 1
        for u in x["uwagi"]:
            licz["uwaga:" + u.split(":")[0]] += 1
        for i, stn, g, t in x["wyciete"]:
            licz["wyciete:" + stn] += 1
    licz["wiersz-bez-miejsca"] = sum(1 for r in wyniki for y in r["raport"] if y[1] == "wiersz-bez-miejsca")
    licz["blad-ciaglosci"] = sum(1 for r in wyniki for y in r["raport"] if y[1] == "blad-ciaglosci")
    if wykonaj:
        if licz["blad-ciaglosci"]:
            sys.exit("blad ciaglosci — nic nie zapisano")
        kol2 = n.wczytaj_kolizje()
        mf = open(KAT + "/MANIFEST.tsv", "a", encoding="utf-8")
        for x in dec:
            p = x["p"]
            if x["decyzja"] != "zmiana":
                mf.write(f"petla-4-bez-zmian\takty/{p}\t-\t{ZNACZNIK}; {x['powod'] or x['zgodny'] or 'zgodny z regula'}; "
                         f"wiersze {x['a']}-{x['b']}; {','.join(x['uwagi']) or '-'}; plik bez zmian\n")
                continue
            src = AKTY + p
            teraz = open(src, encoding="utf-8").read()
            if p in kol2 or "akty/" + p in kol2 or teraz != x["cur"]:
                mf.write(f"petla-4-bez-zmian\takty/{p}\t-\t{ZNACZNIK}; kolizja: plik zmieniony w trakcie; plik bez zmian\n")
                licz["kolizja-w-trakcie"] += 1
                x["decyzja"] = "kolizja"
                continue
            cel = kopia_dla(p)
            if cel is None:
                mf.write(f"petla-4-bez-zmian\takty/{p}\t-\t{ZNACZNIK}; brak wolnego miejsca na kopie; plik bez zmian\n")
                licz["kopia-istnieje"] += 1
                x["decyzja"] = "kopia-istnieje"
                continue
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            shutil.copy2(src, cel)
            tmp = cel + ".nowy.tmp"
            if os.stat(os.path.dirname(cel)).st_dev != os.stat(os.path.dirname(src)).st_dev:
                tmp = os.path.join(os.path.dirname(src), "." + os.path.basename(src) + ".nowy.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(x["nowa"])
            os.replace(tmp, src)
            mf.write(f"zmiana\takty/{p}\t{cel}\t{ZNACZNIK}; wiersze tresci oryginalu {x['a']}-{x['b']} z {x['n']} "
                     f"(poprzednio {x['a0']}-{x['b0']}; wlasny poczatek {x['s']}, nastepna pozycja {x['e']}); "
                     f"{','.join(x['uwagi']) or '-'}\n")
            mf.flush()
            licz["zmienionych"] += 1
        mf.close()
        # POMINIETE.tsv: wiersze plików przyciętych do własnej pozycji zdjęte, pliki z powodem dopisane
        stary = KAT + "/POMINIETE.tsv"
        if not os.path.exists(KAT + "/POMINIETE-przed-petla-4-wer5b.tsv"):
            shutil.copy2(stary, KAT + "/POMINIETE-przed-petla-4-wer5b.tsv")
        zdejmij = {x["p"] for x in dec if x["decyzja"] in ("zmiana", "bez-zmian")}
        wiersze = [w for w in open(stary, encoding="utf-8")
                   if (w.split("\t")[1].strip().removeprefix("akty/") if "\t" in w else "") not in zdejmij]
        for x in dec:
            if x["zgodny"] and x["decyzja"] in ("zmiana", "bez-zmian"):
                wiersze.append(f"{x['zgodny']}\takty/{x['p']}\t{ZNACZNIK}; wiersze {x['a']}-{x['b']}, wlasny poczatek "
                               f"{x['s']}; przed poczatkiem {x['prefiks']} niepustych wierszy winiety i spisu numeru "
                               f"(np. {x['prefiks_pierwszy']!r}); plik pierwszej pozycji numeru, bez cudzego poczatku; "
                               f"informacyjnie — tekst numeru zostaje tu z reguly\n")
            if x["powod"] and x["decyzja"] in ("zmiana", "bez-zmian"):
                wiersze.append(f"{x['powod']}\takty/{x['p']}\t{ZNACZNIK}; wiersze {x['a']}-{x['b']}, wlasny poczatek "
                               f"{x['s']}, nastepna pozycja {x['e']}; przed poczatkiem {x['prefiks']} niepustych "
                               f"(np. {x['prefiks_pierwszy']!r}); tekstu nie ma w zadnym pliku +-10 ani ciaglego miejsca "
                               f"we wlasciwym pliku\n")
        tmp = stary + ".nowy.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.writelines(wiersze)
        os.replace(tmp, stary)
    with open(WYNIKI + f"/DECYZJE{sfx}.tsv", "w", encoding="utf-8") as f:
        f.write("sciezka\twykazy\tdecyzja\twiersze_przed\twiersze_po\twlasny_poczatek\tnastepna\tpierwsza_nr\t"
                "prefiks_niepustych\tcudze_poczatki\tpowod_pominiete\tuwagi\n")
        for x in dec:
            f.write(f"akty/{x['p']}\t{','.join(x['listy'])}\t{x['decyzja']}\t{x['a0']}-{x['b0']}\t{x['a']}-{x['b']}\t"
                    f"{x['s']}\t{x['e']}\t{x['pierwsza']}\t{x['prefiks']}\t{x['obce_w']}\t{x['powod'] or '-'}\t"
                    f"{','.join(x['uwagi']) or '-'}\n")
    with open(WYNIKI + f"/WYCIETE-STAN{sfx}.tsv", "w", encoding="utf-8") as f:
        f.write("sciezka\twiersz_oryginalu\tstan\tgdzie_poz\twiersz\n")
        for x in dec:
            for i, stn, g, t in x["wyciete"]:
                if stn not in ("dokladnie", "slowa", "pusty"):
                    f.write(f"akty/{x['p']}\t{i}\t{stn}\t{','.join(map(str, g)) or '-'}\t{t}\n")
    json.dump({"licz": licz, "pomin": pomin, "raport": [y for r in wyniki for y in r["raport"]]},
              open(WYNIKI + f"/PODSUMOWANIE{sfx}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(licz, ensure_ascii=False, indent=1))
    for r in wyniki:
        for y in r["raport"]:
            print("RAPORT", *y, sep="\t")


if __name__ == "__main__":
    main()

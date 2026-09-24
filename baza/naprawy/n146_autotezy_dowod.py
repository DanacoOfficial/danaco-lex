"""n146 — dowód i naprawa autotez w pismiennictwo/tezy (24.09.2026).

Każda teza z plików autotez (autotezy-gpu/spoza-bazy, autotezy-gpu/redakcja,
autotezy-gpu/zgodne-z-baza, autotezy/<n>) dostaje pomiar względem pliku orzeczenia,
którego dotyczy (po numerze z nazwy pliku, a gdy go nie ma — po sygnaturze i dacie).
Mierzy się: znalezienie orzeczenia, zgodność sygnatury, udział wyrazów znaczących tezy
(>= 5 liter, bez ogólnych wyrazów prawniczych, porównanie po 6-literowym rdzeniu)
obecnych w treści orzeczenia, obecność artykułu z pola norma w treści orzeczenia,
znaczniki śmieci (przeciek polecenia modelu, uwagi modelu o sobie, wtręty angielskie,
reklamy, powtarzane ciągi) i urwanie w pół zdania.

Klasy:
  WADA-DOWIEDZIONA  — śmieci w tezie; albo sygnatura tezy inna niż orzeczenia;
                      albo orzeczenie znalezione, udział wyrazów < PROG_NISKI
                      i artykuł z normy nieobecny w orzeczeniu (albo brak normy);
  ZGODNA            — udział >= PROG_WYSOKI i artykuł obecny (albo brak normy);
  NIEROZSTRZYGNIETA — reszta, plik bez zmian.

Naprawa: z pliku usuwa się wyłącznie tezy WADA-DOWIEDZIONA; gdy wadliwe są wszystkie,
plik zdejmuje się w całości. Oryginał najpierw trafia do katalogu zdjętych, nowa postać
przez plik tymczasowy i os.replace. Manifest MANIFEST.tsv jest odwracalny.
Pliki kolidujące z pierwszą orkiestrą (manifest toru powtórzeń, zmiana po znaczniku
20260924-START) się pomija.

Pętla poprawkowa 2 (--petla2): poprawki wskazane przez weryfikatora:
  * sygnatura bez numeru sprawy (np. resztka HTML „</td>”) nie jest sygnaturą — nie porównuje się jej;
  * pliki GPU dzieli się na bloki po wierszach „zbiór:”, znacznikach ###TEZA*/###KOMENTARZ i
    ###KONIEC###, a blok na akapity (PRZEPIS łączy się z TRESC); śmieci i powtórzenia mierzy się
    na samej tezie, nie na granicy bloku; mierzone są też tezy bez znacznika (akapity pod „zbiór:”);
  * w autotezy/<n> ogon za wierszem ===== (przeciek polecenia) się obcina, a tezy przed nim nie
    potępia — teza jest oceniana sama;
  * sygnatura sądu I instancji cytowana w orzeczeniu nie jest wadą już od udziału PROG_CYT;
  * ZGODNA wymaga co najmniej MIN_RDZ wyrazów znaczących albo dosłownego ciągu 8 wyrazów z Treść:.
Pliki zmienione albo zdjęte w pętli 1 ocenia się od ich oryginału (z katalogu zdjętych); nowa
postać = oryginał bez tez WADA-DOWIEDZIONA. Różnica wobec stanu biblioteki trafia do manifestu z
oznaczeniem „petla-2” (przywrocenie / zmiana / zdjecie); kopia stanu sprzed pętli 2 leży w
<katalog>/petla-2/.

Pętla poprawkowa 3 (--petla3, obejmuje reguły pętli 2): poprawki weryfikatora:
  * sygnatura tezy inna niż orzeczenia, ale CYTOWANA w Treść: orzeczenia (sygnatura sądu
    niższej instancji), nie jest wadą przy żadnym udziale wyrazów — teza dostaje najwyżej
    NIEROZSTRZYGNIETA z uwagą „sygnatura-sadu-nizszego-cytowana”;
  * „cudzy-temat” przestaje być wadą dowiedzioną. Liczony dla grupy tez o identycznym tekście
    w pliku (udział = najwyższy w grupie, artykuł z normy dowolnej kopii, cyfry górne i zgubione
    indeksy górne — art. 3938 = art. 393⁸ — uwzględnione) dawał fałszywe trafienia: I CZ 96/03
    (przywrócenie terminu, udział 0,19) i V CZ 77/05 (udział 0,10) — teza parafrazuje orzeczenie.
    Niski udział zostaje uwagą w POMIAR.tsv (niski-udzial-artykul-nieobecny / niski-udzial-bez-
    dowodu-normy), klasa NIEROZSTRZYGNIETA, teza zostaje w pliku. Wadą dowiedzioną jest już tylko
    to, co widać w samym tekście tezy (śmieci, przeciek polecenia, pusta teza);
  * znacznik szablonu (###…###) na początku albo końcu wiersza tezy obcina się (jak ogon =====),
    a zdanie tezy ocenia się samo; wadą zostaje tylko znacznik wewnątrz tekstu.
Kopia stanu sprzed pętli 3 leży w <katalog>/petla-3/, wiersze manifestu z oznaczeniem „petla-3”.

Użycie: python-lex n146_autotezy_dowod.py [--petla2|--petla3] [--wykonaj]
"""
from __future__ import annotations

import csv
import os
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from multiprocessing import Pool

BIB = "/danaco/projekty/danaco-lex/zrodla_biblioteka"
TEZY = f"{BIB}/pismiennictwo/tezy"
ORZ = f"{BIB}/orzeczenia"
ZDJ = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-autotezy"
START = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-START"
MANIF_POWT = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-powtorzenia/MANIFEST.tsv"
TMPDIR = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/tmp-n146"
ZBIORY = ["autotezy-gpu/spoza-bazy", "autotezy-gpu/redakcja", "autotezy-gpu/zgodne-z-baza", "autotezy"]

PROG_NISKI = 0.20
PROG_WYSOKI = 0.60
PROG_CYT = 0.40
MIN_RDZ = 8
RE_SYG_OK = re.compile(r"\d+\s*/\s*\d{2,4}")
MANIF1 = f"{ZDJ}/MANIFEST.tsv"
ZDJ2 = f"{ZDJ}/petla-2"
PETLA3 = "--petla3" in sys.argv
PETLA2 = "--petla2" in sys.argv or PETLA3
ZDJ3 = f"{ZDJ}/petla-3"
RE_ZN_PRZED = re.compile(r"^(#{3,}[^#\n]{0,120}?#{3,}(?!#)|###TEZA[A-ZĄĆĘŁŃÓŚŹŻ_0-9]*(\s+[A-ZĄĆĘŁŃÓŚŹŻ]{2,})?(\s*\[\d+\])?)\s*(?=\S)")
RE_ZN_WIERSZ = re.compile(r"###TEZA\S*(\s+[^\sa-ząćęłńóśźż]+)*\s*|#{3,}[^#\n]*#{3,}\s*")
RE_ZN_ZA = re.compile(r"(?<=\S)\s*#{3,}[^#\n]{0,120}?#*\s*$")

OGOLNE = set("""
sądu sądem sądów sądowi sądzie sądowy sądowego sądowej sądowe najwyższy najwyższego
przepis przepisu przepisy przepisów przepisie artykuł artykułu ustawy ustawa ustawie ustaw
kodeksu kodeks kodeksie prawa prawo prawem prawnej prawnego prawne prawny prawnych
który która które którego której których którym którą także również jednak jeżeli jeśli
wówczas przez może mogą można powinien powinna powinno należy musi mieści zatem tylko
sprawy sprawie sprawa strony stronę stroną stron stronie postępowania postępowanie
postępowaniu orzeczenia orzeczenie orzeczeniu wyroku wyrok wyrokiem uchwały uchwała
podstawy podstawa podstawie zakresie zakres sposób sposobu okoliczności okoliczność
będzie jest są było była były został została zostało zostały bowiem gdyż ponieważ
wobec względu sytuacji sytuacja takie takiego takiej tego tych temu tymi ich oraz albo
""".split())

SMIECI = [
    (re.compile(r"uwagi techniczne", re.I), "uwagi-modelu"),
    (re.compile(r"jako (model|asystent|sztuczna inteligencja|ai)\b", re.I), "uwagi-modelu"),
    (re.compile(r"nie zmyślaj|nie przeinaczaj|omów szeroko|stosuj regułę|trzymaj się reguł|podaj dalej|własnymi słowami", re.I), "przeciek-polecenia"),
    (re.compile(r"={5,}|#{3,}"), "znaczniki-szablonu"),
    (re.compile(r"lex\.pl|https?://|www\.|standard (eureka|judykatura|asystent)", re.I), "reklama-obca"),
    (re.compile(r"\b(the|and|which|shall|court|must|should|of the|is not)\b", re.I), "wtret-angielski"),
]
RE_WYRAZ = re.compile(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{5,}")
RE_ART = re.compile(r"art\.\s*(\d+[a-z]{0,3})", re.I)


def norm_syg(s: str) -> str:
    return re.sub(r"[\s_/.\-]+", "", (s or "").lower())


def rdzenie(txt: str) -> set[str]:
    return {w.lower()[:6] for w in RE_WYRAZ.findall(txt) if w.lower() not in OGOLNE}


def smieci(txt: str) -> list[str]:
    out = []
    for rx, kod in SMIECI:
        if kod == "wtret-angielski":
            if len(rx.findall(txt)) >= 3:
                out.append(kod)
        elif rx.search(txt):
            out.append(kod)
    wy = [w.lower() for w in re.findall(r"\w+", txt)]
    if len(wy) >= 12:
        tri = Counter(zip(wy, wy[1:], wy[2:]))
        if tri and tri.most_common(1)[0][1] >= 5 and len(tri) / (len(wy) - 2) < 0.35:
            out.append("powtarzany-ciag")
    return sorted(set(out))


def dosl(teza: str, tresc: str) -> bool:
    """Dosłowny ciąg 8 kolejnych wyrazów tezy obecny w treści orzeczenia."""
    wt = re.findall(r"\w+", teza.lower())
    tt = " " + " ".join(re.findall(r"\w+", tresc.lower())) + " "
    return any(" " + " ".join(wt[i:i + 8]) + " " in tt for i in range(0, max(0, len(wt) - 7)))


def urwana(txt: str) -> bool:
    t = txt.rstrip()
    return bool(t) and t[-1] not in ".!?)\"”;:»…"


# ---------- parsowanie trzech postaci plików ----------
def parse(zbior: str, tekst: str):
    """Zwraca (naglowek_syg, naglowek_data, bloki); blok: dict(start,end,norma,syg,tresc)."""
    linie = tekst.split("\n")
    hs = re.search(r"^sygnatura:\s*(.*)$", tekst, re.M)
    hd = re.search(r"^data:\s*(\S*)", tekst, re.M)
    hsyg, hdat = (hs.group(1).strip() if hs else ""), (hd.group(1).strip() if hd else "")
    bloki = []
    if zbior == "autotezy":
        starty = [i for i, l in enumerate(linie) if re.fullmatch(r"teza \d+\s*", l)]
        for k, s in enumerate(starty):
            e = starty[k + 1] if k + 1 < len(starty) else len(linie)
            pola, tr = {}, []
            for l in linie[s + 1:e]:
                m = re.match(r"^(norma|sygnatura|data|źródło|status|model|ocena):\s*(.*)$", l)
                if not tr and not l.strip():
                    continue
                if m and not tr:
                    pola[m.group(1)] = m.group(2).strip()
                else:
                    tr.append(l)
            ogon = None
            if PETLA2:
                for j in range(s + 1, e):
                    mo = re.search(r"={5,}", linie[j])
                    if mo:
                        ogon = (j, mo.start())
                        break
                if ogon is not None:
                    tr = re.split(r"={5,}", "\n".join(tr))[0].split("\n")
            bloki.append(dict(start=s, end=e, norma=pola.get("norma", ""), syg=pola.get("sygnatura", ""),
                              data=pola.get("data", ""), tresc="\n".join(tr).strip(), ogon=ogon))
    elif zbior == "autotezy-gpu/redakcja":
        starty = [i for i, l in enumerate(linie) if l.startswith("etap:")]
        for k, s in enumerate(starty):
            e = starty[k + 1] if k + 1 < len(starty) else len(linie)
            mn = re.search(r"norma:\s*(.*)$", linie[s])
            syg, tr = "", []
            for l in linie[s + 1:e]:
                m = re.match(r"^(sygnatura|werdykt):\s*(.*)$", l)
                if not tr and not l.strip():
                    continue
                if m and not tr:
                    if m.group(1) == "sygnatura":
                        syg = m.group(2).strip()
                else:
                    tr.append(l)
            bloki.append(dict(start=s, end=e, norma=mn.group(1).strip() if mn else "", syg=syg, data="",
                              tresc="\n".join(tr).strip(), ogon=None))
        if not hsyg and bloki:
            hsyg = bloki[0]["syg"]
    elif PETLA2:
        bloki = parse_gpu2(linie)
    else:
        starty = [i for i, l in enumerate(linie) if l.strip() == "###TEZA###"]
        for k, s in enumerate(starty):
            e = starty[k + 1] if k + 1 < len(starty) else len(linie)
            blok = "\n".join(linie[s + 1:e])
            mp = re.search(r"^PRZEPIS:\s*(.*)$", blok, re.M)
            mt = re.search(r"^TRESC:\s*(.*)", blok, re.M | re.S)
            tr = (mt.group(1) if mt else blok)
            tr = re.split(r"\n={5,}", tr)[0]  # ogon przecieku polecenia za linią ===== mierzy się osobno
            bloki.append(dict(start=s, end=e, norma=mp.group(1).strip() if mp else "", syg="", data="",
                              tresc=tr.strip(), ogon=None))
    return hsyg, hdat, bloki


RE_ZNACZ_START = re.compile(r"^###(TEZA|KOMENTARZ)[A-ZĄĆĘŁŃÓŚŹŻ_0-9]*#*\s*$")
RE_ZNACZ_KONIEC = re.compile(r"^###KONIEC#*\s*$")
RE_ZNACZ_INNY = re.compile(r"^###[A-ZĄĆĘŁŃÓŚŹŻ_0-9]+#*\s*$")


def parse_gpu2(linie):
    """Pętla 2: blok kończy się na wierszu „zbiór:”, na nowym znaczniku i na ###KONIEC###;
    blok dzieli się na akapity (PRZEPIS dołącza do TRESC); ogon za ===== nie jest tezą, ale
    należy do zakresu ostatniej tezy bloku."""
    bloki_surowe = []  # [start, end_excl]
    cur = None
    pierwsza = next((i for i, l in enumerate(linie) if l.startswith("zbiór:") or RE_ZNACZ_START.match(l.strip())),
                    len(linie))
    for i, l in enumerate(linie):
        if i < pierwsza:
            continue
        if l.startswith("zbiór:") or RE_ZNACZ_START.match(l.strip()):
            if cur:
                bloki_surowe.append(cur)
            cur = None
            if RE_ZNACZ_START.match(l.strip()):
                cur = [i, i + 1]
            continue
        if RE_ZNACZ_KONIEC.match(l.strip()):
            if cur:
                cur[1] = i + 1
                bloki_surowe.append(cur)
            cur = None
            continue
        if cur is None:
            if not l.strip():
                continue
            cur = [i, i + 1]
        else:
            cur[1] = i + 1
    if cur:
        bloki_surowe.append(cur)
    wynik = []
    for bs, be in bloki_surowe:
        ogon = next((j for j in range(bs, be) if re.match(r"^={5,}", linie[j])), None)
        koniec_tresci = ogon if ogon is not None else be
        akap, a = [], []
        for j in range(bs, koniec_tresci):
            l = linie[j]
            if RE_ZNACZ_START.match(l.strip()) or RE_ZNACZ_INNY.match(l.strip()):
                continue
            if not l.strip():
                if a:
                    akap.append(a)
                    a = []
                continue
            a.append(j)
        if a:
            akap.append(a)
        jedn = []
        k = 0
        while k < len(akap):
            u = akap[k]
            if all(re.match(r"^(PRZEPIS|SYGNATURA):", linie[j]) for j in u) and k + 1 < len(akap) \
                    and re.match(r"^TRES[CA]:", linie[akap[k + 1][0]]):
                u = u + akap[k + 1]
                k += 1
            jedn.append(u)
            k += 1
        if not jedn:
            wynik.append(dict(start=bs, end=be, norma="", syg="", data="", tresc="", ogon=None))
            continue
        for n, u in enumerate(jedn):
            st = bs if n == 0 else u[0]
            en = jedn[n + 1][0] if n + 1 < len(jedn) else be
            norma = syg = ""
            tr = []
            obc = {}
            for j in u:
                l = linie[j]
                if PETLA3 and RE_ZN_WIERSZ.fullmatch(l.strip()):
                    continue  # wiersz samego znacznika (###TEZA PROBLEMOWA, ###TEZA X [1]) nie jest treścią tezy
                if PETLA3:
                    mt = re.match(r"^(TRES[CA]:\s*)?", l)
                    pref, reszta = l[:mt.end()], l[mt.end():]
                    r2 = RE_ZN_ZA.sub("", RE_ZN_PRZED.sub("", reszta))
                    if r2 != reszta and re.search(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{3}", r2):
                        obc[j] = pref + r2
                        l = obc[j]
                m = re.match(r"^(PRZEPIS|SYGNATURA):\s*(.*)$", l)
                if m:
                    if m.group(1) == "PRZEPIS":
                        norma = m.group(2).strip()
                    else:
                        syg = m.group(2).strip()
                    continue
                tr.append(re.sub(r"^TRES[CA]:\s*", "", l))
            # ogon przecieku polecenia w tym samym wierszu (…teza. ===== …) nie jest tezą
            wynik.append(dict(start=st, end=en, norma=norma, syg=syg, data="",
                              tresc=re.split(r"={5,}", "\n".join(tr))[0].strip(),
                              ogon=None, obc=obc))
    return wynik


ORYG: dict[str, str] = {}  # pętla 2: rel -> oryginał z pętli 1 w katalogu zdjętych
INDEKS_NR: dict[str, str] = {}
INDEKS_SD: dict[tuple, str] = {}
INDEKS_S: dict[str, list] = defaultdict(list)


def buduj_indeks():
    for dp, _, fs in os.walk(ORZ):
        for f in fs:
            if not f.endswith(".txt"):
                continue
            base = f[:-4]
            m = re.match(r"^(.*)_(\d{4}-\d{2}-\d{2})_(\d+)$", base)
            if not m:
                continue
            p = os.path.join(dp, f)
            INDEKS_NR[m.group(3)] = p
            INDEKS_SD[(norm_syg(m.group(1)), m.group(2))] = p
            INDEKS_S[norm_syg(m.group(1))].append(p)


def czytaj_orz(p):
    t = open(p, encoding="utf-8", errors="replace").read()
    ms = re.search(r"^Sygnatura:\s*(.*)$", t, re.M)
    i = t.find("\nTreść:")
    return (ms.group(1).strip() if ms else ""), (t[i:] if i >= 0 else t), t


def mierz(arg):
    zbior, rel = arg
    p = ORYG.get(rel) or os.path.join(TEZY, rel)
    try:
        tekst = open(p, encoding="utf-8").read()
    except FileNotFoundError:
        return rel, zbior, None, []
    nr = os.path.basename(rel)[:-4]
    hsyg, hdat, bloki = parse(zbior, tekst)
    orzp, sposob = INDEKS_NR.get(nr), "numer"
    if orzp is None:
        syg0 = hsyg or next((b["syg"] for b in bloki if b["syg"]), "")
        dat0 = hdat or next((b["data"] for b in bloki if b["data"]), "")
        orzp, sposob = INDEKS_SD.get((norm_syg(syg0), dat0)), "sygnatura+data"
        if orzp is None and len(INDEKS_S.get(norm_syg(syg0), [])) == 1:
            orzp, sposob = INDEKS_S[norm_syg(syg0)][0], "sygnatura-jedyna"
    osyg, otresc, ocaly = ("", "", "")
    if orzp:
        osyg, otresc, ocaly = czytaj_orz(orzp)
    else:
        sposob = "brak"
    orz_rdz = rdzenie(otresc) if orzp else set()
    wyniki = []
    for n, b in enumerate(bloki, 1):
        tr = b["tresc"]
        rz = rdzenie(tr)
        udzial = (len(rz & orz_rdz) / len(rz)) if (rz and orzp) else None
        arts = RE_ART.findall(b["norma"] or "")
        art_obecny = None
        if arts and orzp:
            art_obecny = any(re.search(r"art\.\s*" + re.escape(a) + r"(?![0-9a-z])", otresc, re.I) for a in arts)
            if PETLA3 and not art_obecny:
                # indeks górny zgubiony w normie (art. 3938 = art. 393⁸): cyfry górne na zwykłe, a numer
                # dłuższy niż 2 cyfry liczy się też po obcięciu 1–2 cyfr końcowych — brak artykułu ma być pewny
                ot = otresc.translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"))
                warianty = set()
                for a in arts:
                    cyf = re.match(r"\d+", a).group(0)
                    warianty.add(a)
                    for k in (1, 2):
                        if len(cyf) - k >= 2:
                            warianty.add(cyf[:-k])
                art_obecny = any(re.search(r"art\.\s*" + re.escape(w) + r"(?![0-9a-z])|art\.\s*" + re.escape(w)
                                           + r"\s?\d", ot, re.I) for w in warianty)
        syg_t = b["syg"] or hsyg
        if PETLA2 and not RE_SYG_OK.search(syg_t or ""):
            syg_t = hsyg if RE_SYG_OK.search(hsyg or "") else ""
        syg_zg = None
        if orzp and syg_t and osyg:
            syg_zg = norm_syg(syg_t) == norm_syg(osyg) or (PETLA2 and norm_syg(osyg) in norm_syg(syg_t))
        sm = smieci(tr)
        if not tr:
            sm = sm + ["pusta"]
        ur = urwana(tr)
        powody = []
        if sm:
            powody.append("smieci:" + ",".join(sm))
        uwagi = []
        if syg_zg is False:
            # sygnatura sądu I instancji cytowana w orzeczeniu przy treści zgodnej to błąd etykiety, nie tezy
            cytowana = norm_syg(syg_t) in norm_syg(otresc)
            if PETLA3 and cytowana:
                uwagi.append("sygnatura-sadu-nizszego-cytowana")
            elif not (cytowana and udzial is not None and udzial >= (PROG_CYT if PETLA2 else PROG_WYSOKI)):
                powody.append("sygnatura-inna")
        if PETLA3:
            pass  # cudzy-temat liczony grupowo niżej
        elif orzp and udzial is not None and udzial < PROG_NISKI and art_obecny is not True:
            powody.append("cudzy-temat")
        if PETLA3:
            klasa = None  # ustalana po ocenie grupowej
        elif powody:
            klasa = "WADA-DOWIEDZIONA"
        elif orzp and udzial is not None and udzial >= PROG_WYSOKI and art_obecny is not False and \
                (not PETLA2 or len(rz) >= MIN_RDZ or dosl(tr, otresc)):
            klasa = "ZGODNA"
        else:
            klasa = "NIEROZSTRZYGNIETA"
        wyniki.append(dict(nr=n, start=b["start"], end=b["end"], ogon=b.get("ogon"), sposob=sposob, orz=orzp or "",
                           syg_t=syg_t, osyg=osyg, syg_zg=syg_zg, udzial=udzial, arts=",".join(arts),
                           art_obecny=art_obecny, smieci=",".join(sm), urwana=ur, klasa=klasa,
                           powody=";".join(powody), tresc=tr[:300].replace("\n", " ").replace("\t", " "),
                           tresc_pelna=tr, uwagi=",".join(uwagi), obc=b.get("obc") or {},
                           _pow=powody, _rz=rz, _orz_ok=bool(orzp), _otresc=otresc, _tr=tr))
    if PETLA3:
        grupy = defaultdict(list)
        for r in wyniki:
            grupy[re.sub(r"\s+", " ", r["_tr"]).strip().lower()].append(r)
        for kl, g in grupy.items():
            udz = [r["udzial"] for r in g if r["udzial"] is not None]
            udz_g = max(udz) if udz else None
            arty = [r["art_obecny"] for r in g]
            dowod_art = (True not in arty) and (False in arty)
            for r in g:
                pw = r["_pow"]
                # niski udział wyrazów nie jest dowodem cudzego tematu: w próbie pętli 3 tezy o udziale
                # 0,19 (I CZ 96/03, przywrócenie terminu) i 0,10 (V CZ 77/05) mówią o tym samym co orzeczenie
                # parafrazą — więc „cudzy-temat” daje najwyżej NIEROZSTRZYGNIETA z uwagą
                if r["_orz_ok"] and udz_g is not None and udz_g < PROG_NISKI and dowod_art:
                    r["uwagi"] = ",".join(x for x in [r["uwagi"], "niski-udzial-artykul-nieobecny"] if x)
                elif r["_orz_ok"] and udz_g is not None and udz_g < PROG_NISKI:
                    r["uwagi"] = ",".join(x for x in [r["uwagi"], "niski-udzial-bez-dowodu-normy"] if x)
                r["powody"] = ";".join(pw)
                if pw:
                    r["klasa"] = "WADA-DOWIEDZIONA"
                elif (r["_orz_ok"] and r["udzial"] is not None and r["udzial"] >= PROG_WYSOKI
                      and r["art_obecny"] is not False and not r["uwagi"].startswith("sygnatura")
                      and (len(r["_rz"]) >= MIN_RDZ or dosl(r["_tr"], r["_otresc"]))):
                    r["klasa"] = "ZGODNA"
                else:
                    r["klasa"] = "NIEROZSTRZYGNIETA"
    for r in wyniki:
        for k in ("_pow", "_rz", "_orz_ok", "_otresc", "_tr"):
            r.pop(k, None)
    return rel, zbior, tekst, wyniki


def kolizje():
    zle = set()
    if os.path.exists(MANIF_POWT):
        for row in open(MANIF_POWT, encoding="utf-8"):
            for pole in row.rstrip("\n").split("\t"):
                if "pismiennictwo/tezy/" in pole:
                    zle.add(pole.split("pismiennictwo/tezy/", 1)[1])
    st = os.stat(START).st_mtime if os.path.exists(START) else None
    return zle, st


def main():
    wykonaj = "--wykonaj" in sys.argv
    os.makedirs(ZDJ, exist_ok=True)
    buduj_indeks()
    zadania = []
    for z in ZBIORY:
        for dp, _, fs in os.walk(os.path.join(TEZY, z)):
            if z == "autotezy" and "autotezy-gpu" in dp:
                continue
            for f in fs:
                if f.endswith(".txt"):
                    zadania.append((z, os.path.relpath(os.path.join(dp, f), TEZY)))
    zle, st = kolizje()
    with Pool(10) as pool:
        wyniki = pool.map(mierz, zadania, chunksize=50)
    staty = defaultdict(Counter)
    przyklady = {}
    pominiete = Counter()
    ruchy = []
    with open(f"{ZDJ}/POMIAR.tsv", "w", encoding="utf-8") as fp:
        w = csv.writer(fp, delimiter="\t", lineterminator="\n")
        w.writerow(["zbior", "plik", "nr_tezy", "orzeczenie_znalezione", "plik_orzeczenia", "sygnatura_tezy",
                    "sygnatura_orzeczenia", "sygnatura_zgodna", "udzial_wyrazow", "artykuly_normy",
                    "artykul_w_orzeczeniu", "smieci", "urwana", "klasa", "powody", "teza_poczatek"])
        for rel, zbior, tekst, wy in wyniki:
            if tekst is None:
                pominiete["zniknal-w-trakcie"] += 1
                continue
            for r in wy:
                staty[zbior][r["klasa"]] += 1
                for pw in r["powody"].split(";"):
                    if pw:
                        kod = pw.split(":")[0] if not pw.startswith("smieci") else pw
                        przyklady.setdefault((zbior, kod.split(",")[0]), (rel, r))
                w.writerow([zbior, rel, r["nr"], r["sposob"], os.path.relpath(r["orz"], BIB) if r["orz"] else "",
                            r["syg_t"], r["osyg"], r["syg_zg"], "" if r["udzial"] is None else f"{r['udzial']:.3f}",
                            r["arts"], r["art_obecny"], r["smieci"], r["urwana"], r["klasa"], r["powody"], r["tresc"]])
            wady = [r for r in wy if r["klasa"] == "WADA-DOWIEDZIONA"]
            if not wady:
                continue
            full = os.path.join(TEZY, rel)
            if rel in zle:
                pominiete["kolizja z pierwszą orkiestrą (manifest powtórzeń)"] += 1
                continue
            if st and os.path.exists(full) and os.stat(full).st_mtime > st:
                pominiete["kolizja z pierwszą orkiestrą (zmiana po START)"] += 1
                continue
            ruchy.append((rel, zbior, tekst, wy, wady))
    # zdjęte autotezy obecne w sekcji Autoteza: orzeczeń
    with open(f"{ZDJ}/AUTOTEZY-W-ORZECZENIACH.tsv", "w", encoding="utf-8") as fa:
        fa.write("plik_orzeczenia\tplik_autotez\tnr_tezy\tpowod\n")
        ile_orz = set()
        for rel, zbior, tekst, wy, wady in ruchy:
            for r in wady:
                if not r["orz"]:
                    continue
                t = open(r["orz"], encoding="utf-8", errors="replace").read()
                i = t.find("\nAutoteza:")
                if i < 0:
                    continue
                sek = t[i:t.find("\nTreść:", i) if t.find("\nTreść:", i) > 0 else len(t)]
                klucz = re.sub(r"\s+", " ", r["tresc"])[:80].strip()
                if len(klucz) >= 40 and klucz[:60] in re.sub(r"\s+", " ", sek):
                    fa.write(f"{os.path.relpath(r['orz'], BIB)}\t{rel}\t{r['nr']}\t{r['powody']}\n")
                    ile_orz.add(r["orz"])
    zdj_pliki = sum(1 for x in ruchy if len(x[4]) == len(x[3]))
    zm_pliki = len(ruchy) - zdj_pliki
    print("KLASY:")
    for z in ZBIORY:
        print(f"  {z}: {dict(staty[z])}")
    print(f"pliki do zdjęcia w całości: {zdj_pliki}; do zmiany: {zm_pliki}; tez usuwanych: {sum(len(x[4]) for x in ruchy)}")
    print(f"pominięte: {dict(pominiete)}")
    print(f"orzeczeń z autotezą zdjętą jako wadliwa: {len(ile_orz)}")
    for (z, kod), (rel, r) in sorted(przyklady.items()):
        print(f"PRZYKŁAD {z} {kod}: {rel} t{r['nr']} udzial={r['udzial']} art={r['arts']}:{r['art_obecny']} "
              f"syg={r['syg_t']}|{r['osyg']} :: {r['tresc'][:160]}")
    if not wykonaj:
        print("PRÓBA NA SUCHO — bez zmian")
        return
    os.makedirs(TMPDIR, exist_ok=True)
    with open(f"{ZDJ}/MANIFEST.tsv", "a", encoding="utf-8") as fm:
        for rel, zbior, tekst, wy, wady in ruchy:
            full = os.path.join(TEZY, rel)
            if not os.path.exists(full):
                continue
            dst = os.path.join(ZDJ, "pismiennictwo/tezy", rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            relb = os.path.relpath(full, BIB)
            powod = "; ".join(f"t{r['nr']}:{r['powody']}" for r in wady)
            if len(wady) == len(wy):
                os.rename(full, dst)
                fm.write(f"zdjecie\t{relb}\t{dst}\twszystkie tezy WADA-DOWIEDZIONA: {powod}\n")
                continue
            shutil.copy2(full, dst)
            linie = tekst.split("\n")
            usun = set()
            for r in wady:
                usun.update(range(r["start"], r["end"]))
            nowe = "\n".join(l for i, l in enumerate(linie) if i not in usun)
            fd, tmp = tempfile.mkstemp(dir=TMPDIR, suffix=".txt")
            with os.fdopen(fd, "w", encoding="utf-8") as ft:
                ft.write(nowe)
            os.replace(tmp, full)
            fm.write(f"zmiana\t{relb}\t{dst}\tusunięte tezy WADA-DOWIEDZIONA: {powod}\n")
            fm.flush()
    print("WYKONANO")


def nowa_postac(zbior, tekst, wy):
    """Oryginał bez tez WADA-DOWIEDZIONA; w autotezy/<n> ogon za ===== obcięty także przy tezie
    zachowanej. Zwraca None, gdy nie zostaje żadna teza."""
    wady = [r for r in wy if r["klasa"] == "WADA-DOWIEDZIONA"]
    if wy and len(wady) == len(wy):
        return None
    linie = tekst.split("\n")
    usun = set()
    obc = {}
    for r in wady:
        usun.update(range(r["start"], r["end"]))
    for r in wy:
        if r["klasa"] != "WADA-DOWIEDZIONA":
            obc.update(r.get("obc") or {})
        if r["klasa"] != "WADA-DOWIEDZIONA" and zbior == "autotezy" and r.get("ogon") is not None:
            oj, oc = r["ogon"]
            obc[oj] = linie[oj][:oc].rstrip()
            if not obc[oj]:
                usun.add(oj)
            usun.update(range(oj + 1, r["end"]))
            # zostaw jeden pusty wiersz odstępu przed kolejną tezą
            if r["end"] < len(linie) and not linie[r["end"] - 1].strip():
                usun.discard(r["end"] - 1)
    if not usun and not obc:
        return tekst
    linie = [obc.get(i, l) for i, l in enumerate(linie)]
    nowe = [l for i, l in enumerate(linie) if i not in usun]
    # nagłówek „zbiór:” bez żadnej treści po usunięciu tezy — tylko gdy tezę z tej sekcji usunięto
    if zbior != "autotezy":
        sekcje_z_usunietym = {max((j for j in range(r["start"] + 1) if linie[j].startswith("zbiór:")), default=-1)
                              for r in wady}
        pozostaw = []
        for i, l in enumerate(linie):
            if i in usun:
                continue
            if i in sekcje_z_usunietym:
                nast = next((k for k in range(i + 1, len(linie)) if k not in usun and linie[k].strip()), None)
                if nast is None or linie[nast].startswith("zbiór:"):
                    continue
            pozostaw.append(l)
        nowe = pozostaw
    t = "\n".join(nowe)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t


def main2():
    wykonaj = "--wykonaj" in sys.argv
    buduj_indeks()
    for row in open(MANIF1, encoding="utf-8"):
        c = row.rstrip("\n").split("\t")
        if len(c) >= 3 and c[0] in ("zdjecie", "zmiana"):
            rel = c[1].split("pismiennictwo/tezy/", 1)[1]
            # oryginał = pierwsza kopia sprzed jakiejkolwiek zmiany (pętla 1, a gdy jej nie było — pętla 2)
            ORYG.setdefault(rel, c[2])
    t_m1 = os.stat(MANIF1).st_mtime + 5
    zadania = []
    for z in ZBIORY:
        for dp, _, fs in os.walk(os.path.join(TEZY, z)):
            if z == "autotezy" and "autotezy-gpu" in dp:
                continue
            for f in fs:
                if f.endswith(".txt"):
                    zadania.append((z, os.path.relpath(os.path.join(dp, f), TEZY)))
    obecne = {r for _, r in zadania}
    for rel in ORYG:
        if rel not in obecne:
            z = next(z for z in ZBIORY if rel.startswith(z + "/"))
            zadania.append((z, rel))
    zle, st = kolizje()
    with Pool(10) as pool:
        wyniki = pool.map(mierz, zadania, chunksize=50)
    staty = defaultdict(Counter)
    powody_st = defaultdict(Counter)
    przyklady = {}
    pominiete = Counter()
    ruchy = []
    brak_tezy = []
    stary = f"{ZDJ}/POMIAR-petla2.tsv" if PETLA3 else f"{ZDJ}/POMIAR-petla1.tsv"
    if not os.path.exists(stary) and wykonaj:
        os.rename(f"{ZDJ}/POMIAR.tsv", stary)
    ozn = "petla-3" if PETLA3 else "petla-2"
    zdjk = ZDJ3 if PETLA3 else ZDJ2
    out = f"{ZDJ}/POMIAR.tsv" if wykonaj else f"{ZDJ}/POMIAR-{ozn.replace('-', '')}-proba.tsv"
    with open(out, "w", encoding="utf-8") as fp:
        w = csv.writer(fp, delimiter="\t", lineterminator="\n")
        w.writerow(["zbior", "plik", "nr_tezy", "orzeczenie_znalezione", "plik_orzeczenia", "sygnatura_tezy",
                    "sygnatura_orzeczenia", "sygnatura_zgodna", "udzial_wyrazow", "artykuly_normy",
                    "artykul_w_orzeczeniu", "smieci", "urwana", "klasa", "powody", "teza_poczatek",
                    "wyrazow_znaczacych", "ogon_obciety", "uwagi"])
        for rel, zbior, tekst, wy in wyniki:
            if tekst is None:
                pominiete["zniknal-w-trakcie"] += 1
                continue
            if not wy:
                brak_tezy.append(rel)
                w.writerow([zbior, rel, 0, "", "", "", "", "", "", "", "", "", "", "BRAK-TEZY", "plik bez tezy", "",
                            0, False])
                staty[zbior]["BRAK-TEZY"] += 1
                continue
            for r in wy:
                staty[zbior][r["klasa"]] += 1
                for pw in r["powody"].split(";"):
                    if pw:
                        powody_st[zbior][pw] += 1
                        przyklady.setdefault((zbior, pw.split(",")[0]), (rel, r))
                w.writerow([zbior, rel, r["nr"], r["sposob"], os.path.relpath(r["orz"], BIB) if r["orz"] else "",
                            r["syg_t"], r["osyg"], r["syg_zg"], "" if r["udzial"] is None else f"{r['udzial']:.3f}",
                            r["arts"], r["art_obecny"], r["smieci"], r["urwana"], r["klasa"], r["powody"], r["tresc"],
                            len(rdzenie(r["tresc_pelna"])),
                            zbior == "autotezy" and r.get("ogon") is not None and r["klasa"] != "WADA-DOWIEDZIONA",
                            ",".join(x for x in [r.get("uwagi", ""), "znacznik-obciety" if r.get("obc") and
                                                 r["klasa"] != "WADA-DOWIEDZIONA" else ""] if x)])
            docel = nowa_postac(zbior, tekst, wy)
            full = os.path.join(TEZY, rel)
            biez = open(full, encoding="utf-8").read() if os.path.exists(full) else None
            if docel == biez:
                continue
            if rel in zle:
                pominiete["kolizja z pierwszą orkiestrą (manifest powtórzeń)"] += 1
                continue
            granica = t_m1 if rel in ORYG else (os.stat(START).st_mtime if os.path.exists(START) else None)
            if granica and biez is not None and os.stat(full).st_mtime > granica:
                pominiete["kolizja z pierwszą orkiestrą (zmiana po START / po pętli 1)"] += 1
                continue
            if biez is None and rel not in ORYG:
                pominiete["zniknal-w-trakcie"] += 1
                continue
            ruchy.append((rel, zbior, wy, docel, biez))
    rodz = Counter()
    for rel, zbior, wy, docel, biez in ruchy:
        rodz[(zbior, "przywrocenie" if biez is None else ("zdjecie" if docel is None else "zmiana"))] += 1
    with open(f"{ZDJ}/AUTOTEZY-W-ORZECZENIACH{'' if wykonaj else '-proba'}.tsv", "w", encoding="utf-8") as fa:
        fa.write("plik_orzeczenia\tplik_autotez\tnr_tezy\tpowod\n")
        ile_orz = set()
        for rel, zbior, tekst, wy in wyniki:
            if tekst is None:
                continue
            for r in wy:
                if r["klasa"] != "WADA-DOWIEDZIONA" or not r["orz"]:
                    continue
                t = open(r["orz"], encoding="utf-8", errors="replace").read()
                i = t.find("\nAutoteza:")
                if i < 0:
                    continue
                j = t.find("\nTreść:", i)
                sek = re.sub(r"\s+", " ", t[i:j if j > 0 else len(t)])
                klucz = re.sub(r"\s+", " ", r["tresc"])[:80].strip()
                if len(klucz) >= 40 and klucz[:60] in sek:
                    fa.write(f"{os.path.relpath(r['orz'], BIB)}\t{rel}\t{r['nr']}\t{r['powody']}\n")
                    ile_orz.add(r["orz"])
    print(f"KLASY ({ozn}):")
    for z in ZBIORY:
        print(f"  {z}: {dict(staty[z])}")
        print(f"     powody: {dict(powody_st[z].most_common(12))}")
    print(f"ruchy {ozn}: {dict(rodz)}")
    print(f"pominięte: {dict(pominiete)}; plików bez tezy: {len(brak_tezy)}")
    print(f"orzeczeń z autotezą WADA w sekcji Autoteza: {len(ile_orz)}")
    for (z, kod), (rel, r) in sorted(przyklady.items()):
        print(f"PRZYKŁAD {z} {kod}: {rel} t{r['nr']} udzial={r['udzial']} art={r['arts']}:{r['art_obecny']} "
              f"syg={r['syg_t']}|{r['osyg']} :: {r['tresc'][:160]}")
    if not wykonaj:
        print("PRÓBA NA SUCHO — bez zmian")
        return
    os.makedirs(TMPDIR, exist_ok=True)
    with open(MANIF1, "a", encoding="utf-8") as fm:
        for rel, zbior, wy, docel, biez in ruchy:
            full = os.path.join(TEZY, rel)
            relb = os.path.relpath(full, BIB)
            dst = os.path.join(zdjk, "pismiennictwo/tezy", rel)
            wady = "; ".join(f"t{r['nr']}:{r['powody']}" for r in wy if r["klasa"] == "WADA-DOWIEDZIONA") or "brak"
            if biez is None:
                if docel is None:
                    continue
                fd, tmp = tempfile.mkstemp(dir=TMPDIR, suffix=".txt")
                with os.fdopen(fd, "w", encoding="utf-8") as ft:
                    ft.write(docel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                os.replace(tmp, full)
                fm.write(f"przywrocenie\t{relb}\t{ORYG[rel]}\t{ozn}: przywrócone z oryginału bez tez WADA "
                         f"({ozn}): {wady}\n")
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if docel is None:
                os.rename(full, dst)
                fm.write(f"zdjecie\t{relb}\t{dst}\t{ozn}: wszystkie tezy WADA-DOWIEDZIONA: {wady}\n")
                continue
            if not os.path.exists(dst):  # kopia sprzed pętli zostaje, gdy bieg poprawia własny wynik
                shutil.copy2(full, dst)
            fd, tmp = tempfile.mkstemp(dir=TMPDIR, suffix=".txt")
            with os.fdopen(fd, "w", encoding="utf-8") as ft:
                ft.write(docel)
            os.replace(tmp, full)
            fm.write(f"zmiana\t{relb}\t{dst}\t{ozn}: postać = oryginał bez tez WADA{' i bez ogonów =====' if zbior == 'autotezy' else ''}: {wady}\n")
        fm.flush()
    print(f"WYKONANO ({ozn})")


if __name__ == "__main__":
    main2() if PETLA2 else main()

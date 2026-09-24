#!/usr/bin/env python3
"""Naprawa 141: jedna pozycja biblioteki — jeden plik (gałęzie poza aktami).

Dlaczego: kontrola tożsamości (kontrola/tozsamosc_plikow.py, 24.09.2026) pokazała, że ta sama
treść stoi w bibliotece pod kilkoma nazwami, a pozycje orzeczeń i interpretacji mają obok pliku
z pełną treścią drugi plik z samą tezą („Treści nie ma u źródła”). Pozycja zapisana w dwóch
plikach rozjeżdża bazę: dwa numery, dwie tezy, dwie wersje prawdy.

Co robi (gałęzie: orzeczenia, interpretacje-podatkowe, komentarze, linie-orzecznicze,
wzory-pism, pismiennictwo; gałęzi akty nie rusza):
  1. Grupy plików o tym samym odcisku treści — zostaje jeden wzorzec (pierwszeństwo: numer
     DanacoLex z sygnaturą w nagłówku treści, dowolny numer, sygnatura w nagłówku, nazwa bez
     odcisku, kolejność alfabetyczna). Reszta schodzi do zdjętych, poza plikami z numerem
     DanacoLex o innej sygnaturze niż wzorzec (sprawy seryjne — zostają). Teza i Autoteza
     zdejmowanego pliku, których wzorzec nie ma, są dopisywane do wzorca pod metryczką;
     w komentarzach autor zdejmowanego pliku trafia do pola „Autor:” wzorca.
  2. Pliki bez treści (sama teza) w orzeczeniach i interpretacjach — gdy pozycja
     (gałąź, sygnatura, data) ma plik z pełną treścią, teza przechodzi do niego, a plik bez
     treści schodzi; gdy pozycja ma same pliki bez treści, zostaje jeden z połączonymi tezami.
  3. pismiennictwo/komentarze-zrodlowe/legalis — kopie plików linii orzeczniczych schodzą tylko
     wtedy, gdy każdy wiersz treści kopii jest w pliku linii o tym samym tytule.

Nic nie jest kasowane: zdjęcie to os.rename do katalogu zdjętych, zmiana to kopia oryginału
do zdjętych i os.replace nowej postaci. Każdy ruch ma wiersz w MANIFEST.tsv (cofnięcie =
przeniesienie z powrotem). Bez --wykonaj bieg jest próbą na sucho (same liczby).

    python-lex baza/naprawy/n141_powtorzenia.py            # próba na sucho
    python-lex baza/naprawy/n141_powtorzenia.py --wykonaj  # wykonanie
    python-lex baza/naprawy/n141_powtorzenia.py --sprawdz  # sprawdzenie końcowe
    python-lex baza/naprawy/n141_powtorzenia.py --popraw-akapity  # poprawka powtórzonych akapitów
    python-lex baza/naprawy/n141_powtorzenia.py --petla-2 [--wykonaj]  # uwagi weryfikatora, pętla 2:
        puste sekcje „Treść:” dostają znacznik braku treści, pozycje bez treści (także ETPCz
        „bez-daty”) scalane regułą 2; pary dat nie do rozstrzygnięcia -> PETLA-2-do-oceny.tsv
    python-lex baza/naprawy/n141_powtorzenia.py --sprawdz-petla-2
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIB = KORZEN / "zrodla_biblioteka"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-powtorzenia")
MANIFEST = ZDJETE / "MANIFEST.tsv"
ZAKRES = ("orzeczenia", "interpretacje-podatkowe", "komentarze", "linie-orzecznicze",
          "wzory-pism", "pismiennictwo")
POZYCYJNE = ("orzeczenia", "interpretacje-podatkowe")
LEGALIS = "pismiennictwo/komentarze-zrodlowe/legalis/"
ZNACZNIK = "\nTreść:"
BRAK = "Treści nie ma u źródła"
BIALE = b" \t\r\n\x0b\x0c"
PROCESY = 12

W_NAZWA_SYGN = re.compile(r"^(.+?)_(\d{4}-\d{2}-\d{2}|bez-daty)(?:_(.+))?$")
W_NIE_ALNUM = re.compile(r"[^0-9a-ząćęłńóśźż]+")
W_NUMER_KONC = re.compile(r"_(\d+)$")
W_SEKCJA = re.compile(r"^(Teza|Autoteza):[ \t]*", re.MULTILINE)


def alnum(t: str) -> str:
    return W_NIE_ALNUM.sub("", t.lower())


def norm(t: str) -> str:
    return " ".join(t.split())


def odcisk(rel: str, tekst: str) -> str | None:
    """Odcisk treści wg definicji naprawy; None, gdy pliku bez treści."""
    if rel.startswith("pismiennictwo/"):
        tresc = tekst
    else:
        p = tekst.find(ZNACZNIK)
        if p < 0:
            tresc = tekst
        else:
            tresc = tekst[p + len(ZNACZNIK):]
            if tresc.strip().startswith(BRAK):
                return None
    b = tresc.encode("utf-8", "surrogateescape").translate(None, BIALE)
    return hashlib.blake2b(b, digest_size=12).hexdigest()


def czytaj(rel: str) -> str:
    with open(BIB / rel, "rb") as f:
        return f.read().decode("utf-8", "surrogateescape")


def _skan(rels: list[str]) -> list[tuple[str, str | None]]:
    out = []
    for r in rels:
        try:
            out.append((r, odcisk(r, czytaj(r))))
        except OSError:
            out.append((r, "BLAD"))
    return out


def skanuj(rels: list[str]) -> dict[str, str | None]:
    paczki = [rels[i:i + 5000] for i in range(0, len(rels), 5000)]
    wynik: dict[str, str | None] = {}
    with ProcessPoolExecutor(PROCESY) as ex:
        for czesc in ex.map(_skan, paczki):
            wynik.update(czesc)
    return wynik


def lista_plikow() -> list[str]:
    rels = []
    for g in ZAKRES:
        for d, _, pl in os.walk(BIB / g):
            for n in pl:
                if n.endswith(".txt"):
                    rels.append(os.path.relpath(os.path.join(d, n), BIB))
    rels.sort()
    return rels


# ---------- nazwy i sekcje ----------

def nazwa(rel: str) -> tuple[str | None, str | None, int | None, str | None]:
    """(sygnatura alnum, data, numer DanacoLex, przyrostek) z nazwy pliku."""
    stem = Path(rel).stem
    galaz = rel.split("/", 1)[0]
    if galaz in POZYCYJNE:
        m = W_NAZWA_SYGN.match(stem)
        if not m:
            return None, None, None, None
        sygn, data, przyr = m.group(1), m.group(2), m.group(3)
        numer = int(przyr) if przyr and przyr.isdigit() else None
        s = None if sygn.startswith("bez-sygnatury") else alnum(sygn)
        return s or None, data, numer, przyr
    m = W_NUMER_KONC.search(stem)
    return None, None, (int(m.group(1)) if m else None), (m.group(1) if m else None)


def sekcje(tekst: str) -> dict[str, str]:
    """Teza i Autoteza z głowy pliku (przed „Treść:”)."""
    p = tekst.find(ZNACZNIK)
    glowa = tekst if p < 0 else tekst[:p]
    out = {}
    pozycje = [(m.group(1), m.start(), m.end()) for m in W_SEKCJA.finditer(glowa)]
    for i, (k, s, e) in enumerate(pozycje):
        koniec = pozycje[i + 1][1] if i + 1 < len(pozycje) else len(glowa)
        tresc = glowa[e:koniec].strip()
        if tresc:
            out[k] = (out[k] + "\n\n" + tresc) if k in out else tresc
    return out


def dopisz(tekst: str, dodatki: dict[str, list[str]]) -> str:
    """Dopisuje akapity do sekcji Teza/Autoteza pod metryczką (tworzy sekcję, gdy jej nie ma)."""
    for klucz in ("Teza", "Autoteza"):
        nowe = dodatki.get(klucz) or []
        if not nowe:
            continue
        p = tekst.find(ZNACZNIK)
        glowa, reszta = (tekst, "") if p < 0 else (tekst[:p], tekst[p:])
        pozycje = [(m.group(1), m.start(), m.end()) for m in W_SEKCJA.finditer(glowa)]
        blok = "\n\n".join(nowe)
        tu = [x for x in pozycje if x[0] == klucz]
        if tu:
            _, s, e = tu[-1]
            nast = [x[1] for x in pozycje if x[1] > s]
            kon = nast[0] if nast else len(glowa)
            sekc = glowa[s:kon].rstrip()
            glowa = glowa[:s] + sekc + "\n\n" + blok + "\n" + ("\n" if nast else "") + glowa[kon:].lstrip("\n")
        else:
            if klucz == "Teza" and any(x[0] == "Autoteza" for x in pozycje):
                s = [x[1] for x in pozycje if x[0] == "Autoteza"][0]
                glowa = glowa[:s].rstrip("\n") + "\n\nTeza:\n" + blok + "\n\n" + glowa[s:]
            else:
                glowa = glowa.rstrip("\n") + "\n\n" + klucz + ":\n" + blok + "\n"
        tekst = glowa + reszta
    return tekst


def brakujace(wzor: dict[str, str], dod: dict[str, str], juz: dict[str, list[str]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for k, v in dod.items():
        # porównanie wiersz po wierszu: dopisuje się tylko wiersze tezy, których wzorzec nie ma
        mam = {norm(x) for x in wzor.get(k, "").splitlines() if norm(x)}
        for x in juz.get(k, []):
            mam |= {norm(y) for y in x.splitlines() if norm(y)}
        nowe = []
        for w in v.splitlines():
            if norm(w) and norm(w) not in mam:
                nowe.append(w.strip())
                mam.add(norm(w))
        if nowe:
            out.setdefault(k, []).append("\n".join(nowe))
    return out


def autor(tekst: str) -> str:
    m = re.search(r"^Autor:[ \t]*(.*)$", tekst.split(ZNACZNIK, 1)[0], re.MULTILINE)
    return m.group(1).strip() if m else ""


# ---------- plan ----------

def _szczegoly(rels: list[str]) -> list[tuple[str, dict]]:
    out = []
    for r in rels:
        t = czytaj(r)
        p = t.find(ZNACZNIK)
        tresc = t[p + len(ZNACZNIK):] if p >= 0 else t
        out.append((r, {"odc": odcisk(r, t), "sek": sekcje(t), "glowa": alnum(tresc[:400]),
                        "autor": autor(t), "sha": hashlib.sha1(t.encode("utf-8", "surrogateescape")).hexdigest()}))
    return out


def szczegoly(rels: list[str]) -> dict[str, dict]:
    rels = sorted(set(rels))
    paczki = [rels[i:i + 2000] for i in range(0, len(rels), 2000)]
    w: dict[str, dict] = {}
    with ProcessPoolExecutor(PROCESY) as ex:
        for cz in ex.map(_szczegoly, paczki):
            w.update(cz)
    return w


def klucz_wzorca(rel: str, sz: dict) -> tuple:
    sygn, _, numer, przyr = nazwa(rel)
    w_glowie = bool(sygn) and sygn in sz[rel]["glowa"]
    if numer is not None and w_glowie:
        return (0, numer, rel)
    if numer is not None:
        return (1, numer, rel)
    if w_glowie:
        return (2, 0, rel)
    if przyr is None:
        return (3, 0, rel)
    return (4, 0, rel)


def planuj(odciski: dict[str, str | None]):
    ruchy = []            # (rodzaj, rel, docelowy, powód)
    dodatki: dict[str, dict[str, list[str]]] = defaultdict(dict)   # wzorzec -> sekcja -> akapity
    autorzy: dict[str, list[str]] = defaultdict(list)
    zdjete: set[str] = set()
    licz = Counter()

    # --- reguła 1 ---
    grupy = defaultdict(list)
    for r, o in odciski.items():
        if o and o != "BLAD":
            grupy[o].append(r)
    grupy = {o: g for o, g in grupy.items() if len(g) > 1}
    kandydaci = [r for g in grupy.values() for r in g]
    sz = szczegoly(kandydaci)
    for o, g in grupy.items():
        g = [r for r in g if sz[r]["odc"] == o]      # przeliczony odcisk z dysku
        if len(g) < 2:
            continue
        g.sort(key=lambda r: klucz_wzorca(r, sz))
        wz = g[0]
        s_wz = nazwa(wz)[0]
        for r in g[1:]:
            s, _, numer, _ = nazwa(r)
            if numer is not None and s and s_wz and s != s_wz:
                ruchy.append(("wyjatek-seryjne", r, wz, "ta sama treść, inna sprawa z numerem DanacoLex"))
                licz["wyjatek-seryjne"] += 1
                continue
            brak = brakujace(sz[wz]["sek"], sz[r]["sek"], dodatki[wz])
            for k, v in brak.items():
                dodatki[wz].setdefault(k, []).extend(v)
                licz["scalenie-tez-r1"] += len(v)
            if r.startswith("komentarze/"):
                a = sz[r]["autor"]
                if a and a not in sz[wz]["autor"] and a not in autorzy[wz]:
                    autorzy[wz].append(a)
                    licz["dopisany-autor"] += 1
            ruchy.append(("zdjecie-kopii", r, wz, f"ta sama treść co wzorzec (odcisk {o})"))
            zdjete.add(r)
            licz["zdjecie-kopii/" + r.split("/", 1)[0]] += 1

    # --- reguła 2 ---
    poz = defaultdict(list)
    for r, o in odciski.items():
        g = r.split("/", 1)[0]
        if g not in POZYCYJNE or r in zdjete or o == "BLAD":
            continue
        s, d, _, _ = nazwa(r)
        if s and d:
            poz[(g, s, d)].append(r)
    potrzebne = []
    wybrane = {}
    for k, pl in poz.items():
        bez = [r for r in pl if odciski[r] is None]
        if not bez or len(pl) < 2:
            continue
        if k[2] == "bez-daty":
            licz["pominiete-bez-daty"] += len(bez)
            continue
        wybrane[k] = pl
        potrzebne.extend(pl)
    sz2 = szczegoly([r for r in potrzebne if r not in sz])
    sz2.update({r: sz[r] for r in potrzebne if r in sz})
    for k, pl in wybrane.items():
        pl = [r for r in pl if r in sz2]
        pelne = sorted(r for r in pl if sz2[r]["odc"] is not None)
        bez = sorted(r for r in pl if sz2[r]["odc"] is None)
        if not bez or len(pl) < 2:
            continue
        powod_extra = ""
        if pelne:
            if len(pelne) == 1:
                cel = pelne[0]
            else:
                num = [r for r in pelne if nazwa(r)[2] is not None]
                cel = (num or pelne)[0]
                powod_extra = f"; pozycja ma {len(pelne)} plików z pełną treścią — teza do {'pliku z numerem' if num else 'pierwszego'}"
                licz["wiele-pelnych"] += 1
            zrodla = bez
        else:
            bez.sort(key=lambda r: (nazwa(r)[2] is None, nazwa(r)[2] or 0, nazwa(r)[3] is not None, r))
            cel, zrodla = bez[0], bez[1:]
        for r in zrodla:
            brak = brakujace(sz2[cel]["sek"], sz2[r]["sek"], dodatki[cel])
            for kk, v in brak.items():
                dodatki[cel].setdefault(kk, []).extend(v)
                licz["scalenie-tez-r2"] += len(v)
            ruchy.append(("zdjecie-bez-tresci", r, cel, "plik bez treści tej samej pozycji" + powod_extra))
            zdjete.add(r)
            licz["zdjecie-bez-tresci/" + k[0]] += 1
    sz.update(sz2)

    # --- reguła 3 ---
    linie = {}
    for r in odciski:
        if r.startswith("linie-orzecznicze/"):
            t = czytaj(r)
            m = re.search(r"^Tytuł:[ \t]*(.*)$", t, re.MULTILINE)
            if m:
                linie.setdefault(norm(m.group(1)), []).append((r, set(norm(x) for x in t.splitlines() if norm(x))))
    pominiete_linie = []
    for r in odciski:
        if not r.startswith(LEGALIS) or r in zdjete:
            continue
        t = czytaj(r)
        m = re.search(r"^Tytuł:[ \t]*(.*)$", t, re.MULTILINE) or re.search(r"^# (.*)$", t, re.MULTILINE)
        if not m or norm(m.group(1)) not in linie:
            continue
        wiersze = []
        for x in t.splitlines():
            n = norm(x)
            if not n or n.startswith("# ") or n.startswith("- documentId") or n.startswith("- pobrano") \
                    or n == "---" or n.startswith("Tytuł:") or n.startswith("Identyfikator Legalis:") \
                    or n.startswith("Pobrano:") or n == "Treść:":
                continue
            wiersze.append(n)
        cel = None
        for lr, zbior in linie[norm(m.group(1))]:
            if all(w in zbior for w in wiersze):
                cel = lr
                break
        if cel:
            ruchy.append(("zdjecie-kopii-linii", r, cel, "kopia pliku linii orzeczniczej — każdy wiersz obecny w linii"))
            zdjete.add(r)
            licz["zdjecie-kopii/pismiennictwo(legalis-linie)"] += 1
        else:
            brakuje = sum(1 for w in wiersze if not any(w in z for _, z in linie[norm(m.group(1))]))
            pominiete_linie.append((r, linie[norm(m.group(1))][0][0], f"{brakuje} wierszy spoza pliku linii"))
            licz["pominiete-linie"] += 1

    zmiany = {}
    for cel in set(k for k, v in dodatki.items() if v) | set(autorzy):
        if cel in zdjete:
            licz["BLAD-cel-zdjety"] += 1
            continue
        zmiany[cel] = (dodatki.get(cel, {}), autorzy.get(cel, []))
    return ruchy, zmiany, pominiete_linie, licz, sz


# ---------- wykonanie ----------

def wykonaj(ruchy, zmiany, pominiete_linie, sz, odciski):
    ZDJETE.mkdir(parents=True, exist_ok=True)
    tmpdir = ZDJETE / "_tmp"
    tmpdir.mkdir(exist_ok=True)
    nowy = not MANIFEST.exists()
    wyk = Counter()
    with open(MANIFEST, "a", encoding="utf-8") as man:
        if nowy:
            man.write("rodzaj_ruchu\tsciezka_wzgledna\tsciezka_w_zdjetych\tplik_docelowy_albo_zachowany\tpowod\n")
        # zmiany najpierw — tezy trafiają do celu, zanim źródło zejdzie
        for cel, (dod, aut) in sorted(zmiany.items()):
            t = czytaj(cel)
            if hashlib.sha1(t.encode("utf-8", "surrogateescape")).hexdigest() != sz[cel]["sha"]:
                wyk["pominiete-cel-zmieniony"] += 1
                continue
            nt = dopisz(t, dod)
            if aut:
                a0 = autor(nt)
                nowa = ", ".join([a0] + aut) if a0 else ", ".join(aut)
                glowa, _, reszta = nt.partition(ZNACZNIK)
                if re.search(r"^Autor:.*$", glowa, re.MULTILINE):
                    glowa = re.sub(r"^Autor:.*$", lambda _: "Autor: " + nowa, glowa, count=1, flags=re.MULTILINE)
                else:
                    glowa = glowa.rstrip("\n") + "\nAutor: " + nowa + "\n"
                nt = glowa + ZNACZNIK + reszta
            if nt == t:
                continue
            kopia = ZDJETE / cel
            kopia.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(BIB / cel, kopia)
            fd, tmp = tempfile.mkstemp(dir=tmpdir, suffix=".txt")
            with os.fdopen(fd, "wb") as f:
                f.write(nt.encode("utf-8", "surrogateescape"))
            os.chmod(tmp, os.stat(BIB / cel).st_mode & 0o777)
            os.replace(tmp, BIB / cel)
            opis = []
            if dod:
                opis.append("dopisane: " + ", ".join(f"{k}×{len(v)}" for k, v in dod.items()))
            if aut:
                opis.append("dopisany autor: " + ", ".join(aut))
            man.write(f"zmiana\t{cel}\t{kopia}\t{cel}\t{'; '.join(opis)}\n")
            wyk["zmiana"] += 1
        for rodzaj, r, cel, powod in ruchy:
            if rodzaj == "wyjatek-seryjne":
                man.write(f"{rodzaj}\t{r}\t-\t{cel}\t{powod}\n")
                wyk[rodzaj] += 1
                continue
            try:
                t = czytaj(r)
            except OSError:
                wyk["pominiete-brak-pliku"] += 1
                continue
            if rodzaj != "zdjecie-kopii-linii" and odcisk(r, t) != sz.get(r, {}).get("odc", odciski.get(r)):
                wyk["pominiete-odcisk-zmieniony"] += 1
                continue
            if cel and not (BIB / cel).exists():
                wyk["pominiete-brak-celu"] += 1
                continue
            dok = ZDJETE / r
            dok.parent.mkdir(parents=True, exist_ok=True)
            if dok.exists():
                wyk["pominiete-kolizja-w-zdjetych"] += 1
                continue
            os.rename(BIB / r, dok)
            man.write(f"{rodzaj}\t{r}\t{dok}\t{cel}\t{powod}\n")
            wyk[rodzaj] += 1
        for r, cel, powod in pominiete_linie:
            man.write(f"pominiete-linii\t{r}\t-\t{cel}\t{powod}\n")
        man.flush()
    try:
        tmpdir.rmdir()
    except OSError:
        pass
    return wyk


def sprawdz():
    rels = lista_plikow()
    odc = skanuj(rels)
    grupy = defaultdict(list)
    for r, o in odc.items():
        if o and o != "BLAD":
            grupy[o].append(r)
    wiel = {o: g for o, g in grupy.items() if len(g) > 1}
    seryjne = 0
    niesery = []
    for o, g in wiel.items():
        numy = [nazwa(r) for r in g]
        syg = {n[0] for n in numy}
        if all(n[2] is not None for n in numy) and len(syg) == len(g):
            seryjne += 1
        else:
            # grupa, w której każda para to inna sygnatura z numerem, poza jednym wzorcem
            niesery.append(g)
    poz = defaultdict(list)
    for r, o in odc.items():
        g = r.split("/", 1)[0]
        if g in POZYCYJNE:
            s, d, _, _ = nazwa(r)
            if s and d and d != "bez-daty":
                poz[(g, s, d)].append(r)
    bez_z_innym = sum(1 for pl in poz.values() if len(pl) > 1 for r in pl if odc[r] is None)
    return {"plikow": Counter(r.split("/", 1)[0] for r in rels), "grup_wiecej_niz_1": len(wiel),
            "grup_czysto_seryjnych": seryjne, "grup_innych": len(niesery),
            "przyklady_innych": niesery[:5], "bez_tresci_z_innym_plikiem_pozycji": bez_z_innym}


def popraw_akapity():
    """Poprawka po pierwszym wykonaniu: dopisana teza bywała dłuższą wersją tezy wzorca, więc
    jej pierwszy akapit powtarzał akapit już obecny. Usuwa z dopisanej części akapity, które
    wzorzec miał przed zmianą albo które powtarzają się w dopisanej części. Oryginał każdego
    pliku leży w zdjętych (wiersz „zmiana” manifestu), więc poprawka jest odwracalna."""
    wyk = Counter()
    wiersze = [l.rstrip("\n").split("\t") for l in open(MANIFEST, encoding="utf-8")]
    zmiany = [w for w in wiersze if w[0] == "zmiana"]
    tmpdir = ZDJETE / "_tmp"
    tmpdir.mkdir(exist_ok=True)
    with open(MANIFEST, "a", encoding="utf-8") as man:
        for w in zmiany:
            rel, kopia = w[1], w[2]
            orig = open(kopia, "rb").read().decode("utf-8", "surrogateescape")
            teraz = czytaj(rel)
            so, st = sekcje(orig), sekcje(teraz)
            dod = {}
            for k in ("Teza", "Autoteza"):
                widziane = {norm(x) for x in so.get(k, "").splitlines() if norm(x)}
                zost = []
                for x in st.get(k, "").splitlines():
                    if norm(x) and norm(x) not in widziane:
                        zost.append(x.strip())
                        widziane.add(norm(x))
                if zost:
                    dod[k] = ["\n".join(zost)]
            nt = dopisz(orig, dod)
            aut = autor(teraz)
            if aut != autor(orig):
                glowa, _, reszta = nt.partition(ZNACZNIK)
                glowa = re.sub(r"^Autor:.*$", lambda _: "Autor: " + aut, glowa, count=1, flags=re.MULTILINE)
                nt = glowa + ZNACZNIK + reszta
            if nt == teraz:
                continue
            fd, tmp = tempfile.mkstemp(dir=tmpdir, suffix=".txt")
            with os.fdopen(fd, "wb") as f:
                f.write(nt.encode("utf-8", "surrogateescape"))
            os.chmod(tmp, os.stat(BIB / rel).st_mode & 0o777)
            os.replace(tmp, BIB / rel)
            man.write(f"zmiana-poprawka\t{rel}\t{kopia}\t{rel}\tusunięte powtórzone akapity tezy (oryginał sprzed zmiany w zdjętych)\n")
            wyk["poprawione"] += 1
    try:
        tmpdir.rmdir()
    except OSError:
        pass
    return wyk


# ---------- pętla poprawkowa 2 ----------

REPERTORIA_NIE_SN = {"Ka", "ACa", "AKa", "AUa", "APa", "AGa", "Ca", "Pa", "Ua", "Ga"}
ZNACZNIK_TEZA = "Treści nie ma u źródła — źródłem tej pozycji jest teza."
ETPCZ = "orzeczenia/europejski-trybunal-praw-czlowieka/rok-nieustalony"
ZDJETE_P2 = ZDJETE / "petla-2"
DO_OCENY_P2 = ZDJETE / "PETLA-2-do-oceny.tsv"


def _pusta_tresc(t: str) -> bool:
    p = t.find(ZNACZNIK)
    return p >= 0 and not t[p + len(ZNACZNIK):].strip()


def _z_znacznikiem(t: str) -> str:
    p = t.find(ZNACZNIK)
    return t[:p].rstrip("\n") + "\n" + ZNACZNIK + "\n" + ZNACZNIK_TEZA + "\n"


def _podobne(a: str, b: str) -> float:
    import difflib
    return difflib.SequenceMatcher(None, norm(a), norm(b), autojunk=False).ratio()


def _rok_sygn(sygn_alnum: str) -> int | None:
    m = re.search(r"(\d{2})$", sygn_alnum)
    if not m:
        return None
    r = int(m.group(1))
    return 2000 + r if r <= 30 else 1900 + r


def planuj_petla2():
    """Pętla 2 (uwagi weryfikatora):
    a) pliki z pustą sekcją „Treść:” (bez tekstu i bez znacznika) dostają znacznik
       „Treści nie ma u źródła — źródłem tej pozycji jest teza.” — tracą wspólny odcisk pustej
       treści i podlegają regule 2;
    b) gdy pozycja (gałąź, sygnatura, data) takiego pliku ma inny plik — reguła 2a/2b;
    c) pary o tej samej sygnaturze w tym zbiorze: plik „bez-daty” schodzi do pliku z datą,
       gdy tezy są podobne (≥ 0,6); dwa pliki z różnymi datami scala się tylko wtedy, gdy jedna
       data jest niemożliwa (rok wcześniejszy niż rok sygnatury) — reszta idzie do oceny ręcznej;
    d) ETPCz, rok-nieustalony: pliki bez treści tej samej skargi (metryczka bez daty i rodzaju,
       więc nic ich nie rozróżnia) — reguła 2a/2b: zostaje plik z treścią albo najniższy numer."""
    wszystkie = lista_plikow()
    orz = [r for r in wszystkie if r.startswith("orzeczenia/")]
    teksty: dict[str, str] = {}

    def tekst(r):
        if r not in teksty:
            teksty[r] = czytaj(r)
        return teksty[r]

    puste = [r for r in orz if _pusta_tresc(tekst(r))] if False else None
    # puste treści: przelicz z dysku całe orzeczenia (szybko, 12 procesów)
    odc = skanuj(orz)
    pusty_odc = odcisk("orzeczenia/x", "a\nTreść:\n")
    puste = sorted(r for r, o in odc.items() if o == pusty_odc)
    poz = defaultdict(list)
    for r in orz:
        s, d, _, _ = nazwa(r)
        if s and d:
            poz[("orzeczenia", s, d)].append(r)

    nowe: dict[str, str] = {}          # rel -> nowa postać
    opis: dict[str, list[str]] = defaultdict(list)
    ruchy: list[tuple[str, str, str]] = []   # (rel, cel, powód)
    zdjete: set[str] = set()
    do_oceny: list[tuple[str, str, str]] = []
    licz = Counter()

    def biezacy(r):
        return nowe.get(r, tekst(r))

    def bez_tresci(r):
        return r in puste or odc.get(r) is None

    def sad(r):
        m = re.search(r"^Sąd:[ \t]*(.*)$", tekst(r).split(ZNACZNIK, 1)[0], re.MULTILINE)
        return alnum(m.group(1)) if m else ""

    def ten_sam_sad(a, b):
        """Zgodność sądu z metryczek. Nazwa ogólna („Sąd apelacyjny”) zgadza się z pełną; wpis
        „Sąd Najwyższy” przy repertorium sądu powszechnego drugiej instancji (Ka, ACa, AKa, AUa,
        APa, AGa, Ca, Pa, Ua, Ga) jest błędem metryczki i nie rozróżnia orzeczeń."""
        sa, sb = sad(a), sad(b)
        if not sa or not sb or sa.startswith(sb) or sb.startswith(sa):
            return True
        rep = (Path(a).stem.split("_") + [""])[1]
        if "sądnajwyższy" in (sa, sb) and rep in REPERTORIA_NIE_SN:
            return True
        return False

    def scal(zrodlo, cel, powod, rodzaj_licz):
        dod = brakujace(sekcje(biezacy(cel)), sekcje(tekst(zrodlo)), {})
        if dod:
            nowe[cel] = dopisz(biezacy(cel), dod)
            opis[cel].append("dopisane z " + Path(zrodlo).name + ": " + ", ".join(f"{k}×{len(v)}" for k, v in dod.items()))
            licz["scalenie-tez-p2"] += 1
        ruchy.append((zrodlo, cel, powod))
        zdjete.add(zrodlo)
        licz[rodzaj_licz] += 1

    # a) znacznik
    for r in puste:
        nowe[r] = _z_znacznikiem(tekst(r))
        opis[r].append("wpisany znacznik braku treści (pusta sekcja Treść)")
        licz["znacznik-braku-tresci"] += 1

    # b) pozycje z innym plikiem
    for r in puste:
        s, d, _, _ = nazwa(r)
        pl = [x for x in poz[("orzeczenia", s, d)] if x != r and x not in zdjete]
        if not pl or r in zdjete:
            continue
        pelne = [x for x in pl if not bez_tresci(x)]
        if pelne:
            pelne.sort(key=lambda x: (nazwa(x)[2] is None, x))
            if len(pelne) > 1:
                licz["uwaga-kilka-pelnych"] += 1
            if not ten_sam_sad(r, pelne[0]):
                do_oceny.append((r, pelne[0], "ta sama sygnatura i data, inny sąd w metryczce"))
                continue
            scal(r, pelne[0], "petla-2: reguła 2a — pozycja ma plik z pełną treścią", "zdjecie-2a")
        else:
            grupa = sorted([r] + pl, key=lambda x: (nazwa(x)[2] is None, nazwa(x)[2] or 0, x))
            cel = grupa[0]
            for x in grupa[1:]:
                if x not in zdjete:
                    scal(x, cel, "petla-2: reguła 2b — pozycja ma same pliki bez treści", "zdjecie-2b")

    # c) pary o tej samej sygnaturze w zbiorze pustych
    po_sygn = defaultdict(list)
    for r in puste:
        if r not in zdjete:
            po_sygn[(str(Path(r).parent.parent), nazwa(r)[0])].append(r)
    for (_, s), pl in po_sygn.items():
        pl = [x for x in pl if x not in zdjete]
        if len(pl) < 2:
            continue
        bezd = [x for x in pl if nazwa(x)[1] == "bez-daty"]
        zd = [x for x in pl if nazwa(x)[1] != "bez-daty"]
        if len(bezd) > 1:   # ta sama pozycja „bez-daty” — reguła 2b
            bezd.sort(key=lambda x: (nazwa(x)[2] or 0, x))
            for x in bezd[1:]:
                scal(x, bezd[0], "petla-2: reguła 2b — ta sama pozycja bez daty", "zdjecie-2b")
            bezd = bezd[:1]
        if bezd and len(zd) == 1:
            p = _podobne(sekcje(tekst(bezd[0])).get("Teza", ""), sekcje(tekst(zd[0])).get("Teza", ""))
            if p >= 0.6 and ten_sam_sad(bezd[0], zd[0]):
                scal(bezd[0], zd[0], f"petla-2: plik bez daty tej samej sygnatury, teza podobna ({p:.2f}) — data z pliku docelowego", "zdjecie-bez-daty-do-daty")
            else:
                do_oceny.append((bezd[0], zd[0], f"teza niepodobna ({p:.2f}) albo inny sąd"))
        elif bezd and zd:
            do_oceny.append((bezd[0], " | ".join(zd), "kilka plików z datą"))
        if len(zd) == 2:
            rs = _rok_sygn(s)
            zle = [x for x in zd if rs and int(nazwa(x)[1][:4]) < rs]
            p = _podobne(sekcje(tekst(zd[0])).get("Teza", ""), sekcje(tekst(zd[1])).get("Teza", ""))
            if len(zle) == 1 and p >= 0.6 and ten_sam_sad(zd[0], zd[1]):
                dobry = [x for x in zd if x != zle[0]][0]
                scal(zle[0], dobry, f"petla-2: data {nazwa(zle[0])[1]} wcześniejsza niż rok sygnatury — ta sama sprawa, teza podobna ({p:.2f})", "zdjecie-zla-data")
            else:
                do_oceny.append((zd[0], zd[1], f"dwie możliwe daty, teza podobna {p:.2f} — do oceny ręcznej"))
        elif len(zd) > 2:
            do_oceny.append((zd[0], " | ".join(zd[1:]), "więcej niż dwie daty"))

    # d) ETPCz bez daty
    etp = defaultdict(list)
    for r in orz:
        if r.startswith(ETPCZ + "/") and r not in zdjete:
            s, d, _, _ = nazwa(r)
            if s and d == "bez-daty":
                etp[s].append(r)
    for s, pl in etp.items():
        if len(pl) < 2 or not any(bez_tresci(x) for x in pl):
            continue
        pelne = sorted([x for x in pl if not bez_tresci(x)], key=lambda x: (nazwa(x)[2] or 0, x))
        if pelne:
            if len(pelne) > 1:
                licz["uwaga-etpcz-kilka-pelnych"] += 1
            for x in pl:
                if bez_tresci(x):
                    scal(x, pelne[0], "petla-2: ETPCz reguła 2a — skarga ma plik z pełną treścią; metryczka bez daty i rodzaju", "zdjecie-etpcz-2a")
        else:
            gr = sorted(pl, key=lambda x: (nazwa(x)[2] or 0, x))
            for x in gr[1:]:
                scal(x, gr[0], "petla-2: ETPCz reguła 2b — same pliki bez treści tej samej skargi; metryczka bez daty i rodzaju nie rozróżnia orzeczeń", "zdjecie-etpcz-2b")
    for r in zdjete:
        nowe.pop(r, None)
    return puste, nowe, opis, ruchy, do_oceny, licz


def wykonaj_petla2(nowe, opis, ruchy, do_oceny):
    tmpdir = ZDJETE / "_tmp"
    tmpdir.mkdir(exist_ok=True)
    wyk = Counter()
    with open(MANIFEST, "a", encoding="utf-8") as man:
        for cel, nt in sorted(nowe.items()):
            kopia = ZDJETE_P2 / cel
            kopia.parent.mkdir(parents=True, exist_ok=True)
            if kopia.exists():
                wyk["pominiete-kolizja"] += 1
                continue
            shutil.copy2(BIB / cel, kopia)
            fd, tmp = tempfile.mkstemp(dir=tmpdir, suffix=".txt")
            with os.fdopen(fd, "wb") as f:
                f.write(nt.encode("utf-8", "surrogateescape"))
            os.chmod(tmp, os.stat(BIB / cel).st_mode & 0o777)
            os.replace(tmp, BIB / cel)
            man.write(f"zmiana\t{cel}\t{kopia}\t{cel}\tpetla-2: {'; '.join(opis[cel])}\n")
            wyk["zmiana"] += 1
        for r, cel, powod in ruchy:
            if not (BIB / cel).exists() or not (BIB / r).exists():
                wyk["pominiete-brak-pliku"] += 1
                continue
            dok = ZDJETE_P2 / r
            dok.parent.mkdir(parents=True, exist_ok=True)
            if dok.exists():
                wyk["pominiete-kolizja"] += 1
                continue
            os.rename(BIB / r, dok)
            man.write(f"zdjecie-bez-tresci\t{r}\t{dok}\t{cel}\t{powod}\n")
            wyk["zdjecie-bez-tresci"] += 1
        for a, b, powod in do_oceny:
            man.write(f"pominiete-petla-2\t{a}\t-\t{b}\tpetla-2: {powod}\n")
    with open(DO_OCENY_P2, "w", encoding="utf-8") as f:
        f.write("plik\tinne_pliki\tpowod\n")
        for a, b, powod in do_oceny:
            f.write(f"{a}\t{b}\t{powod}\n")
    try:
        tmpdir.rmdir()
    except OSError:
        pass
    return wyk


def sprawdz_petla2():
    """Sprawdzenie jak u weryfikatora: grupy odcisków (także pusta treść) i pozycje z „bez-daty”."""
    rels = lista_plikow()
    odc = skanuj(rels)
    grupy = defaultdict(list)
    for r, o in odc.items():
        if o and o != "BLAD":
            grupy[o].append(r)
    niesery = 0
    for g in grupy.values():
        if len(g) < 2:
            continue
        numy = [nazwa(r) for r in g]
        if not (all(n[2] is not None for n in numy) and len({n[0] for n in numy}) == len(g)):
            niesery += 1
    poz = defaultdict(list)
    for r in rels:
        g = r.split("/", 1)[0]
        if g in POZYCYJNE:
            s, d, _, _ = nazwa(r)
            if s and d:
                poz[(g, s, d)].append(r)
    bez = [r for pl in poz.values() if len(pl) > 1 for r in pl if odc[r] is None]
    pusty = odcisk("orzeczenia/x", "a\nTreść:\n")
    return {"plikow": dict(Counter(r.split("/", 1)[0] for r in rels)),
            "grup_nieseryjnych": niesery,
            "pustych_tresci": sum(1 for o in odc.values() if o == pusty),
            "bez_tresci_w_zajetej_pozycji_z_bez_daty": len(bez),
            "przyklady": bez[:5]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wykonaj", action="store_true")
    ap.add_argument("--sprawdz", action="store_true")
    ap.add_argument("--popraw-akapity", action="store_true")
    ap.add_argument("--petla-2", action="store_true", help="poprawki weryfikatora (pętla 2); z --wykonaj wykonuje")
    ap.add_argument("--sprawdz-petla-2", action="store_true")
    a = ap.parse_args()
    if a.sprawdz_petla_2:
        print(json.dumps(sprawdz_petla2(), ensure_ascii=False, indent=1))
        return
    if a.petla_2:
        puste, nowe, opis, ruchy, do_oceny, licz = planuj_petla2()
        print(json.dumps({"pustych_tresci": len(puste), "plan": dict(licz), "zmian": len(nowe),
                          "zdjec": len(ruchy), "do_oceny": len(do_oceny)}, ensure_ascii=False, indent=1))
        if a.wykonaj:
            print(json.dumps(dict(wykonaj_petla2(nowe, opis, ruchy, do_oceny)), ensure_ascii=False))
        return
    if a.popraw_akapity:
        print(json.dumps(dict(popraw_akapity()), ensure_ascii=False))
        return
    if a.sprawdz:
        w = sprawdz()
        w["plikow"] = dict(w["plikow"])
        print(json.dumps(w, ensure_ascii=False, indent=1))
        return
    rels = lista_plikow()
    przed = Counter(r.split("/", 1)[0] for r in rels)
    print("plików przed:", dict(przed), file=sys.stderr)
    odc = skanuj(rels)
    print("odciski policzone", file=sys.stderr)
    ruchy, zmiany, pom, licz, sz = planuj(odc)
    print(json.dumps({"przed": dict(przed), "plan": dict(licz), "zmian_plikow": len(zmiany)},
                     ensure_ascii=False, indent=1))
    if a.wykonaj:
        wyk = wykonaj(ruchy, zmiany, pom, sz, odc)
        po = Counter(r.split("/", 1)[0] for r in lista_plikow())
        print(json.dumps({"wykonane": dict(wyk), "po": dict(po)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Naprawa 156: jeden dokument piśmiennictwa — jeden plik.

Dlaczego: metryka biblioteki z 24.09.2026 (dokumentacja/METRYKA-BIBLIOTEKI-20260924.md)
policzyła w pismiennictwo/otwarte 1 161 plików o treści identycznej z innym plikiem.
Te same pliki zdjęła już 24.09.2026 naprawa 141 (baza/naprawy/n141_powtorzenia.py, katalog
zdjętych 20260924-powtorzenia, 1 161 wierszy „zdjecie-kopii” dla pismiennictwo/otwarte).
Naprawa 156 jest biegiem potwierdzającym: liczy grupy od nowa na bieżącym stanie i zdejmuje
tylko to, co jeszcze zostało, wedle reguł niżej. Wyborów wzorca dokonanych przez naprawę 141
nie cofa — cofnięcie wyjęłoby pliki z jej katalogu zdjętych i zerwało jej manifest; takie
różnice wypisuje jako uwagę (--n141).

Zakres: zrodla_biblioteka/pismiennictwo POZA komentarze-zrodlowe (inny tor) i POZA tezy
(materiał orzeczniczy).

Reguły:
  * Odcisk treści: blake2b (digest_size=12) z treści bez białych znaków. Treść to cały plik,
    chyba że plik ma wiersz „Treść:” — wtedy część po nim.
  * Pliki z tłumaczeniem (wiersz „Treść oryginalna (”) nie wchodzą do grup — nie są kopiami
    swoich oryginałów.
  * Grupy, w których treść ma mniej niż 500 znaków (bez białych znaków; także puste), nie są
    zdejmowane — to może być wspólna stopka, nie ten sam dokument. Wypisywane osobno.
  * W grupie zostaje plik z pełniejszymi danymi opisowymi (wiersze metryczki „Tytuł:”,
    „Autor:”, „Źródło:” i pokrewne nad treścią); przy równych — pelne-teksty przed pdf,
    potem krótsza ścieżka, potem kolejność alfabetyczna. Reszta schodzi jako kopie.
  * Teza/Autoteza zdejmowanego pliku, których wzorzec nie ma, przechodzą do wzorca
    (zmiana: kopia oryginału do zdjętych, nowa postać przez plik tymczasowy i os.replace).
  * Plik zmieniony w ostatnich 10 minutach (przez kogoś innego) jest pomijany i wypisywany.

Nic nie jest kasowane: zdjęcie to os.rename do katalogu zdjętych, każdy ruch ma wiersz
w MANIFEST.tsv (rodzaj, ścieżka, ścieżka_w_zdjętych, nowa_ścieżka, powód) — cofnięcie to
przeniesienie z powrotem. Bez --wykonaj bieg jest próbą na sucho (liczby i 20 losowych grup).

    python-lex baza/naprawy/n156_powtorzenia_pismiennictwo.py            # próba na sucho
    python-lex baza/naprawy/n156_powtorzenia_pismiennictwo.py --wykonaj  # wykonanie
    python-lex baza/naprawy/n156_powtorzenia_pismiennictwo.py --n141     # porównanie z n141
"""
from __future__ import annotations

import argparse
import hashlib
import os
import random
import re
import shutil
import sys
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIB = KORZEN / "zrodla_biblioteka"
GALAZ = "pismiennictwo"
POZA = ("pismiennictwo/komentarze-zrodlowe", "pismiennictwo/tezy")
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-powtorzenia-pismiennictwo")
MANIFEST = ZDJETE / "MANIFEST.tsv"
N141 = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-powtorzenia/MANIFEST.tsv")
ZNACZNIK = "Treść:"
TLUMACZENIE = "Treść oryginalna ("
BIALE = b" \t\r\n\x0b\x0c"
PROG_KROTKI = 500
SWIEZE_S = 600
PROCESY = 8
NAGLOWEK_MAN = "rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n"

W_ZNACZNIK = re.compile(r"^Treść:[ \t]*$", re.MULTILINE)
W_OPISOWE = re.compile(r"^(Tytuł|Autor|Autorzy|Źródło|Czasopismo|Wydawca|Rok|DOI|Data|Język|Adres)"
                       r":[ \t]*\S", re.MULTILINE)
W_SEKCJA = re.compile(r"^(Teza|Autoteza):[ \t]*", re.MULTILINE)


def czytaj(rel: str) -> str:
    with open(BIB / rel, "rb") as f:
        return f.read().decode("utf-8", "surrogateescape")


def podziel(tekst: str) -> tuple[str, str]:
    """(głowa, treść): treść po wierszu „Treść:”, a bez niego cały plik (głowa pusta)."""
    m = W_ZNACZNIK.search(tekst)
    if not m:
        return "", tekst
    return tekst[:m.start()], tekst[m.end():]


def opis(rel: str, tekst: str) -> dict:
    glowa, tresc = podziel(tekst)
    bez_bialych = tresc.encode("utf-8", "surrogateescape").translate(None, BIALE)
    return {
        "odc": hashlib.blake2b(bez_bialych, digest_size=12).hexdigest(),
        "znaki": len("".join(tresc.split())),
        "tlum": TLUMACZENIE in tekst,
        "opisowe": len({m.group(1) for m in W_OPISOWE.finditer(glowa)}),
        "sek": sekcje(glowa),
        "sha": hashlib.sha1(tekst.encode("utf-8", "surrogateescape")).hexdigest(),
        "mtime": os.stat(BIB / rel).st_mtime,
    }


def sekcje(glowa: str) -> dict[str, str]:
    out: dict[str, str] = {}
    poz = [(m.group(1), m.start(), m.end()) for m in W_SEKCJA.finditer(glowa)]
    for i, (k, _, e) in enumerate(poz):
        kon = poz[i + 1][1] if i + 1 < len(poz) else len(glowa)
        t = glowa[e:kon].strip()
        if t:
            out[k] = (out[k] + "\n\n" + t) if k in out else t
    return out


def _skan(rels: list[str]) -> list[tuple[str, dict | None]]:
    out = []
    for r in rels:
        try:
            out.append((r, opis(r, czytaj(r))))
        except OSError:
            out.append((r, None))
    return out


def lista_plikow() -> list[str]:
    rels = []
    for d, dn, pl in os.walk(BIB / GALAZ):
        rel_d = os.path.relpath(d, BIB)
        if any(rel_d == p or rel_d.startswith(p + "/") for p in POZA):
            dn[:] = []
            continue
        dn[:] = [x for x in dn if x != "__pycache__"]
        rels.extend(os.path.join(rel_d, n) for n in pl if n.endswith(".txt"))
    return sorted(rels)


def skanuj(rels: list[str]) -> dict[str, dict | None]:
    paczki = [rels[i:i + 1000] for i in range(0, len(rels), 1000)]
    w: dict[str, dict | None] = {}
    with ProcessPoolExecutor(PROCESY) as ex:
        for cz in ex.map(_skan, paczki):
            w.update(cz)
    return w


def klucz_wzorca(rel: str, o: dict) -> tuple:
    zbior = 0 if "/pelne-teksty/" in rel else (1 if "/pdf/" in rel else 2)
    return (-o["opisowe"], zbior, len(rel), rel)


def brakujace(wz: dict[str, str], dod: dict[str, str]) -> dict[str, str]:
    out = {}
    for k, v in dod.items():
        mam = {" ".join(x.split()) for x in wz.get(k, "").splitlines() if x.strip()}
        nowe = [w.strip() for w in v.splitlines() if w.strip() and " ".join(w.split()) not in mam]
        if nowe:
            out[k] = "\n".join(nowe)
    return out


def dopisz(tekst: str, dodatki: dict[str, str]) -> str:
    """Dopisuje sekcje Teza/Autoteza nad wierszem „Treść:” (plik bez znacznika: na początku)."""
    m = W_ZNACZNIK.search(tekst)
    glowa, reszta = (tekst[:m.start()], tekst[m.start():]) if m else ("", tekst)
    blok = "".join(f"{k}:\n{v}\n\n" for k, v in dodatki.items())
    if m:
        return glowa.rstrip("\n") + "\n\n" + blok + reszta
    return blok + ZNACZNIK + "\n" + reszta


def planuj(dane: dict[str, dict | None]):
    teraz = time.time()
    licz = Counter()
    grupy = defaultdict(list)
    for r, o in dane.items():
        if o is None:
            licz["blad-odczytu"] += 1
            continue
        if o["tlum"]:
            licz["z-tlumaczeniem-pominiete"] += 1
            continue
        grupy[o["odc"]].append(r)
    grupy = {k: sorted(v, key=lambda r: klucz_wzorca(r, dane[r])) for k, v in grupy.items() if len(v) > 1}
    ruchy, zmiany, krotkie, swieze = [], {}, [], []
    for odc, g in sorted(grupy.items()):
        licz["grup"] += 1
        licz["plikow-w-grupach"] += len(g)
        if dane[g[0]]["znaki"] < PROG_KROTKI:
            krotkie.append((odc, g, dane[g[0]]["znaki"]))
            licz["grup-krotkich"] += 1
            continue
        s = [r for r in g if teraz - dane[r]["mtime"] < SWIEZE_S]
        if s:
            swieze.extend(s)
            licz["grup-ze-swiezym-plikiem"] += 1
            continue
        wz = g[0]
        dod: dict[str, str] = {}
        for r in g[1:]:
            b = brakujace({**dane[wz]["sek"], **dod}, dane[r]["sek"])
            for k, v in b.items():
                dod[k] = (dod[k] + "\n" + v) if k in dod else v
            ruchy.append(("zdjecie-kopii", r, wz, f"ta sama treść co {wz} (odcisk {odc})"))
            licz["zdjecie-kopii/" + "/".join(r.split("/")[1:3])] += 1
        if dod:
            zmiany[wz] = dod
            licz["zmiana-wzorca-teza"] += 1
    return grupy, ruchy, zmiany, krotkie, swieze, licz


def grupa_sprawdz(dane, grupy, ruchy, n=20):
    """Odczyt losowych grup: czy treść po normalizacji białych znaków naprawdę ta sama."""
    wz_z = defaultdict(list)
    for _, r, wz, _ in ruchy:
        wz_z[wz].append(r)
    los = random.Random(156).sample(sorted(wz_z), min(n, len(wz_z)))
    for wz in los:
        t0 = " ".join(podziel(czytaj(wz))[1].split())
        for r in wz_z[wz]:
            t1 = " ".join(podziel(czytaj(r))[1].split())
            print(f"  {'ZGODNE' if t0 == t1 else 'ROZNE '}  zostaje {wz}  <-  schodzi {r}  "
                  f"(znaków {dane[wz]['znaki']}, opisowe {dane[wz]['opisowe']}/{dane[r]['opisowe']})  "
                  f"„{t0[:70]}”")


def uprawnienia(zrodlo: Path, cel: Path) -> None:
    st = os.stat(zrodlo)
    os.chmod(cel, st.st_mode & 0o7777)
    try:
        os.chown(cel, -1, st.st_gid)
    except PermissionError:
        pass


def wykonaj(dane, ruchy, zmiany):
    ZDJETE.mkdir(parents=True, exist_ok=True)
    nowy = not MANIFEST.exists() or MANIFEST.stat().st_size == 0
    wyk = Counter()
    teraz = time.time()
    with open(MANIFEST, "a", encoding="utf-8") as man:
        if nowy:
            man.write(NAGLOWEK_MAN)
        for wz, dod in sorted(zmiany.items()):
            t = czytaj(wz)
            if hashlib.sha1(t.encode("utf-8", "surrogateescape")).hexdigest() != dane[wz]["sha"]:
                wyk["pominiete-wzorzec-zmieniony"] += 1
                continue
            kopia = ZDJETE / "przed-zmiana" / wz
            kopia.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(BIB / wz, kopia)
            fd, tmp = tempfile.mkstemp(dir=ZDJETE, prefix=".n156-", suffix=".txt")
            with os.fdopen(fd, "wb") as f:
                f.write(dopisz(t, dod).encode("utf-8", "surrogateescape"))
            uprawnienia(BIB / wz, Path(tmp))
            os.replace(tmp, BIB / wz)
            man.write(f"zmiana\t{wz}\t{kopia}\t{wz}\tdopisane sekcje {', '.join(dod)} z kopii\n")
            wyk["zmiana"] += 1
        for rodzaj, r, wz, powod in ruchy:
            src = BIB / r
            if not src.exists() or not (BIB / wz).exists():
                wyk["pominiete-brak-pliku"] += 1
                continue
            if teraz - src.stat().st_mtime < SWIEZE_S:
                wyk["pominiete-swiezy"] += 1
                continue
            if hashlib.sha1(src.read_bytes()).hexdigest() != dane[r]["sha"]:
                wyk["pominiete-zmieniony"] += 1
                continue
            dst = ZDJETE / r
            if dst.exists():
                wyk["pominiete-cel-w-zdjetych-istnieje"] += 1
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.rename(src, dst)
            man.write(f"{rodzaj}\t{r}\t{dst}\t{wz}\t{powod}\n")
            wyk[rodzaj] += 1
    return wyk


def porownaj_n141():
    """Wybory wzorca naprawy 141 w zakresie n156, które reguła n156 rozstrzygnęłaby inaczej."""
    if not N141.exists():
        print("brak manifestu n141")
        return
    wiersze = []
    with open(N141, encoding="utf-8") as f:
        for l in f:
            p = l.rstrip("\n").split("\t")
            if len(p) >= 4 and p[1].startswith(GALAZ + "/") and not any(p[1].startswith(x + "/") for x in POZA):
                wiersze.append(p)
    grupy = defaultdict(list)
    for p in wiersze:
        grupy[p[3]].append(p)
    inaczej = Counter()
    for wz, ps in grupy.items():
        zb_wz = "pdf" if "/pdf/" in wz else "pelne-teksty"
        if zb_wz == "pdf" and any("/pelne-teksty/" in p[1] for p in ps):
            inaczej["n141 zostawiła pdf, n156 wybrałaby pelne-teksty"] += 1
    print(f"n141 w zakresie n156: {len(wiersze)} zdjętych, {len(grupy)} grup; {dict(inaczej)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--wykonaj", action="store_true")
    ap.add_argument("--n141", action="store_true")
    a = ap.parse_args()
    if a.n141:
        porownaj_n141()
        return
    rels = lista_plikow()
    dane = skanuj(rels)
    grupy, ruchy, zmiany, krotkie, swieze, licz = planuj(dane)
    print(f"plików w zakresie: {len(rels)}")
    print(f"ze znacznikiem „Treść:”: {sum(1 for r in rels if dane[r] and podziel(czytaj(r))[0] != '')}")
    for k, v in sorted(licz.items()):
        print(f"  {k}: {v}")
    print(f"do zdjęcia: {len(ruchy)}, wzorców do uzupełnienia tezą: {len(zmiany)}")
    if krotkie:
        print(f"grupy krótkie (<{PROG_KROTKI} znaków) — nie zdejmowane:")
        for odc, g, z in krotkie:
            print(f"  {odc}  znaków {z}: {', '.join(g)}")
    if swieze:
        print("pliki zmienione w ostatnich 10 min — grupy pominięte:")
        for r in swieze:
            print(f"  {r}")
    if ruchy:
        print("próbka 20 losowych grup:")
        grupa_sprawdz(dane, grupy, ruchy)
    if not a.wykonaj:
        print("próba na sucho — nic nie zmieniono")
        return
    ZDJETE.mkdir(parents=True, exist_ok=True)
    if not MANIFEST.exists():
        MANIFEST.write_text(NAGLOWEK_MAN, encoding="utf-8")
    wyk = wykonaj(dane, ruchy, zmiany)
    print("wykonano:", dict(wyk) or "nic (brak ruchów)")


if __name__ == "__main__":
    sys.exit(main())

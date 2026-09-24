"""Naprawa 145: cięcie starych Dz.U. i M.P. (roczniki do 2009) — plik ma nieść wyłącznie swoją pozycję.

Stare dzienniki pocięto po stronach, nie po aktach, więc w treści pliku bywa koniec
poprzedniej pozycji albo początek następnej (wiersz z numerem pozycji, pod nim rodzaj aktu).
Skrypt zostawia z treści ciągły fragment: od wiersza z własnym numerem pozycji, po którym
idzie nagłówek rodzaju aktu, do wiersza z numerem następnej pozycji z nagłówkiem rodzaju.
Metryczki nie zmienia, niczego nie dopisuje ani nie poprawia.

Plik zostaje bez zmian (i trafia do wykazu pominiętych), gdy:
- własnego początku nie da się wskazać jednoznacznie (brak albo więcej niż jedno wystąpienie),
- po cięciu w treści nadal widać początek sąsiedniej pozycji,
- wycięty tekst nie występuje w plikach pozycji sąsiednich (±10) tego rocznika
  („tekst-sasiada-tylko-tutaj”) — wtedy nie wolno go usunąć,
- plik jest kandydatem albo pozycją manifestu równoległej orkiestry albo zmieniono go po
  znaczniku 20260924-START („kolizja z pierwszą orkiestrą”).

Zmiana: oryginał kopiowany do katalogu zdjętych, nowa postać przez plik tymczasowy
w katalogu zdjętych (ten sam dysk) i os.replace. Każdy ruch — wiersz w MANIFEST.tsv.

Pętla poprawkowa 2 (--petla-2): tylko pliki wskazane przez weryfikatora w WER-P1-bez-powodu.tsv
(po cięciu nadal widać sąsiada, bo nagłówek rodzaju rozciągnięty wcięciem szpaltowym przekraczał
80 znaków; oraz 4 pliki z 2010 r.). Tnie bieżącą postać pliku; kopia bieżącej postaci idzie do
<katalog>/petla-2/akty/..., wiersz manifestu z oznaczeniem „petla-2”. Grupy z WER-P2-grupy.tsv
(M.P. po 2009 r.: akt pierwotny niesie tekst jednolity z późniejszego obwieszczenia) cięciem
się nie naprawiają — trafiają do POMINIETE.tsv z powodem.

Pętla poprawkowa 3 (--petla-3): tylko pliki z WER3-P1-powod-watpliwy.tsv (141) — w POMINIETE.tsv
z powodem brak-jednoznacznego-poczatku / wiele-poczatkow / bez-zmian, choć wzorzec detektora
(sasiedzi.py: numer w osobnym wierszu, pod nim — także po pustych wierszach — rodzaj aktu) znajduje
w treści dokładnie jeden własny początek. Początek brany z wzorca detektora, koniec jak w tnij2().
Te same warunki bezpieczeństwa: fragment ciągły, pokrycie wyciętego tekstu plikami pozycji ±10
co najmniej 0,8, po cięciu brak początku sąsiada. Kopia bieżącej postaci do <katalog>/petla-3/akty/...,
wiersz manifestu „petla-3”; wpisy tych plików w POMINIETE.tsv zastąpione nowym wynikiem
(poprzednia postać wykazu: POMINIETE-przed-petla-3.tsv).

Pętla poprawkowa 4 (--petla-4): tylko pliki z WER4-P1-tekst-sasiada-watpliwy.tsv (3 417) — odrzucone w pętli 1
z powodem „tekst-sasiada-tylko-tutaj”, bo pokrycie wycinanego tekstu liczono względem PLANOWANYCH treści sąsiadów
(tekst wspólny dwóm zanieczyszczonym plikom blokował oba). Tu: cięcie prefiksu/sufiksu, gdy ≥0,8 jego odcinków
(wiersze dzielone na szpalty, białe znaki znormalizowane) jest w plikach ±10 NA DYSKU; potem plan całego rocznika do
punktu stałego tak, by każdy wycięty odcinek został w ZACHOWANEJ treści któregoś pliku ±10 (porównanie odporne na
układ wiersza: ciąg słów, przeniesienia, zlepione litery, drobne różnice OCR). Tekst bez miejsca (winieta, spis
treści, nagłówek strony) zostaje w pliku o najniższym numerze, który ma go przed własnym początkiem — bez cudzego
początku i bez ogona wcześniejszej pozycji; gdy takiego pliku nie ma, plik zostaje bez zmian. Straże: od 2000 r.
warstwa tekstowa PDF bywa ułożona „treść przed nagłówkiem” — plik z nagłówkiem bez treści, z treścią nie pod
własnym nagłówkiem albo z nie-nagłówkową treścią przed nagłówkiem zostaje; wszędzie: sam nagłówek, drugi akt
w obszarze (podpis, a po nim „Na podstawie”), treść zgodna z tytułem pozycji sąsiedniej (±3, tytuły z metryczek).
Kopia bieżącej postaci do <katalog>/petla-4/akty/..., wiersz manifestu „petla-4”; wpisy tych plików w POMINIETE.tsv
zastąpione wynikiem (poprzednia postać: POMINIETE-przed-petla-4.tsv).

Użycie: python-lex n145_ciecie_dzu_mp.py [--wykonaj] [--petla-2 | --petla-3 | --petla-4]   (bez --wykonaj: próba na sucho)
"""
import collections
import json
import os
import re
import shutil
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor

BIB = "/danaco/projekty/danaco-lex/zrodla_biblioteka"
AKTY = BIB + "/akty"
ZDJ = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete"
KAT = ZDJ + "/20260924-ciecie-dzu-mp"
START = ZDJ + "/20260924-START"
SCR = "/danaco/uzytkownik/admin/tmp/claude-1001/-danaco-projekty-danaco-lex/f8192cfa-4e1a-4313-af1e-ade477e36023/scratchpad"
SASIEDZI = SCR + "/kontrole/sasiedzi.tsv"
TOZ = SCR + "/kontrole/robocze/danaco-lex-biegi/tozsamosc"
KODY_WAD = {"metryczka-bez-oznaczenia", "dolar-zamiast-paragrafu", "metryczka-zepsute-polskie-litery"}
OBCE_MANIFESTY = [ZDJ + "/20260924-powtorzenia/MANIFEST.tsv", ZDJ + "/20260924-wady-aktow/MANIFEST.tsv"]

RODZAJE = ("ROZPORZ", "USTAWA", "OBWIESZ", "ZARZ", "UCHWA", "DEKRET", "POSTANOW", "UMOWA",
           "KONWENC", "OSWIAD", "PROTOK", "KOMUNIK", "ORZECZ", "WYROK", "OGLOSZ", "SPROSTOW",
           "ANEKS", "POROZUM", "USTAW", "RozPORZ", "OSW", "ZARZADZ", "DECYZ", "REGULAMIN",
           "STATUT", "UMOW", "KODEKS", "OBWIE", "ROZPO", "UCHW", "POSTAN")
NUM = re.compile(r"^\s*(?:Poz\.\s*)?(\d{1,5})\s*\.?\s*$")


def bez_ogonkow(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def naglowek_rodzaju(w):
    """Wiersz wygląda jak nagłówek rodzaju aktu: wersaliki, zaczyna się od rodzaju."""
    # wcięcie szpaltowe rozciąga nagłówek spacjami — zwijamy je przed pomiarem długości
    t = bez_ogonkow(re.sub(r"\s+", " ", w.strip())).replace("Ł", "L").replace("ł", "l")
    litery = [c for c in t if c.isalpha()]
    if len(litery) < 5 or len(t) > 200:  # nagłówki wieloresortowe bywają długie
        return False
    if sum(c.isupper() for c in litery) / len(litery) < 0.8:
        return False
    t2 = re.sub(r"[^A-Z]", "", t.upper().replace("0", "O").replace("2", "Z"))
    return any(t2.startswith(r.upper().replace(" ", "")[:5]) for r in RODZAJE)


def poczatki(wiersze):
    """(indeks wiersza z numerem, numer) dla każdego początku pozycji: numer, pod nim (≤3 niepuste niżej) nagłówek."""
    out = []
    for i, w in enumerate(wiersze):
        m = NUM.match(w)
        if not m:
            continue
        j, k = i + 1, 0
        while j < len(wiersze) and k < 2:
            if wiersze[j].strip():
                if naglowek_rodzaju(wiersze[j]):
                    out.append((i, int(m.group(1))))
                    break
                k += 1
                if k >= 1:
                    break
            j += 1
    return out


def podziel(txt):
    i = txt.find("\nTreść:")
    if i < 0:
        return None
    j = txt.find("\n", i + 1)
    return txt[: j + 1], txt[j + 1:]


def tnij(tresc, poz):
    """Zwraca (nowa_tresc, prefiks, sufiks) albo (None, powod)."""
    wiersze = tresc.split("\n")
    pp = poczatki(wiersze)
    wlasne = [i for i, n in pp if n == poz]
    if len(wlasne) != 1:
        return None, "brak-jednoznacznego-poczatku" if not wlasne else "wiele-poczatkow"
    s = wlasne[0]
    e = len(wiersze)
    for i, n in pp:
        if i > s and n != poz and 0 < n - poz <= 10:
            e = i
            break
        if i > s and n != poz and 0 < abs(n - poz) <= 10:
            e = i
            break
    nowe = "\n".join(wiersze[s:e])
    pre = "\n".join(wiersze[:s])
    suf = "\n".join(wiersze[e:])
    # ciągłość: fragment dosłownie z oryginału
    if nowe not in tresc:
        return None, "blad-ciaglosci"
    reszta = [n for i, n in poczatki(nowe.split("\n")) if n != poz and abs(n - poz) <= 3]
    if reszta:
        return None, "po-cieciu-nadal-sasiad"
    return (nowe.rstrip() + "\n", pre, suf), None


def gonty(t):
    sl = re.findall(r"[a-z]{3,}", bez_ogonkow(t.lower()))
    return {" ".join(sl[i:i + 4]) for i in range(len(sl) - 3)}


def pokrycie(fragment, sasiedzi_gonty):
    g = gonty(fragment)
    if len(g) < 8:
        return 1.0
    return len(g & sasiedzi_gonty) / len(g)


def rok_katalog(sciezka_wzgl):
    m = re.match(r"^(dziennik-ustaw|monitor-polski)/(\d{4})/(DzU|MP)_(\d{4})_(\d+)\.txt$", sciezka_wzgl)
    return m


def obsluz_katalog(arg):
    """Liczy decyzje dla kandydatów jednego rocznika (spójnie, na oryginałach)."""
    katalog, kandydaci = arg
    pelny = os.path.join(AKTY, katalog)
    pliki = {}
    for e in os.scandir(pelny):
        m = re.match(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$", e.name)
        if m:
            pliki[int(m.group(3))] = e.path
    decyzje = []
    nowe_tresci = {}
    for wzgl in kandydaci:
        m = rok_katalog(wzgl)
        poz = int(m.group(5))
        p = os.path.join(AKTY, wzgl)
        try:
            txt = open(p, encoding="utf-8").read()
        except FileNotFoundError:
            decyzje.append((wzgl, "znikl", None, ""))
            continue
        d = podziel(txt)
        if not d:
            decyzje.append((wzgl, "brak-tresci", None, ""))
            continue
        metr, tresc = d
        wynik, powod = tnij(tresc, poz)
        if powod:
            decyzje.append((wzgl, powod, None, ""))
            continue
        nowa, pre, suf = wynik
        if nowa.strip() == tresc.strip():
            decyzje.append((wzgl, "bez-zmian", None, ""))
            continue
        nowe_tresci[poz] = (metr, nowa, pre, suf, txt)
    # sprawdzenie, że wycięty tekst jest w plikach sąsiadów (w ich postaci po cięciu)
    cache = {}

    def tresc_poz(n):
        if n in cache:
            return cache[n]
        if n in nowe_tresci:
            cache[n] = nowe_tresci[n][1]
        elif n in pliki:
            try:
                cache[n] = podziel(open(pliki[n], encoding="utf-8").read())[1]
            except Exception:
                cache[n] = ""
        else:
            cache[n] = ""
        return cache[n]

    for poz, (metr, nowa, pre, suf, txt) in sorted(nowe_tresci.items()):
        wzgl = f"{katalog}/{os.path.basename(pliki.get(poz, ''))}"
        sg = set()
        for n in range(poz - 10, poz + 11):
            if n != poz:
                sg |= gonty(tresc_poz(n))
        kp, ks = pokrycie(pre, sg), pokrycie(suf, sg)
        if kp < 0.8 or ks < 0.8:
            decyzje.append((wzgl, "tekst-sasiada-tylko-tutaj", None, f"pokrycie_prefiksu={kp:.2f} sufiksu={ks:.2f}"))
            continue
        decyzje.append((wzgl, "tnij", metr + nowa, f"usunieto_znakow={len(txt) - len(metr + nowa)} pokrycie={kp:.2f}/{ks:.2f}"))
    return decyzje


def wczytaj_kolizje():
    kol = set()
    try:
        for w in open(TOZ + "/WADY.tsv", encoding="utf-8"):
            c = w.rstrip("\n").split("\t")
            if len(c) >= 2 and c[1] in KODY_WAD:
                kol.add(c[0].removeprefix("akty/"))
    except FileNotFoundError:
        pass
    for mf in OBCE_MANIFESTY:
        try:
            for w in open(mf, encoding="utf-8"):
                for pole in w.rstrip("\n").split("\t"):
                    if "/akty/" in pole or pole.startswith("akty/"):
                        kol.add(pole.split("akty/", 1)[1])
        except FileNotFoundError:
            pass
    return kol


def zmienione_po_starcie():
    import subprocess
    out = subprocess.run(["find", AKTY + "/dziennik-ustaw", AKTY + "/monitor-polski", "-newer", START, "-type", "f"],
                         capture_output=True, text=True).stdout.split("\n")
    return {p[len(AKTY) + 1:] for p in out if p}


def main():
    wykonaj = "--wykonaj" in sys.argv
    kand = set()
    for w in open(SASIEDZI, encoding="utf-8"):
        c = w.split("\t")
        m = rok_katalog(c[0])
        if m and int(m.group(2)) <= 2009:
            kand.add(c[0])
    grupy = collections.defaultdict(list)
    for w in open(TOZ + "/ODCISKI.tsv", encoding="utf-8"):
        h, p = w.rstrip("\n").split("\t")[:2]
        if p.startswith("akty/"):
            p = p[5:]
            m = rok_katalog(p)
            if m and int(m.group(2)) <= 2009:
                grupy[h].append(p)
    z_odciskow = {p for g in grupy.values() if len(g) > 1 for p in g}
    kand |= z_odciskow
    kolizje = wczytaj_kolizje() | zmienione_po_starcie()
    pominiete = collections.defaultdict(list)
    do_pracy = collections.defaultdict(list)
    for p in sorted(kand):
        if p in kolizje:
            pominiete["kolizja z pierwszą orkiestrą"].append(p)
        else:
            do_pracy[os.path.dirname(p)].append(p)
    decyzje = []
    with ProcessPoolExecutor(10) as ex:
        for d in ex.map(obsluz_katalog, sorted(do_pracy.items())):
            decyzje += d
    liczby = collections.Counter(d[1] for d in decyzje)
    os.makedirs(KAT, exist_ok=True)
    wynik = {"tryb": "wykonanie" if wykonaj else "na-sucho", "kandydatow": len(kand),
             "z_odciskow": len(z_odciskow), "kolizje": len(pominiete["kolizja z pierwszą orkiestrą"]),
             "decyzje": dict(liczby)}
    wykaz_pom = KAT + ("/POMINIETE.tsv" if wykonaj else "/POMINIETE-na-sucho.tsv")
    with open(wykaz_pom, "w", encoding="utf-8") as f:
        for powod, lst in pominiete.items():
            for p in lst:
                f.write(f"{powod}\takty/{p}\n")
        for p, powod, _, info in decyzje:
            if powod != "tnij":
                f.write(f"{powod}\takty/{p}\t{info}\n")
    if wykonaj:
        kol2 = wczytaj_kolizje() | zmienione_po_starcie()
        mf = open(KAT + "/MANIFEST.tsv", "a", encoding="utf-8")
        zrobione = 0
        for p, powod, nowa, info in decyzje:
            src = os.path.join(AKTY, p)
            if powod == "tekst-sasiada-tylko-tutaj":
                mf.write(f"tekst-sasiada-tylko-tutaj\takty/{p}\t-\tplik bez zmian; {info}\n")
                continue
            if powod != "tnij":
                continue
            if p in kol2:
                mf.write(f"pominiety-kolizja\takty/{p}\t-\tkolizja z pierwszą orkiestrą (w trakcie)\n")
                continue
            if not os.path.exists(src):
                continue
            cel = os.path.join(KAT, "akty", p)
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            shutil.copy2(src, cel)
            tmp = cel + ".nowy.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(nowa)
            os.replace(tmp, src)
            mf.write(f"zmiana\takty/{p}\t{cel}\tciecie do wlasnej pozycji; {info}\n")
            zrobione += 1
        mf.close()
        wynik["zmienionych"] = zrobione
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    print("wykaz pominietych:", wykaz_pom)


W_DETEKTOR = re.compile(r"(?m)^\s*(?:Poz\.\s*)?(\d{1,5})\s*\.?\s*\n\s*(?:ROZPORZ[AĄ]DZENIE|USTAWA|OBWIESZCZENIE|"
                        r"ZARZ[AĄ]DZENIE|UCHWA[LŁ]A|DEKRET|POSTANOWIENIE|UMOWA|KONWENCJA|O[SŚ]WIADCZENIE|"
                        r"PROTOK[OÓ][LŁ]|KOMUNIKAT|ORZECZENIE|WYROK|OG[LŁ]OSZENIE|SPROSTOWANIE|ANEKS|POROZUMIENIE)")


def tnij2(tresc, poz):
    """Jak tnij(), ale koniec wyznacza też wzorzec detektora (sasiedzi.py): numer sąsiada, pod nim
    rodzaj aktu mimo kropki-śmiecia między wierszami, rozstrzelonych liter czy tekstu drugiej szpalty."""
    wiersze = tresc.split("\n")
    wlasne = [i for i, n in poczatki(wiersze) if n == poz]
    if len(wlasne) != 1:
        return None, "brak-jednoznacznego-poczatku" if not wlasne else "wiele-poczatkow"
    s = wlasne[0]
    konce = [i for i, n in poczatki(wiersze) if i > s and n != poz and 0 < abs(n - poz) <= 10]
    for mm in W_DETEKTOR.finditer(tresc):
        n = int(mm.group(1))
        i = tresc.count("\n", 0, mm.start(1))
        if i > s and n != poz and 0 < abs(n - poz) <= 10:
            konce.append(i)
    e = min(konce) if konce else len(wiersze)
    nowe = "\n".join(wiersze[s:e])
    if nowe not in tresc:
        return None, "blad-ciaglosci"
    return (nowe.rstrip() + "\n", "\n".join(wiersze[:s]), "\n".join(wiersze[e:])), None


def petla2():
    """Pętla poprawkowa 2: wyłącznie wskazania weryfikatora (WER-P1, WER-P2)."""
    wykonaj = "--wykonaj" in sys.argv
    mf_czas = os.path.getmtime(KAT + "/MANIFEST.tsv")
    nasze = {w.split("\t")[1].removeprefix("akty/") for w in open(KAT + "/MANIFEST.tsv", encoding="utf-8")
             if w.startswith("zmiana\t")}
    kand = [w.split("\t")[0] for w in open(KAT + "/WER-P1-bez-powodu.tsv", encoding="utf-8") if w.strip()]
    obce = wczytaj_kolizje()
    po_starcie = zmienione_po_starcie()
    liczby = collections.Counter()
    pominiete, zmiany, sasiad_tylko = [], [], []
    for p in kand:
        src = os.path.join(AKTY, p)
        if not os.path.exists(src):
            liczby["znikl"] += 1
            continue
        # plik po starcie jest „nasz”, gdy zmieniła go pętla 1 i nikt nie ruszał go po zapisie manifestu
        if p in obce or (p in po_starcie and not (p in nasze and os.path.getmtime(src) <= mf_czas)):
            pominiete.append(("kolizja z pierwszą orkiestrą", p, "petla-2"))
            continue
        m = rok_katalog(p)
        poz = int(m.group(5))
        txt = open(src, encoding="utf-8").read()
        metr, tresc = podziel(txt)
        wynik, powod = tnij2(tresc, poz)
        if powod:
            pominiete.append((powod, p, "petla-2"))
            continue
        nowa, pre, suf = wynik
        sg = set()
        for n in range(poz - 10, poz + 11):
            fp = os.path.join(AKTY, os.path.dirname(p), f"{m.group(3)}_{m.group(4)}_{n}.txt")
            if n != poz and os.path.exists(fp):
                d = podziel(open(fp, encoding="utf-8").read())
                sg |= gonty(d[1] if d else "")
        kp, ks = pokrycie(pre, sg), pokrycie(suf, sg)
        if kp < 0.8 or ks < 0.8:
            sasiad_tylko.append((p, f"petla-2; plik bez zmian; pokrycie_prefiksu={kp:.2f} sufiksu={ks:.2f}"))
            pominiete.append(("tekst-sasiada-tylko-tutaj", p, f"petla-2; pokrycie {kp:.2f}/{ks:.2f}"))
            continue
        reszta = {int(x) for x in W_DETEKTOR.findall("\n" + nowa)} - {poz}
        if {x for x in reszta if 0 < abs(x - poz) <= 3}:
            pominiete.append(("po-cieciu-nadal-sasiad", p, "petla-2"))
            continue
        zmiany.append((p, metr + nowa, f"petla-2; ciecie do wlasnej pozycji; usunieto_znakow={len(txt) - len(metr + nowa)} pokrycie={kp:.2f}/{ks:.2f}"))
    grupy = [w.strip() for w in open(KAT + "/WER-P2-grupy.tsv", encoding="utf-8") if w.strip()]
    for g in grupy:
        a, b = [x.strip() for x in g.split("|")]
        for x, y in ((a, b), (b, a)):
            pominiete.append(("identyczna-tresc-poza-zakresem", x.removeprefix("akty/"),
                              f"petla-2; rocznik po 2009; ta sama treść co {y} — akt pierwotny niesie tekst jednolity "
                              f"z późniejszego obwieszczenia, cięcie tego nie naprawi (trzeba pobrać właściwą treść)"))
    liczby.update({"do-ciecia": len(zmiany), "pominiete": len(pominiete), "kandydatow": len(kand),
                   "grup-p2": len(grupy)})
    liczby.update(collections.Counter(x[0] for x in pominiete))
    if wykonaj:
        kol2 = wczytaj_kolizje()
        mf = open(KAT + "/MANIFEST.tsv", "a", encoding="utf-8")
        for p, info in sasiad_tylko:
            mf.write(f"tekst-sasiada-tylko-tutaj\takty/{p}\t-\t{info}\n")
        zrobione = 0
        for p, nowa, info in zmiany:
            src = os.path.join(AKTY, p)
            if p in kol2 or not os.path.exists(src):
                pominiete.append(("kolizja z pierwszą orkiestrą", p, "petla-2; w trakcie"))
                continue
            cel = os.path.join(KAT, "petla-2", "akty", p)
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            shutil.copy2(src, cel)
            tmp = cel + ".nowy.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(nowa)
            os.replace(tmp, src)
            mf.write(f"zmiana\takty/{p}\t{cel}\t{info}\n")
            zrobione += 1
        mf.close()
        with open(KAT + "/POMINIETE.tsv", "a", encoding="utf-8") as f:
            for powod, p, info in pominiete:
                f.write(f"{powod}\takty/{p}\t{info}\n")
        liczby["zmienionych"] = zrobione
    else:
        with open(KAT + "/POMINIETE-petla-2-na-sucho.tsv", "w", encoding="utf-8") as f:
            for powod, p, info in pominiete:
                f.write(f"{powod}\takty/{p}\t{info}\n")
    print(json.dumps({"tryb": "wykonanie" if wykonaj else "na-sucho", **liczby}, ensure_ascii=False, indent=1))
    for x in pominiete:
        print("\t".join(x))


def tnij3(tresc, poz):
    """Początek: jedyne wystąpienie własnego numeru we wzorcu detektora; koniec jak w tnij2()."""
    wiersze = tresc.split("\n")
    wlasne = [tresc.count("\n", 0, mm.start(1)) for mm in W_DETEKTOR.finditer(tresc) if int(mm.group(1)) == poz]
    if len(wlasne) != 1:
        return None, "brak-jednoznacznego-poczatku" if not wlasne else "wiele-poczatkow"
    s = wlasne[0]
    konce = [i for i, n in poczatki(wiersze) if i > s and n != poz and 0 < abs(n - poz) <= 10]
    for mm in W_DETEKTOR.finditer(tresc):
        n = int(mm.group(1))
        i = tresc.count("\n", 0, mm.start(1))
        if i > s and n != poz and 0 < abs(n - poz) <= 10:
            konce.append(i)
    e = min(konce) if konce else len(wiersze)
    nowe = "\n".join(wiersze[s:e])
    if not nowe.strip() or nowe not in tresc:
        return None, "blad-ciaglosci"
    return (nowe.rstrip() + "\n", "\n".join(wiersze[:s]), "\n".join(wiersze[e:])), None


def petla3():
    """Pętla poprawkowa 3: wyłącznie WER3-P1-powod-watpliwy.tsv."""
    wykonaj = "--wykonaj" in sys.argv
    kand = [w.split("\t")[1].removeprefix("akty/") for w in open(KAT + "/WER3-P1-powod-watpliwy.tsv", encoding="utf-8") if w.strip()]
    stare = {w.split("\t")[1].removeprefix("akty/"): w.split("\t")[0] for w in open(KAT + "/WER3-P1-powod-watpliwy.tsv", encoding="utf-8") if w.strip()}
    obce = wczytaj_kolizje()
    po_starcie = zmienione_po_starcie()
    nasze = {w.split("\t")[1].removeprefix("akty/") for w in open(KAT + "/MANIFEST.tsv", encoding="utf-8") if w.startswith("zmiana\t")}
    liczby = collections.Counter()
    pominiete, zmiany, sasiad_tylko = [], [], []
    for p in kand:
        src = os.path.join(AKTY, p)
        if not os.path.exists(src):
            liczby["znikl"] += 1
            continue
        if p in obce or p in nasze or p in po_starcie:
            pominiete.append(("kolizja z pierwszą orkiestrą", p, "petla-3"))
            continue
        m = rok_katalog(p)
        poz = int(m.group(5))
        txt = open(src, encoding="utf-8").read()
        metr, tresc = podziel(txt)
        wynik, powod = tnij3(tresc, poz)
        if powod:
            pominiete.append((powod, p, "petla-3; wzorzec detektora"))
            continue
        nowa, pre, suf = wynik
        sg = set()
        for n in range(poz - 10, poz + 11):
            fp = os.path.join(AKTY, os.path.dirname(p), f"{m.group(3)}_{m.group(4)}_{n}.txt")
            if n != poz and os.path.exists(fp):
                d = podziel(open(fp, encoding="utf-8").read())
                sg |= gonty(d[1] if d else "")
        kp, ks = pokrycie(pre, sg), pokrycie(suf, sg)
        if kp < 0.8 or ks < 0.8:
            sasiad_tylko.append((p, f"petla-3; plik bez zmian; pokrycie_prefiksu={kp:.2f} sufiksu={ks:.2f}"))
            pominiete.append(("tekst-sasiada-tylko-tutaj", p, f"petla-3; pokrycie {kp:.2f}/{ks:.2f}"))
            continue
        reszta = {int(x) for x in W_DETEKTOR.findall("\n" + nowa)} - {poz}
        reszta |= {n for i, n in poczatki(nowa.split("\n")) if n != poz}
        if {x for x in reszta if 0 < abs(x - poz) <= 3}:
            pominiete.append(("po-cieciu-nadal-sasiad", p, f"petla-3; {sorted(reszta)}"))
            continue
        zmiany.append((p, metr + nowa, f"petla-3; ciecie do wlasnej pozycji (poprzednio: {stare[p]}); "
                                       f"usunieto_znakow={len(txt) - len(metr + nowa)} pokrycie={kp:.2f}/{ks:.2f}"))
    liczby.update({"kandydatow": len(kand), "do-ciecia": len(zmiany), "pominiete": len(pominiete)})
    liczby.update(collections.Counter(x[0] for x in pominiete))
    if wykonaj:
        kol2 = wczytaj_kolizje()
        mf = open(KAT + "/MANIFEST.tsv", "a", encoding="utf-8")
        for p, info in sasiad_tylko:
            mf.write(f"tekst-sasiada-tylko-tutaj\takty/{p}\t-\t{info}\n")
        zrobione = set()
        for p, nowa, info in zmiany:
            src = os.path.join(AKTY, p)
            if p in kol2 or not os.path.exists(src):
                pominiete.append(("kolizja z pierwszą orkiestrą", p, "petla-3; w trakcie"))
                continue
            cel = os.path.join(KAT, "petla-3", "akty", p)
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            shutil.copy2(src, cel)
            tmp = cel + ".nowy.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(nowa)
            os.replace(tmp, src)
            mf.write(f"zmiana\takty/{p}\t{cel}\t{info}\n")
            zrobione.add(p)
        mf.close()
        # wykaz pominiętych: wpisy tych 141 plików zastąpione wynikiem pętli 3
        stary = KAT + "/POMINIETE.tsv"
        if not os.path.exists(KAT + "/POMINIETE-przed-petla-3.tsv"):
            shutil.copy2(stary, KAT + "/POMINIETE-przed-petla-3.tsv")
        kset = set(kand)
        wiersze = [w for w in open(stary, encoding="utf-8")
                   if not (len(w.split("\t")) > 1 and w.split("\t")[1].removeprefix("akty/") in kset
                           and w.split("\t")[0] in ("brak-jednoznacznego-poczatku", "wiele-poczatkow", "bez-zmian"))]
        wiersze += [f"{powod}\takty/{p}\t{info}\n" for powod, p, info in pominiete]
        tmp = KAT + "/POMINIETE.tsv.nowy.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.writelines(wiersze)
        os.replace(tmp, stary)
        liczby["zmienionych"] = len(zrobione)
    else:
        with open(KAT + "/POMINIETE-petla-3-na-sucho.tsv", "w", encoding="utf-8") as f:
            for powod, p, info in pominiete:
                f.write(f"{powod}\takty/{p}\t{info}\n")
    print(json.dumps({"tryb": "wykonanie" if wykonaj else "na-sucho", **liczby}, ensure_ascii=False, indent=1))
    for x in pominiete:
        print("\t".join(x))
    for x in zmiany[:5]:
        print("TNIJ", x[0], x[2])


# ─────────────────────────── pętla poprawkowa 4 ───────────────────────────
# Zakres: WER4-P1-tekst-sasiada-watpliwy.tsv (3 417 plików odrzuconych w pętli 1 jako
# „tekst-sasiada-tylko-tutaj”, bo pokrycie liczono względem PLANOWANYCH treści sąsiadów).
# Tu pokrycie liczy się względem treści NA DYSKU, a to, czy nic nie znika z biblioteki,
# względem treści sąsiadów PO pętli 4 (plan całego rocznika naraz, do punktu stałego).

OKNO4 = 10
PROG_OBCEJ4 = 0.5
SZPALTA = re.compile(r"\s{3,}")
OGOLNE = set("""rzeczypospolitej polskiej ministra ministrow prezesa prezydenta sprawie zmieniajace rozporzadzenie
rozporzadzenia zarzadzenie obwieszczenie postanowienie uchwala ustawa ustawy ogloszenia jednolitego tekstu
niektorych ktorych sprawach urzedu panstwa krajowej generalnego glownego polskiego narodowego""".split())
PODPIS = re.compile(r"^\s*(Prezydent|Prezes|Minister|Przewodnicz|Marsza[lł]ek|Wiceprezes|Sekretarz|Szef|G[lł]ówny|"
                    r"Rzecznik|Kierownik|Dyrektor|Pierwszy Prezes|w z\.|\(-\)|[A-ZŁŚŻĆ]\.\s*[A-ZŁŚŻĆ][\w-]+\s*$|———)")
OTWARCIE = re.compile(r"^\s*(Na podstawie|Art\.\s*1\.|§\s*1\.|Podaje si|W zwi[aą]zku z|Dzia[lł]aj[aą]c na podstawie|"
                      r"Stosownie do|Og[lł]asza si|Obwieszcza si|Trybuna[lł] Konstytucyjny|Sejm Rzeczypospolitej|"
                      r"Senat Rzeczypospolitej|Rada Ministr[oó]w|Zarz[aą]dza si|Uznaje si|Nadaje si|Mianuj|Odwo[lł]uj|"
                      r"Postanawia si|Po rozpatrzeniu|Stwierdza si|Prostuje si|W celu|1\.\s)")
NAGL_STRONY = re.compile(r"(Dziennik Ustaw|Monitor Polski|DZIENNIK|MONITOR|Poz\.|— \d+ —|- \d+ -|Warszawa, dnia|Nr \d+|"
                         r"TRE[SŚ][CĆ]|\.\s?\.\s?\.\s?\.|^\s*\d{1,5}\s*[—–-]\s)")


def norm(w):
    return " ".join(w.split())


def odcinki(w):
    """Wiersz podzielony na szpalty (≥3 spacje), białe znaki znormalizowane."""
    return [norm(x) for x in SZPALTA.split(w.strip()) if norm(x)]


def slowa(t):
    """Słowa bez ogonków (à/ą z zepsutych czcionek PDF to ta sama litera)."""
    return re.findall(r"\w+", bez_ogonkow(t.lower()).replace("ł", "l"))


def _ciag(sl):
    return " " + " ".join(sl) + " "


class Tekst:
    """Tekst pliku (albo jego zachowanej części): czy jest w nim odcinek — niezależnie od układu wierszy."""

    def __init__(self, wiersze):
        self.t = " ".join(norm(x) for x in wiersze if norm(x))
        s = slowa(self.t)
        self.ciag = _ciag(s)
        self.sl = set(s)
        self.tri = {tuple(s[i:i + 3]) for i in range(len(s) - 2)}
        self.zbite = "".join(s)

    def ma_slowa(self, s):
        if not s:
            return True
        if _ciag(s) in self.ciag:
            return True
        if len(s) >= 3 and _ciag(s[1:-1]) in self.ciag:  # krańcowe słowa ucięte przeniesieniem
            return True
        if len(s) >= 2 and (_ciag(s[:-1]) in self.ciag or _ciag(s[1:]) in self.ciag):
            return True
        if len(s) >= 3:  # drobne różnice OCR (np. „zm.1))” wobec „zm. )”)
            tr = [tuple(s[i:i + 3]) for i in range(len(s) - 2)]
            if sum(x in self.tri for x in tr) / len(tr) >= 0.8:
                return True
        return False

    def ma(self, odc):
        if odc in self.t:
            return True
        s = slowa(odc)
        z = "".join(s)
        if len(z) >= 6 and z in self.zbite:  # zlepione albo rozstrzelone litery
            return True
        if len(s) <= 2:
            return all(x in self.sl for x in s)
        return self.ma_slowa(s)


def obecny(odc, teksty):
    """Odcinek jest w którymś tekście; odcinek zlany z dwóch szpalt wolno rozdzielić, obie części w jednym pliku."""
    if any(t.ma(odc) for t in teksty):
        return True
    s = slowa(odc)
    if len(s) < 8:
        return False
    for i in range(4, len(s) - 3):
        if any(t.ma_slowa(s[:i]) and t.ma_slowa(s[i:]) for t in teksty):
            return True
    return False


def starty(tresc):
    """(wiersz, numer) każdego początku pozycji: poczatki() z n145 i wzorzec detektora."""
    s = set(poczatki(tresc.split("\n")))
    for mm in W_DETEKTOR.finditer(tresc):
        s.add((tresc.count("\n", 0, mm.start(1)), int(mm.group(1))))
    return sorted(s)


def niepuste(w, i0, i1):
    return [i for i in range(i0, i1) if w[i].strip()]


def slow_pod_naglowkiem(w, s, e):
    ii = [i for i in niepuste(w, s, e)[4:] if not PODPIS.match(w[i]) and len(w[i].split()) > 2]
    return len(re.findall(r"\w+", " ".join(w[i] for i in ii)))


def gole_naglowki(w, st):
    """Nagłówek pozycji bez treści pod sobą (następny nagłówek w ≤5 niepustych wierszach albo koniec pliku)."""
    idx = sorted({i for i, k in st})
    return any(len(niepuste(w, a, b)) <= 5 for a, b in zip(idx, idx[1:] + [len(w)]))


def drugi_akt(w, s, b):
    """W obszarze pozycji podpis, a po nim otwarcie nowego aktu — treść innej pozycji."""
    podpis = False
    for j in niepuste(w, s, b)[4:]:
        if PODPIS.match(w[j]):
            podpis = True
        elif podpis and re.match(r"^\s*(Na podstawie|Art\.\s*1\.|§\s*1\.)", w[j]):
            return True
    return False


def naglowek_z_trescia(w, s, b):
    """Pod własnym nagłówkiem (w 8 niepustych wierszach) zaczyna się treść aktu, zanim pojawią się przypisy."""
    for j in niepuste(w, s, b)[1:9]:
        if w[j].strip().startswith("———"):
            return False
        if OTWARCIE.match(w[j]):
            return True
    return False


def klucze(t):
    out = set()
    for x in re.findall(r"[^\W\d_]{5,}", t.lower()):
        x = bez_ogonkow(x).replace("ł", "l")
        if x not in OGOLNE:
            out.add(x[:6])
    return out


def tytul(txt):
    m = re.search(r"(?m)^Tytuł: (.*)$", txt)
    return m.group(1) if m else ""


def zgodnosc_tytulu(wiersze, tyt_wl, tyt_sas):
    """Opis niezgodności, gdy w treści są wyrazy właściwe tytułowi sąsiedniej pozycji (±3); inaczej None."""
    kw = klucze(tyt_wl)
    cialo = set()
    for w in wiersze:
        k = klucze(w)
        if len(k) < 2 or (kw and len(k & kw) / len(k) >= 0.6):  # wiersze nagłówka
            continue
        cialo |= k
    if len(cialo) < 8:
        return None
    for q, t in tyt_sas.items():
        d = klucze(t) - kw
        if len(d) >= 2 and len(d & cialo) / len(d) >= 0.5:
            return f"tresc-pasuje-do-tytulu-poz-{q}"
    return None


def plan4_katalogu(arg):
    """Plan pętli 4 dla jednego rocznika: [(ścieżka, decyzja, nowy_tekst|None, opis, oryginał|None)]."""
    katalog, zakres = arg
    pliki = {}
    for e in os.scandir(os.path.join(AKTY, katalog)):
        m = re.match(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$", e.name)
        if m:
            pliki[int(m.group(3))] = e.path
    zak = {int(rok_katalog(p).group(5)): p for p in zakres}
    potrzebne = {x for q in zak for x in range(q - OKNO4, q + OKNO4 + 1) if x in pliki}
    surowe, tytuly = {}, {}
    for q in potrzebne:
        txt = open(pliki[q], encoding="utf-8").read()
        d = podziel(txt)
        surowe[q] = (d[1] if d else "").split("\n")
        tytuly[q] = tytul(txt)
    dysk = {q: Tekst(w) for q, w in surowe.items()}
    okno = lambda q: [x for x in range(q - OKNO4, q + OKNO4 + 1) if x != q and x in surowe]  # noqa: E731
    info, straz = {}, {}
    for q, p in zak.items():
        txt = open(pliki[q], encoding="utf-8").read()
        metr, tresc = podziel(txt)
        w = tresc.split("\n")
        st = starty(tresc)
        own = sorted({i for i, k in st if k == q})
        if len(own) != 1:
            info[q] = {"p": p, "powod": "brak-jednoznacznego-poczatku" if not own else "wiele-poczatkow"}
            continue
        s = own[0]
        obce = [i for i, k in st if k != q and 0 < abs(k - q) <= OKNO4]
        e = min([i for i in obce if i > s], default=len(w))
        d = {"p": p, "txt": txt, "metr": metr, "tresc": tresc, "w": w, "s": s, "e": e, "obce": obce,
             "odc": [odcinki(x) for x in w]}

        def pokr(i0, i1):
            od = [o for i in range(i0, i1) for o in d["odc"][i]]
            return 1.0 if not od else sum(obecny(o, [dysk[x] for x in okno(q)]) for o in od) / len(od)
        d["kp"], d["ks"] = pokr(0, s), pokr(e, len(w))
        info[q] = d
        # układ „treść przed nagłówkiem” (warstwa tekstowa PDF od 2000 r.) — cięcie przypisałoby treść złej pozycji
        if int(rok_katalog(p).group(4)) >= 2000 and gole_naglowki(w, st):
            straz[q] = "tresc-przed-naglowkiem"
        elif slow_pod_naglowkiem(w, s, e) < 15:
            straz[q] = "sam-naglowek-pozycji"
    akt = {q: d for q, d in info.items() if "s" in d}
    pelny = lambda d: (d["a"], d["b"]) == (0, len(d["w"]))  # noqa: E731
    runda = 0
    while True:
        runda += 1
        wycofane = {}
        for q, d in akt.items():
            d["a"] = d["s"] if d["kp"] >= 0.8 else 0
            d["b"] = d["e"] if d["ks"] >= 0.8 else len(d["w"])
            if q in straz:
                d["a"], d["b"] = 0, len(d["w"])
        zach = {x: (Tekst(akt[x]["w"][akt[x]["a"]:akt[x]["b"]]) if x in akt else dysk[x]) for x in surowe}
        zmiana = True
        while zmiana:  # punkt stały: każdy wycięty odcinek ma miejsce w zachowanej treści sąsiada (±10)
            zmiana = False
            for q, d in akt.items():
                if not pelny(d) and any(d["a"] <= i < d["b"] for i in d["obce"]):
                    d["a"], d["b"] = 0, len(d["w"])
                    wycofane[q] = "po-cieciu-nadal-sasiad"
                    zach[q] = Tekst(d["w"])
                    zmiana = True
            for q, d in sorted(akt.items()):
                if pelny(d):
                    continue
                wyc = [(i, o) for i in list(range(0, d["a"])) + list(range(d["b"], len(d["w"]))) for o in d["odc"][i]]
                for i, o in wyc:
                    if obecny(o, [zach[q]] + [zach[x] for x in okno(q)]):
                        continue
                    # tekst bez miejsca (winieta, spis, nagłówek strony): zostaje w pliku o najniższym numerze,
                    # który ma go przed własnym początkiem, bez cudzego początku i bez ogona wcześniejszej pozycji
                    dom = None
                    for g in sorted([q] + [x for x in okno(q) if x in akt]):
                        dg = akt[g]
                        ks = [k for k in range(dg["a"]) if o in dg["odc"][k]]
                        if not ks or any(max(ks) <= j < dg["a"] for j in dg["obce"]):
                            continue
                        inne = [zach[x] for x in okno(g) if x < g]
                        dl = [o2 for k2 in range(max(ks), dg["a"]) for o2 in dg["odc"][k2] if len(slowa(o2)) >= 4]
                        if dl and sum(obecny(o2, inne) for o2 in dl) / len(dl) > PROG_OBCEJ4:
                            continue
                        dom = (g, max(ks))
                        break
                    if dom:
                        g, k = dom
                        akt[g]["a"] = k
                        zach[g] = Tekst(akt[g]["w"][k:akt[g]["b"]])
                    else:
                        d["a"], d["b"] = 0, len(d["w"])
                        wycofane[q] = f"wyciety-tekst-bez-miejsca: wiersz {i}: {o[:80]!r}"
                        zach[q] = Tekst(d["w"])
                    zmiana = True
                    break
        nowe = {}
        for q, d in akt.items():
            if q in straz or pelny(d):
                continue
            rok = int(rok_katalog(d["p"]).group(4))
            if drugi_akt(d["w"], d["s"], d["b"]):
                nowe[q] = "w-obszarze-drugi-akt"
            elif rok >= 2000 and not naglowek_z_trescia(d["w"], d["s"], d["b"]):
                nowe[q] = "tresc-nie-pod-naglowkiem"
            elif rok >= 2000 and any(d["w"][i].strip() and not NAGL_STRONY.search(d["w"][i]) for i in range(d["a"], d["s"])):
                nowe[q] = "przed-naglowkiem-tresc-nie-naglowek-strony"
            else:
                zg = zgodnosc_tytulu(d["w"][d["s"]:d["b"]], tytuly.get(q, ""),
                                     {x: tytuly[x] for x in range(q - 3, q + 4) if x != q and x in tytuly})
                if zg:
                    nowe[q] = "tresc-niezgodna-z-tytulem: " + zg
        if not nowe:
            break
        straz.update(nowe)  # plik zatrzymany zostaje w całości — plan rocznika liczony od nowa
    wynik = []
    for q, d in sorted(info.items()):
        if "s" not in d:
            wynik.append((d["p"], d["powod"], None, "petla-4", None))
            continue
        if pelny(d):
            pw = straz.get(q) or wycofane.get(q) or ("pokrycie<0.8" if min(d["kp"], d["ks"]) < 0.8 else "bez-zmian")
            wynik.append((d["p"], pw.split(":")[0], None, f"petla-4; {pw}; pokrycie {d['kp']:.2f}/{d['ks']:.2f}", None))
            continue
        nowa = "\n".join(d["w"][d["a"]:d["b"]])
        if not nowa.strip() or nowa not in d["tresc"]:
            wynik.append((d["p"], "blad-ciaglosci", None, "petla-4", None))
            continue
        nowa = d["metr"] + nowa.rstrip() + "\n"
        wynik.append((d["p"], "tnij", nowa,
                      f"petla-4; ciecie do wlasnej pozycji (poprzednio: tekst-sasiada-tylko-tutaj); wiersze tresci "
                      f"{d['a']}-{d['b']} z {len(d['w'])} (wlasny poczatek {d['s']}, nastepna pozycja {d['e']}); "
                      f"usunieto_znakow={len(d['txt']) - len(nowa)} pokrycie_na_dysku={d['kp']:.2f}/{d['ks']:.2f}"
                      + ("; zostaje tekst wspolny numeru (winieta/spis/naglowek strony)" if d["a"] < d["s"] else ""),
                      d["txt"]))
    return wynik


def petla4():
    """Pętla poprawkowa 4: wyłącznie WER4-P1-tekst-sasiada-watpliwy.tsv."""
    wykonaj = "--wykonaj" in sys.argv
    wykaz = KAT + "/WER4-P1-tekst-sasiada-watpliwy.tsv"
    kand = [w.split("\t")[0].removeprefix("akty/") for w in open(wykaz, encoding="utf-8") if w.strip()]
    obce = wczytaj_kolizje()
    liczby = collections.Counter({"kandydatow": len(kand)})
    pominiete = []
    grupy = collections.defaultdict(list)
    for p in kand:
        if not os.path.exists(os.path.join(AKTY, p)):
            pominiete.append(("znikl", p, "petla-4"))
        elif p in obce:
            pominiete.append(("kolizja z pierwszą orkiestrą", p, "petla-4"))
        else:
            grupy[os.path.dirname(p)].append(p)
    decyzje = []
    with ProcessPoolExecutor(10) as ex:
        for d in ex.map(plan4_katalogu, sorted(grupy.items())):
            decyzje += d
    zmiany = [(p, nowa, info, stara) for p, pw, nowa, info, stara in decyzje if pw == "tnij"]
    pominiete += [(pw, p, info) for p, pw, nowa, info, stara in decyzje if pw != "tnij"]
    liczby.update({"do-ciecia": len(zmiany), "pominiete": len(pominiete)})
    liczby.update(collections.Counter(x[0] for x in pominiete))
    if wykonaj:
        kol2 = wczytaj_kolizje()
        mf = open(KAT + "/MANIFEST.tsv", "a", encoding="utf-8")
        for pw, p, info in pominiete:
            mf.write(f"petla-4-bez-zmian\takty/{p}\t-\t{pw}; plik bez zmian; {info}\n")
        zrobione = 0
        for p, nowa, info, stara in zmiany:
            src = os.path.join(AKTY, p)
            try:
                teraz = open(src, encoding="utf-8").read()
            except FileNotFoundError:
                teraz = None
            if p in kol2 or teraz != stara:  # ktoś ruszył plik po wyliczeniu planu
                pominiete.append(("kolizja z pierwszą orkiestrą", p, "petla-4; plik zmieniony w trakcie"))
                mf.write(f"petla-4-bez-zmian\takty/{p}\t-\tkolizja: plik zmieniony w trakcie; plik bez zmian\n")
                continue
            cel = os.path.join(KAT, "petla-4", "akty", p)
            os.makedirs(os.path.dirname(cel), exist_ok=True)
            shutil.copy2(src, cel)
            tmp = cel + ".nowy.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(nowa)
            os.replace(tmp, src)
            mf.write(f"zmiana\takty/{p}\t{cel}\t{info}\n")
            mf.flush()
            zrobione += 1
        mf.close()
        # wykaz pominiętych: wpisy „tekst-sasiada-tylko-tutaj” plików z zakresu zastąpione wynikiem pętli 4
        stary = KAT + "/POMINIETE.tsv"
        if not os.path.exists(KAT + "/POMINIETE-przed-petla-4.tsv"):
            shutil.copy2(stary, KAT + "/POMINIETE-przed-petla-4.tsv")
        kset = set(kand)
        wiersze = [w for w in open(stary, encoding="utf-8")
                   if not (len(w.split("\t")) > 1 and w.split("\t")[1].removeprefix("akty/") in kset
                           and w.split("\t")[0] == "tekst-sasiada-tylko-tutaj")]
        wiersze += [f"{pw}\takty/{p}\t{info}\n" for pw, p, info in pominiete]
        tmp = stary + ".nowy.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.writelines(wiersze)
        os.replace(tmp, stary)
        liczby["zmienionych"] = zrobione
    else:
        with open(KAT + "/POMINIETE-petla-4-na-sucho.tsv", "w", encoding="utf-8") as f:
            for pw, p, info in pominiete:
                f.write(f"{pw}\takty/{p}\t{info}\n")
    print(json.dumps({"tryb": "wykonanie" if wykonaj else "na-sucho", **liczby}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if "--petla-4" in sys.argv:
        petla4()
    elif "--petla-3" in sys.argv:
        petla3()
    elif "--petla-2" in sys.argv:
        petla2()
    else:
        main()

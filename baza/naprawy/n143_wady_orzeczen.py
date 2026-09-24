"""Naprawa n143: wady mechaniczne w gałęzi orzeczenia biblioteki Danaco LEX (24.09.2026).

Co i dlaczego (stan po naprawie powtórzeń, tor A):
1. Śmieci portali w treści. Trybunał Konstytucyjny: pliki pobrane z Internetowego Portalu
   Orzeczeń TK zaczynają się wierszami interfejsu („Wyszukiwanie: Orzeczenia Sprawy …”,
   „Proszę czekać trwa pobieranie danych”) i kończą stopką („Created by … Internetowy Portal
   Orzeczeń …”, cookies, „Twoja sesja wygasła!”). Te wiersze są zdejmowane; tekst orzeczenia
   zostaje bez zmian. ETPCz: w treści doklejony skrypt Cloudflare
   („(function(){function c(){var b=a.contentDocument …” do „})();” zamykającego blok
   challenge-platform) — wycinany jest tylko sam skrypt, każde wystąpienie osobno; tekst przed
   nim i za nim (np. „Treść z kanału etpcz-hudoc:” z polskim przekładem) zostaje.
   Pętla 2 (--petla-2): pierwszy bieg ucinał od skryptu do końca pliku i zabrał 580 plikom
   drugą część treści; pętla 2 bierze oryginał z katalogu zdjętych, wycina z niego tylko
   skrypt i wstawia wynik do biblioteki (obecna, ucięta postać idzie do zdjete/.../petla-2/).
2. Plik w katalogu sad-najwyzszy albo naczelny-sad-administracyjny nazwany sygnaturą sądu
   niższego: jeśli w nagłówku treści (pierwsze 400 znaków) stoi sygnatura sądu z tego katalogu,
   nazwa pliku i pole „Sygnatura:” biorą ją (przyrostek nazwy — data i numer — zostaje).
   Plik o nowej nazwie już jest i ma tę samą treść — to kopia, zdejmowana. Bez sygnatury SN/NSA
   w nagłówku — plik zostaje (wykaz pominiętych).
3. Orzeczenie w katalogu złej instancji (pozostałe katalogi): przeniesienie do katalogu instancji
   z kodu repertorium (instancja_z_sygnatury z kontrola/tozsamosc_plikow.py), ten sam rok.
   Pole „Sąd:” ogólnikowe albo sprzeczne z instancją — nazwa sądu z nagłówka treści, a gdy jej
   nie ma — nazwa instancji. Ostrożności: nagłówek treści wskazuje sąd innej instancji — plik
   zostaje; pole „Sąd:” konkretne, sprzeczne, a treść nie potwierdza instancji — plik zostaje.
   Kolizja nazwy: ta sama treść = kopia do zdjęcia, inna treść = plik zostaje.

Pliku nie nadpisuje się w miejscu. Zmiana w miejscu: kopia oryginału do katalogu zdjętych,
nowa postać do pliku tymczasowego na tym samym dysku, os.replace. Zmiana nazwy albo katalogu:
oryginał przeniesiony (os.rename) do katalogu zdjętych, nowa postać wchodzi pod nową ścieżkę
przez os.link (nie nadpisze pliku, który w międzyczasie powstał). Każdy ruch ma wiersz
w MANIFEST.tsv; cofnięcie = przeniesienie pliku z katalogu zdjętych z powrotem (i zdjęcie
pliku docelowego, gdy ruch go utworzył).

Użycie: python-lex n143_wady_orzeczen.py [--petla-2] [--wykonaj]   (bez --wykonaj — próba na sucho)
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("tozsamosc", KORZEN / "kontrola" / "tozsamosc_plikow.py")
tz = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tz)

BIBL = KORZEN / "zrodla_biblioteka"
ORZ = BIBL / "orzeczenia"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-wady-orzeczen")
TMP = ZDJETE / ".tmp"
WADY = Path("/danaco/uzytkownik/admin/tmp/claude-1001/-danaco-projekty-danaco-lex/"
            "f8192cfa-4e1a-4313-af1e-ade477e36023/scratchpad/kontrole/robocze/danaco-lex-biegi/"
            "tozsamosc/WADY.tsv")

TK_GLOWA = {"Wyszukiwanie: Orzeczenia Sprawy Zdania odrębne Instrukcja A A+ A++",
            "Proszę czekać trwa pobieranie danych"}
TK_STOPKA = "Created by Łukasz Baranek Internetowy Portal Orzeczeń"
CF = "(function(){function c(){var b=a.contentDocument"
W_CF = re.compile(re.escape(CF) + r".*?challenge-platform.*?\}\}\}\}\)\(\);", re.S)

NAZWA_INSTANCJI = {
    "sady-rejonowe": "Sąd Rejonowy", "sady-okregowe": "Sąd Okręgowy",
    "sady-apelacyjne": "Sąd Apelacyjny", "sad-najwyzszy": "Sąd Najwyższy",
    "naczelny-sad-administracyjny": "Naczelny Sąd Administracyjny",
    "wojewodzkie-sady-administracyjne": "Wojewódzki Sąd Administracyjny",
    "trybunal-konstytucyjny": "Trybunał Konstytucyjny",
    "krajowa-izba-odwolawcza": "Krajowa Izba Odwoławcza",
    "trybunal-sprawiedliwosci-ue": "Trybunał Sprawiedliwości Unii Europejskiej",
}
OGOLNIKOWE = {"", "sąd powszechny", "inny organ", "sąd", "brak"}
DUZA = r"[A-ZĄĆĘŁŃÓŚŹŻ][\w\-]*"
W_SAD_NAGLOWEK = re.compile(
    rf"(Sąd (?:Rejonowy|Okręgowy|Apelacyjny)(?: dla {DUZA}(?:[ \-]{DUZA})*)? w {DUZA}(?: {DUZA})?"
    rf"|Wojewódzki Sąd Administracyjny w {DUZA}|Naczelny Sąd Administracyjny|Sąd Najwyższy"
    rf"|Trybunał Konstytucyjny|Krajowa Izba Odwoławcza)")
POWSZECHNE = ["sady-rejonowe", "sady-okregowe", "sady-apelacyjne", "sad-najwyzszy"]
KODY_SN = tz.KODY_SN | {"PSK", "PSKP"}
W_SYGN_KAND = re.compile(r"(?<![\w/])((?:[IVX]{1,4}\s+)?([A-Z][A-Za-z]{1,5})\s+\d{1,5}/\d{2,4})(?![\w/])")


def instancja_sadu(nazwa: str) -> str | None:
    for kat, n in NAZWA_INSTANCJI.items():
        if nazwa.startswith(n):
            return kat
    return None


def rozloz(tekst: str) -> tuple[str, str] | None:
    """Zwraca (głowa z „\\nTreść:” włącznie, treść) albo None."""
    p = tekst.find(tz.ZNACZNIK_TRESCI)
    if p < 0:
        return None
    k = p + len(tz.ZNACZNIK_TRESCI)
    return tekst[:k], tekst[k:]


def wytnij_cf(tekst: str) -> tuple[str, int]:
    """Wycina każdy blok skryptu Cloudflare; gdy za ostatnim nic nie stoi, domyka plik „\\n”."""
    bloki = list(W_CF.finditer(tekst))
    if not bloki:
        return tekst, 0
    pusty_ogon = not tekst[bloki[-1].end():].strip()
    tekst = W_CF.sub("", tekst)
    if pusty_ogon:
        tekst = tekst.rstrip() + "\n"
    return tekst, len(bloki)


def czysc_smieci(tresc: str) -> tuple[str, list[str]]:
    powody = []
    tresc, n = wytnij_cf(tresc)
    if n:
        powody.append("skrypt-cloudflare")
    s = tresc.find(TK_STOPKA)
    if s >= 0 and "Twoja sesja wygasła" in tresc[s:] and len(tresc) - s < 1500:
        ls = tresc.rfind("\n", 0, s) + 1
        tresc = tresc[:ls].rstrip() + "\n"
        powody.append("stopka-portalu-tk")
    wiersze = tresc.split("\n")
    i = 0
    usun = False
    while i < len(wiersze) and (not wiersze[i].strip() or wiersze[i].strip() in TK_GLOWA):
        if wiersze[i].strip() in TK_GLOWA:
            usun = True
        i += 1
    if usun:
        tresc = "\n" + "\n".join(wiersze[i:])
        powody.append("naglowek-portalu-tk")
    return tresc, powody


def podmien_pole(glowa: str, klucz: str, wartosc: str) -> str:
    w = re.compile(rf"^{re.escape(klucz)}:[ \t]?.*$", re.MULTILINE)
    if w.search(glowa):
        return w.sub(lambda _: f"{klucz}: {wartosc}", glowa, count=1)
    return glowa


def sygn_do_nazwy(s: str) -> str:
    return re.sub(r"[\s/]+", "_", s.strip())


def zbadaj(rel: str) -> dict:
    """Ustala plan dla jednego pliku (bez zmian na dysku)."""
    sc = BIBL / rel
    wynik = {"rel": rel, "akcja": None, "powody": [], "pomin": None}
    try:
        tekst = sc.read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeDecodeError) as e:
        wynik["pomin"] = f"nieczytelny-{type(e).__name__}"
        return wynik
    r = rozloz(tekst)
    if r is None:
        return wynik
    glowa, tresc = r
    nowa_tresc, powody = czysc_smieci(tresc)
    czesci = Path(rel).parts
    kat, rok, nazwa = czesci[1], czesci[-2], czesci[-1]
    nowa_glowa = glowa
    nowy_rel = rel
    meta, _, _ = tz.metryczka(tekst)
    m = tz.W_NAZWA_SYGN.match(nazwa[:-4])
    oczekiwana = None
    data = ""
    if m and m.group(1) != "bez-sygnatury":
        data = m.group(2)
        sygn = meta.get("Sygnatura") or m.group(1).replace("_", " ")
        try:
            oczekiwana = tz.instancja_z_sygnatury(sygn, data)
        except Exception:
            oczekiwana = None
    if oczekiwana and oczekiwana != kat:
        glowa_tresci = nowa_tresc.lstrip()[:400]
        if kat in ("sad-najwyzszy", "naczelny-sad-administracyjny"):
            kody = KODY_SN if kat == "sad-najwyzszy" else tz.KODY_NSA
            nowa_sygn = None
            for km in W_SYGN_KAND.finditer(glowa_tresci):
                if km.group(2) in kody:
                    nowa_sygn = " ".join(km.group(1).split())
                    break
            if nowa_sygn:
                nowa_glowa = podmien_pole(nowa_glowa, "Sygnatura", nowa_sygn)
                nowy_rel = str(Path(*czesci[:-1]) / (sygn_do_nazwy(nowa_sygn) + nazwa[len(m.group(1)):]))
                powody.append("sygnatura-z-naglowka")
                kat = None  # przemianowanie w miejscu, bez przeniesienia
        if kat is not None:
            sad_pole = meta.get("Sąd", "")
            ogolnik = sad_pole.strip().lower() in OGOLNIKOWE
            # Przed 2004 r. WSA nie istniał — „Wojewódzki Sąd Administracyjny” przy sygnaturze
            # „SA/…” sprzed tej daty to ośrodek zamiejscowy NSA, pole jest do poprawy.
            if (oczekiwana == "naczelny-sad-administracyjny" and data < "2004-01-01"
                    and instancja_sadu(sad_pole) == "wojewodzkie-sady-administracyjne"):
                ogolnik = True
            zgodne_pole = instancja_sadu(sad_pole) == oczekiwana
            nm = W_SAD_NAGLOWEK.search(glowa_tresci)
            sad_nagl = nm.group(1) if nm else None
            inst_nagl = instancja_sadu(sad_nagl) if sad_nagl else None
            # Nagłówek treści niesie sygnaturę sądu z bieżącego katalogu, inną niż nazwa pliku:
            # treść należy do tego katalogu, zła jest nazwa — plik zostaje.
            obca_tego = False
            for km in W_SYGN_KAND.finditer(glowa_tresci):
                k = " ".join(km.group(1).split())
                if tz.alnum(k) != tz.alnum(sygn) and tz.instancja_z_sygnatury(k, data) == kat:
                    obca_tego = True
                    break
            pole_inst = instancja_sadu(sad_pole)
            if obca_tego:
                potwierdzone = False
                wynik["pomin_inst"] = "naglowek-tresci-ma-sygnature-tego-katalogu"
            elif oczekiwana in POWSZECHNE:
                nizsza = inst_nagl in POWSZECHNE and POWSZECHNE.index(inst_nagl) < POWSZECHNE.index(oczekiwana)
                potwierdzone = (inst_nagl == oczekiwana
                                or (zgodne_pole and (inst_nagl is None or nizsza))
                                or (ogolnik and inst_nagl is None))
            elif oczekiwana == "naczelny-sad-administracyjny" and kat == "wojewodzkie-sady-administracyjne" \
                    and data < "2004-01-01":
                potwierdzone = inst_nagl in (None, oczekiwana)
            else:
                # Sąd Najwyższy, NSA, WSA, TK, KIO, TSUE: kody repertoriów bywają wspólne z sądami
                # powszechnymi („K”, „P”, „GW”, „Ko”) — wymagane potwierdzenie w treści albo zgodne
                # pole „Sąd:” przy nagłówku bez nazwy sądu.
                potwierdzone = inst_nagl == oczekiwana or (inst_nagl is None and pole_inst == oczekiwana)
            if kat in ("sad-najwyzszy", "naczelny-sad-administracyjny") and "pomin_inst" not in wynik:
                if inst_nagl != oczekiwana:
                    wynik["pomin_inst"] = "brak-sygnatury-sn-nsa-w-naglowku"
                    potwierdzone = False
            if not potwierdzone and "pomin_inst" not in wynik:
                wynik["pomin_inst"] = ("naglowek-tresci-wskazuje-inna-instancje" if inst_nagl and inst_nagl != oczekiwana
                                       else "brak-potwierdzenia-instancji-w-tresci")
            ogolnik = False
            if potwierdzone:
                if not zgodne_pole:
                    nowy = sad_nagl if inst_nagl == oczekiwana else NAZWA_INSTANCJI[oczekiwana]
                    nowa_glowa = podmien_pole(nowa_glowa, "Sąd", nowy)
                nowy_rel = str(Path(czesci[0], oczekiwana, rok, nazwa))
                powody.append(f"instancja-{kat}-na-{oczekiwana}")
    nowy_tekst = nowa_glowa + nowa_tresc
    if nowy_rel != rel:
        wynik["akcja"] = "przeniesienie" if Path(nowy_rel).parent != Path(rel).parent else "przemianowanie"
        cel = BIBL / nowy_rel
        if cel.exists():
            try:
                inna = cel.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                inna = ""
            ri = rozloz(inna)
            ti = czysc_smieci(ri[1])[0] if ri else inna
            if tz.alnum(ti) == tz.alnum(nowa_tresc):
                wynik["akcja"] = "zdjecie-kopii"
            else:
                wynik["akcja"] = None
                wynik["pomin"] = "kolizja-nazwy-inna-tresc"
                # śmieci i tak czyścimy w miejscu
                if nowa_tresc != tresc:
                    wynik["akcja"] = "zmiana"
                    nowy_rel = rel
                    nowy_tekst = glowa + nowa_tresc
    elif nowy_tekst != tekst:
        wynik["akcja"] = "zmiana"
    wynik.update(nowy_rel=nowy_rel, powody=powody, nowy_tekst=nowy_tekst if wynik["akcja"] else None)
    return wynik


def wykonaj(w: dict, pid: int) -> tuple[str, list[str]] | None:
    rel, nowy_rel, akcja = w["rel"], w["nowy_rel"], w["akcja"]
    sc = BIBL / rel
    zd = ZDJETE / rel
    zd.parent.mkdir(parents=True, exist_ok=True)
    powod = ",".join(w["powody"]) or (w.get("pomin") or "")
    if zd.exists():
        return ("blad-zdjety-juz-jest", [])
    if akcja == "zdjecie-kopii":
        os.rename(sc, zd)
        return ("ok", ["\t".join(("zdjecie-kopii", rel, str(zd), nowy_rel, powod))])
    tmp = TMP / f"{pid}-{os.getpid()}.tmp"
    tmp.write_text(w["nowy_tekst"], encoding="utf-8")
    if akcja == "zmiana":
        shutil.copy2(sc, zd)
        os.replace(tmp, sc)
        return ("ok", ["\t".join(("zmiana", rel, str(zd), rel, powod))])
    cel = BIBL / nowy_rel
    cel.parent.mkdir(parents=True, exist_ok=True)
    os.rename(sc, zd)
    try:
        os.link(tmp, cel)
    except FileExistsError:
        os.rename(zd, sc)
        tmp.unlink()
        return ("kolizja-w-biegu", [])
    tmp.unlink()
    return ("ok", ["\t".join((akcja, rel, str(zd), nowy_rel, powod))])


def praca(paczka: tuple[int, list[str], bool]) -> tuple[Counter, Counter, list[str], list[str]]:
    nr, rels, na_serio = paczka
    licz, pom, man, pomlist = Counter(), Counter(), [], []
    for i, rel in enumerate(rels):
        w = zbadaj(rel)
        if w.get("pomin_inst"):
            pom[w["pomin_inst"]] += 1
            pomlist.append(f"{rel}\t{w['pomin_inst']}")
        if w.get("pomin"):
            pom[w["pomin"]] += 1
            pomlist.append(f"{rel}\t{w['pomin']}")
        if not w["akcja"]:
            continue
        licz[w["akcja"]] += 1
        for p in w["powody"]:
            licz["powod:" + p.split("-na-")[0] if p.startswith("instancja-") else "powod:" + p] += 1
        if na_serio:
            st, wiersze = wykonaj(w, nr * 1_000_000 + i)
            if st != "ok":
                pom[st] += 1
                pomlist.append(f"{rel}\t{st}")
                licz[w["akcja"]] -= 1
            man.extend(wiersze)
    return licz, pom, man, pomlist


def kandydaci() -> list[str]:
    zbior = set()
    for kat in ("trybunal-konstytucyjny", "europejski-trybunal-praw-czlowieka"):
        for r, _, f in os.walk(ORZ / kat):
            for x in f:
                if x.endswith(".txt"):
                    zbior.add(str(Path(r, x).relative_to(BIBL)))
    with open(WADY, encoding="utf-8") as fh:
        for w in fh:
            if w.startswith("orzeczenia/") and "\tinstancja-z-sygnatury:" in w:
                zbior.add(w.split("\t", 1)[0])
    return sorted(z for z in zbior if (BIBL / z).exists())


def petla_2(na_serio: bool) -> int:
    """Przywraca treść za skryptem Cloudflare w plikach ETPCz uciętych przez pierwszy bieg."""
    wykaz = ZDJETE / "WERYFIKACJA-etpcz-ucieta-tresc.tsv"
    zd2 = ZDJETE / "petla-2"
    licz, pom, man = Counter(), [], []
    with open(wykaz, encoding="utf-8") as fh:
        rels = [w.split("\t", 1)[0] for w in fh if w.startswith("orzeczenia/")]
    for i, rel in enumerate(rels):
        sc, oryg, cel_zd = BIBL / rel, ZDJETE / rel, zd2 / rel
        if not rel.startswith("orzeczenia/europejski-trybunal-praw-czlowieka/"):
            pom.append(f"{rel}\tpoza-zakresem"); continue
        if not sc.exists() or not oryg.exists():
            pom.append(f"{rel}\tbrak-pliku"); continue
        if cel_zd.exists():
            pom.append(f"{rel}\tjuz-zdjety-w-petli-2"); continue
        o = oryg.read_text(encoding="utf-8")
        teraz = sc.read_text(encoding="utf-8")
        c = o.find(CF)
        if c < 0 or teraz != o[:c].rstrip() + "\n":
            pom.append(f"{rel}\tplik-zmieniony-od-pierwszego-biegu"); continue
        nowy, n = wytnij_cf(o)
        if n == 0 or CF in nowy or not nowy.startswith(teraz.rstrip()) or len(nowy) <= len(teraz):
            pom.append(f"{rel}\tniepewne-wyciecie"); continue
        licz["zmiana-petla-2"] += 1
        licz["blokow-cf"] += n
        licz["liter-przywroconych"] += len(nowy) - len(teraz)
        if "Treść z kanału etpcz-hudoc:" in nowy[len(teraz.rstrip()):]:
            licz["z-kanalem-etpcz-hudoc"] += 1
        if not na_serio:
            continue
        cel_zd.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sc, cel_zd)
        tmp = TMP / f"p2-{i}.tmp"
        tmp.write_text(nowy, encoding="utf-8")
        os.replace(tmp, sc)
        man.append("\t".join(("zmiana-petla-2", rel, str(cel_zd), rel,
                              "petla-2:przywrocona-tresc-za-skryptem-cloudflare")))
    print(("WYKONANIE" if na_serio else "PRÓBA NA SUCHO"), "petla-2, w wykazie:", len(rels))
    for k, v in sorted(licz.items()):
        print(f"  {k}\t{v}")
    print("pominięte:", len(pom))
    for p in pom:
        print("  " + p)
    if na_serio:
        with open(ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as fh:
            for w in man:
                fh.write(w + "\n")
        (ZDJETE / "POMINIETE-petla-2.tsv").write_text("\n".join(pom) + "\n", encoding="utf-8")
    return 0


def main() -> int:
    na_serio = "--wykonaj" in sys.argv
    if "--petla-2" in sys.argv:
        TMP.mkdir(parents=True, exist_ok=True)
        wynik = petla_2(na_serio)
        try:
            TMP.rmdir()
        except OSError:
            pass
        return wynik
    rels = kandydaci()
    ZDJETE.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(exist_ok=True)
    paczki = [(i, rels[i::48], na_serio) for i in range(48)]
    licz, pom, man, pomlist = Counter(), Counter(), [], []
    with Pool(12) as pool:
        for a, b, c, d in pool.imap_unordered(praca, paczki):
            licz += a
            pom += b
            man += c
            pomlist += d
    print(("WYKONANIE" if na_serio else "PRÓBA NA SUCHO"), "kandydatów:", len(rels))
    for k, v in sorted(licz.items()):
        print(f"  {k}\t{v}")
    print("pominięte:")
    for k, v in sorted(pom.items()):
        print(f"  {k}\t{v}")
    przyrostek = "" if na_serio else ".na-sucho"
    (ZDJETE / f"POMINIETE{przyrostek}.tsv").write_text("\n".join(sorted(pomlist)) + "\n", encoding="utf-8")
    if na_serio:
        m = ZDJETE / "MANIFEST.tsv"
        nowy = not m.exists()
        with open(m, "a", encoding="utf-8") as fh:
            if nowy:
                fh.write("rodzaj_ruchu\tsciezka_wzgledna\tsciezka_w_zdjetych\tplik_docelowy_albo_zachowany\tpowod\n")
            for w in sorted(man):
                fh.write(w + "\n")
        try:
            TMP.rmdir()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

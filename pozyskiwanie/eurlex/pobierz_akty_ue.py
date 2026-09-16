#!/usr/bin/env python3
"""Tresc prawodawstwa UE po polsku z CELLAR — do skladu tekstowego DzUrzUE.

Wejscie: wykaz sygnatur CELEX zebrany przez `wykaz_celex_ue.py`, zawezony do
sektorow prawodawstwa: 1 traktaty, 2 umowy miedzynarodowe, 3 prawodawstwo wtorne,
0 wersje skonsolidowane. Sektor 6 (orzecznictwo) juz w projekcie jest.

Negocjacja formatu ma lancuch, nie jedno zadanie. Poprzedni bieg pytal wylacznie
o `application/xhtml+xml` i dostawal 404 na kazdym akcie, ktory ma w CELLAR tylko
starsza postac HTML — stad 23 680 bledow „brak datastreamu". Kolejnosc:

    application/xhtml+xml  -> najbogatsza struktura, akty od okolo 2004 r.
    text/html              -> starsze akty, w tym caly dorobek przedakcesyjny
    application/pdf        -> ostatecznosc; PDF nie zostaje, zapisujemy wyciag

Zapis atomowy: plik tymczasowy i przemianowanie. Wznawialny: gotowy plik jest
pomijany. Podzial na maszyny przez --czesc i --z-ilu (reszta z dzielenia
skrotu sygnatury), zeby cztery maszyny nie siegaly po to samo.
"""
import argparse
import hashlib
import html
import io
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

REST = "http://publications.europa.eu/resource/celex/"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
FORMATY = ("application/xhtml+xml", "text/html", "application/pdf")

BLOKOWE = re.compile(
    r"</(p|div|tr|li|h[1-6]|table|section|article|td|th)\s*>|<br\s*/?>", re.I)
ZNACZNIK = re.compile(r"<[^>]+>")
SKRYPT = re.compile(r"<(script|style)\b.*?</\1>", re.I | re.S)
PUSTE = re.compile(r"[ \t\xa0]+")
LINIE = re.compile(r"\n{3,}")


def na_tekst(surowe):
    """HTML albo XHTML na czysty tekst z zachowaniem podzialu na akapity."""
    t = surowe.decode("utf-8", "replace")
    t = SKRYPT.sub(" ", t)
    t = BLOKOWE.sub("\n", t)
    t = ZNACZNIK.sub(" ", t)
    t = html.unescape(t)
    t = t.replace("\xa0", " ").replace("\x00", "")
    t = "\n".join(PUSTE.sub(" ", w).strip() for w in t.split("\n"))
    return LINIE.sub("\n\n", t).strip()


def z_pdf(surowe):
    """Wyciag tekstu z PDF-a. PDF nie trafia na dysk — tylko jego tresc."""
    try:
        from pdfminer.high_level import extract_text
        return extract_text(io.BytesIO(surowe)).strip()
    except Exception:
        return ""


def siegnij(celex, format_, limit=120):
    r = urllib.request.Request(REST + urllib.parse.quote(celex, safe=""),
                               headers={"User-Agent": UA,
                                        "Accept": format_,
                                        "Accept-Language": "pol"})
    with urllib.request.urlopen(r, timeout=limit) as o:
        return o.read()


def sciezka(katalog, celex):
    rok = celex[1:5] if celex[1:5].isdigit() else "bez-roku"
    return os.path.join(katalog, rok, celex.replace("/", "_") + ".txt")


def pobierz(zadanie):
    celex, katalog = zadanie
    plik = sciezka(katalog, celex)
    if os.path.exists(plik) and os.path.getsize(plik) > 200:
        return celex, "juz", 0
    os.makedirs(os.path.dirname(plik), exist_ok=True)
    ostatni = ""
    for format_ in FORMATY:
        for proba in range(3):
            try:
                surowe = siegnij(celex, format_)
                break
            except urllib.error.HTTPError as e:
                ostatni = f"{format_}:{e.code}"
                if e.code in (404, 406, 300):
                    surowe = None
                    break
                time.sleep(3 * (proba + 1))
                surowe = None
            except Exception as e:
                ostatni = f"{format_}:{type(e).__name__}"
                time.sleep(3 * (proba + 1))
                surowe = None
        if not surowe:
            continue
        tekst = z_pdf(surowe) if format_ == "application/pdf" else na_tekst(surowe)
        if len(tekst) < 200:
            ostatni = f"{format_}:krotki"
            continue
        tmp = f"{plik}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(tekst + "\n")
        os.replace(tmp, plik)
        return celex, format_, len(tekst)
    return celex, "BLAD " + (ostatni or "brak"), 0


def wczytaj_wykaz(kat_wykazu, sektory):
    sygnatury = []
    for nazwa in sorted(os.listdir(kat_wykazu)):
        if not nazwa.endswith(".tsv"):
            continue
        for wiersz in open(os.path.join(kat_wykazu, nazwa)):
            celex = wiersz.split("\t")[0].strip()
            if celex and celex[0] in sektory:
                sygnatury.append(celex)
    return sorted(set(sygnatury))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--wykaz", default="/danaco/projekty/danaco-lex/zrodla/"
                                      "01-akty-prawne/eurlex-wykazy")
    a.add_argument("--sklad", default="/danaco/projekty/danaco-lex/zrodla/"
                                      "00-tekst-jednolity/DzUrzUE")
    a.add_argument("--sektory", default="0123")
    a.add_argument("--czesc", type=int, default=0)
    a.add_argument("--z-ilu", type=int, default=1)
    a.add_argument("--watki", type=int, default=6)
    a.add_argument("--dziennik-bledow", default="")
    w = a.parse_args()

    wszystkie = wczytaj_wykaz(w.wykaz, set(w.sektory))
    moje = [c for c in wszystkie
            if int(hashlib.md5(c.encode()).hexdigest(), 16) % w.z_ilu == w.czesc]
    print(f"sygnatur w wykazie: {len(wszystkie)}   dla tej maszyny: {len(moje)}",
          flush=True)

    bledy_plik = w.dziennik_bledow or (
        "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eurlex-wykazy/"
        f"_bledy-{w.czesc}.tsv")
    t0 = time.time()
    ok = juz = zle = 0
    with open(bledy_plik, "a") as bl, ThreadPoolExecutor(w.watki) as pula:
        for i, (celex, skad, dl) in enumerate(
                pula.map(pobierz, ((c, w.sklad) for c in moje)), 1):
            if skad == "juz":
                juz += 1
            elif skad.startswith("BLAD"):
                zle += 1
                bl.write(f"{celex}\t{skad}\n")
                if zle % 200 == 0:
                    bl.flush()
            else:
                ok += 1
            if i % 1000 == 0:
                print(f"  {i}/{len(moje)}  nowych {ok}  bylo {juz}  bledow {zle}  "
                      f"{i/(time.time()-t0):.1f}/s", flush=True)
    print(f"KONIEC nowych {ok}  bylo {juz}  bledow {zle}  "
          f"czas {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()

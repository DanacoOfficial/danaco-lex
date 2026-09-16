#!/usr/bin/env python3
"""Dociag aktow UE, ktorych pierwszy bieg nie wzial.

Dwie przyczyny da sie usunac:

1. Odpowiedz 300 Multiple-Choice. CELLAR oddaje ja, gdy polska postac dokumentu
   jest rozbita na kilka strumieni (akt ogloszony w kilku czesciach Dziennika).
   W ciele odpowiedzi stoi wykaz odnosnikow do kolejnych czesci — bierzemy je po
   kolei i skladamy w jeden tekst.

2. Tylko PDF. Pierwszy bieg nie mial biblioteki do wyciagu tekstu; tutaj jest
   (.venvs/pdf). PDF nie zostaje na dysku — zapisujemy wylacznie tresc.

Reszta bledow to akty, ktorych CELLAR po polsku nie ma wcale: zostaje samo
zawiadomienie metadanych. Takich nie da sie dociagnac i trafiaja do wykazu
`_bez-tresci-po-polsku.tsv`.
"""
import html
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pobierz_akty_ue import na_tekst, sciezka  # noqa: E402

REST = "http://publications.europa.eu/resource/celex/"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
SKLAD = "/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity/DzUrzUE"
WYKAZY = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eurlex-wykazy"
ODNOSNIK = re.compile(r'href="(http://publications\.europa\.eu/resource/cellar/[^"]+)"')


def zadanie(adres, naglowki, limit=180):
    r = urllib.request.Request(adres, headers=naglowki)
    with urllib.request.urlopen(r, timeout=limit) as o:
        return o.status, o.read()


def z_pdf(surowe):
    import io
    from pdfminer.high_level import extract_text
    return extract_text(io.BytesIO(surowe)).strip()


def zloz_z_czesci(cialo):
    """Tekst zlozony z czesci wskazanych w odpowiedzi 300 Multiple-Choice."""
    adresy = []
    for a in ODNOSNIK.findall(cialo.decode("utf-8", "replace")):
        a = html.unescape(a)
        if a not in adresy:
            adresy.append(a)
    czesci = []
    for a in adresy:
        try:
            _, tresc = zadanie(a, {"User-Agent": UA})
        except Exception:
            continue
        czesci.append(na_tekst(tresc))
    return "\n\n".join(c for c in czesci if c)


def dociagnij(celex):
    plik = sciezka(SKLAD, celex)
    if os.path.exists(plik) and os.path.getsize(plik) > 200:
        return celex, "juz"
    os.makedirs(os.path.dirname(plik), exist_ok=True)
    adres = REST + urllib.parse.quote(celex, safe="")
    tekst = ""
    powod = "brak"
    for format_ in ("application/xhtml+xml", "text/html", "application/pdf"):
        naglowki = {"User-Agent": UA, "Accept": format_, "Accept-Language": "pol"}
        try:
            kod, cialo = zadanie(adres, naglowki)
        except urllib.error.HTTPError as e:
            if e.code == 300:
                tekst = zloz_z_czesci(e.read())
                powod = "300-czesci"
                if len(tekst) >= 200:
                    break
            else:
                powod = f"{format_}:{e.code}"
            continue
        except Exception as e:
            powod = f"{format_}:{type(e).__name__}"
            time.sleep(3)
            continue
        if kod == 300:
            tekst = zloz_z_czesci(cialo)
            powod = "300-czesci"
        elif format_ == "application/pdf":
            tekst = z_pdf(cialo)
            powod = "pdf-wyciag"
        else:
            tekst = na_tekst(cialo)
            powod = format_
        if len(tekst) >= 200:
            break
        tekst = ""
    if len(tekst) < 200:
        return celex, "BEZ TRESCI " + powod
    tmp = f"{plik}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(tekst.replace("\x00", "") + "\n")
    os.replace(tmp, plik)
    return celex, powod


def main():
    wejscie = sys.argv[1]
    # Wykaz wynikowy nosi nazwe wejscia, wiec bieg nie nadpisuje wykazu cudzego
    # biegu. Poprzednia postac pisala zawsze do _bez-tresci-po-polsku.tsv i bieg
    # na czterech sygnaturach skasowal wykaz 7 296 sygnatur sektorow 0-3.
    wyjscie = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        WYKAZY, "_bez-tresci-" + os.path.basename(wejscie).lstrip("_"))
    if os.path.abspath(wyjscie) == os.path.abspath(wejscie):
        sys.exit("wykaz wynikowy nie moze byc wykazem wejsciowym")
    celexy = sorted({w.split("\t")[0].strip() for w in open(wejscie)
                     if w.strip()})
    print(f"do dociagu: {len(celexy)}   wykaz wynikowy: {wyjscie}", flush=True)
    odzyskane = bez = juz = 0
    with open(wyjscie, "w") as bl, ThreadPoolExecutor(8) as pula:
        for i, (celex, powod) in enumerate(pula.map(dociagnij, celexy), 1):
            if powod == "juz":
                juz += 1
            elif powod.startswith("BEZ TRESCI"):
                bez += 1
                bl.write(f"{celex}\t{powod}\n")
            else:
                odzyskane += 1
            if i % 500 == 0:
                print(f"  {i}/{len(celexy)}  odzyskanych {odzyskane}  "
                      f"bez tresci {bez}", flush=True)
    print(f"KONIEC odzyskanych {odzyskane}  juz bylo {juz}  "
          f"bez tresci po polsku {bez}", flush=True)


if __name__ == "__main__":
    main()

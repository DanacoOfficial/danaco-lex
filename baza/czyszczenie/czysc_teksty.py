"""Usuwa smieci drukarskie z plikow tekstowych aktow prawnych (wynik pdftotext).

Zasady: pierwszy naglowek i metryka aktu zostaja nietkniete; usuwane sa wylacznie
powtarzalne naglowki stron, stopki z numerem strony i pozycji, znaki podzialu strony,
adnotacje "Strona N z N" oraz techniczny blok podpisu elektronicznego.
"""
import os
import re
import sys

RE_NAGLOWEK = re.compile(r"^\f?\s*Dziennik\s+Urzędowy\s+Województwa\s+\S")
RE_NR_STRONY = re.compile(r"^\s*[–—-]\s*\d+\s*[–—-]\s*$")
RE_POZ = re.compile(r"^\s*Poz\.\s*\d+\s*$")
RE_STRONA_Z = re.compile(r"^\s*(?:\S{1,12}\s+)?Strona\s+\d+\s+z\s+\d+\s*\f?\s*$")
RE_PODPIS = re.compile(r"(Elektronicznie\s+podpisany\s+przez:|Podpisany\s+przez:)")
RE_DATA = re.compile(r"^\s*Data:\s*\d{2,4}[.\-]\d{2}[.\-]\d{2,4}\s+\d{1,2}:\d{2}")


def czysc(tekst):
    wiersze = tekst.split("\n")
    wynik = []
    wzorce = set()
    i = 0
    n = len(wiersze)
    while i < n:
        w = wiersze[i]

        if RE_NAGLOWEK.match(w):
            wzorce.add("naglowek-strony")
            i += 1
            j = i
            ostatni = i
            while j < n and j - i < 4:
                s = wiersze[j]
                if not s.strip():
                    j += 1
                    continue
                if RE_NR_STRONY.match(s) or RE_POZ.match(s):
                    j += 1
                    ostatni = j
                    wzorce.add("stopka-strony")
                    continue
                break
            i = ostatni if ostatni > i else i
            continue

        if RE_STRONA_Z.match(w):
            wzorce.add("strona-z")
            i += 1
            continue

        m = RE_PODPIS.search(w)
        if m:
            wzorce.add("podpis-elektroniczny")
            lewa = w[: m.start()].rstrip()
            # blok podpisu: nazwisko i wiersz Data w najblizszych trzech wierszach
            j = i + 1
            koniec = i
            while j < n and j - i <= 3:
                s = wiersze[j]
                if RE_DATA.match(s):
                    koniec = j
                    break
                if not s.strip() or len(s.strip()) <= 60:
                    j += 1
                    continue
                break
            if lewa:
                wynik.append(lewa)
            i = koniec + 1 if koniec > i else i + 1
            continue

        if RE_DATA.match(w):
            wzorce.add("podpis-elektroniczny")
            i += 1
            continue

        if "\f" in w:
            wzorce.add("podzial-strony")
            w = w.replace("\f", "")
            if not w.strip():
                i += 1
                continue

        wynik.append(w)
        i += 1

    # zwiniecie nadmiarowych pustych wierszy powstalych po usunieciu stron
    scalone = []
    puste = 0
    for w in wynik:
        if w.strip():
            puste = 0
            scalone.append(w)
        else:
            puste += 1
            if puste <= 2:
                scalone.append(w)
    while scalone and not scalone[-1].strip():
        scalone.pop()
    return "\n".join(scalone) + "\n", sorted(wzorce)


def przetworz(sciezka, zapis=True):
    try:
        with open(sciezka, "r", encoding="utf-8", errors="surrogateescape") as f:
            oryg = f.read()
    except OSError as e:
        return (sciezka, 0, 0, 0.0, "", "blad-odczytu:%s" % e)
    przed = len(oryg)
    nowy, wzorce = czysc(oryg)
    po = len(nowy)
    if przed == 0:
        return (sciezka, 0, 0, 0.0, "", "pusty-wejsciowy")
    proc = 100.0 * (przed - po) / przed
    if po == 0 or proc > 25.0:
        return (sciezka, przed, po, proc, ",".join(wzorce), "przeglad")
    if zapis and po != przed:
        tmp = sciezka + ".oczyszczony"
        with open(tmp, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(nowy)
        os.replace(tmp, sciezka)
    return (sciezka, przed, po, proc, ",".join(wzorce), "ok")


def main():
    zapis = "--sucho" not in sys.argv
    for linia in sys.stdin:
        sciezka = linia.rstrip("\n")
        if not sciezka:
            continue
        r = przetworz(sciezka, zapis)
        sys.stdout.write("%s\t%d\t%d\t%.2f\t%s\t%s\n" % r)


if __name__ == "__main__":
    main()

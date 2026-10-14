#!/usr/bin/env python3
"""Seria spolecznosciowa „jeden przepis dziennie".

Z jednego pliku danych (dane/przepisy-seria.json) wytwarza komplet postow
w dwoch formatach: kwadrat 1080 x 1080 i pion 1080 x 1920. Redakcja sklada
serie bez udzialu projektanta — podmienia tresc w pliku danych i uruchamia
skrypt.

Lamanie wierszy liczone jest z rzeczywistych szerokosci glifow kroju,
nie szacowane — dlatego napis nigdy nie wychodzi poza pole bezpieczne.
"""
import json
import os
import re

import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nosniki as N  # noqa: E402  (wspolne funkcje: kontur, sygnet, svg, barwy)

KAT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DANE = os.path.join(KAT, "dane", "przepisy-seria.json")
WYJSCIE = os.path.join(KAT, "wyjscie", "seria-social")

POLE = {"kwadrat": 80.0, "pion": 90.0}


def lam(tekst, krój, stopien, szerokosc_pola):
    """Lamie tekst na wiersze wg rzeczywistej szerokosci glifow."""
    slowa, wiersze, biezacy = tekst.split(), [], ""
    for slowo in slowa:
        proba = (biezacy + " " + slowo).strip()
        if N.szerokosc(krój, proba, stopien) <= szerokosc_pola:
            biezacy = proba
        else:
            if biezacy:
                wiersze.append(biezacy)
            biezacy = slowo
    if biezacy:
        wiersze.append(biezacy)
    return wiersze


def stopka(t, x, y, bok, na_ciemnym, adres):
    t.append(N.znak_poziomy(x, y, bok, na_ciemnym=na_ciemnym))
    barwa = N.KREM if na_ciemnym else N.B["text-secondary"]
    t.append(N.kontur("plexmono-400", adres, bok * 0.34, x, y + bok * 2.0, barwa)[0])


def post_kwadrat(poz, nr):
    W = H = 1080.0
    m = POLE["kwadrat"]
    t = ['<rect width="{0}" height="{0}" fill="{1}"/>'.format(W, N.KAFEL)]
    t.append(N.kontur("plexmono-400", poz["oznaczenie"], 30, m, 128, N.ZLOTO_JASNE)[0])
    etykieta = "{} · OD {}".format(poz["stan"].upper(), poz["od"])
    t.append(N.kontur("jakarta-600", etykieta, 19, m, 172, N.ZIELEN_JASNA, swiatlo=0.06)[0])

    stopien = 72
    wiersze = lam("„" + poz["tresc"] + "”", "cormorant-700", stopien, W - 2 * m)
    while len(wiersze) > 6 and stopien > 46:
        stopien -= 4
        wiersze = lam("„" + poz["tresc"] + "”", "cormorant-700", stopien, W - 2 * m)
    gora = 330 + max(0, (5 - len(wiersze))) * 26
    for i, w in enumerate(wiersze):
        t.append(N.kontur("cormorant-700", w, stopien, m, gora + i * (stopien * 1.30), N.KREM)[0])

    t.append('<rect x="{:.0f}" y="880" width="260" height="4" fill="{}"/>'.format(m, N.ZLOTO))
    stopka(t, m, 930, 70, True, "danaco-lex.pl")
    t.append(N.kontur("plexmono-400", "{:02d}/30".format(nr), 22, W - m - 60, 1040, N.B["text-light-muted"])[0])
    return N.svg(W, H, "".join(t), N.KAFEL, "px")


def post_pion(poz, nr):
    W, H = 1080.0, 1920.0
    m = POLE["pion"]
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, N.B["bg-page"])]
    t.append(N.kontur("plexmono-400", poz["oznaczenie"], 30, m, 320, N.B["brand-gold-darker"])[0])

    stopien = 84
    wiersze = lam("„" + poz["tresc"] + "”", "cormorant-700", stopien, W - 2 * m)
    while len(wiersze) > 7 and stopien > 54:
        stopien -= 4
        wiersze = lam("„" + poz["tresc"] + "”", "cormorant-700", stopien, W - 2 * m)
    # blok cytatu wysrodkowany w polu miedzy oznaczeniem a linia zlota
    interlinia = stopien * 1.28
    wysokosc = interlinia * len(wiersze)
    gora = 420 + max(0.0, (640 - wysokosc) / 2) + stopien
    for i, w in enumerate(wiersze):
        t.append(N.kontur("cormorant-700", w, stopien, m, gora + i * interlinia, N.ZIELEN_CIEMNA)[0])

    t.append('<rect x="{:.0f}" y="1150" width="300" height="4" fill="{}"/>'.format(m, N.B["brand-gold-dark"]))
    t.append(N.kontur("jakarta-600", "{} · stan na {}".format(poz["akt"], poz["od"]),
                      28, m, 1230, N.B["text-muted"])[0])
    stopka(t, m, 1660, 80, False, "danaco-lex.pl · dostęp bezpłatny")
    t.append(N.kontur("plexmono-400", "{:02d}/30".format(nr), 24, W - m - 66, 1860, N.B["text-muted"])[0])
    return N.svg(W, H, "".join(t), N.B["bg-page"], "px")


# Nazwy plikow produkcyjnych musza byc ASCII: oznaczenia przepisow niosa indeksy
# gorne (art. 385(1), art. 505(37)), ktore w nazwie pliku sa klopotliwe na kazdym
# systemie plikow i w kazdym narzedziu do skladu. Indeks gorny zapisujemy cyfra
# zwykla po lacznikowym "idx".
INDEKSY_GORNE = {"\u00b9": "1", "\u00b2": "2", "\u00b3": "3", "\u2070": "0",
                 "\u2074": "4", "\u2075": "5", "\u2076": "6", "\u2077": "7",
                 "\u2078": "8", "\u2079": "9"}


def nazwa_pliku(oznaczenie):
    """Oznaczenie przepisu -> bezpieczna nazwa pliku (ASCII, male litery, lacznik)."""
    t = oznaczenie
    idx = ""
    for znak, cyfra in INDEKSY_GORNE.items():
        if znak in t:
            idx += cyfra
            t = t.replace(znak, "")
    t = t.replace("\u00a7", "par").replace(".", "").replace(" ", "-").lower()
    for a, b in (("\u0105", "a"), ("\u0107", "c"), ("\u0119", "e"), ("\u0142", "l"),
                 ("\u0144", "n"), ("\u00f3", "o"), ("\u015b", "s"),
                 ("\u017a", "z"), ("\u017c", "z")):
        t = t.replace(a, b)
    t = re.sub(r"[^a-z0-9-]", "", t)
    t = re.sub(r"-+", "-", t).strip("-")
    if idx:
        czesci = t.split("-")
        # indeks doklejamy do pierwszego czlonu liczbowego (numeru artykulu)
        for i, c in enumerate(czesci):
            if c.isdigit():
                czesci[i] = c + "idx" + idx
                break
        t = "-".join(czesci)
    return t


def main():
    with open(DANE, encoding="utf-8") as f:
        dane = json.load(f)
    os.makedirs(WYJSCIE, exist_ok=True)
    try:
        import cairosvg
    except ImportError:
        cairosvg = None

    wykaz = []
    for nr, poz in enumerate(dane["pozycje"], 1):
        klucz = "{:02d}-{}".format(nr, nazwa_pliku(poz["oznaczenie"]))
        for nazwa_formatu, tresc in (("kwadrat", post_kwadrat(poz, nr)),
                                     ("pion", post_pion(poz, nr))):
            plik = os.path.join(WYJSCIE, "{}-{}.svg".format(klucz, nazwa_formatu))
            with open(plik, "w", encoding="utf-8") as f:
                f.write(tresc)
            if cairosvg is not None:
                cairosvg.svg2png(url=plik, write_to=plik[:-4] + ".png", output_width=540)
        wykaz.append({"nr": nr, "oznaczenie": poz["oznaczenie"], "klucz": klucz})

    with open(os.path.join(WYJSCIE, "WYKAZ.json"), "w", encoding="utf-8") as f:
        json.dump({"seria": dane["seria"], "uwaga": dane["uwaga"], "pozycje": wykaz},
                  f, ensure_ascii=False, indent=2)
    print("postow: {} × 2 formaty = {} plikow SVG".format(len(wykaz), len(wykaz) * 2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

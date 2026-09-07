#!/usr/bin/env python3
"""Sygnal otwierajacy i zamykajacy materialy wideo Danaco LEX.

Trzysekundowa sekwencja: rama rysuje sie jedna linia od lewego gornego naroznika,
litery pojawiaja sie kolejno, na koncu wchodzi napis. Bez obrotu i bez skalowania —
ruch wylacznie po sciezce ramy. Widz oglada, jak znak jest zbudowany.

Wyjscia:
  wyjscie/sygnal/sygnal-1920x1080.svg   — animacja SMIL, tekst w konturach
  wyjscie/sygnal/klatka-NN.png          — 8 klatek kluczowych do montazu
  wyjscie/sygnal/podglad.html           — podglad w przegladarce
"""
import os

import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nosniki as N  # noqa: E402

KAT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WYJSCIE = os.path.join(KAT, "wyjscie", "sygnal")

W, H = 1920.0, 1080.0
BOK = 260.0                      # bok sygnetu w kadrze
CZAS = 3.0                       # sekundy
RAMA_D = ("M 11 8 H 53 A 3 3 0 0 1 56 11 V 53 A 3 3 0 0 1 53 56 H 11 "
          "A 3 3 0 0 1 8 53 V 11 A 3 3 0 0 1 11 8 Z")
DLUGOSC_RAMY = 186.0             # dlugosc sciezki ramy w jednostkach siatki (obwod ~4×46,5)

# fazy sekwencji (sekundy od poczatku)
FAZY = {"rama": (0.00, 1.20), "l": (1.10, 1.35), "e": (1.30, 1.55),
        "x": (1.50, 1.75), "napis": (1.80, 2.30), "spokoj": (2.30, 3.00)}


def glify(x, y, bok, postep=None):
    """Trzy glify monogramu jako osobne grupy — kazdy z wlasnym wejsciem.
    Wspolrzedne bierze z nosniki.glify_monogramu(), zeby sygnal wideo i pliki
    statyczne nie mogly sie rozjechac (patrz kontrola-znaku.py, etap wspolzrodla)."""
    czesci = []
    barwy = (N.ZLOTO, N.KREM, N.KREM)
    for nazwa, d in N.glify_monogramu(bok, barwy):
        d = '<g transform="translate({:.3f} {:.3f})">{}</g>'.format(x, y, d)
        krycie = "0"
        if postep is not None:
            a, b = FAZY[nazwa]
            krycie = "1" if postep >= b else ("0" if postep <= a else
                                              "{:.3f}".format((postep - a) / (b - a)))
        anim = ("" if postep is not None else
                '<animate attributeName="opacity" values="0;0;1;1" '
                'keyTimes="0;{:.3f};{:.3f};1" dur="{}s" fill="freeze"/>'.format(
                    FAZY[nazwa][0] / CZAS, FAZY[nazwa][1] / CZAS, CZAS))
        czesci.append('<g opacity="{}">{}{}</g>'.format(krycie, d, anim))
    return "".join(czesci)


def napis(x, y, bok, postep=None):
    s = bok / 64.0
    stopien = 44 * s
    d1, w1 = N.kontur("cormorant-700", "Danaco ", stopien, x, y, N.ZIELEN_JASNA)
    d2, _ = N.kontur("cormorant-700", "LEX", stopien, x + w1, y, N.ZLOTO)
    a, b = FAZY["napis"]
    if postep is not None:
        krycie = "1" if postep >= b else ("0" if postep <= a else
                                          "{:.3f}".format((postep - a) / (b - a)))
        przes = 0.0 if postep >= b else (18.0 if postep <= a else
                                         18.0 * (1 - (postep - a) / (b - a)))
        return '<g opacity="{}" transform="translate({:.2f} 0)">{}{}</g>'.format(
            krycie, przes, d1, d2)
    return ('<g opacity="0" transform="translate(18 0)">{}{}'
            '<animate attributeName="opacity" values="0;0;1" keyTimes="0;{:.3f};{:.3f}" '
            'dur="{}s" fill="freeze"/>'
            '<animateTransform attributeName="transform" type="translate" '
            'values="18 0;18 0;0 0" keyTimes="0;{:.3f};{:.3f}" dur="{}s" fill="freeze"/>'
            '</g>').format(d1, d2, a / CZAS, b / CZAS, CZAS, a / CZAS, b / CZAS, CZAS)


def kadr(postep=None):
    """postep=None → animacja SMIL; postep=sekunda → klatka statyczna."""
    x = (W - BOK) / 2 - 300
    y = (H - BOK) / 2
    s = BOK / 64.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, N.KAFEL)]

    if postep is None:
        rysowanie = ('<animate attributeName="stroke-dashoffset" from="{0:.1f}" to="0" '
                     'dur="{1}s" keyTimes="0;{2:.3f};1" values="{0:.1f};0;0" '
                     'fill="freeze"/>').format(DLUGOSC_RAMY, CZAS, FAZY["rama"][1] / CZAS)
        offset = DLUGOSC_RAMY
    else:
        a, b = FAZY["rama"]
        udzial = 1.0 if postep >= b else (0.0 if postep <= a else (postep - a) / (b - a))
        offset = DLUGOSC_RAMY * (1 - udzial)
        rysowanie = ""

    t.append('<g transform="translate({:.2f} {:.2f}) scale({:.6f})">'
             '<path d="{}" fill="none" stroke="{}" stroke-width="2.2" stroke-linecap="round" '
             'stroke-linejoin="round" stroke-dasharray="{:.1f}" stroke-dashoffset="{:.2f}">{}</path></g>'
             .format(x, y, s, RAMA_D, N.ZLOTO, DLUGOSC_RAMY, offset, rysowanie))
    t.append(glify(x, y, BOK, postep))
    t.append(napis(x + 78 * s, y + 44 * s, BOK, postep))
    return N.svg(W, H, "".join(t), N.KAFEL, "px")


def main():
    os.makedirs(WYJSCIE, exist_ok=True)
    with open(os.path.join(WYJSCIE, "sygnal-1920x1080.svg"), "w", encoding="utf-8") as f:
        f.write(kadr(None))

    try:
        import cairosvg
    except ImportError:
        cairosvg = None

    klatki = [0.15, 0.55, 0.95, 1.25, 1.45, 1.70, 2.05, 2.60]
    for i, sekunda in enumerate(klatki, 1):
        plik = os.path.join(WYJSCIE, "klatka-{:02d}.svg".format(i))
        with open(plik, "w", encoding="utf-8") as f:
            f.write(kadr(sekunda))
        if cairosvg is not None:
            cairosvg.svg2png(url=plik, write_to=plik[:-4] + ".png", output_width=960)

    podglad = """<!doctype html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sygnał wideo Danaco LEX</title>
<style>
body{{margin:0;background:#0C1F14;color:#F3F1EB;font-family:system-ui,sans-serif;
  display:grid;place-items:center;min-height:100vh;gap:22px;padding:32px}}
img{{width:min(100%,860px);border-radius:12px;display:block}}
.klatki{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;width:min(100%,860px)}}
.klatki img{{width:100%;border-radius:6px}}
p{{font-family:ui-monospace,monospace;font-size:12px;color:rgba(243,241,235,.55);margin:0;text-align:center}}
</style></head><body>
<img src="sygnal-1920x1080.svg" alt="Sygnał otwierający Danaco LEX">
<p>3 s · rama rysuje się jedną linią · litery kolejno · napis na końcu · bez obrotu i skalowania</p>
<div class="klatki">{klatki}</div>
<p>osiem klatek kluczowych do montażu</p>
</body></html>
"""
    kl = "".join('<img src="klatka-{:02d}.png" alt="klatka {}">'.format(i, i)
                 for i in range(1, len(klatki) + 1))
    with open(os.path.join(WYJSCIE, "podglad.html"), "w", encoding="utf-8") as f:
        f.write(podglad.format(klatki=kl))

    print("sygnal: 1 plik animowany + {} klatek kluczowych".format(len(klatki)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

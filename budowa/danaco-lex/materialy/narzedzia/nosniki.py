#!/usr/bin/env python3
"""Generator plikow produkcyjnych nosnikow Danaco LEX.

Wytwarza SVG (tekst zamieniony na kontury), PDF i PNG dla kompletu formatow
reklamowych i identyfikacyjnych. Wymiary, spady i pola bezpieczne pochodzia
z tablicy FORMATY; barwy z tokenow (materialy/narzedzia/barwy.json nie
istnieje - barwy sa wczytywane bezposrednio ze zrodla tokenow).

Tekst jest konturem, nie odwolaniem do kroju: pliki otwieraja sie identycznie
na kazdym stanowisku, bez instalacji krojow.
"""
import json
import os


from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen

KAT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KROJE = os.path.join(KAT, "kroje")
WYJSCIE = os.path.join(KAT, "wyjscie")
TOKENY = os.path.abspath(os.path.join(KAT, "..", "design", "system", "zrodlo", "tokeny.json"))

with open(TOKENY, encoding="utf-8") as f:
    _t = json.load(f)["kolor"]
B = {k: v["$value"] for k, v in _t.items()}

KAFEL = B["brand-900"]
ZLOTO = B["brand-gold"]
ZLOTO_JASNE = B["brand-gold-hover"]
ZLOTO_NA_JASNYM = B["brand-gold-dark"]   # 4,20 : 1 na kremie, 4,74 : 1 na bieli
KREM = B["text-light"].upper()
ZIELEN_JASNA = B["brand-400"]
ZIELEN_CIEMNA = B["brand-700"]

_fonty = {}


def font(nazwa):
    if nazwa not in _fonty:
        sciezka = os.path.join(KROJE, nazwa + ".ttf")
        if not os.path.exists(sciezka):
            raise SystemExit(
                "Brak kroju {}.\nUruchom najpierw: python3 narzedzia/pobierz-kroje.py"
                .format(os.path.relpath(sciezka, os.path.dirname(KROJE))))
        _fonty[nazwa] = TTFont(sciezka)
    return _fonty[nazwa]


def lewy_odstep(nazwa, tekst, stopien):
    """Lewy odstep boczny pierwszego glifu w jednostkach dokumentu.

    Ksiega znaku podaje LEWE KRAWEDZIE INKU, nie punkty poczatkowe glifow
    (sprawdzian: 33,89 + szerokosc inku litery x = 46,15, czyli prawa krawedz
    bloku z rozdz. 2.4). Ta funkcja pozwala ustawic tekst wedlug krawedzi.
    """
    if not tekst:
        return 0.0
    tt = font(nazwa)
    cmap = tt.getBestCmap()
    glify = tt.getGlyphSet()
    nazwa_glifu = cmap.get(ord(tekst[0]))
    if nazwa_glifu is None:
        return 0.0
    pioro = BoundsPen(glify)
    glify[nazwa_glifu].draw(pioro)
    if pioro.bounds is None:
        return 0.0
    return pioro.bounds[0] * (stopien / tt["head"].unitsPerEm)


def kontur(nazwa, tekst, stopien, x, y, barwa, swiatlo=0.0, wysrodkuj=False):
    """Zwraca fragment SVG: tekst jako kontury, linia bazowa w punkcie (x, y)."""
    tt = font(nazwa)
    upem = tt["head"].unitsPerEm
    skala = stopien / upem
    glify = tt.getGlyphSet()
    cmap = tt.getBestCmap()
    hmtx = tt["hmtx"]

    pozycje, kursor = [], 0.0
    for znak in tekst:
        nazwa_glifu = cmap.get(ord(znak))
        if nazwa_glifu is None:
            kursor += stopien * 0.35
            continue
        adv = hmtx[nazwa_glifu][0] * skala
        pozycje.append((nazwa_glifu, kursor))
        kursor += adv + swiatlo * stopien
    szer = kursor - (swiatlo * stopien if tekst else 0)

    x0 = x - szer / 2 if wysrodkuj else x
    czesci = []
    for nazwa_glifu, dx in pozycje:
        pen = SVGPathPen(glify)
        glify[nazwa_glifu].draw(pen)
        d = pen.getCommands()
        if not d:
            continue
        czesci.append('<path d="{}" fill="{}" transform="translate({:.3f} {:.3f}) '
                      'scale({:.6f} {:.6f})"/>'.format(d, barwa, x0 + dx, y, skala, -skala))
    # Grupa oznaczona jako tresc. Regula pol bezpiecznych (SPECYFIKACJA, rozdz. 3)
    # dotyczy tresci, a nie tla ani motywu graficznego — a po zamianie tekstu na
    # kontury nic w pliku tych dwoch rzeczy nie odroznia. Bez tego znacznika reguly
    # nie da sie sprawdzic, a reguly niesprawdzalne sa tymi, ktore sie lamie.
    return ('<g data-rola="tresc">' + "".join(czesci) + "</g>") if czesci else "", szer


def szerokosc(nazwa, tekst, stopien, swiatlo=0.0):
    return kontur(nazwa, tekst, stopien, 0, 0, "#000", swiatlo)[1]


def sygnet(x, y, bok, barwa_liter=KREM, barwa_ramy=ZLOTO, kafel=False,
           barwa_kafla=KAFEL, promien_pelny=False):
    """Sygnet: rama i monogram lex, bez kafla (wariant podstawowy).

    Kafel wystepuje wylacznie tam, gdzie wymaga go nosnik maskujacy narozniki
    (ikona aplikacji, awatar) — wtedy kafel=True.
    """
    s = bok / 64.0
    r = 0 if promien_pelny else 14 * s
    czesci = ['<g transform="translate({:.3f} {:.3f})">'.format(x, y)]
    if kafel:
        czesci.append('<rect width="{0:.3f}" height="{0:.3f}" rx="{1:.3f}" fill="{2}"/>'.format(
            bok, r, barwa_kafla))
    czesci += ['<path d="M 11 8 H 53 A 3 3 0 0 1 56 11 V 53 A 3 3 0 0 1 53 56 H 11 '
              'A 3 3 0 0 1 8 53 V 11 A 3 3 0 0 1 11 8 Z" fill="none" stroke="{}" '
              'stroke-width="2.2" stroke-linejoin="round" transform="scale({:.6f})"/>'.format(barwa_ramy, s)]
    # Monogram wg ksiegi znaku, rozdz. 2.4 — wspolrzedne w glify_monogramu().
    for _, d in glify_monogramu(bok, (barwa_ramy, barwa_liter, barwa_liter)):
        czesci.append(d)
    czesci.append("</g>")
    return "".join(czesci)


# Jedyne miejsce w calym pakiecie, w ktorym wystepuja wspolrzedne monogramu
# z ksiegi znaku (rozdz. 2.4). Kazde narzedzie, ktore rysuje monogram, musi
# przejsc przez te funkcje — kontrola znaku sprawdza, ze zadna inna nie ma
# tych liczb wpisanych wprost.
KRAWEDZIE_MONOGRAMU = (("l", 17.84), ("e", 23.97), ("x", 33.89))
LINIA_BAZOWA = 41.98
SKALA_GLIFU = 0.028


def glify_monogramu(bok, barwy, kroj="cormorant-700"):
    """Trzy glify monogramu jako lista (nazwa, sciezka) — w ukladzie sygnetu 64x64
    przeskalowanym do `bok`. `barwy` to trojka barw w kolejnosci l, e, x."""
    s = bok / 64.0
    tt = font(kroj)
    upem = tt["head"].unitsPerEm
    stopien = SKALA_GLIFU * upem * s
    glify = tt.getGlyphSet()
    cmap = tt.getBestCmap()
    wynik = []
    for (glif, krawedz), barwa in zip(KRAWEDZIE_MONOGRAMU, barwy):
        # Wspolrzedne ksiegi to LEWE KRAWEDZIE INKU, nie punkty poczatkowe glifow.
        # Sprawdzian: 33,89 + szerokosc inku litery x = 46,15 — prawa krawedz bloku
        # podana w ksiedze. Dlatego od wspolrzednej odejmuje sie lewy odstep boczny.
        pioro = BoundsPen(glify)
        glify[cmap[ord(glif)]].draw(pioro)
        lsb = pioro.bounds[0] * (stopien / upem)
        d, _ = kontur(kroj, glif, stopien, (krawedz * s) - lsb, LINIA_BAZOWA * s, barwa)
        wynik.append((glif, d))
    return wynik


# Data wytworzenia wpisywana do kazdego PDF-a. Bez tego cairo wpisuje czas
# biezacy i dwa przebiegi generatora daja rozne bajty przy identycznej tresci,
# przez co nie da sie sprawdzic warunku 1.4 protokolu odbioru (odtwarzalnosc).
DATA_PDF = "D:20260903000000Z"


def pdf_odtwarzalny(sciezka):
    """Zamraza date i identyfikator PDF-a. Cairo czyta SOURCE_DATE_EPOCH przy
    starcie procesu, wiec ustawienie zmiennej z Pythona nic nie daje — date
    trzeba nadpisac po wytworzeniu pliku."""
    try:
        import pikepdf
    except ImportError:
        return False
    with pikepdf.open(sciezka, allow_overwriting_input=True) as pdf:
        pdf.docinfo["/CreationDate"] = DATA_PDF
        pdf.docinfo["/ModDate"] = DATA_PDF
        if "/Metadata" in pdf.Root:
            del pdf.Root["/Metadata"]
        pdf.save(sciezka, deterministic_id=True)
    return True


def svg(szer, wys, tresc, tlo=KAFEL, jednostka="", spad=0.0):
    """Sklada dokument SVG. Wymiary w jednostkach uzytkownika; spad dodawany na zewnatrz."""
    pelna_szer, pelna_wys = szer + 2 * spad, wys + 2 * spad
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<svg xmlns="http://www.w3.org/2000/svg" width="{0:.3f}{4}" height="{1:.3f}{4}" '
            'viewBox="{5:.3f} {5:.3f} {0:.3f} {1:.3f}">\n'
            '<rect x="{6:.3f}" y="{6:.3f}" width="{0:.3f}" height="{1:.3f}" fill="{3}"/>\n'
            '{2}\n</svg>\n').format(pelna_szer, pelna_wys, tresc, tlo, jednostka,
                                    -spad, -spad)


# ------------------------------------------------------------------ nosniki
def billboard():
    """6000 x 3000 mm, oglądany z 30-60 m; zdanie do pieciu slow, bez kroju danych."""
    W, H = 6000.0, 3000.0
    m = W * 0.05
    t = []
    t.append('<rect width="{}" height="{}" fill="{}"/>'.format(W, H, KAFEL))
    t.append(kontur("cormorant-700", "Całe prawo.", 620, m, 1180, KREM)[0])
    t.append(kontur("cormorant-700", "Za darmo.", 620, m, 1820, ZLOTO_JASNE)[0])
    t.append('<rect x="{:.1f}" y="2010" width="1560" height="30" fill="{}"/>'.format(m, ZLOTO))
    t.append(kontur("jakarta-700", "danaco-lex.pl", 200, m, 2360, KREM)[0])
    t.append(sygnet(W - m - 460, H - m - 460, 460))
    return "billboard-6000x3000", svg(W, H, "".join(t), KAFEL, "mm", spad=30)


def citylight():
    """1200 x 1800 mm, kontakt kilkudziesieciosekundowy - wykaz przepisow wraca."""
    W, H = 1200.0, 1800.0
    m = 100.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, KAFEL)]
    t.append(kontur("cormorant-700", "Wiesz,", 190, m, 330, KREM)[0])
    t.append(kontur("cormorant-700", "co ci wolno?", 190, m, 520, KREM)[0])
    t.append('<rect x="{:.1f}" y="600" width="440" height="14" fill="{}"/>'.format(m, ZLOTO))
    wykaz = ["art. 118 KC — przedawnienie", "art. 30 KP — wypowiedzenie",
             "art. 560 KC — rękojmia", "art. 682 KC — najem",
             "art. 991 KC — zachowek", "art. 27 KRO — alimenty",
             "art. 415 KC — odszkodowanie"]
    for i, w in enumerate(wykaz):
        t.append(kontur("plexmono-400", w, 44, m, 760 + i * 82, KREM)[0])
    t.append(sygnet(m, H - m - 190, 150))
    t.append(kontur("cormorant-700", "Danaco ", 96, m + 190, H - m - 90, ZIELEN_JASNA)[0])
    przesun = szerokosc("cormorant-700", "Danaco ", 96)
    t.append(kontur("cormorant-700", "LEX", 96, m + 190 + przesun, H - m - 90, ZLOTO)[0])
    t.append(kontur("jakarta-600", "danaco-lex.pl · bezpłatnie", 40, m + 190, H - m - 30, KREM)[0])
    return "citylight-1200x1800", svg(W, H, "".join(t), KAFEL, "mm", spad=10)


def baner(nazwa, W, H, uklad):
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, KAFEL)]
    if uklad == "prostokat":
        t.append(kontur("cormorant-700", "Całe prawo.", 42, 22, 60, KREM)[0])
        t.append(kontur("cormorant-700", "Za darmo.", 42, 22, 104, ZLOTO_JASNE)[0])
        t.append('<rect x="22" y="128" width="86" height="3" fill="{}"/>'.format(ZLOTO))
        t.append(kontur("plexmono-400", "danaco-lex.pl", 17, 22, 168, KREM)[0])
        t.append(sygnet(W - 22 - 54, H - 22 - 54, 54))
    elif uklad == "pas":
        # Jeden uklad na dwie szerokosci: 728 i 320 px. Przy 320 zdanie w stopniu 34
        # ma 306 px i konczy sie na 382 — czyli 62 px za krawedzia nosnika. Nie bylo
        # tego widac, bo raster obcina wszystko poza polem; kontrola pol to wykryla.
        waski = W < 480
        if waski:
            # 320 x 100 px: caly baner jest polem klikalnym, wiec przycisk tylko
            # zabiera miejsce i wchodzi w zdanie. Zamiast niego dwa wiersze tekstu
            # i pasek zlota jako sygnal dzialania.
            t.append(sygnet(16, (H - 40) / 2, 40))
            t.append(kontur("cormorant-700", "Całe prawo.", 26, 68, 44, KREM)[0])
            t.append(kontur("cormorant-700", "Za darmo.", 26, 68, 74, ZLOTO_JASNE)[0])
            t.append('<rect x="{}" y="{}" width="4" height="52" fill="{}"/>'.format(
                W - 20, (H - 52) / 2, ZLOTO))
        else:
            t.append(sygnet(16, (H - 44) / 2, 44))
            szer_btn = 160
            t.append(kontur("cormorant-700", "Całe prawo. Za darmo.", 34, 76,
                            H / 2 + 11, KREM)[0])
            t.append('<rect x="{}" y="{}" width="{}" height="34" rx="8" fill="{}"/>'.format(
                W - szer_btn - 16, (H - 34) / 2, szer_btn, 34, ZLOTO))
            t.append(kontur("jakarta-700", "Otwórz bazę", 15,
                            W - szer_btn / 2 - 16, H / 2 + 5, KAFEL, wysrodkuj=True)[0])
    else:  # wieza
        # Stopien 32, nie 34: przy 34 "jest jawny." ma 140 px i konczy sie na 156,
        # a pole bezpieczne wiezy siega do 148 (12 px od krawedzi, format ponizej 200 px).
        t.append(kontur("cormorant-700", "Przepis", 32, 16, 56, KREM)[0])
        t.append(kontur("cormorant-700", "jest jawny.", 32, 16, 92, ZLOTO_JASNE)[0])
        t.append('<rect x="16" y="112" width="70" height="3" fill="{}"/>'.format(ZLOTO))
        for i, w in enumerate(["art. 118 KC", "art. 30 KP", "art. 560 KC",
                               "art. 991 KC", "art. 415 KC"]):
            t.append(kontur("plexmono-400", w, 13, 16, 150 + i * 26, KREM)[0])
        # Adres pod sygnetem, nie obok: przy 12 px od x=70 konczyl sie na 163,6 —
        # poza nosnikiem szerokim na 160 px. Sygnet podniesiony, zeby adres mial
        # wlasny wiersz i nie nachodzil na ramke znaku.
        t.append(sygnet(16, H - 76, 44))
        t.append(kontur("plexmono-400", "danaco-lex.pl", 11, 16, H - 16, ZLOTO_JASNE)[0])
    return nazwa, svg(W, H, "".join(t), KAFEL, "px")


def wizytowka():
    """85 x 55 mm, spad 3 mm; awers zielony, znak przeznaczony do folii."""
    W, H = 85.0, 55.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, KAFEL)]
    t.append(sygnet(W / 2 - 9, 14, 18))
    sz_d = szerokosc("cormorant-700", "Danaco ", 7.4)
    sz_l = szerokosc("cormorant-700", "LEX", 7.4)
    x0 = W / 2 - (sz_d + sz_l) / 2
    t.append(kontur("cormorant-700", "Danaco ", 7.4, x0, 42, ZIELEN_JASNA)[0])
    t.append(kontur("cormorant-700", "LEX", 7.4, x0 + sz_d, 42, ZLOTO)[0])
    return "wizytowka-awers-85x55", svg(W, H, "".join(t), KAFEL, "mm", spad=3)


def wizytowka_rewers():
    W, H = 85.0, 55.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, B["bg-page"])]
    t.append(kontur("jakarta-600", "BAZA POLSKIEGO PRAWA", 2.6, 8, 12, B["brand-gold-darker"], swiatlo=0.16)[0])
    t.append(kontur("cormorant-700", "Imię Nazwisko", 6.4, 8, 30, ZIELEN_CIEMNA)[0])
    t.append(kontur("jakarta-600", "redakcja merytoryczna", 3.0, 8, 36, B["text-muted"])[0])
    # Blok adresowy podniesiony o 4 mm: linia na 50 mm schodzila 3,6 mm ponizej
    # pola bezpiecznego (55 - 8 = 47 mm), czyli 4,3 mm od linii ciecia.
    t.append(kontur("plexmono-400", "danaco-lex.pl", 2.8, 8, 42, B["text-secondary"])[0])
    t.append(kontur("plexmono-400", "redakcja@danaco-lex.pl", 2.8, 8, 46, B["text-secondary"])[0])
    return "wizytowka-rewers-85x55", svg(W, H, "".join(t), B["bg-page"], "mm", spad=3)


def okladka_udostepniania():
    W, H = 1200.0, 630.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, KAFEL)]
    t.append(sygnet(64, 150, 150))
    t.append(kontur("plexmono-400", "art. 118 KC", 26, 250, 196, ZLOTO_JASNE)[0])
    t.append(kontur("cormorant-700", "Przedawnienie roszczeń", 66, 250, 268, KREM)[0])
    t.append(kontur("cormorant-700", "Kodeks cywilny", 66, 250, 338, KREM)[0])
    t.append('<rect x="64" y="500" width="{}" height="2" fill="{}"/>'.format(W - 128, ZLOTO))
    t.append(kontur("plexmono-400", "danaco-lex.pl", 24, 64, 556, KREM)[0])
    etykieta = "obowiązujący od 2018-07-09"
    sz = szerokosc("jakarta-600", etykieta, 22)
    t.append(kontur("jakarta-600", etykieta, 22, W - 64 - sz, 556, ZIELEN_JASNA)[0])
    return "okladka-udostepniania-1200x630", svg(W, H, "".join(t), KAFEL, "px")


def rollup():
    """850 x 2000 mm; dolne 500 mm to strefa martwa - bez tresci."""
    W, H = 850.0, 2000.0
    m = 80.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, KAFEL)]
    # Stopien 144, nie 150: przy 150 zdanie "Całe prawo." ma 707,9 mm i wychodzi
    # 17,9 mm poza pole bezpieczne (850 - 2 x 80 = 690 mm). Kontrola pol to pokazuje.
    t.append(kontur("cormorant-700", "Całe prawo.", 144, m, 300, KREM)[0])
    t.append(kontur("cormorant-700", "Za darmo.", 144, m, 454, ZLOTO_JASNE)[0])
    t.append('<rect x="{:.1f}" y="540" width="330" height="12" fill="{}"/>'.format(m, ZLOTO))
    for i, w in enumerate(["akty prawne", "orzecznictwo", "komentarze",
                           "historia wersji od 1990", "bez konta i bez opłat"]):
        t.append(kontur("plexmono-400", w, 34, m, 680 + i * 64, KREM)[0])
    t.append(sygnet(m, 1080, 120))
    t.append(kontur("jakarta-600", "danaco-lex.pl", 40, m + 150, 1155, ZLOTO_JASNE)[0])
    return "rollup-850x2000", svg(W, H, "".join(t), KAFEL, "mm", spad=20)



def gilosz(cx, cy, R, ramiona, mimosrod, warstwy, barwa, splaszczenie=0.55, krycie_max=0.30):
    """Motyw giloszowy wg rozdz. 8 ksiegi marki — krzywa liczona, nie rysowana."""
    import math
    czesci = []
    for i in range(warstwy):
        t = i / warstwy
        r = R * (1 - t * 0.55)
        punkty = []
        a = 0.0
        while a <= 2 * math.pi + 0.01:
            m = r * (1 + mimosrod * math.cos(ramiona * a + t * 2 * math.pi))
            punkty.append("{:.2f},{:.2f}".format(
                cx + m * math.cos(a + t * 0.22),
                cy + m * math.sin(a + t * 0.22) * splaszczenie))
            a += 0.03
        alfa = 0.10 + (krycie_max - 0.10) * (1 - t)
        czesci.append('<polygon points="{}" fill="none" stroke="{}" stroke-width="{:.3f}" '
                      'stroke-opacity="{:.3f}"/>'.format(" ".join(punkty), barwa, R * 0.0015, alfa))
    return "".join(czesci)


def znak_poziomy(x, y, bok, na_ciemnym=True):
    """Uklad poziomy: sygnet + napis, odstep 14 j. wzgledem boku sygnetu."""
    s = bok / 64.0
    barwa_ramy = ZLOTO if na_ciemnym else ZLOTO_NA_JASNYM
    czesci = [sygnet(x, y, bok, KREM if na_ciemnym else ZIELEN_CIEMNA, barwa_ramy)]
    stopien = 44 * s
    barwa_danaco = ZIELEN_JASNA if na_ciemnym else ZIELEN_CIEMNA
    d1, w1 = kontur("cormorant-700", "Danaco ", stopien, x + 78 * s, y + 44 * s, barwa_danaco)
    d2, _ = kontur("cormorant-700", "LEX", stopien, x + 78 * s + w1, y + 44 * s, barwa_ramy)
    czesci += [d1, d2]
    return "".join(czesci)


def uklad_poziomy_deskryptor(bok=64.0, na_ciemnym=True):
    """Uklad poziomy z deskryptorem wg ksiegi znaku, rozdz. 3.2.

    Pole 285 x 64: sygnet 64 x 64 w lewym narozniku, napis w stopniu 40
    z linia bazowa y = 36, deskryptor w stopniu 10,5 z linia bazowa y = 54,
    lewa krawedz obu x = 79, swiatlo deskryptora 0,16 em.
    """
    s = bok / 64.0
    barwa_ramy = ZLOTO if na_ciemnym else ZLOTO_NA_JASNYM
    barwa_spolki = ZIELEN_JASNA if na_ciemnym else ZIELEN_CIEMNA
    barwa_deskryptora = KREM if na_ciemnym else ZIELEN_CIEMNA
    czesci = [sygnet(0, 0, bok, KREM if na_ciemnym else ZIELEN_CIEMNA, barwa_ramy)]
    # Wspolrzedne ksiegi to lewe krawedzie inku — patrz lewy_odstep().
    x_napisu = 79 * s - lewy_odstep("cormorant-700", "Danaco", 40 * s)
    x_deskryptora = 79.6 * s - lewy_odstep("jakarta-600", "B", 10.5 * s)
    d1, w1 = kontur("cormorant-700", "Danaco ", 40 * s, x_napisu, 36 * s, barwa_spolki)
    d2, _ = kontur("cormorant-700", "LEX", 40 * s, x_napisu + w1, 36 * s, barwa_ramy)
    d3, _ = kontur("jakarta-600", "BAZA POLSKIEGO PRAWA", 10.5 * s, x_deskryptora, 54 * s,
                   barwa_deskryptora, swiatlo=0.16)
    czesci += [d1, d2, d3]
    return "".join(czesci)


def logo_poziomy_deskryptor():
    """Plik odpowiadajacy znak/svg/logo-poziomy-deskryptor.svg."""
    return "logo-poziomy-deskryptor-285x64", svg(
        285.0, 64.0, uklad_poziomy_deskryptor(64.0, na_ciemnym=True), KAFEL, "px")


def social_kwadrat():
    """1080 x 1080 px — seria „jeden przepis dziennie”; szablon z polami do podmiany."""
    W = H = 1080.0
    t = ['<rect width="{0}" height="{0}" fill="{1}"/>'.format(W, KAFEL)]
    t.append(kontur("plexmono-400", "art. 118 KC", 30, 84, 128, ZLOTO_JASNE)[0])
    t.append(kontur("jakarta-600", "OBOWIĄZUJĄCY OD 2018-07-09", 20, 84, 172, ZIELEN_JASNA, swiatlo=0.06)[0])
    wiersze = ["„Termin przedawnienia",
               "wynosi sześć lat,",
               "a dla roszczeń związanych",
               "z działalnością gospodarczą",
               "— trzy lata.”"]
    for i, w in enumerate(wiersze):
        t.append(kontur("cormorant-700", w, 72, 84, 330 + i * 94, KREM)[0])
    t.append('<rect x="84" y="856" width="260" height="4" fill="{}"/>'.format(ZLOTO))
    # Blok stopki podniesiony: adres na linii 1040 siegal 46 px w dolne pole
    # bezpieczne (granica 1000 px), a lewa krawedz cudzyslowu otwierajacego
    # wychodzila 1,7 px poza margines 80 px — cudzyslow drukarski ma wysuniete
    # lewe ramie, wiec blok tekstu zaczyna sie od 84 px.
    t.append(znak_poziomy(84, 878, 70))
    t.append(kontur("plexmono-400", "danaco-lex.pl", 26, 84, 986, KREM)[0])
    return "social-kwadrat-1080x1080", svg(W, H, "".join(t), KAFEL, "px")


def social_pion():
    """1080 x 1920 px — wariant pionowy tej samej serii."""
    W, H = 1080.0, 1920.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, B["bg-page"])]
    t.append(kontur("plexmono-400", "art. 30 § 1 KP", 30, 90, 320, B["brand-gold-darker"])[0])
    wiersze = ["„Umowa o pracę", "rozwiązuje się", "na mocy porozumienia", "stron.”"]
    for i, w in enumerate(wiersze):
        t.append(kontur("cormorant-700", w, 92, 90, 520 + i * 118, ZIELEN_CIEMNA)[0])
    t.append('<rect x="90" y="1080" width="300" height="4" fill="{}"/>'.format(B["brand-gold-dark"]))
    t.append(kontur("jakarta-600", "Kodeks pracy · stan na 03.09.2026", 28, 90, 1160, B["text-muted"])[0])
    t.append(znak_poziomy(90, 1660, 80, na_ciemnym=False))
    t.append(kontur("plexmono-400", "danaco-lex.pl · dostęp bezpłatny", 26, 90, 1800, B["text-secondary"])[0])
    return "social-pion-1080x1920", svg(W, H, "".join(t), B["bg-page"], "px")


def papier_firmowy():
    """A4 210 x 297 mm; naglowek w polu 25 mm, marginesy 25/20/25/20."""
    W, H = 210.0, 297.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, B["bg-surface"])]
    t.append(znak_poziomy(20, 18, 14, na_ciemnym=False))
    t.append('<rect x="20" y="40" width="170" height="0.6" fill="{}"/>'.format(ZLOTO))
    t.append(kontur("jakarta-600", "BAZA POLSKIEGO PRAWA", 2.4, 20, 46, B["brand-gold-darker"], swiatlo=0.16)[0])
    t.append('<rect x="20" y="272" width="170" height="0.3" fill="{}"/>'.format(B["border-default"]))
    t.append(kontur("plexmono-400", "danaco-lex.pl · redakcja@danaco-lex.pl", 2.6, 20, 279, B["text-muted"])[0])
    t.append(kontur("plexmono-400", "Serwis nie udziela porad prawnych.", 2.6, 20, 284, B["text-muted"])[0])
    return "papier-firmowy-A4", svg(W, H, "".join(t), B["bg-surface"], "mm", spad=3)


def koperta_dl():
    """Koperta DL 220 x 110 mm."""
    W, H = 220.0, 110.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, B["bg-page"])]
    t.append(znak_poziomy(16, 74, 12, na_ciemnym=False))
    t.append(kontur("plexmono-400", "danaco-lex.pl", 2.6, 16, 100, B["text-muted"])[0])
    return "koperta-DL-220x110", svg(W, H, "".join(t), B["bg-page"], "mm", spad=3)


def teczka():
    """Teczka na dokumenty 220 x 307 mm; nadruk motywu giloszowego w kryciu 12 %."""
    W, H = 220.0, 307.0
    t = ['<rect width="{}" height="{}" fill="{}"/>'.format(W, H, KAFEL)]
    t.append(gilosz(W / 2, H / 2, W * 0.62, 9, 0.28, 20, ZLOTO, splaszczenie=0.9, krycie_max=0.12))
    t.append(sygnet(W / 2 - 22, H / 2 - 34, 44))
    sz_d = szerokosc("cormorant-700", "Danaco ", 14)
    sz_l = szerokosc("cormorant-700", "LEX", 14)
    x0 = W / 2 - (sz_d + sz_l) / 2
    t.append(kontur("cormorant-700", "Danaco ", 14, x0, H / 2 + 34, ZIELEN_JASNA)[0])
    t.append(kontur("cormorant-700", "LEX", 14, x0 + sz_d, H / 2 + 34, ZLOTO)[0])
    t.append(kontur("jakarta-600", "BAZA POLSKIEGO PRAWA", 4.2, W / 2, H / 2 + 48,
                    B["text-light-muted"] if False else KREM, swiatlo=0.16, wysrodkuj=True)[0])
    return "teczka-220x307", svg(W, H, "".join(t), KAFEL, "mm", spad=5)


FORMATY = [
    billboard, citylight, wizytowka, wizytowka_rewers, okladka_udostepniania, rollup,
    social_kwadrat, social_pion, papier_firmowy, koperta_dl, teczka,
    logo_poziomy_deskryptor,
    lambda: baner("baner-300x250", 300, 250, "prostokat"),
    lambda: baner("baner-336x280", 336, 280, "prostokat"),
    lambda: baner("baner-728x090", 728, 90, "pas"),
    lambda: baner("baner-320x100", 320, 100, "pas"),
    lambda: baner("baner-160x600", 160, 600, "wieza"),
]


def main():
    os.makedirs(WYJSCIE, exist_ok=True)
    try:
        import cairosvg
    except ImportError:
        cairosvg = None
    wykaz = []
    for wytworz in FORMATY:
        nazwa, tresc = wytworz()
        sciezka = os.path.join(WYJSCIE, nazwa + ".svg")
        with open(sciezka, "w", encoding="utf-8") as f:
            f.write(tresc)
        wpis = {"nazwa": nazwa, "svg": os.path.getsize(sciezka)}
        if cairosvg is not None:
            sciezka_pdf = os.path.join(WYJSCIE, nazwa + ".pdf")
            cairosvg.svg2pdf(url=sciezka, write_to=sciezka_pdf)
            pdf_odtwarzalny(sciezka_pdf)
            cairosvg.svg2png(url=sciezka, write_to=os.path.join(WYJSCIE, nazwa + ".png"),
                             output_width=min(1400, 1400))
            wpis["pdf"] = os.path.getsize(os.path.join(WYJSCIE, nazwa + ".pdf"))
            wpis["png"] = os.path.getsize(os.path.join(WYJSCIE, nazwa + ".png"))
        wykaz.append(wpis)
        print("{:34s} svg {:7d} B".format(nazwa, wpis["svg"]))
    with open(os.path.join(WYJSCIE, "WYKAZ.json"), "w", encoding="utf-8") as f:
        json.dump({"uwaga": "tekst zamieniony na kontury; pliki nie wymagaja instalacji krojow",
                   "pozycje": wykaz}, f, ensure_ascii=False, indent=2)
    print("razem pozycji:", len(wykaz))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

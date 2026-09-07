#!/usr/bin/env python3
"""Kontrola zgodnosci znaku w plikach produkcyjnych z plikiem wzorcowym.

Renderuje sygnet wytworzony przez generator nosnikow i sygnet ze zrodla
(znak/svg/sygnet.svg), po czym porownuje je pikselowo. Roznica powyzej
progu oznacza, ze pliki produkcyjne przestaly odtwarzac znak wzorcowy.

Uruchomienie z katalogu pakietu:
    python3 narzedzia/kontrola-znaku.py [katalog-zrodlowy]
"""
import os
import sys
import tempfile

PAKIET = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZRODLO_DOMYSLNE = PAKIET
PROG_PROCENT = 0.10    # sygnet: udzial roznych pikseli
PROG_KSZTALTU = 1.50   # uklad poziomy: udzial roznych pikseli maski ksztaltu
BOK = 512
BOK_KLATKI = 260.0     # bok sygnetu w kadrze sygnalu wideo (sygnal-wideo.py, BOK)


def main():
    zrodlo = sys.argv[1] if len(sys.argv) > 1 else ZRODLO_DOMYSLNE
    wzorzec = os.path.join(zrodlo, "znak", "svg", "sygnet.svg")
    if not os.path.exists(wzorzec):
        print("brak pliku wzorcowego: " + wzorzec)
        return 0

    sys.path.insert(0, os.path.join(PAKIET, "materialy", "narzedzia"))
    try:
        import nosniki
        import cairosvg
        from PIL import Image, ImageChops
        import numpy
    except ImportError as blad:
        print("brak zaleznosci: {}".format(blad))
        return 0

    katalog = tempfile.mkdtemp()

    # Po rozstrzygnieciu nazewnictwa (WPLYW-NA-PORTFOLIO.md, rozdz. 8) plik podstawowy
    # sygnet.svg niesie wersje BEZ kafla w barwach na jasnym: rama zloto ciemne, litery
    # zielen napisu. Kafel przechodzi do sygnet-kafel.svg. Kazda wersja porownuje sie
    # z wzorcem generatora o wlasciwych barwach i wlasciwym stanie kafla.
    def sprawdz(nazwa_pliku, opis, kafel, barwa_liter, barwa_ramy):
        sciezka = os.path.join(zrodlo, "znak", "svg", nazwa_pliku)
        if not os.path.exists(sciezka):
            return None
        moj = os.path.join(katalog, nazwa_pliku)
        with open(moj, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
                    'width="64" height="64">'
                    + nosniki.sygnet(0, 0, 64.0, barwa_liter, barwa_ramy, kafel=kafel)
                    + "</svg>\n")
        aw = os.path.join(katalog, nazwa_pliku + ".wz.png")
        bw = os.path.join(katalog, nazwa_pliku + ".moj.png")
        cairosvg.svg2png(url=sciezka, write_to=aw, output_width=BOK)
        cairosvg.svg2png(url=moj, write_to=bw, output_width=BOK)
        a = Image.open(aw).convert("RGB")
        b = Image.open(bw).convert("RGB")
        roznica = numpy.array(ImageChops.difference(a, b)).max(axis=2)
        rozne = int((roznica > 12).sum())
        udzial = 100.0 * rozne / roznica.size
        print("{} ({})".format(nazwa_pliku, opis))
        print("  pikseli roznych: {} z {} = {:.3f} %  (prog {:.2f} %)".format(
            rozne, roznica.size, udzial, PROG_PROCENT))
        if udzial > PROG_PROCENT:
            print("  NIE ODTWARZA WZORCA")
            return 1
        print("  zgodny (roznica na poziomie wygladzania krawedzi)")
        return 0

    bledy = 0
    # sygnet.svg — podstawowy, bez kafla, barwy na jasnym
    w = sprawdz("sygnet.svg", "podstawowy, bez kafla, na jasnym", False,
                nosniki.ZIELEN_CIEMNA, nosniki.ZLOTO_NA_JASNYM)
    bledy += w or 0
    # sygnet-na-ciemnym.svg — bez kafla, barwy na ciemnym, to samo pole 64 x 64
    w = sprawdz("sygnet-na-ciemnym.svg", "bez kafla, na ciemnym", False,
                nosniki.KREM, nosniki.ZLOTO)
    if w is not None:
        bledy += w
    # sygnet-kafel.svg — zachowana wersja z kaflem
    w = sprawdz("sygnet-kafel.svg", "zachowany z kaflem", True,
                nosniki.KREM, nosniki.ZLOTO)
    if w is not None:
        bledy += w


    # --- sygnet-bez-kafla.svg: wariant zgodnosci wstecznej, pole 56 x 56 przyciete
    # do inku. Porownanie maska ksztaltu (barwa nieistotna), bo pole jest inne niz
    # 64 x 64 wariantu podstawowego. ---
    wz_bk = os.path.join(zrodlo, "znak", "svg", "sygnet-bez-kafla.svg")
    if os.path.exists(wz_bk):
        moj_bk = os.path.join(katalog, "bez-kafla.svg")
        with open(moj_bk, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="4 4 56 56" '
                    'width="56" height="56">'
                    + nosniki.sygnet(0, 0, 64.0, nosniki.ZIELEN_CIEMNA,
                                     nosniki.ZLOTO, kafel=False)
                    + "</svg>\n")
        ka = os.path.join(katalog, "bk-wzorzec.png")
        kb = os.path.join(katalog, "bk-moj.png")
        cairosvg.svg2png(url=wz_bk, write_to=ka, output_width=BOK, background_color="white")
        cairosvg.svg2png(url=moj_bk, write_to=kb, output_width=BOK, background_color="white")
        ma = numpy.array(Image.open(ka).convert("L")) < 200
        mb = numpy.array(Image.open(kb).convert("L")) < 200
        r_bk = int((ma != mb).sum())
        u_bk = 100.0 * r_bk / ma.size
        print("\nsygnet bez kafla (wariant podstawowy wg decyzji 11)")
        print("  pikseli roznych w masce ksztaltu: {} = {:.3f} %  (prog {:.2f} %)".format(
            r_bk, u_bk, PROG_KSZTALTU))
        if u_bk > PROG_KSZTALTU:
            print("  SYGNET BEZ KAFLA NIE ODTWARZA WZORCA")
            bledy += 1
        else:
            print("  ksztalt zgodny")

    # --- wariant uproszczony: sam inicjal L ---
    wz_up = os.path.join(zrodlo, "znak", "svg", "sygnet-uproszczony.svg")
    if os.path.exists(wz_up):
        import re as _re0
        tresc_up = _re0.sub(r'<rect[^>]*/>', '', open(wz_up, encoding="utf-8").read())
        gu = os.path.join(katalog, "up-wzorzec.png")
        cairosvg.svg2png(bytestring=tresc_up.encode("utf-8"), write_to=gu,
                         output_width=BOK, background_color="white")
        mu = numpy.array(Image.open(gu).convert("L")) < 200
        ys, xs = numpy.nonzero(mu)
        sk = 64.0 / BOK
        pole = (xs.min() * sk, (xs.max() + 1) * sk, ys.min() * sk, (ys.max() + 1) * sk)
        print("\nwariant uproszczony: blok inku litery L w pliku zrodlowym")
        print("  x {:.2f} -> {:.2f} (srodek {:.2f}) · y {:.2f} -> {:.2f} (wysokosc {:.2f})".format(
            pole[0], pole[1], (pole[0] + pole[1]) / 2, pole[2], pole[3], pole[3] - pole[2]))
        # Ksiega, rozdz. 2.5: srodek na osi 32, wysokosc wersalika 30,10
        odchyl_srodka = abs((pole[0] + pole[1]) / 2 - 32.0)
        odchyl_wys = abs((pole[3] - pole[2]) - 30.10)
        if odchyl_srodka > 0.30 or odchyl_wys > 0.30:
            print("  ROZJAZD Z ROZDZ. 2.5 — srodek {:.2f}, wysokosc {:.2f}".format(
                odchyl_srodka, odchyl_wys))
            bledy += 1
        else:
            print("  zgodny z rozdz. 2.5 ksiegi marki")

    # --- monogram skladany wspolrzednymi, nie wysrodkowaniem ---
    # text-anchor="middle" srodkuje prostokat awansow, nie inku, wiec daje rozjazd
    # okolo 1,2 jednostki wobec rysunku konstrukcyjnego (decyzja 21). Forma wracala
    # juz raz — przetrwala w makietach, bo tam monogram uzywa klas, nie atrybutow
    # barwy — wiec kontrola pilnuje jej we wszystkich dokumentach pakietu.
    import glob as _g
    import re as _r
    # Szukamy wylacznie monogramu: <text> wysrodkowany, ktorego tspany skladaja "lex".
    # Wczesniejszy, szerszy wzorzec lapal tez napis "Danaco LEX" w ukladzie pionowym,
    # gdzie wysrodkowanie jest poprawne — kontrola musi rozrozniac te dwa przypadki.
    WYSRODKOWANY = _r.compile(
        r'<svg(?![^>]*data-okaz)[^>]*>(?:(?!</svg>).)*?'
        r'<text[^>]*text-anchor="middle"[^>]*>((?:<tspan[^>]*>[a-z]</tspan>|'
        r'<tspan[^>]*>[a-z]{2,3}</tspan>)+)</text>', _r.S)
    dokumenty = [p for p in _g.glob(os.path.join(PAKIET, "**", "*.html"), recursive=True)
                 if "node_modules" not in p]
    trafienia = []
    for p in sorted(dokumenty):
        tresc = open(p, encoding="utf-8", errors="replace").read()
        ile = sum(1 for m in WYSRODKOWANY.finditer(tresc)
                  if _r.sub(r"<[^>]+>", "", m.group(1)) == "lex")
        if ile:
            trafienia.append((os.path.relpath(p, PAKIET), ile))
    print("\nsklad monogramu w dokumentach: {} plikow sprawdzonych".format(len(dokumenty)))
    if trafienia:
        print("  MONOGRAM WYSRODKOWANY PRZEZ PRZEGLADARKE:")
        for nazwa, ile in trafienia:
            print("    {:52s} {} wystapien".format(nazwa, ile))
        print("  Zloz glify wspolrzednymi z ksiegi (rozdz. 2.4) — patrz decyzja 21.")
        bledy += 1
    else:
        print("  zaden dokument nie srodkuje monogramu przegladarka")

    # --- os ukladu pionowego ---
    # Pomiar wykazal, ze napis w ukladzie pionowym stal 25,88 jednostki w lewo od osi,
    # na ktorej stoja sygnet i deskryptor (decyzja 41). Zleceniodawca 3 wrzesnia polecil
    # poprawke: napis i deskryptor przesuniete na os sygnetu. Ta kontrola egzekwuje
    # teraz wynik — odchylka powyzej 1,0 jednostki zatrzymuje brame, zeby regres
    # (ponowne przesuniecie osi) nie przeszedl niezauwazony. Rozbior: decyzje 41, 70.
    import io as _io
    import re as _re1
    pionowe = [p for p in sorted(__import__("glob").glob(os.path.join(zrodlo, "znak", "svg",
                                                          "logo-pionowy*.svg")))]
    if pionowe:
        print("\nos ukladu pionowego: {} plikow".format(len(pionowe)))
        for p in pionowe:
            tresc = open(p, encoding="utf-8").read()
            m = _re1.search(r'viewBox="[\d.]+ [\d.]+ ([\d.]+)', tresc)
            if not m:
                continue
            vbw = float(m.group(1))
            glowa = tresc[:tresc.index("<g ")]
            srodki = []
            for c in _re1.findall(r'<g transform="translate\([\d.]+,[\d.]+\)">.*?</g>',
                                  tresc, _re1.S):
                png = cairosvg.svg2png(bytestring=(glowa + c + "</svg>").encode(),
                                       output_width=1020)
                maska = numpy.array(Image.open(_io.BytesIO(png)).convert("RGBA"))[:, :, 3] > 40
                if not maska.any():
                    continue
                xs = numpy.nonzero(maska)[1]
                sk = vbw / 1020.0
                srodki.append(((xs.min() + xs.max() + 1) / 2.0) * sk)
            os_pola = vbw / 2.0
            odchylki = [s0 - os_pola for s0 in srodki]
            najw = max(odchylki, key=abs) if odchylki else 0.0
            print("  {:42s} odchylki od osi: {}".format(
                os.path.basename(p),
                " · ".join("{:+.2f}".format(o) for o in odchylki)))
            if abs(najw) > 1.0:
                print("      NIEWYSRODKOWANY o {:.2f} jednostki — os miala byc poprawiona "
                      "(decyzja 70); patrz DZIENNIK-DECYZJI.md".format(najw))
                bledy += 1

    # --- wspolne zrodlo wspolrzednych monogramu ---
    # Kontrola sygnetu wyzej sprawdza generator nosnikow. Osobne narzedzie
    # (np. generator sygnalu wideo) moze skladac monogram wlasnym kodem i
    # rozjechac sie z ksiega, mimo ze nosniki sa zgodne — tak bylo do wersji
    # 1.1.0. Dlatego wspolrzedne z ksiegi wolno miec wpisane wprost wylacznie
    # w nosniki.py (KRAWEDZIE_MONOGRAMU, LINIA_BAZOWA); kazde inne narzedzie
    # musi wolac nosniki.glify_monogramu().
    import glob as _glob
    import re as _re
    LICZBY = _re.compile(r'\b(17\.84|23\.97|33\.89|41\.98)\b')
    katalog_narzedzi = os.path.join(PAKIET, "materialy", "narzedzia")
    obce = []
    for p in sorted(_glob.glob(os.path.join(katalog_narzedzi, "*.py"))):
        if os.path.basename(p) == "nosniki.py":
            continue
        for nr, wiersz in enumerate(open(p, encoding="utf-8"), 1):
            if LICZBY.search(wiersz) and not wiersz.lstrip().startswith("#"):
                obce.append((os.path.relpath(p, PAKIET), nr, wiersz.strip()[:70]))
    print("\nwspolne zrodlo wspolrzednych monogramu")
    if obce:
        print("  WSPOLRZEDNE KSIEGI POZA nosniki.py — {} wystapien:".format(len(obce)))
        for nazwa, nr, tresc in obce:
            print("    {}:{}  {}".format(nazwa, nr, tresc))
        bledy += 1
    else:
        print("  wspolrzedne ksiegi wystepuja wylacznie w nosniki.py")

    # klatka koncowa sygnalu wideo musi dawac ten sam monogram co sygnet
    klatka = os.path.join(PAKIET, "materialy", "wyjscie", "sygnal", "klatka-08.svg")
    if os.path.exists(klatka):
        sciezki_klatki = set(_re.findall(r'<path d="(M ?[^"]{40,})"', open(klatka, encoding="utf-8").read()))
        sciezki_wzorca = set()
        for _, d in nosniki.glify_monogramu(BOK_KLATKI, (nosniki.ZLOTO, nosniki.KREM, nosniki.KREM)):
            m = _re.search(r'<path d="([^"]+)"', d)
            if m:
                sciezki_wzorca.add(m.group(1))
        brak = [d for d in sciezki_wzorca if d not in sciezki_klatki]
        print("  klatka koncowa sygnalu: {} z {} sciezek monogramu zgodnych".format(
            len(sciezki_wzorca) - len(brak), len(sciezki_wzorca)))
        if brak:
            print("    KLATKA SYGNALU NIE ODTWARZA MONOGRAMU")
            bledy += 1

    # --- uklad poziomy z deskryptorem: porownanie ksztaltu, nie barwy ---
    # Barwa znaku na tle jasnym jest wynikiem decyzji 11 z dziennika (zloto ciemne
    # zamiast zlota marki), wiec porownuje sie sam ksztalt: maski krycia.
    wzorzec_uklad = os.path.join(zrodlo, "znak", "svg", "logo-poziomy-deskryptor.svg")
    if os.path.exists(wzorzec_uklad):
        moj_uklad = os.path.join(katalog, "uklad.svg")
        with open(moj_uklad, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 285 64" '
                    'width="285" height="64">'
                    + nosniki.uklad_poziomy_deskryptor(64.0, na_ciemnym=False)
                    + "</svg>\n")
        au = os.path.join(katalog, "uklad-wzorzec.png")
        bu = os.path.join(katalog, "uklad-moj.png")
        cairosvg.svg2png(url=wzorzec_uklad, write_to=au, output_width=1140,
                         background_color="white")
        cairosvg.svg2png(url=moj_uklad, write_to=bu, output_width=1140,
                         background_color="white")
        ia = numpy.array(Image.open(au).convert("L"))
        ib = numpy.array(Image.open(bu).convert("L"))
        # sam blok napisu: od lewej krawedzi x = 79 z pola 285
        x0 = int(79.0 / 285.0 * ia.shape[1])
        maska_a = ia[:, x0:] < 200
        maska_b = ib[:, x0:] < 200
        rozne_ksztaltu = int((maska_a != maska_b).sum())
        udzial_ksztaltu = 100.0 * rozne_ksztaltu / maska_a.size
        print("\nuklad poziomy z deskryptorem: porownanie ksztaltu napisu")
        print("  pikseli roznych: {} = {:.3f} %  (prog {:.2f} %)".format(
            rozne_ksztaltu, udzial_ksztaltu, PROG_KSZTALTU))
        if udzial_ksztaltu > PROG_KSZTALTU:
            print("  KSZTALT NAPISU NIE ODTWARZA WZORCA")
            bledy += 1
        else:
            print("  ksztalt napisu zgodny; barwa wg decyzji 11 dziennika")

    return 1 if bledy else 0


if __name__ == "__main__":
    sys.exit(main())

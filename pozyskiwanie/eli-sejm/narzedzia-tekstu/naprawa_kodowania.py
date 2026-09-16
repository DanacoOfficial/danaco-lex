"""Naprawa kodowania polskich znakow w tekscie wyciagnietym z PDF-ow ISAP.

Czesc PDF-ow niesie czcionke o wlasnym ukladzie znakow, wiec pdftotext oddaje
polskie litery jako obce glify. Dokumenty sa dwujezyczne, dlatego mapowania nie
stosuje sie na slepo:

 - glify nieuzywane we francuskim ani angielskim podmienia sie zawsze;
 - glify wspolne z francuskim (a z akcentem, c z cedilla) podmienia sie tylko
   wtedy, gdy po podmianie caly wyraz jest polskim slowem ze slownika korpusu.
"""
import os
import pickle
import re

PEWNE = {"∏":"ł","´":"ę","˝":"ż","Ê":"ś","ƒ":"ń","Â":"Ś","˚":"Ż","Ÿ":"ź",
         "Ñ":"Ń","Í":"Ś","¸":"ż","˙":"ż","∆":"Ć","Ł":"Ł"}
NIEPEWNE = {"à":"ą","ç":"ć","ê":"ź","á":"ą","ô":"ó","ö":"ó","ü":"ó","ä":"ą"}
FRANCUSKIE = {"∫":"à","˘":"ê"}          # mojibake kolumny francuskiej
TOKEN = re.compile(r"[^\W\d_]+", re.UNICODE)

KAT = os.path.dirname(os.path.abspath(__file__))
SLOWNIK = pickle.load(open(os.path.join(KAT, "slownik.pkl"), "rb"))


def dotkniety(t):
    """Czy tekst w ogole ma wadliwe kodowanie - prog na udzial pewnych glifow."""
    if not t:
        return False
    return sum(t.count(z) for z in PEWNE) > len(t) * 0.002


def napraw(t):
    for z, p in FRANCUSKIE.items():
        t = t.replace(z, p)
    for z, p in PEWNE.items():
        t = t.replace(z, p)

    def wyraz(m):
        w = m.group(0)
        if not any(z in w for z in NIEPEWNE):
            return w
        n = w
        for z, p in NIEPEWNE.items():
            n = n.replace(z, p)
        return n if n.lower() in SLOWNIK else w

    return TOKEN.sub(wyraz, t)

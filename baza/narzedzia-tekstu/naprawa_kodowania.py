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

# Uklad glifow ustalony z kontekstow w tekstach: "¸omzy"=Lomzy, "ROZPORZÑDZENIE",
# "PRZEDSI¢BIORSTWA", "PA¡STWOWEGO", "TREÂå"=TRESC, "U˚YTECZNOÂCI".
# Glify nieuzywane we francuskim ani angielskim - podmiana bezwarunkowa.
PEWNE = {"∏": "ł", "´": "ę", "˝": "ż", "Ê": "ś", "ƒ": "ń",
         "Â": "Ś", "˚": "Ż", "¸": "Ł", "Ñ": "Ą", "¢": "Ę", "¡": "Ń",
         "Ÿ": "ź", "Í": "Ś"}

# Znaki matematyczne i typograficzne, ktore w tych samych tekstach wystepuja
# poprawnie i podmianie nie podlegaja: ± ≥ ≤ · • § — ” „ ’ Ó
# Glify wspolne z francuskim, nordyckim i niemieckim - podmiana tylko wtedy,
# gdy po niej caly wyraz jest polskim slowem ze slownika korpusu.
NIEPEWNE = {"à": "ą", "ç": "ć", "ê": "ź", "å": "Ć"}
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

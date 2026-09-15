"""Krajowy Rejestr Radców Prawnych (rejestrradcow.pl): pełna lista stronicowana."""
import re
from concurrent.futures import ThreadPoolExecutor

from wspolne import dziennik, pobierz, tekst, wczytaj_klucze, zapisz

URL = "https://rejestrradcow.pl/Home/GetDataW"
PLIK = "radcowie_prawni.jsonl"


def strona(nr):
    h = pobierz(URL, {"nazwisko": "", "imie": "", "nrwpisu": "", "districts": "0", "cities": "0",
                      "stan": "0", "page": str(nr)}, naglowki={"X-Requested-With": "XMLHttpRequest"})
    wynik = []
    for blok in re.split(r'<div Class="row data\d">', h)[1:]:
        kom = [tekst(k) for k in re.findall(r'visible-sm visible-md\s+visible-lg col-sm-2">(.*?)</div>', blok, re.S)]
        if len(kom) >= 6:
            wynik.append({"nazwisko": kom[0], "imiona": kom[1], "numer_wpisu": kom[2], "izba": kom[3],
                          "miejscowosc": kom[4], "status": kom[5], "strona": nr,
                          "zrodlo": "Krajowy Rejestr Radców Prawnych KIRP (rejestrradcow.pl)"})
    ids = [int(x) for x in re.findall(r'id="(\d+)"', h)]
    return wynik, max(ids) if ids else nr


def main():
    znane = wczytaj_klucze(PLIK, "numer_wpisu")
    gotowe_strony = wczytaj_klucze(PLIK, "strona")
    _, ostatnia = strona(1)
    dziennik(f"radcowie: {ostatnia} stron, gotowych {len(gotowe_strony)}")
    do = [n for n in range(1, ostatnia + 1) if n not in gotowe_strony]

    def jedna(n):
        try:
            return strona(n)[0]
        except Exception as e:
            dziennik(f"BLAD strona {n}: {e}")
            return []

    with ThreadPoolExecutor(4) as ex:
        for i, ws in enumerate(ex.map(jedna, do)):
            for w in ws:
                if w["numer_wpisu"] not in znane:
                    znane.add(w["numer_wpisu"])
                    zapisz(PLIK, w)
            if i % 200 == 0:
                dziennik(f"strony {i}/{len(do)}, rekordow {len(znane)}")
    dziennik("KONIEC radcowie")


if __name__ == "__main__":
    main()

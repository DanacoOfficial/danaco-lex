"""Notariusze Izby Notarialnej w Krakowie (kin.pl, baza notariuszy) z adresem i kontaktem kancelarii."""
import re

from wspolne import dziennik, pobierz, tekst, wczytaj_klucze, zapisz

URL = "https://www.kin.pl/baza-notariuszy"
PLIK = "notariusze.jsonl"


def strona(nr):
    h = pobierz(URL, {"input_strona": str(nr), "nastepna": str(nr), "okreg": "", "miasto": ""})
    wynik = []
    for blok in re.findall(r"<h6>(.*?)<br /><br /></div>", h, re.S):
        nazwa = tekst(blok.split("</h6>")[0])
        pola = {k.lower(): tekst(v) for k, v in re.findall(r"<strong>(Adres|Telefon|Fax|Email):</strong>(.*?)<br", blok)}
        wspolnicy = re.search(r"</h6>([^<]+)<br/>", blok)
        wynik.append({"klucz": f"kin:{nazwa}|{pola.get('adres')}", "izba": "Izba Notarialna w Krakowie",
                      "imie_nazwisko": nazwa, "wspolnicy_spolki": wspolnicy.group(1).strip() if wspolnicy else None,
                      "adres_kancelarii": pola.get("adres"), "telefon": pola.get("telefon"), "faks": pola.get("fax"),
                      "email": pola.get("email"), "zrodlo": URL})
    ost = re.search(r"/ (\d+) &nbsp;", h)
    return wynik, int(ost.group(1)) if ost else nr


def main():
    znane = wczytaj_klucze(PLIK, "klucz")
    _, ostatnia = strona(1)
    n = 0
    for nr in range(1, ostatnia + 1):
        for w in strona(nr)[0]:
            if w["klucz"] not in znane:
                znane.add(w["klucz"])
                zapisz(PLIK, w)
                n += 1
    dziennik(f"KIN: stron {ostatnia}, nowych {n}")


if __name__ == "__main__":
    main()

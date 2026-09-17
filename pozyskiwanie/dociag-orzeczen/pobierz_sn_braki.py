#!/usr/bin/env python3
"""Drugi kanal dla orzeczen SN bez tresci: baza orzeczen www.sn.pl.

SAOS prowadzi Sad Najwyzszy dopiero od pewnego rocznika i nie ma tam
wszystkiego; pozycje, ktorych SAOS nie zna, szukamy w wyszukiwarce
www.sn.pl. Wiazanie po sygnaturze i dacie — wiersze w bazie nie maja
identyfikatora zewnetrznego.

Obsluga samego API sn.pl (koperta odpowiedzi, rozpoznanie dlawienia,
polaczenie trwale) jest juz napisana w pozyskiwanie/sn/pobierz_sn.py.
Tamten modul wolamy, zamiast powtarzac jego ustalenia — w szczegolnosci
rozpoznanie odmowy limitu, ktora przychodzi jako HTTP 200 z success=true.

Okno miesieczne, bo wykaz dzienny kosztowalby tyle samo zadan, a limiter
sn.pl liczy zadania, nie dokumenty. Wykaz miesiaca jest buforowany na
dysku, wiec bieg wznawia sie bez powtarzania zapytan.
"""
import html.parser
import json
import os
import re
import sys
import time

sys.path.insert(0, "/danaco/projekty/danaco-lex/pozyskiwanie/sn")
# Sciezka musi byc ustawiona przed tym importem.
import pobierz_sn as sn

BAZA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo"
ROBOCZE = os.path.join(BAZA, "dociag-bez-tresci")
GRUPA = os.environ.get("GRUPA", "wyciag-starej-bazy-SN")
CEL = os.path.join(ROBOCZE, "tresc", GRUPA)
BUFOR = os.path.join(ROBOCZE, "bufor-snpl")
# Limiter sn.pl jest kubelkowy: znosi rowne tempo, a karze serie. Bieg jest
# maly (kilkaset pozycji), wiec idziemy jednym watkiem i rownym odstepem.
sn.ROWNOLEGLE = 1
sn.ODSTEP = float(os.environ.get("ODSTEP", "0.8"))


class NaTekst(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.czesci = []
        self.pomijaj = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.pomijaj += 1
        elif tag in ("p", "br", "div", "tr", "li"):
            self.czesci.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.pomijaj:
            self.pomijaj -= 1

    def handle_data(self, dane):
        if not self.pomijaj:
            self.czesci.append(dane)


def na_tekst(dokument):
    p = NaTekst()
    p.feed(dokument)
    tekst = "".join(p.czesci)
    tekst = re.sub(r"[ \t\xa0]+", " ", tekst)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", tekst).strip()


def norm(s):
    return re.sub(r"[^A-Z0-9]+", "", (s or "").upper())


def zapisz(sciezka, dane):
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    tmp = sciezka + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(dane)
    os.replace(tmp, sciezka)


def wykaz_miesiaca(rok, miesiac):
    """Sygnatura + data -> identyfikator orzeczenia w sn.pl, z bufora."""
    etykieta = f"{rok:04d}-{miesiac:02d}"
    plik = os.path.join(BUFOR, etykieta + ".json")
    if os.path.exists(plik):
        with open(plik, encoding="utf-8") as f:
            return json.load(f)
    import calendar
    ostatni = calendar.monthrange(rok, miesiac)[1]
    try:
        pozycje = sn.wykaz_miesiaca(f"{etykieta}-01", f"{etykieta}-{ostatni:02d}")
    except Exception as e:  # noqa: BLE001 — dlawienie i awarie sieci tak samo
        return {"_blad": str(e)[:120]}
    mapa = {}
    for p in pozycje:
        klucz = norm(p.get("sygnatura_sprawy")) + "|" + (p.get("data_wydania") or "")
        mapa.setdefault(klucz, p["id"])
        mapa.setdefault(norm(p.get("sygnatura_sprawy")), p["id"])
    zapisz(plik, json.dumps(mapa, ensure_ascii=False))
    return mapa


def main():
    os.makedirs(CEL, exist_ok=True)
    os.makedirs(BUFOR, exist_ok=True)
    # Domyslnie bierzemy reszte po SAOS, ale wolno podac dowolny wykaz.
    # Dwa uklady kolumn: wykaz niedostepnych (nr, sygnatura, data, powod)
    # i wykaz do sieci (nr, sygnatura, sygnatura_norm, data, organ).
    zrodlowy = os.environ.get(
        "ZRODLO", os.path.join(ROBOCZE, f"_niedostepne-u-wydawcy-{GRUPA}.tsv"))
    if not os.path.exists(zrodlowy):
        print(f"brak wykazu {zrodlowy} — najpierw bieg SAOS", flush=True)
        return 1
    zadania = []
    with open(zrodlowy, encoding="utf-8") as f:
        for w in f:
            p = w.rstrip("\n").split("\t")
            if len(p) < 3 or p[0] == "nr":
                continue
            data = p[3] if len(p) >= 5 else p[2]
            if data:
                zadania.append([p[0], p[1], data])
    print(f"{GRUPA}: do sprawdzenia w sn.pl {len(zadania)}", flush=True)

    raport, niedostepne = [], []
    # Kolejnosc miesiacami: jeden wykaz obsluguje wszystkie pozycje z miesiaca.
    zadania.sort(key=lambda p: p[2])
    for i, p in enumerate(zadania, 1):
        nr, sygnatura, data = p[0], p[1], p[2]
        docelowy = os.path.join(CEL, f"{nr}.txt")
        if os.path.exists(docelowy):
            continue
        rok, miesiac = int(data[:4]), int(data[5:7])
        mapa = wykaz_miesiaca(rok, miesiac)
        if "_blad" in mapa:
            niedostepne.append((nr, sygnatura, data,
                                "wyszukiwarka sn.pl: " + mapa["_blad"]))
            continue
        oid = mapa.get(norm(sygnatura) + "|" + data) or mapa.get(norm(sygnatura))
        if oid is None:
            niedostepne.append((nr, sygnatura, data,
                                "sygnatury nie ma w bazie orzeczen sn.pl"))
            continue
        dokument = sn.tresc(oid)
        time.sleep(sn.ODSTEP)
        if not dokument:
            niedostepne.append((nr, sygnatura, data,
                                "sn.pl ma metryke bez pliku tresci"))
            continue
        tekst = na_tekst(dokument)
        if len(tekst) < 200:
            niedostepne.append((nr, sygnatura, data,
                                f"tresc sn.pl zbyt krotka ({len(tekst)} znakow)"))
            continue
        zapisz(docelowy, tekst)
        raport.append({"nr": nr, "sygnatura": sygnatura, "data": data,
                       "organ": "SN", "sn_id": oid, "znakow": len(tekst),
                       "jezyk": "pol", "zrodlo": "www.sn.pl"})
        if i % 50 == 0:
            print(f"{i}/{len(zadania)} pobrane {len(raport)} "
                  f"niedostepne {len(niedostepne)}", flush=True)

    with open(os.path.join(ROBOCZE, f"pobrane-snpl-{GRUPA}.jsonl"), "w",
              encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in raport)
    # Wlasny plik, a nie wspolny z biegiem SAOS: pozycja niedostepna w obu
    # kanalach ma miec w zbiorczym wykazie oba powody, nie tylko ostatni.
    with open(os.path.join(ROBOCZE, f"_niedostepne-snpl-{GRUPA}.tsv"), "w",
              encoding="utf-8") as f:
        f.write("nr\tsygnatura\tdata\tpowod\n")
        f.writelines("\t".join(x) + "\n" for x in sorted(niedostepne))
    print(f"KONIEC pobrane {len(raport)} niedostepne {len(niedostepne)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

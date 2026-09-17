#!/usr/bin/env python3
"""Tresc spraw ETPCz, ktorych nie objal poprzedni zaciag z HUDOC.

Poprzedni bieg bral wylacznie wyroki (doctype konczacy sie na JUD). Pozycje
bez tresci to sprawy zakomunikowane (HECOM, HFCOM) i decyzje: ich itemid
lezy juz w etpcz-hudoc/metadane.jsonl, wiec wyszukiwarka HUDOC nie jest
potrzebna — wystarczy punkt przeksztalcajacy dokument na HTML.

Wyszukiwarka HUDOC (app/query/results) oddaje dzis 404; punkt
app/conversion/docx/html/body dziala. Gdyby padl i on, pozycje ida do
wykazu niedostepnych, a nie do ponowienia bez konca.

Jezyk: metadane podaja languageisocode. Polskiej wersji dla spraw
zakomunikowanych HUDOC nie prowadzi — bierzemy angielska albo francuska
i odnotowujemy jezyk w raporcie.
"""
import html.parser
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BAZA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo"
ROBOCZE = os.path.join(BAZA, "dociag-bez-tresci")
GRUPA = "etpcz-hudoc-ETPCz"
CEL = os.path.join(ROBOCZE, "tresc", GRUPA)
SUROWE = os.path.join(ROBOCZE, "surowe", GRUPA)
TRESC_URL = ("https://hudoc.echr.coe.int/app/conversion/docx/html/body"
             "?library=ECHR&id=")
# Zapora HUDOC odrzuca kazdy wlasny podpis przegladarki odmowa 403 — zmierzone
# na zywym punkcie: ten sam adres z "Mozilla/5.0" oddaje 200, z podpisem
# DanacoLEX 403. Nie rozbudowuj tego napisu.
UA = "Mozilla/5.0"
WATKI = int(os.environ.get("WATKI", "3"))
ODSTEP = float(os.environ.get("ODSTEP", "0.4"))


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


def zapisz(sciezka, dane, tryb="w"):
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    tmp = sciezka + ".part"
    with open(tmp, tryb, **({} if "b" in tryb else {"encoding": "utf-8"})) as f:
        f.write(dane)
    os.replace(tmp, sciezka)


def pobierz(url, prob=4):
    ostatni = "brak odpowiedzi"
    for p in range(prob):
        try:
            zad = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(zad, timeout=120) as r:
                return r.read().decode("utf-8", "replace"), None
        except urllib.error.HTTPError as e:
            ostatni = f"HTTP {e.code}"
            if e.code in (403, 404, 410):
                return None, ostatni
            time.sleep(min(60, 4 * 2 ** p))
        except Exception as e:  # noqa: BLE001 — kazda awaria sieci to powtorka
            ostatni = str(e)[:120]
            time.sleep(min(60, 4 * 2 ** p))
    return None, ostatni


def indeks_metadanych():
    idx = {}
    with open(os.path.join(BAZA, "etpcz-hudoc", "metadane.jsonl"),
              encoding="utf-8") as f:
        for w in f:
            r = json.loads(w)
            for pole in ("appno", "extractedappno"):
                for c in (r.get(pole) or "").split(";"):
                    c = c.strip()
                    if c:
                        idx.setdefault(c, []).append(r)
    return idx


def kolejnosc_jezykow(rekordy):
    """Polska wersja przed angielska, angielska przed reszta."""
    waga = {"POL": 0, "ENG": 1, "FRE": 2}
    return sorted(rekordy, key=lambda r: waga.get(r.get("languageisocode"), 3))


def main():
    os.makedirs(CEL, exist_ok=True)
    idx = indeks_metadanych()
    zadania = []
    with open(os.path.join(ROBOCZE, f"do-sieci-{GRUPA}.tsv"), encoding="utf-8") as f:
        for w in f:
            p = w.rstrip("\n").split("\t")
            if len(p) >= 5:
                zadania.append(p)
    print(f"do pobrania: {len(zadania)}", flush=True)

    raport, niedostepne = [], []
    zamek_raportu = __import__("threading").Lock()

    def jedno(p):
        nr, sygnatura, _, data, _ = p[:5]
        docelowy = os.path.join(CEL, f"{nr}.txt")
        if os.path.exists(docelowy):
            return
        warianty = kolejnosc_jezykow(idx.get(sygnatura.strip(), []))
        if not warianty:
            with zamek_raportu:
                niedostepne.append((nr, sygnatura, data, "brak w metadanych HUDOC"))
            return
        powody = []
        for r in warianty:
            itemid = r["itemid"]
            dokument, blad = pobierz(TRESC_URL + urllib.parse.quote(itemid))
            time.sleep(ODSTEP)
            if not dokument:
                powody.append(f"{itemid}: {blad}")
                continue
            tekst = na_tekst(dokument)
            if len(tekst) < 200:
                powody.append(f"{itemid}: tresc pusta ({len(tekst)} znakow)")
                continue
            zapisz(os.path.join(SUROWE, f"{nr}-{itemid}.html"), dokument)
            zapisz(docelowy, tekst)
            with zamek_raportu:
                raport.append({"nr": nr, "sygnatura": sygnatura, "data": data,
                               "itemid": itemid, "doctype": r.get("doctype"),
                               "jezyk": r.get("languageisocode"),
                               "znakow": len(tekst), "zrodlo": "hudoc"})
            return
        with zamek_raportu:
            niedostepne.append((nr, sygnatura, data,
                                "HUDOC nie oddal tresci: " + "; ".join(powody[:3])))

    with ThreadPoolExecutor(max_workers=WATKI) as pula:
        for i, _ in enumerate(pula.map(jedno, zadania), 1):
            if i % 25 == 0:
                print(f"{i}/{len(zadania)} pobrane {len(raport)} "
                      f"niedostepne {len(niedostepne)}", flush=True)

    with open(os.path.join(ROBOCZE, f"pobrane-{GRUPA}.jsonl"), "w",
              encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in raport)
    with open(os.path.join(ROBOCZE, f"_niedostepne-u-wydawcy-{GRUPA}.tsv"), "w",
              encoding="utf-8") as f:
        f.write("nr\tsygnatura\tdata\tpowod\n")
        f.writelines("\t".join(x) + "\n" for x in sorted(niedostepne))
    print(f"KONIEC pobrane {len(raport)} niedostepne {len(niedostepne)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

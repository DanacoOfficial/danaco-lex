#!/usr/bin/env python3
"""Wymiana uszkodzonych plików składu dzienników (wojewódzkich, ministrów, urzędów centralnych) na tekst od wydawcy.

Decyzja Operatora z 19.09.2026: tam, gdzie się da, naprawić (ponowne pobranie, OCR); gdzie niemożliwe —
zakończyć na tym, co jest. Uszkodzony plik to: krzaki `�`, szyfr przestawionych znaków, sama karta wizy,
cały zeszyt zamiast pozycji albo inny akt pod numerem pozycji.

Nowy tekst wchodzi do składu tylko wtedy, gdy jest czysty (najwyżej 5 krzaków, co najmniej 300 znaków)
i jest tym aktem, który wydawca wykazuje pod tą pozycją: zawiera co najmniej PROG słów tytułu z wykazu
wydawcy. Stary plik idzie do kwarantanny, nigdy do kosza. Kanał i pułapki: jak w naprawie 65.

    python-lex baza/naprawy/66_wymiana_uszkodzonych_plikow.py LISTA --na-sucho
    python-lex baza/naprawy/66_wymiana_uszkodzonych_plikow.py LISTA --wykonaj [--ocr]

LISTA: wiersze „województwo rok pozycja" (dziennik wojewódzki) albo ścieżka pliku względem `zrodla/akty`.
Serwis i kod dziennika resortowego: tabela `dzienniki_resortowe_budowa.publikator`.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import tempfile
import threading
import urllib.error
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("braki", Path(__file__).with_name("65_braki_dziennikow_wojewodzkich.py"))
braki = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(braki)

SKLAD = braki.SKLAD
AKTY = SKLAD.parent
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
# CBA odpowiada wyłącznie spod adresu danaco-system (ZRODLA-KANALY rozdz. 3).
braki.PRZEZ_SSH["edu.cba.gov.pl"] = "danaco-system"
RX_RESORT = re.compile(r"^(DzUrzMin|DzUrzCentr)-(?P<skrot>[a-z0-9-]+)_(?P<rok>\d{4})_(?P<poz>\d+)\.txt$")
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-wymienione-uszkodzone"
PROG = 0.6
RX_SLOWO = re.compile(r"[^\W\d_]{4,}")
RX_PAGINA = re.compile(r"\bPoz\.\s*(\d+)")
MAKS_STRON_OCR = 40


def to_zeszyt(tekst: str, poz: int) -> bool:
    """Tekst niesie paginy wielu pozycji — wydawca oddał cały zeszyt, nie pozycję."""
    inne = {int(n) for n in RX_PAGINA.findall(tekst)} - {poz}
    return len(inne) > 3


def slowa(t: str) -> set[str]:
    return set(RX_SLOWO.findall(t.lower()))


def czysty(t: str) -> bool:
    return len(t.strip()) >= 300 and t.count("�") <= 5


def zgodnosc(tytul: str, tekst: str) -> float:
    tyt = slowa(tytul)
    return len(tyt & slowa(tekst[:8000])) / len(tyt) if tyt else 0.0


class Wykazy:
    def __init__(self) -> None:
        self.pamiec: dict = {}
        self.kody: dict = {}
        self.zamek = threading.Lock()
        with psycopg.connect(DSN) as c:
            self.resort = {r[0]: (r[1], r[2]) for r in c.execute(
                "SELECT skrot, host, kod_eli FROM dzienniki_resortowe_budowa.publikator WHERE host IS NOT NULL")}

    def serwis(self, zrodlo: dict) -> tuple[str, str]:
        if zrodlo["galaz"] != "DzUrzWoj":
            return self.resort[zrodlo["skrot"]]
        dom = braki.DOMENY[zrodlo["woj"]]
        with self.zamek:
            if dom not in self.kody:
                self.kody[dom] = braki.male_klucze(json.loads(braki.pobierz_url(f"https://{dom}/api/eli/acts", 60)))[0]["code"]
        return dom, self.kody[dom]

    def pozycja(self, zrodlo: dict) -> dict | None:
        dom, kod = self.serwis(zrodlo)
        klucz = (dom, kod, zrodlo["rok"])
        with self.zamek:
            if klucz not in self.pamiec:
                j = braki.male_klucze(json.loads(braki.pobierz_url(f"https://{dom}/api/eli/acts/{kod}/{zrodlo['rok']}", 300)))
                self.pamiec[klucz] = {i["pos"]: {**i, "dom": dom, "kod": kod} for i in j["items"] if i.get("pos")}
        return self.pamiec[klucz].get(zrodlo["poz"])


def rozpoznaj(wiersz: str) -> dict:
    """„województwo rok pozycja" albo ścieżka pliku składu → opis pozycji i jej katalogu."""
    czesci = wiersz.split()
    if len(czesci) == 3 and czesci[1].isdigit():
        woj, rok, poz = czesci[0], int(czesci[1]), int(czesci[2])
        return {"galaz": "DzUrzWoj", "woj": woj, "rok": rok, "poz": poz, "katalog": SKLAD / woj / str(rok)}
    sciezka = AKTY / wiersz.removeprefix("./")
    galaz = sciezka.relative_to(AKTY).parts[0]
    if galaz == "DzUrzWoj":
        m = braki.RX_POZ.search(sciezka.name)
        return {"galaz": galaz, "woj": sciezka.parts[-3], "rok": int(m.group(1)), "poz": int(m.group(2)),
                "katalog": sciezka.parent}
    m = RX_RESORT.match(sciezka.name)
    return {"galaz": galaz, "skrot": m["skrot"], "rok": int(m["rok"]), "poz": int(m["poz"]),
            "katalog": sciezka.parent, "nazwa": sciezka.name}


def pobierz_pdf(i: dict, rok: int) -> bytes | None:
    drogi = [f"https://{i['dom']}/api/eli/acts/{i.get('eli') or i['kod'] + '/' + str(rok) + '/' + str(i['pos'])}/text.pdf",
             f"https://{i['dom']}/GetActPdf.ashx?year={rok}&book={i.get('volume') or 0}&position={i['pos']}"]
    if i["dom"] in braki.PRZEZ_SSH:
        drogi.reverse()
    for url in drogi:
        try:
            pdf = braki.pobierz_url(url, 300)
        except (urllib.error.HTTPError, *braki.BLEDY):
            continue
        if pdf[:4] == b"%PDF":
            return pdf
        if pdf.rstrip().endswith(b"%%EOF"):
            return b"%PDF-1.4\n" + pdf
    return None


def napraw(z: dict, wykazy: Wykazy, bufor: Path, z_ocr: bool) -> tuple[str, dict]:
    rok, poz = z["rok"], z["poz"]
    i = wykazy.pozycja(z)
    if i is None:
        return "wydawca-nie-wykazuje", {}
    pdf = pobierz_pdf(i, rok)
    if pdf is None:
        return "wydawca-nie-oddaje", {}
    tekst, narzedzie = braki.pdf_na_tekst(pdf, bufor), "pdftotext"
    if to_zeszyt(tekst, poz):
        return "wydawca-oddaje-caly-zeszyt", {}
    if not (czysty(tekst) and zgodnosc(i.get("title") or "", tekst) >= PROG) and z_ocr:
        if pdf.count(b"/Type /Page") - pdf.count(b"/Type /Pages") > int(os.environ.get("MAKS_STRON_OCR", MAKS_STRON_OCR)):
            return "skan-za-dlugi-na-ocr", {}
        tekst, narzedzie = braki.ocr(pdf, bufor), "tesseract-pol-200dpi"
        if to_zeszyt(tekst, poz):
            return "wydawca-oddaje-caly-zeszyt", {}
    if not czysty(tekst):
        return "nowy-tekst-uszkodzony", {}
    zg = zgodnosc(i.get("title") or "", tekst)
    if zg < PROG:
        return "nowy-tekst-niezgodny-z-tytulem", {"zgodnosc": round(zg, 2)}
    zeszyt = i.get("volume") or 0
    nazwa = z.get("nazwa") or f"DzUrzWoj-{z['woj']}_{rok}_{f'{zeszyt}-' if zeszyt else ''}{poz}.txt"
    return "do-wymiany", {"tekst": tekst, "nazwa": nazwa, "narzedzie": narzedzie, "zgodnosc": round(zg, 2),
                          "zrodlo": f"https://{i['dom']}/api/eli/acts/{i.get('eli')}"}


def stare_pliki(z: dict) -> list[Path]:
    katalog, poz = z["katalog"], z["poz"]
    if not katalog.is_dir():
        return []
    return [katalog / n for n in os.listdir(katalog) if (m := braki.RX_POZ.search(n)) and int(m.group(2)) == poz
            and m.group(1) == str(z["rok"])]


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("lista", type=Path)
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    a.add_argument("--ocr", action="store_true")
    a.add_argument("--watki", type=int, default=6)
    a.add_argument("--wynik", type=Path)
    w = a.parse_args()
    pozycje = [rozpoznaj(x) for x in w.lista.read_text(encoding="utf-8").splitlines() if x.strip()]
    wykazy, liczby, zamek = Wykazy(), Counter(), threading.Lock()
    bufor = Path(tempfile.mkdtemp(prefix="wymiana-", dir=w.lista.parent))
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    wynik = (w.wynik or w.lista.with_suffix(".wynik.tsv")).open("a", encoding="utf-8")

    def jedna(z: dict) -> None:
        obecne = stare_pliki(z)
        try:
            if obecne and all(czysty(f.read_text(encoding="utf-8")) and not to_zeszyt(f.read_text(encoding="utf-8"), z["poz"])
                              for f in obecne):
                stan, d = "juz-czysty", {}
            else:
                stan, d = napraw(z, wykazy, bufor, w.ocr)
        except (urllib.error.HTTPError, *braki.BLEDY) as blad:
            stan, d = f"blad:{type(blad).__name__}", {}
        if stan == "do-wymiany" and w.wykonaj:
            with zamek:
                KWARANTANNA.mkdir(parents=True, exist_ok=True)
                for stary in stare_pliki(z):
                    os.rename(stary, KWARANTANNA / stary.name)
                cel = z["katalog"] / d["nazwa"]
                cel.write_text(d["tekst"], encoding="utf-8")
                with braki.POCHODZENIE.open("a", encoding="utf-8") as poch:
                    poch.write(f"{cel.name}\t{z['galaz']}\t{cel.relative_to(KORZEN)}\t{d['zrodlo']}\t66_wymiana_uszkodzonych_plikow"
                               f"\t{teraz}\t{d['narzedzie']}\twymiana uszkodzonego pliku; stary w {KWARANTANNA.relative_to(KORZEN)}\n")
                stan = "wymieniony"
        with zamek:
            liczby[stan.split(":")[0]] += 1
            miejsce = z["katalog"].relative_to(AKTY)
            wynik.write(f"{stan}\t{miejsce}\t{z['poz']}\t{d.get('zgodnosc', '')}\t{d.get('narzedzie', '')}\n")
            if sum(liczby.values()) % 100 == 0:
                print(f"  … {sum(liczby.values())}/{len(pozycje)} {dict(liczby)}", flush=True)

    wg_serwisu: dict[str, list] = {}
    for z in pozycje:
        wg_serwisu.setdefault(braki.DOMENY.get(z.get("woj"), z.get("skrot", "?")), []).append(z)

    def serwis(lista: list) -> None:
        with ThreadPoolExecutor(w.watki) as ex:
            list(ex.map(jedna, lista))

    with ThreadPoolExecutor(max(1, len(wg_serwisu))) as ex:
        list(ex.map(serwis, wg_serwisu.values()))
    wynik.close()
    print("WYNIK:", dict(liczby))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

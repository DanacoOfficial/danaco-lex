#!/usr/bin/env python3
"""Wzory pism procesowych — rozbior zbioru EPUB na osobne wzory.

W skladzie lezal jeden plik EPUB („Wzory pism procesowych w sprawach karnych dla
obroncow i pelnomocnikow z objasnieniami") i nic z niego nie wchodzilo do bazy —
kategoria „Wzory i narzedzia" byla pusta. Ksiazka ma spis tresci z kotwicami, wiec
granica wzoru nie jest zgadywana: bierzemy ja **ze spisu wydawcy**, tak jak
granice pozycji dziennika bierzemy z paginy.

Kazdy wzor dostaje numer z tytulu, tytul, podstawe prawna z tytulu (`art. 23a
k.p.k.`) i tresc az do kotwicy nastepnego wzoru.

    python3 baza/ladowanie/wzory_pism_wczytaj.py --na-sucho
    python3 baza/ladowanie/wzory_pism_wczytaj.py --wykonaj
"""
from __future__ import annotations

import argparse
import html
import json
import os
import pathlib
import re
import tempfile
import zipfile

import psycopg

KORZEN = pathlib.Path(__file__).resolve().parents[2]
ZRODLO = KORZEN / "zrodla_biblioteka/poza-baza/wzory-pism"
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "wzory-pism-2026-09-17"

TABELA = """
CREATE SCHEMA IF NOT EXISTS wzory_budowa;
CREATE TABLE IF NOT EXISTS wzory_budowa.wzor (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    numer     integer,
    tytul     text   NOT NULL,
    podstawa  text,
    tresc     text   NOT NULL,
    znakow    integer NOT NULL,
    zbior     text   NOT NULL,
    plik      text   NOT NULL,
    bieg      text   NOT NULL,
    UNIQUE (zbior, tytul))
"""

WZ_NUMER = re.compile(r"^(\d{1,3})\.\s+(.+)$", re.S)
WZ_PODSTAWA = re.compile(r"(art\.\s*[^–—-]{1,40}?k\.p\.k\.|art\.\s*[^–—-]{1,40}?k\.k\.)", re.I)


def bez_znacznikow(tekst: str) -> str:
    tekst = re.sub(r"(?s)<(script|style).*?</\1>", " ", tekst)
    tekst = re.sub(r"(?s)<[^>]+>", " ", tekst)
    return re.sub(r"[ \t ]+", " ", html.unescape(tekst)).strip()


def wzory_ze_zbioru(sciezka: pathlib.Path) -> list[dict]:
    with tempfile.TemporaryDirectory() as kat:
        with zipfile.ZipFile(sciezka) as zbior:
            zbior.extractall(kat)
        tekst_dir = next(pathlib.Path(kat).rglob("spis.xhtml")).parent
        spis = (tekst_dir / "spis.xhtml").read_text(encoding="utf-8", errors="replace")
        pozycje = [(html.unescape(re.sub("<[^>]+>", "", nazwa)).strip(), href)
                   for href, nazwa in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', spis, re.S)]
        pliki = {p.name: p.read_text(encoding="utf-8", errors="replace")
                 for p in tekst_dir.glob("*.xhtml")}
        wzory = []
        for i, (nazwa, href) in enumerate(pozycje):
            trafienie = WZ_NUMER.match(nazwa)
            if not trafienie:
                continue                      # wstep, wykaz skrotow — nie wzor
            plik, _, kotwica = href.partition("#")
            tresc_pliku = pliki.get(plik, "")
            start = tresc_pliku.find(f'id="{kotwica}"') if kotwica else -1
            if start < 0:
                continue
            koniec = len(tresc_pliku)
            for nazwa2, href2 in pozycje[i + 1:]:
                plik2, _, kotwica2 = href2.partition("#")
                if plik2 == plik and kotwica2:
                    nastepny = tresc_pliku.find(f'id="{kotwica2}"')
                    if nastepny > start:
                        koniec = nastepny
                        break
            tresc = bez_znacznikow(tresc_pliku[start:koniec])
            if len(tresc) < 200:
                continue
            podstawa = WZ_PODSTAWA.search(nazwa)
            wzory.append({
                "numer": int(trafienie.group(1)),
                "tytul": re.sub(r"\s+", " ", trafienie.group(2)).strip(),
                "podstawa": podstawa.group(1).strip() if podstawa else None,
                "tresc": tresc,
                "plik": sciezka.name,
            })
        return wzory


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    a = p.parse_args()
    if not (a.na_sucho or a.wykonaj):
        p.error("wskaz --na-sucho albo --wykonaj")

    wszystkie = []
    for plik in sorted(ZRODLO.glob("*.epub")):
        wszystkie.extend({**w, "zbior": plik.stem} for w in wzory_ze_zbioru(plik))

    if a.wykonaj:
        pol = psycopg.connect(DSN, autocommit=False)
        pol.execute(TABELA)
        pol.execute("GRANT USAGE ON SCHEMA wzory_budowa TO lex_odczyt")
        pol.execute("GRANT SELECT ON ALL TABLES IN SCHEMA wzory_budowa TO lex_odczyt")
        for w in wszystkie:
            pol.execute("""INSERT INTO wzory_budowa.wzor
                             (numer, tytul, podstawa, tresc, znakow, zbior, plik, bieg)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                        (w["numer"], w["tytul"], w["podstawa"], w["tresc"],
                         len(w["tresc"]), w["zbior"], w["plik"], BIEG))
        pol.commit()

    print(json.dumps({
        "zbiorow": len(list(ZRODLO.glob("*.epub"))),
        "wzorow": len(wszystkie),
        "z_podstawa": sum(1 for w in wszystkie if w["podstawa"]),
        "znakow": sum(len(w["tresc"]) for w in wszystkie),
        "probka": [f'{w["numer"]}. {w["tytul"][:70]}' for w in wszystkie[:5]],
        "tryb": "wykonaj" if a.wykonaj else "na-sucho",
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

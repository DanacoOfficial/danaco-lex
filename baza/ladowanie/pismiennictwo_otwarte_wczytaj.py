#!/usr/bin/env python3
"""Pismiennictwo prawnicze z otwartych repozytoriow do bazy.

Bieg dociagowy przywiozl na dysk zbior, ktorego w bazie praktycznie nie bylo:
`pismiennictwo.publikacja` ma 106 pozycji, i to wylacznie metryki dziel
cytowanych przez komentarze. Tutaj wchodza **pelne teksty** artykulow
z Biblioteki Nauki, DOAJ i repozytoriow uczelnianych, wzietych wylacznie na
licencjach otwartych.

Trzy zrodla maja trzy postaci metryki, wiec kazde ma swoj czytnik; tresc lezy
osobno, nazwana kluczem zrodla. Wpisujemy tylko to, co ma i metryke, i tekst —
sama metryka bez tekstu nie jest dla prawnika warta wiersza.

Bieg jest wznawialny i moze isc w kolko: pobieranie wciaz trwa.

    python3 baza/ladowanie/pismiennictwo_otwarte_wczytaj.py --na-sucho
    python3 baza/ladowanie/pismiennictwo_otwarte_wczytaj.py --wykonaj
"""
from __future__ import annotations

import argparse
import glob
import json
import os

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = "/danaco/projekty/danaco-lex/zrodla_biblioteka/komentarze/otwarte"
BIEG = "pismiennictwo-otwarte-2026-09-17"


def _tekst(zrodlo: str, klucz: str) -> str | None:
    plik = os.path.join(KORZEN, "pelne-teksty", zrodlo, klucz + ".txt")
    if not os.path.exists(plik):
        return None
    t = open(plik, encoding="utf-8", errors="replace").read()
    # Wyciag z PDF-a potrafi wniesc bajt zerowy, ktorego PostgreSQL w polu
    # tekstowym nie przyjmuje — zdejmujemy go razem z bialymi znakami.
    t = t.replace("\x00", "").strip()
    return t if len(t) > 500 else None


def z_biblioteki_nauki():
    for plik in glob.glob(os.path.join(KORZEN, "metadane", "bibliotekanauki", "*.json")):
        try:
            d = json.load(open(plik, encoding="utf-8"))
        except Exception:
            continue
        klucz = str(d.get("id") or os.path.basename(plik)[:-5])
        tekst = _tekst("bibliotekanauki", klucz)
        if not tekst:
            continue
        autorzy = ", ".join(
            f'{o.get("firstName","")} {o.get("lastName","")}'.strip()
            for o in d.get("contributors") or [] if o.get("role") == "AUTHOR")
        rok = next((int(x["date"][:4]) for x in d.get("dates") or []
                    if str(x.get("date", ""))[:4].isdigit()), None)
        yield {
            "zrodlo": "bibliotekanauki", "klucz_zrodla": klucz,
            "tytul": (d.get("mainTitle") or {}).get("text"),
            "autorzy": autorzy or None, "rok": rok,
            "czasopismo": (d.get("publishingCompanyInfo") or {}).get("name")
            if isinstance(d.get("publishingCompanyInfo"), dict) else None,
            "doi": next((x.get("value") for x in d.get("externalIdentifiers") or []
                         if str(x.get("type", "")).upper() == "DOI"), None),
            "licencja": (d.get("license") or {}).get("namePl"),
            "slowa_kluczowe": [k.get("text") for k in d.get("keywords") or [] if k.get("text")],
            "jezyk": d.get("language"), "tekst": tekst,
        }


def z_wykazu_oai():
    """Repozytoria uczelniane — jeden wiersz JSONL na pozycje."""
    for wykaz in glob.glob(os.path.join(KORZEN, "wykaz", "oai-*.jsonl")):
        zrodlo = "oai-" + os.path.basename(wykaz)[4:-6]
        for wiersz in open(wykaz, encoding="utf-8"):
            try:
                d = json.loads(wiersz)
            except Exception:
                continue
            klucz = (d.get("identyfikator") or "").replace(":", "_").replace("/", "_")
            tekst = _tekst(zrodlo, klucz)
            if not tekst:
                continue
            yield {
                "zrodlo": zrodlo, "klucz_zrodla": klucz, "tytul": d.get("tytul"),
                "autorzy": ", ".join(d.get("autorzy") or []) or None,
                "rok": int(str(d.get("rok"))[:4]) if str(d.get("rok"))[:4].isdigit() else None,
                "czasopismo": d.get("czasopismo"), "doi": d.get("doi"),
                "licencja": d.get("licencja"),
                "slowa_kluczowe": d.get("slowa_kluczowe") or [],
                "jezyk": d.get("jezyk"), "tekst": tekst,
            }


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--na-sucho", action="store_true")
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()

    pozycje = list(z_biblioteki_nauki()) + list(z_wykazu_oai())
    print(f"artykulow z metryka i trescia: {len(pozycje)}")
    if not w.wykonaj or not pozycje:
        return
    with psycopg.connect(DSN, autocommit=False) as db, db.cursor() as kur:
        kur.executemany(
            "INSERT INTO pismiennictwo_otwarte_budowa.artykul "
            "(zrodlo, klucz_zrodla, tytul, autorzy, rok, czasopismo, doi, licencja,"
            " slowa_kluczowe, jezyk, znakow_tresci, bieg) "
            "VALUES (%(zrodlo)s,%(klucz_zrodla)s,%(tytul)s,%(autorzy)s,%(rok)s,%(czasopismo)s,"
            " %(doi)s,%(licencja)s,%(slowa_kluczowe)s,%(jezyk)s,%(znakow)s,'" + BIEG + "') "
            "ON CONFLICT (zrodlo, klucz_zrodla) DO UPDATE SET "
            " znakow_tresci = EXCLUDED.znakow_tresci",
            [{**p, "znakow": len(p["tekst"])} for p in pozycje])
        mapa = {(r[1], r[2]): r[0] for r in db.execute(
            "SELECT id, zrodlo, klucz_zrodla FROM pismiennictwo_otwarte_budowa.artykul")}
        kur.executemany(
            "INSERT INTO pismiennictwo_otwarte_budowa.tresc VALUES (%s,%s) "
            "ON CONFLICT (artykul_id) DO UPDATE SET tekst = EXCLUDED.tekst",
            [(mapa[(p["zrodlo"], p["klucz_zrodla"])], p["tekst"]) for p in pozycje
             if (p["zrodlo"], p["klucz_zrodla"]) in mapa])
        db.commit()
        print(db.execute("SELECT zrodlo, count(*) FROM pismiennictwo_otwarte_budowa.artykul "
                         "GROUP BY 1 ORDER BY 2 DESC").fetchall())


if __name__ == "__main__":
    main()

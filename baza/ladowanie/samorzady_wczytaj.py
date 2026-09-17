#!/usr/bin/env python3
"""Wczytanie aktów samorządów zawodowych ze składu do `samorzady_budowa`.

Wejściem jest gałąź `zrodla/00-tekst-jednolity/SamorzadZaw/<samorzad>/`, w której
nazwa pliku jest oznaczeniem aktu u wydawcy, oraz wykazy wydawcy z
`zrodla/90-poza-baza/samorzady/<samorzad>/wykaz.jsonl` — stamtąd biorą się tytuł
i data, których sama nazwa pliku nie niesie.

Skąd pochodzi treść, zapisujemy wprost: NRA ma warstwę tekstową wydawcy, NIL i NIA
to skany przerobione naszym OCR. Miary jakości są te same, którymi bramka wpuszczała
tekst do składu, więc w bazie widać, na czym stoi wyszukiwanie po danym akcie.

Zapisy addytywne: każdy wiersz niesie `bieg`, cofnięcie to jeden DELETE po biegu.
Partie po `--partia` aktów, każda w osobnej transakcji — bieg jest wznawialny.

Użycie:
    python-lex baza/ladowanie/samorzady_wczytaj.py --bieg 71-samorzady --samorzad nia nil nra
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wspolne as wsp                                               # noqa: E402

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "SamorzadZaw"
WYKAZY = KORZEN / "zrodla" / "90-poza-baza" / "samorzady"
DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
SCHEMAT = "samorzady_budowa"
SKRYPT = "baza/ladowanie/samorzady_wczytaj.py"

POLSKIE = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
# SamorzadZaw-nil-pnrl-uchwala-ix_2024_35.txt — samorząd, człony organu, rok, numer.
SAMORZADY = ("nra", "kirp", "krn", "krk", "kidp", "pibr", "iarp", "piib",
             "nil", "kilw", "nia", "kidl", "pirp", "nipip", "kif", "kirm")
R_NAZWA = re.compile(r"^SamorzadZaw-(?P<samorzad>" + "|".join(SAMORZADY) + r")"
                     r"-(?P<reszta>[a-z0-9-]+)"
                     r"_(?P<rok>\d{4})_(?P<numer>\d+[a-z]?)\.txt$")
R_KADENCJA = re.compile(r"^[ivxl]+$")
RODZAJE = {"uchwala", "stanowisko", "apel", "obwieszczenie", "zarzadzenie",
           "rezolucja", "oswiadczenie", "deklaracja", "regulamin", "kodeks",
           "postanowienie", "wskazowki"}
# Skąd wzięła się treść. NIL i NIA wystawiają skany, więc tekst powstał z naszego
# OCR; pozostali dają warstwę tekstową i ta wchodzi wprost. Samorząd, którego tu
# nie ma, wczytuje się jako warstwa tekstowa — bo tylko taki tekst przechodzi
# bramkę w `samorzady_pobierz.py`; skan idzie do OCR i wraca osobnym biegiem.
ZRODLO_TRESCI: dict[str, str] = {"nil": "ocr-tesseract-pol",
                                 "nia": "ocr-tesseract-pol"}
ZRODLO_DOMYSLNE = "warstwa-tekstowa-wydawcy"


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def miary(t: str) -> tuple[float, float]:
    bez = re.sub(r"\s", "", t)
    lit = [z for z in bez if z.isalpha()]
    dia = [z for z in lit if z in POLSKIE]
    return len(lit) / max(len(bez), 1), len(dia) / max(len(lit), 1)


def rozbierz_nazwe(nazwa: str) -> dict | None:
    m = R_NAZWA.match(nazwa)
    if not m:
        return None
    czlony = m["reszta"].split("-")
    organ = czlony[0]
    kadencja = czlony[-1] if len(czlony) > 1 and R_KADENCJA.match(czlony[-1]) else None
    srodek = czlony[1:-1] if kadencja else czlony[1:]
    rodzaj = next((c for c in srodek if c in RODZAJE), None)
    if rodzaj is None and srodek:
        organ = "-".join([organ] + srodek)
    return {"samorzad": m["samorzad"], "organ": organ, "kadencja": kadencja,
            "rodzaj": rodzaj, "rok": int(m["rok"]), "numer": m["numer"]}


def wykaz(samorzad: str) -> dict[str, dict]:
    """Tytuł i data wydawcy, po oznaczeniu aktu. Pusty, gdy wykazu nie ma."""
    plik = WYKAZY / samorzad / "wykaz.jsonl"
    if not plik.exists():
        return {}
    sys.path.insert(0, str(KORZEN / "pozyskiwanie" / "korporacje"))
    from ocr_skanow import NAZWY                                     # noqa: E402
    nazwij = NAZWY.get(samorzad)
    wynik: dict[str, dict] = {}
    # split("\n"), nie splitlines() - patrz ocr_skanow: separatory Unicode
    # w tytulach wydawcy rozbijaly rekord JSON na dwa.
    for linia in plik.read_text(encoding="utf-8").split("\n"):
        if not linia.strip():
            continue
        r = json.loads(linia)
        nazwa = nazwij(r) if nazwij else None
        if nazwa:
            wynik.setdefault(nazwa[:-4], r)
    return wynik


def data_z(r: dict) -> dt.date | None:
    for pole in ("data", "data_wydania", "data_publikacji"):
        s = str(r.get(pole) or "")[:10]
        if len(s) == 10:
            try:
                return dt.date.fromisoformat(s)
            except ValueError:
                pass
    return None


def wczytaj(pol, samorzad: str, bieg: str, partia: int) -> dict:
    kat = SKLAD / samorzad
    if not kat.is_dir():
        log(f"{samorzad}: brak gałęzi {kat}")
        return {"pliki": 0}
    opisy = wykaz(samorzad)
    pliki = sorted(kat.glob("*.txt"))
    zrodlo = ZRODLO_TRESCI.get(samorzad, ZRODLO_DOMYSLNE)
    liczniki = {"pliki": len(pliki), "wczytane": 0, "kolejka": 0}
    log(f"{samorzad}: {len(pliki)} plików, opisów wydawcy {len(opisy)}")
    with pol.cursor() as kur:
        # Punkt odniesienia: ile wpisow indeks ma przed partia. Rozjazd po partii
        # przerywa bieg - patrz wspolne.sprawdz_indeks.
        przed = wsp.stan_indeksu(kur, SCHEMAT)
        w_partii = 0
        ostatni_adres = None
        for i, p in enumerate(pliki, 1):
            rozbiór = rozbierz_nazwe(p.name)
            if rozbiór is None:
                kur.execute(
                    f"INSERT INTO {SCHEMAT}.kolejka_reczna (plik_zrodlowy, powod, bieg)"
                    " VALUES (%s,'nazwa niezgodna z konwencją gałęzi',%s)", (str(p), bieg))
                liczniki["kolejka"] += 1
                continue
            tekst = p.read_text(encoding="utf-8", errors="replace").replace("\x00", "")
            oznaczenie = p.stem
            opis = opisy.get(oznaczenie, {})
            kur.execute(
                f"INSERT INTO {SCHEMAT}.akt (nr, oznaczenie, samorzad, organ, kadencja,"
                " rodzaj, rok, numer, tytul, data_aktu, plik_skladu, bieg)"
                " VALUES (nextval('wspolne.danacolex_nr_seq'),%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
                # Klucz bez znacznika biegu — oznaczenie wydawcy jest
                # jednoznaczne samo w sobie, a klucz z biegiem wpuszczał ten sam
                # akt drugi raz przy kolejnym biegu (wada wspólna trzem
                # ładowaczom, zmierzona 17.09).
                " ON CONFLICT (oznaczenie) DO NOTHING RETURNING id, nr",
                (oznaczenie, rozbiór["samorzad"], rozbiór["organ"], rozbiór["kadencja"],
                 rozbiór["rodzaj"], rozbiór["rok"], rozbiór["numer"],
                 (opis.get("tytul") or None), data_z(opis),
                 str(p.relative_to(KORZEN)), bieg))
            w = kur.fetchone()
            if w is None:
                continue
            ident, nr = w
            liczniki["wczytane"] += 1
            kur.execute(
                "INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)"
                " VALUES (%s,'akt_samorzadu',%s,'akt',%s,%s) ON CONFLICT DO NOTHING",
                (nr, SCHEMAT, ident, f"/samorzady/{oznaczenie}"))
            w_partii += 1
            ostatni_adres = f"/samorzady/{oznaczenie}"
            if tekst.strip():
                lit, dia = miary(tekst)
                kur.execute(
                    f"INSERT INTO {SCHEMAT}.tresc (akt_id, tresc, znakow, zrodlo_tresci,"
                    " udzial_liter, udzial_diakrytyki, bieg)"
                    " VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    (ident, tekst, len(tekst.strip()), zrodlo, lit, dia, bieg))
            if i % partia == 0:
                przed = wsp.sprawdz_indeks(kur, SCHEMAT, w_partii, przed, ostatni_adres)
                w_partii = 0
                pol.commit()
                log(f"  {samorzad} {i}/{len(pliki)} · {liczniki}")
        wsp.sprawdz_indeks(kur, SCHEMAT, w_partii, przed, ostatni_adres)
        pol.commit()
    return liczniki


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bieg", required=True)
    ap.add_argument("--samorzad", nargs="+", default=["nra", "nia", "nil"])
    ap.add_argument("--partia", type=int, default=500)
    a = ap.parse_args()

    start = dt.datetime.now(dt.timezone.utc)
    metryka: dict = {}
    with psycopg.connect(DSN) as pol:
        pol.execute("SET lock_timeout='5s'")
        for s in a.samorzad:
            metryka[s] = wczytaj(pol, s, a.bieg, a.partia)
        pol.execute(
            "INSERT INTO wspolne.dziennik_biegow"
            " (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)"
            " VALUES (%s,%s,%s,now(),%s,%s,%s,%s,'ok')",
            (a.bieg, SKRYPT, start,
             sum(m.get("pliki", 0) for m in metryka.values()),
             sum(m.get("wczytane", 0) for m in metryka.values()),
             sum(m.get("kolejka", 0) for m in metryka.values()),
             json.dumps(metryka, ensure_ascii=False)))
        pol.commit()
    log(f"koniec · {json.dumps(metryka, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Domknięcie interpretacji: wczytanie starego korpusu (eureka 1998–2016) ze składu.

Naprawa 89 przeniosła 114 531 interpretacji eureki z lat 1998–2016 z
`zrodla_biblioteka/orzeczenia/bez-pliku-zrodlowego` do `zrodla_biblioteka/interpretacje-podatkowe/<rok>/`,
świadomie bez numeru DanacoLex — bo nie było ich w bazie. Poza-baza z surowcem
`.json.gz` została w międzyczasie sprzątnięta (0 plików), więc jedynym materiałem
jest sam skład `.txt`. Ten skrypt domyka lukę: czyta pliki bez numeru DanacoLex
w nazwie, zakłada im wiersz w `interpretacje_budowa.interpretacja` (+ `tresc`,
+ `wspolne.indeks`), nadaje numer DanacoLex z `wspolne.danacolex_nr_seq` i dokleja
go do nazwy pliku (postać jak w rocznikach 2022–2026).

Klucz `id_informacji` to „Identyfikator Danaco" z nagłówka pliku (7 cyfr, unikalny
w całym korpusie, rozłączny z identyfikatorami eureki 5–6 cyfr — sprawdzone).

Zapisy addytywne. Cofnięcie: `DELETE FROM interpretacje_budowa.interpretacja
WHERE bieg='<bieg>'` (kaskada zdejmie `tresc`), `DELETE FROM wspolne.indeks WHERE
nr IN (SELECT nr FROM naprawy.interpretacje_stare_zrodla_20260919)`, a nazwy plików
przywraca rejestr `naprawy.interpretacje_stare_zrodla_20260919` (stara→nowa ścieżka).
Bieg jest wznawialny: plik z numerem w nazwie wypada z zakresu, a `ON CONFLICT
(id_informacji, bieg)` milczy przy powtórce.

    python-lex baza/ladowanie/interpretacje_stare_z_zrodel.py --na-sucho
    python-lex baza/ladowanie/interpretacje_stare_z_zrodel.py --wykonaj
    python-lex baza/ladowanie/interpretacje_stare_z_zrodel.py --wykonaj --limit 200
"""
from __future__ import annotations

import argparse
import importlib.util
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
BAZA = KORZEN / "zrodla_biblioteka" / "interpretacje-podatkowe"
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
SCHEMAT = "interpretacje_budowa"
SKRYPT = "baza/ladowanie/interpretacje_stare_z_zrodel.py"
BIEG_DOMYSLNY = "interpretacje-stare-zrodla-20260919"
REJESTR = "naprawy.interpretacje_stare_zrodla_20260919"
WYKAZ = ROBOCZE / "interpretacje" / "STARE-ZRODLA-20260919.tsv"

RX_NUM = re.compile(r"_[0-9]+\.txt$")          # nazwa z numerem DanacoLex = już wczytane
RX_ID = re.compile(r"^Identyfikator Danaco:\s*(.*)$")


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def data(v: str | None) -> dt.date | None:
    if not v:
        return None
    try:
        return dt.date.fromisoformat(str(v).strip()[:10])
    except ValueError:
        return None


def pliki_luki(limit: int | None):
    for rok in sorted(BAZA.iterdir()):
        if not rok.is_dir():
            continue
        for p in sorted(rok.iterdir()):
            if not p.name.endswith(".txt") or RX_NUM.search(p.name):
                continue
            yield p
            if limit is not None:
                limit -= 1
                if limit <= 0:
                    return


def rozbierz(p: Path) -> dict | None:
    t = p.read_text(encoding="utf-8")
    if not t.strip():
        return None
    czlon = t.split("\nTreść:", 1)
    if len(czlon) == 1:
        czlon = t.split("Treść:", 1)
    naglowek = czlon[0]
    tresc = (czlon[1] if len(czlon) > 1 else "").replace("\x00", "").strip()
    h: dict[str, str] = {}
    for ln in naglowek.split("\n"):
        if ":" in ln:
            k, v = ln.split(":", 1)
            h[k.strip()] = v.strip()
    idi = h.get("Identyfikator Danaco") or None
    if not idi:
        return None
    return {
        "id_informacji": idi,
        "sygnatura": h.get("Sygnatura") or None,
        "organ": h.get("Organ") or None,
        "rodzaj": h.get("Rodzaj") or None,
        "data_wydania": data(h.get("Data")),
        "tresc": tresc or None,
        "znakow": len(tresc),
    }


def zapewnij_rejestr(pol) -> None:
    pol.execute(
        f"CREATE TABLE IF NOT EXISTS {REJESTR} ("
        " nr bigint, interpretacja_id bigint, id_informacji text,"
        " sciezka_stara text, sciezka_nowa text, bieg text,"
        " wykonano timestamptz DEFAULT now())")
    pol.commit()


def _wstaw(kur, r: dict, p: Path, bieg: str) -> tuple[int, int, str] | None:
    """Zwraca (id, nr, nowa_sciezka_wzgledna) albo None, gdy już był."""
    stara_wzgl = str(p.relative_to(KORZEN))
    pola = {"organ": r["organ"], "identyfikator_danaco_legacy": r["id_informacji"],
            "korpus": "eureka-stare-1998-2016", "zrodlo_txt": stara_wzgl}
    kur.execute(
        f"INSERT INTO {SCHEMAT}.interpretacja (nr, id_informacji, sygnatura, rodzaj,"
        " data_wydania, autor_kody, slowa_kluczowe_kody, przepisy_kody, zagadnienia_kody,"
        " ma_zalaczniki, znakow_tresci, pola, plik_zrodlowy, bieg)"
        " VALUES (nextval('wspolne.danacolex_nr_seq'),%s,%s,%s,%s,"
        " '{}','{}','{}','{}',false,%s,%s,%s,%s)"
        " ON CONFLICT (id_informacji, bieg) DO NOTHING RETURNING id, nr",
        (r["id_informacji"], r["sygnatura"], r["rodzaj"], r["data_wydania"],
         r["znakow"], json.dumps(pola, ensure_ascii=False), stara_wzgl, bieg))
    w = kur.fetchone()
    if w is None:
        return None
    ident, nr = w
    nowa_wzgl = str(p.with_name(f"{p.stem}_{nr}.txt").relative_to(KORZEN))
    kur.execute(f"UPDATE {SCHEMAT}.interpretacja SET plik_zrodlowy=%s WHERE id=%s",
                (nowa_wzgl, ident))
    kur.execute(
        "INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)"
        " VALUES (%s,'interpretacja',%s,'interpretacja',%s,%s) ON CONFLICT DO NOTHING",
        (nr, SCHEMAT, ident, f"/interpretacje/{r['id_informacji']}"))
    if r["tresc"]:
        kur.execute(
            f"INSERT INTO {SCHEMAT}.tresc (interpretacja_id, tresc, znakow, bieg)"
            " VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (ident, r["tresc"], r["znakow"], bieg))
    kur.execute(
        f"INSERT INTO {REJESTR} (nr, interpretacja_id, id_informacji,"
        " sciezka_stara, sciezka_nowa, bieg) VALUES (%s,%s,%s,%s,%s,%s)",
        (nr, ident, r["id_informacji"], stara_wzgl, nowa_wzgl, bieg))
    return ident, nr, nowa_wzgl


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wykonaj", action="store_true")
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--bieg", default=BIEG_DOMYSLNY)
    ap.add_argument("--partia", type=int, default=1000)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()
    if not (a.wykonaj or a.na_sucho):
        ap.error("podaj --na-sucho albo --wykonaj")

    start = dt.datetime.now(dt.timezone.utc)
    licz = {"plikow": 0, "wczytane": 0, "pominiete_puste": 0, "juz_w_bazie": 0,
            "bez_tresci": 0, "zmiana_nazwy": 0}
    wykaz: list[str] = []

    with psycopg.connect(DSN) as pol:
        pol.execute("SET lock_timeout='5s'")
        if a.wykonaj:
            zapewnij_rejestr(pol)
        kur = pol.cursor()
        w_partii = 0
        for p in pliki_luki(a.limit):
            licz["plikow"] += 1
            r = rozbierz(p)
            if r is None:
                licz["pominiete_puste"] += 1
                continue
            if not a.wykonaj:
                licz["wczytane"] += 1
                if not r["tresc"]:
                    licz["bez_tresci"] += 1
                continue
            wynik = _wstaw(kur, r, p, a.bieg)
            if wynik is None:
                licz["juz_w_bazie"] += 1
                continue
            _ident, nr, nowa_wzgl = wynik
            licz["wczytane"] += 1
            if not r["tresc"]:
                licz["bez_tresci"] += 1
            wykaz.append(f"{r['id_informacji']}\t{nr}\t{p.relative_to(KORZEN)}\t{nowa_wzgl}")
            w_partii += 1
            if w_partii >= a.partia:
                pol.commit()
                # zmiana nazw dopiero po udanym commicie partii
                _przenies_partie(wykaz[-w_partii:], licz)
                log(f"  {licz['plikow']} plików · wczytane {licz['wczytane']}")
                w_partii = 0
        if w_partii:
            pol.commit()
            _przenies_partie(wykaz[-w_partii:], licz)
        if a.wykonaj:
            wejscie = licz["plikow"]
            pol.execute(
                "INSERT INTO wspolne.dziennik_biegow"
                " (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)"
                " VALUES (%s,%s,%s,now(),%s,%s,%s,%s,'ok')",
                (a.bieg, SKRYPT, start, wejscie, licz["wczytane"],
                 licz["pominiete_puste"], json.dumps(licz, ensure_ascii=False)))
            pol.commit()

    if a.wykonaj:
        WYKAZ.parent.mkdir(parents=True, exist_ok=True)
        with open(WYKAZ, "a", encoding="utf-8") as f:
            if WYKAZ.stat().st_size == 0:
                f.write("id_informacji\tnr\tsciezka_stara\tsciezka_nowa\n")
            f.write("".join(x + "\n" for x in wykaz))
    log(f"koniec · {json.dumps(licz, ensure_ascii=False)}")
    return 0


def _przenies_partie(wpisy: list[str], licz: dict) -> None:
    for wiersz in wpisy:
        _, _, stara, nowa = wiersz.split("\t")
        sp, np_ = KORZEN / stara, KORZEN / nowa
        if sp.exists() and not np_.exists():
            os.rename(sp, np_)
            licz["zmiana_nazwy"] += 1


if __name__ == "__main__":
    sys.exit(main())

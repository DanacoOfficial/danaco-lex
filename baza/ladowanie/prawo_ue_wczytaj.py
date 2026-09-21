#!/usr/bin/env python3
"""Wczytanie prawodawstwa UE do schematu prawo_ue_budowa.

Wejscie:
  zrodla/teksty/DzUrzUE/<rok>/<CELEX>.txt      tresc
  zrodla_biblioteka/akty-prawne/eurlex-metadane/<rok>.jsonl        tytul, rodzaj, EuroVoc, powiazania
  zrodla_biblioteka/akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json   pole `directives`

Zapis addytywny: kazdy wiersz niesie `bieg`, cofniecie to DELETE po biegu.
Partiami z commitem, bez blokad wylacznych — nad baza chodza inne biegi.

Numer DanacoLex bierzemy z wspolne.danacolex_nr_seq i wpisujemy do wspolne.indeks
pod rodzajem `akt_ue`; adres trwaly ma postac /prawo-ue/<CELEX>.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wspolne as wsp                                               # noqa: E402

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla_biblioteka" / "teksty" / "DzUrzUE"
METADANE = KORZEN / "zrodla_biblioteka" / "akty-prawne" / "eurlex-metadane"
REJESTR = (KORZEN / "zrodla_biblioteka" / "akty-prawne" / "eli-rejestr-2026"
           / "rejestr-164434-aktow.json")
DSN = os.environ.get("DANACO_LEX_DSN",
                     "postgresql://lex_budowa@127.0.0.1:5432/lex")
SCHEMAT = "prawo_ue_budowa"
PARTIA = 500


def wczytaj_metadane() -> dict[str, dict]:
    dane: dict[str, dict] = {}
    if not METADANE.is_dir():
        return dane
    for plik in sorted(METADANE.glob("*.jsonl")):
        for wiersz in plik.open(encoding="utf-8"):
            wiersz = wiersz.strip()
            if wiersz:
                m = json.loads(wiersz)
                dane[m["celex"]] = m
    return dane


def pliki_skladu() -> dict[str, Path]:
    """CELEX -> sciezka. Podkreslenie w nazwie wraca na ukosnik sygnatury."""
    wynik: dict[str, Path] = {}
    for p in SKLAD.rglob("*.txt"):
        if p.name.startswith("_"):
            continue
        wynik[p.stem.replace("_", "/")] = p
    return wynik


def rozbior(celex: str, meta: dict | None) -> dict:
    sektor = celex[0]
    rok = int(celex[1:5]) if celex[1:5].isdigit() else None
    skonsolidowany = sektor == "0"
    data_kons = None
    if skonsolidowany and "-" in celex:
        ogon = celex.rsplit("-", 1)[-1]
        if len(ogon) == 8 and ogon.isdigit():
            try:
                data_kons = date(int(ogon[:4]), int(ogon[4:6]), int(ogon[6:]))
            except ValueError:
                data_kons = None
    d = None
    if meta and meta.get("data"):
        try:
            d = datetime.strptime(meta["data"][:10], "%Y-%m-%d").date()
        except ValueError:
            d = None
    return {"celex": celex, "sektor": sektor, "rok": rok,
            "rodzaj_kod": (meta or {}).get("rodzaj"),
            "data_dokumentu": d, "tytul": (meta or {}).get("tytul"),
            "wersja_skonsolidowana": skonsolidowany,
            "data_konsolidacji": data_kons}


def wczytaj_akty(pol, bieg: str, meta: dict[str, dict], sklad: dict[str, Path]) -> dict:
    with pol.cursor() as k:
        k.execute(f"SELECT celex FROM {SCHEMAT}.akt_ue")
        juz = {w[0] for w in k.fetchall()}
    doroboty = sorted(c for c in sklad if c not in juz)
    print(f"w skladzie {len(sklad)}, w bazie juz {len(juz)}, "
          f"do wczytania {len(doroboty)}", flush=True)

    wczytane = bez_metadanych = puste = 0
    # Punkty odniesienia dla kontroli rozjazdu z wspolne.indeks.
    with pol.cursor() as k:
        przed_partia = wsp.stan_indeksu(k, SCHEMAT)
    przed_licznik = 0
    for poczatek in range(0, len(doroboty), PARTIA):
        partia = doroboty[poczatek:poczatek + PARTIA]
        with pol.cursor() as k:
            for celex in partia:
                # Bajt zerowy trafia sie w tekstach wyciagnietych ze starszych
                # postaci HTML; PostgreSQL nie przyjmuje go w typie text.
                tresc = sklad[celex].read_text(
                    encoding="utf-8", errors="replace").replace("\x00", "")
                if len(tresc) < 200:
                    puste += 1
                    continue
                m = meta.get(celex)
                if m is None:
                    bez_metadanych += 1
                a = rozbior(celex, m)
                k.execute("SELECT nextval('wspolne.danacolex_nr_seq')")
                nr = k.fetchone()[0]
                k.execute(
                    f"INSERT INTO {SCHEMAT}.akt_ue (nr, celex, sektor, rodzaj_kod,"
                    " data_dokumentu, rok, tytul, wersja_skonsolidowana,"
                    " data_konsolidacji, plik_zrodlowy, bieg)"
                    " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                    (nr, a["celex"], a["sektor"], a["rodzaj_kod"],
                     a["data_dokumentu"], a["rok"], a["tytul"],
                     a["wersja_skonsolidowana"], a["data_konsolidacji"],
                     str(sklad[celex].relative_to(KORZEN)), bieg))
                akt_id = k.fetchone()[0]
                k.execute(
                    "INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela,"
                    " klucz, adres_trwaly) VALUES (%s,'akt_ue',%s,'akt_ue',%s,%s)",
                    (nr, SCHEMAT, akt_id, f"/prawo-ue/{celex}"))
                k.execute(
                    f"INSERT INTO {SCHEMAT}.tekst_aktu (akt_id, tresc, znakow, bieg)"
                    " VALUES (%s,%s,%s,%s)", (akt_id, tresc, len(tresc), bieg))
                for pojecie in (m or {}).get("eurovoc", []):
                    k.execute(
                        f"INSERT INTO {SCHEMAT}.deskryptor_eurovoc"
                        " (akt_id, pojecie, bieg) VALUES (%s,%s,%s)"
                        " ON CONFLICT DO NOTHING", (akt_id, pojecie, bieg))
                for predykat, cel in (m or {}).get("powiazania", []):
                    k.execute(
                        f"INSERT INTO {SCHEMAT}.powiazanie_ue"
                        " (akt_id, predykat, celex_docelowy, bieg)"
                        " VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                        (akt_id, predykat, cel, bieg))
                wczytane += 1
            # Rozjazd z indeksem przerywa bieg - patrz wspolne.sprawdz_indeks.
            # Sprawdzian stoi w bloku kursora: poza nim kursor jest juz zamkniety.
            przed_partia = wsp.sprawdz_indeks(k, SCHEMAT,
                                              wczytane - przed_licznik,
                                              przed_partia)
            przed_licznik = wczytane
        pol.commit()
        print(f"  {poczatek + len(partia)}/{len(doroboty)}  wczytanych {wczytane}",
              flush=True)
    return {"wczytane": wczytane, "bez_metadanych": bez_metadanych,
            "ponizej_progu": puste}


def wczytaj_odeslania(pol, bieg: str) -> dict:
    if not REJESTR.exists():
        return {"odeslania": 0}
    rejestr = json.loads(REJESTR.read_text(encoding="utf-8"))
    pary = []
    for eli, akt in rejestr.items():
        for d in akt.get("directives") or []:
            celex = (d.get("address") or "").strip()
            if celex:
                pary.append((eli, celex, d.get("date"), d.get("title")))
    wstawione = 0
    for poczatek in range(0, len(pary), 2000):
        with pol.cursor() as k:
            for eli, celex, data, tytul in pary[poczatek:poczatek + 2000]:
                k.execute(
                    f"INSERT INTO {SCHEMAT}.odeslanie_polskie"
                    " (eli, celex, data_dyrektywy, tytul_dyrektywy, bieg)"
                    " VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    (eli, celex, data or None, tytul, bieg))
                wstawione += k.rowcount
        pol.commit()
    return {"odeslania_par": len(pary), "odeslania_wstawione": wstawione}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--bieg", default=f"prawo-ue-{date.today():%Y-%m-%d}")
    a.add_argument("--tylko-odeslania", action="store_true")
    w = a.parse_args()

    meta = wczytaj_metadane()
    sklad = pliki_skladu()
    print(f"metadanych: {len(meta)}   plikow tekstowych: {len(sklad)}", flush=True)

    cofniecie = "; ".join(
        f"DELETE FROM {SCHEMAT}.{t} WHERE bieg='{w.bieg}'"
        for t in ("tekst_aktu", "deskryptor_eurovoc", "powiazanie_ue",
                  "odeslanie_polskie")) + (
        f"; DELETE FROM wspolne.indeks WHERE nr IN"
        f" (SELECT nr FROM {SCHEMAT}.akt_ue WHERE bieg='{w.bieg}')"
        f"; DELETE FROM {SCHEMAT}.akt_ue WHERE bieg='{w.bieg}'")

    with psycopg.connect(DSN, autocommit=False) as pol:
        with pol.cursor() as k:
            k.execute(
                "INSERT INTO wspolne.dziennik_biegow"
                " (etap, skrypt, start, metryka) VALUES"
                " ('41-prawo-ue','baza/ladowanie/prawo_ue_wczytaj.py', now(), %s)"
                " RETURNING id",
                (json.dumps({"bieg": w.bieg, "cofniecie": cofniecie},
                            ensure_ascii=False),))
            bieg_id = k.fetchone()[0]
        pol.commit()

        metryka = {"bieg": w.bieg, "cofniecie": cofniecie,
                   "metadanych": len(meta), "plikow_w_skladzie": len(sklad)}
        try:
            if not w.tylko_odeslania:
                metryka |= wczytaj_akty(pol, w.bieg, meta, sklad)
            metryka |= wczytaj_odeslania(pol, w.bieg)
            wynik = "ok"
        except Exception as e:                                # noqa: BLE001
            pol.rollback()
            metryka["blad"] = f"{type(e).__name__}: {e}"
            wynik = "blad"

        with pol.cursor() as k:
            k.execute(
                "UPDATE wspolne.dziennik_biegow SET koniec = now(), metryka = %s,"
                " wyjscie = %s, wynik = %s WHERE id = %s",
                (json.dumps(metryka, ensure_ascii=False),
                 metryka.get("wczytane"), wynik, bieg_id))
        pol.commit()

    print(json.dumps(metryka, ensure_ascii=False, indent=2))
    return 0 if wynik == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())

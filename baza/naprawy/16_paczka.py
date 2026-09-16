#!/usr/bin/env python3
"""Paczka segmentacji: ten sam cutter i bramka, co 16, ale na wycinku `id % M = R`.

Rozbiór aktów w mocy idzie równolegle w pięciu paczkach do tej samej tabeli.
Ten moduł NIE powiela logiki: importuje `16_segmentacja_aktow_w_mocy` i używa
jego `potnij`/`zbadaj`/`wiersze_aktu`/`CTE`. Własny jest wyłącznie dobór
kandydatów (reszta z dzielenia) i rejestrowanie biegu pod własnym znacznikiem,
żeby cofnięcie dotykało tylko wierszy tej paczki.

Zakres paczki jest zadany wprost i nie pokrywa się z zakresem kandydatów w 16:
tamten odejmuje jeszcze akty z OCR (`sposob_wydobycia='ocr'`) oraz `MP/` sprzed 2000 roku.
Te dwa wyłączenia są tu widoczne jako osobne powody odrzutu (`wyl-ocr`,
`wyl-mp-przed-2000`), a nie milcząco pomijane — inaczej raport z paczki
twierdziłby, że aktów po prostu nie ma.

    python-lex baza/naprawy/16_paczka.py --reszta 1 --na-sucho
    python-lex baza/naprawy/16_paczka.py --reszta 1 --wczytaj [--partia N] [--limit-aktow N]
    python-lex baza/naprawy/16_paczka.py --cofnij <bieg> [--na-sucho]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
DZIENNIK = KORZEN / "dzienniki"
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"


def _wczytaj_16():
    sciezka = Path(__file__).resolve().parent / "16_segmentacja_aktow_w_mocy.py"
    spec = importlib.util.spec_from_file_location("segmentacja16", sciezka)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S16 = _wczytaj_16()

# Zakres paczki — dokładnie definicja zlecenia, plus reszta z dzielenia.
# Dwa wyłączenia z 16 są tu policzone jako powód odrzutu, nie jako brak aktu.
SQL_KANDYDACI = """
    SELECT a.id, a.eli, a.typ, a.pozycja, a.rok,
           coalesce(a.wejscie_w_zycie, a.data_aktu) AS od,
           a.data_uchylenia AS do_,
           coalesce(t.odpowiada_stanowi_biezacemu, false) AS biez,
           coalesce(t.postac, '') AS postac,
           coalesce(t.sposob_wydobycia, '') AS sposob_wydobycia,
           t.tekst
      FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
     WHERE a.w_mocy
       AND a.typ IN ('Rozporządzenie', 'Ustawa', 'Dekret', 'Zarządzenie', 'Uchwała')
       AND NOT EXISTS (SELECT 1 FROM akty.jednostka j WHERE j.akt_id = a.id)
       AND a.id %% %(modulo)s = %(reszta)s
     ORDER BY a.id
"""


def kandydaci(pol, modulo: int, reszta: int):
    with pol.cursor(name="kand_paczka") as k:
        k.itersize = 200
        k.execute(SQL_KANDYDACI, {"modulo": modulo, "reszta": reszta})
        kolumny = [c.name for c in k.description]
        for r in k:
            yield dict(zip(kolumny, r))


def zbadaj(row: dict, n6: dict, bez_wylaczen: bool):
    """Bramka 16 poprzedzona dwoma wyłączeniami zastanymi z zapytania 16."""
    if not bez_wylaczen:
        if row["sposob_wydobycia"] == "ocr":
            return None, "wyl-ocr"
        if row["eli"][:3] == "MP/" and (row["rok"] or 9999) < 2000:
            return None, "wyl-mp-przed-2000"
    return S16.zbadaj(row, n6)


def przejrzyj(pol, modulo: int, reszta: int, bez_wylaczen: bool):
    n6 = S16.sygnaly_n6()
    zebrane: list[dict] = []
    odrzuty: dict[str, int] = {}
    odrzut_przyklady: dict[str, list] = {}
    per_typ: dict[str, int] = {}
    kandydatow = jednostek = 0
    for row in kandydaci(pol, modulo, reszta):
        kandydatow += 1
        frag, powod = zbadaj(row, n6, bez_wylaczen)
        if frag is None:
            odrzuty[powod] = odrzuty.get(powod, 0) + 1
            odrzut_przyklady.setdefault(powod, [])
            if len(odrzut_przyklady[powod]) < 15:
                odrzut_przyklady[powod].append({"id": row["id"], "eli": row["eli"],
                                                "typ": row["typ"]})
            continue
        row["_frag"] = frag
        zebrane.append(row)
        jednostek += len(frag)
        per_typ[row["typ"]] = per_typ.get(row["typ"], 0) + 1
    return {"kandydatow": kandydatow, "przepuszczonych": len(zebrane),
            "jednostek_spodziewanych": jednostek,
            "przepuszczonych_per_typ": dict(sorted(per_typ.items(), key=lambda x: -x[1])),
            "odrzuty_per_powod": dict(sorted(odrzuty.items(), key=lambda x: -x[1])),
            "odrzut_przyklady": odrzut_przyklady}, zebrane


def na_sucho(pol, modulo: int, reszta: int, bez_wylaczen: bool) -> int:
    t0 = time.time()
    pol.execute("SET default_transaction_read_only = on")
    metr, zebrane = przejrzyj(pol, modulo, reszta, bez_wylaczen)
    metr = {"tryb": "na-sucho", "paczka": f"id %% {modulo} = {reszta}",
            "bez_wylaczen_16": bez_wylaczen, **metr,
            "sekund": round(time.time() - t0, 1)}
    metr["przyklady_przepuszczonych"] = [
        {"eli": r["eli"], "typ": r["typ"], "jednostek": len(r["_frag"]),
         "pierwsze": [f"{n}: {t[:70]}" for n, t in r["_frag"][:3]]}
        for r in zebrane[:10]]
    DZIENNIK.mkdir(parents=True, exist_ok=True)
    (DZIENNIK / f"METRYKA-segmentacja-paczka-{reszta}-sucho.json").write_text(
        json.dumps(metr, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(metr, ensure_ascii=False, indent=1))
    return 0


def cofnij(pol, bieg: str, na_sucho_tryb: bool) -> int:
    """Usuwa dokładnie wiersze zarejestrowane pod danym biegiem — nic poza nimi.

    Kolejność: brzmienie → jednostka → indeks. Nie jest to zwykłe odwrócenie
    zapisu: `akty.jednostka.nr` ma klucz obcy `jednostka_nr_w_rejestrze` na
    `wspolne.indeks(nr)`, więc indeks musi wyjść PO jednostce. Próba w tej
    kolejności, co zapis, kończy się `ForeignKeyViolation` — stwierdzone
    uruchomieniem na partii próbnej, nie samą lekturą. Kasujemy
    wyłącznie po identyfikatorach z rejestru `naprawy.podjednostki_wstawione`,
    więc cudza paczka i dane zastane są nietykalne.
    """
    with pol.cursor() as k:
        k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
        ile = k.fetchone()[0]
        if na_sucho_tryb:
            k.execute("""SELECT count(*) FROM akty.brzmienie b
                          WHERE b.jednostka_id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                                    WHERE bieg=%s)""", (bieg,))
            brzmien = k.fetchone()[0]
            print(json.dumps({"bieg": bieg, "w_rejestrze": ile, "brzmien": brzmien,
                              "tryb": "na-sucho"}, ensure_ascii=False))
            return 0
        k.execute("""DELETE FROM akty.brzmienie
                      WHERE jednostka_id IN (SELECT id FROM naprawy.podjednostki_wstawione
                                              WHERE bieg=%s)""", (bieg,))
        usun_brzmien = k.rowcount
        k.execute("""DELETE FROM akty.jednostka
                      WHERE id IN (SELECT id FROM naprawy.podjednostki_wstawione WHERE bieg=%s)""",
                  (bieg,))
        usun_jedn = k.rowcount
        k.execute("""DELETE FROM wspolne.indeks
                      WHERE nr IN (SELECT nr FROM naprawy.podjednostki_wstawione WHERE bieg=%s)""",
                  (bieg,))
        usun_indeks = k.rowcount
        k.execute("DELETE FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
        usun_rej = k.rowcount
    pol.commit()
    print(json.dumps({"bieg": bieg, "w_rejestrze": ile, "usunieto_brzmien": usun_brzmien,
                      "usunieto_indeks": usun_indeks, "usunieto_jednostek": usun_jedn,
                      "usunieto_rejestr": usun_rej}, ensure_ascii=False))
    return 0


def wczytaj(pol, modulo: int, reszta: int, partia: int, bez_wylaczen: bool,
            limit_aktow: int, bieg: str | None) -> int:
    bieg = bieg or f"paczka{reszta}-{time.strftime('%Y%m%dT%H%M%S')}"
    S16.przygotuj_rejestr(pol)
    _, zebrane = przejrzyj(pol, modulo, reszta, bez_wylaczen)
    if limit_aktow:
        zebrane = zebrane[:limit_aktow]
    log = (DZIENNIK / f"segmentacja-paczka-{reszta}-{bieg}.log").open("w", encoding="utf-8")

    def wpisz(x: str) -> None:
        log.write(x + "\n"); log.flush(); print(x, flush=True)

    wpisz(f"bieg {bieg}: aktów do wstawienia {len(zebrane)}")
    wstawionych = 0
    for i in range(0, len(zebrane), partia):
        blok = zebrane[i:i + partia]
        wiersze = [w for row in blok for w in S16.wiersze_aktu(row)]
        with pol.cursor() as k:
            k.execute("""CREATE TEMP TABLE wsad (
                           akt_id bigint, numer_kanon text, oznaczenie text,
                           sciezka text, uchylony boolean, poziom text, pozycja int,
                           eli text, od date, do_ date, tekst text, zrodlo text)
                         ON COMMIT DROP""")
            with k.copy("COPY wsad FROM STDIN") as kopia:
                for w in wiersze:
                    kopia.write_row(w)
            k.execute("ANALYZE wsad")
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
            przed = k.fetchone()[0]
            k.execute(S16.CTE, {"pewnosc": S16.PEWNOSC, "bieg": bieg})
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
            wstawionych = k.fetchone()[0]
        pol.commit()
        wpisz(f"partia {i // partia + 1}: +{wstawionych - przed}, łącznie {wstawionych}")
    wpisz(json.dumps({"bieg": bieg, "aktow": len(zebrane),
                      "jednostek_wstawionych": wstawionych}, ensure_ascii=False))
    log.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modulo", type=int, default=5)
    ap.add_argument("--reszta", type=int, default=1)
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--cofnij", metavar="BIEG")
    ap.add_argument("--partia", type=int, default=200)
    ap.add_argument("--limit-aktow", type=int, default=0)
    ap.add_argument("--bieg", help="własny znacznik biegu (domyślnie z zegara)")
    ap.add_argument("--bez-wylaczen", action="store_true",
                    help="pomiń wyłączenia O-ocr i MP sprzed 2000 z zapytania 16")
    a = ap.parse_args()
    pol = psycopg.connect(DSN)
    pol.execute("SET statement_timeout = 0")
    if a.cofnij:
        return cofnij(pol, a.cofnij, a.na_sucho)
    if a.wczytaj:
        return wczytaj(pol, a.modulo, a.reszta, a.partia, a.bez_wylaczen,
                       a.limit_aktow, a.bieg)
    return na_sucho(pol, a.modulo, a.reszta, a.bez_wylaczen)


if __name__ == "__main__":
    raise SystemExit(main())

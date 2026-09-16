#!/usr/bin/env python3
"""Poziom najwyższy z rozbioru N6 tam, gdzie bramka 16 nie widzi znacznika.

Tor tekstowy (`16_segmentacja_aktow_w_mocy.py`) odrzuca 17 212 aktów z powodem
`brak-znacznika`: jego wyrażenie wymaga postaci `§ N.` albo `Art. N.` na początku
wiersza. Drugi, starszy rozbiór — `baza/segmentacja/segmentuj_przepisy.py` — czyta
te same teksty innym tokenizatorem: czyści wiersze ze śmieci, rozdziela przypis
wkompilowany w numer (`Art. 1129)` → art. 11 z odnośnikiem 29), rozwija indeks
górny i pomija nagłówki w cudzysłowie. Tam, gdzie bramka nie widzi nic, on widzi
jednostki.

**Zmierzone 17.09.2026 na 25 806 aktach z prawdą od wydawcy**, dla których bramka 16
odrzuca akt (opis w `dokumentacja/SEGMENTACJA-AKTOW-CENTRALNYCH.md`):

| grupa | aktów z prawdą | precyzja |
|---|---:|---:|
| rozbiór N6 łącznie | 25 806 | 0,9678 |
| N6 daje ciąg 1..k | 24 644 | 0,9894 |
| **N6 daje ciąg 1..k, a bramka mówi `brak-znacznika`** | **21 105** | **0,9920** |
| N6 daje kształt inny niż ciąg 1..k | 1 162 | 0,5103 |

Stąd bramka tego skryptu — obie części są konieczne, każda zmierzona osobno:

  * bramka 16 musi odrzucić akt **dokładnie** z powodem `brak-znacznika`. Gdy
    odrzuca z powodu numeracji, obydwa rozbiory widzą znaczniki i różnią się co do
    nich — spór, w którym N6 ma rację tylko w 0,96–0,979 (poniżej progu 0,98);
  * rozbiór N6 musi dać ciąg 1..k bez dziur, bez liter i bez indeksów górnych,
    k ≥ 2. Każdy inny kształt to 0,5103 i nie wchodzi.

Zapis addytywny: rejestr cofnięcia `naprawy.podjednostki_wstawione`, wpis
w `wspolne.dziennik_biegow`, akt odrzucony idzie do `wspolne.kolejka_reczna`
z jawnym powodem. Skrypt korzysta z zapytania wsadowego i oznaczeń skryptu 16,
żeby jednostka z tego toru była nieodróżnialna w bazie od jednostki z tamtego.

    python-lex baza/naprawy/27_jednostki_z_rozbioru_n6.py --na-sucho
    python-lex baza/naprawy/27_jednostki_z_rozbioru_n6.py --wczytaj [--partia N]
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import json
import os
import re
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
DZIENNIK = KORZEN / "dzienniki"
ETAP = "segmentacja-aktow-n6"
PEWNOSC = "rozbior-n6"

_spec = importlib.util.spec_from_file_location(
    "seg16", Path(__file__).with_name("16_segmentacja_aktow_w_mocy.py"))
seg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seg)

# Dwa akty ze śladem sąsiada w treści — wyłączone tak samo, jak w torze 16.
SLAD_SASIADA = seg.SLAD_SASIADA


def dsn() -> str:
    jawny = os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN")
    if jawny:
        return jawny
    haslo = (KORZEN / "bazy-danych/sekrety/lex_budowa.haslo").read_text().strip()
    return f"postgresql://lex_budowa:{haslo}@127.0.0.1:5432/lex"


SQL_KANDYDACI = """
SELECT a.id, a.eli, a.typ, a.pozycja,
       coalesce(a.wejscie_w_zycie, a.data_aktu) AS od,
       a.data_uchylenia AS do_,
       coalesce(t.odpowiada_stanowi_biezacemu, false) AS biez,
       t.tekst
  FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
 WHERE a.typ = ANY(%s)
   AND NOT EXISTS (SELECT 1 FROM akty.jednostka j WHERE j.akt_id = a.id)
"""


def zbadaj(row: dict) -> tuple[list[dict] | None, str]:
    """(jednostki N6, powod). Jednostki tylko wtedy, gdy obie bramki spełnione."""
    if row["eli"] in SLAD_SASIADA:
        return None, "slad-sasiada-do-przegladu"
    poziom = seg.POZIOM[row["typ"]]
    try:
        seg.potnij(poziom, row["tekst"] or "", row.get("pozycja"))
    except seg.Odrzut as o:
        if o.powod != "brak-znacznika":
            # Bramka 16 widzi znaczniki i odrzuca akt z powodu numeracji. Wtedy oba
            # rozbiory są w sporze, a N6 ma w nim rację w 0,96–0,979 — poniżej progu.
            return None, "bramka-16-odrzuca-inaczej-niz-brak-znacznika"
    else:
        return None, "bramka-16-przepuszcza"
    jedn = _jednostki_n6(row["tekst"], poziom)
    if jedn is None:
        return None, "n6-blad-rozbioru"
    if len(jedn) < 2:
        return None, "n6-mniej-niz-dwie-jednostki"
    numery = [j["numer"] for j in jedn]
    if set(numery) != {str(i) for i in range(1, len(numery) + 1)} or len(set(numery)) != len(numery):
        # Każdy kształt inny niż ciąg 1..k to precyzja 0,5103 — nie wchodzi.
        return None, "n6-nie-ciag-1..k"
    if numery != [str(i) for i in range(1, len(numery) + 1)]:
        # Zbiór jest ciągiem, ale w tekście numery stoją w innej kolejności — akt ma
        # rozsypany układ strony i nie wiadomo, gdzie kończy się która jednostka.
        return None, "n6-ciag-w-zlej-kolejnosci"
    if przeplot_lamow(jedn):
        # Numeracja bywa poprawna, a treść i tak zlepiona z dwóch łamów: „Nadzwyczajną
        # daninę obli-    4) O wysok". Zbiór numerów tego nie widzi, bo mierzy numery,
        # nie tekst. Taka jednostka wchodziłaby do `akty.brzmienie` jako sieczka.
        return None, "przeplot-lamow-w-tresci"
    od, do_ = row["od"], row["do_"]
    if od is not None and do_ is not None and do_ <= od:
        return None, "uchylenie-nie-pozniej-niz-wejscie"
    return jedn, ""


# Ślad przeplecionych łamów: słowo, kilka spacji, słowo — w wydobyciu jednołamowym
# takie odstępy nie występują, w dwułamowym są w każdym wierszu.
RE_LUKA_LAMU = re.compile(r"\S {3,}\S")
PROG_PRZEPLOTU = 1.0     # trafień na 1 000 znaków


def przeplot_lamow(jedn: list[dict]) -> bool:
    tekst = " ".join(j["tekst"] for j in jedn)
    if not tekst:
        return False
    return len(RE_LUKA_LAMU.findall(tekst)) / (len(tekst) / 1000) >= PROG_PRZEPLOTU


def _jednostki_n6(tekst: str, poziom: str) -> list[dict] | None:
    """Jednostki poziomu najwyższego z rozbioru N6, w kolejności z tekstu."""
    modul = seg.rozbior_n6.__globals__.get("_N6_ROZBIOR")
    if modul is None:
        seg.rozbior_n6(tekst, poziom)          # leniwy import modułu N6
        modul = seg.rozbior_n6.__globals__["_N6_ROZBIOR"]
    try:
        wszystkie = modul.segmentuj(tekst or "")
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return None
    return [j for j in wszystkie if j["typ"] == poziom]


def wiersze_aktu(row: dict) -> list[tuple]:
    """Wiersze wsadu — ta sama postać, co w torze 16."""
    poziom = seg.POZIOM[row["typ"]]
    zrodlo = "biezace" if row["biez"] else "historyczne"
    out = []
    for pozycja, j in enumerate(row["_jedn"], start=1):
        kanon = j["numer"]
        oznaczenie = seg.OZNACZENIE[poziom].format(kanon)
        # Rozbiór N6 zdejmuje nagłówek jednostki z treści, a brzmienie ma nieść
        # jednostkę w całości — tak samo jak fragment z toru 16.
        tekst = f"{oznaczenie} {j['tekst']}".rstrip()
        out.append((row["id"], kanon, oznaczenie, f"{poziom}.{kanon}",
                    bool(j.get("uchylony")), poziom, pozycja, row["eli"],
                    row["od"], row["do_"], tekst, zrodlo))
    return out


def przejrzyj(pol):
    zebrane, do_kolejki = [], []
    licz = collections.Counter()
    with pol.cursor(name="kand") as k:
        k.itersize = 300
        k.execute(SQL_KANDYDACI, (list(seg.POZIOM),))
        kolumny = [c.name for c in k.description]
        for r in k:
            row = dict(zip(kolumny, r))
            licz["kandydatow"] += 1
            jedn, powod = zbadaj(row)
            if jedn is None:
                licz["odrzut/" + powod] += 1
                if powod not in ("bramka-16-przepuszcza",
                                 "bramka-16-odrzuca-inaczej-niz-brak-znacznika"):
                    do_kolejki.append((row["id"], powod,
                                       {"eli": row["eli"], "typ": row["typ"]}))
                continue
            row["_jedn"] = jedn
            licz["przepuszczonych"] += 1
            licz["jednostek"] += len(jedn)
            zebrane.append(row)
    return zebrane, do_kolejki, licz


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--partia", type=int, default=300)
    a = ap.parse_args()
    if a.na_sucho == a.wczytaj:
        ap.error("podaj dokładnie jedno: --na-sucho albo --wczytaj")

    pol = psycopg.connect(dsn())
    pol.execute("SET statement_timeout = 0")
    if a.na_sucho:
        pol.execute("SET default_transaction_read_only = on")
    t0 = time.time()
    zebrane, do_kolejki, licz = przejrzyj(pol)
    metryka = {"etap": ETAP, "pewnosc": PEWNOSC,
               **{k: v for k, v in licz.most_common()},
               "sekund": round(time.time() - t0, 1)}
    if a.na_sucho:
        metryka["przyklady"] = [
            {"eli": r["eli"], "typ": r["typ"], "jednostek": len(r["_jedn"]),
             "pierwsze": [f"{j['numer']}: {j['tekst'][:60]}" for j in r["_jedn"][:3]]}
            for r in zebrane[:8]]
        print(json.dumps(metryka, ensure_ascii=False, indent=1))
        return 0

    bieg = time.strftime("%Y%m%dT%H%M%S") + "-n6"
    seg.przygotuj_rejestr(pol)
    with pol.cursor() as k:
        k.execute("""INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, metryka)
                     VALUES (%s, %s, now(), %s) RETURNING id""",
                  (ETAP, "baza/naprawy/27_jednostki_z_rozbioru_n6.py",
                   json.dumps({"bieg": bieg, "rejestr_cofniecia":
                               f"naprawy.podjednostki_wstawione WHERE bieg='{bieg}'"},
                              ensure_ascii=False)))
        bieg_id = k.fetchone()[0]
    pol.commit()

    wstawionych = 0
    for i in range(0, len(zebrane), a.partia):
        blok = zebrane[i:i + a.partia]
        wiersze = [w for row in blok for w in wiersze_aktu(row)]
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
            k.execute(seg.CTE, {"pewnosc": PEWNOSC, "bieg": bieg})
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s",
                      (bieg,))
            wstawionych = k.fetchone()[0]
        pol.commit()
        print(f"partia {i // a.partia + 1}: łącznie {wstawionych}", flush=True)

    with pol.cursor() as k:
        for akt_id, powod, dane in do_kolejki:
            k.execute("""INSERT INTO wspolne.kolejka_reczna
                           (etap, schemat, tabela, klucz, powod, dane)
                         SELECT %s, 'akty', 'akt', %s, %s, %s
                          WHERE NOT EXISTS (SELECT 1 FROM wspolne.kolejka_reczna q
                                             WHERE q.etap = %s AND q.klucz = %s
                                               AND q.powod = %s)""",
                      (ETAP, akt_id, powod, json.dumps(dane, ensure_ascii=False),
                       ETAP, akt_id, powod))
    pol.commit()

    metryka.update({"bieg": bieg, "bieg_id": bieg_id,
                    "jednostek_wstawionych": wstawionych,
                    "aktow_wstawionych": len(zebrane),
                    "aktow_do_kolejki": len(do_kolejki)})
    with pol.cursor() as k:
        k.execute("""UPDATE wspolne.dziennik_biegow
                        SET koniec = now(), wejscie = %s, wyjscie = %s,
                            odrzucone = %s, wynik = 'ok', metryka = metryka || %s::jsonb
                      WHERE id = %s""",
                  (len(zebrane) + len(do_kolejki), wstawionych, len(do_kolejki),
                   json.dumps(metryka, ensure_ascii=False), bieg_id))
    pol.commit()
    DZIENNIK.mkdir(parents=True, exist_ok=True)
    (DZIENNIK / "METRYKA-segmentacja-n6.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

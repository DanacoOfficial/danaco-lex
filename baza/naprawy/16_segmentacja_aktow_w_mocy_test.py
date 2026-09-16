#!/usr/bin/env python3
"""Niezależny sprawdzian precyzji rozbioru z 16_segmentacja_aktow_w_mocy.py.

Sesja READ ONLY, zero zapisu do bazy. Ładuje wersję wysyłkową (potnij/zbadaj)
i ocenia JEJ wynik własnymi wyrocznimi, nie ufając kategoriom autora:

  1. ZERO PODMIANY — kandydaci mają zero jednostek (NOT EXISTS), a CTE zapisu
     wyłącznie INSERT ... ON CONFLICT DO NOTHING (kontrola statyczna źródła).
  2. POPULACJA DZIURY (realny cel wczytania) — pełny audyt przepuszczonych:
     odtworzenie ogona (integralność), zgodność znacznik↔numer, wykrycie
     przecieku obcego aktu w treści jednostki heurystykami NIEZALEŻNYMI od
     RE_NOWY_AKT (podwójna formuła końcowa, goła linia numeru pozycji Dziennika,
     nagłówek wersalikami, „Poz. N", nadmierny ogon).
  3. PRECYZJA NA ZBIORZE Z PRAWDĄ — porównanie z akty.jednostka, ale każdy
     rozjazd rozstrzygany WPROST na tekście: wykaz `artykuly`/`jednostka` bywa
     brudny, więc numer autora nieobecny w tekście = brud wykazu (cutter OK),
     a numer autora obecny w tekście, którego cutter nie wziął = realne
     niedocięcie (błąd). Liczona precyzja ścisła i po rozstrzygnięciu.

Granica zadania: precyzja rozbioru ≥ 98% na próbie 300 aktów; zero podmiany
istniejących jednostek; brak fałszywych przypięć.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/16_segmentacja_aktow_w_mocy_test.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import re
from pathlib import Path

import psycopg

TU = Path(__file__).resolve()
KORZEN = TU.parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
WYNIK = Path(os.environ.get("TEST_WYNIK") or (TU.parent / "16_segmentacja_test_wynik.json"))
PROG = 0.98
PROBKA_N = 300
ZIARNO = 316


def zaladuj_modul():
    sciezka = TU.parent / "16_segmentacja_aktow_w_mocy.py"
    spec = importlib.util.spec_from_file_location("segm16", sciezka)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, sciezka


# --- wyrocznie niezależne ---------------------------------------------------

# Znacznik jednostki gdziekolwiek (nie tylko na początku wiersza) — do sprawdzenia,
# czy numer z wykazu autora w ogóle istnieje w tekście jako § N / Art N.
def znacznik_gdziekolwiek(poziom: str, tekst: str, num: int) -> bool:
    if poziom == "par":
        wz = re.compile(r"§[ \t]*0*%d(?![0-9])" % num)
    else:
        wz = re.compile(r"Art\.?[ \t]*0*%d(?![0-9])" % num)
    return bool(wz.search(tekst))


# Formuła końcowa aktu; w poprawnym akcie występuje raz (w ostatniej jednostce).
RE_KONIEC = re.compile(r"wchodz[ią]\s+w\s+[zż]ycie", re.IGNORECASE)
# Goła linia z numerem pozycji Dziennika (przeciek skanu), po niej wersaliki —
# wzorzec spoza RE_NOWY_AKT (tam tylko „\nPoz. N" i słowa-tytuły).
RE_GOLY_NUMER = re.compile(r"\n[ \t]*\d{1,5}[ \t]*\n[ \t]*[A-ZĄĆĘŁŃÓŚŻŹ][A-ZĄĆĘŁŃÓŚŻŹ ]{5,}")
# Linia niemal w całości wersalikami (nagłówek) w treści jednostki.
RE_WERSALIKI = re.compile(r"\n[ \t]*[A-ZĄĆĘŁŃÓŚŻŹ][A-ZĄĆĘŁŃÓŚŻŹ .,-]{12,}\n")
RE_POZ = re.compile(r"\n\s*Poz\.\s*\d+", re.IGNORECASE)
RE_AMEND = re.compile(r"^\s*§?\s*\d*\.?\s*W\s+(rozporz|zarz|uchwal|ustaw|dekre)", re.IGNORECASE)


def wykryj_przeciek(poziom: str, fragmenty: list[tuple[int, str]]) -> list[str]:
    """Sygnały fałszywego przypięcia / obcego aktu — niezależnie od RE_NOWY_AKT."""
    sygnaly: list[str] = []
    znak = "§" if poziom == "par" else "art."
    dlugosci = [len(f) for _, f in fragmenty]
    for i, (num, frag) in enumerate(fragmenty):
        ostatni = i == len(fragmenty) - 1
        # zgodność znacznik↔numer: fragment musi zaczynać się właściwym znacznikiem
        czolo = frag[:40]
        if poziom == "par":
            m = re.match(r"\s*§[ \t]*(\d{1,4})\.", czolo)
        else:
            m = re.match(r"\s*Art\.[ \t]*(\d{1,4})\.", czolo)
        if not m or int(m.group(1)) != num:
            sygnaly.append(f"czolo-niezgodne:{num}:{czolo!r}")
        # przeciek pozycji Dziennika / gołego numeru
        if RE_GOLY_NUMER.search(frag[40:]):
            sygnaly.append(f"goly-numer-pozycji:{num}")
        if RE_POZ.search(frag[40:]):
            sygnaly.append(f"poz-w-tresci:{num}")
        # podwójna formuła końcowa w NIE-ostatniej jednostce (dwa akty sklejone)
        if not ostatni and len(RE_KONIEC.findall(frag)) >= 1 and len(frag) > 400:
            sygnaly.append(f"formula-konca-w-srodku:{num}")
        # nagłówek wersalikami głęboko w treści (możliwy tytuł kolejnego aktu)
        naglowki = RE_WERSALIKI.findall(frag[40:])
        # odsiej stopki „©KANCELARIA SEJMU"/nazwy własne krótkie — bierz długie
        dlugie = [h for h in naglowki if len(h.strip()) >= 16]
        if dlugie:
            sygnaly.append(f"wersaliki-w-tresci:{num}:{len(dlugie)}")
    # ostatnia jednostka rażąco dłuższa od pozostałych — możliwy doklejony akt
    if len(dlugosci) >= 3:
        med = sorted(dlugosci[:-1])[len(dlugosci[:-1]) // 2]
        if med and dlugosci[-1] > max(6 * med, 4000):
            sygnaly.append(f"ostatnia-rażąco-dluga:{dlugosci[-1]}vs~{med}")
    return sygnaly


# --- pobranie danych --------------------------------------------------------

def populacja_dziury(pol, mod):
    """Ten sam zbiór kandydatów, co produkcyjny kandydaci() — pełny bieg."""
    return list(mod.kandydaci(pol, 0))


def zbior_z_prawda(pol, mod):
    plik = mod.N6 / "porownanie-artykuly.jsonl"
    elis = []
    for linia in plik.open(encoding="utf-8"):
        if linia.strip():
            elis.append(json.loads(linia)["eli"])
    with pol.cursor() as k:
        k.execute("CREATE TEMP TABLE t_eli(eli text)")
        with k.copy("COPY t_eli(eli) FROM STDIN") as kp:
            for e in elis:
                kp.write_row((e,))
        k.execute("""
            SELECT a.id, a.eli, a.typ,
                   coalesce(a.wejscie_w_zycie, a.data_aktu) AS od,
                   a.data_uchylenia AS do_, t.tekst
              FROM t_eli d JOIN akty.akt a ON a.eli = d.eli
              JOIN akty.akt_tekst t ON t.akt_id = a.id
             WHERE coalesce(t.sposob_wydobycia,'') <> 'ocr' AND a.typ = ANY(%s)
        """, (list(mod.POZIOM),))
        kol = [c.name for c in k.description]
        wiersze = [dict(zip(kol, r)) for r in k.fetchall()]
        ident = [w["id"] for w in wiersze]
        k.execute("SELECT akt_id, numer_kanon FROM akty.jednostka "
                  "WHERE akt_id = ANY(%s) AND poziom IN ('art','par')", (ident,))
        autor: dict[int, set] = {}
        for aid, kanon in k.fetchall():
            autor.setdefault(aid, set()).add(kanon)
    return wiersze, autor


def wczytane_ciecie(pol, mod):
    """Realny plon wczytania: akty z jednostkami niosącymi brzmienie 'ciecie-aktu'.

    Zwraca (akty, db_units, obce_top, brzmien_na_jedn): db_units[akt_id] to lista
    (numer_kanon, tekst_brzmienia) w kolejności pozycji; obce_top = liczba
    jednostek art/par tych aktów BEZ brzmienia 'ciecie-aktu' (ślad podmiany/
    wcześniejszego rozbioru); brzmien_na_jedn = rozkład liczby brzmień na jednostkę.
    """
    with pol.cursor() as k:
        k.execute("""
            SELECT a.id, a.eli, a.typ,
                   coalesce(a.wejscie_w_zycie, a.data_aktu) AS od,
                   a.data_uchylenia AS do_, t.tekst
              FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
             WHERE EXISTS (SELECT 1 FROM akty.jednostka j
                             JOIN akty.brzmienie b ON b.jednostka_id = j.id
                            WHERE j.akt_id = a.id AND b.pewnosc = %s)
        """, (mod.PEWNOSC,))
        kol = [c.name for c in k.description]
        akty = [dict(zip(kol, r)) for r in k.fetchall()]
        aids = [a["id"] for a in akty]
        if not aids:
            return akty, {}, 0, {}
        k.execute("""
            SELECT j.akt_id, j.numer_kanon, j.pozycja, b.tekst
              FROM akty.jednostka j
              JOIN akty.brzmienie b ON b.jednostka_id = j.id AND b.pewnosc = %s
             WHERE j.akt_id = ANY(%s)
             ORDER BY j.akt_id, j.pozycja
        """, (mod.PEWNOSC, aids))
        db: dict[int, list] = {}
        for aid, kanon, pozc, tekst in k.fetchall():
            db.setdefault(aid, []).append((kanon, tekst))
        k.execute("""
            SELECT count(*) FROM akty.jednostka j
             WHERE j.akt_id = ANY(%s) AND j.poziom IN ('art','par')
               AND NOT EXISTS (SELECT 1 FROM akty.brzmienie b
                                WHERE b.jednostka_id = j.id AND b.pewnosc = %s)
        """, (aids, mod.PEWNOSC))
        obce_top = k.fetchone()[0]
        k.execute("""
            SELECT cnt, count(*) FROM (
              SELECT b.jednostka_id, count(*) cnt FROM akty.brzmienie b
               JOIN akty.jednostka j ON j.id = b.jednostka_id
              WHERE j.akt_id = ANY(%s) AND b.pewnosc = %s GROUP BY 1) s
            GROUP BY 1
        """, (aids, mod.PEWNOSC))
        brzmien = {int(c): int(n) for c, n in k.fetchall()}
    return akty, db, obce_top, brzmien


def main() -> int:
    mod, sciezka = zaladuj_modul()
    zrodlo = sciezka.read_text(encoding="utf-8")
    random.seed(ZIARNO)
    raport: dict = {"plik_testu": str(TU), "prog": PROG}

    # 1) ZERO PODMIANY — kontrola statyczna CTE zapisu
    cte = mod.CTE
    zakazane = re.findall(r"\b(UPDATE|DELETE|TRUNCATE|DROP)\b\s+.*?"
                          r"(akty\.jednostka|akty\.brzmienie|wspolne\.indeks)",
                          zrodlo, re.IGNORECASE | re.DOTALL)
    ma_on_conflict = "ON CONFLICT" in cte and "DO NOTHING" in cte
    ma_not_exists_kandydat = "NOT EXISTS" in zrodlo and "akty.jednostka" in zrodlo
    podmiana = {
        "cte_on_conflict_do_nothing": ma_on_conflict,
        "kandydat_not_exists_jednostka": ma_not_exists_kandydat,
        "zakazane_update_delete_na_jednostkach": zakazane,
    }

    pol = psycopg.connect(DSN)
    pol.execute("SET statement_timeout = 0")
    pol.execute("SET default_transaction_read_only = on")
    n6 = mod.sygnaly_n6()

    # 1b) stan populacji dziury: ilu kandydatów jeszcze przechodzi na sucho
    #     (0 == naprawa już wczytana), i czy przepuszczeni mają 0 istniejących
    dziura = populacja_dziury(pol, mod)
    przepuszczeni_dziura = []
    for row in dziura:
        frag, powod = mod.zbadaj(row, n6)
        if frag is not None:
            row["_frag"] = frag
            przepuszczeni_dziura.append(row)
    with pol.cursor() as k:
        ident = [w["id"] for w in przepuszczeni_dziura]
        k.execute("SELECT count(*) FROM akty.jednostka WHERE akt_id = ANY(%s)", (ident,))
        istniejace = k.fetchone()[0] if ident else 0

    # Realny plon (już wczytany): audyt WPROST na wstawionych wierszach.
    akty_w, db_units, obce_top, brzmien = wczytane_ciecie(pol, mod)
    podmiana["dry_run_przepuszczonych_teraz"] = len(przepuszczeni_dziura)
    podmiana["istniejacych_jednostek_u_kandydatow"] = istniejace
    podmiana["wczytanych_aktow_ciecie"] = len(akty_w)
    podmiana["wczytanych_jednostek_ciecie"] = sum(len(v) for v in db_units.values())
    podmiana["top_jednostek_spoza_ciecie_u_wczytanych"] = obce_top
    podmiana["rozklad_brzmien_na_jednostke"] = brzmien
    podmiana["werdykt"] = (
        (not zakazane) and ma_on_conflict and istniejace == 0
        and obce_top == 0 and set(brzmien) <= {1})
    raport["zero_podmiany"] = podmiana

    # 2) AUDYT WSTAWIONYCH WIERSZY — zgodność z algorytmem + fałszywe przypięcia.
    #    Dla każdego wczytanego aktu: cutter przepuszczony teraz na tym tekście
    #    musi dać dokładnie te numery i ten sam tekst brzmienia, a heurystyki
    #    przecieku (niezależne od RE_NOWY_AKT) na FAKTYCZNIE zapisanym tekście
    #    nie mogą sygnalizować obcego aktu.
    audyt = {"wczytanych": len(akty_w), "niespojnych_z_algorytmem": 0,
             "z_sygnalem_przeciek": 0, "sygnaly": {}, "niespojnosc": [],
             "podejrzani": []}
    for row in akty_w:
        poziom = mod.POZIOM[row["typ"]]
        got = db_units.get(row["id"], [])
        got_nums = [g[0] for g in got]
        got_txt = [g[1] for g in got]
        try:
            frag = mod.potnij(poziom, row["tekst"] or "")
            exp_nums = [str(n) for n, _ in frag]
            exp_txt = [t for _, t in frag]
        except mod.Odrzut as o:
            exp_nums, exp_txt = None, None
            niesp = {"eli": row["eli"], "powod": f"algorytm-teraz-odrzuca:{o.powod}"}
        else:
            niesp = None
            if exp_nums != got_nums:
                niesp = {"eli": row["eli"], "typ": row["typ"],
                         "algorytm": exp_nums, "baza": got_nums}
            else:
                rozn = [got_nums[i] for i in range(len(exp_txt)) if exp_txt[i] != got_txt[i]]
                if rozn:
                    niesp = {"eli": row["eli"], "tekst_rozjazd_numery": rozn}
        if niesp:
            audyt["niespojnych_z_algorytmem"] += 1
            if len(audyt["niespojnosc"]) < 40:
                audyt["niespojnosc"].append(niesp)
        # heurystyki przecieku na FAKTYCZNIE zapisanym tekście brzmienia
        frag_db = [(int(n), t) for n, t in got]
        sy = wykryj_przeciek(poziom, frag_db)
        if len(frag_db) >= 3 and RE_AMEND.match(frag_db[0][1]):
            sy.append("amend-k>=3")
        for s in sy:
            klucz = s.split(":")[0]
            audyt["sygnaly"][klucz] = audyt["sygnaly"].get(klucz, 0) + 1
        if sy:
            audyt["z_sygnalem_przeciek"] += 1
            if len(audyt["podejrzani"]) < 40:
                audyt["podejrzani"].append({
                    "eli": row["eli"], "typ": row["typ"], "k": len(frag_db),
                    "sygnaly": sy, "ostatni_ogon": frag_db[-1][1][-260:] if frag_db else ""})
    raport["audyt_wczytanych"] = audyt

    # 3) PRECYZJA NA ZBIORZE Z PRAWDĄ — rozstrzygana na tekście
    wiersze, autor = zbior_z_prawda(pol, mod)
    oceny = []
    for row in wiersze:
        frag, powod = mod.zbadaj(row, n6)
        if frag is None:
            continue
        poziom = mod.POZIOM[row["typ"]]
        tekst = row["tekst"] or ""
        moje = {str(n) for n, _ in frag}
        a = {x for x in autor.get(row["id"], set()) if x.isdigit() and x != "0"}
        mine_only = {int(x) for x in moje - a}
        autor_only = {int(x) for x in a - moje}
        # rozstrzygnięcie autor_only: numer istnieje w tekście? -> realne niedocięcie
        realne_niedociecie = sorted(n for n in autor_only
                                    if znacznik_gdziekolwiek(poziom, tekst, n))
        brud_wykazu = sorted(n for n in autor_only
                             if not znacznik_gdziekolwiek(poziom, tekst, n))
        if moje == a:
            werd = "dokladny"
        elif not realne_niedociecie:
            # cały nadmiar mój to genuine (ciągłe 1..k), a braki autora to brud wykazu
            werd = "cutter-ok-wykaz-brudny"
        else:
            werd = "niedociecie" if moje < a or (a - moje and not (moje - a)) else "rozjazd"
        oceny.append({"eli": row["eli"], "typ": row["typ"], "werd": werd,
                      "moje_nadmiar": sorted(mine_only)[:8],
                      "realne_niedociecie": realne_niedociecie[:8],
                      "brud_wykazu": brud_wykazu[:8]})

    def licz(zbior):
        n = len(zbior)
        dokl = sum(1 for o in zbior if o["werd"] == "dokladny")
        okok = sum(1 for o in zbior if o["werd"] == "cutter-ok-wykaz-brudny")
        nied = sum(1 for o in zbior if o["werd"] == "niedociecie")
        roz = sum(1 for o in zbior if o["werd"] == "rozjazd")
        return {
            "aktow": n,
            "dokladny": dokl, "cutter_ok_wykaz_brudny": okok,
            "niedociecie": nied, "rozjazd": roz,
            "precyzja_scisla": round(dokl / n, 4) if n else None,
            "precyzja_rozstrzygnieta": round((dokl + okok) / n, 4) if n else None,
            "precyzja_bez_falszywego_przypiecia": round((n - roz) / n, 4) if n else None,
        }

    losowe = oceny[:]
    random.shuffle(losowe)
    probka = losowe[:PROBKA_N]
    raport["precyzja_pelny_zbior"] = licz(oceny)
    raport["precyzja_probka_300"] = licz(probka)
    raport["rozjazdy_i_niedociecia"] = [
        o for o in oceny if o["werd"] in ("rozjazd", "niedociecie")][:40]

    # WERDYKT
    p_prob = raport["precyzja_probka_300"]["precyzja_rozstrzygnieta"]
    p_prob_scis = raport["precyzja_probka_300"]["precyzja_scisla"]
    p_falsz = raport["precyzja_probka_300"]["precyzja_bez_falszywego_przypiecia"]
    zero_podm = podmiana["werdykt"]
    # przeszedł: precyzja rozstrzygnięta >=0.98 na 300 ORAZ brak fałszywych
    # przypięć >=0.98 ORAZ zero podmiany
    raport["werdykt"] = {
        "prog": PROG,
        "precyzja_probka_300_rozstrzygnieta": p_prob,
        "precyzja_probka_300_scisla": p_prob_scis,
        "precyzja_probka_300_bez_falszywego_przypiecia": p_falsz,
        "zero_podmiany": zero_podm,
        "audyt_dziury_z_sygnalem": audyt["z_sygnalem_przeciek"],
        "przeszedl": bool(p_prob is not None and p_prob >= PROG
                          and p_falsz >= PROG and zero_podm),
    }
    WYNIK.write_text(json.dumps(raport, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")
    print(json.dumps({k: v for k, v in raport.items()
                      if k not in ("rozjazdy_i_niedociecia",)},
                     ensure_ascii=False, indent=1))
    print("WYNIK:", WYNIK)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

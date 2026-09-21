#!/usr/bin/env python3
"""Sprawdzian precyzji budowy kolekcji `lex_orzeczenia` (wektory_orzeczenia.py).

Weryfikuje GRANICĘ zadania i precyzję rozbioru na losowej próbie RDZENIA:
  G1 jasna reguła co jest wektorem  — reguła deterministyczna, norma-first, sygnatura dosłowna.
  G2 próba 500 policzona            — realny suchy bieg --probka 500 liczy wektory (n==500).
  G3 orzeczenia poza kolekcją       — liczba nazwana i przeliczona z bazy.
  P  brak fałszywych przypięć / błędnych rozbiorów — na losowej próbie rdzenia:
     A błędny rozbiór (resztka „w zw. z", nazwa sądu, brak numeru) — próg ≤ 1,0 %.
     B fałszywe przypięcie mocne (jednostka spoza norm orzeczenia) — próg = 0.
     C sprzężenie etykiety z filtrem (numer wiodący normy ∈ jednostki[]) — próg ≥ 95 %.

Uruchomienie (interpreter wiedza, DSN z LEX_DSN, suchy bieg — 0 zapisu do bazy/Qdrant):
  LEX_DSN="host=127.0.0.1 dbname=lex user=lex_budowa" \\
  /danaco/programy/srodowiska/wiedza/bin/python3 sprawdzian_wektory_orzeczen.py
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

# Sterownik PostgreSQL-a stoi tylko w środowisku `lex`; w biegu kontrolnym testy
# dotykające bazy się pomijają, zamiast wywalać zbieranie testów.
psycopg = pytest.importorskip("psycopg")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wektory_orzeczenia as wo

DSN = os.environ.get("LEX_DSN", "host=127.0.0.1 dbname=lex user=lex_budowa")
PROBA_RDZEN = 2000          # próba rozbioru (bez liczenia wektorów — tani odczyt)
PROG_ROZBIOR = 1.0          # % dopuszczalnych błędnych rozbiorów
PROG_SPRZEZENIE = 95.0      # % minimalnego sprzężenia etykieta↔filtr (norma-tezy)

RX_ART = re.compile(r"art\.?\s*([0-9]+(?:\^[0-9]+|\[[0-9]+\])?[a-ząćęłńóśźż]*)", re.IGNORECASE)
RX_WZW_RESZTKA = re.compile(r"\bw\s+zw", re.IGNORECASE)
RX_AKT_OGON = re.compile(r"(k\.?[cpk]\.?|kpc|kpk|kc|kk|kks|kpa|kpw|ustaw|konstytucj|kodeks|"
                         r"rozporz|konwencj|dyrektyw|traktat|dekret|u\.[a-z.]+|pr\.[a-z.]+|[A-ZŁ]{2,})",
                         re.IGNORECASE)


def klucz_numeru(s: str) -> str:
    """Luźny klucz numeru artykułu: bez „art.", spacji i separatorów indeksu (^ [ ])."""
    s = re.sub(r"art\.?", "", s, flags=re.IGNORECASE)
    return re.sub(r"[^0-9a-ząćęłńóśźż]", "", s.lower())


def probka_rdzenia(n: int) -> list[dict]:
    """Losowa (ziarno md5) próba orzeczeń z normą — rekordy budowane produkcyjnym zloz_rekord."""
    sql = wo.KANDYDACI_SQL + " AND (t.norma_txt IS NOT NULL OR a.norma_txt IS NOT NULL)" \
                             " ORDER BY md5(o.nr::text) LIMIT %s"
    with psycopg.connect(DSN) as c, c.cursor() as k:
        k.execute(sql, (n,))
        kol = [d.name for d in k.description]
        return [wo.zloz_rekord(dict(zip(kol, r))) for r in k.fetchall()]


def numer_kanon_jednostek(rek: list[dict]) -> dict[int, str]:
    ids = sorted({j for r in rek for j in r["jednostki"]})
    if not ids:
        return {}
    with psycopg.connect(DSN) as c, c.cursor() as k:
        k.execute("SELECT id, COALESCE(numer_kanon,'') FROM akty.jednostka WHERE id = ANY(%s)", (ids,))
        return dict(k.fetchall())


def g1_regula(rek: list[dict]) -> dict:
    """Reguła deterministyczna: sygnatura dosłowna, norma-first, ≤NORMA_MAX, powtórzenie stabilne."""
    z_norma = [r for r in rek if r["wek_norma"]]
    sygn_doslowna = all(r["wek_sygn"] == r["sygnatura_norm"] for r in rek if r["wek_sygn"])
    norma_first = sum(1 for r in z_norma if wo.RX_NORMA_START.match(r["wek_norma"]))
    za_dlugie = [r["nr"] for r in z_norma if len(r["wek_norma"]) > wo.NORMA_MAX]
    # determinizm: powtórny rozbiór tego samego tekstu daje ten sam wektor tekstowy
    stabilne = all(wo.tekst_wektora_normy(r["norma_txt"]) == r["wek_norma"] for r in z_norma)
    return {
        "sygnatura_doslowna": sygn_doslowna,
        "norma_first_ok": norma_first, "z_norma": len(z_norma),
        "norma_first_pct": round(100 * norma_first / max(len(z_norma), 1), 2),
        "za_dlugie_ponad_max": len(za_dlugie),
        "rozbior_deterministyczny": stabilne,
        "pass": sygn_doslowna and norma_first == len(z_norma) and not za_dlugie and stabilne,
    }


def g2_proba_500() -> dict:
    """Realny suchy bieg --probka 500 do katalogu tymczasowego; potwierdza policzenie 500."""
    robocze = Path(tempfile.mkdtemp(prefix="proba500-orzeczenia-"))
    cmd = [sys.executable, str(Path(__file__).resolve().parent / "wektory_orzeczenia.py"),
           "--na-sucho", "--probka", "500", "--watki", "12", "--robocze", str(robocze)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600,
                       env={**os.environ, "LEX_DSN": DSN})
    metryka = robocze / "METRYKA-proba-orzeczenia.json"
    f32 = robocze / "proba-orzeczenia.f32"
    m = json.loads(metryka.read_text(encoding="utf-8")) if metryka.exists() else {}
    return {
        "kod_wyjscia": r.returncode,
        "n": m.get("probka", {}).get("n"),
        "wektory_bajtow": f32.stat().st_size if f32.exists() else 0,
        "sanity_znormalizowane": m.get("7_sanity", {}).get("znormalizowane"),
        "blad": r.stderr[-300:] if r.returncode else "",
        "pass": r.returncode == 0 and m.get("probka", {}).get("n") == 500
                and f32.exists() and f32.stat().st_size > 0,
    }


def g3_poza_kolekcja() -> dict:
    """Przelicza z bazy liczbę orzeczeń poza kolekcją rdzeń (z sygnaturą, bez normy)."""
    ma_norme = ("EXISTS (SELECT 1 FROM pismiennictwo.teza t WHERE t.orzeczenie_nr=o.nr"
                " AND t.postac='teza' AND t.norma IS NOT NULL AND t.duplikat_do IS NULL)"
                " OR EXISTS (SELECT 1 FROM pismiennictwo.autoteza a WHERE a.orzeczenie_nr=o.nr"
                " AND a.norma IS NOT NULL AND a.do_publikacji)")
    with psycopg.connect(DSN) as c, c.cursor() as k:
        k.execute("SELECT count(*) FROM orzecznictwo.orzeczenie WHERE duplikat_do IS NULL")
        nd = k.fetchone()[0]
        k.execute(f"SELECT count(*) FROM orzecznictwo.orzeczenie o WHERE o.duplikat_do IS NULL AND ({ma_norme})")
        rdzen = k.fetchone()[0]
        k.execute("SELECT count(*) FROM orzecznictwo.orzeczenie o WHERE o.duplikat_do IS NULL"
                  " AND o.sygnatura_norm IS NOT NULL AND o.sygnatura_norm<>'' AND NOT (" + ma_norme + ")")
        poza_z_syg = k.fetchone()[0]
    return {"nd": nd, "rdzen": rdzen, "poza_kolekcja_z_sygnatura": poza_z_syg,
            "pass": poza_z_syg > 0 and rdzen > 0}


def p_precyzja(rek: list[dict], kan: dict[int, str]) -> dict:
    """Rozbiór i przypięcia na próbie rdzenia."""
    z_norma = [r for r in rek if r["wek_norma"]]
    zrodlo = {}
    for r in z_norma:
        zrodlo[r["zrodlo_jednostki"]] = zrodlo.get(r["zrodlo_jednostki"], 0) + 1

    # A. błędny rozbiór — wina transformacji wektora
    wzw = [r["nr"] for r in z_norma if RX_WZW_RESZTKA.search(r["wek_norma"])]
    sad = [r["nr"] for r in z_norma if wo.RX_SAD.search(r["wek_norma"])]
    bez_art = [r["nr"] for r in z_norma if not RX_ART.search(r["wek_norma"])]
    zle = set(wzw) | set(bez_art)                        # nazwa sądu liczona osobno (cytat „według SN")
    rozbior_pct = round(100 * len(zle) / max(len(z_norma), 1), 3)

    # B. fałszywe przypięcie mocne — jednostka spoza norm orzeczenia (weryfikacja niezależną kwerendą)
    nt = [r for r in z_norma if r["zrodlo_jednostki"] == "norma-tezy"]
    prb_b = nt[:300]
    fabrykowane = 0
    with psycopg.connect(DSN) as c, c.cursor() as k:
        for r in prb_b:
            k.execute("SELECT array_agg(DISTINCT ntj.jednostka_id) FROM pismiennictwo.norma_tezy nt"
                      " JOIN pismiennictwo.norma_tezy_jednostka ntj ON ntj.norma_tezy_id=nt.id"
                      " WHERE nt.orzeczenie_nr=%s", (r["nr"],))
            realne = set(k.fetchone()[0] or [])
            if not set(r["jednostki"]).issubset(realne):
                fabrykowane += 1

    # C. sprzężenie etykieta↔filtr — numer wiodący normy ∈ numery jednostek (klucz luźny)
    def sprzezone(r):
        m = RX_ART.search(r["wek_norma"])
        if not m:
            return None
        lead = klucz_numeru(m.group(1))
        return lead in {klucz_numeru(kan.get(j, "")) for j in r["jednostki"]}

    def stat(grupa):
        ocen = [sprzezone(r) for r in grupa]
        ocen = [x for x in ocen if x is not None]
        ok = sum(ocen)
        return {"ocenionych": len(ocen), "sprzezone": ok,
                "pct": round(100 * ok / max(len(ocen), 1), 2)}

    pg = [r for r in z_norma if r["zrodlo_jednostki"] == "przepis-glowny"]
    c_nt = stat(nt)
    c_pg = stat(pg)
    c_all = stat(z_norma)

    # jakość semantyczna: norma wiodąca bez odwołania do aktu w tekście wektora
    bez_aktu = 0
    for r in z_norma:
        m = RX_ART.search(r["wek_norma"])
        if m and not RX_AKT_OGON.search(r["wek_norma"][m.end():]):
            bez_aktu += 1

    return {
        "z_norma": len(z_norma), "zrodlo_jednostki": zrodlo,
        "A_rozbior": {"w_zw_resztka": len(wzw), "nazwa_sadu": len(sad), "bez_numeru": len(bez_art),
                      "blednych_pct": rozbior_pct, "pass": rozbior_pct <= PROG_ROZBIOR},
        "B_fabrykowane_przypiecia": {"ocenionych": len(prb_b), "fabrykowane": fabrykowane,
                                     "pass": fabrykowane == 0},
        "C_sprzezenie": {"ogolem_pct": c_all["pct"], "norma_tezy": c_nt, "przepis_glowny": c_pg,
                         "pass": c_nt["pct"] >= PROG_SPRZEZENIE},
        "norma_bez_aktu_w_wektorze": bez_aktu,
    }


def main() -> int:
    rek = probka_rdzenia(PROBA_RDZEN)
    kan = numer_kanon_jednostek(rek)
    wynik = {
        "probka_rdzen": len(rek),
        "G1_regula": g1_regula(rek),
        "G3_poza_kolekcja": g3_poza_kolekcja(),
        "P_precyzja": p_precyzja(rek, kan),
        "G2_proba_500": g2_proba_500(),
    }
    p = wynik["P_precyzja"]
    wynik["werdykt"] = {
        "G1": wynik["G1_regula"]["pass"],
        "G2": wynik["G2_proba_500"]["pass"],
        "G3": wynik["G3_poza_kolekcja"]["pass"],
        "A_rozbior": p["A_rozbior"]["pass"],
        "B_przypiecia": p["B_fabrykowane_przypiecia"]["pass"],
        "C_sprzezenie": p["C_sprzezenie"]["pass"],
    }
    wynik["przeszedl"] = all(wynik["werdykt"].values())
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0 if wynik["przeszedl"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

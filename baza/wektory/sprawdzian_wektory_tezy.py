#!/usr/bin/env python3
"""Sprawdzian precyzji suchego biegu `wektory_tezy.py` — granica Etapu 7.

Weryfikuje trzy warunki odbioru na wyniku suchego biegu (etykieta + wektor):
  1. próba (≥500 tez) policzona od końca do końca, z oszacowanym czasem pełnego biegu;
  2. ładunek punktu zgodny z torem zapytań (Etap 8): jednostka_id (głos), jednostki_id[]
     (filtr), orzeczenia_nr[], teza_ref[], eli — indeksy ładunku są całkowite;
  3. brak fałszywych przypięć / błędnych rozbiorów na losowej próbie — mierzone niezależnie
     od funkcji skryptu, po stabilnej `akty.jednostka` i po żywej `norma_tezy_jednostka`.

Precyzja przypięcia = punktów poprawnych / punktów weryfikowalnych. Kontrole strukturalne
(kontrakt ładunku, dedup, sha, norma wektora) mają zerową tolerancję.

Uruchomienie (interpreter lex — psycopg; etap wektor woła się osobno interpreterem wiedza):
  LEX_DSN="host=127.0.0.1 dbname=lex user=lex_budowa" \\
  /danaco/programy/srodowiska/lex/bin/python3 baza/wektory/sprawdzian_wektory_tezy.py \\
      --etykiety <plik.jsonl> --wektory <plik.f32>
"""
from __future__ import annotations

import argparse
import array
import json
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import wektory_tezy as wt  # skrypt naprawy w tym samym katalogu

KORZEN = Path(__file__).resolve().parents[2]
PY_LEX = "/danaco/programy/srodowiska/lex/bin/python3"
PY_WIEDZA = "/danaco/programy/srodowiska/wiedza/bin/python3"
SKRYPT = KORZEN / "baza" / "wektory" / "wektory_tezy.py"

WYMIAR = 1024
PROBA_DB = 400          # losowa próba punktów do kontroli przypięcia w bazie
PROBA_WEKTOR = 64       # ile wektorów sprawdzić na normę L2
ZIARNO = 20260915       # ziarno próby (jak w zestawie kontrolnym Etapu 0)
PROG_BLEDU = 0.01       # dopuszczalny udział błędnych przypięć/rozbiorów
PROG_WERYFIKOWALNYCH = 0.80  # poniżej tego próba jest niekonkluzywna
INDEKSY_CALKOWITE = ("jednostka_id", "jednostki_id", "orzeczenia_nr")

_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


def plaski(s: str | None) -> str:
    """Postać porównawcza niezależna od skryptu: same znaki alfanumeryczne, indeks górny → cyfra.

    „398⁹" i „398^9" i „3989" schodzą do „3989"; „59 ust. 4" i „59_ust4" do „59ust4";
    „§ 2" do „2". Nie usuwa liter ust/pkt/lit, więc poziom podjednostki nie ginie.
    """
    s = (s or "").translate(_SUP).lower()
    return "".join(ch for ch in s if ch.isalnum())


def wczytaj_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open(encoding="utf-8") if l.strip()]


# ─────────────────────────── kontrole na plikach ────────────────────────────

def test_liczba_i_wymiar(pkty: list[dict], wek: Path) -> list[str]:
    b: list[str] = []
    bajtow = wek.stat().st_size
    if bajtow % (WYMIAR * 4):
        b.append(f"plik wektorów nie dzieli się na wymiar {WYMIAR}: {bajtow} B")
    n_wek = bajtow // (WYMIAR * 4)
    if n_wek != len(pkty):
        b.append(f"wektorów {n_wek} ≠ punktów {len(pkty)}")
    return b


def test_dedup_i_sha(pkty: list[dict]) -> list[str]:
    b: list[str] = []
    shy = [p["etykieta_sha"] for p in pkty]
    if len(set(shy)) != len(shy):
        b.append(f"dedup naruszony: {len(shy) - len(set(shy))} powtórzonych etykieta_sha")
    zle = sum(1 for p in pkty if wt.sha(p["etykieta"]) != p["etykieta_sha"])
    if zle:
        b.append(f"etykieta_sha nie zgadza się z sha(etykieta) w {zle} punktach")
    zle_zn = sum(1 for p in pkty if p.get("znakow") != len(p["etykieta"]))
    if zle_zn:
        b.append(f"pole znakow ≠ len(etykieta) w {zle_zn} punktach")
    return b


def test_ladunek_kontrakt(pkty: list[dict]) -> list[str]:
    """Ładunek zgodny z torem zapytań Etapu 8: pola głosu i filtra obecne i całkowite."""
    b: list[str] = []
    braki = zle_typy = poza_lista = zle_c1 = dlugie_c3 = zle_flagi = 0
    for p in pkty:
        ld = p.get("payload") or {}
        for pole in INDEKSY_CALKOWITE + ("teza_ref", "eli"):
            if pole not in ld:
                braki += 1
                break
        ji = ld.get("jednostka_id")
        jl = ld.get("jednostki_id")
        if not isinstance(ji, int) or not isinstance(jl, list) or not jl \
                or not all(isinstance(x, int) for x in jl):
            zle_typy += 1
        elif ji not in jl:
            poza_lista += 1
        if not all(isinstance(x, int) for x in (ld.get("orzeczenia_nr") or [])):
            zle_typy += 1
        c = p["etykieta"].split(" · ")
        if not c or not c[0].startswith("art. "):
            zle_c1 += 1
        if len(c) >= 3 and len(c[-1]) > 150:
            dlugie_c3 += 1
        if not set(ld.get("flagi") or []) <= {"kontrola-cytatu"}:
            zle_flagi += 1
    if braki:
        b.append(f"{braki} ładunków bez wymaganego pola (jednostka_id/jednostki_id/orzeczenia_nr/teza_ref/eli)")
    if zle_typy:
        b.append(f"{zle_typy} ładunków z niecałkowitym indeksem ładunku")
    if poza_lista:
        b.append(f"{poza_lista} ładunków, w których jednostka_id ∉ jednostki_id (głos nie trafia w filtr)")
    if zle_c1:
        b.append(f"{zle_c1} etykiet bez członu 1 art. …")
    if dlugie_c3:
        b.append(f"{dlugie_c3} etykiet z tezą dłuższą niż 150 znaków (skroc naruszony)")
    if zle_flagi:
        b.append(f"{zle_flagi} ładunków z nieznaną flagą")
    return b


def test_norma_wektora(wek: Path, n: int) -> list[str]:
    """L2 wybranych wektorów ≈ 1,0 (kosinus w Qdrant wymaga znormalizowanych)."""
    b: list[str] = []
    total = wek.stat().st_size // (WYMIAR * 4)
    if total == 0:
        return ["plik wektorów pusty"]
    rnd = random.Random(ZIARNO)
    idx = sorted(rnd.sample(range(total), min(n, total)))
    zle = 0
    with wek.open("rb") as f:
        for i in idx:
            f.seek(i * WYMIAR * 4)
            v = array.array("f")
            v.frombytes(f.read(WYMIAR * 4))
            norma = sum(x * x for x in v) ** 0.5
            if abs(norma - 1.0) > 1e-3:
                zle += 1
    if zle:
        b.append(f"{zle}/{len(idx)} wektorów z normą L2 poza [0.999, 1.001]")
    return b


# ─────────────────── precyzja przypięcia (baza, niezależnie) ─────────────────

def test_precyzja_przypiec(pkty: list[dict], bieg: str) -> dict:
    """Losowa próba: czy jednostka_id pina artykuł pokazany w członie 1 i rozbiór jest wierny.

    Weryfikacja niezależna od funkcji skryptu: `akty.jednostka` (stabilna) daje kanoniczny
    numer pod payload.jednostka_id, `norma_tezy_jednostka` (żywa) daje numer i dopisek tezy.
    Punkt weryfikowalny = teza ma w tym biegu wiodącą normę do warstwy 1.
    """
    import psycopg
    from psycopg.rows import dict_row

    rnd = random.Random(ZIARNO)
    proba = rnd.sample(pkty, min(PROBA_DB, len(pkty)))
    con = psycopg.connect(os.environ["LEX_DSN"], row_factory=dict_row)
    cur = con.cursor()

    wer = poprawnych = dangling = pin_blad = rozbior_blad = id_blad = nieweryf = 0
    przyklady: list[dict] = []
    for p in proba:
        ld = p["payload"]
        jid = ld["jednostka_id"]
        rdzen = p["etykieta"].split(" · ")[0][len("art. "):]
        # stabilny numer kanoniczny artykułu, który pina payload.jednostka_id
        cur.execute("SELECT numer_kanon FROM akty.jednostka WHERE id=%s", (jid,))
        aj = cur.fetchone()
        # żywa wiodąca norma tezy tego punktu (po min(teza/autoteza)_pk pliku)
        if p.get("teza_pk") is not None:
            cur.execute(
                "SELECT w.jednostka_id, w.numer_kanon, w.dopisek "
                "FROM pismiennictwo.norma_tezy nt "
                "JOIN pismiennictwo.norma_tezy_jednostka w ON w.norma_tezy_id=nt.id "
                "  AND w.czlon_wiodacy AND w.do_warstwy_1 "
                "WHERE nt.teza_id=%s AND nt.bieg=%s", (p["teza_pk"], bieg))
        else:
            cur.execute(
                "SELECT w.jednostka_id, w.numer_kanon, w.dopisek "
                "FROM pismiennictwo.norma_tezy nt "
                "JOIN pismiennictwo.norma_tezy_jednostka w ON w.norma_tezy_id=nt.id "
                "  AND w.czlon_wiodacy AND w.do_warstwy_1 "
                "WHERE nt.autoteza_id=%s AND nt.bieg=%s", (p["autoteza_pk"], bieg))
        w = cur.fetchone()
        if w is None:
            nieweryf += 1
            continue
        wer += 1
        blad = None
        if aj is None:
            dangling += 1
            blad = "dangling"
        elif plaski(w["numer_kanon"]) != plaski(aj["numer_kanon"]):
            pin_blad += 1
            blad = "pin"
        elif plaski(rdzen) != plaski(w["numer_kanon"]) + plaski(w["dopisek"]):
            rozbior_blad += 1
            blad = "rozbior"
        elif jid != w["jednostka_id"]:
            id_blad += 1
            blad = "id"
        else:
            poprawnych += 1
        if blad and len(przyklady) < 12:
            przyklady.append({"blad": blad, "punkt_id": p["punkt_id"], "czlon1": rdzen[:60],
                              "payload_jid": jid, "db_jid": w["jednostka_id"],
                              "db_numer": w["numer_kanon"], "db_dopisek": w["dopisek"],
                              "aj_numer": (aj or {}).get("numer_kanon")})
    con.close()
    precyzja = poprawnych / wer if wer else 0.0
    return {"proba": len(proba), "weryfikowalnych": wer, "poprawnych": poprawnych,
            "dangling": dangling, "pin_blad": pin_blad, "rozbior_blad": rozbior_blad,
            "id_blad": id_blad, "nieweryfikowalnych": nieweryf,
            "precyzja": round(precyzja, 4), "przyklady_bledow": przyklady}


def test_artefakty_tezy(pkty: list[dict]) -> dict:
    """Miara jakości członu 3 (nie bramka odbioru): ślady markdown/OCR z teza-yaml."""
    rx = re.compile(r"\*\*|__|^#{1,3}\s|Teza\s*\d+\s*:", re.MULTILINE)
    n = sum(1 for p in pkty if rx.search(p["etykieta"].split(" · ")[-1]))
    return {"z_artefaktem_md": n, "udzial": round(n / len(pkty), 4) if pkty else 0.0}


# ─────────────── próba 500 + oszacowany czas (osobne interpretery) ───────────

def test_proba_500() -> dict:
    """Bieg końca-do-końca na 500 tezach: etykieta (lex) → wektor (wiedza), z odczytem czasu."""
    wy = Path(tempfile.mkdtemp(prefix="proba500-", dir=os.environ.get(
        "SCRATCH", "/danaco/uzytkownik/danaco-root/tmp")))
    srodowisko = dict(os.environ)

    def bieg(py: str, *arg: str) -> dict:
        r = subprocess.run([py, str(SKRYPT), *arg, "--probka", "500", "--wy", str(wy)],
                           cwd=str(KORZEN), env=srodowisko, capture_output=True, text=True, timeout=900)
        linie = [l for l in r.stdout.splitlines() if l.strip().startswith("{")]
        if not linie:
            raise RuntimeError(f"brak JSON z {arg[0]}: rc={r.returncode} err={r.stderr[-400:]}")
        return json.loads(linie[-1])

    et = bieg(PY_LEX, "etykieta")
    we = bieg(PY_WIEDZA, "wektor", "--watki", "8")
    ok = (et.get("wierszy_zrodla") == 500
          and et.get("punktow", 0) > 0
          and we.get("etykiet", 0) == et.get("punktow")
          and we.get("policzone_teraz", 0) == we.get("etykiet")
          and we.get("etykiet_na_sekunde", 0) > 0
          and we.get("szac_min_120350_pkt", 0) > 0
          and we.get("szac_min_158187_pkt", 0) > 0)
    return {"ok": bool(ok), "etykieta": et, "wektor": we, "katalog": str(wy)}


# ─────────────────────────────────── wejście ────────────────────────────────

def main() -> int:
    p = argparse.ArgumentParser(description="Sprawdzian precyzji suchego biegu wektory_tezy.")
    sp = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/" \
         "cf475d36-d472-4998-9ba1-08f9f4815491/scratchpad"
    p.add_argument("--etykiety", default=f"{sp}/etykiety-tezy-v1-probka.jsonl")
    p.add_argument("--wektory", default=f"{sp}/wektory-tezy-v1-probka.f32")
    p.add_argument("--bieg", default="2026-09-15-b")
    p.add_argument("--bez-500", action="store_true", help="pomiń bieg 500 (sam pomiar na plikach)")
    a = p.parse_args()

    etyk, wek = Path(a.etykiety), Path(a.wektory)
    pkty = wczytaj_jsonl(etyk)

    strukturalne: list[str] = []
    strukturalne += test_liczba_i_wymiar(pkty, wek)
    strukturalne += test_dedup_i_sha(pkty)
    strukturalne += test_ladunek_kontrakt(pkty)
    strukturalne += test_norma_wektora(wek, PROBA_WEKTOR)

    przypiecia = test_precyzja_przypiec(pkty, a.bieg)
    artefakty = test_artefakty_tezy(pkty)
    proba500 = {"ok": None, "pominieto": True} if a.bez_500 else test_proba_500()

    udzial_bledu = ((przypiecia["dangling"] + przypiecia["pin_blad"] + przypiecia["rozbior_blad"])
                    / przypiecia["weryfikowalnych"]) if przypiecia["weryfikowalnych"] else 1.0
    udzial_weryf = (przypiecia["weryfikowalnych"] / przypiecia["proba"]) if przypiecia["proba"] else 0.0

    przeszedl = (
        not strukturalne
        and udzial_weryf >= PROG_WERYFIKOWALNYCH
        and udzial_bledu <= PROG_BLEDU
        and (a.bez_500 or proba500.get("ok"))
    )
    wynik = {
        "przeszedl": bool(przeszedl),
        "precyzja_przypiecia": przypiecia["precyzja"],
        "udzial_bledu": round(udzial_bledu, 4),
        "udzial_weryfikowalnych": round(udzial_weryf, 4),
        "punktow": len(pkty),
        "strukturalne_bledy": strukturalne,
        "przypiecia": przypiecia,
        "artefakty_tezy": artefakty,
        "proba_500": proba500,
        "progi": {"blad": PROG_BLEDU, "weryfikowalne": PROG_WERYFIKOWALNYCH},
    }
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0 if przeszedl else 1


if __name__ == "__main__":
    raise SystemExit(main())

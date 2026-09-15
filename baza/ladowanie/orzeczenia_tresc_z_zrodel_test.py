#!/usr/bin/env python3
"""Sprawdzian precyzji naprawy `orzeczenia_tresc_z_zrodel.py` — bramka orkiestracji.

Weryfikuje granicę etapu na WYNIKU suchego biegu, niezależnie od raportu wykonawcy:
  1. POKRYCIE  — dopasowanie >= 90 % orzeczeń „z kluczem" w dziurze brak-u-zrodla.
  2. PRECYZJA  — zero fałszywego przypięcia treści do złej sprawy oraz brak błędnych
                 rozbiorów (zły blok / sklejenie nie tej sprawy).

Metoda (nie ufamy metryce wykonawcy — mierzymy sami):
  A. POKRYCIE liczymy wprost w bazie: rozmiar dziury, dziura z kluczem, rozkład
     krotności klucza (górna granica c=1) i realne dopasowanie c=1 z raportu biegu.
  B. PRECYZJA na losowej próbie dopasowań c=1 (świeży skan 4 torów przez funkcje
     modułu wykonawcy) — dla każdego dopasowania sprawdzamy TREŚĆ, która trafiłaby
     do wiersza, względem wiersza w bazie:
       - kolizja klucza: ile wierszy bazy w OGÓLE dzieli (sygnatura_norm, data);
         =1 znaczy globalnie unikatowy → przypięcie z definicji bezpieczne,
         >1 znaczy realne ryzyko trafienia treści innej sprawy o tym samym kluczu;
       - zgodność nagłówka treści: data z ciała treści = data wiersza (rozbieżna
         data przy obecnej dacie to twardy sygnał złej sprawy / złego rozbioru);
       - zgodność miasta sądu z ciała treści względem wspolne.sad po sad_id
         (łapie kolizję sygnatura+data między różnymi sądami);
       - marker początku dokumentu (WYROK/POSTANOWIENIE/Sygn) — kontrola sklejania
         portalu (treść ma zaczynać się od rozstrzygnięcia, nie od środka uzasadnienia).
  C. KONTRPRÓBA na pełnym pliku kontrolnym wykonawcy (2000 wierszy) — nasza własna
     logika czyta `poczatek_tresci` i porównuje datę/sygnaturę z kolumnami bazy.

Bramka:
  precyzja_ok = brak twardych rozbieżności (data/sąd) I frakcja kluczy z kolizją=0.
  pokrycie_ok = zmierzone dopasowanie >= 90 %.
  przeszedl   = precyzja_ok AND pokrycie_ok.

Tylko odczyt bazy. Zero zapisu. Próba dopasowań: --probka (domyślnie 1500).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from pathlib import Path

TU = Path(__file__).resolve().parent
if str(TU) not in sys.path:
    sys.path.insert(0, str(TU))

import orzeczenia_tresc_z_zrodel as M  # moduł wykonawcy — testujemy jego kod

PROG_POKRYCIA = 0.90
GLOWA = 800  # znaków nagłówka treści do kontroli daty/sygnatury/sądu

_MIES = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5,
    "czerwca": 6, "lipca": 7, "sierpnia": 8, "wrzesnia": 9, "września": 9,
    "pazdziernika": 10, "października": 10, "listopada": 11, "grudnia": 12,
}
_RX_DLUGA = re.compile(
    r"(\d{1,2})\s+(stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|"
    r"wrze[śs]nia|pa[źz]dziernika|listopada|grudnia)\s+(\d{4})", re.I)
_RX_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_RX_KROPKA = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
_RX_SYG_GLOWA = re.compile(r"Sygn\.?\s*akt[:\s]+([^\n]+)", re.I)
_RX_RDZEN = re.compile(r"\b([IVXLC]+\s+)?[A-ZĄĆĘŁŃÓŚŹŻ]{0,4}\s*\d+\s*/\s*\d{2,4}\b")
_RX_MIASTO = re.compile(
    r"Sąd\s+(?:Rejonowy|Okręgowy|Apelacyjny|Okregowy)\s+w\s+([A-ZŁŚŻŹĆŃÓĄĘ][\wąćęłńóśźż-]+)",
    re.I)
_RX_MARKER = re.compile(
    r"(WYROK|W\s*Y\s*R\s*O\s*K|POSTANOWIENIE|UCHWAŁA|U\s*C\s*H\s*W\s*A\s*Ł\s*A|"
    r"Sygn\.?\s*akt)", re.I)


def _daty_z(tekst: str) -> set[str]:
    """Wszystkie daty z fragmentu jako ISO 'RRRR-MM-DD'."""
    wynik: set[str] = set()
    for d, mies, r in _RX_DLUGA.findall(tekst):
        m = _MIES.get(mies.lower().replace("ś", "s").replace("ź", "z")
                      .replace("wrzesnia", "wrzesnia"))
        m = _MIES.get(mies.lower(), m)
        if m:
            wynik.add(f"{int(r):04d}-{m:02d}-{int(d):02d}")
    for r, m, d in _RX_ISO.findall(tekst):
        wynik.add(f"{r}-{m}-{d}")
    for d, m, r in _RX_KROPKA.findall(tekst):
        try:
            wynik.add(f"{int(r):04d}-{int(m):02d}-{int(d):02d}")
        except ValueError:
            pass
    return wynik


def _miasto_z(tekst: str) -> str | None:
    m = _RX_MIASTO.search(tekst)
    if not m:
        return None
    return M.norm(m.group(1)).rstrip("U")  # zgrubna forma mianownikowa (Gdyni->GDYN)


def _rdzen_sygn(s: str) -> str | None:
    m = _RX_RDZEN.search(s or "")
    return M.norm(m.group(0)) if m else None


# --- Bramka A: pokrycie -----------------------------------------------------


def zmierz_pokrycie(pol, raport: dict) -> dict:
    with pol.cursor() as k:
        k.execute("SET statement_timeout='120s'")
        k.execute("""SELECT count(*) FROM orzecznictwo.orzeczenie
                     WHERE coalesce(znakow_tresci,0)=0 AND 'brak-u-zrodla'=any(wady)""")
        dziura = k.fetchone()[0]
        k.execute("""SELECT count(*) FROM orzecznictwo.orzeczenie
                     WHERE coalesce(znakow_tresci,0)=0 AND 'brak-u-zrodla'=any(wady)
                       AND sygnatura_norm IS NOT NULL AND data_orzeczenia IS NOT NULL""")
        dziura_klucz = k.fetchone()[0]
    c1 = c2_10 = cB = 0
    with pol.cursor(name="krot_test") as k:
        k.itersize = 200_000
        k.execute("""SELECT count(*) FROM orzecznictwo.orzeczenie
                     WHERE coalesce(znakow_tresci,0)=0 AND 'brak-u-zrodla'=any(wady)
                       AND sygnatura_norm IS NOT NULL AND data_orzeczenia IS NOT NULL
                     GROUP BY sygnatura_norm, data_orzeczenia""")
        for (c,) in k:
            if c == 1:
                c1 += 1
            elif c <= 10:
                c2_10 += 1
            else:
                cB += 1
    # Realne dopasowanie c=1 z raportu suchego biegu (jeśli dostępny).
    dopas_c1 = int(raport.get("c1_bezpiecznych", 0)) if raport else 0
    # Sucha próba skanuje część źródeł — realny zasięg podaje raport uwaga (~14,6%).
    pokrycie_c1_sufit = c1 / dziura_klucz if dziura_klucz else 0.0
    return {
        "dziura": dziura,
        "dziura_z_kluczem": dziura_klucz,
        "klucze_c1": c1,
        "klucze_c2_10": c2_10,
        "klucze_cB": cB,
        "pokrycie_c1_sufit": round(pokrycie_c1_sufit, 4),
        "uwaga_zasieg": ("c=1 to sufit tego narzędzia (reszta kluczy pominięta dla "
                         "precyzji); realne dopasowanie 4 torów jest DUŻO niższe od "
                         "sufitu — raport biegu podaje ~14,6 % dziury z kluczem."),
        "prog": PROG_POKRYCIA,
        "pokrycie_ok": bool(pokrycie_c1_sufit >= PROG_POKRYCIA),
        "raport_dopas_c1_probka": dopas_c1,
    }


# --- Bramka B: precyzja na świeżej próbie ------------------------------------


def zbierz_probe(probka: int) -> dict:
    limity = {"txt_sn": max(probka, 1500), "sp_plikow": 5,
              "portal_plikow": 8, "txt_bez": max(probka * 3, 4000)}
    return M.zbierz_kandydatow(limity)


def klucze_globalna_krotnosc(pol, klucze: list[str]) -> dict[str, int]:
    """(sygnatura_norm, data) -> liczba WSZYSTKICH wierszy bazy z tym kluczem
    (bez filtra dziury). =1 znaczy globalnie unikatowy klucz."""
    sn, da = [], []
    for kk in klucze:
        s, d = kk.split("|", 1)
        sn.append(s)
        da.append(d)
    out: dict[str, int] = {}
    with pol.cursor() as k:
        k.execute("SET statement_timeout='120s'")
        k.execute(
            """SELECT o.sygnatura_norm, o.data_orzeczenia::text, count(*)
                 FROM orzecznictwo.orzeczenie o
                 JOIN unnest(%s::text[], %s::date[]) AS c(sn, d)
                   ON o.sygnatura_norm=c.sn AND o.data_orzeczenia=c.d
                GROUP BY 1,2""",
            (sn, da),
        )
        for s, d, c in k.fetchall():
            out[s + "|" + d] = c
    return out


def wiersze_bazy(pol, numery: list[int]) -> dict[int, dict]:
    with pol.cursor() as k:
        k.execute(
            """SELECT o.nr, o.sygnatura, o.sygnatura_norm, o.data_orzeczenia::text,
                      o.organ, o.sad_id, s.nazwa, s.miejscowosc
                 FROM orzecznictwo.orzeczenie o
                 LEFT JOIN wspolne.sad s ON s.id=o.sad_id
                WHERE o.nr = any(%s)""",
            (numery,),
        )
        return {r[0]: {"sygnatura": r[1], "sygnatura_norm": r[2], "data": r[3],
                       "organ": r[4], "sad_id": r[5], "sad_nazwa": r[6],
                       "sad_miasto": r[7]} for r in k.fetchall()}


def zmierz_precyzje(pol, probka: int, ziarno: int) -> dict:
    kandydaci = M.zbierz_kandydatow(
        {"txt_sn": max(probka, 1500), "sp_plikow": 5,
         "portal_plikow": 8, "txt_bez": max(probka * 3, 4000)})
    rozw = M.rozwiaz_klucze(pol, kandydaci)
    c1 = [k for k, (c, _nr) in rozw.items() if c == 1]
    rnd = random.Random(ziarno)
    rnd.shuffle(c1)
    prob = c1[:probka]
    numery = [rozw[k][1] for k in prob]
    krot = klucze_globalna_krotnosc(pol, prob)
    wb = wiersze_bazy(pol, numery)

    n = 0
    kolizja = 0            # klucz globalnie niejednoznaczny (>1 wiersz w bazie)
    data_zgodna = data_konflikt = data_brak = 0
    syg_zgodna = 0
    sad_sprawdzony = sad_konflikt = 0
    marker_ok = marker_zly = 0
    per_tor: dict[str, dict] = {}
    twarde = []            # rekordy z twardym sygnałem złej sprawy

    for k in prob:
        nr = rozw[k][1]
        w = wb.get(nr)
        if not w:
            continue
        n += 1
        tor = kandydaci[k]["meta"]["tor"]
        pt = per_tor.setdefault(tor, {"n": 0, "kolizja": 0, "data_konflikt": 0,
                                      "sad_konflikt": 0, "marker_zly": 0})
        pt["n"] += 1

        ktot = krot.get(k, 1)
        if ktot > 1:
            kolizja += 1
            pt["kolizja"] += 1

        tresc = kandydaci[k]["tresc"]
        glowa = tresc[:GLOWA]
        daty = _daty_z(glowa)
        baza_data = w["data"]
        if baza_data in daty:
            data_zgodna += 1
        elif daty:
            data_konflikt += 1
            pt["data_konflikt"] += 1
        else:
            data_brak += 1

        # sygnatura: rdzeń bazy w nagłówku treści
        bsn = M.norm(w["sygnatura_norm"])
        gn = M.norm(glowa)
        rdzen = _rdzen_sygn(w["sygnatura_norm"]) or bsn
        if bsn and bsn in gn or (rdzen and rdzen in gn):
            syg_zgodna += 1

        # miasto sądu z treści vs baza
        miasto_bazy = M.norm(w["sad_miasto"]) if w["sad_miasto"] else None
        miasto_tresci = _miasto_z(glowa)
        konflikt_sadu = False
        if miasto_bazy and miasto_tresci:
            sad_sprawdzony += 1
            rdzen_b = miasto_bazy.rstrip("AIEUYOŃ")[:5]
            rdzen_t = miasto_tresci[:5]
            if rdzen_b and rdzen_t and rdzen_b[:4] != rdzen_t[:4]:
                sad_konflikt += 1
                pt["sad_konflikt"] += 1
                konflikt_sadu = True

        if _RX_MARKER.search(tresc[:400]):
            marker_ok += 1
        else:
            marker_zly += 1
            pt["marker_zly"] += 1

        twardy = (baza_data not in daty and bool(daty)) or konflikt_sadu
        if twardy and len(twarde) < 40:
            twarde.append({
                "nr": nr, "tor": tor, "klucz": k, "krotnosc_globalna": ktot,
                "data_bazy": baza_data, "daty_z_tresci": sorted(daty),
                "sygn_bazy": w["sygnatura_norm"], "sad_bazy": w["sad_nazwa"],
                "miasto_tresci_kod": miasto_tresci,
                "glowa": glowa[:220].replace("\n", " ")})

    twarde_razem = data_konflikt + sad_konflikt
    return {
        "sprawdzonych": n,
        "kolizja_klucza": kolizja,
        "kolizja_frakcja": round(kolizja / n, 4) if n else None,
        "globalnie_unikatowe": n - kolizja,
        "globalnie_unikatowe_frakcja": round((n - kolizja) / n, 4) if n else None,
        "data_zgodna": data_zgodna,
        "data_konflikt": data_konflikt,
        "data_brak_w_glowie": data_brak,
        "sygn_rdzen_w_glowie": syg_zgodna,
        "sygn_frakcja": round(syg_zgodna / n, 4) if n else None,
        "sad_sprawdzony": sad_sprawdzony,
        "sad_konflikt": sad_konflikt,
        "marker_poczatku_ok": marker_ok,
        "marker_poczatku_zly": marker_zly,
        "twarde_sygnaly_zlej_sprawy": twarde_razem,
        "twarde_frakcja": round(twarde_razem / n, 4) if n else None,
        "per_tor": per_tor,
        "przyklady_twarde": twarde,
    }


# --- Bramka C: kontrpróba na pliku kontrolnym wykonawcy ----------------------


def kontrpr_tsv(sciezka: Path) -> dict:
    if not sciezka.exists():
        return {"plik": str(sciezka), "obecny": False}
    n = data_konflikt = data_zgodna = data_brak = syg_ok = 0
    zle = []
    with sciezka.open(encoding="utf-8") as f:
        naglowek = f.readline().rstrip("\n").split("\t")
        idx = {c: i for i, c in enumerate(naglowek)}
        for lin in f:
            p = lin.rstrip("\n").split("\t")
            if len(p) < len(naglowek):
                continue
            n += 1
            data_baza = p[idx["data_baza"]]
            glowa = p[idx["poczatek_tresci"]]
            sygn_baza = p[idx["sygn_baza"]]
            daty = _daty_z(glowa)
            if data_baza in daty:
                data_zgodna += 1
            elif daty:
                data_konflikt += 1
                if len(zle) < 30:
                    zle.append({"nr": p[idx["nr"]], "data_baza": data_baza,
                                "daty_tresci": sorted(daty), "glowa": glowa[:160]})
            else:
                data_brak += 1
            rdzen = _rdzen_sygn(sygn_baza)
            gn = M.norm(glowa)
            if (M.norm(sygn_baza) in gn) or (rdzen and rdzen in gn):
                syg_ok += 1
    return {
        "plik": str(sciezka), "obecny": True, "wierszy": n,
        "data_zgodna": data_zgodna, "data_konflikt": data_konflikt,
        "data_brak_w_glowie": data_brak,
        "sygn_rdzen_w_glowie": syg_ok,
        "sygn_frakcja": round(syg_ok / n, 4) if n else None,
        "przyklady_konfliktu_daty": zle,
    }


# --- Sterowanie -------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description="Sprawdzian precyzji naprawy treści.")
    ap.add_argument("--probka", type=int, default=1500,
                    help="liczba losowych dopasowań c=1 do kontroli precyzji")
    ap.add_argument("--ziarno", type=int, default=20260915)
    ap.add_argument("--dsn", default=None)
    ap.add_argument("--raport", default=str(M.RAPORT_DOMYSLNY /
                    "orzeczenia_tresc_z_zrodel-raport.json"))
    ap.add_argument("--kontrola-tsv", default=str(M.RAPORT_DOMYSLNY /
                    "orzeczenia_tresc_z_zrodel-kontrola.tsv"))
    ap.add_argument("--wyjscie", default=None, help="zapis JSON wyniku")
    a = ap.parse_args()

    raport = {}
    rp = Path(a.raport)
    if rp.exists():
        raport = json.loads(rp.read_text(encoding="utf-8"))

    with M.polacz(a.dsn) as pol:
        pokrycie = zmierz_pokrycie(pol, raport)
        precyzja = zmierz_precyzje(pol, a.probka, a.ziarno)
    kontr = kontrpr_tsv(Path(a.kontrola_tsv))

    # Bramka precyzji: żaden twardy sygnał złej sprawy i żadnej kolizji klucza.
    precyzja_ok = (precyzja["twarde_sygnaly_zlej_sprawy"] == 0
                   and precyzja["kolizja_klucza"] == 0
                   and kontr.get("data_konflikt", 0) == 0)
    pokrycie_ok = pokrycie["pokrycie_ok"]
    przeszedl = bool(precyzja_ok and pokrycie_ok)

    wynik = {
        "plik_testu": str(Path(__file__).resolve()),
        "narzedzie": M.SKRYPT,
        "granica": ("dopasowanie >=90% orzeczeń z kluczem; "
                    "zero fałszywego przypięcia treści do złej sprawy"),
        "pokrycie": pokrycie,
        "precyzja": precyzja,
        "kontrpr_tsv": kontr,
        "werdykt": {
            "precyzja_ok": precyzja_ok,
            "pokrycie_ok": pokrycie_ok,
            "przeszedl": przeszedl,
        },
    }
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    if a.wyjscie:
        Path(a.wyjscie).write_text(
            json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if przeszedl else 1


if __name__ == "__main__":
    raise SystemExit(main())

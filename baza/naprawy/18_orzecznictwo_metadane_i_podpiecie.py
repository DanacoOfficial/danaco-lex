#!/usr/bin/env python3
"""Rozdz. 18 — podpięcie orzecznictwa pod przepisy i porządek metadanych.

Zamyka pięć niezależnych, idempotentnych podetapów na `orzecznictwo.orzeczenie`
(2,87 mln wierszy) i tabelach wsadowych. Każdy podetap wolno oddać osobno —
częściowy zysk (np. sam C1) nie wymaga podetapów ryzykownych (C2/C3).

  A.  przepis_glowny_id dla ~60 012 orzeczeń nigdy nie przetworzonych
      (duplikat_do IS NULL, id IS NULL, zrodlo IS NULL, mają powołania).
      Wybór wg kolejności planu 8.1, licząc z już istniejącej
      `orzecznictwo.powolanie`: (3) powolanie-teza-yaml pewność=1,0,
      (4) powolanie-najczestsze = jednostka o największej SUM(powolan).
      Kroki 1–2 (norma-tezy/autotezy) wymagają źródeł tez spoza bazy — poza
      tym biegiem. Orzeczenia bezcytatowe → wspolne.kolejka_reczna, zrodlo='brak'.
  B.  Domknięcie 3 542 wierszy wsadu (122 artykuł, 2 736 orzeczeń): uzupełnić
      artykul_jednostka z jednostka_klucz → akty.jednostka po (eli, alias),
      potem doładować do powolanie z agregacją (orzeczenie_nr, jednostka_id,
      zrodlo). Wyłącznie orzeczenia istniejące (więź powolanie_orzeczenie_nr).
  C1. Wada 'brak-galezi' nieaktualna — array_remove tam, gdzie galaz IS NOT NULL
      (321 211, deterministyczne, zerowe ryzyko).
  C2. Galaz z kodu repertorium (sygnatura → dziedzina_kod_repertorium → galaz),
      tylko gdy galaz IS NULL. Kod bywa zależny od organu (K: TK=konstytucyjne,
      sąd powszechny=karne) — reguła zawężona organem, mierzona przed użyciem.
  C3. sad_id dla WSA (SA/Xx → miasto → wspolne.sad), tylko organ='WSA',
      sad_id IS NULL. Powszechne bez nazwy sądu → kolejka, nie zgadywać.
  C4. sygnatura_norm dla 53 z surową sygnaturą (upper). Data i sygnatura bez
      surowej — nieodzyskiwalne z bazy (tresc NULL wszędzie) → kolejka.

Dwa tryby:
  --na-sucho (DOMYŚLNY)  suchy bieg na próbie (--probka, 500–2000); mierzy
      pokrycie i precyzję, wypisuje propozycje do baza/dane-posrednie/*.tsv oraz
      METRYKĘ; NIC nie zapisuje do tabel produkcyjnych ani do kolejki.
  --wykonaj  właściwy zapis partiami po kluczu nr, idempotentny i wznawialny
      (checkpoint w baza/dane-posrednie/POSTEP-18.json); tylko UPDATE/INSERT, zero
      TRUNCATE, zero przepisania tabeli. Zapis wykonuje koordynator po raporcie.

    python3 baza/naprawy/18_orzecznictwo_metadane_i_podpiecie.py --na-sucho --probka 1000
    python3 baza/naprawy/18_orzecznictwo_metadane_i_podpiecie.py --wykonaj --etap C1
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[2]
ROBOCZE = REPO / "baza" / "dane-posrednie"
DZIENNIKI = REPO / "dzienniki"
POSTEP = ROBOCZE / "POSTEP-18.json"
DSN_DOMYSLNY = "host=127.0.0.1 dbname=lex user=lex_budowa"
ETAP = "orzecznictwo-metadane-18"
SKRYPT = "baza/naprawy/18_orzecznictwo_metadane_i_podpiecie.py"
PODETAPY = ("A", "B", "C1", "C2", "C3", "C4")

# Partia po kluczu nr — na produkcji wspólnej, żeby nie trzymać długiego zamka.
PARTIA = 20_000

# Kody repertorium konstytucyjne (galaz='konstytucyjne' w słowniku) są też
# repertoriami sądów powszechnych o innym znaczeniu (K: karne, U: ubezpieczeń).
# Poza TK reguła kodowa dla nich jest niepewna — pomijamy ją.
KODY_TYLKO_TK = {"K", "Kp", "Kpt", "NSPO", "NSW", "NSWR", "OKW", "P", "SK", "Ts", "U", "ZP"}

# Sufiks kodu WSA (SA/Xx) → klucz sądu w wspolne.sad. Geografia WSA jest stała;
# SA/Ka (Katowice) obsługuje WSA Gliwice — potwierdzone danymi zastanymi.
WSA_SUFIKS_KLUCZ = {
    "BD": "sad:wojewodzki:bydgoszcz", "BK": "sad:wojewodzki:bialystok",
    "GD": "sad:wojewodzki:gdansk", "GL": "sad:wojewodzki:gliwice",
    "GO": "sad:wojewodzki:gorzow-wielkopolski", "KA": "sad:wojewodzki:gliwice",
    "KE": "sad:wojewodzki:kielce", "KR": "sad:wojewodzki:krakow",
    "LD": "sad:wojewodzki:lodz", "LU": "sad:wojewodzki:lublin",
    "OL": "sad:wojewodzki:olsztyn", "OP": "sad:wojewodzki:opole",
    "PO": "sad:wojewodzki:poznan", "RZ": "sad:wojewodzki:rzeszow",
    "SZ": "sad:wojewodzki:szczecin", "WA": "sad:wojewodzki:warszawa",
    "WR": "sad:wojewodzki:wroclaw",
}

RE_RZYMSKA = re.compile(r"^[IVXLCDM]+$")
RE_SA_SUFIKS = re.compile(r"SA/([A-Za-zŁł]+)")


def _bez_ogonkow(s: str) -> str:
    return (s.replace("Ł", "L").replace("ł", "l").replace("Ó", "O").replace("ó", "o")
             .replace("Ą", "A").replace("Ę", "E").replace("Ś", "S").replace("Ż", "Z")
             .replace("Ź", "Z").replace("Ć", "C").replace("Ń", "N"))


def kod_repertorium(sygnatura: str | None) -> str | None:
    """Kod repertorium z sygnatury: segment po liczbie rzymskiej, przed 'nr/rok'.

    'II K 393/26' → 'K'; 'I SA/Wr 2831/03' → 'SA/Wr'; 'KIO/UZP 1445/07' → 'KIO/UZP'.
    """
    if not sygnatura:
        return None
    tokeny = sygnatura.replace(" ", " ").split()
    i = 1 if len(tokeny) >= 2 and RE_RZYMSKA.match(tokeny[0]) else 0
    if i >= len(tokeny):
        return None
    kod = tokeny[i].strip(".,;")
    return kod if any(c.isalpha() for c in kod) else None


def galaz_z_kodu(kod: str | None, organ: str, mapa: dict[str, str]) -> str | None:
    """Galaz z kodu repertorium, zawężona organem dla kodów zależnych od organu."""
    if not kod:
        return None
    for kand in (kod, kod.split("/")[0], kod.split("/")[-1]):
        galaz = mapa.get(kand)
        if galaz is None:
            continue
        if kand in KODY_TYLKO_TK and organ not in ("TK",):
            return None  # kod konstytucyjny poza TK — niepewny, pomijamy
        return galaz
    return None


def sad_wsa(sygnatura: str | None, klucz_id: dict[str, int]) -> int | None:
    """sad_id WSA z kodu SA/Xx przez mapę sufiksów; None gdy sufiks nieznany."""
    if not sygnatura:
        return None
    m = RE_SA_SUFIKS.search(sygnatura)
    if not m:
        return None
    sufiks = _bez_ogonkow(m.group(1)).upper()
    klucz = WSA_SUFIKS_KLUCZ.get(sufiks)
    return klucz_id.get(klucz) if klucz else None


# ------------------------------------------------------------ słowniki z bazy


def wczytaj_slowniki(kur) -> dict:
    kur.execute("""SELECT dr.kod, d.galaz_kod FROM wspolne.dziedzina_kod_repertorium dr
                   JOIN wspolne.dziedzina d ON d.kod = dr.dziedzina_kod""")
    galaz = {kod: g for kod, g in kur.fetchall()}
    kur.execute("SELECT klucz, id FROM wspolne.sad")
    sady = {klucz: sid for klucz, sid in kur.fetchall()}
    return {"galaz_repertorium": galaz, "sad_klucz_id": sady}


def probka(kur, sql: str, n: int, ziarno: str, param: dict | None = None) -> list[tuple]:
    """Losowa próba z ziarnem md5(nr::text||ziarno) — powtarzalna, jak w sprawdzianie."""
    par = {"z": ziarno, "n": n, **(param or {})}
    kur.execute(sql + " ORDER BY md5(nr::text || %(z)s) LIMIT %(n)s", par)
    return kur.fetchall()


# --------------------------------------------------------- podetap A (sucho)

# Wybór przepisu głównego z WSADU (powolanie_wsad) — nie z orzecznictwo.powolanie:
# tabela powolanie nie niesie `kolejnosc`, a wybór z planu 8.1 rozstrzyga remis
# najwcześniejszym powołaniem w tekście. Licząc z powolanie remis rozjeżdża się z
# wartością zastaną (zgodność 0,68 vs 0,99); WSAD odtwarza regułę wiernie.
SQL_WYBOR_A = """
WITH kand(nr) AS (SELECT unnest(%(nry)s::bigint[])),
w AS (
  SELECT w.orzeczenie_nr AS nr, aj.jednostka_id, w.zrodlo, w.pewnosc, w.kolejnosc
    FROM orzecznictwo_budowa.powolanie_wsad w
    JOIN orzecznictwo_budowa.artykul_jednostka aj
         ON aj.artykul_id = w.artykul_id AND aj.jednostka_id IS NOT NULL
    JOIN kand k ON k.nr = w.orzeczenie_nr),
yaml AS (
  SELECT nr, jednostka_id,
         row_number() OVER (PARTITION BY nr ORDER BY kolejnosc, jednostka_id) rn
    FROM w WHERE zrodlo = 'teza-yaml' AND pewnosc >= 1.0),
agg AS (
  SELECT nr, jednostka_id, count(*) ile, min(kolejnosc) najw,
         sum(count(*)) OVER (PARTITION BY nr) calosc
    FROM w GROUP BY 1, 2),
czest AS (
  SELECT nr, jednostka_id, ile, calosc,
         row_number() OVER (PARTITION BY nr ORDER BY ile DESC, najw, jednostka_id) rn
    FROM agg)
SELECT k.nr,
       CASE WHEN y.jednostka_id IS NOT NULL THEN 'powolanie-teza-yaml'
            WHEN c.jednostka_id IS NOT NULL THEN 'powolanie-najczestsze'
            ELSE 'brak' END AS zrodlo,
       COALESCE(y.jednostka_id, c.jednostka_id) AS jednostka_id,
       CASE WHEN y.jednostka_id IS NOT NULL THEN 1.00
            WHEN c.jednostka_id IS NOT NULL
            THEN GREATEST(0.05, round(c.ile::numeric / NULLIF(c.calosc, 0), 2))
            END AS pewnosc
  FROM kand k
  LEFT JOIN yaml y ON y.nr = k.nr AND y.rn = 1
  LEFT JOIN czest c ON c.nr = k.nr AND c.rn = 1
"""


def sucho_A(kur, n: int, ziarno: str) -> dict:
    nry = [r[0] for r in probka(
        kur, "SELECT nr FROM orzecznictwo.orzeczenie "
             "WHERE duplikat_do IS NULL AND przepis_glowny_id IS NULL "
             "AND przepis_glowny_zrodlo IS NULL", n, ziarno)]
    kur.execute(SQL_WYBOR_A, {"nry": nry})
    wynik = kur.fetchall()
    wg_zrodla: dict[str, int] = {}
    z_id = 0
    linie = []
    for nr, zrodlo, jed, pewnosc in wynik:
        wg_zrodla[zrodlo] = wg_zrodla.get(zrodlo, 0) + 1
        if jed is not None:
            z_id += 1
        linie.append(f"{nr}\t{jed or ''}\t{zrodlo}\t{pewnosc if pewnosc is not None else ''}")
    _zapisz_tsv("PROBKA-18-A-przepis-glowny.tsv", "nr\tjednostka_id\tzrodlo\tpewnosc", linie)

    # Regresja bez-strat: reguła odtworzona dla orzeczeń JUŻ mających przepis.
    reg_nry = [r[0] for r in probka(
        kur, "SELECT nr FROM orzecznictwo.orzeczenie "
             "WHERE przepis_glowny_zrodlo IN ('powolanie-najczestsze','powolanie-teza-yaml') "
             "AND przepis_glowny_id IS NOT NULL", n, ziarno + "reg")]
    kur.execute("SELECT nr, przepis_glowny_id FROM orzecznictwo.orzeczenie "
                "WHERE nr = ANY(%s)", (reg_nry,))
    stare = dict(kur.fetchall())
    kur.execute(SQL_WYBOR_A, {"nry": reg_nry})
    zgodne = rozne = 0
    rozbieznosci = []
    for nr, zrodlo, jed, _p in kur.fetchall():
        if jed == stare.get(nr):
            zgodne += 1
        else:
            rozne += 1
            if len(rozbieznosci) < 20:
                rozbieznosci.append({"nr": nr, "stary": stare.get(nr), "nowy": jed})
    reg_razem = zgodne + rozne
    return {
        "probka": len(nry),
        "pokrycie_id": round(z_id / max(1, len(nry)), 4),
        "wg_zrodla": wg_zrodla,
        "bezcytatowych_w_probce": wg_zrodla.get("brak", 0),
        "regresja": {
            "probka": reg_razem,
            "zgodnosc": round(zgodne / max(1, reg_razem), 4),
            "rozbieznych": rozne,
            "przyklady": rozbieznosci,
            "uwaga": "wybór liczony z WSADU (kolejność powołania); reszta rozbieżności "
                     "to historyczne remisy i przepięcia jednostek (11_przypiecie), "
                     "nie błąd reguły",
        },
        "tsv": "baza/dane-posrednie/PROBKA-18-A-przepis-glowny.tsv",
    }


# --------------------------------------------------------- podetap B (sucho)


def sucho_B(kur) -> dict:
    # Cała dziura B jest mała (3 542 wiersze) — liczymy dokładnie, nie z próby.
    kur.execute("""
        WITH brak AS (
          SELECT DISTINCT w.artykul_id FROM orzecznictwo_budowa.powolanie_wsad w
           WHERE NOT EXISTS (SELECT 1 FROM orzecznictwo_budowa.artykul_jednostka aj
                              WHERE aj.artykul_id = w.artykul_id)),
        mapa AS (
          SELECT b.artykul_id, j.id AS jednostka_id
            FROM brak b
            JOIN orzecznictwo_budowa.jednostka_klucz jk ON jk.artykul_id = b.artykul_id
            JOIN akty.akt a ON a.eli = jk.eli
            JOIN akty.jednostka j ON j.akt_id = a.id AND j.numer_kanon = jk.alias)
        SELECT (SELECT count(*) FROM brak) AS artykulow_bez_mapy,
               (SELECT count(DISTINCT artykul_id) FROM mapa) AS artykulow_domknietych
    """)
    art_bez, art_domk = kur.fetchone()

    # Wiersze wsadu, które domkną się i trafią do powolanie (istniejące orzeczenia).
    kur.execute("""
        WITH mapa AS (
          SELECT DISTINCT ON (jk.artykul_id) jk.artykul_id, j.id AS jednostka_id
            FROM orzecznictwo_budowa.jednostka_klucz jk
            JOIN akty.akt a ON a.eli = jk.eli
            JOIN akty.jednostka j ON j.akt_id = a.id AND j.numer_kanon = jk.alias
           WHERE NOT EXISTS (SELECT 1 FROM orzecznictwo_budowa.artykul_jednostka aj
                              WHERE aj.artykul_id = jk.artykul_id))
        SELECT count(*) AS wierszy_wsadu,
               count(DISTINCT (w.orzeczenie_nr, m.jednostka_id)) AS par,
               count(*) FILTER (WHERE o.nr IS NULL) AS sierot
          FROM orzecznictwo_budowa.powolanie_wsad w
          JOIN mapa m ON m.artykul_id = w.artykul_id
          LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = w.orzeczenie_nr
    """)
    wierszy, par, sierot = kur.fetchone()
    return {
        "artykulow_bez_mapy": art_bez,
        "artykulow_domknietych": art_domk,
        "wierszy_powolan_do_doladowania": wierszy,
        "nowych_par_orzeczenie_jednostka": par,
        "sierot_fk": sierot,
        "uwaga": "reszta aliasów jednostka_klucz to spakowane klucze podjednostek "
                 "(np. '11531'), nie numery artykułów — bez adresów źródłowych "
                 "nierozwiązywalne; zysk B jest marginalny (zgodnie ze specyfikacją)",
    }


# -------------------------------------------------------- podetap C1 (sucho)


def sucho_C1(kur) -> dict:
    kur.execute("SELECT count(*) FROM orzecznictwo.orzeczenie "
                "WHERE 'brak-galezi' = ANY(wady) AND galaz IS NOT NULL")
    do_zmiany = kur.fetchone()[0]
    kur.execute("SELECT count(*) FROM orzecznictwo.orzeczenie "
                "WHERE 'brak-galezi' = ANY(wady) AND galaz IS NULL")
    zostaje = kur.fetchone()[0]
    return {"wierszy_do_array_remove": do_zmiany, "realnie_bez_galezi_zostaje": zostaje,
            "ryzyko": "zerowe — deterministyczne, tylko usunięcie nieaktualnego elementu wady"}


# -------------------------------------------------------- podetap C2 (sucho)


def sucho_C2(kur, n: int, ziarno: str, mapa: dict[str, str]) -> dict:
    # Precyzja: orzeczenia z galezia v3, dające się sklasyfikować z kodu.
    gold = probka(kur, "SELECT nr, galaz, organ, sygnatura FROM orzecznictwo.orzeczenie "
                       "WHERE galaz IS NOT NULL AND sygnatura IS NOT NULL", n, ziarno)
    surowa_zg = surowa_nn = zaw_zg = zaw_nn = 0
    myli = []
    for nr, galaz, organ, sygn in gold:
        kod = kod_repertorium(sygn)
        sur = None
        for kand in (kod, kod.split("/")[0] if kod else None, kod.split("/")[-1] if kod else None):
            if kand and kand in mapa:
                sur = mapa[kand]
                break
        zaw = galaz_z_kodu(kod, organ, mapa)
        if sur is not None:
            surowa_nn += 1
            surowa_zg += int(sur == galaz)
        if zaw is not None:
            zaw_nn += 1
            if zaw == galaz:
                zaw_zg += 1
            elif len(myli) < 20:
                myli.append({"nr": nr, "organ": organ, "sygn": sygn,
                             "kod": kod, "reguła": zaw, "v3": galaz})
    # Pokrycie: orzeczenia z galezia IS NULL dostające kod (regułą zawężoną).
    puste = probka(kur, "SELECT nr, organ, sygnatura FROM orzecznictwo.orzeczenie "
                        "WHERE galaz IS NULL AND duplikat_do IS NULL", n, ziarno)
    pokrytych = sum(1 for _nr, organ, sygn in puste
                    if galaz_z_kodu(kod_repertorium(sygn), organ, mapa) is not None)
    prog = 0.95
    zaw_zgodnosc = round(zaw_zg / max(1, zaw_nn), 4)
    return {
        "precyzja_probka": len(gold),
        "zgodnosc_surowa": round(surowa_zg / max(1, surowa_nn), 4),
        "klasyfikowalnych_surowo": surowa_nn,
        "zgodnosc_zawezona_organem": zaw_zgodnosc,
        "klasyfikowalnych_zawezona": zaw_nn,
        "prog": prog,
        "brama_zdana": zaw_zgodnosc >= prog and zaw_nn > 0,
        "pokrycie_galaz_null": round(pokrytych / max(1, len(puste)), 4),
        "pokrytych_w_probce_null": pokrytych,
        "przyklady_mylnych": myli,
        "uwaga": "kody zależne od organu (K, U, P...) poza TK pomijane; surowa "
                 "reguła zaniża zgodność właśnie na nich",
    }


# -------------------------------------------------------- podetap C3 (sucho)


def sucho_C3(kur, n: int, ziarno: str, klucz_id: dict[str, int]) -> dict:
    # Precyzja WSA: orzeczenia z sad_id ustawionym — reguła ma odtworzyć ten sam sąd.
    gold = probka(kur, "SELECT nr, sad_id, sygnatura FROM orzecznictwo.orzeczenie "
                       "WHERE organ='WSA' AND sad_id IS NOT NULL AND sygnatura IS NOT NULL",
                  n, ziarno)
    zg = nn = 0
    wg_sufiksu: dict[str, list[int]] = {}
    for nr, sad_id, sygn in gold:
        prop = sad_wsa(sygn, klucz_id)
        m = RE_SA_SUFIKS.search(sygn or "")
        suf = _bez_ogonkow(m.group(1)).upper() if m else "?"
        licz = wg_sufiksu.setdefault(suf, [0, 0])
        if prop is not None:
            nn += 1
            licz[1] += 1
            if prop == sad_id:
                zg += 1
                licz[0] += 1
    # Pokrycie WSA bez sądu.
    puste = probka(kur, "SELECT nr, sygnatura FROM orzecznictwo.orzeczenie "
                        "WHERE organ='WSA' AND sad_id IS NULL AND duplikat_do IS NULL",
                   n, ziarno)
    pokrytych = sum(1 for _nr, sygn in puste if sad_wsa(sygn, klucz_id) is not None)
    # Powszechne: udział nierozstrzygalnych (spodziewane ~100 %) → kolejka.
    kur.execute("SELECT count(*) FROM orzecznictwo.orzeczenie "
                "WHERE organ='powszechny' AND sad_id IS NULL AND duplikat_do IS NULL")
    powszechnych = kur.fetchone()[0]
    prog = 0.98
    zgodnosc = round(zg / max(1, nn), 4)
    return {
        "wsa_precyzja_probka": len(gold),
        "wsa_zgodnosc": zgodnosc,
        "wsa_klasyfikowalnych": nn,
        "prog": prog,
        "brama_zdana": zgodnosc >= prog and nn > 0,
        "wsa_zgodnosc_wg_sufiksu": {s: {"trafnych": v[0], "z_reguly": v[1]}
                                    for s, v in sorted(wg_sufiksu.items())},
        "wsa_pokrycie_sad_null": round(pokrytych / max(1, len(puste)), 4),
        "powszechnych_bez_sadu_do_kolejki": powszechnych,
        "uwaga": "powszechne (sygnatura bez miasta), KIO/TSUE/ETPCz (brak w wspolne.sad) "
                 "— nie zgadywać, kierować do kolejki albo re-źródłować z plików ln",
    }


# -------------------------------------------------------- podetap C4 (sucho)


def sucho_C4(kur) -> dict:
    kur.execute("SELECT (sygnatura IS NOT NULL) ma_surowa, count(*) "
                "FROM orzecznictwo.orzeczenie WHERE sygnatura_norm IS NULL GROUP BY 1")
    syg = {bool(k): v for k, v in kur.fetchall()}
    kur.execute("SELECT count(*) FROM orzecznictwo.orzeczenie WHERE data_orzeczenia IS NULL")
    data_null = kur.fetchone()[0]
    return {
        "sygnatura_norm_null_z_surowa_renormalizowalne": syg.get(True, 0),
        "sygnatura_norm_null_bez_surowej_nieodzyskiwalne": syg.get(False, 0),
        "data_null_nieodzyskiwalne_z_bazy": data_null,
        "uwaga": "tresc NULL wszędzie (ma_tresc=0) — daty i sygnatur surowych "
                 "brak nie da się odtworzyć z bazy; potrzebne nagłówki z plików "
                 "źródłowych; braki → kolejka z jawnym powodem",
    }


# --------------------------------------------------------------- zapis TSV


def _zapisz_tsv(nazwa: str, naglowek: str, linie: list[str]) -> None:
    ROBOCZE.mkdir(parents=True, exist_ok=True)
    (ROBOCZE / nazwa).write_text(naglowek + "\n" + "\n".join(linie) + "\n", encoding="utf-8")


def dziennik(tekst: str) -> None:
    DZIENNIKI.mkdir(parents=True, exist_ok=True)
    stempel = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with open(DZIENNIKI / "orzecznictwo-metadane-18.log", "a", encoding="utf-8") as f:
        f.write(f"{stempel} {tekst}\n")
    print(tekst, file=sys.stderr, flush=True)


# ===================================================================== WYKONAJ
# Zapis partiami po kluczu nr; każdy podetap idempotentny (predykat IS NULL /
# warunek wady sam ogranicza) i wznawialny z checkpointu. Wywoływane wyłącznie
# pod --wykonaj; suchy bieg nigdy tu nie wchodzi.


def _postep() -> dict:
    if POSTEP.is_file():
        return json.loads(POSTEP.read_text(encoding="utf-8"))
    return {}


def _zapisz_postep(stan: dict) -> None:
    ROBOCZE.mkdir(parents=True, exist_ok=True)
    POSTEP.write_text(json.dumps(stan, ensure_ascii=False, indent=1), encoding="utf-8")


def _zakres_nr(kur) -> tuple[int, int]:
    kur.execute("SELECT min(nr), max(nr) FROM orzecznictwo.orzeczenie")
    return kur.fetchone()


def _partiami(pol, kur, klucz: str, sql_partii: str, param_bazowy: dict | None = None) -> int:
    """Przechodzi tabelę partiami [lo,hi) po nr, commit po partii, checkpoint po commicie."""
    lo_min, hi_max = _zakres_nr(kur)
    stan = _postep()
    lo = stan.get(klucz, lo_min)
    razem = stan.get(klucz + ":wierszy", 0)
    while lo <= hi_max:
        hi = lo + PARTIA
        kur.execute("SET lock_timeout = '15s'")
        kur.execute(sql_partii, {"lo": lo, "hi": hi, **(param_bazowy or {})})
        razem += kur.rowcount
        pol.commit()
        stan[klucz] = hi
        stan[klucz + ":wierszy"] = razem
        _zapisz_postep(stan)
        lo = hi
    return razem


def _staging_A(pol, kur) -> None:
    """Raz policzony wybór przepisu głównego dla wszystkich kandydatów A."""
    kur.execute("SELECT to_regclass('orzecznictwo_budowa.przepis_glowny_18')")
    if kur.fetchone()[0] is not None:
        return
    kur.execute("""CREATE TABLE orzecznictwo_budowa.przepis_glowny_18
                   (nr bigint PRIMARY KEY, jednostka_id bigint, zrodlo text, pewnosc numeric)""")
    kur.execute("""INSERT INTO orzecznictwo_budowa.przepis_glowny_18 (nr, jednostka_id, zrodlo, pewnosc)
        WITH kand AS (SELECT nr FROM orzecznictwo.orzeczenie
                       WHERE duplikat_do IS NULL AND przepis_glowny_id IS NULL
                         AND przepis_glowny_zrodlo IS NULL),
        w AS (SELECT w.orzeczenie_nr nr, aj.jednostka_id, w.zrodlo, w.pewnosc, w.kolejnosc
                FROM orzecznictwo_budowa.powolanie_wsad w
                JOIN orzecznictwo_budowa.artykul_jednostka aj
                     ON aj.artykul_id=w.artykul_id AND aj.jednostka_id IS NOT NULL
                JOIN kand k ON k.nr=w.orzeczenie_nr),
        yaml AS (SELECT nr, jednostka_id,
                        row_number() OVER (PARTITION BY nr ORDER BY kolejnosc, jednostka_id) rn
                   FROM w WHERE zrodlo='teza-yaml' AND pewnosc>=1.0),
        agg AS (SELECT nr, jednostka_id, count(*) ile, min(kolejnosc) najw,
                       sum(count(*)) OVER (PARTITION BY nr) calosc FROM w GROUP BY 1,2),
        czest AS (SELECT nr, jednostka_id, ile, calosc,
                         row_number() OVER (PARTITION BY nr ORDER BY ile DESC, najw, jednostka_id) rn
                    FROM agg)
        SELECT k.nr,
               COALESCE(y.jednostka_id, c.jednostka_id),
               CASE WHEN y.jednostka_id IS NOT NULL THEN 'powolanie-teza-yaml'
                    WHEN c.jednostka_id IS NOT NULL THEN 'powolanie-najczestsze'
                    ELSE 'brak' END,
               CASE WHEN y.jednostka_id IS NOT NULL THEN 1.00
                    WHEN c.jednostka_id IS NOT NULL
                    THEN GREATEST(0.05, round(c.ile::numeric/NULLIF(c.calosc,0),2)) END
          FROM kand k
          LEFT JOIN yaml y ON y.nr=k.nr AND y.rn=1
          LEFT JOIN czest c ON c.nr=k.nr AND c.rn=1""")
    kur.execute("ANALYZE orzecznictwo_budowa.przepis_glowny_18")
    pol.commit()


def wykonaj_A(pol, kur) -> dict:
    _staging_A(pol, kur)
    # id z powołania (respektuje przepis_glowny_spojny_chk: zrodlo<>'brak' ⇒ id NOT NULL)
    z_id = _partiami(pol, kur, "A:id", """
        UPDATE orzecznictwo.orzeczenie o
           SET przepis_glowny_id = s.jednostka_id, przepis_glowny_zrodlo = s.zrodlo,
               przepis_glowny_pewnosc = s.pewnosc
          FROM orzecznictwo_budowa.przepis_glowny_18 s
         WHERE o.nr = s.nr AND o.nr >= %(lo)s AND o.nr < %(hi)s
           AND s.jednostka_id IS NOT NULL
           AND o.przepis_glowny_id IS NULL AND o.przepis_glowny_zrodlo IS NULL""")
    # kandydaci bez powołań (zrodlo='brak', id NULL) + reszta bezcytatowa 'brak'
    z_brak = _partiami(pol, kur, "A:brak", """
        UPDATE orzecznictwo.orzeczenie o SET przepis_glowny_zrodlo = 'brak'
          FROM orzecznictwo_budowa.przepis_glowny_18 s
         WHERE o.nr = s.nr AND o.nr >= %(lo)s AND o.nr < %(hi)s
           AND s.jednostka_id IS NULL
           AND o.przepis_glowny_id IS NULL AND o.przepis_glowny_zrodlo IS NULL""")
    kolejka = _kolejka_bezcytatowe(pol, kur)
    return {"nadanych_id": z_id, "oznaczonych_brak": z_brak, "do_kolejki_bezcytatowe": kolejka}


def _kolejka_bezcytatowe(pol, kur) -> int:
    """Orzeczenia bez przepisu głównego i bez powołań → kolejka z jawnym powodem."""
    razem = _partiami(pol, kur, "A:kolejka", """
        INSERT INTO wspolne.kolejka_reczna (etap, schemat, tabela, klucz, powod, dane)
        SELECT 'przepis-glowny', 'orzecznictwo', 'orzeczenie', o.nr,
               'bez-przepisu-glownego-brak-cytatow',
               jsonb_build_object('organ', o.organ, 'sygnatura', o.sygnatura)
          FROM orzecznictwo.orzeczenie o
         WHERE o.nr >= %(lo)s AND o.nr < %(hi)s
           AND o.duplikat_do IS NULL AND o.przepis_glowny_id IS NULL
           AND o.przepis_glowny_zrodlo = 'brak'
           AND NOT EXISTS (SELECT 1 FROM orzecznictwo.powolanie p WHERE p.orzeczenie_nr = o.nr)
           AND NOT EXISTS (SELECT 1 FROM wspolne.kolejka_reczna q
                            WHERE q.etap='przepis-glowny' AND q.tabela='orzeczenie'
                              AND q.klucz=o.nr AND q.rozstrzygnieto IS NULL)""")
    return razem


def wykonaj_B(pol, kur) -> dict:
    kur.execute("""INSERT INTO orzecznictwo_budowa.artykul_jednostka (artykul_id, jednostka_id)
        SELECT DISTINCT ON (jk.artykul_id) jk.artykul_id, j.id
          FROM orzecznictwo_budowa.jednostka_klucz jk
          JOIN akty.akt a ON a.eli = jk.eli
          JOIN akty.jednostka j ON j.akt_id = a.id AND j.numer_kanon = jk.alias
         WHERE NOT EXISTS (SELECT 1 FROM orzecznictwo_budowa.artykul_jednostka aj
                            WHERE aj.artykul_id = jk.artykul_id)
         ORDER BY jk.artykul_id, j.id
        ON CONFLICT (artykul_id) DO NOTHING""")
    domk = kur.rowcount
    # Doładowanie do powolanie z agregacją; kolizja klucza (nr, jednostka_id, zrodlo)
    # sumuje powołania — bez zmiany jednostki (wzór 11_przypiecie_jednostek).
    kur.execute("""INSERT INTO orzecznictwo.powolanie (orzeczenie_nr, jednostka_id, zrodlo, pewnosc, powolan)
        SELECT w.orzeczenie_nr, aj.jednostka_id, w.zrodlo, max(w.pewnosc), count(*)
          FROM orzecznictwo_budowa.powolanie_wsad w
          JOIN orzecznictwo_budowa.artykul_jednostka aj ON aj.artykul_id = w.artykul_id
          JOIN orzecznictwo.orzeczenie o ON o.nr = w.orzeczenie_nr
         WHERE aj.jednostka_id IS NOT NULL
           AND NOT EXISTS (SELECT 1 FROM orzecznictwo.powolanie p
                            WHERE p.orzeczenie_nr=w.orzeczenie_nr AND p.jednostka_id=aj.jednostka_id
                              AND p.zrodlo=w.zrodlo)
         GROUP BY w.orzeczenie_nr, aj.jednostka_id, w.zrodlo
        ON CONFLICT (orzeczenie_nr, jednostka_id, zrodlo)
        DO UPDATE SET powolan = orzecznictwo.powolanie.powolan + EXCLUDED.powolan""")
    powolan = kur.rowcount
    pol.commit()
    return {"artykulow_domknietych": domk, "wierszy_powolan_doladowanych": powolan}


def wykonaj_C1(pol, kur) -> dict:
    n = _partiami(pol, kur, "C1", """
        UPDATE orzecznictwo.orzeczenie SET wady = array_remove(wady, 'brak-galezi')
         WHERE nr >= %(lo)s AND nr < %(hi)s
           AND 'brak-galezi' = ANY(wady) AND galaz IS NOT NULL""")
    return {"wierszy_zmienionych": n}


def wykonaj_C2(pol, kur, mapa: dict[str, str]) -> dict:
    """Galaz z repertorium — staging w budowie, potem UPDATE partiami po nr."""
    kur.execute("SELECT to_regclass('orzecznictwo_budowa.galaz_18')")
    if kur.fetchone()[0] is None:
        kur.execute("CREATE TABLE orzecznictwo_budowa.galaz_18 (nr bigint PRIMARY KEY, galaz text)")
        pol.commit()
        lo_min, hi_max = _zakres_nr(kur)
        lo = _postep().get("C2:staging", lo_min)
        while lo <= hi_max:
            hi = lo + PARTIA
            kur.execute("SELECT nr, organ, sygnatura FROM orzecznictwo.orzeczenie "
                        "WHERE nr >= %s AND nr < %s AND galaz IS NULL AND duplikat_do IS NULL",
                        (lo, hi))
            wsad = [(nr, galaz_z_kodu(kod_repertorium(s), org, mapa)) for nr, org, s in kur.fetchall()]
            wsad = [(nr, g) for nr, g in wsad if g is not None]
            if wsad:
                with kur.copy("COPY orzecznictwo_budowa.galaz_18 (nr, galaz) FROM STDIN") as cp:
                    for row in wsad:
                        cp.write_row(row)
            pol.commit()
            stan = _postep(); stan["C2:staging"] = hi; _zapisz_postep(stan)
            lo = hi
        kur.execute("ANALYZE orzecznictwo_budowa.galaz_18")
        pol.commit()
    n = _partiami(pol, kur, "C2:apply", """
        UPDATE orzecznictwo.orzeczenie o
           SET galaz = s.galaz, galaz_zrodlo = 'repertorium/srednia'
          FROM orzecznictwo_budowa.galaz_18 s
         WHERE o.nr = s.nr AND o.nr >= %(lo)s AND o.nr < %(hi)s AND o.galaz IS NULL""")
    return {"wierszy_nadana_galaz": n}


def wykonaj_C3(pol, kur, klucz_id: dict[str, int]) -> dict:
    kur.execute("SELECT to_regclass('orzecznictwo_budowa.sad_18')")
    if kur.fetchone()[0] is None:
        kur.execute("CREATE TABLE orzecznictwo_budowa.sad_18 (nr bigint PRIMARY KEY, sad_id bigint)")
        pol.commit()
        lo_min, hi_max = _zakres_nr(kur)
        lo = _postep().get("C3:staging", lo_min)
        while lo <= hi_max:
            hi = lo + PARTIA
            kur.execute("SELECT nr, sygnatura FROM orzecznictwo.orzeczenie "
                        "WHERE nr >= %s AND nr < %s AND organ='WSA' AND sad_id IS NULL "
                        "AND duplikat_do IS NULL", (lo, hi))
            wsad = [(nr, sad_wsa(s, klucz_id)) for nr, s in kur.fetchall()]
            wsad = [(nr, sid) for nr, sid in wsad if sid is not None]
            if wsad:
                with kur.copy("COPY orzecznictwo_budowa.sad_18 (nr, sad_id) FROM STDIN") as cp:
                    for row in wsad:
                        cp.write_row(row)
            pol.commit()
            stan = _postep(); stan["C3:staging"] = hi; _zapisz_postep(stan)
            lo = hi
        kur.execute("ANALYZE orzecznictwo_budowa.sad_18")
        pol.commit()
    n = _partiami(pol, kur, "C3:apply", """
        UPDATE orzecznictwo.orzeczenie o SET sad_id = s.sad_id
          FROM orzecznictwo_budowa.sad_18 s
         WHERE o.nr = s.nr AND o.nr >= %(lo)s AND o.nr < %(hi)s
           AND o.sad_id IS NULL AND o.organ='WSA'""")
    return {"wierszy_nadany_sad": n}


def wykonaj_C4(pol, kur) -> dict:
    kur.execute("""UPDATE orzecznictwo.orzeczenie
                      SET sygnatura_norm = upper(regexp_replace(sygnatura, '\\s+', ' ', 'g'))
                    WHERE sygnatura_norm IS NULL AND sygnatura IS NOT NULL""")
    syg = kur.rowcount
    pol.commit()
    return {"sygnatura_norm_uzupelnionych": syg,
            "uwaga": "daty i sygnatury bez surowej wymagają plików źródłowych — poza tym biegiem"}


# ================================================================= sterowanie


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dsn", default=os.environ.get("LEX_DSN", DSN_DOMYSLNY))
    grupa = ap.add_mutually_exclusive_group()
    grupa.add_argument("--na-sucho", action="store_true", help="suchy bieg (domyślny)")
    grupa.add_argument("--wykonaj", action="store_true", help="właściwy zapis partiami")
    ap.add_argument("--probka", type=int, default=1000, help="rozmiar próby 500–2000")
    ap.add_argument("--ziarno", default="metadane-18-2026-09-15")
    ap.add_argument("--etap", choices=[*PODETAPY, "wszystko"], default="wszystko")
    a = ap.parse_args()
    na_sucho = not a.wykonaj
    if not (500 <= a.probka <= 2000):
        raise SystemExit("--probka musi być w zakresie 500–2000")
    etapy = list(PODETAPY) if a.etap == "wszystko" else [a.etap]
    start = time.time()

    with psycopg.connect(a.dsn, autocommit=False) as pol:
        with pol.cursor() as kur:
            kur.execute("SET statement_timeout = '600s'")
            slow = wczytaj_slowniki(kur)
            if na_sucho:
                metryka = {"etap": ETAP, "skrypt": SKRYPT, "tryb": "na-sucho",
                           "probka": a.probka, "ziarno": a.ziarno,
                           "start": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                if "A" in etapy:
                    metryka["A_przepis_glowny"] = sucho_A(kur, a.probka, a.ziarno)
                if "B" in etapy:
                    metryka["B_powolania"] = sucho_B(kur)
                if "C1" in etapy:
                    metryka["C1_wada_brak_galezi"] = sucho_C1(kur)
                if "C2" in etapy:
                    metryka["C2_galaz_repertorium"] = sucho_C2(
                        kur, a.probka, a.ziarno, slow["galaz_repertorium"])
                if "C3" in etapy:
                    metryka["C3_sad_wsa"] = sucho_C3(
                        kur, a.probka, a.ziarno, slow["sad_klucz_id"])
                if "C4" in etapy:
                    metryka["C4_data_sygnatura"] = sucho_C4(kur)
                pol.rollback()  # suchy bieg niczego nie zapisuje
                metryka["sekund"] = round(time.time() - start, 1)
                (ROBOCZE / "METRYKA-orzecznictwo-metadane-18.json").write_text(
                    json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
                print(json.dumps(metryka, ensure_ascii=False, indent=1))
                dziennik(f"suchy bieg zakończony ({metryka['sekund']} s), próba {a.probka}")
                return 0

            # --- właściwy zapis (koordynator) ---
            kur.execute("SELECT wspolne.bieg_start(%s, %s)", (ETAP, SKRYPT))
            bieg = kur.fetchone()[0]
            pol.commit()
            metryka = {"etap": ETAP, "skrypt": SKRYPT, "tryb": "wykonaj", "bieg": bieg}
            if "C1" in etapy:
                metryka["C1"] = wykonaj_C1(pol, kur)
            if "A" in etapy:
                metryka["A"] = wykonaj_A(pol, kur)
            if "B" in etapy:
                metryka["B"] = wykonaj_B(pol, kur)
            if "C2" in etapy:
                metryka["C2"] = wykonaj_C2(pol, kur, slow["galaz_repertorium"])
            if "C3" in etapy:
                metryka["C3"] = wykonaj_C3(pol, kur, slow["sad_klucz_id"])
            if "C4" in etapy:
                metryka["C4"] = wykonaj_C4(pol, kur)
            kur.execute("SELECT wspolne.bieg_koniec(%s, 'ok', NULL, NULL, NULL, %s)",
                        (bieg, json.dumps(metryka, ensure_ascii=False)))
            pol.commit()
            metryka["sekund"] = round(time.time() - start, 1)
            (ROBOCZE / "METRYKA-orzecznictwo-metadane-18.json").write_text(
                json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
            print(json.dumps(metryka, ensure_ascii=False, indent=1))
            dziennik(f"zapis zakończony ({metryka['sekund']} s), etapy {etapy}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

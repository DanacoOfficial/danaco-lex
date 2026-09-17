#!/usr/bin/env python3
"""Kolekcja lex_przepisy_v2 — wektory jednostek art/par w mocy, klucz = jednostka.nr.

Uzgodnione z koordynatorem (danaco-lex-c2), zasada pointer-swap:

  * NOWA kolekcja `lex_przepisy_v2`; produkcyjna `lex_przepisy` nietknięta jako
    droga odwrotu. Po weryitikacji v2 przestawiamy alias `przepisy` na v2.
  * Identyfikator punktu = `jednostka.nr` (numer DanacoLex) — jeden klucz w całym
    składzie: tym samym wiąże `pismiennictwo.norma_tezy` tezę z jednostką i tego
    samego użyto w `lex_tezy_v1`. Bez kolizji, bez dopasowywania po ładunku.
  * Cały zakres art/par w mocy nieuchylonych (~257 tys.), nie tylko brakujące —
    jedna spójna kolekcja, pokrycie liczone wprost po nr, nie po eli+oznaczeniu.
  * Postać etykiety jak w produkcji (jedna etykieta „numer · nazwa · tytuł/fraza"),
    do decyzji Operatora o rozczłonkowaniu. Gdzie jest tytuł redakcyjny — tytuł;
    gdzie nie — fraza zasadnicza z początku brzmienia.
  * Odcięcie: `nr <= cutoff` ustalone na `max(nr)` w chwili startu; przyrosty po
    tym momencie do następnego biegu.

Etykiety i zanurzenie z `wektory_jednostki_pokrycie.py` (ten sam model, ta sama
postać). 8 wątków, 1 proces, inter_op=1 — pomiar koordynacji: zrównoleglenie nie
pomaga, bieg ograniczony przepustowością pamięci.

    /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/wektory_jednostki_v2.py --sucho
    /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/wektory_jednostki_v2.py --wczytaj --zatwierdz
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wektory_jednostki_pokrycie as G6  # noqa: E402

DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
QDRANT = G6.QDRANT
KOLEKCJA = "lex_przepisy_v2"
WYMIAR = 1024

import re as _re
_RX_TOKEN = _re.compile(r"[0-9A-Za-zĄąĆćĘꣳŃńÓóŚśŻżŹź]+")


_RX_LIT = _re.compile(r"[A-Za-zĄąĆćĘꣳŃńÓóŚśŻżŹź]")
_RX_MARKER = _re.compile(r"^\s*(?:Art\.|§)\s*\S+\.?\s*")
_RX_UCH = _re.compile(r"\(uchylony\)", _re.I)

# Wykluczenia per-jednostka, które trafiają też w treść merytoryczną tylko dlatego,
# że wspomina ona wyzwalacz („(uchylony)", „wchodzi w życie"). Pomiar 15.09.2026:
# 14 421 jednostek substancjalnych nadwykluczonych (uchylony 59%, treść-zm. 73%,
# wejście 33%, traci-moc 18%). Poprawka: wykluczać tylko gdy jednostka NIE jest
# substancjalna — treść po zdjęciu znacznika i markerów ma ≤ PROG_TRESCI liter.
WYKLUCZ_PER_JEDN = {"uchylony-w-tekscie", "wejscie-w-zycie", "traci-moc", "tresc-zmieniajaca"}
PROG_TRESCI = 300


def substancjalny(tekst: str) -> int:
    """Liczba liter treści jednostki po zdjęciu znacznika i markerów „(uchylony)"."""
    t = _RX_MARKER.sub("", tekst or "")
    t = _RX_UCH.sub("", t)
    return len(_RX_LIT.findall(t))


def jakosc_tekstu(tekst: str) -> float:
    """Czystość tekstu po UDZIALE tokenów jednoliterowych — wykrywa rozspacjowany OCR.

    Miara z `wektory_jednostki_pokrycie.py` liczyła każdą jednoliterową literę jako
    szum OCR i odrzucała 37 % ważnych artykułów: polskie słowa jednoliterowe
    („w", „i", „z", „o") i znaczniki wyliczeń są w tekście prawnym gęste. Tekst
    czysty ma 8–15 % tokenów jednoliterowych, rozspacjowany OCR 50–90 % — próg na
    udziale, nie na obecności, rozdziela je bez fałszywych odrzutów (0 % na 3 464
    brzmieniach nienowelizujących wobec 37 % miary poprzedniej).
    """
    tok = _RX_TOKEN.findall(G6.norm(tekst))
    if not tok:
        return 0.0
    jed = sum(1 for w in tok if len(w) == 1 and w.isalpha())
    return round(1.0 - min(1.0, max(0.0, (jed / len(tok) - 0.25) / 0.35)), 3)
POSTEP = Path("/danaco/uzytkownik/danaco-root/tmp") / "G6-v2-postep.json"

SQL_CEL = """
SELECT j.id, j.nr, j.poziom, j.oznaczenie, j.numer_kanon, j.tytul,
       a.eli, a.rok, a.typ, a.skrot,
       coalesce(a.nazwa_potoczna, a.tytul) AS nazwa_src, b.tekst
  FROM akty.jednostka j
  JOIN akty.akt a ON a.id = j.akt_id
  JOIN akty.brzmienie b ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
 WHERE a.w_mocy AND NOT j.uchylony AND j.poziom IN ('art', 'par')
   AND j.nr <= %(cutoff)s
   AND (%(modul)s = 1 OR (j.nr %% %(modul)s) = %(reszta)s)
 ORDER BY j.nr
"""


def cutoff_teraz(con) -> int:
    with con.cursor() as k:
        k.execute("SELECT max(nr) FROM akty.jednostka")
        return k.fetchone()[0]


def zaloz_kolekcje() -> None:
    r = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", timeout=15)
    if r.status_code == 200:
        return
    r = requests.put(f"{QDRANT}/collections/{KOLEKCJA}", timeout=60, json={
        "vectors": {"size": WYMIAR, "distance": "Cosine"},
        "optimizers_config": {"default_segment_number": 4},
    })
    if r.status_code not in (200, 201):
        raise SystemExit(f"Qdrant nie założył {KOLEKCJA}: {r.status_code} {r.text[:200]}")


def nry_w_kolekcji() -> set[int]:
    """Punkty już policzone — do wznowienia. Pusto, gdy kolekcji nie ma."""
    nry: set[int] = set()
    r = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", timeout=15)
    if r.status_code != 200:
        return nry
    offset = None
    while True:
        cialo = {"limit": 10000, "with_payload": False, "with_vector": False}
        if offset is not None:
            cialo["offset"] = offset
        w = requests.post(f"{QDRANT}/collections/{KOLEKCJA}/points/scroll",
                          json=cialo, timeout=120).json()["result"]
        for p in w["points"]:
            nry.add(int(p["id"]))
        offset = w.get("next_page_offset")
        if offset is None:
            break
    return nry


def punkt(e: dict, rekord: dict) -> dict:
    return {
        "id": rekord["nr"],
        "payload": {
            "etykieta": e["etykieta"],
            "akt": rekord["skrot"],
            "eli": rekord["eli"],
            "oznaczenie": rekord["oznaczenie"],
            "uchylony": 0,
            "nr": rekord["nr"],
        },
    }


def wypisz_etykiety(plik: str, prog: float) -> dict:
    """Tryb dla RunPod: wypisz etykiety do jsonl, NIE licz wektorów.

    Decyzja Operatora 15.09: postać ROZCZŁONKOWANA — trzy osobne wektory na punkt
    (numer, akt, tytuł), wzór `lex_przepisy_trzy`. Każdy wiersz niesie trzy teksty
    do zanurzenia; pody liczą BGE-M3 dla każdego z nich na GPU i zasilają kolekcję
    z wektorami nazwanymi {numer, akt, tytul}. Klucz punktu = `jednostka.nr` (jeden
    klucz w składzie). Tu tylko odczyt bazy i zapis pliku — bez procesora.
    """
    import psycopg
    from psycopg.rows import dict_row
    with psycopg.connect(DSN, autocommit=True) as con:
        cutoff = cutoff_teraz(con)
        with con.cursor(row_factory=dict_row) as cur:
            cur.execute(SQL_CEL, {"cutoff": cutoff, "modul": a.modul, "reszta": a.reszta})
            wiersze = cur.fetchall()
    wypisanych = odrzuconych = 0
    with open(plik, "w", encoding="utf-8") as f:
        for rekord in wiersze:
            e = G6.zbuduj_etykiety(rekord)
            jak = jakosc_tekstu(rekord["tekst"])
            powod = G6.powod_wykluczenia(rekord["tekst"], e["nazwa"], rekord["typ"])
            if powod in WYKLUCZ_PER_JEDN and substancjalny(rekord["tekst"]) > PROG_TRESCI:
                powod = None
            if powod or not e["fraza"] or G6.RX_ADNOTACJA.match(e["fraza"]) or jak < prog:
                odrzuconych += 1
                continue
            # Trzy teksty do zanurzenia — dokładnie jak teksty_wektorow dla trzy.*
            f.write(json.dumps({
                "nr": rekord["nr"],
                "numer": e["numer"],
                "akt": e["nazwa"],
                "tytul": e["fraza"] or e["nazwa"],
                "eli": rekord["eli"], "oznaczenie": rekord["oznaczenie"],
                "skrot": rekord["skrot"], "uchylony": 0,
            }, ensure_ascii=False) + "\n")
            wypisanych += 1
    dane = {"tryb": "etykiety-rozczlonkowane", "plik": plik, "cutoff_nr": cutoff,
            "postac": "trzy wektory: numer, akt, tytul", "klucz_punktu": "jednostka.nr",
            "wypisanych": wypisanych, "odrzuconych": odrzuconych}
    print(json.dumps(dane, ensure_ascii=False), flush=True)
    return dane


def bieg(sucho: bool, watki: int, wsad: int, prog: float,
         modul: int = 1, reszta: int = 0) -> dict:
    import psycopg
    from psycopg.rows import dict_row

    with psycopg.connect(DSN, autocommit=True) as con:
        cutoff = cutoff_teraz(con)
        with con.cursor(row_factory=dict_row) as cur:
            cur.execute(SQL_CEL, {"cutoff": cutoff, "modul": modul, "reszta": reszta})
            wiersze = cur.fetchall()
    print(f"cutoff nr <= {cutoff} · kandydatów art/par: {len(wiersze)}", flush=True)

    zrobione = set() if sucho else nry_w_kolekcji()
    if zrobione:
        print(f"wznowienie: {len(zrobione)} punktów już w {KOLEKCJA}", flush=True)

    zanurzacz = None if sucho else G6.Zanurzacz(watki)
    if not sucho:
        zaloz_kolekcje()

    bufor: list[dict] = []
    wyslane = pominietych = odrzuconych = 0
    odrzut_powody: dict[str, int] = {}
    odrzut_probka: list[dict] = []
    t0 = time.time()

    def wyslij(wymus=False):
        nonlocal wyslane, bufor
        if bufor and (wymus or len(bufor) >= wsad):
            r = requests.put(f"{QDRANT}/collections/{KOLEKCJA}/points?wait=false",
                             json={"points": bufor}, timeout=180)
            if r.status_code != 200:
                raise SystemExit(f"Qdrant odmówił zapisu: {r.status_code} {r.text[:200]}")
            wyslane += len(bufor)
            bufor = []

    for i, rekord in enumerate(wiersze):
        if rekord["nr"] in zrobione:
            pominietych += 1
            continue
        e = G6.zbuduj_etykiety(rekord)
        jak = jakosc_tekstu(rekord["tekst"])   # miara naprawiona, nie e["jakosc"]
        powod = G6.powod_wykluczenia(rekord["tekst"], e["nazwa"], rekord["typ"])
        # Wzorce per-jednostka trafiały w treść merytoryczną wspominającą wyzwalacz
        # (14 421 nadwykluczonych). Wykluczamy je tylko, gdy jednostka nie ma
        # substancji; próg 300 liter po zdjęciu znacznika (rozkład: dwie populacje,
        # próg w dolinie między nimi, bez ciętego skupiska).
        if powod in WYKLUCZ_PER_JEDN and substancjalny(rekord["tekst"]) > PROG_TRESCI:
            powod = None
        powod = (powod
                 or ("brak-frazy" if not e["fraza"] else None)
                 or ("adnotacja" if e["fraza"] and G6.RX_ADNOTACJA.match(e["fraza"]) else None)
                 or (f"jakosc<{prog}" if jak < prog else None))
        if powod:
            odrzuconych += 1
            odrzut_powody[powod] = odrzut_powody.get(powod, 0) + 1
            if len(odrzut_probka) < 15:
                odrzut_probka.append({"nr": rekord["nr"], "eli": rekord["eli"],
                                      "ozn": rekord["oznaczenie"], "powod": powod,
                                      "tekst": (rekord["tekst"] or "")[:90]})
            continue
        if sucho:
            wyslane += 1
            if wyslane <= 3:
                print(f"  próbka: id={rekord['nr']} {e['etykieta'][:90]}", flush=True)
            continue
        wek = zanurzacz.licz([e["etykieta"]])[0]
        p = punkt(e, rekord)
        p["vector"] = wek.tolist()
        bufor.append(p)
        wyslij()
        if wyslane and wyslane % 20000 == 0:
            tempo = wyslane / max(1e-6, time.time() - t0)
            print(f"  {wyslane} pkt · {tempo:.1f}/s · odrzuconych {odrzuconych}", flush=True)
    if not sucho:
        wyslij(wymus=True)

    dane = {"kolekcja": KOLEKCJA, "cutoff_nr": cutoff, "kandydatow": len(wiersze),
            "wyslanych": wyslane, "pominietych": pominietych, "odrzuconych": odrzuconych,
            "odrzut_powody": dict(sorted(odrzut_powody.items(), key=lambda t: -t[1])),
            "sekund": round(time.time() - t0, 1), "sucho": sucho}
    if sucho and odrzut_probka:
        dane["odrzut_probka"] = odrzut_probka
    if not sucho:
        POSTEP.write_text(json.dumps(dane, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(dane, ensure_ascii=False), flush=True)
    return dane


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sucho", action="store_true", help="tryb próby: liczy kandydatów, nie zapisuje")
    ap.add_argument("--wczytaj", action="store_true", help="zapis do Qdrant (wymaga --zatwierdz)")
    ap.add_argument("--etykiety", metavar="PLIK",
                    help="wypisz etykiety do jsonl dla RunPod (nie licz wektorów)")
    ap.add_argument("--zatwierdz", action="store_true")
    ap.add_argument("--watki", type=int, default=8)
    # Podzial biegu na rozlaczne czesci po reszcie z dzielenia numeru DanacoLex.
    # Jeden proces liczy 8 watkami i zajmuje ok. 790 % procesora z 2 400 %
    # dostepnych — reszta maszyny stoi. Dziesiec czesci po dwa watki wypelnia ja
    # bez wchodzenia sobie w droge; kazda czesc wznawia sie osobno.
    ap.add_argument("--modul", type=int, default=1)
    ap.add_argument("--reszta", type=int, default=0)
    ap.add_argument("--wsad", type=int, default=256)
    ap.add_argument("--prog-jakosci", type=float, default=0.6)
    a = ap.parse_args()
    if a.etykiety:
        wypisz_etykiety(a.etykiety, a.prog_jakosci)
        return 0
    if a.wczytaj and not a.zatwierdz:
        raise SystemExit("ODMOWA: --wczytaj wymaga --zatwierdz.")
    return 0 if bieg(sucho=not a.wczytaj, watki=a.watki, wsad=a.wsad,
                     prog=a.prog_jakosci, modul=a.modul, reszta=a.reszta) else 0


if __name__ == "__main__":
    raise SystemExit(main())

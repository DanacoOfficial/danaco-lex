#!/usr/bin/env python3
"""Wskaźnik trafień usługi zapytań :8713 — pomiar na kilkuset zapytaniach z wzorcem.

Pomiar z rozdz. 13 (`uslugi/zapytania/pomiar.py`) ma dziesięć zapytań — to próba
kontrolna, nie wskaźnik. Tu każde zapytanie ma rozstrzygnięty wzorzec, a wynik
liczy się jako trafienie na pozycji 1, w pierwszej piątce i w pierwszej dziesiątce.

Zestawy:

  A1  adresowane, kodeksy       „art. 415 kc"         wzorzec: ta jednostka
  A2  adresowane, inne ustawy   „art. 12 UGN"          wzorzec: ta jednostka
  A3  sygnatury orzeczeń        „III CZP 34/20"        wzorzec: to orzeczenie
  B   tezy → przepis główny     12 pierwszych słów tezy; wzorzec: jedyny przepis
                                 powołany w orzeczeniu (`przepis_glowny_pewnosc = 1`)
  C   tytuły jednostek          tytuł jednostki dosłownie — górna granica
                                 scenariusza „prawnik wpisuje frazę bliską tytułowi"
  D   zapytania prawnicze       napisane przez agentów do losowych przepisów:
                                 `bliskie` (fraza bliska zagadnieniu) i `opisowe`
                                 (sytuacja własnymi słowami); plik `zapytania-D.jsonl`

Dopasowanie jednostki: ten sam ELI i ten sam numer (indeks górny sprowadzony do
cyfr, bez daszka). Wynik łagodny dopuszcza zamiast ELI zgodny skrót aktu — ładunek
wektorów bywa przypięty do innego ogniwa łańcucha tego samego aktu.

    python3 produkcja/bramka/wskaznik_trafien.py probka     # próbka do zestawu D
    python3 produkcja/bramka/wskaznik_trafien.py pomiar     # A1–C (+D, gdy są zapytania)
    python3 produkcja/bramka/wskaznik_trafien.py pomiar D   # tylko wybrane zestawy
"""
from __future__ import annotations

import collections
import importlib.util
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

import psycopg

# Plik stoi w `produkcja/bramka/`, więc korzeń projektu jest dwa poziomy wyżej
# (przeniesienie z 21.09.2026 zostawiło tu starą głębokość).
KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN))

from uslugi.zapytania.rozbior import klucz_sygnatury

_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
# Zbiór zapytań (149 pozycji z rozstrzygniętą odpowiedzią) zostaje w repozytorium — jest
# ułożony ręcznie i nie da się go odtworzyć. Wyniki pomiarów idą poza projekt.
KAT = KORZEN / "produkcja" / "bramka"
WYNIKI = miejsca.ROBOCZE / "wskaznik"
USLUGA = "http://127.0.0.1:8713/zapytanie"
DSN = "host=127.0.0.1 dbname=lex user=lex_budowa"
ZIARNO = "wskaznik-2026-09-15"
N = {"A1": 300, "A2": 200, "A3": 300, "B": 300, "C": 300}
POPULARNE = {"KC": "kc", "KPC": "kpc", "KK": "kk", "KPK": "kpk", "KP": "kp",
             "KRO": "kro", "KSH": "ksh", "KW": "kw", "KPA": "kpa", "KKW": "kkw", "KKS": "kks"}
INDEKS_GORNY = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
RE_NUMER = re.compile(r"^\s*(?:art\.?|§)\s*([0-9]+[a-z]*[⁰¹²³⁴⁵⁶⁷⁸⁹^0-9]*)", re.IGNORECASE)
NIE_DO_ZAPYTAN = re.compile(r"przejściow|dostosowując|końcow|wejści\w* w życie|uchyleni|"
                            r"zmian\w* w przepisach|upoważnieni|delegacj", re.IGNORECASE)


def norm_numer(numer: str | None) -> str | None:
    if not numer:
        return None
    return numer.replace("^", "").translate(INDEKS_GORNY).lower().strip()


def numer_wyniku(w: dict) -> str | None:
    ozn = w.get("oznaczenie") or ""
    dop = RE_NUMER.match(ozn)
    if dop:
        return norm_numer(dop.group(1))
    return norm_numer(ozn) if ozn and re.match(r"^[0-9]", ozn) else None


def zapytaj(tekst: str, limit: int = 10) -> dict:
    zadanie = urllib.request.Request(
        USLUGA, data=json.dumps({"tekst": tekst, "limit": limit, "zloz_rag": False}).encode(),
        headers={"content-type": "application/json"})
    start = time.time()
    try:
        with urllib.request.urlopen(zadanie, timeout=60) as odp:
            dane = json.load(odp)
    except Exception as blad:  # błąd usługi liczy się jako chybienie, nie przerywa pomiaru
        dane = {"blad": str(blad), "wyniki": []}
    dane["_ms"] = (time.time() - start) * 1000
    return dane


def pozycja_jednostki(dane: dict, eli: str, skrot: str | None, numer: str) -> tuple[int | None, int | None]:
    """(pozycja ścisła po ELI, pozycja łagodna po ELI albo skrócie), liczone od 1."""
    cel = norm_numer(numer)
    scisla = lagodna = None
    for i, w in enumerate(dane.get("wyniki", []), 1):
        if w.get("rodzaj") not in (None, "jednostka"):
            continue
        if numer_wyniku(w) != cel:
            continue
        if w.get("eli") == eli and scisla is None:
            scisla = i
        if (w.get("eli") == eli or (skrot and w.get("akt") == skrot)) and lagodna is None:
            lagodna = i
    return scisla, lagodna


def pozycja_orzeczenia(dane: dict, sygnatura: str) -> int | None:
    """Pozycja pierwszego wyniku, którego etykieta zaczyna się od tej sygnatury.

    Porównanie idzie po postaci `sygnatura_norm` (wersaliki, bez polskich znaków),
    bo „II SA/Ld 813/14" i „II SA/Łd 813/14" to ta sama sprawa pod tym samym
    kluczem — porównanie surowego tekstu liczyło ją jako chybienie. Etykieta
    pokazuje sygnaturę bez śmieci ekstrakcji, więc człon etykiety może być
    początkiem surowej sygnatury z próbki („I C 474/14apelację").
    """
    cel = klucz_sygnatury(sygnatura)
    for i, w in enumerate(dane.get("wyniki", []), 1):
        czlon = klucz_sygnatury((w.get("etykieta") or "").split(" · ")[0])
        if czlon and cel.startswith(czlon) and not cel[len(czlon):len(czlon) + 1].isdigit():
            return i
    return None


def pozycja_nr(dane: dict, nr: int) -> int | None:
    """Pozycja tego samego orzeczenia (numer DanacoLex) — ściślej niż po sygnaturze."""
    for i, w in enumerate(dane.get("wyniki", []), 1):
        numer = re.search(r"\d+", str(w.get("nr") or ""))
        if numer and int(numer.group(0)) == nr:
            return i
    return None


def podsumuj(nazwa: str, pozycje: list[int | None], czasy: list[float]) -> dict:
    n = len(pozycje)
    if not n:
        return {"zestaw": nazwa, "zapytan": 0}
    def udzial(k):
        return round(sum(1 for p in pozycje if p is not None and p <= k) / n, 3)
    czasy = sorted(czasy)
    return {"zestaw": nazwa, "zapytan": n, "trafienie@1": udzial(1), "trafienie@5": udzial(5),
            "trafienie@10": udzial(10), "mediana_ms": round(czasy[n // 2], 1),
            "p90_ms": round(czasy[int(n * 0.9)], 1)}


# ─────────────────────────────── próbki ───────────────────────────────

WARUNEK_JEDNOSTKI = """
  NOT j.uchylony AND a.w_mocy
  AND EXISTS (SELECT 1 FROM akty.brzmienie b WHERE b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
              AND left(b.tekst, 80) !~* '\\((uchylony|pominięty)\\)')
"""


def probka_A(k, kody: bool, n: int) -> list[dict]:
    warunek = ("a.skrot = ANY(%(kody)s)" if kody
               else "a.skrot IS NOT NULL AND a.skrot !~ '^DU' AND NOT a.skrot = ANY(%(kody)s)")
    k.execute(f"""SELECT j.id, a.eli, a.skrot, j.numer_kanon, j.poziom FROM akty.jednostka j
                   JOIN akty.akt a ON a.id = j.akt_id
                  WHERE {warunek} AND {WARUNEK_JEDNOSTKI}
                    AND j.numer_kanon ~ '^[0-9]+[a-z]*$'
                  ORDER BY md5(j.id::text || %(z)s) LIMIT %(n)s""",
              {"kody": list(POPULARNE), "z": ZIARNO + ("A1" if kody else "A2"), "n": n})
    wynik = []
    for id_, eli, skrot, numer, poziom in k.fetchall():
        znak = "§" if poziom == "par" else "art."
        skrot_zap = POPULARNE.get(skrot, skrot)
        wynik.append({"id": id_, "eli": eli, "skrot": skrot, "numer": numer,
                      "zapytanie": f"{znak} {numer} {skrot_zap}"})
    return wynik


def zbierz_probki() -> dict[str, list[dict]]:
    with psycopg.connect(DSN) as c, c.cursor() as k:
        k.execute("SET statement_timeout = '300s'")
        p = {"A1": probka_A(k, True, N["A1"]), "A2": probka_A(k, False, N["A2"])}
        k.execute("""SELECT nr, sygnatura FROM orzecznictwo.orzeczenie
                      WHERE sygnatura IS NOT NULL AND duplikat_do IS NULL
                      ORDER BY md5(nr::text || %(z)s) LIMIT %(n)s""", {"z": ZIARNO + "A3", "n": N["A3"]})
        p["A3"] = [{"nr": nr, "sygnatura": s, "zapytanie": s} for nr, s in k.fetchall()]
        k.execute(f"""SELECT t.id, t.teza, a.eli, a.skrot, j.numer_kanon
                        FROM pismiennictwo.teza t
                        JOIN orzecznictwo.orzeczenie o ON o.nr = t.orzeczenie_nr
                        JOIN akty.jednostka j ON j.id = o.przepis_glowny_id
                        JOIN akty.akt a ON a.id = j.akt_id
                       WHERE t.postac = 'teza' AND t.duplikat_do IS NULL
                         AND o.przepis_glowny_pewnosc = 1 AND length(t.teza) > 80
                         AND {WARUNEK_JEDNOSTKI}
                       ORDER BY md5(t.id::text || %(z)s) LIMIT %(n)s""", {"z": ZIARNO + "B", "n": N["B"]})
        p["B"] = [{"id": i, "eli": e, "skrot": s, "numer": nk,
                   "zapytanie": " ".join(teza.split()[:12])} for i, teza, e, s, nk in k.fetchall()]
        k.execute(f"""SELECT j.id, a.eli, a.skrot, j.numer_kanon, j.tytul FROM akty.jednostka j
                        JOIN akty.akt a ON a.id = j.akt_id
                       WHERE j.tytul IS NOT NULL AND length(j.tytul) > 8
                         AND a.skrot IS NOT NULL AND a.skrot !~ '^DU' AND {WARUNEK_JEDNOSTKI}
                       ORDER BY md5(j.id::text || %(z)s) LIMIT %(n)s""", {"z": ZIARNO + "C", "n": 3 * N["C"]})
        p["C"] = [{"id": i, "eli": e, "skrot": s, "numer": nk, "zapytanie": t}
                  for i, e, s, nk, t in k.fetchall() if not NIE_DO_ZAPYTAN.search(t)][:N["C"]]
    return p


def probka_D(n: int = 150) -> None:
    with psycopg.connect(DSN) as c, c.cursor() as k:
        k.execute("SET statement_timeout = '300s'")
        k.execute(f"""SELECT j.id, a.eli, a.skrot, a.tytul, j.numer_kanon, j.tytul,
                             (SELECT left(regexp_replace(b.tekst, '\\s+', ' ', 'g'), 450)
                                FROM akty.brzmienie b WHERE b.jednostka_id = j.id
                                 AND upper_inf(b.obowiazuje) LIMIT 1)
                        FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
                       WHERE j.tytul IS NOT NULL AND length(j.tytul) > 8
                         AND a.skrot IS NOT NULL AND a.skrot !~ '^DU' AND {WARUNEK_JEDNOSTKI}
                       ORDER BY md5(j.id::text || %(z)s) LIMIT %(n)s""", {"z": ZIARNO + "D", "n": 4 * n})
        wiersze = [w for w in k.fetchall() if not NIE_DO_ZAPYTAN.search(w[5] or "")][:n]
    with (WYNIKI / "probka-D.jsonl").open("w", encoding="utf-8") as f:
        for id_, eli, skrot, akt, numer, tytul, tekst in wiersze:
            f.write(json.dumps({"id": id_, "eli": eli, "skrot": skrot, "akt": akt, "numer": numer,
                                "tytul": tytul, "tekst": tekst}, ensure_ascii=False) + "\n")
    print(f"próbka D: {len(wiersze)} przepisów → {WYNIKI / 'probka-D.jsonl'}")


# ─────────────────────────────── pomiar ───────────────────────────────

def pomiar(tylko: str | None = None) -> None:
    probki = zbierz_probki() if not tylko or any(not x.startswith("D") for x in tylko.split(",")) else {}
    zapytania_D = KAT / "zapytania-D.jsonl"
    if zapytania_D.exists():
        rekordy = [json.loads(l) for l in zapytania_D.open(encoding="utf-8") if l.strip()]
        for wariant in ("bliskie", "opisowe"):
            probki[f"D-{wariant}"] = [{"id": r["id"], "eli": r["eli"], "skrot": r["skrot"],
                                       "numer": r["numer"], "zapytanie": r[wariant]}
                                      for r in rekordy if r.get(wariant)]
    if tylko:
        probki = {k: v for k, v in probki.items() if any(k.startswith(x) for x in tylko.split(","))}
    wyniki, szczegoly = [], []
    for zestaw, lista in probki.items():
        pozycje, lagodne, czasy, tory = [], [], [], collections.Counter()
        pozycje_nr: list[int | None] = []
        for p in lista:
            dane = zapytaj(p["zapytanie"])
            czasy.append(dane["_ms"])
            if zestaw == "A3":
                poz = pozycja_orzeczenia(dane, p["sygnatura"])
                lag = poz
                pozycje_nr.append(pozycja_nr(dane, p["nr"]))
            else:
                poz, lag = pozycja_jednostki(dane, p["eli"], p.get("skrot"), p["numer"])
            pozycje.append(poz)
            lagodne.append(lag)
            if lag:
                tory["+".join(dane["wyniki"][lag - 1].get("tory") or [])] += 1
            szczegoly.append({"zestaw": zestaw, **p, "pozycja": poz, "pozycja_lagodna": lag,
                              **({"pozycja_nr": pozycje_nr[-1]} if zestaw == "A3" else {}),
                              "tor": dane.get("tor"), "ms": round(dane["_ms"], 1),
                              "blad": dane.get("blad"),
                              "top5": [{"etykieta": (w.get("etykieta") or "")[:140], "eli": w.get("eli"),
                                        "oznaczenie": w.get("oznaczenie"), "tory": w.get("tory")}
                                       for w in dane.get("wyniki", [])[:5]]})
        s = podsumuj(zestaw, pozycje, czasy)
        s["lagodnie"] = {k: v for k, v in podsumuj(zestaw, lagodne, czasy).items()
                         if k.startswith("trafienie")}
        s["trafienia_wg_torow"] = dict(tory)
        if pozycje_nr:
            # To samo orzeczenie (nr), nie tylko ta sama sygnatura — tę samą
            # sygnaturę nosi czasem kilka spraw różnych sądów.
            s["to_samo_orzeczenie"] = {k: v for k, v in podsumuj(zestaw, pozycje_nr, czasy).items()
                                       if k.startswith("trafienie")}
        wyniki.append(s)
        print(json.dumps(s, ensure_ascii=False), flush=True)
    stempel = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    (WYNIKI / f"WSKAZNIK-{stempel}.json").write_text(
        json.dumps({"stempel": stempel, "usluga": USLUGA, "zestawy": wyniki}, ensure_ascii=False, indent=1)
        + "\n", encoding="utf-8")
    with (WYNIKI / f"szczegoly-{stempel}.jsonl").open("w", encoding="utf-8") as f:
        for s in szczegoly:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    print(f"zapisano {WYNIKI / f'WSKAZNIK-{stempel}.json'}", flush=True)


if __name__ == "__main__":
    WYNIKI.mkdir(parents=True, exist_ok=True)
    polecenie = sys.argv[1] if len(sys.argv) > 1 else "pomiar"
    if polecenie == "probka":
        probka_D()
    else:
        pomiar(sys.argv[2] if len(sys.argv) > 2 else None)

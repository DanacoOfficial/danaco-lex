"""Odczyt odnosnikow uchylajacych z tresci aktow prawa miejscowego.

Bieg czyta prawo_miejscowe_budowa.tekst_aktu i wypisuje do
naprawy.uchylenie_miejscowe_20260916 kazdy odnosnik do aktu uchylanego:
klauzula derogacyjna ("traci moc uchwala nr ... z dnia ..."), stwierdzenie
niewaznosci przez organ nadzoru oraz uchylenie wyrokiem sadu. Sam odczyt
niczego nie rozstrzyga - rozstrzygniecie zapada dopiero po dopasowaniu celu.
"""

import os
import re
import sys
from datetime import date
from multiprocessing import Pool

import psycopg

PROCESOW = 4
PARTIA = 5000

MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "wrzesnia": 9, "września": 9, "pazdziernika": 10,
    "października": 10, "listopada": 11, "grudnia": 12,
}

WYZWALACZ = [
    ("uchyla-wprost", re.compile(r"trac[iąa]\w*\s+moc", re.I)),
    ("uchyla-wprost", re.compile(r"uchyla\s+si[eę]\s+(?:w\s+cało[śs]ci\s+)?uchwa[łl]", re.I)),
    ("stwierdza-niewaznosc", re.compile(r"stwierdz\w*\s+(?:si[eę]\s+)?niewa[żz]no[śs][ćc]", re.I)),
    ("wyrok-uchyla", re.compile(r"uchyla\s+zaskar[żz]on\w+\s+uchwa[łl]", re.I)),
]

ODNOSNIK = re.compile(
    r"(?:uchwa[łl]\w*|zarz[ąa]dzeni\w*)\s*"
    r"(?:[Nn][Rr]\.?|[Nn]umer)?\s*"
    r"([IVXLCDM]+[/.\-][0-9]+[/.\-][0-9]{2,4}|[0-9]+[/.\-][0-9]+[/.\-][0-9]{2,4}|[0-9]{3,4}\.[0-9]+\.[0-9]{4}|[IVXLCDM]+[/.\-][0-9]{2,4})"
    r"(?:(?:(?!\buchwa[łl])[^.;]){0,200}?z\s+dnia\s+(\d{1,2})\s+([a-zA-Ząćęłńóśźż]+)\s+(\d{4}))?",
    re.I,
)

OKNO = 600


def norm_numer(s: str) -> str:
    s = s.upper().replace(".", "/").replace("-", "/").replace(" ", "")
    czesci = [c for c in s.split("/") if c]
    if czesci and czesci[-1].isdigit() and len(czesci[-1]) == 2:
        rok = int(czesci[-1])
        czesci[-1] = str(1900 + rok if rok > 50 else 2000 + rok)
    return "/".join(czesci)


def czytaj(tekst: str):
    """Zwraca liste (rodzaj, numer, numer_norm, data, fragment)."""
    wynik = []
    widziane = set()
    for rodzaj, wzor in WYZWALACZ:
        for m in wzor.finditer(tekst):
            okno = tekst[m.start(): m.start() + OKNO]
            for o in ODNOSNIK.finditer(okno):
                numer = o.group(1)
                data = None
                if o.group(2):
                    mies = MIESIACE.get(o.group(3).lower())
                    if mies:
                        try:
                            data = date(int(o.group(4)), mies, int(o.group(2))).isoformat()
                        except ValueError:
                            data = None
                klucz = (rodzaj, norm_numer(numer), data)
                if klucz in widziane:
                    continue
                widziane.add(klucz)
                wynik.append((rodzaj, numer, norm_numer(numer), data,
                              re.sub(r"\s+", " ", okno[:300])))
    return wynik


def partia(granice):
    od, do = granice
    dsn = os.environ["DANACO_LEX_DSN"]
    with psycopg.connect(dsn) as spis:
        with spis.cursor() as cur:
            cur.execute(
                "select akt_id, tekst from prawo_miejscowe_budowa.tekst_aktu"
                " where akt_id between %s and %s", (od, do))
            wiersze = cur.fetchall()
        wsad = []
        for akt_id, tekst in wiersze:
            for rodzaj, numer, norm, data, fragment in czytaj(tekst):
                wsad.append((akt_id, rodzaj, numer, norm, data, fragment))
        with spis.cursor() as cur:
            if wsad:
                cur.executemany(
                    "insert into naprawy.uchylenie_miejscowe_20260916"
                    " (akt_zrodlowy_id, rodzaj, cel_numer, cel_numer_norm, cel_data, fragment)"
                    " values (%s,%s,%s,%s,%s,%s)", wsad)
            cur.execute(
                "insert into naprawy.uchylenie_postep_20260916 (id_od, id_do, aktow, odnosnikow)"
                " values (%s,%s,%s,%s) on conflict (id_od) do nothing",
                (od, do, len(wiersze), len(wsad)))
        spis.commit()
    return len(wiersze), len(wsad)


def main() -> None:
    if not os.environ.get("DANACO_LEX_DSN"):
        sys.exit("brak DANACO_LEX_DSN")
    with psycopg.connect(os.environ["DANACO_LEX_DSN"]) as spis:
        cur = spis.cursor()
        cur.execute("select min(akt_id), max(akt_id) from prawo_miejscowe_budowa.tekst_aktu")
        lo, hi = cur.fetchone()
        cur.execute("select id_od from naprawy.uchylenie_postep_20260916")
        zrobione = {r[0] for r in cur.fetchall()}
    granice = [(i, min(i + PARTIA - 1, hi)) for i in range(lo, hi + 1, PARTIA)
               if i not in zrobione]
    aktow = odn = 0
    with Pool(PROCESOW) as p:
        for nr, (a, o) in enumerate(p.imap_unordered(partia, granice), 1):
            aktow += a
            odn += o
            if nr % 20 == 0:
                print(f"{nr}/{len(granice)} aktow {aktow} odnosnikow {odn}", flush=True)
    print(f"koniec: aktow {aktow}, odnosnikow {odn}")


if __name__ == "__main__":
    main()

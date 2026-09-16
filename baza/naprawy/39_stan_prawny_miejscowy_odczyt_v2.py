"""Odczyt odnosnikow uchylajacych - postac druga, z datami zapisanymi cyfra.

Wobec biegu pierwszego (37) dochodza postacie daty spotykane w materiale:
31.05.2017, 31-05-2017, 2017-05-31, 31/05/2017, 31.05.17 oraz miesiac rzymski
(31 V 2017). Kazda z nich liczy sie tylko wtedy, gdy poprzedza ja zwrot
"z dnia" - bez tego zastrzezenia numer uchwaly bywa brany za date.

Akty powyzej progu wielkosci czytane sa oknami z poczatku i konca tekstu:
uchwaly budzetowe z zalacznikami siegaja setek megabajtow i wziete w calosci
zabralyby pamiec serwera.
"""

import os
import re
import sys
from datetime import date
from multiprocessing import Pool

import psycopg

PROCESOW = 2
PARTIA = 5000
PROG_DUZY = 2_000_000
OKNO_DUZE = 400_000
OKNO = 600

MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "wrzesnia": 9, "września": 9, "pazdziernika": 10,
    "października": 10, "listopada": 11, "grudnia": 12,
}
RZYMSKIE = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6,
            "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12}

WYZWALACZ = [
    ("uchyla-wprost", re.compile(r"trac[iąa]\w*\s+moc", re.I)),
    ("uchyla-wprost", re.compile(r"uchyla\s+si[eę]\s+(?:w\s+cało[śs]ci\s+)?uchwa[łl]", re.I)),
    ("stwierdza-niewaznosc", re.compile(r"stwierdz\w*\s+(?:si[eę]\s+)?niewa[żz]no[śs][ćc]", re.I)),
    ("wyrok-uchyla", re.compile(r"uchyla\s+zaskar[żz]on\w+\s+uchwa[łl]", re.I)),
]

NUMER = (r"([IVXLCDM]+[/.\-][0-9]+[/.\-][0-9]{2,4}"
         r"|[0-9]+[/.\-][0-9]+[/.\-][0-9]{2,4}"
         r"|[0-9]{3,4}\.[0-9]+\.[0-9]{4}"
         r"|[IVXLCDM]+[/.\-][0-9]{2,4})")

DATA_SLOWNA = r"z\s+dnia\s+(\d{1,2})\s+([a-zA-Ząćęłńóśźż]+)\s+(\d{4})"
DATA_CYFROWA = r"z\s*dn(?:ia)?\.?\s*(\d{1,2})[.\-/](\d{1,2})[.\-/](\d{2,4})"
DATA_ISO = r"z\s*dn(?:ia)?\.?\s*(\d{4})-(\d{2})-(\d{2})"
DATA_RZYMSKA = r"z\s*dn(?:ia)?\.?\s*(\d{1,2})\s+([IVX]{1,4})\s+(\d{4})"

ODNOSNIK = re.compile(
    r"(?:uchwa[łl]\w*|zarz[ąa]dzeni\w*)\s*(?:[Nn][Rr]\.?|[Nn]umer)?\s*" + NUMER +
    r"(?:(?:(?!\buchwa[łl])[^.;]){0,200}?(?:" + DATA_SLOWNA + r"))?",
    re.I)

# osobne przebiegi dla postaci cyfrowych - kropka konczy zdanie, wiec wzorzec
# slowny z zakazem kropki ich nie siega
ODNOSNIK_CYFRA = [
    ("cyfrowa", re.compile(
        r"(?:uchwa[łl]\w*|zarz[ąa]dzeni\w*)\s*(?:[Nn][Rr]\.?|[Nn]umer)?\s*" + NUMER +
        r".{0,80}?" + DATA_CYFROWA, re.I | re.S)),
    ("iso", re.compile(
        r"(?:uchwa[łl]\w*|zarz[ąa]dzeni\w*)\s*(?:[Nn][Rr]\.?|[Nn]umer)?\s*" + NUMER +
        r".{0,80}?" + DATA_ISO, re.I | re.S)),
    ("rzymska", re.compile(
        r"(?:uchwa[łl]\w*|zarz[ąa]dzeni\w*)\s*(?:[Nn][Rr]\.?|[Nn]umer)?\s*" + NUMER +
        r".{0,80}?" + DATA_RZYMSKA, re.I | re.S)),
]


def norm_numer(s: str) -> str:
    s = s.upper().replace(".", "/").replace("-", "/").replace(" ", "")
    czesci = [c for c in s.split("/") if c]
    if czesci and czesci[-1].isdigit() and len(czesci[-1]) == 2:
        rok = int(czesci[-1])
        czesci[-1] = str(1900 + rok if rok > 50 else 2000 + rok)
    return "/".join(czesci)


def zloz(rok: int, mies: int, dzien: int):
    if rok < 100:
        rok = 1900 + rok if rok > 50 else 2000 + rok
    try:
        return date(rok, mies, dzien).isoformat()
    except ValueError:
        return None


def czytaj(tekst: str):
    wynik = []
    widziane = set()
    for rodzaj, wzor in WYZWALACZ:
        for m in wzor.finditer(tekst):
            okno = tekst[m.start(): m.start() + OKNO]
            trafienia = []
            for o in ODNOSNIK.finditer(okno):
                data = None
                if o.group(2):
                    mies = MIESIACE.get(o.group(3).lower())
                    if mies:
                        data = zloz(int(o.group(4)), mies, int(o.group(2)))
                trafienia.append((o.group(1), data, "slowna"))
            for postac, wzor_c in ODNOSNIK_CYFRA:
                for o in wzor_c.finditer(okno):
                    if postac == "iso":
                        data = zloz(int(o.group(2)), int(o.group(3)), int(o.group(4)))
                    elif postac == "rzymska":
                        mies = RZYMSKIE.get(o.group(3).upper())
                        data = zloz(int(o.group(4)), mies, int(o.group(2))) if mies else None
                    else:
                        data = zloz(int(o.group(4)), int(o.group(3)), int(o.group(2)))
                    if data:
                        trafienia.append((o.group(1), data, postac))
            for numer, data, postac in trafienia:
                klucz = (rodzaj, norm_numer(numer), data)
                if klucz in widziane:
                    continue
                widziane.add(klucz)
                wynik.append((rodzaj, numer, norm_numer(numer), data, postac,
                              re.sub(r"\s+", " ", okno[:300])))
    # gdy ten sam numer wystapil raz bez daty, raz z data - zostaw wersje z data
    z_data = {(r, n) for r, _, n, d, _, _ in wynik if d}
    return [w for w in wynik if w[3] or (w[0], w[2]) not in z_data]


def partia(granice):
    od, do = granice
    dsn = os.environ["DANACO_LEX_DSN"]
    with psycopg.connect(dsn) as spis:
        with spis.cursor() as cur:
            cur.execute(
                "select akt_id,"
                " case when liczba_znakow > %s"
                "      then substring(tekst from 1 for %s) || ' ' ||"
                "           right(tekst, %s)"
                "      else tekst end"
                " from prawo_miejscowe_budowa.tekst_aktu"
                " where akt_id between %s and %s",
                (PROG_DUZY, OKNO_DUZE, OKNO_DUZE, od, do))
            wiersze = cur.fetchall()
        wsad = []
        for akt_id, tekst in wiersze:
            for rodzaj, numer, norm, data, postac, fragment in czytaj(tekst):
                wsad.append((akt_id, rodzaj, numer, norm, data, postac, fragment))
        with spis.cursor() as cur:
            if wsad:
                cur.executemany(
                    "insert into naprawy.uchylenie_miejscowe_v2_20260916"
                    " (akt_zrodlowy_id, rodzaj, cel_numer, cel_numer_norm, cel_data,"
                    "  postac_daty, fragment) values (%s,%s,%s,%s,%s,%s,%s)", wsad)
            cur.execute(
                "insert into naprawy.uchylenie_postep_v2_20260916 (id_od, id_do, aktow, odnosnikow)"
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
        cur.execute("select id_od from naprawy.uchylenie_postep_v2_20260916")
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

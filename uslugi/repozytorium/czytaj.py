#!/usr/bin/env python3
"""Odczyt repozytorium przeglądalnego — punkt `GET /repozytorium/{drzewo}/{ścieżka}`.

Zwraca dzieci węzła z licznikami albo liście stronicowane. Liczniki **nie są
liczone przy odsłonie** — pochodzą z kolumn wypełnionych raz po biegu przez
`uslugi/repozytorium/buduj_drzewa.py` (rozdz. 14.3).

Przekrój stanu tez jest na każdym węźle: `pozycji`, `z_teza`, `z_autoteza`,
`bez_tezy`. Liście drzewa orzecznictwa przyjmują parametr `stan_tezy`
(`z-teza` · `z-autoteza` · `bez-tezy`); brak parametru znaczy wszystkie.

Adres trwały jest tożsamością, ścieżka w drzewie jest tylko drogą dojścia —
dlatego każdy liść niesie swój `adres`, po którym agent sięga po treść.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi import wspolne
from uslugi.zapytania.zlozenie import BAZA_INDEKSU

NA_STRONE = 50
DRZEWA = {
    "akty": "gałąź prawa → rodzaj aktu → akt → jednostka redakcyjna",
    "orzecznictwo": "rodzaj organu → apelacja → okręg → sąd → wydział → rocznik → orzeczenie",
}
_polaczenie: sqlite3.Connection | None = None


def db() -> sqlite3.Connection:
    global _polaczenie
    if _polaczenie is None:
        if not BAZA_INDEKSU.exists():
            raise RuntimeError(f"Brak indeksu usługi ({BAZA_INDEKSU}).")
        _polaczenie = sqlite3.connect(f"file:{BAZA_INDEKSU}?mode=ro", uri=True,
                                      check_same_thread=False)
        _polaczenie.row_factory = sqlite3.Row
    return _polaczenie


def _wezel_json(w: sqlite3.Row, sciezka_bazowa: str) -> dict:
    return {
        "etykieta": w["etykieta"],
        "poziom": w["poziom"],
        "sciezka": f"/repozytorium/{sciezka_bazowa}/{w['sciezka']}",
        "adres": w["adres_trwaly"],
        "uwaga": w["uwaga"],
        "liczniki": {
            "pozycji": w["pozycji"],
            "z_teza": w["pozycji_z_teza"],
            "z_autoteza": w["pozycji_z_autoteza"],
            "bez_tezy": w["pozycji_bez_tezy"],
        },
    }


def drzewa() -> dict:
    """Korzenie obu drzew z licznikami — wejście do repozytorium."""
    try:
        polaczenie = db()
    except RuntimeError as blad:
        return {"blad": str(blad)}
    wynik = {"drzewa": [], "zrodlo_danych": wspolne.tryb()}
    for nazwa, opis in DRZEWA.items():
        korzenie = polaczenie.execute(
            "SELECT * FROM wezel WHERE drzewo = ? AND rodzic IS NULL "
            "ORDER BY pozycji DESC", (nazwa,)).fetchall()
        wynik["drzewa"].append({
            "drzewo": nazwa,
            "uklad": opis,
            "sciezka": f"/repozytorium/{nazwa}",
            "pozycji": sum(k["pozycji"] for k in korzenie),
            "przekroj": {
                "z_teza": sum(k["pozycji_z_teza"] for k in korzenie),
                "z_autoteza": sum(k["pozycji_z_autoteza"] for k in korzenie),
                "bez_tezy": sum(k["pozycji_bez_tezy"] for k in korzenie),
            },
            "dzieci": [_wezel_json(k, nazwa) for k in korzenie],
        })
    return wynik


def _przodkowie(drzewo: str, sciezka: str) -> dict[str, str]:
    """Poziom → etykieta dla węzła i wszystkich jego przodków."""
    wynik: dict[str, str] = {}
    biezaca: str | None = sciezka
    while biezaca:
        w = db().execute(
            "SELECT poziom, etykieta, rodzic FROM wezel WHERE drzewo = ? AND sciezka = ?",
            (drzewo, biezaca)).fetchone()
        if w is None:
            break
        wynik.setdefault(w["poziom"], w["etykieta"])
        biezaca = w["rodzic"]
    return wynik


def wezel(drzewo: str, czlony: list[str], strona: int = 1,
          stan_tezy: str | None = None) -> dict | None:
    """Dzieci węzła z licznikami albo — gdy dzieci nie ma — liście stronicowane."""
    if drzewo not in DRZEWA:
        return None
    try:
        polaczenie = db()
    except RuntimeError as blad:
        return {"blad": str(blad)}

    sciezka = "/".join(czlony)
    if not sciezka:
        return drzewa()

    wpis = polaczenie.execute(
        "SELECT * FROM wezel WHERE drzewo = ? AND sciezka = ?", (drzewo, sciezka)
    ).fetchone()
    if wpis is None:
        return None

    dzieci = polaczenie.execute(
        "SELECT * FROM wezel WHERE drzewo = ? AND rodzic = ? ORDER BY etykieta",
        (drzewo, sciezka)).fetchall()

    odpowiedz = {
        "drzewo": drzewo,
        "wezel": _wezel_json(wpis, drzewo),
        "rodzic": (f"/repozytorium/{drzewo}/{wpis['rodzic']}" if wpis["rodzic"]
                   else f"/repozytorium/{drzewo}"),
        "zrodlo_danych": wspolne.tryb(),
    }
    if dzieci:
        odpowiedz["dzieci"] = [_wezel_json(d, drzewo) for d in dzieci]
        odpowiedz["liscie"] = None
        return odpowiedz

    # Węzeł bez dzieci — liście powstają zapytaniem po indeksie (rozdz. 14).
    odpowiedz["dzieci"] = []
    if drzewo == "orzecznictwo":
        odpowiedz["liscie"] = _liscie_orzeczen(drzewo, sciezka, strona, stan_tezy)
    else:
        odpowiedz["liscie"] = _liscie_jednostek(wpis, strona)
    return odpowiedz


def _liscie_orzeczen(drzewo: str, sciezka: str, strona: int,
                     stan_tezy: str | None) -> dict:
    """Orzeczenia węzła rocznika. Porządek: data malejąco, potem sygnatura."""
    poziomy = _przodkowie(drzewo, sciezka)
    warunki = ["1=1"]
    parametry: list = []
    if poziomy.get("organ"):
        warunki.append("organ = ?")
        parametry.append(poziomy["organ"])
    if poziomy.get("sad") and poziomy["sad"] != "sąd nieustalony":
        warunki.append("sad = ?")
        parametry.append(poziomy["sad"])
    elif poziomy.get("sad") == "sąd nieustalony":
        warunki.append("(sad IS NULL OR sad = '')")
    if poziomy.get("wydzial"):
        warunki.append("wydzial = ?")
        parametry.append(poziomy["wydzial"])
    rocznik = poziomy.get("rocznik")
    if rocznik == "data niepewna":
        warunki.append("(data_pewna = 0 OR data IS NULL)")
    elif rocznik:
        warunki.append("substr(data, 1, 4) = ? AND data_pewna = 1")
        parametry.append(rocznik)
    if stan_tezy:
        warunki.append("stan_tezy = ?")
        parametry.append(stan_tezy)

    gdzie = " AND ".join(warunki)
    razem = db().execute(
        f"SELECT count(*) FROM orzeczenie WHERE {gdzie}", parametry).fetchone()[0]
    odstep = max(0, (strona - 1) * NA_STRONE)
    wiersze = db().execute(
        f"""SELECT nr, sygnatura, data, stan_tezy, organ, sad FROM orzeczenie
            WHERE {gdzie} ORDER BY data DESC, sygnatura LIMIT ? OFFSET ?""",
        [*parametry, NA_STRONE, odstep]).fetchall()
    return {
        "rodzaj": "orzeczenia",
        "razem": razem,
        "strona": strona,
        "na_stronie": NA_STRONE,
        "stron": max(1, -(-razem // NA_STRONE)),
        "filtr_stan_tezy": stan_tezy,
        "pozycje": [
            {"nr": wspolne.numer(w["nr"]), "sygnatura": w["sygnatura"],
             "data": w["data"], "stan_tezy": w["stan_tezy"], "sad": w["sad"],
             "adres": f"/orzeczenia/{w['nr']}"}
            for w in wiersze
        ],
    }


def _liscie_jednostek(wpis: sqlite3.Row, strona: int) -> dict:
    """Jednostki redakcyjne aktu z przekrojem stanu tez na każdej (rozdz. 14.3)."""
    adres = wpis["adres_trwaly"] or ""
    eli = adres[len("/akty/"):] if adres.startswith("/akty/") else None
    if not eli:
        return {"rodzaj": "jednostki", "razem": 0, "pozycje": [],
                "powod": "węzeł nie wskazuje aktu"}
    akt = db().execute("SELECT skrot, powod_braku_tekstu FROM akt WHERE eli = ?",
                       (eli,)).fetchone()
    if akt is None or not akt["skrot"]:
        return {
            "rodzaj": "jednostki", "razem": 0, "strona": 1, "pozycje": [],
            # Akt bez tekstu zostaje widoczny wraz z powodem braku (rozdz. 14.1).
            "powod": akt["powod_braku_tekstu"] if akt else "aktu nie ma w indeksie",
        }
    razem = db().execute(
        "SELECT count(*) FROM jednostka WHERE akt_skrot = ? AND historyczna = 0",
        (akt["skrot"],)).fetchone()[0]
    odstep = max(0, (strona - 1) * NA_STRONE)
    wiersze = db().execute(
        """SELECT j.id, j.oznaczenie, j.tytul, j.numer_norm, j.uchylony,
                  coalesce(p.orzeczen, 0) AS orzeczen,
                  coalesce(p.orzeczen_z_teza, 0) AS z_teza,
                  coalesce(p.orzeczen_z_autoteza, 0) AS z_autoteza,
                  coalesce(p.orzeczen_bez_tezy, 0) AS bez_tezy,
                  d.nr AS nr
           FROM jednostka j
           LEFT JOIN jednostka_przekroj p ON p.id = j.id
           LEFT JOIN danacolex d ON d.rodzaj = 'jednostka' AND d.klucz = j.id
           WHERE j.akt_skrot = ? AND j.historyczna = 0
           ORDER BY j.pozycja LIMIT ? OFFSET ?""",
        (akt["skrot"], NA_STRONE, odstep)).fetchall()
    return {
        "rodzaj": "jednostki",
        "razem": razem,
        "strona": strona,
        "na_stronie": NA_STRONE,
        "stron": max(1, -(-razem // NA_STRONE)),
        "pozycje": [
            {"nr": wspolne.numer(w["nr"]) if w["nr"] else None,
             "numer_kanon": w["oznaczenie"], "tytul": w["tytul"],
             "uchylony": bool(w["uchylony"]),
             "adres": f"/akty/{eli}/art-{w['numer_norm']}",
             "przekroj": {"orzeczen": w["orzeczen"], "z_teza": w["z_teza"],
                          "z_autoteza": w["z_autoteza"], "bez_tezy": w["bez_tezy"]}}
            for w in wiersze
        ],
    }


if __name__ == "__main__":
    import json

    if len(sys.argv) > 1:
        czesci = sys.argv[1].strip("/").split("/")
        wynik = wezel(czesci[0], czesci[1:],
                      strona=int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    else:
        wynik = drzewa()
    print(json.dumps(wynik, ensure_ascii=False, indent=1)[:4000])

#!/usr/bin/env python3
"""Poprawki po generacji autotez: nazwy aktów i indeksy górne w numerach artykułów.

Oryginały w wyniki/ zostają bez zmian; poprawione rekordy idą do wyniki-poprawione/
z polem `poprawki` (co zmieniono, stara -> nowa wartość). Tez się nie odrzuca.

1. Nazwa aktu: skróty i błędne pary data–tytuł -> brzmienie kanoniczne; usunięcie
   dopisków publikacyjnych „(Dz. U. …)”; „ustawa z 17” -> „ustawa z dnia 17”.
   Para „17 listopada 1964 – Kodeks postępowania karnego” rozstrzygana po sygnaturze
   (izba karna -> k.p.k. 1997, inaczej k.p.c.) z flagą `akt-poprawiony-z-sygnatury`.
2. Indeks górny: numer artykułu wyższy niż ostatni artykuł kodeksu (np. „art. 3989”
   w k.p.c.) -> „art. 398⁹”, gdy podstawa po odcięciu mieści się w kodeksie.
   Zmiana w jednostce redakcyjnej i w tych samych numerach w treści tezy.
"""
import glob
import json
import os
import re
import sys

KPC = "ustawa z dnia 17 listopada 1964 r. – Kodeks postępowania cywilnego"
KPK = "ustawa z dnia 6 czerwca 1997 r. – Kodeks postępowania karnego"
KK = "ustawa z dnia 6 czerwca 1997 r. – Kodeks karny"
KC = "ustawa z dnia 23 kwietnia 1964 r. – Kodeks cywilny"
KP = "ustawa z dnia 26 czerwca 1974 r. – Kodeks pracy"
KW = "ustawa z dnia 20 maja 1971 r. – Kodeks wykroczeń"
KPW = "ustawa z dnia 24 sierpnia 2001 r. – Kodeks postępowania w sprawach o wykroczenia"
KRO = "ustawa z dnia 25 lutego 1964 r. – Kodeks rodzinny i opiekuńczy"
KKS = "ustawa z dnia 10 września 1999 r. – Kodeks karny skarbowy"
KKW = "ustawa z dnia 6 czerwca 1997 r. – Kodeks karny wykonawczy"
KPA = "ustawa z dnia 14 czerwca 1960 r. – Kodeks postępowania administracyjnego"
KSH = "ustawa z dnia 15 września 2000 r. – Kodeks spółek handlowych"

TYTULY = [  # (wzorzec tytułu kodeksu, kanon)
    (r"kodeks postępowania cywilnego", KPC), (r"kodeks postępowania w sprawach o wykroczenia", KPW),
    (r"kodeks postępowania karnego", KPK), (r"kodeks karny skarbowy", KKS),
    (r"kodeks karny wykonawczy", KKW), (r"kodeks karny", KK), (r"kodeks cywilny", KC),
    (r"kodeks pracy", KP), (r"kodeks wykroczeń", KW), (r"kodeks rodzinny i opiekuńczy", KRO),
    (r"kodeks postępowania administracyjnego", KPA), (r"kodeks spółek handlowych", KSH),
]
OSTATNI_ART = {KPC: 1217, KPK: 682, KK: 363, KC: 1088, KP: 305, KW: 166, KPW: 121,
               KRO: 184, KKS: 191, KKW: 262, KPA: 269, KSH: 633}
IZBA_KARNA = re.compile(r"\b(KK|KZ|KO|KS|KSP|KZP|KSK|KDO|KA|Kp|Kz|Ko|Ka|Ks|W)\b")
SUP = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def kanon_aktu(akt, sygnatura):
    if not isinstance(akt, str) or not akt.strip():
        return akt, None
    a = re.sub(r"\s*\((?:t\.\s*j\.\s*)?Dz\.\s*U\..*?\)\s*$", "", akt.strip())
    a = re.sub(r"^ustawa z (\d)", r"ustawa z dnia \1", a)
    a = re.sub(r"\s+", " ", a)
    niska = a.lower()
    # tylko sam kodeks (ew. z datą), bez „o zmianie”, „w zw. z” itp.
    if "zmianie" in niska or " w zw" in niska:
        return a, None
    for wzor, kanon in TYTULY:
        m = re.fullmatch(r"(?:ustawa z dnia [^–-]+ r\. ?[–-] ?)?" + wzor, niska)
        if m:
            if kanon == KPK and "1964" in niska:
                if not IZBA_KARNA.search(sygnatura or ""):
                    return KPC, "akt-poprawiony-z-sygnatury"
                return KPK, "akt-poprawiony-z-sygnatury"
            if kanon == KK and "1964" in niska:
                return KK, "akt-poprawiony-z-sygnatury"
            return kanon, None
    return a, None


def indeks_gorny(numer, ostatni):
    """'3989' -> '398⁹' gdy 3989 > ostatni i 398 <= ostatni; najdłuższa podstawa."""
    if int(numer) <= ostatni:
        return None
    for dl in range(len(numer) - 1, 0, -1):
        baza, reszta = numer[:dl], numer[dl:]
        if int(baza) <= ostatni and not reszta.startswith("0"):
            return baza + reszta.translate(SUP)
    return None


def popraw(r):
    zmiany, flagi = [], list(r.get("flagi") or [])
    akt = r.get("akt_prawny")
    nowy, flaga = kanon_aktu(akt, r.get("sygnatura"))
    if nowy != akt:
        zmiany.append({"pole": "akt_prawny", "bylo": akt, "jest": nowy})
        r["akt_prawny"] = nowy
    if flaga:
        flagi.append(flaga)
    ostatni = OSTATNI_ART.get(r.get("akt_prawny"))
    jedn = r.get("jednostka_redakcyjna")
    if ostatni and isinstance(jedn, str):
        mapa = {}
        def zamien(m):
            nowy_nr = indeks_gorny(m.group(2), ostatni)
            if nowy_nr:
                mapa[m.group(2)] = nowy_nr
                return m.group(1) + nowy_nr
            return m.group(0)
        nowa = re.sub(r"(art\.\s*)(\d{3,5})(?![\d⁰¹²³⁴⁵⁶⁷⁸⁹])", zamien, jedn)
        if nowa != jedn:
            zmiany.append({"pole": "jednostka_redakcyjna", "bylo": jedn, "jest": nowa})
            r["jednostka_redakcyjna"] = nowa
            teza = r.get("teza")
            if isinstance(teza, str):
                nowa_teza = teza
                for stary, nowy_nr in mapa.items():
                    nowa_teza = re.sub(r"(art\.\s*)" + stary + r"(?!\d)", r"\g<1>" + nowy_nr, nowa_teza)
                if nowa_teza != teza:
                    zmiany.append({"pole": "teza", "bylo": "indeks górny", "jest": sorted(mapa.values())})
                    r["teza"] = nowa_teza
                    r["liczba_znakow_tezy"] = len(nowa_teza)
    if zmiany:
        r["poprawki"] = zmiany
        flagi.append("poprawione-po-generacji")
    if flagi:
        r["flagi"] = sorted(set(flagi))
    return r, bool(zmiany)


# Flagi po ocenie pilotażu (a305e239): skrót aktu w jednostce, teza szablonowa
# (identyczna treść powtarzana masowo). Same flagi — żadnej tezy się nie odrzuca.
SKROT_W_JEDNOSTCE = re.compile(r"\b(k\.?[pc]\.?[ck]\.?|k\.?k\.?(s|w)?|k\.?[pc]\.?a\.?|"
                               r"k\.?r\.?o\.?|o\.?p\.?|u\.?s\.?p\.?|pr\.?\s?bank)\b", re.I)
PROG_SZABLONU = 20  # ta sama treść tezy w tylu rekordach → flaga teza-szablonowa


def flaguj(r, licznik_tez):
    flagi = list(r.get("flagi") or [])
    jedn = r.get("jednostka_redakcyjna")
    if isinstance(jedn, str) and SKROT_W_JEDNOSTCE.search(jedn):
        flagi.append("skrot-aktu-w-jednostce")
    teza = r.get("teza")
    if isinstance(teza, str) and licznik_tez.get(teza.strip(), 0) >= PROG_SZABLONU:
        flagi.append("teza-szablonowa")
        r["teza_szablon_wystapien"] = licznik_tez[teza.strip()]
    if flagi:
        r["flagi"] = sorted(set(flagi))
    return r


def main():
    import collections
    zrodlo = sys.argv[1] if len(sys.argv) > 1 else "wyniki"
    cel = sys.argv[2] if len(sys.argv) > 2 else "wyniki-poprawione"
    os.makedirs(cel, exist_ok=True)
    pliki = [p for p in sorted(glob.glob(os.path.join(zrodlo, "tezy-*.jsonl")))
             if not p.endswith("-test.jsonl")]
    # Przebieg 1: policz identyczne treści tez w całym korpusie (wykrycie szablonów).
    licznik = collections.Counter()
    for plik in pliki:
        for w in open(plik, encoding="utf-8"):
            if w.strip():
                t = json.loads(w).get("teza")
                if isinstance(t, str) and t.strip():
                    licznik[t.strip()] += 1
    stat = {"plikow": 0, "rekordow": 0, "poprawionych": 0, "pola": {},
            "szablonow_tresci": sum(1 for v in licznik.values() if v >= PROG_SZABLONU)}
    for plik in pliki:
        stat["plikow"] += 1
        wyj = []
        for w in open(plik, encoding="utf-8"):
            if not w.strip():
                continue
            r, zm = popraw(json.loads(w))
            r = flaguj(r, licznik)
            stat["rekordow"] += 1
            if zm:
                stat["poprawionych"] += 1
                for z in r["poprawki"]:
                    stat["pola"][z["pole"]] = stat["pola"].get(z["pole"], 0) + 1
            wyj.append(json.dumps(r, ensure_ascii=False))
        sciezka = os.path.join(cel, os.path.basename(plik))
        with open(sciezka + ".part", "w", encoding="utf-8") as f:
            f.write("\n".join(wyj) + "\n")
        os.replace(sciezka + ".part", sciezka)
    print(json.dumps(stat, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

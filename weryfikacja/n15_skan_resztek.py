#!/usr/bin/env python3
"""Skan resztek luki N15 w produkcie „orzecznictwo wyzsze" — wydzielenie zbiorow roboczych.

Jeden przebieg po orzeczenia-wyzsze.jsonl (2 016 834 wiersze) wydziela cztery zbiory,
ktore luka N15 wymienia z nazwy, i liczy rozklad formatow sygnatury wedlug organu.
Nic nie jest tu rozstrzygane — rozstrzyga dopiero n15_organy_resztki.py. Wyniki ida
do katalogu roboczego poza zrodlami.

Format sygnatury czytamy z pola `kod`, ktore wczesniejszy etap juz oczyscil z numeru
wydzialu. Rozroznienie jest trojdzielne, bo tylko ono oddaje rzeczywistosc polskiego
sadownictwa administracyjnego:
- „kasacyjny" — repertoria drugiej instancji (OSK, FSK, GSK, OZ, FZ, GZ, OW, FW, GW)
  i skladow poszerzonych (OPS, FPS, GPS); istnieja wylacznie w NSA, od 2004 r.;
- „osrodek" — kod z siedziba po ukosniku (SA/Wa, SAB/Gl, SO/Rz); do 2003 r. nadawaly
  go osrodki zamiejscowe NSA, od 2004 r. wojewodzkie sady administracyjne — sam kod
  nie przesadza, przesadza rok;
- „dawny-NSA" — samo „SA", „SAB", „OPK", „OSA" bez siedziby; repertorium NSA sprzed
  reformy, wojewodzki sad administracyjny takiego nie uzywa.
"""
import collections
import json
import os
import re
import sys

WEJSCIE = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/orz-wyzsze-v2/orzeczenia-wyzsze.jsonl"
WYNIK = sys.argv[1] if len(sys.argv) > 1 else \
    "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/N15-v1/robocze"

KODY_KASACYJNE = {"OSK", "FSK", "GSK", "OZ", "FZ", "GZ", "OW", "FW", "GW",
                  "OPS", "FPS", "GPS", "OSKP", "FSKP", "GSKP"}
KODY_DAWNE_NSA = {"SA", "SAB", "OPK", "OPS", "OSA", "OSP", "SAB/", "FPK", "FPW", "GPK"}
WZORZEC_OSRODEK = re.compile(r"^(SA|SAB|SO|SAP|SAO)\s*/\s*[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,3}$")


def format_sygnatury(kod, sygnatura):
    """Zwraca „kasacyjny", „osrodek", „dawny-NSA" albo None dla kodu spoza gałęzi administracyjnej."""
    k = (kod or "").strip().upper()
    if not k:
        return None
    if WZORZEC_OSRODEK.match(k):
        return "osrodek"
    if k in KODY_KASACYJNE:
        return "kasacyjny"
    if k in KODY_DAWNE_NSA:
        return "dawny-NSA"
    return None


def rok_sygnatury(sygnatura):
    """Rok z konca sygnatury („II FSK 1234/16" -> 2016). None, gdy sygnatura go nie niesie."""
    m = re.search(r"/\s*(\d{2,4})\s*$", str(sygnatura or ""))
    if not m:
        return None
    r = int(m.group(1))
    if r > 1900:
        return r
    return 2000 + r if r <= 30 else 1900 + r


def main():
    os.makedirs(WYNIK, exist_ok=True)
    pliki = {n: open(os.path.join(WYNIK, n + ".jsonl"), "w", encoding="utf-8")
             for n in ["wsa-format-nsa", "sn-format-nsa", "kolegium", "kodowanie"]}
    licz = collections.Counter()
    rozklad = collections.Counter()
    kody_wsa = collections.Counter()
    wierszy = 0
    with open(WEJSCIE, encoding="utf-8") as f:
        for wiersz in f:
            if not wiersz.strip():
                continue
            wierszy += 1
            rek = json.loads(wiersz)
            organ = rek.get("organ_ustalony")
            wady = rek.get("wady") or []
            sad = (rek.get("sad") or "")
            fmt = format_sygnatury(rek.get("kod"), rek.get("sygnatura_norm"))
            bez_naglowka = (rek.get("sygnatura_z_naglowka_norm") is None
                            or rek.get("sposob_odczytu_sygnatury") == "nie-znaleziono")
            rozklad[f"{organ}|{fmt}|{'bez-naglowka' if bez_naglowka else 'z-naglowkiem'}"] += 1
            if organ == "WSA" and fmt in ("kasacyjny", "dawny-NSA"):
                kody_wsa[f"{rek.get('kod')}|{'bez' if bez_naglowka else 'z'}"] += 1
                pliki["wsa-format-nsa"].write(wiersz)
                licz["wsa-format-nsa"] += 1
            if organ == "SN" and fmt in ("kasacyjny", "dawny-NSA", "osrodek"):
                pliki["sn-format-nsa"].write(wiersz)
                licz["sn-format-nsa"] += 1
            if re.search(r"Kolegium\s+Kompetencyjn", sad, re.I) or \
               re.search(r"^\s*(KK|KKO)\b", str(rek.get("sygnatura_norm") or "")):
                pliki["kolegium"].write(wiersz)
                licz["kolegium"] += 1
            if "tresc-uszkodzona-kodowaniem" in wady:
                pliki["kodowanie"].write(wiersz)
                licz["kodowanie"] += 1
    for p in pliki.values():
        p.close()
    json.dump({"wierszy_wejscia": wierszy, "zbiory": dict(licz),
               "rozklad_organ_format_naglowek": dict(rozklad.most_common()),
               "kody_wsa_w_formacie_nsa": dict(kody_wsa.most_common(120))},
              open(os.path.join(WYNIK, "skan.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("gotowe", wierszy, dict(licz))


if __name__ == "__main__":
    main()

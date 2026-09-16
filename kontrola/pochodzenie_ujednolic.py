#!/usr/bin/env python3
"""Sprowadzenie `POCHODZENIE.tsv` do jednego kształtu wiersza.

Plik zastany ma dwa kształty: czterokolumnowy (akty centralne i pozostałe gałęzie)
oraz ośmiokolumnowy z prefiksem `DUW` (prawo miejscowe). Kto czyta jednym wzorcem,
widzi połowę zapisu. Wynik idzie do `POCHODZENIE-v2.tsv` obok pliku zastanego —
zapis jest addytywny, plik zastany zostaje jako droga odwrotu.

Kolumny wyniku:
  plik            nazwa pliku w składzie
  galaz           DzU, MP, DzUrzWoj, …
  sciezka_skladu  ścieżka względna wobec korzenia projektu
  zrodlo          plik, z którego powstał (pusty, gdy nieznany)
  narzedzie       czym wytworzony (kopia, pandoc, pdftotext, ocr-tesseract, …)
  czas            znacznik czasu wytworzenia albo daty pliku
  pewnosc         zapisane-przy-wytworzeniu | potwierdzone-trescia |
                  ustalone-konwencja | kandydat-najlepszy | nieznane
  uwaga           co jeszcze dało się ustalić
"""
from __future__ import annotations

import csv
import os
import re
import sys
from datetime import datetime

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
POLA = ["plik", "galaz", "sciezka_skladu", "zrodlo", "narzedzie", "czas", "pewnosc", "uwaga"]
NAZWA = re.compile(r"^([A-Za-z]+(?:-[a-z]+)?)_(\d{4})_(\d+)\.txt$")


def wzgledna(p: str) -> str:
    return p[len(KORZEN) + 1:] if p.startswith(KORZEN + "/") else p


def galaz_z_nazwy(nazwa: str) -> str:
    m = NAZWA.match(nazwa)
    if not m:
        return ""
    return m.group(1).split("-")[0]


def szukaj_w_skladzie(nazwa: str, indeks: dict[str, str]) -> str:
    return indeks.get(nazwa, "")


def buduj_indeks_skladu() -> dict[str, str]:
    indeks: dict[str, str] = {}
    for root, _, pliki in os.walk(SKLAD):
        for n in pliki:
            if n.endswith(".txt"):
                indeks.setdefault(n, wzgledna(os.path.join(root, n)))
    return indeks


def migruj(zapis: csv.DictWriter, indeks: dict[str, str]) -> dict[str, int]:
    licznik = {"4-kolumnowe": 0, "8-kolumnowe": 0, "kształt nieznany": 0}
    with open(f"{SKLAD}/POCHODZENIE.tsv", encoding="utf-8") as f:
        for linia in f:
            p = linia.rstrip("\n").split("\t")
            if len(p) == 4:
                nazwa = p[0]
                zapis.writerow({
                    "plik": nazwa, "galaz": galaz_z_nazwy(nazwa),
                    "sciezka_skladu": szukaj_w_skladzie(nazwa, indeks),
                    "zrodlo": wzgledna(p[1]), "narzedzie": p[2], "czas": p[3],
                    "pewnosc": "zapisane-przy-wytworzeniu", "uwaga": ""})
                licznik["4-kolumnowe"] += 1
            elif len(p) == 8 and p[0] == "DUW":
                cel = wzgledna(p[1])
                zrodlo = wzgledna(p[2]) or wzgledna(p[3])
                zapis.writerow({
                    "plik": os.path.basename(cel), "galaz": "DzUrzWoj",
                    "sciezka_skladu": cel, "zrodlo": zrodlo, "narzedzie": p[6], "czas": "",
                    "pewnosc": "zapisane-przy-wytworzeniu",
                    "uwaga": f"wojewodztwo={p[4]}; rok={p[5]}; bajtow={p[7]}; pdf={wzgledna(p[3])}"})
                licznik["8-kolumnowe"] += 1
            elif p and p[0]:
                licznik["kształt nieznany"] += 1
    return licznik


def dopisz_odtworzone(zapis: csv.DictWriter, sciezka: str, indeks: dict[str, str]) -> dict[str, int]:
    licznik: dict[str, int] = {}
    with open(sciezka, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            uwagi = [r["uwaga"]] if r["uwaga"] else []
            if r["rozmiar_skladu"]:
                uwagi.append(f"bajtow_skladu={r['rozmiar_skladu']}")
            zapis.writerow({
                "plik": r["plik"], "galaz": r["galaz"],
                "sciezka_skladu": szukaj_w_skladzie(r["plik"], indeks),
                "zrodlo": r["zrodlo"], "narzedzie": r["narzedzie"],
                "czas": r["czas_pliku"], "pewnosc": r["pewnosc"],
                "uwaga": "; ".join(uwagi)})
            licznik[r["pewnosc"]] = licznik.get(r["pewnosc"], 0) + 1
    return licznik


# gałęzie, dla których wolno dopisać nazwaną lukę; DzUrzWoj zostaje przy biegu
# prawa miejscowego, żeby dwa biegi nie pisały o tym samym pliku
LUKI_WOLNO = ("DzUrzUE", "DzUrzMin", "DzUrzCentr", "SamorzadZaw")


def dopisz_nazwane_luki(zapis: csv.DictWriter, indeks: dict[str, str],
                        opisane: set[str]) -> dict[str, int]:
    """Plik składu bez wiersza pochodzenia dostaje wiersz mówiący, czego nie wiadomo."""
    licznik: dict[str, int] = {}
    for nazwa, rel in indeks.items():
        if nazwa in opisane:
            continue
        galaz = rel.split("/")[2] if rel.startswith("zrodla/00-tekst-jednolity/") else ""
        if galaz not in LUKI_WOLNO:
            continue
        czas = datetime.fromtimestamp(
            os.path.getmtime(os.path.join(KORZEN, rel))).isoformat(timespec="seconds")
        zapis.writerow({
            "plik": nazwa, "galaz": galaz, "sciezka_skladu": rel, "zrodlo": "",
            "narzedzie": "", "czas": czas, "pewnosc": "nieznane",
            "uwaga": "zapisu pochodzenia nie było; ustalona gałąź i data pliku"})
        licznik[galaz] = licznik.get(galaz, 0) + 1
    return licznik


def main() -> int:
    odtworzone = sys.argv[1] if len(sys.argv) > 1 else ""
    indeks = buduj_indeks_skladu()
    cel = f"{SKLAD}/POCHODZENIE-v2.tsv"
    with open(cel, "w", newline="", encoding="utf-8") as f:
        zapis = csv.DictWriter(f, POLA, delimiter="\t")
        zapis.writeheader()
        a = migruj(zapis, indeks)
        b = dopisz_odtworzone(zapis, odtworzone, indeks) if odtworzone else {}
        opisane = set()
        with open(f"{SKLAD}/POCHODZENIE.tsv", encoding="utf-8") as f:
            for linia in f:
                p = linia.rstrip("\n").split("\t")
                if len(p) == 4:
                    opisane.add(p[0])
                elif len(p) == 8:
                    opisane.add(os.path.basename(p[1]))
        if odtworzone:
            with open(odtworzone, encoding="utf-8") as f:
                opisane.update(r["plik"] for r in csv.DictReader(f, delimiter="\t"))
        c = dopisz_nazwane_luki(zapis, indeks, opisane)
    print(f"plikow w skladzie: {len(indeks)}")
    for k, v in a.items():
        print(f"  przeniesione {k}: {v}")
    for k, v in sorted(b.items(), key=lambda x: -x[1]):
        print(f"  odtworzone {k}: {v}")
    for k, v in sorted(c.items(), key=lambda x: -x[1]):
        print(f"  nazwana luka {k}: {v}")
    print(f"zapisano {wzgledna(cel)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

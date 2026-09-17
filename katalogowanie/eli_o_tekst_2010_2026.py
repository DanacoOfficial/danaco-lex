#!/usr/bin/env python3
"""Tekst z PDF-ow postaci O Dz.U. z lat 2010-2026 oraz pokrycie obowiazujacych aktow bez tekstu.

Roczniki 2002-2009 przetworzono wczesniej z poprawka kodowania Mac CE; od 2010 r. warstwa
tekstowa jest poprawna. Tryb `pdftotext -raw`, bo w pomiarze na 20 plikach dawal najmniej
przestawien numeracji artykulow przy skladzie dwulamowym (7 wobec 23 w trybie domyslnym).
Kopie bajt w bajt przetwarzane raz. Na koniec sprawdzenie, ilu z obowiazujacych ustaw,
rozporzadzen i dekretow Dz.U. od 2002 r. bez tekstu w wykazie ma teraz tekst (>= 500 znakow).
"""
import csv
import glob
import hashlib
import json
import os
import re
import subprocess
from concurrent.futures import ProcessPoolExecutor

PDF = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eli-O/DU"
TEKST = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eli-O-tekst/DU"
WYKAZ_AKTOW = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl"
WYNIK = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eli-O-tekst"


def przetworz(sciezka):
    rok = os.path.basename(os.path.dirname(sciezka))
    cel_dir = os.path.join(TEKST, rok)
    os.makedirs(cel_dir, exist_ok=True)
    cel = os.path.join(cel_dir, os.path.basename(sciezka)[:-4] + ".txt")
    p = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", sciezka, "-"], capture_output=True, timeout=600)
    tekst = p.stdout.decode("utf-8", "replace")
    with open(cel + ".part", "w", encoding="utf-8") as f:
        f.write(tekst)
    os.replace(cel + ".part", cel)
    strony = tekst.split("\f")
    return {"plik": sciezka, "rok": rok, "znakow": len(tekst), "stron": len(strony),
            "stron_bez_tekstu": sum(1 for s in strony if len(s.strip()) < 100), "rc": p.returncode}


def main():
    pliki = sorted(f for f in glob.glob(os.path.join(PDF, "*", "*.pdf")) if int(os.path.basename(os.path.dirname(f))) >= 2010)
    unikalne, kopie = {}, {}
    for f in pliki:
        h = hashlib.sha256(open(f, "rb").read()).hexdigest()
        if h in unikalne:
            kopie[f] = unikalne[h]
        else:
            unikalne[h] = f
    wyniki = []
    with ProcessPoolExecutor(max_workers=6) as pula:
        for w in pula.map(przetworz, list(unikalne.values()), chunksize=4):
            wyniki.append(w)
    for kopia, oryginal in kopie.items():
        rok = os.path.basename(os.path.dirname(kopia))
        cel = os.path.join(TEKST, rok, os.path.basename(kopia)[:-4] + ".txt")
        zrodlo = os.path.join(TEKST, os.path.basename(os.path.dirname(oryginal)), os.path.basename(oryginal)[:-4] + ".txt")
        if not os.path.exists(cel):
            os.link(zrodlo, cel)
    with open(os.path.join(WYNIK, "wykaz-2010-2026.tsv"), "w", encoding="utf-8", newline="") as f:
        z = csv.writer(f, delimiter="\t")
        z.writerow(["plik", "rok", "znakow", "stron", "stron_bez_tekstu", "rc", "kopia_z"])
        for w in wyniki:
            z.writerow([w["plik"], w["rok"], w["znakow"], w["stron"], w["stron_bez_tekstu"], w["rc"], ""])
        for k, o in kopie.items():
            z.writerow([k, os.path.basename(os.path.dirname(k)), "", "", "", "", o])

    # Pokrycie: plik tekstu nazwany D{rok}{pozycja:04d}... — dopasowanie po roku i pozycji.
    teksty = {}
    for t in glob.glob(os.path.join(TEKST, "*", "*.txt")):
        m = re.match(r"D(\d{4})(\d{4})", os.path.basename(t))
        if m:
            klucz = (int(m.group(1)), int(m.group(2)))
            teksty[klucz] = max(teksty.get(klucz, 0), os.path.getsize(t))
    pokrycie = {"aktow": 0, "z_tekstem": 0, "bez_pliku": [], "tekst_ponizej_500": []}
    for w in open(WYKAZ_AKTOW, encoding="utf-8"):
        r = json.loads(w)
        if r["publikator"] != "DU" or not r.get("w_mocy") or r.get("najlepszy_tekst"):
            continue
        if r.get("typ") not in ("Ustawa", "Rozporządzenie", "Dekret") or (r.get("rok") or 0) < 2002:
            continue
        pokrycie["aktow"] += 1
        rozmiar = teksty.get((r["rok"], r["pozycja"]))
        if rozmiar is None:
            pokrycie["bez_pliku"].append(r["eli"])
        elif rozmiar < 500:
            pokrycie["tekst_ponizej_500"].append(r["eli"])
        else:
            pokrycie["z_tekstem"] += 1
    json.dump(pokrycie, open(os.path.join(WYNIK, "POKRYCIE-obowiazujace-bez-tekstu.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"pdf_2010_2026": len(pliki), "unikalnych": len(unikalne), "kopii": len(kopie),
                      "bledy_pdftotext": sum(1 for w in wyniki if w["rc"] != 0),
                      "aktow_obowiazujacych_bez_tekstu_od_2002": pokrycie["aktow"], "maja_teraz_tekst": pokrycie["z_tekstem"],
                      "bez_pliku": len(pokrycie["bez_pliku"]), "tekst_ponizej_500": len(pokrycie["tekst_ponizej_500"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()

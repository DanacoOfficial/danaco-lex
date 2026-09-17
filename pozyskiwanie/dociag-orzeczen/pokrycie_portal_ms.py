#!/usr/bin/env python3
"""Tresc SA i SO z materialu Portalu Orzeczen lezacego juz na dysku.

Wiersze bazy nie niosa identyfikatora portalowego, ale indeks miesieczny
Portalu (portal-ms-indeks) trzyma pare sygnatura + data razem z tym
identyfikatorem. Gdy identyfikator jest znany, tresci szukamy najpierw w
pobranym juz zbiorze portal-ms-tresc — 16 GB na dysku jest tansze niz
jakiekolwiek zapytanie do wydawcy, a bieg kolegi pracuje na tym samym
punkcie i nie ma powodu go dublowac.

Zapis atomowy, gotowy plik pomijany, bieg wznawialny. Pozycje bez tresci na
dysku ida do wykazu do pobrania z Portalu.
"""
import glob
import gzip
import json
import os
import re
import sys

BAZA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo"
ROBOCZE = os.path.join(BAZA, "dociag-bez-tresci")
GRUPY = os.environ.get("GRUPY", "wyciag-starej-bazy-SA,"
                                "wyciag-starej-bazy-SO").split(",")
# Prefiks rekordu jest staly: {"id": "<identyfikator>", ...
PRZEDROSTEK = '{"id": "'


def klucz(sygnatura, data):
    return (" ".join((sygnatura or "").split()).upper(), str(data)[:10])


def zapisz(sciezka, tekst):
    os.makedirs(os.path.dirname(sciezka), exist_ok=True)
    tmp = sciezka + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(tekst)
    os.replace(tmp, sciezka)


def na_tekst(xml):
    """Tresc Portalu to XML xPart — zdejmujemy znaczniki, zostaje dokument."""
    tekst = re.sub(r"<\?xml.*?\?>", " ", xml or "", flags=re.DOTALL)
    tekst = re.sub(r"<xName[^>]*>|</xName>", "", tekst)
    tekst = re.sub(r"</(xText|xLexLink|xBlock|xRows|xRow|p|div)>", "\n", tekst)
    tekst = re.sub(r"<[^>]+>", " ", tekst)
    tekst = (tekst.replace("&lt;", "<").replace("&gt;", ">")
             .replace("&quot;", '"').replace("&apos;", "'")
             .replace("&nbsp;", " ").replace("&amp;", "&"))
    tekst = re.sub(r"[ \t\xa0]+", " ", tekst)
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", tekst).strip()


def mapa_indeksu():
    m = {}
    for p in sorted(glob.glob(os.path.join(BAZA, "portal-ms-indeks", "*.jsonl"))):
        with open(p, encoding="utf-8") as f:
            for linia in f:
                if not linia.strip():
                    continue
                try:
                    d = json.loads(linia)
                except ValueError:
                    continue
                if d.get("id") and d.get("signature") and d.get("date"):
                    m.setdefault(klucz(d["signature"], d["date"]), d["id"])
    return m


def wykaz(nazwa):
    sciezka = os.path.join(ROBOCZE, nazwa)
    if not os.path.exists(sciezka):
        return []
    with open(sciezka, encoding="utf-8") as f:
        return [w.rstrip("\n").split("\t") for w in f if w.strip()]


def main():
    print("buduje mapowanie z indeksu Portalu", flush=True)
    mapa = mapa_indeksu()
    print(f"mapowanie: {len(mapa)} pozycji", flush=True)

    # Identyfikator portalowy -> gdzie zapisac tresc.
    szukane, bez_mapowania = {}, {}
    for grupa in GRUPY:
        cel = os.path.join(ROBOCZE, "tresc", grupa)
        os.makedirs(cel, exist_ok=True)
        bez_mapowania[grupa] = []
        for p in wykaz(f"do-sieci-{grupa}.tsv"):
            if len(p) < 5:
                continue
            nr, sygnatura, data = p[0], p[1], p[3]
            if os.path.exists(os.path.join(cel, f"{nr}.txt")):
                continue
            oid = mapa.get(klucz(sygnatura, data))
            if oid is None:
                bez_mapowania[grupa].append(p)
                continue
            szukane.setdefault(oid, []).append((grupa, nr, sygnatura, data))
    print(f"do znalezienia na dysku: {len(szukane)} dokumentow Portalu", flush=True)

    raport = []
    pliki = sorted(glob.glob(os.path.join(BAZA, "portal-ms-tresc", "*.jsonl")))
    for i, sciezka in enumerate(pliki, 1):
        if not szukane:
            break
        with open(sciezka, encoding="utf-8") as f:
            for linia in f:
                if not linia.startswith(PRZEDROSTEK):
                    continue
                koniec = linia.find('"', len(PRZEDROSTEK))
                oid = linia[len(PRZEDROSTEK):koniec]
                if oid not in szukane:
                    continue
                try:
                    d = json.loads(linia)
                except ValueError:
                    continue
                tekst = na_tekst(d.get("tresc"))
                if len(tekst) < 200:
                    continue
                for grupa, nr, sygnatura, data in szukane.pop(oid):
                    zapisz(os.path.join(ROBOCZE, "tresc", grupa, f"{nr}.txt"), tekst)
                    raport.append({"nr": nr, "sygnatura": sygnatura, "data": data,
                                   "grupa": grupa, "id_portalu": oid,
                                   "znakow": len(tekst), "jezyk": "pol",
                                   "zrodlo": "portal-ms-tresc"})
        if i % 50 == 0:
            print(f"przejrzane {i}/{len(pliki)} miesiecy, "
                  f"znalezione {len(raport)}, zostalo {len(szukane)}", flush=True)

    # Drugi zbior na dysku: paczki juz dociagniete przez bieg Portalu.
    for sciezka in glob.glob(os.path.join(BAZA, "portal-ms-dociag", "*.json.gz")):
        if not szukane:
            break
        try:
            with gzip.open(sciezka, "rb") as f:
                d = json.loads(f.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001 — paczka moze byc w trakcie zapisu
            print(f"pomijam {os.path.basename(sciezka)}: {str(e)[:80]}", flush=True)
            continue
        oid = d.get("id_portalu")
        if oid not in szukane:
            continue
        tekst = na_tekst(d.get("tresc"))
        if len(tekst) < 200:
            continue
        for grupa, nr, sygnatura, data in szukane.pop(oid):
            zapisz(os.path.join(ROBOCZE, "tresc", grupa, f"{nr}.txt"), tekst)
            raport.append({"nr": nr, "sygnatura": sygnatura, "data": data,
                           "grupa": grupa, "id_portalu": oid,
                           "znakow": len(tekst), "jezyk": "pol",
                           "zrodlo": "portal-ms-dociag"})

    with open(os.path.join(ROBOCZE, "pokrycie-portal-ms.jsonl"), "w",
              encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in raport)
    # Co zostalo z mapowaniem — do pobrania z Portalu; reszta bez mapowania.
    for grupa in GRUPY:
        do_portalu = [(nr, sygnatura, data, oid)
                      for oid, poz in szukane.items()
                      for g, nr, sygnatura, data in poz if g == grupa]
        with open(os.path.join(ROBOCZE, f"do-portalu-{grupa}.tsv"), "w",
                  encoding="utf-8") as f:
            f.writelines("\t".join(x) + "\n" for x in sorted(do_portalu))
        with open(os.path.join(ROBOCZE, f"_bez-mapowania-{grupa}.tsv"), "w",
                  encoding="utf-8") as f:
            f.writelines("\t".join(p) + "\n" for p in bez_mapowania[grupa])
        print(f"{grupa}: do Portalu {len(do_portalu)}, "
              f"bez mapowania {len(bez_mapowania[grupa])}", flush=True)
    print(f"KONIEC z dysku {len(raport)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

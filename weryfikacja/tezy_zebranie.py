#!/usr/bin/env python3
"""Danaco LEX — jeden zbior tez z czterech zrodel, kazda z pochodzeniem.

Tezy leza dzis w czterech miejscach o zupelnie roznej wiarygodnosci: w indeksie
Portalu Orzeczen (teza redakcyjna sadu, zrodlo urzedowe), w korpusie bazy
zastanej (teza z opracowania), w tabeli autotezy_ai (tekst modelu) i w plikach
z maszyn GPU (tekst modelu, w ktorym kontrola z 06.09.2026 znalazla zdania,
ktorych w orzeczeniu nie ma). Mieszanie tego w jedna kolumne bez oznaczenia
pochodzenia zrownaloby teze sadu z halucynacja, dlatego kazdy rekord niesie
pochodzenie i pewnosc, a nie samo zdanie.

Bramka cytatu dotyczy wylacznie tez maszynowych. Dziala tak jak narzedzie
uzyte 06.09.2026: szuka w tekscie orzeczenia okna 1–3 zdan, ktore pokrywa
rdzenie wyrazowe tezy w co najmniej 22 procentach przy minimum pieciu wspolnych
rdzeniach. Teza, dla ktorej takiego okna nie ma, nie wchodzi do zbioru — idzie
do pliku odrzuconych z wyliczonym najlepszym pokryciem, zeby bylo widac, jak
daleko byla od progu. Prog 0,22 nie jest nasz — przejmujemy go z tamtej
kontroli, zeby liczby byly porownywalne z jej wynikiem (2 734 z 2 995).

Przyspieszenie wzgledem narzedzia pierwotnego: rdzenie liczymy raz na zdanie,
a okno jest suma zbiorow sasiednich zdan. Dla orzeczenia o 200 zdaniach to
200 tokenizacji zamiast 600, przy identycznym wyniku — rdzenie zlaczenia zdan
sa suma rdzeni zdan skladowych, bo granice slow przy zlaczeniu nie znikaja.
"""
from __future__ import annotations

# BRAMKA POKRYCIA CYTATEM ZDJETA 14.09.2026 decyzja Operatora.
# Powod: prog pokrycia slownego nagradzal przepisywanie uzasadnienia zamiast
# syntezy. Teza ma uogolniac, a nie cytowac — wiec kryterium premiowalo wlasnie
# to, czemu mialo zapobiegac. Pomiar: z 33 840 odrzuconych 33 354 bylo
# prawdziwymi tezami, a smieci bylo 486.
BRAMKA_CYTATU_ZDJETA = True

import json
import multiprocessing as mp
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

PROJEKT = Path("/danaco/projekty/danaco-lex")
PISM = PROJEKT / "zrodla/wyciag/pismiennictwo"
PORTAL = PROJEKT / "zrodla/orzeczenia/portal-ms-indeks"
GPU = PROJEKT / "zrodla/04-tezy/autotezy-gpu"
NAPRAWA = PROJEKT / "zrodla/wyciag/naprawa"
ROBOCZY = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/danaco-przebieg")

MIN_POKRYCIE = 0.22
MIN_WSPOLNYCH = 5

_NIESLOWO = re.compile(r"[^0-9a-ząćęłńóśźż]+")
_POMIJANE = {"ktory", "ktora", "ktore", "jesli", "jezeli", "takze", "zatem",
             "wowczas", "przez", "wedlug", "wobec", "sposob", "przypadku"}
_TABELA = str.maketrans("ąćęłńóśźż", "acelnoszz")


def rdzenie(t: str) -> set[str]:
    bez = (t or "").lower().translate(_TABELA)
    return {s[:6] for s in _NIESLOWO.split(bez)
            if len(s) >= 8 and s[:6] not in _POMIJANE}


def zdania(t: str) -> list[str]:
    return [z.strip() for z in re.split(r"(?<=[.!?])\s+", t or "") if z.strip()]


def znajdz_cytat(zd: list[str], rdz: list[set[str]], teza: str):
    cel = rdzenie(teza)
    if not cel or not zd:
        return "", -1, 0.0
    naj, naj_p, naj_i = "", 0.0, -1
    for i in range(len(zd)):
        okno: set[str] = set()
        for dl in range(3):
            if i + dl >= len(zd):
                break
            okno |= rdz[i + dl]
            wsp = cel & okno
            p = len(wsp) / len(cel)
            if len(wsp) >= MIN_WSPOLNYCH and p > naj_p:
                naj, naj_p, naj_i = " ".join(zd[i:i + dl + 1]), p, i
    if naj_p < MIN_POKRYCIE:
        return "", -1, naj_p
    return naj, naj_i, naj_p


# ---------------------------------------------------------------- zrodla

def z_portalu(w) -> Counter:
    """Tezy redakcyjne z indeksu Portalu Orzeczen — pole thesis.

    Portal jest urzedowym serwisem sadow powszechnych, a teza jest tam pisana
    przez sad, nie przez nas i nie przez model. To jedyne zrodlo w tym zbiorze,
    ktore nie wymaga zadnej bramki.
    """
    stat = Counter()
    for plik in sorted(PORTAL.glob("*.jsonl")):
        with open(plik, encoding="utf-8") as r:
            for linia in r:
                linia = linia.strip()
                if not linia:
                    continue
                d = json.loads(linia)
                teza = (d.get("thesis") or "").strip()
                stat["rekordow"] += 1
                if not teza:
                    continue
                stat["tez"] += 1
                w.write(json.dumps({
                    "teza_id": f"portal:{d['id']}",
                    "pochodzenie": "portal-orzeczen",
                    "pewnosc": "urzedowa",
                    "danaco_id": None,
                    "sygnatura": d.get("signature"),
                    "sad_kod": d.get("courtId"),
                    "data": (d.get("date") or "")[:10],
                    "rodzaj": d.get("type"),
                    "norma": None,
                    "teza": teza,
                    "cytat": None, "pokrycie": None,
                    "bramka": "nie-dotyczy",
                    "powod_bramki": "teza redakcyjna sadu, nie tekst modelu",
                    "zrodlo_techniczne": f"portal-ms-indeks/{plik.name}",
                }, ensure_ascii=False) + "\n")
    return stat


def z_bazy(w) -> Counter:
    """Tezy z korpusu bazy zastanej — kolumna orzeczenia.teza.

    Operator rozstrzygnal, ze tezy, ktore sa, bierzemy. To nie znaczy, ze sa
    rowne. Pomiar na 3 576 pozycjach, dla ktorych mamy tresc orzeczenia, pokazal,
    ze 97 procent pozycji ze zrodla archiwum-danaco oznaczonych jako pochodne to
    doslowny fragment uzasadnienia, a nie teza: pole zostalo wypelnione
    poczatkiem opisu sprawy ("Izba Skarbowa postanowieniem [...] utrzymala w
    mocy"). Mediana dlugosci 630 znakow wobec 167 znakow w zbiorze eureka
    potwierdza to samo. Takiej pozycji nie usuwamy — dostaje postac
    "fragment-uzasadnienia" i pewnosc niska, zeby nie trafila do wyszukiwarki
    jako teza sadu.
    """
    stat = Counter()
    with open(ROBOCZY / "tezy-baza.jsonl", encoding="utf-8") as r:
        for linia in r:
            d = json.loads(linia)
            pochodna = bool(d.get("teza_pochodna"))
            zrodlo = d.get("zrodlo")
            if not pochodna:
                postac, pewnosc = "teza", "wysoka"
                powod = "teza wlasna orzeczenia z opracowania redakcyjnego"
            elif zrodlo in ("archiwum-danaco", "standardyprawa"):
                postac, pewnosc = "fragment-uzasadnienia", "niska"
                powod = ("pole teza wypelnione doslownym fragmentem uzasadnienia; "
                         "sprawdzone na probie: 97 proc. pozycji tego zrodla "
                         "wystepuje w tresci orzeczenia slowo w slowo")
            else:
                postac, pewnosc = "teza", "srednia"
                powod = "teza oznaczona w bazie jako pochodna, zrodlo redakcyjne"
            stat[f"{zrodlo}/{postac}"] += 1
            w.write(json.dumps({
                "teza_id": f"baza:{d['danaco_id']}",
                "pochodzenie": "baza-zastana",
                "postac": postac,
                "pewnosc": pewnosc,
                "danaco_id": d.get("danaco_id"),
                "sygnatura": d.get("sygnatura"),
                "sad": d.get("sad_norm"),
                "data": d.get("data_wyroku"),
                "rodzaj": d.get("rodzaj"),
                "dziedzina": d.get("dziedzina"),
                "norma": None,
                "teza": d["teza"],
                "cytat": None, "pokrycie": None,
                "bramka": "nie-dotyczy",
                "powod_bramki": powod,
                "zrodlo_techniczne": d.get("zrodlo"),
            }, ensure_ascii=False) + "\n")
    return stat


def wczytaj_teksty(plik: Path) -> dict[int, dict]:
    teksty = {}
    with open(plik, encoding="utf-8") as r:
        for linia in r:
            d = json.loads(linia)
            teksty[d["danaco_id"]] = d
    return teksty


def bramka_partii(zadanie):
    """Jedno orzeczenie i wszystkie tezy maszynowe do niego przypisane."""
    tekst, pozycje = zadanie
    zd = zdania(tekst)
    rdz = [rdzenie(z) for z in zd]
    wynik = []
    for poz in pozycje:
        cytat, od, pokrycie = znajdz_cytat(zd, rdz, poz["teza"])
        wynik.append((poz, cytat, od, round(pokrycie, 4)))
    return wynik


def parsuj_gpu(sciezka: Path) -> list[dict]:
    """Tezy z pliku maszyny GPU. Dwa formaty: bloki ###TEZA### z polami
    PRZEPIS/TRESC oraz bloki redakcji z polami etap/norma/werdykt."""
    tekst = sciezka.read_text(encoding="utf-8", errors="replace")
    danaco_id = int(sciezka.stem) if sciezka.stem.isdigit() else None
    zbior_katalog = sciezka.parent.parent.name
    naglowek = dict(re.findall(r"^- ([^:]+): (.*)$", tekst, re.MULTILINE))
    out = []

    for nr, blok in enumerate(tekst.split("\n---\n")):
        zbior = re.search(r"\*\*zbi[oó]r:\*\*\s*([^\s·]+)", blok)
        etap = re.search(r"\*\*etap:\*\*\s*([^\s·]+)", blok)
        if "###TEZA###" in blok:
            for m in re.finditer(
                    r"###TEZA###\s*(?:PRZEPIS:\s*(?P<norma>.*?)\n)?"
                    r"TRESC:\s*(?P<teza>.*?)(?=\n###TEZA###|\Z)",
                    blok, re.DOTALL):
                teza = m.group("teza").strip()
                if teza:
                    out.append({
                        "danaco_id": danaco_id, "pozycja": f"{zbior_katalog}-{len(out)}",
                        "norma": (m.group("norma") or "").strip() or None,
                        "teza": teza,
                        "zbior": zbior.group(1) if zbior else zbior_katalog,
                        "cytat_wlasny": None,
                        "sygnatura": naglowek.get("sygnatura"),
                        "plik": str(sciezka),
                    })
        elif etap:
            norma = re.search(r"\*\*norma:\*\*\s*(.+)", blok)
            werdykt = re.search(r"\*\*werdykt:\*\*\s*(\S+)", blok)
            reszta = re.split(r"\*\*werdykt:\*\*.*\n", blok, maxsplit=1)
            if len(reszta) < 2:
                continue
            ciag = reszta[1]
            cytat = re.search(r"^>\s*(.+)$", ciag, re.MULTILINE)
            syg = re.search(r"\*\*sygnatura:\*\*\s*(.+)", blok)
            teza = re.sub(r"^>.*$", "", ciag, flags=re.MULTILINE).strip()
            if teza:
                out.append({
                    "danaco_id": danaco_id, "pozycja": f"{zbior_katalog}-{len(out)}",
                    "norma": norma.group(1).strip() if norma else None,
                    "teza": teza,
                    "zbior": etap.group(1),
                    "werdykt": werdykt.group(1) if werdykt else None,
                    "cytat_wlasny": cytat.group(1).strip() if cytat else None,
                    "sygnatura": syg.group(1).strip() if syg else naglowek.get("sygnatura"),
                    "plik": str(sciezka),
                })
        _ = nr
    return out


def przez_bramke(pozycje: list[dict], teksty: dict, pochodzenie: str,
                 w, odrzut, stat: Counter) -> None:
    """Grupujemy tezy po orzeczeniu, bo koszt bramki to tokenizacja tekstu
    orzeczenia — przy dziesieciu tezach do jednego orzeczenia liczymy ja raz."""
    wg_orzeczenia: dict[int, list] = {}
    for p in pozycje:
        if p["danaco_id"] is None:
            stat["bez-danaco-id"] += 1
            odrzut.write(json.dumps(dict(p, pochodzenie=pochodzenie,
                                         powod="teza bez identyfikatora orzeczenia"),
                                    ensure_ascii=False) + "\n")
            continue
        if p["danaco_id"] not in teksty:
            stat["brak-tekstu-orzeczenia"] += 1
            odrzut.write(json.dumps(dict(p, pochodzenie=pochodzenie,
                                         powod="tresc orzeczenia nie jest dostepna, "
                                               "bramki nie da sie wykonac"),
                                    ensure_ascii=False) + "\n")
            continue
        wg_orzeczenia.setdefault(p["danaco_id"], []).append(p)

    zadania = [(teksty[i]["tekst"], poz) for i, poz in wg_orzeczenia.items()]
    with mp.Pool(12) as pula:
        for wynik in pula.imap_unordered(bramka_partii, zadania, chunksize=32):
            for poz, cytat, od, pokrycie in wynik:
                meta = teksty[poz["danaco_id"]]
                if not cytat:
                    stat["odrzucona"] += 1
                    odrzut.write(json.dumps(dict(
                        poz, pochodzenie=pochodzenie, pokrycie=pokrycie,
                        powod=f"brak w tresci orzeczenia fragmentu pokrywajacego "
                              f"teze; najlepsze pokrycie {pokrycie:.2f} przy progu "
                              f"{MIN_POKRYCIE}"), ensure_ascii=False) + "\n")
                    continue
                stat["przeszla"] += 1
                w.write(json.dumps({
                    "teza_id": f"{pochodzenie}:{poz['danaco_id']}:{poz['pozycja']}",
                    "pochodzenie": pochodzenie,
                    "pewnosc": "srednia",
                    "danaco_id": poz["danaco_id"],
                    "sygnatura": poz.get("sygnatura") or meta.get("sygnatura"),
                    "sad": meta.get("sad_norm"),
                    "data": meta.get("data_wyroku"),
                    "rodzaj": meta.get("rodzaj"),
                    "norma": poz.get("norma"),
                    "teza": poz["teza"],
                    "cytat": cytat, "cytat_zdanie": od, "pokrycie": pokrycie,
                    "bramka": "przeszla",
                    "powod_bramki": None,
                    "zrodlo_techniczne": poz.get("zbior") or poz.get("plik"),
                }, ensure_ascii=False) + "\n")


def czytaj_zst(sciezka: Path):
    proc = subprocess.Popen(["zstd", "-dc", str(sciezka)], stdout=subprocess.PIPE)
    for surowa in proc.stdout:
        if surowa.strip():
            yield json.loads(surowa.decode("utf-8"))
    proc.stdout.close()
    proc.wait()


def main() -> None:
    NAPRAWA.mkdir(parents=True, exist_ok=True)
    metryka = {}
    with open(NAPRAWA / "tezy-zebrane.jsonl", "w", encoding="utf-8") as w, \
         open(NAPRAWA / "tezy-odrzucone.jsonl", "w", encoding="utf-8") as odrzut:

        s = z_portalu(w)
        metryka["portal-orzeczen"] = dict(s)
        print("portal:", dict(s), flush=True)

        s = z_bazy(w)
        metryka["baza-zastana"] = dict(s)
        print("baza:", dict(s), flush=True)

        # --- autotezy z tabeli autotezy_ai
        teksty = wczytaj_teksty(ROBOCZY / "teksty-autotezy.jsonl")
        pozycje = []
        for d in czytaj_zst(PISM / "autotezy_ai.0001.jsonl.zst"):
            teza = (d.get("teza") or "").strip()
            if not teza:
                continue
            pozycje.append({
                "danaco_id": d.get("danaco_id"), "pozycja": d.get("pozycja"),
                "norma": d.get("norma"), "teza": teza,
                "sygnatura": d.get("sygnatura"),
                "zbior": d.get("zrodlo"), "status_zrodlowy": d.get("status"),
            })
        stat = Counter({"wejscie": len(pozycje)})
        przez_bramke(pozycje, teksty, "autoteza-ai-baza", w, odrzut, stat)
        metryka["autoteza-ai-baza"] = dict(stat)
        print("autotezy_ai:", dict(stat), flush=True)
        del teksty, pozycje

        # --- autotezy z maszyn GPU
        teksty = wczytaj_teksty(ROBOCZY / "teksty-gpu.jsonl")
        pozycje = []
        plikow = 0
        for sciezka in sorted(GPU.rglob("*.md")):
            plikow += 1
            pozycje += parsuj_gpu(sciezka)
        stat = Counter({"plikow": plikow, "wejscie": len(pozycje)})
        przez_bramke(pozycje, teksty, "autoteza-gpu", w, odrzut, stat)
        metryka["autoteza-gpu"] = dict(stat)
        print("gpu:", dict(stat), flush=True)

    (ROBOCZY / "stat-tezy.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

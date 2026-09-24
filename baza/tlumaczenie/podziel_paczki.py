#!/usr/bin/env python3
"""Dzieli wybrane dokumenty z paczek na nowe paczki o równej liczbie znaków — po jednej na pod.

Paczki z `przygotuj_paczki.py` mają po 1000 dokumentów, a dokumenty różnią się długością kilkaset
razy: paczka piśmiennictwa ma cztery razy więcej znaków niż paczka orzeczeń ETPCz. Gdy trzeba
najpierw przetłumaczyć jedną część zbioru (np. orzeczenia i akty przed piśmiennictwem), ten
program bierze jej dokumenty ze wskazanych paczek i rozkłada je na N paczek o możliwie równej
liczbie znaków (najdłuższy dokument do najmniej obciążonej paczki), numerowanych od `--od`.
Paczek źródłowych nie zmienia; spis nowych: `SPIS-<od>-<do>.tsv`.

    python-lex baza/tlumaczenie/podziel_paczki.py --z 1-15 --na 15 --od 21 --bez-pismiennictwa
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody
import przygotuj_paczki as pp

# Tezy w piśmiennictwie to materiał orzeczniczy, nie literatura — idą z orzeczeniami.
PISMIENNICTWO_Z_ORZECZENIAMI = ("pismiennictwo/tezy",)


def wczytaj_mapowanie() -> dict[str, str]:
    """Stara ścieżka → nowa, gdy naprawa przemianowała plik po zbudowaniu paczki."""
    import wstaw_tlumaczenia
    return wstaw_tlumaczenia.wczytaj_mapowanie()


def odswiez(d: dict, mapa: dict[str, str], pominiete: list[str]) -> dict | None:
    """Dokument z treścią, jaką plik ma dziś; None, gdy pliku nie ma albo ma już polską wersję."""
    wzgl = mapa.get(d["id"], d["id"])
    sciezka = pp.BIBLIOTEKA / wzgl
    if not sciezka.is_file():
        pominiete.append(f"{d['id']}\tbrak-pliku")
        return None
    _, tresc = pp.tresc_i_metryczka(sciezka)
    if pp.W_SKRYPT.search(tresc):
        pominiete.append(f"{wzgl}\tskrypt-w-tresci")
        return None
    licz = pp.jezyki(tresc)
    obce = licz["en"] + licz["fr"] + licz["de"]
    if licz["pl"] >= 0.4 * max(obce, 1) and licz["pl"] >= 30:
        pominiete.append(f"{wzgl}\tma-polska-wersje pl={licz['pl']} obce={obce}")
        return None
    tresc = tresc.rstrip()
    return {"id": wzgl, "jezyk": d["jezyk"], "znakow": len(tresc), "fragmenty": pp.fragmenty(tresc)}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--z", default="1-15", help="paczki źródłowe")
    a.add_argument("--na", type=int, required=True, help="na ile paczek podzielić")
    a.add_argument("--od", type=int, required=True, help="numer pierwszej nowej paczki")
    a.add_argument("--bez-pismiennictwa", action="store_true",
                   help="pomiń piśmiennictwo (poza tezami)")
    a.add_argument("--tylko-pismiennictwo", action="store_true",
                   help="weź samo piśmiennictwo (poza tezami)")
    a.add_argument("--z-biblioteki", action="store_true",
                   help="fragmenty od nowa z dzisiejszej treści pliku (po naprawach); dokument, który ma "
                        "już polską wersję, wypada")
    arg = a.parse_args()
    katalog = pody.KATALOG / "paczki"
    dokumenty = []
    pominiete: list[str] = []
    mapa = wczytaj_mapowanie()
    for nr in pody.zakres(arg.z):
        for w in (katalog / f"paczka-{nr:02d}.jsonl").read_text(encoding="utf-8").splitlines():
            if not w.strip():
                continue
            d = json.loads(w)
            pism = d["id"].startswith("pismiennictwo/") and not d["id"].startswith(PISMIENNICTWO_Z_ORZECZENIAMI)
            if (arg.bez_pismiennictwa and pism) or (arg.tylko_pismiennictwo and not pism):
                continue
            if arg.z_biblioteki:
                d = odswiez(d, mapa, pominiete)
                if d is None:
                    continue
            dokumenty.append(d)
    kosze: list[list[dict]] = [[] for _ in range(arg.na)]
    obciazenie = [0] * arg.na
    for d in sorted(dokumenty, key=lambda d: -d["znakow"]):
        i = obciazenie.index(min(obciazenie))
        kosze[i].append(d)
        obciazenie[i] += d["znakow"]
    spis = ["id\tpaczka\tjezyk\tznakow\tfragmentow"]
    for i, kosz in enumerate(kosze):
        nr = arg.od + i
        kosz.sort(key=lambda d: d["id"])
        with open(katalog / f"paczka-{nr:02d}.jsonl", "w", encoding="utf-8") as f:
            for d in kosz:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
                spis.append(f"{d['id']}\t{nr}\t{d['jezyk']}\t{d['znakow']}\t{len(d['fragmenty'])}")
        print(f"paczka {nr:02d}: {len(kosz)} dokumentów, {obciazenie[i] / 1e6:.1f} mln znaków")
    (katalog / f"SPIS-{arg.od:02d}-{arg.od + arg.na - 1:02d}.tsv").write_text("\n".join(spis) + "\n",
                                                                            encoding="utf-8")
    print(f"razem {len(dokumenty)} dokumentów, {sum(obciazenie) / 1e6:.1f} mln znaków, "
          f"pominiętych {len(pominiete)}")
    if pominiete:
        (katalog / f"POMINIETE-{arg.od:02d}-{arg.od + arg.na - 1:02d}.tsv").write_text(
            "\n".join(pominiete) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

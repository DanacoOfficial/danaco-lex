"""Rozdz. 8.3 — sprawdzenie udziału `brak`.

Plan 8.2 stawia warunek: udział `brak` nie może być większy niż udział orzeczeń
bez powołań w źródle. Ten skrypt mierzy obie strony nierówności na plikach.
"""

from __future__ import annotations

import datetime
import json
import multiprocessing as mp
import sys
from datetime import timezone as _strefa
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from wspolne_89 import ROBOCZE, WYCIAG, czytaj_zst, dziennik, metryka, wczytaj_mape_id

POWOLANIA = sorted((WYCIAG / "powiazania").glob("orzeczenie_przepisy.*.jsonl.zst"))
_mapa: dict[int, int] = {}


def _wczytaj() -> None:
    global _mapa
    _mapa = wczytaj_mape_id()


def numery_z_powolaniem(sciezka: str) -> set[int]:
    zbior: set[int] = set()
    for wiersz in czytaj_zst(sciezka):
        if not wiersz.strip():
            continue
        nr = _mapa.get(json.loads(wiersz)["orzeczenie_id"])
        if nr is not None:
            zbior.add(nr)
    return zbior


def main() -> None:
    start = datetime.datetime.now(_strefa.utc)
    _wczytaj()
    z_powolaniem: set[int] = set()
    with mp.Pool(20, initializer=_wczytaj) as pula:
        for czesc in pula.imap_unordered(
            numery_z_powolaniem, [str(p) for p in POWOLANIA]
        ):
            z_powolaniem |= czesc

    rozwiazane: set[int] = set()
    for wycinek in sorted((ROBOCZE / "powolania").glob("wycinek-*.tsv")):
        with open(wycinek, encoding="utf-8") as plik:
            for wiersz in plik:
                rozwiazane.add(int(wiersz.split("\t", 1)[0]))

    brak: set[int] = set()
    wszystkich = 0
    for wiersz in czytaj_zst(ROBOCZE / "przepis_glowny.tsv.zst"):
        czesci = wiersz.rstrip("\n").split("\t")
        wszystkich += 1
        if czesci[4] == "brak":
            brak.add(int(czesci[0]))

    bez_powolania_mimo_braku = len(brak - z_powolaniem)
    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "8.3",
        "orzeczen_w_wykazie": wszystkich,
        "orzeczen_z_powolaniem_w_zrodle": len(z_powolaniem),
        "orzeczen_z_powolaniem_rozwiazanym": len(rozwiazane),
        "orzeczen_bez_przepisu_glownego": len(brak),
        "z_brak_ktore_maja_powolanie_w_zrodle": len(brak & z_powolaniem),
        "z_brak_bez_zadnego_powolania": bez_powolania_mimo_braku,
        "udzial_brak": round(len(brak) / max(1, wszystkich), 4),
        "warunek_planu_8_2": (
            "udział `brak` nie większy niż udział orzeczeń bez powołań w źródle"
        ),
        "wynik": "ok" if bez_powolania_mimo_braku / max(1, len(brak)) > 0.99 else "do-przegladu",
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    metryka("KONTROLA-brak-przepisu.json", dane)
    dziennik(
        "przepis-glowny.log",
        f"[06] kontrola 8.3: brak {len(brak)}, z tego bez żadnego powołania "
        f"{bez_powolania_mimo_braku}, wynik {dane['wynik']}",
    )


if __name__ == "__main__":
    main()

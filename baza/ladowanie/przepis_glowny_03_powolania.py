"""Rozdz. 8.2 — rozstrzygnięcie tożsamości aktu w 17 413 384 powołaniach.

Faza A (równolegle po 88 plikach): każdy wiersz powołania rozwiązywany do
``(eli, numer_kanon)`` przez słownik oznaczeń i indeks jednostek; wynik trafia
do wycinka wybranego przez ``danaco_id % WYCINKOW``, żeby jedno orzeczenie
nigdy nie rozpadło się na dwa wycinki.

Klucz orzeczenia: pole ``orzeczenie_id`` jest **starym id bazy zastanej**, nie
numerem DanacoLex — odwzorowanie przez ``zrodla/03-orzecznictwo/mapa-id-danaco.tsv``.

Wyjście
  baza/dane-posrednie/powolania/wycinek-NN.tsv    danaco_id, artykul_id, zrodlo, pewnosc, kolejnosc
  baza/dane-posrednie/METRYKA-powolania.json
"""

from __future__ import annotations

import collections
import contextlib
import datetime
import json
import multiprocessing as mp
import os
import shutil
import sys
from datetime import timezone as _strefa
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from wspolne_89 import (
    ROBOCZE,
    WYCIAG,
    czytaj_zst,
    dziennik,
    metryka,
    numer_kanon,
    postac_oznaczenia,
    rozwiaz_akt,
    wczytaj_jednostki,
    wczytaj_mape_id,
    wczytaj_oznaczenia,
)

# Domyślnie powiązania surowe; `DANACO_POWIAZANIA` wskazuje katalog przepięty
# (N14-v1/powiazania-v2 — 15 414 678 wierszy po deduplikacji WSA/NSA).
_KAT_POWOLAN = Path(os.environ.get("DANACO_POWIAZANIA") or (WYCIAG / "powiazania"))
POWOLANIA = sorted(_KAT_POWOLAN.glob("orzeczenie_przepisy.*.jsonl.zst"))
WYCINKOW = 24
_SUFIKS = os.environ.get("DANACO_POWOLANIA_SUFIKS") or ""
CZESCI = ROBOCZE / f"powolania-czesci{_SUFIKS}"
WYCINKI = ROBOCZE / f"powolania{_SUFIKS}"

_oznaczenia: dict[str, str] = {}
_jednostki: dict[tuple[str, str], int] = {}
_mapa_id: dict[int, int] = {}


def wczytaj_slowniki() -> None:
    global _oznaczenia, _jednostki, _mapa_id
    _oznaczenia = wczytaj_oznaczenia()
    _jednostki = wczytaj_jednostki()
    _mapa_id = wczytaj_mape_id()


def przetworz_plik(zadanie: tuple[int, str]) -> dict:
    numer_pliku, sciezka = zadanie
    licz: collections.Counter[str] = collections.Counter()
    postacie: collections.Counter[str] = collections.Counter()
    bez_oznaczenia: collections.Counter[str] = collections.Counter()
    CZESCI.mkdir(parents=True, exist_ok=True)
    kolejnosc = 0
    with contextlib.ExitStack() as stos:
        uchwyty = [
            stos.enter_context(
                open(
                    CZESCI / f"cz-{numer_pliku:04d}-{w:02d}.tsv",
                    "w",
                    encoding="utf-8",
                )
            )
            for w in range(WYCINKOW)
        ]
        for wiersz in czytaj_zst(sciezka):
            if not wiersz.strip():
                continue
            rek = json.loads(wiersz)
            kolejnosc += 1
            licz["wierszy"] += 1

            danaco = _mapa_id.get(rek["orzeczenie_id"])
            if danaco is None:
                licz["stary-id-bez-danaco"] += 1
                continue

            skrot = rek.get("akt_skrot")
            postacie[postac_oznaczenia(skrot)] += 1
            eli = rozwiaz_akt(_oznaczenia, skrot)
            if eli is None:
                licz["akt-nierozstrzygniety"] += 1
                bez_oznaczenia[skrot or "<brak>"] += 1
                continue

            kanon = numer_kanon(rek.get("numer"))
            if kanon is None:
                licz["bez-numeru"] += 1
                continue
            artykul_id = _jednostki.get((eli, kanon))
            if artykul_id is None:
                licz["jednostka-poza-aktem"] += 1
                continue

            licz["rozwiazanych"] += 1
            pewnosc = rek.get("pewnosc") or 0.0
            uchwyty[danaco % WYCINKOW].write(
                f"{danaco}\t{artykul_id}\t{rek.get('zrodlo') or ''}\t"
                f"{pewnosc}\t{numer_pliku:04d}{kolejnosc:09d}\n"
            )
    return {
        "licz": dict(licz),
        "postacie": dict(postacie),
        "bez_oznaczenia": dict(bez_oznaczenia.most_common(200)),
    }


def main() -> None:
    if CZESCI.exists():
        shutil.rmtree(CZESCI)
    if WYCINKI.exists():
        shutil.rmtree(WYCINKI)
    CZESCI.mkdir(parents=True)
    WYCINKI.mkdir(parents=True)

    start = datetime.datetime.now(_strefa.utc)
    wczytaj_slowniki()
    dziennik(
        "przepis-glowny.log",
        f"[03] słowniki wczytane: oznaczeń {len(_oznaczenia)}, "
        f"jednostek {len(_jednostki)}, mapa id {len(_mapa_id)}",
    )

    zadania = [(i, str(p)) for i, p in enumerate(POWOLANIA, 1)]
    razem: collections.Counter[str] = collections.Counter()
    postacie: collections.Counter[str] = collections.Counter()
    bez_oznaczenia: collections.Counter[str] = collections.Counter()

    with mp.Pool(WYCINKOW, initializer=wczytaj_slowniki) as pula:
        for i, wynik in enumerate(pula.imap_unordered(przetworz_plik, zadania), 1):
            razem.update(wynik["licz"])
            postacie.update(wynik["postacie"])
            bez_oznaczenia.update(wynik["bez_oznaczenia"])
            if i % 10 == 0:
                dziennik(
                    "przepis-glowny.log",
                    f"[03] plików {i}/{len(zadania)}, wierszy {razem['wierszy']}",
                )

    # scalenie części w wycinki
    for w in range(WYCINKOW):
        czesci = sorted(CZESCI.glob(f"cz-*-{w:02d}.tsv"))
        with open(WYCINKI / f"wycinek-{w:02d}.tsv", "wb") as wyj:
            for cz in czesci:
                with open(cz, "rb") as we:
                    shutil.copyfileobj(we, wyj, 1 << 22)
    shutil.rmtree(CZESCI)

    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "8.2",
        "plikow_wejscia": len(zadania),
        "wierszy_powolan": razem["wierszy"],
        "rozwiazanych_do_jednostki": razem["rozwiazanych"],
        "odrzuty": {
            "stary-id-bez-danaco": razem["stary-id-bez-danaco"],
            "akt-nierozstrzygniety": razem["akt-nierozstrzygniety"],
            "jednostka-poza-aktem": razem["jednostka-poza-aktem"],
            "bez-numeru": razem["bez-numeru"],
        },
        "postacie_oznaczenia_aktu": dict(postacie),
        "top_oznaczen_nierozstrzygnietych": bez_oznaczenia.most_common(60),
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    dane["katalog_wejscia"] = str(_KAT_POWOLAN)
    metryka(f"METRYKA-powolania{_SUFIKS}.json", dane)
    dziennik(
        "przepis-glowny.log",
        f"[03] powołania: {razem['wierszy']} wierszy, "
        f"rozwiązanych {razem['rozwiazanych']}, "
        f"bez danaco_id {razem['stary-id-bez-danaco']}, "
        f"akt nierozstrzygnięty {razem['akt-nierozstrzygniety']}, "
        f"jednostka poza aktem {razem['jednostka-poza-aktem']}, "
        f"czas {dane['sekund']:.0f} s",
    )


if __name__ == "__main__":
    main()

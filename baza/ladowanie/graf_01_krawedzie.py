"""Rozdz. 9.1 — graf cytowań orzeczenie–orzeczenie.

Dwa wejścia, jedna tabela ``orzecznictwo.cytowanie``:

* ``powiazania/orzeczenie_cytuje.*`` — 6 400 764 cytowania surowe (graf v2).
  Klucze to **stare id bazy zastanej**, odwzorowywane przez mapę. Wiersze bez
  celu (``cel_id = null``, 676 390) do tabeli nie wchodzą — liczba w metryce.
* ``naprawa/graf-cytowan-v3/krawedzie-v3-rozstrzygniecia.jsonl.zst`` — 261 059
  krawędzi rozstrzygniętych kontekstem, **już w numerach DanacoLex**.
  Do tabeli wchodzi tylko 80 640 o przesłance wiodącej ``data-pelna``,
  ``rodzaj`` albo ``jedyny-wyrok-lub-uchwala`` (precyzja ~78 % z próbki 300);
  reszta ma precyzję poniżej połowy (METRYKA-graf-v3.json, pole ``zalecenie``).

Przesłanka wiodąca to pierwszy człon pola ``przeslanka`` — kaskada filtrów
nakłada je w kolejności siły, więc pierwszy człon jest najsilniejszy.
Sprawdzone na metryce v3: sumy po pierwszym członie dają dokładnie
5 164 + 28 016 + 47 460 = 80 640.

Wyjście
  baza/dane-posrednie/cytowanie.tsv.zst      cytujace_nr, cytowane_nr, pewnosc, zrodlo
  baza/dane-posrednie/graf-wplyw.tsv         orzeczenie_nr, cytowan_przychodzacych
  baza/dane-posrednie/METRYKA-graf.json
"""

from __future__ import annotations

import collections
import datetime
import json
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
    wczytaj_mape_id,
    zapisz_zst,
)

CYTUJE = sorted((WYCIAG / "powiazania").glob("orzeczenie_cytuje.*.jsonl.zst"))
GRAF_V3 = WYCIAG / "naprawa" / "graf-cytowan-v3" / "krawedzie-v3-rozstrzygniecia.jsonl.zst"

PRZESLANKI_UZYTECZNE = {"data-pelna", "rodzaj", "jedyny-wyrok-lub-uchwala"}


def przeslanka_wiodaca(rekord: dict) -> str:
    p = rekord.get("przeslanka") or ""
    return p.split("+", 1)[0]


def main() -> None:
    start = datetime.datetime.now(_strefa.utc)
    mapa = wczytaj_mape_id()
    dziennik("graf.log", f"[graf] mapa id: {len(mapa)} par")

    # (cytujace, cytowane) → [pewnosc, zrodlo]
    krawedzie: dict[tuple[int, int], tuple[float, str]] = {}
    licz: collections.Counter[str] = collections.Counter()

    # --- tor surowy (graf v2) ------------------------------------------
    for plik in CYTUJE:
        for wiersz in czytaj_zst(plik):
            if not wiersz.strip():
                continue
            rek = json.loads(wiersz)
            licz["surowe-wierszy"] += 1
            if rek.get("cel_id") is None:
                licz["surowe-bez-celu"] += 1
                continue
            zrodlo_nr = mapa.get(rek["zrodlo_id"])
            cel_nr = mapa.get(rek["cel_id"])
            if zrodlo_nr is None:
                licz["surowe-cytujace-bez-danaco"] += 1
                continue
            if cel_nr is None:
                licz["surowe-cytowane-bez-danaco"] += 1
                continue
            if zrodlo_nr == cel_nr:
                licz["surowe-petla-wlasna"] += 1
                continue
            klucz = (zrodlo_nr, cel_nr)
            pewnosc = float(rek.get("pewnosc") or 0.5)
            stara = krawedzie.get(klucz)
            if stara is None:
                krawedzie[klucz] = (pewnosc, "surowe")
                licz["surowe-krawedzi"] += 1
            else:
                licz["surowe-duplikat-pary"] += 1
                if pewnosc > stara[0]:
                    krawedzie[klucz] = (pewnosc, "surowe")
        dziennik(
            "graf.log",
            f"[graf] {plik.name}: razem wierszy {licz['surowe-wierszy']}, "
            f"krawędzi {licz['surowe-krawedzi']}",
        )

    # --- tor v3 (rozstrzygnięcia kontekstem) ----------------------------
    rodziny: collections.Counter[str] = collections.Counter()
    for wiersz in czytaj_zst(GRAF_V3):
        if not wiersz.strip():
            continue
        rek = json.loads(wiersz)
        licz["v3-wierszy"] += 1
        rodzina = przeslanka_wiodaca(rek)
        if rek.get("cel_danaco_id") is None:
            licz["v3-nierozstrzygniete"] += 1
            continue
        rodziny[rodzina] += 1
        if rodzina not in PRZESLANKI_UZYTECZNE:
            licz["v3-przeslanka-slaba-odrzucona"] += 1
            continue
        zrodlo_nr = rek.get("zrodlo_kanoniczny_danaco_id") or rek.get("zrodlo_danaco_id")
        cel_nr = rek["cel_danaco_id"]
        if zrodlo_nr is None:
            licz["v3-cytujace-bez-danaco"] += 1
            continue
        if zrodlo_nr == cel_nr:
            licz["v3-petla-wlasna"] += 1
            continue
        klucz = (zrodlo_nr, cel_nr)
        pewnosc = float(rek.get("pewnosc") or 0.5)
        if klucz in krawedzie:
            licz["v3-para-juz-w-surowych"] += 1
            continue
        krawedzie[klucz] = (pewnosc, "graf-v3")
        licz["v3-krawedzi"] += 1

    # --- zapis ----------------------------------------------------------
    def wiersze():
        for (a, b), (p, z) in sorted(krawedzie.items()):
            yield f"{a}\t{b}\t{p:.2f}\t{z}"

    plik_kraw = ROBOCZE / "cytowanie.tsv.zst"
    zapisano = zapisz_zst(plik_kraw, wiersze())

    # --- miara wpływu: tylko krawędzie o precyzji zmierzonej -------------
    # surowe (graf v2 jednoznaczne) + 80 640 mocnych v3; słabe v3 już odpadły
    wplyw: collections.Counter[int] = collections.Counter()
    for (_a, b) in krawedzie:
        wplyw[b] += 1
    plik_wplyw = ROBOCZE / "graf-wplyw.tsv"
    with open(plik_wplyw, "w", encoding="utf-8") as wyj:
        wyj.write("orzeczenie_nr\tcytowan_przychodzacych\n")
        wyj.writelines(f"{nr}\t{ile}\n" for nr, ile in sorted(wplyw.items(), key=lambda x: (-x[1], x[0])))

    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "9.1",
        "krawedzi_w_tabeli": zapisano,
        "wg_zrodla": {
            "surowe": licz["surowe-krawedzi"],
            "graf-v3": licz["v3-krawedzi"],
        },
        "tor_surowy": {
            "wierszy": licz["surowe-wierszy"],
            "bez_celu_nie_wchodzi": licz["surowe-bez-celu"],
            "cytujace_bez_danaco": licz["surowe-cytujace-bez-danaco"],
            "cytowane_bez_danaco": licz["surowe-cytowane-bez-danaco"],
            "petli_wlasnych": licz["surowe-petla-wlasna"],
            "duplikatow_pary": licz["surowe-duplikat-pary"],
        },
        "tor_v3": {
            "wierszy": licz["v3-wierszy"],
            "nierozstrzygnietych": licz["v3-nierozstrzygniete"],
            "przeslanka_slaba_odrzucona": licz["v3-przeslanka-slaba-odrzucona"],
            "para_juz_w_surowych": licz["v3-para-juz-w-surowych"],
            "petli_wlasnych": licz["v3-petla-wlasna"],
            "weszlo": licz["v3-krawedzi"],
            "wg_przeslanki_wiodacej": dict(rodziny.most_common()),
            "przeslanki_uzyteczne": sorted(PRZESLANKI_UZYTECZNE),
        },
        "wplyw": {
            "orzeczen_cytowanych": len(wplyw),
            "najczesciej_cytowane": [
                {"nr": nr, "cytowan": ile} for nr, ile in wplyw.most_common(20)
            ],
        },
        "wyjscie": {
            "krawedzie": str(plik_kraw),
            "wplyw": str(plik_wplyw),
        },
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    metryka("METRYKA-graf.json", dane)
    dziennik(
        "graf.log",
        f"[graf] krawędzi {zapisano} (surowe {licz['surowe-krawedzi']}, "
        f"v3 {licz['v3-krawedzi']}); bez celu {licz['surowe-bez-celu']}; "
        f"v3 słabych odrzuconych {licz['v3-przeslanka-slaba-odrzucona']}; "
        f"czas {dane['sekund']:.0f} s",
    )


if __name__ == "__main__":
    main()

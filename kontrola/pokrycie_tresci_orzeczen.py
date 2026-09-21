#!/usr/bin/env python3
"""Ile treści orzeczeń leży w źródłach, a nie weszło do bazy.

Baza ma 2 871 304 orzeczenia i ani jednego znaku treści: `znakow_tresci`
wynosi zero w każdym wierszu. Adnotacja `brak-u-zrodla` na 2,71 mln pozycji
mówi tylko tyle, że treści nie było w **wyciągu starej bazy**, z którego wiersze
powstały — a nie, że treści nie ma nigdzie.

Treść orzeczeń leży w bibliotece (`zrodla_biblioteka/orzeczenia/`). Ten
pomiar odpowiada na pytanie, ile z tego da się przypiąć do wierszy bazy — i
tym samym, czy „orzeczenia bez treści" to granica korpusu, czy zaległość
wczytania.

Dopasowanie: `sygnatura_norm` + data orzeczenia. Pomiar niczego nie zapisuje
do bazy.

    /danaco/programy/srodowiska/lex/bin/python3 kontrola/pokrycie_tresci_orzeczen.py
    /danaco/programy/srodowiska/lex/bin/python3 kontrola/pokrycie_tresci_orzeczen.py --pelny
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parent.parent
ZRODLA = KORZEN / "zrodla_biblioteka" / "orzecznictwo"
WYNIK = KORZEN / "kontrola" / "luki" / "POKRYCIE-TRESCI-ORZECZEN.json"

DSN = (
    os.environ.get("DANACO_LEX_DSN")
    or os.environ.get("LEX_DSN")
    or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
)

# Ile plików każdego toru czytać bez `--pelny`. Tory liczą po kilkanaście
# gigabajtów, a rozkład dopasowania jest w nich jednorodny — próba wystarcza,
# żeby rozstrzygnąć rząd wielkości zaległości.
PROBA_PLIKOW = 8

RX_SYGN_PLIK = re.compile(r"^Sygnatura:\s*(.+)$", re.MULTILINE)
RX_DATA_PLIK = re.compile(r"^Data:\s*(\d{4}-\d{2}-\d{2})", re.MULTILINE)
RX_TRESC_PLIK = re.compile(r"\nTRESC\n-+\n", re.DOTALL)
RX_ID_PORTAL = re.compile(r"^(\d+)_(.+?)_(\d{4})_[A-Za-z]+_(\d{4}-\d{2}-\d{2})")


def norm_sygnatury(s: str) -> str:
    return " ".join((s or "").upper().split())


def klucze_bazy(pol) -> set[tuple[str, str]]:
    """(sygnatura_norm, data) wszystkich orzeczeń bez treści."""
    klucze = set()
    with pol.cursor(name="orzeczenia") as kur:
        kur.itersize = 100_000
        kur.execute(
            """select sygnatura_norm, data_orzeczenia
                 from orzecznictwo.orzeczenie
                where coalesce(znakow_tresci, 0) = 0
                  and sygnatura_norm is not null
                  and data_orzeczenia is not null"""
        )
        for sygn, data in kur:
            klucze.add((norm_sygnatury(sygn), data.isoformat()))
    return klucze


def _pliki(katalog: Path, wzorzec: str, pelny: bool) -> list[Path]:
    pliki = sorted(katalog.rglob(wzorzec)) if katalog.exists() else []
    if pelny or len(pliki) <= PROBA_PLIKOW:
        return pliki
    # Próba rozłożona po całym torze: pierwsze pliki to najstarsze roczniki,
    # najuboższe w treść, i same z siebie nie mówią nic o całości.
    krok = len(pliki) / PROBA_PLIKOW
    return [pliki[int(i * krok)] for i in range(PROBA_PLIKOW)]


def tor_txt(katalog: Path, klucze, pelny: bool) -> dict:
    """Tory zapisane plik na orzeczenie (`standardyprawa-z-bazy`, `bez-pliku-zrodlowego`)."""
    pliki = sorted(katalog.rglob("*.txt")) if katalog.exists() else []
    if not pelny:
        pliki = pliki[::max(1, len(pliki) // 4000)][:4000]
    czytanych, z_trescia, dopasowanych = 0, 0, 0
    for p in pliki:
        try:
            tekst = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        czytanych += 1
        ciecie = RX_TRESC_PLIK.search(tekst)
        if not ciecie or len(tekst) - ciecie.end() < 200:
            continue
        z_trescia += 1
        sygn = RX_SYGN_PLIK.search(tekst)
        data = RX_DATA_PLIK.search(tekst)
        if sygn and data and (norm_sygnatury(sygn.group(1)), data.group(1)) in klucze:
            dopasowanych += 1
    return {"plikow_czytanych": czytanych, "z_trescia": z_trescia,
            "dopasowanych_do_bazy": dopasowanych, "pelny": pelny}


def tor_jsonl(katalog: Path, klucze, pelny: bool, pole_sygn: str, pole_daty: str,
              pole_tresci: str) -> dict:
    pliki = _pliki(katalog, "*.jsonl", pelny)
    wierszy, z_trescia, dopasowanych = 0, 0, 0
    for p in pliki:
        with p.open(encoding="utf-8", errors="replace") as plik:
            for linia in plik:
                if not linia.strip():
                    continue
                try:
                    r = json.loads(linia)
                except ValueError:
                    continue
                wierszy += 1
                if len(str(r.get(pole_tresci) or "")) < 200:
                    continue
                z_trescia += 1
                sygn, data = r.get(pole_sygn), r.get(pole_daty)
                if sygn and data and (norm_sygnatury(str(sygn)), str(data)[:10]) in klucze:
                    dopasowanych += 1
    return {"plikow_czytanych": len(pliki), "wierszy": wierszy, "z_trescia": z_trescia,
            "dopasowanych_do_bazy": dopasowanych, "pelny": pelny}


def tor_portal(katalog: Path, klucze, pelny: bool) -> dict:
    """Portal Orzeczeń MS — identyfikator niesie sygnaturę i datę."""
    pliki = _pliki(katalog, "*.jsonl", pelny)
    wierszy, z_trescia, dopasowanych = 0, 0, 0
    for p in pliki:
        with p.open(encoding="utf-8", errors="replace") as plik:
            for linia in plik:
                if not linia.strip():
                    continue
                try:
                    r = json.loads(linia)
                except ValueError:
                    continue
                wierszy += 1
                if len(str(r.get("tresc") or "")) < 400:
                    continue
                z_trescia += 1
                m = RX_ID_PORTAL.match(str(r.get("id") or ""))
                if not m:
                    continue
                sygn = m.group(2).replace("_", " ")
                sygn = re.sub(r"\b0+(\d)", r"\1", sygn)
                if (norm_sygnatury(f"{sygn}/{m.group(3)[2:]}"), m.group(4)) in klucze:
                    dopasowanych += 1
    return {"plikow_czytanych": len(pliki), "wierszy": wierszy, "z_trescia": z_trescia,
            "dopasowanych_do_bazy": dopasowanych, "pelny": pelny}


def tor_korpus(katalog: Path, klucze, pelny: bool) -> dict:
    """Korpus `korpus/<organ>/<rocznik>.jsonl.zst` — tor, z którego zbudowano wykaz.

    To największy tor źródeł (8,5 GB spakowane) i jedyny obejmujący wszystkie organy.
    Dawny ładowacz treści czytał go po polu `tekst` (zdjęty 21.09.2026 razem z materiałem
    pośrednim), więc pomiar
    liczy dokładnie to, co wczytanie miałoby do dyspozycji.
    """
    pliki = sorted(katalog.rglob("*.jsonl.zst")) if katalog.exists() else []
    if not pelny and len(pliki) > PROBA_PLIKOW:
        krok = len(pliki) / PROBA_PLIKOW
        pliki = [pliki[int(i * krok)] for i in range(PROBA_PLIKOW)]
    wierszy, z_trescia, dopasowanych = 0, 0, 0
    wg_organu: dict[str, dict[str, int]] = {}
    for p in pliki:
        organ = p.parent.name
        stat = wg_organu.setdefault(organ, {"wierszy": 0, "z_trescia": 0, "dopasowanych": 0})
        proces = subprocess.Popen(["zstdcat", str(p)], stdout=subprocess.PIPE)
        try:
            for surowy in proces.stdout:
                surowy = surowy.strip()
                if not surowy:
                    continue
                try:
                    r = json.loads(surowy.decode("utf-8", "replace"))
                except ValueError:
                    continue
                wierszy += 1
                stat["wierszy"] += 1
                if len(str(r.get("tekst") or "")) < 200:
                    continue
                z_trescia += 1
                stat["z_trescia"] += 1
                sygn, data = r.get("sygnatura_norm"), r.get("data_wyroku")
                if sygn and data and (norm_sygnatury(str(sygn)), str(data)[:10]) in klucze:
                    dopasowanych += 1
                    stat["dopasowanych"] += 1
        finally:
            proces.stdout.close()
            proces.wait()
    return {"plikow_czytanych": len(pliki), "wierszy": wierszy, "z_trescia": z_trescia,
            "dopasowanych_do_bazy": dopasowanych, "wg_organu": wg_organu, "pelny": pelny}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pelny", action="store_true", help="czytaj wszystkie pliki, nie próbę")
    args = ap.parse_args()

    t0 = time.time()
    with psycopg.connect(DSN, connect_timeout=15) as pol:
        klucze = klucze_bazy(pol)

    tory = {
        "standardyprawa-z-bazy": tor_txt(ZRODLA / "standardyprawa-z-bazy", klucze, args.pelny),
        "bez-pliku-zrodlowego": tor_txt(ZRODLA / "bez-pliku-zrodlowego", klucze, args.pelny),
        "standardyprawa": tor_jsonl(ZRODLA / "standardyprawa", klucze, args.pelny,
                                    "sygnatura_norm", "data_wyroku", "tekst"),
        "portal-ms-tresc": tor_portal(ZRODLA / "portal-ms-tresc", klucze, args.pelny),
        "korpus": tor_korpus(ZRODLA / "korpus", klucze, args.pelny),
    }

    wynik = {
        "pomiar": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "orzeczen_bez_tresci_z_kluczem": len(klucze),
        "tory": tory,
        "sekund": round(time.time() - t0, 1),
    }
    WYNIK.parent.mkdir(parents=True, exist_ok=True)
    WYNIK.write_text(json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

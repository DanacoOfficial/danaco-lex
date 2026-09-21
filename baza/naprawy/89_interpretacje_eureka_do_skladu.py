#!/usr/bin/env python3
"""Interpretacje podatkowe z kanału eureka (1982–2016) do składu `zrodla/interpretacje-podatkowe/<rok>/`.

Weryfikator kanałów (19.09.2026): skład interpretacji obejmował tylko lata 2022–2026 (to, co jest w bazie),
a 114 532 interpretacje i pisma Ministerstwa Finansów z eureki leżały w `zrodla/orzeczenia/bez-pliku-zrodlowego/`
— w katalogu orzeczeń i w starym formacie. Źródłem jest każdy dokument, nie tylko to, co już weszło do bazy,
więc wchodzą do składu w tym samym układzie co reszta interpretacji:
  zrodla/interpretacje-podatkowe/<rok>/<sygnatura>_<data>.txt   (rok nieznany: `rok-nieustalony`)
  metryczka: Sygnatura, Organ, Data, Rodzaj, Identyfikator Danaco (z pliku eureki), pusty wiersz, `Treść:`, tekst
  bez zmian. Numeru DanacoLex jeszcze nie ma — nadaje go wczytanie do bazy; wtedy nazwa dostanie przyrostek.
Ta sama sygnatura i data dwa razy → drugi plik z przyrostkiem `_eureka-<identyfikator>`. Plik źródłowy po zapisie
idzie do kosza (`/danaco/programy/bin/rm`), wykaz: `ewidencja/interpretacje/EUREKA-DO-SKLADU-20260919.tsv`.
Pliki spoza eureki (24 orzeczenia z portalu MS) zostają na miejscu.

    python-lex baza/naprawy/89_interpretacje_eureka_do_skladu.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import re
import subprocess
from collections import Counter
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
ZRODLO = KORZEN / "zrodla" / "orzeczenia" / "bez-pliku-zrodlowego"
SKLAD = KORZEN / "zrodla" / "interpretacje-podatkowe"
WYKAZ = ROBOCZE / "interpretacje" / "EUREKA-DO-SKLADU-20260919.tsv"
RX_POLE = re.compile(r"^(Sygnatura|Sad|Rodzaj|Data|Danaco ID|Zrodlo):\s*(.*)$")
RX_ZNAKI = re.compile(r"[^\w.-]+")
RX_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def rozbierz(tekst: str) -> tuple[dict[str, str], str] | None:
    glowa, znacznik, tresc = tekst.partition("\nTRESC\n-----\n")
    if not znacznik:
        return None
    pola = {m[1]: m[2].strip() for w in glowa.split("\n") if (m := RX_POLE.match(w))}
    return pola, tresc


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    liczby, wykaz, do_kosza = Counter(), [], []
    zajete: set[Path] = set()
    for plik in sorted(ZRODLO.rglob("*.txt")):
        r = rozbierz(plik.read_text(encoding="utf-8"))
        if r is None:
            liczby["bez-znacznika-tresci"] += 1
            continue
        pola, tresc = r
        if pola.get("Zrodlo") != "eureka":
            liczby["inne-zrodlo"] += 1
            continue
        data = pola.get("Data", "")
        rok = data[:4] if RX_DATA.match(data) and data[:4] != "0000" else "rok-nieustalony"
        syg = RX_ZNAKI.sub("_", " ".join(pola.get("Sygnatura", "").split()) or "bez-sygnatury").strip("_")[:120]
        nazwa = f"{syg or 'bez-sygnatury'}_{data if RX_DATA.match(data) else 'bez-daty'}"
        cel = SKLAD / rok / f"{nazwa}.txt"
        if cel.exists() or cel in zajete:
            cel = SKLAD / rok / f"{nazwa}_eureka-{pola.get('Danaco ID', plik.stem.split('_')[0])}.txt"
            liczby["przyrostek"] += 1
        if cel.exists() or cel in zajete:
            liczby["konflikt"] += 1
            continue
        zajete.add(cel)
        dokument = "\n".join([f"Sygnatura: {' '.join(pola.get('Sygnatura', '').split())}", f"Organ: {pola.get('Sad', '')}",
                              f"Data: {data}", f"Rodzaj: {pola.get('Rodzaj', '')}",
                              f"Identyfikator Danaco: {pola.get('Danaco ID', '')}", "", "Treść:", tresc.strip()]) + "\n"
        liczby["do-skladu"] += 1
        wykaz.append(f"{plik.relative_to(KORZEN)}\t{cel.relative_to(KORZEN)}\t{len(tresc.strip())}")
        if w.wykonaj:
            cel.parent.mkdir(parents=True, exist_ok=True)
            with cel.open("x", encoding="utf-8") as f:
                f.write(dokument)
            do_kosza.append(str(plik))
    print(dict(liczby), flush=True)
    if w.wykonaj:
        WYKAZ.parent.mkdir(parents=True, exist_ok=True)
        WYKAZ.write_text("plik_eureki\tplik_skladu\tznakow_tresci\n" + "".join(f"{x}\n" for x in wykaz), encoding="utf-8")
        for i in range(0, len(do_kosza), 2000):
            subprocess.run(["/danaco/programy/bin/rm", *do_kosza[i:i + 2000]], check=True)
        print(f"do kosza: {len(do_kosza)}; wykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

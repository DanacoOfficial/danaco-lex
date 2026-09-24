#!/usr/bin/env python3
"""Przekład przez angielski — dla języków, których model polski nie zna (ukraiński, rosyjski,
azerski, rumuński, ormiański, gruziński): orzeczenia ETPCz, dla których biblioteka nie ma
tekstu w języku urzędowym Trybunału ani po polsku.

Krok 1 (model wielojęzyczny, `tlumacz_paczke.py --na-jezyk en`) daje przekład angielski
paczki pierwotnej. Tu:

`paczka` — z przekładu angielskiego buduje paczkę do przekładu na polski (fragment za
fragmentem, ten sam podział), język źródłowy „en”.

`wstaw` — sprawdza przekład polski wobec pośredniego angielskiego (te same sprawdziany co
`wstaw_tlumaczenia.py`) i wstawia go do pliku: metryczka + `Język oryginału:` +
`Tłumaczenie: maszynowe, nieurzędowe, przez angielski (…)`, pod `Treść:` przekład, pod
`Treść oryginalna (<język>):` oryginał bez zmian. Plik sprzed wstawienia — do zdjętych.

    python-lex baza/tlumaczenie/przez_angielski.py paczka --z 81 --do 82
    python-lex baza/tlumaczenie/przez_angielski.py wstaw --z 81 --do 82 [--wykonaj]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody
import przygotuj_paczki as pp
import wstaw_tlumaczenia as wt

NAZWY = {"uk": "ukraiński", "ru": "rosyjski", "az": "azerski", "ro": "rumuński", "hy": "ormiański",
         "ka": "gruziński"}


def jezyk_cyrylicy(tekst: str) -> str:
    """Ukraiński ma і ї є ґ, rosyjski — ы э ё ъ."""
    uk = sum(tekst.count(z) for z in "іїєґІЇЄҐ")
    ru = sum(tekst.count(z) for z in "ыэёъЫЭЁЪ")
    return "uk" if uk >= ru else "ru"


def wczytaj(plik: Path) -> dict[str, dict]:
    return {json.loads(w)["id"]: json.loads(w) for w in plik.read_text(encoding="utf-8").splitlines() if w.strip()}


def paczka(z: int, do: int) -> None:
    angielskie = wczytaj(pody.KATALOG / "wyniki" / f"wynik-{z:02d}.jsonl")
    with open(pody.KATALOG / "paczki" / f"paczka-{do:02d}.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps({"id": d["id"], "jezyk": "en", "znakow": sum(map(len, d["fragmenty_pl"])),
                                "fragmenty": d["fragmenty_pl"]}, ensure_ascii=False) + "\n" for d in angielskie.values())
    print(f"paczka {do}: {len(angielskie)} dokumentów")


def wstaw(z: int, do: int, wykonaj: bool) -> None:
    zrodla = wczytaj(pody.KATALOG / "paczki" / f"paczka-{z:02d}.jsonl")
    angielskie = wczytaj(pody.KATALOG / "wyniki" / f"wynik-{z:02d}.jsonl")
    polskie = wczytaj(pody.KATALOG / "wyniki" / f"wynik-{do:02d}.jsonl")
    licz: Counter = Counter()
    wt.ZDJETE.mkdir(parents=True, exist_ok=True)
    dzis = datetime.now(ZoneInfo("Europe/Warsaw"))
    with open(wt.ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as manifest:
        for dok_id, pl in polskie.items():
            zrodlo, en = zrodla[dok_id], angielskie[dok_id]
            sciezka = pp.BIBLIOTEKA / dok_id
            tekst = sciezka.read_text(encoding="utf-8")
            _, tresc = pp.tresc_i_metryczka(sciezka)
            tresc = tresc.rstrip()
            if pp.fragmenty(tresc) != zrodlo["fragmenty"]:
                licz["tresc-zmieniona"] += 1
                continue
            wady = [f"{i}:{w}" for i, (a, b) in enumerate(zip(en["fragmenty_pl"], pl["fragmenty_pl"]))
                    for w in wt.sprawdz_fragment(a, b, "en", False)]
            if len(pl["fragmenty_pl"]) != len(en["fragmenty_pl"]) or wady:
                licz["wadliwy"] += 1
                print(f"wadliwy\t{dok_id}\t{' '.join(wady)}")
                continue
            kod = zrodlo["jezyk"] if zrodlo["jezyk"] != "uk-ru" else jezyk_cyrylicy(tresc)
            nazwa = NAZWY.get(kod, kod)
            przeklad = "\n\n".join(wt.oczysc(p) for p in pl["fragmenty_pl"])
            glowa = tekst[:tekst.find("\nTreść:")]
            koniec = glowa.find("\n\n")
            koniec = len(glowa) if koniec < 0 else koniec
            naglowek = (f"Język oryginału: {nazwa}\nTłumaczenie: maszynowe, nieurzędowe, przez angielski "
                        f"({en['model']} → {pl['model']}, {dzis:%d.%m.%Y})")
            nowy = (glowa[:koniec] + "\n" + naglowek + glowa[koniec:] + f"\nTreść:\n{przeklad}"
                    + f"\n\n{wt.ZNACZNIK_ORYGINALU} ({nazwa}):\n{tresc}\n")
            licz["dobry"] += 1
            if not wykonaj:
                continue
            cel = wt.ZDJETE / dok_id
            cel.parent.mkdir(parents=True, exist_ok=True)
            tymczasowy = wt.ZDJETE.parent / f".przez-angielski-{os.getpid()}.tmp"
            tymczasowy.write_text(nowy, encoding="utf-8")
            if not cel.exists():
                os.link(sciezka, cel)
            os.replace(tymczasowy, sciezka)
            manifest.write(f"tlumaczenie\t{dok_id}\t{cel}\t{dok_id}\tprzekład {kod}->en->pl, paczki {z}/{do}\n")
            licz["wstawiony"] += 1
    print("dokumenty:", dict(licz))


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("polecenie", choices=["paczka", "wstaw"])
    a.add_argument("--z", type=int, required=True, help="paczka pierwotna (przekład angielski w wynikach)")
    a.add_argument("--do", type=int, required=True, help="paczka przekładu polskiego")
    a.add_argument("--wykonaj", action="store_true")
    arg = a.parse_args()
    if arg.polecenie == "paczka":
        paczka(arg.z, arg.do)
    else:
        wstaw(arg.z, arg.do, arg.wykonaj)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

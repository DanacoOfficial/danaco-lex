#!/usr/bin/env python3
"""Ponowne tłumaczenie tego, co odrzucił sprawdzian `wstaw_tlumaczenia.py` — i scalenie wyniku.

`przygotuj` czyta `DO-PONOWNEGO.tsv` i układa paczki poprawek:
- dokument z wadliwymi fragmentami (pismo chińskie, nieprzetłumaczony akapit, brak liczb,
  rozjechane akapity, przekręcona formuła) — do ponowienia idą tylko te fragmenty, pocięte
  na bloki: wiersze tabel liczb przechodzą bez zmian (model je gubi), tekst idzie do modelu
  w kawałkach do 4 500 znaków — krótszy tekst model tłumaczy wierniej;
- dokument, którego treść zmieniła się od zbudowania paczki (inna naprawa ruszyła plik) —
  cały, z treści, jaka jest dziś w pliku.
Paczki poprawek dostają numery od `--od`; plan (co z czego) zapisuje się w `PLAN-POPRAWEK.json`.

`scal` bierze przekłady paczek poprawek i składa pełne przekłady dokumentów do
`wyniki/poprawki-NN.jsonl` (NN — paczka pierwotna). `wstaw_tlumaczenia.py` czyta je po wyniku
pierwotnym i bierze wersję poprawioną.

    python-lex baza/tlumaczenie/poprawki.py przygotuj --od 51 --na 15
    python-lex baza/tlumaczenie/poprawki.py scal
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody
import przygotuj_paczki as pp
from tlumacz_paczke import polowki

KATALOG = pody.KATALOG
PLAN = KATALOG / "PLAN-POPRAWEK.json"
CALY_DOKUMENT = {"tresc-zmieniona", "liczba-fragmentow"}


def wczytaj_jsonl(plik: Path) -> dict[str, dict]:
    wynik: dict[str, dict] = {}
    if plik.exists():
        for w in plik.read_text(encoding="utf-8").splitlines():
            if w.strip():
                d = json.loads(w)
                wynik[d["id"]] = d
    return wynik


def liczbowy(wiersz: str) -> bool:
    """Wiersz tabeli liczb (kody taryfy, stawki, kwoty) — przekładu nie potrzebuje."""
    znaki = [z for z in wiersz if z.isalnum()]
    return bool(znaki) and sum(z.isalpha() for z in znaki) < 0.3 * len(znaki)


def segmenty(fragment: str, najwyzej: int = 4500) -> list[tuple[str, str]]:
    """Fragment na bloki: „t” — tekst do przekładu, „k” — wiersze liczb przepisywane bez zmian.

    Model pomija długie tabele liczb albo je przekręca; tu tabela nie idzie do modelu wcale.
    Blok tekstu dłuższy niż `najwyzej` dzieli się dalej na połowy (granica akapitu, wiersza,
    zdania). Sklejenie bloków znakiem nowego wiersza odtwarza fragment.
    """
    bloki: list[list] = []
    for wiersz in fragment.split("\n"):
        rodzaj = "k" if liczbowy(wiersz) else ("t" if wiersz.strip() else None)
        if rodzaj is None or (bloki and bloki[-1][0] == rodzaj):
            if bloki:
                bloki[-1][1].append(wiersz)
            else:
                bloki.append(["t", [wiersz]])
            continue
        bloki.append([rodzaj, [wiersz]])
    wynik: list[tuple[str, str]] = []

    def dziel(tekst: str) -> None:
        if len(tekst) <= najwyzej:
            wynik.append(("t", tekst))
            return
        a, b = polowki(tekst)
        if not a or not b:
            wynik.append(("t", tekst))
            return
        dziel(a)
        dziel(b)

    for rodzaj, wiersze in bloki:
        tekst = "\n".join(wiersze)
        if rodzaj == "k" or not tekst.strip():
            wynik.append(("k", tekst))
        else:
            dziel(tekst)
    return wynik


def przygotuj(od: int, na: int) -> None:
    import wstaw_tlumaczenia as wt
    mapa = wt.wczytaj_mapowanie()
    zadania = []
    pominiete: list[str] = []
    plan: dict[str, dict] = {}
    for wiersz in (KATALOG / "DO-PONOWNEGO.tsv").read_text(encoding="utf-8").splitlines():
        dok_id, nr, powody = wiersz.split("\t")
        nr = int(nr)
        paczka = wczytaj_jsonl(KATALOG / "paczki" / f"paczka-{nr:02d}.jsonl")
        dok = paczka[dok_id]
        if powody == "brak-pliku":
            continue
        if powody == "skrypt-w-tresci":
            pominiete.append(f"{dok_id}\t{powody}")
            continue
        if powody in CALY_DOKUMENT:
            sciezka = pp.BIBLIOTEKA / mapa.get(dok_id, dok_id)
            _, tresc = pp.tresc_i_metryczka(sciezka)
            licz = pp.jezyki(tresc)
            obce = licz["en"] + licz["fr"] + licz["de"]
            # Treść zmieniona może nieść już polski przekład (np. urzędowy z kanału HUDOC,
            # przywrócony po naprawie) — takiego dokumentu się nie tłumaczy.
            if licz["pl"] >= 0.4 * max(obce, 1) and licz["pl"] >= 30:
                pominiete.append(f"{dok_id}\tma-polska-wersje pl={licz['pl']} obce={obce}")
                continue
            fr = pp.fragmenty(tresc.rstrip())
            klucz = f"{dok_id}#caly"
            zadania.append({"id": klucz, "jezyk": dok["jezyk"], "znakow": sum(map(len, fr)), "fragmenty": fr})
            plan[klucz] = {"id": dok_id, "paczka": nr, "caly": True, "fragmenty_zrodla": fr}
            continue
        indeksy = sorted({int(p.split(":")[0]) for p in powody.split()})
        czesci, uklad = [], {}
        for i in indeksy:
            bloki = []
            for rodzaj, tekst in segmenty(dok["fragmenty"][i]):
                if rodzaj == "k":
                    bloki.append(["k", tekst])
                else:
                    bloki.append(["t", len(czesci)])
                    czesci.append(tekst)
            uklad[str(i)] = bloki
        if not czesci:
            pominiete.append(f"{dok_id}\tsame-liczby")
            continue
        klucz = f"{dok_id}#fragmenty"
        zadania.append({"id": klucz, "jezyk": dok["jezyk"], "znakow": sum(map(len, czesci)), "fragmenty": czesci})
        plan[klucz] = {"id": dok_id, "paczka": nr, "caly": False, "uklad": uklad}
    # Dokumenty bez żadnego przekładu (bieg zapisał je w bledy-NN.jsonl albo nie zdążył) —
    # całe, z treści, jaką plik ma dziś. Paczki 61–75 mają lustra 161–175 (druga_strona.py).
    for nr in range(61, 76):
        plik_paczki = KATALOG / "paczki" / f"paczka-{nr:02d}.jsonl"
        if not plik_paczki.exists():
            continue
        z_wynikiem = set(wczytaj_jsonl(KATALOG / "wyniki" / f"wynik-{nr:02d}.jsonl")) | set(
            wczytaj_jsonl(KATALOG / "wyniki" / f"wynik-{nr + 100:02d}.jsonl"))
        for dok_id, dok in wczytaj_jsonl(plik_paczki).items():
            klucz = f"{dok_id}#caly"
            if dok_id in z_wynikiem or klucz in plan:
                continue
            sciezka = pp.BIBLIOTEKA / mapa.get(dok_id, dok_id)
            if not sciezka.is_file():
                continue
            _, tresc = pp.tresc_i_metryczka(sciezka)
            fr = pp.fragmenty(tresc.rstrip())
            zadania.append({"id": klucz, "jezyk": dok["jezyk"], "znakow": sum(map(len, fr)), "fragmenty": fr})
            plan[klucz] = {"id": dok_id, "paczka": nr, "caly": True, "fragmenty_zrodla": fr}
    kosze: list[list[dict]] = [[] for _ in range(na)]
    obciazenie = [0] * na
    for z in sorted(zadania, key=lambda z: -z["znakow"]):
        i = obciazenie.index(min(obciazenie))
        kosze[i].append(z)
        obciazenie[i] += z["znakow"]
    for i, kosz in enumerate(kosze):
        with open(KATALOG / "paczki" / f"paczka-{od + i:02d}.jsonl", "w", encoding="utf-8") as f:
            for z in kosz:
                f.write(json.dumps(z, ensure_ascii=False) + "\n")
        for z in kosz:
            plan[z["id"]]["paczka_poprawek"] = od + i
    PLAN.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    (KATALOG / "POMINIETE-POPRAWKI.tsv").write_text("\n".join(pominiete) + "\n", encoding="utf-8")
    print(f"zadań: {len(zadania)} (całych dokumentów: {sum(p['caly'] for p in plan.values())}), "
          f"paczki {od:02d}–{od + na - 1:02d}, znaków {sum(obciazenie) / 1e6:.1f} mln, pominiętych {len(pominiete)}")


def scal() -> None:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    wyniki_poprawek: dict[str, dict] = {}
    for nr in sorted({p["paczka_poprawek"] for p in plan.values()}):
        wyniki_poprawek.update(wczytaj_jsonl(KATALOG / "wyniki" / f"wynik-{nr:02d}.jsonl"))
    na_paczke: dict[int, list[dict]] = defaultdict(list)
    brak = 0
    for klucz, p in plan.items():
        nowy = wyniki_poprawek.get(klucz)
        if not nowy:
            brak += 1
            continue
        if p["caly"]:
            zapis = {"id": p["id"], "jezyk": nowy["jezyk"], "model": nowy["model"],
                     "fragmenty_pl": nowy["fragmenty_pl"], "fragmenty_zrodla": p["fragmenty_zrodla"]}
        else:
            pierwotny = wczytaj_jsonl(KATALOG / "wyniki" / f"wynik-{p['paczka']:02d}.jsonl")[p["id"]]
            fragmenty_pl = list(pierwotny["fragmenty_pl"])
            for i, bloki in p["uklad"].items():
                fragmenty_pl[int(i)] = "\n".join(
                    tekst if rodzaj == "k" else nowy["fragmenty_pl"][tekst].strip() for rodzaj, tekst in bloki)
            zapis = {"id": p["id"], "jezyk": nowy["jezyk"], "model": nowy["model"], "fragmenty_pl": fragmenty_pl}
        na_paczke[p["paczka"]].append(zapis)
    for nr, zapisy in na_paczke.items():
        with open(KATALOG / "wyniki" / f"poprawki-{nr:02d}.jsonl", "a", encoding="utf-8") as f:
            f.writelines(json.dumps(z, ensure_ascii=False) + "\n" for z in zapisy)
    print(f"scalono {sum(map(len, na_paczke.values()))}, bez przekładu poprawki {brak}")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("polecenie", choices=["przygotuj", "scal"])
    a.add_argument("--od", type=int, default=51)
    a.add_argument("--na", type=int, default=15)
    arg = a.parse_args()
    if arg.polecenie == "przygotuj":
        przygotuj(arg.od, arg.na)
    else:
        scal()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Rekordy paczek, których w bibliotece nie ma, dopisane jako pliki `.txt`.

Naprawa 126 wzięła z paczek to, co dało się dopasować sygnaturą i datą; naprawa 130
pokazała, że odcisk treści nie zgadza się dla 741 836 rekordów, ale w większości są to
orzeczenia obecne w bibliotece, tylko inaczej zapisane (biblioteka niesie na początku
kartę portalu, paczka goły tekst wyroku).

Ten bieg rozstrzyga każdy rekord dwoma sprawdzeniami po kolei:

  1. **nazwa** — czy biblioteka ma plik o tej sygnaturze i dacie; jeśli tak, rekord nic
     nie dokłada (treść może się różnić zapisem, nie dokumentem),
  2. **odcisk treści** — czy ten sam wycinek treści już w bibliotece stoi (pod inną
     sygnaturą albo datą, bo metryki paczek bywają rozjechane).

Rekord, który nie przechodzi żadnego, jest materiałem, którego nie ma, i wchodzi do
biblioteki jako plik `.txt` z metryczką. Rekord bez czytelnej sygnatury dostaje nazwę
`bez-sygnatury_<data>_<odcisk>.txt` — tak jak interpretacje eureki weszły bez numeru
DanacoLex, bo nazwa pliku ma mówić prawdę o tym, co wiadomo.

    python-lex baza/naprawy/131_brakujace_z_paczek_do_biblioteki.py --na-sucho
    python-lex baza/naprawy/131_brakujace_z_paczek_do_biblioteki.py --wykonaj
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE

_spec = importlib.util.spec_from_file_location(
    "n126", KORZEN / "baza" / "naprawy" / "126_paczki_orzeczen_do_biblioteki.py")
n126 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(n126)
_spec2 = importlib.util.spec_from_file_location(
    "n130", KORZEN / "baza" / "naprawy" / "130_reszta_paczek_po_tresci.py")
n130 = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(n130)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka" / "orzeczenia"
REJESTR = ROBOCZE / "orzeczenia" / "PACZKI-DOPISANE-20260921.tsv"
PACZKI = n126.PACZKI
INSTANCJE = n126.INSTANCJE
# Rekord bez sygnatury bywa dwojaki. Sama teza redakcyjna (krótka, bez sentencji
# i uzasadnienia) należy do piśmiennictwa. Zapis „Tezy … Sentencja … Uzasadnienie"
# to pełne orzeczenie starej bazy podane w postaci tezowej — ono idzie do orzeczeń,
# bo treść ma, brakuje mu tylko sygnatury.
W_TEZA = re.compile(r"\s*Tez[ay]\b")
W_ORZECZENIE = re.compile(r"\b(Sentencja|Uzasadnienie|U Z A S A D N I E N I E)\b")
PROG_TEZY = 2000

_NAZWY: set[str] = set()
_ODCISKI: set[int] = set()
_WYKONAJ = False


def _przygotuj(nazwy: set[str], odciski: set[int], wykonaj: bool) -> None:
    global _NAZWY, _ODCISKI, _WYKONAJ
    _NAZWY, _ODCISKI, _WYKONAJ = nazwy, odciski, wykonaj


def klucze_nazw() -> set[str]:
    """„sygnatura|data" dla wszystkich plików gałęzi instancji, także bez numeru."""
    out: set[str] = set()
    for instancja in INSTANCJE:
        korzen = BIBLIOTEKA / instancja
        if not korzen.is_dir():
            continue
        for rok in os.scandir(korzen):
            if not rok.is_dir():
                continue
            for wpis in os.scandir(rok.path):
                trzon = wpis.name.removesuffix(".txt")
                czesci = trzon.rsplit("_", 2)
                if len(czesci) == 3 and czesci[2].isdigit():
                    syg, data = czesci[0], czesci[1]
                else:
                    syg, _, data = trzon.rpartition("_")
                if re.fullmatch(r"\d{4}-\d{2}-\d{2}", data or ""):
                    out.add(f"{n126.klucz_sygnatury(syg)}|{data}")
    return out


def przetworz(zadanie: tuple[str, str]) -> tuple[Counter, list[str]]:
    galaz, sciezka = zadanie
    czytnik = n126.CZYTNIKI[PACZKI[galaz]]
    liczby: Counter[str] = Counter()
    wiersze: list[str] = []
    for linia in n126._rekordy_pliku(Path(sciezka)):
        linia = linia.strip()
        if not linia:
            continue
        try:
            d = json.loads(linia)
        except json.JSONDecodeError:
            liczby["rekord-nieczytelny"] += 1
            continue
        syg, data, sad, rodzaj, teza, tekst = czytnik(d)
        tekst = (tekst or "").strip()
        if len(tekst) < 200:
            liczby["rekord-bez-tresci"] += 1
            continue
        ma_metryke = bool(syg) and n126.poprawna_sygnatura(syg) and bool(
            re.fullmatch(r"\d{4}-\d{2}-\d{2}", data or ""))
        if ma_metryke and f"{n126.klucz_sygnatury(syg)}|{data}" in _NAZWY:
            liczby["jest-po-nazwie"] += 1
            continue
        if n130.odciski_tekstu(tekst) & _ODCISKI:
            liczby["jest-po-tresci"] += 1
            continue
        # Materiał, którego biblioteka nie ma.
        odcisk = hashlib.blake2b(tekst[:2000].encode("utf-8"), digest_size=4).hexdigest()
        instancja = n126.instancja_z_sadu(sad, d.get("sad_typ") or "", galaz)
        rok = (data or "")[:4] if re.fullmatch(r"\d{4}-\d{2}-\d{2}", data or "") else "rok-nieustalony"
        katalog = BIBLIOTEKA / instancja / rok
        if (not ma_metryke and W_TEZA.match(tekst) and len(tekst) < PROG_TEZY
                and not W_ORZECZENIE.search(tekst)):
            # Rekord tezowy bez sygnatury: to teza, nie orzeczenie, więc nie staje
            # w gałęzi orzeczeń. Idzie do piśmiennictwa, wedle roku.
            katalog = KORZEN / "zrodla_biblioteka" / "pismiennictwo" / "tezy-bez-orzeczenia" / rok
            nazwa = f"teza_{data or 'bez-daty'}_{odcisk}.txt"
            czesci = ["Rodzaj: teza", f"Data: {data}", f"Źródło: {galaz}", "", "Teza:", tekst, ""]
            cel = katalog / nazwa
            if _WYKONAJ:
                katalog.mkdir(parents=True, exist_ok=True)
                cel.write_text("\n".join(czesci), encoding="utf-8")
            liczby["teza-bez-orzeczenia"] += 1
            wiersze.append(f"{galaz}\t{sciezka}\t\t{data}\t{cel}")
            continue
        if ma_metryke:
            trzon = re.sub(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż_.-]", "",
                           re.sub(r"[\s/]+", "_", syg.strip()))
            nazwa = f"{trzon}_{data}.txt"
            if (katalog / nazwa).exists():
                # Ta sama sygnatura i data przy innej treści: odcisk w nazwie zamiast
                # kolejnego numeru, bo licznik przy setkach rekordów się wyczerpuje.
                nazwa = f"{trzon}_{data}_{odcisk}.txt"
            liczby["dopisany"] += 1
        else:
            nazwa = f"bez-sygnatury_{data or 'bez-daty'}_{odcisk}.txt"
            liczby["dopisany-bez-sygnatury"] += 1
        czesci = [f"Sygnatura: {syg if ma_metryke else ''}", f"Sąd: {sad}",
                  f"Rodzaj: {rodzaj}", f"Data: {data}", "Gałąź: ", "DanacoLex: ",
                  f"Źródło: {galaz}", ""]
        if (teza or "").strip():
            czesci += ["Teza:", teza.strip(), ""]
        czesci += ["Treść:", tekst, ""]
        cel = katalog / nazwa
        if _WYKONAJ:
            katalog.mkdir(parents=True, exist_ok=True)
            cel = katalog / nazwa
            if cel.exists():
                cel = katalog / f"{nazwa[:-4]}-{odcisk}.txt"
            cel.write_text("\n".join(czesci), encoding="utf-8")
        wiersze.append(f"{galaz}\t{sciezka}\t{syg}\t{data}\t{cel}")
    return liczby, wiersze


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--paczka", action="append", choices=sorted(PACZKI))
    a.add_argument("--procesy", type=int, default=4)
    arg = a.parse_args()

    print("buduję klucze nazw biblioteki…")
    nazwy = klucze_nazw()
    print(f"  orzeczeń po nazwie: {len(nazwy)}")
    print("buduję odciski treści biblioteki…")
    odciski = n130.odciski_biblioteki()
    print(f"  odcisków: {len(odciski)}")

    zadania: list[tuple[str, str]] = []
    for galaz in (arg.paczka or sorted(PACZKI)):
        korzen = BIBLIOTEKA / galaz
        if not korzen.is_dir():
            continue
        for wzor in ("*.jsonl", "*.jsonl.zst"):
            zadania += [(galaz, str(p)) for p in sorted(korzen.rglob(wzor))]
    print(f"paczek: {len(zadania)}")

    liczby: Counter[str] = Counter()
    REJESTR.parent.mkdir(parents=True, exist_ok=True)
    with REJESTR.open("w", encoding="utf-8") as rejestr:
        rejestr.write("paczka\tplik_paczki\tsygnatura\tdata\tplik_biblioteki\n")
        with ProcessPoolExecutor(max_workers=arg.procesy, initializer=_przygotuj,
                                 initargs=(nazwy, odciski, arg.wykonaj)) as pula:
            for i, (czesc, wiersze) in enumerate(pula.map(przetworz, zadania), 1):
                liczby.update(czesc)
                rejestr.writelines(w + "\n" for w in wiersze)
                if i % 50 == 0 or i == len(zadania):
                    print(f"  {i}/{len(zadania)}; dopisanych "
                          f"{liczby['dopisany'] + liczby['dopisany-bez-sygnatury']}")

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:28} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

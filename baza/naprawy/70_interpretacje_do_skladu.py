#!/usr/bin/env python3
"""Interpretacje podatkowe do składu: jeden plik `.txt` na interpretację, ułożony wedle roku wydania.

Ustalenia Operatora z 19.09.2026:
  zrodla/interpretacje-podatkowe/<rok>/<sygnatura>_<data>_<DanacoLex>.txt
  w pliku: metryczka (Sygnatura, Organ, Data, Rodzaj, DanacoLex), pusty wiersz, `Treść:` i tekst
  źródłowego pliku `.txt` bez zmian. Brak pliku źródłowego → treść z bazy, oznaczona w wykazie.
Dopasowanie: plik `dokumenty/<rok>/<miesiąc>/<ID_INFORMACJI>.json.txt` ↔ `interpretacja.id_informacji`.
Podział: lista interpretacji wedle `nr`; połowa K/N to ciągły odcinek [⌈(K-1)·L/N⌉, ⌈K·L/N⌉) — części
rozłączne i bez luki. Plik tworzony wyłącznie (tryb `x`): istniejący
nie jest nadpisywany, bieg jest wznawialny, a dwie połowy mogą iść równolegle.

    python-lex baza/naprawy/70_interpretacje_do_skladu.py --probka 5 --cel /tmp/probka
    python-lex baza/naprawy/70_interpretacje_do_skladu.py --wykonaj --polowa 2/2 --wykaz wykaz.tsv
    python-lex baza/naprawy/70_interpretacje_do_skladu.py --sprawdz --polowa 2/2 --wykaz sprawdzian.tsv
"""
from __future__ import annotations

import argparse
import os
import random
import re
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "interpretacje-podatkowe"
DOKUMENTY = KORZEN / "zrodla" / "poza-baza" / "interpretacje" / "interpretacje-eureka" / "dokumenty"
PRZYROSTEK = ".json.txt"
RX_ZNAKI = re.compile(r"[^\w.-]+")
RX_BR = re.compile(r"\s*<br\s*/?>\s*", re.IGNORECASE)


def jednolinijkowo(t: str | None) -> str:
    return " ".join(RX_BR.sub("; ", t or "").split())


def wczytaj() -> tuple[list[tuple], dict[str, str]]:
    with psycopg.connect(DSN) as c:
        autorzy = dict(c.execute("""SELECT DISTINCT ON (kod) kod, nazwa FROM interpretacje_budowa.slownik_kodu
                                    WHERE dziedzina = 'AUTOR' ORDER BY kod, bieg DESC""").fetchall())
        wiersze = c.execute("""SELECT id, nr, id_informacji, sygnatura, data_wydania, rodzaj, autor_kody
                               FROM interpretacje_budowa.interpretacja ORDER BY nr""").fetchall()
    return wiersze, autorzy


def czesc(wiersze: list[tuple], polowa: str) -> list[tuple]:
    k, n = map(int, polowa.split("/"))
    if not 1 <= k <= n:
        raise SystemExit(f"--polowa {polowa}: oczekiwano K/N z 1 ≤ K ≤ N")
    dlugosc = len(wiersze)
    return wiersze[(dlugosc * (k - 1) + n - 1) // n: (dlugosc * k + n - 1) // n]


def pliki_zrodlowe() -> dict[str, Path]:
    return {p.name[: -len(PRZYROSTEK)]: p for p in DOKUMENTY.rglob(f"*{PRZYROSTEK}") if p.is_file()}


def sciezka(nr: int, syg: str | None, data) -> Path:
    rok = str(data.year) if data else "rok-nieustalony"
    sygn = RX_ZNAKI.sub("_", jednolinijkowo(syg) or "bez-sygnatury").strip("_")[:120] or "bez-sygnatury"
    return SKLAD / rok / f"{sygn}_{data.isoformat() if data else 'bez-daty'}_{nr}.txt"


def tresci_z_bazy(ids: list[int]) -> dict[int, str]:
    if not ids:
        return {}
    with psycopg.connect(DSN) as c:
        return dict(c.execute("""SELECT interpretacja_id, tresc FROM interpretacje_budowa.tresc
                                 WHERE interpretacja_id = ANY(%s) AND coalesce(tresc, '') <> ''""", (ids,)).fetchall())


def dokument(wiersz: tuple, autorzy: dict[str, str], tresc: str) -> str:
    _, nr, _, syg, data, rodzaj, autor_kody = wiersz
    organ = "; ".join(autorzy.get(k, k) for k in autor_kody or [])
    metryczka = [f"Sygnatura: {jednolinijkowo(syg)}", f"Organ: {organ}",
                 f"Data: {data.isoformat() if data else ''}"]
    if rodzaj:
        metryczka.append(f"Rodzaj: {jednolinijkowo(rodzaj)}")
    metryczka.append(f"DanacoLex: {nr}")
    tekst = "\n".join([*metryczka, "", "Treść:", tresc])
    return tekst if tekst.endswith("\n") else tekst + "\n"


def przygotuj(wiersze: list[tuple], zrodla: dict[str, Path]) -> tuple[dict[int, str], set[int]]:
    """Treść każdej interpretacji części: z pliku źródłowego, a gdy go brak — z bazy."""
    bez_pliku = [w[0] for w in wiersze if w[2] not in zrodla]
    z_bazy = tresci_z_bazy(bez_pliku)
    return z_bazy, set(bez_pliku)


def wykonaj(wiersze: list[tuple], autorzy: dict[str, str], cel: Path | None, wykaz: Path | None) -> Counter:
    zrodla = pliki_zrodlowe()
    z_bazy, bez_pliku = przygotuj(wiersze, zrodla)
    licznik: Counter = Counter()
    zapis = wykaz.open("a", encoding="utf-8") if wykaz else None
    for i, w in enumerate(wiersze, 1):
        iid, nr, id_inf = w[0], w[1], w[2]
        plik = sciezka(nr, w[3], w[4])
        if cel:
            plik = cel / plik.relative_to(SKLAD)
        if iid in bez_pliku:
            if iid not in z_bazy:
                licznik["brak-tresci"] += 1
                if zapis:
                    zapis.write(f"{nr}\t{id_inf}\t\tbrak-tresci\n")
                continue
            tresc, pochodzenie = z_bazy[iid], "baza"
        else:
            tresc, pochodzenie = zrodla[id_inf].read_bytes().decode("utf-8"), "plik"
        tekst = dokument(w, autorzy, tresc)
        plik.parent.mkdir(parents=True, exist_ok=True)
        try:
            with plik.open("x", encoding="utf-8") as f:
                f.write(tekst)
            stan = f"zapisany-{pochodzenie}"
        except FileExistsError:
            stan = "juz-byl-zgodny" if plik.read_bytes() == tekst.encode("utf-8") else "juz-byl-rozny"
        licznik[stan] += 1
        if zapis:
            zapis.write(f"{nr}\t{id_inf}\t{plik.relative_to(cel) if cel else plik.relative_to(KORZEN)}\t{stan}\n")
        if i % 5000 == 0:
            print(f"  … {i}/{len(wiersze)} {dict(licznik)}", flush=True)
    if zapis:
        zapis.close()
    return licznik


def sprawdz(wiersze: list[tuple], wszystkie: list[tuple], autorzy: dict[str, str], wykaz: Path | None) -> Counter:
    """Każdy plik części istnieje i ma dokładnie oczekiwaną treść; w składzie nie ma plików spoza listy."""
    zrodla = pliki_zrodlowe()
    z_bazy, bez_pliku = przygotuj(wiersze, zrodla)
    licznik: Counter = Counter()
    zapis = wykaz.open("w", encoding="utf-8") if wykaz else None
    for w in wiersze:
        plik = sciezka(w[1], w[3], w[4])
        if w[0] in bez_pliku:
            tresc = z_bazy.get(w[0])
            if tresc is None:
                licznik["brak-tresci"] += 1
                continue
        else:
            tresc = zrodla[w[2]].read_bytes().decode("utf-8")
        if not plik.exists():
            stan = "brak-pliku"
        elif plik.read_bytes() != dokument(w, autorzy, tresc).encode("utf-8"):
            stan = "tresc-rozna"
        else:
            stan = "zgodny"
        licznik[stan] += 1
        if zapis and stan != "zgodny":
            zapis.write(f"{w[1]}\t{w[2]}\t{plik.relative_to(KORZEN)}\t{stan}\n")
    oczekiwane = {sciezka(w[1], w[3], w[4]) for w in wszystkie}
    for p in SKLAD.rglob("*") if SKLAD.exists() else []:
        if p.is_file() and p not in oczekiwane:
            licznik["plik-spoza-listy"] += 1
            if zapis:
                zapis.write(f"\t\t{p.relative_to(KORZEN)}\tplik-spoza-listy\n")
    if zapis:
        zapis.close()
    return licznik


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--probka", type=int, help="N losowych interpretacji do katalogu --cel")
    g.add_argument("--wykonaj", action="store_true")
    g.add_argument("--sprawdz", action="store_true", help="porównanie składu z oczekiwaną treścią")
    a.add_argument("--polowa", default="1/1", help="K/N — K-ta z N części listy wedle nr (np. 2/2)")
    a.add_argument("--cel", type=Path, help="katalog próbki (poza składem)")
    a.add_argument("--wykaz", type=Path, help="TSV nr → plik → stan")
    w = a.parse_args()
    wszystkie, autorzy = wczytaj()
    wiersze = czesc(wszystkie, w.polowa)
    print(f"interpretacji: {len(wszystkie)}; część {w.polowa}: {len(wiersze)} "
          f"(nr {wiersze[0][1]}–{wiersze[-1][1]})", flush=True)
    if w.probka:
        if not w.cel:
            raise SystemExit("--probka wymaga --cel poza składem")
        wynik = wykonaj(random.Random(19).sample(wiersze, w.probka), autorzy, w.cel, w.wykaz)
    elif w.sprawdz:
        wynik = sprawdz(wiersze, wszystkie, autorzy, w.wykaz)
    else:
        wynik = wykonaj(wiersze, autorzy, None, w.wykaz)
    print(dict(wynik))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

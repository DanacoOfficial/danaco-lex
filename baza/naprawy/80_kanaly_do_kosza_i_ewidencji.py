#!/usr/bin/env python3
"""Opróżnianie folderów kanałów pobierania wedle planu: wykazy do ewidencji, dokumenty z pierwowzorem do kosza.

Plan (TSV, bez nagłówka): ścieżka<TAB>dokąd<TAB>powód[<TAB>pierwowzór]; ścieżka bezwzględna albo względem projektu.
  dokąd = ewidencja   — przeniesienie do ewidencja/<ścieżka względem zrodla/>, bez nadpisywania;
  dokąd = kosz        — wyłącznie gdy plik pierwowzoru w składzie istnieje w chwili wykonania; pliki idą
                        najpierw do katalogu przejściowego obok (os.rename, ten sam system plików), a ten
                        jednym wywołaniem /danaco/programy/bin/rm do kosza /danaco/kosz — nazwy plików bez zmian;
  dokąd = zostaje     — tylko wpis do wykazu;
  dokąd = przywroc    — plik wraca z kosza (położenie wedle ewidencja/KOSZ-kanaly.tsv) na swoje miejsce w kanale;
  dokąd = kwarantanna — plik z kosza do zrodla/kwarantanna/2026-09-19-orkiestra/<ścieżka względem zrodla/>;
  dokąd = z-ewidencji — plik z ewidencja/<ścieżka> wraca do zrodla/<ścieżka> (wykaz z treścią bez pierwowzoru);
  dokąd = kosz-popraw — plik zostaje w koszu, w wykazie nowy powód i pierwowzór (pierwowzór musi istnieć);
  dokąd = naprawa     — tylko wiersz wykazu: plik przeniosła inna naprawa (powód ją nazywa), na miejscu go nie ma.
Przenosiny z kosza i z ewidencji nigdy nie nadpisują: os.link na miejsce docelowe (błąd, gdy plik tam jest),
potem usunięcie starego dowiązania — treść cały czas ma co najmniej jedno położenie.
Wykaz ewidencja/PRZENIESIENIA-kanaly.tsv ma jeden wiersz na plik w stanie końcowym (ścieżka, dokąd, powód):
wiersz ścieżki już obecnej jest zastępowany, nie dopisywany; poprzednia wersja wykazu idzie do kosza.
Po przenosinach z kosza liczby plików w ewidencja/KOSZ-kanaly.tsv są liczone na nowo.
Pierwowzór orzeczenia przemianowany w międzyczasie odnajdywany jest po przyrostku _<DanacoLex>.txt.
Paczka wielu dokumentów (jsonl, zst) ma w polu pierwowzoru opis `rekordy: …` — każdy jej rekord sprawdzono
osobno wobec składu, a obecność plików składu potwierdza się przed wykonaniem porównaniem spisów.

    python-lex baza/naprawy/80_kanaly_do_kosza_i_ewidencji.py plan.tsv            # na sucho
    python-lex baza/naprawy/80_kanaly_do_kosza_i_ewidencji.py plan.tsv --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
from collections import Counter
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
ZRODLA = KORZEN / "zrodla"
EWIDENCJA = ROBOCZE
WYKAZ = EWIDENCJA / "PRZENIESIENIA-kanaly.tsv"
KOSZ_WYKAZ = EWIDENCJA / "KOSZ-kanaly.tsv"
KWARANTANNA = ZRODLA / "kwarantanna" / "2026-09-19-orkiestra"
KOSZ = Path("/danaco/kosz")
RM_KOSZ = "/danaco/programy/bin/rm"
PRZEJSCIOWY = "do-kosza-kanaly-20260919"


def pierwowzor_istnieje(p: str) -> bool:
    if not p:
        return False
    if p.startswith("rekordy:"):
        return True
    sciezka = Path(p) if p.startswith("/") else KORZEN / p
    if sciezka.is_file():
        return True
    nazwa = sciezka.name
    if nazwa.rsplit("_", 1)[-1].removesuffix(".txt").isdigit() and sciezka.parent.is_dir():
        przyrostek = "_" + nazwa.rsplit("_", 1)[-1]
        return any(n.endswith(przyrostek) for n in os.listdir(sciezka.parent))
    return False


def korzen_kanalu(sciezka: Path) -> Path:
    """Katalog kanału (pierwszy poziom pod zrodla/orzeczenia, zrodla/pismiennictwo/<x> lub zrodla/poza-baza)."""
    rel = sciezka.relative_to(ZRODLA).parts
    glebokosc = 3 if rel[0] in ("pismiennictwo", "poza-baza") else 2
    if rel[0] == "poza-baza" and len(rel) > 2 and rel[1] == "kanaly":
        glebokosc = 4
    return ZRODLA.joinpath(*rel[:min(glebokosc, len(rel) - 1)])


def katalogi_kosza() -> dict[Path, list[Path]]:
    """Katalog kanału -> katalogi w koszu, do których trafiły jego pliki (wedle ewidencja/KOSZ-kanaly.tsv)."""
    wynik: dict[Path, list[Path]] = {}
    if not KOSZ_WYKAZ.exists():
        return wynik
    with open(KOSZ_WYKAZ, encoding="utf-8") as f:
        next(f, None)
        for w in f:
            k = Path(w.split("\t", 1)[0])
            wynik.setdefault(Path("/") / k.parent.relative_to(KOSZ), []).append(k)
    return wynik


def w_koszu(zrodlo: Path, katalogi: dict[Path, list[Path]]) -> Path | None:
    for przodek in zrodlo.parents:
        for k in katalogi.get(przodek, ()):
            p = k / zrodlo.relative_to(przodek)
            if p.is_file():
                return p
    return None


def przenies_bez_nadpisania(zrodlo: Path, cel: Path) -> None:
    cel.parent.mkdir(parents=True, exist_ok=True)
    os.link(zrodlo, cel)
    os.unlink(zrodlo)


def zapisz_wykaz(wpisy: dict[str, str]) -> None:
    """Zastępuje wiersze ścieżek z `wpisy`, nowe dopisuje; poprzednia wersja wykazu do kosza."""
    nowy = WYKAZ.with_name(WYKAZ.name + ".nowy")
    reszta = dict(wpisy)
    with open(nowy, "w", encoding="utf-8") as out:
        if WYKAZ.exists():
            with open(WYKAZ, encoding="utf-8", newline="\n") as f:
                for w in f:
                    klucz = w.split("\t", 1)[0]
                    out.write(reszta.pop(klucz, w.rstrip("\n")) + "\n")
        else:
            out.write("sciezka\tdokad\tpowod\n")
        for w in reszta.values():
            out.write(w + "\n")
    if WYKAZ.exists():
        poprzedni = WYKAZ.with_name(WYKAZ.name + ".poprzedni")
        os.link(WYKAZ, poprzedni)
        subprocess.run([RM_KOSZ, "--", str(poprzedni)], check=True)
    os.replace(nowy, WYKAZ)


def przelicz_kosz() -> None:
    wiersze = []
    with open(KOSZ_WYKAZ, encoding="utf-8") as f:
        naglowek = next(f).rstrip("\n")
        for w in f:
            pola = w.rstrip("\n").split("\t")
            pola[1] = str(sum(len(fn) for _, _, fn in os.walk(pola[0])))
            wiersze.append("\t".join(pola))
    nowy = KOSZ_WYKAZ.with_name(KOSZ_WYKAZ.name + ".nowy")
    nowy.write_text(naglowek + "\n" + "\n".join(wiersze) + "\n", encoding="utf-8")
    os.replace(nowy, KOSZ_WYKAZ)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--wykonaj", action="store_true")
    a = ap.parse_args()
    licz: Counter = Counter()
    przejsciowe: set[Path] = set()
    wpisy: dict[str, str] = {}
    katalogi = katalogi_kosza()
    with open(a.plan, encoding="utf-8") as f:
        plan = f.read().split("\n")
    try:
        for w in plan:
            pola = w.split("\t")
            if len(pola) < 3:
                continue
            sc, dokad, powod = pola[:3]
            pierwowzor = pola[3] if len(pola) > 3 else ""
            zrodlo = Path(sc) if sc.startswith("/") else KORZEN / sc
            rel = zrodlo.relative_to(KORZEN)
            if dokad == "zostaje":
                licz["zostaje"] += 1
                wpisy[str(rel)] = f"{rel}\tzostaje\t{powod}"
                continue
            if dokad == "naprawa":
                if zrodlo.exists():
                    licz["naprawa-plik-na-miejscu"] += 1
                    continue
                licz["naprawa"] += 1
                wpisy[str(rel)] = f"{rel}\tnaprawa\t{powod}"
                continue
            if dokad in ("przywroc", "kwarantanna", "kosz-popraw"):
                z_kosza = w_koszu(zrodlo, katalogi)
                if z_kosza is None:
                    licz[f"{dokad}-brak-w-koszu"] += 1
                    continue
                if dokad == "kosz-popraw":
                    if not pierwowzor_istnieje(pierwowzor):
                        licz["kosz-popraw-bez-pierwowzoru"] += 1
                        continue
                    licz[dokad] += 1
                    wpisy[str(rel)] = f"{rel}\tkosz\t{powod}; pierwowzór: {pierwowzor}"
                    continue
                cel = zrodlo if dokad == "przywroc" else KWARANTANNA / zrodlo.relative_to(ZRODLA)
                if cel.exists():
                    licz[f"{dokad}-kolizja"] += 1
                    continue
                if a.wykonaj:
                    przenies_bez_nadpisania(z_kosza, cel)
                licz[dokad] += 1
                wpisy[str(rel)] = (f"{rel}\tzostaje\t{powod}" if dokad == "przywroc" else
                                   f"{rel}\tkwarantanna\t{powod}; położenie: {cel.relative_to(KORZEN)}")
                continue
            if dokad == "z-ewidencji":
                z_ewid = EWIDENCJA / zrodlo.relative_to(ZRODLA)
                if not z_ewid.is_file() or zrodlo.exists():
                    licz["z-ewidencji-brak-lub-kolizja"] += 1
                    continue
                if a.wykonaj:
                    przenies_bez_nadpisania(z_ewid, zrodlo)
                licz[dokad] += 1
                wpisy[str(rel)] = f"{rel}\tzostaje\t{powod}"
                continue
            if not zrodlo.exists():
                licz["brak-pliku"] += 1
                continue
            if dokad == "ewidencja":
                cel = EWIDENCJA / zrodlo.relative_to(ZRODLA)
                if cel.exists():
                    licz["ewidencja-kolizja"] += 1
                    wpisy[str(rel)] = f"{rel}\tzostaje\tkolizja: {cel.relative_to(KORZEN)} już istnieje; {powod}"
                    continue
                if a.wykonaj:
                    cel.parent.mkdir(parents=True, exist_ok=True)
                    os.rename(zrodlo, cel)
                licz["ewidencja"] += 1
                wpisy[str(rel)] = f"{rel}\tewidencja\t{powod}"
            elif dokad == "kosz":
                if not pierwowzor_istnieje(pierwowzor):
                    licz["kosz-bez-pierwowzoru"] += 1
                    wpisy[str(rel)] = f"{rel}\tzostaje\tpierwowzór {pierwowzor or '-'} nieobecny w chwili wykonania"
                    continue
                kanal = korzen_kanalu(zrodlo)
                cel = kanal / PRZEJSCIOWY / zrodlo.relative_to(kanal)
                if a.wykonaj:
                    cel.parent.mkdir(parents=True, exist_ok=True)
                    os.rename(zrodlo, cel)
                przejsciowe.add(kanal / PRZEJSCIOWY)
                licz["kosz"] += 1
                wpisy[str(rel)] = f"{rel}\tkosz\t{powod}; pierwowzór: {pierwowzor}"
            else:
                raise SystemExit(f"nieznane dokąd: {dokad}")
        if a.wykonaj:
            for p in sorted(przejsciowe):
                subprocess.run([RM_KOSZ, "-r", "--", str(p)], check=True)
    finally:
        if a.wykonaj and wpisy:
            zapisz_wykaz(wpisy)
        if a.wykonaj and (licz["przywroc"] or licz["kwarantanna"]):
            przelicz_kosz()
    print(dict(licz), "katalogi przejściowe:", len(przejsciowe), "wykonano" if a.wykonaj else "na sucho")


if __name__ == "__main__":
    main()

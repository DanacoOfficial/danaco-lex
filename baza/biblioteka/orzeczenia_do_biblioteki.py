#!/usr/bin/env python3
"""Orzeczenia do składu: jeden plik `.txt` na orzeczenie, ułożony wedle instancji i roku.

Ustalenia Operatora z 19.09.2026:
  zrodla_biblioteka/orzeczenia/<instancja>/<rok>/<sygnatura>_<data>_<DanacoLex>.txt
  w pliku: metryczka, `Teza:` (tezy redakcyjne i fragmenty uzasadnień), `Autoteza:`, pod każdą wiersz
  `Przepis:` (artykuł i pełna nazwa aktu, gdy przepis rozpoznany; inaczej zapis źródła), na końcu `Treść:`.
  Jedna pozycja w sekcji — sama treść; kilka — numeracja 1, 2, 3. Dublet nie dostaje pliku: jego tezy
  trafiają do pliku orzeczenia głównego (bez powtórzeń). Autoteza z flagą `wyciek-generatora` (naprawa 87)
  nie jest tezą i do pliku nie wchodzi; tak samo autoteza wstrzymana (`do_publikacji = false`: błąd formatu
  odpowiedzi modelu, gałąź prawa bez zakotwiczenia).
Plik już istniejący nie jest nadpisywany, więc bieg jest wznawialny.

    python-lex baza/naprawy/68_orzeczenia_do_skladu.py --probka 5 --cel /tmp/probka
    python-lex baza/naprawy/68_orzeczenia_do_skladu.py --wykonaj --procesy 8 [--czesc 1/4]
    python-lex baza/biblioteka/orzeczenia_do_biblioteki.py --nr 2872630   # po zdjęciu wadliwego pliku
    python-lex baza/biblioteka/orzeczenia_do_biblioteki.py --przebuduj LISTA --zdjete 2026-09-21-powod
      # LISTA: numery orzeczeń (także dubletów — liczy się orzeczenie główne); stary plik do
      # <katalog biegów>/zdjete/<nazwa>/<instancja>/<rok>/, nowy z bazy
"""
from __future__ import annotations

import argparse
import importlib.util
import multiprocessing as mp
import os
import random
import re
from collections import defaultdict
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
_miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(_miejsca)
SKLAD = KORZEN / "zrodla_biblioteka" / "orzeczenia"
PARTIA = 2000
INSTANCJE = {
    "SN": ("sad-najwyzszy", "Sąd Najwyższy"),
    "NSA": ("naczelny-sad-administracyjny", "Naczelny Sąd Administracyjny"),
    "WSA": ("wojewodzkie-sady-administracyjne", "Wojewódzki sąd administracyjny"),
    "SA": ("sady-apelacyjne", "Sąd apelacyjny"),
    "SO": ("sady-okregowe", "Sąd okręgowy"),
    "SR": ("sady-rejonowe", "Sąd rejonowy"),
    "powszechny": ("sady-powszechne-szczebel-nieustalony", "Sąd powszechny"),
    "TK": ("trybunal-konstytucyjny", "Trybunał Konstytucyjny"),
    "KIO": ("krajowa-izba-odwolawcza", "Krajowa Izba Odwoławcza"),
    "TSUE": ("trybunal-sprawiedliwosci-ue", "Trybunał Sprawiedliwości Unii Europejskiej"),
    "ETPCz": ("europejski-trybunal-praw-czlowieka", "Europejski Trybunał Praw Człowieka"),
    "inny": ("inne-organy", "Inny organ"),
}
RX_ZNAKI = re.compile(r"[^\w.-]+")
RX_LAMANIE = re.compile(r"\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]")

SADY: dict[int, str] = {}
NORMY: dict[tuple[str, int], list[str]] = {}
DUBLETY: dict[int, list[int]] = defaultdict(list)


def wczytaj_slowniki() -> None:
    with psycopg.connect(DSN) as c:
        SADY.update(c.execute("SELECT id, nazwa FROM wspolne.sad").fetchall())
        for nr, glowny in c.execute("SELECT nr, duplikat_do FROM orzecznictwo.orzeczenie WHERE duplikat_do IS NOT NULL"):
            DUBLETY[glowny].append(nr)
        bieg = c.execute("SELECT max(bieg) FROM pismiennictwo.norma_tezy").fetchone()[0]
        for teza_id, autoteza_id, tekst, ozn, dop, tytul in c.execute("""
                SELECT nt.teza_id, nt.autoteza_id, nt.norma_tekst, jj.oznaczenie, j.dopisek, a.tytul
                FROM pismiennictwo.norma_tezy nt
                LEFT JOIN pismiennictwo.norma_tezy_jednostka j ON j.norma_tezy_id = nt.id
                LEFT JOIN akty.jednostka jj ON jj.id = j.jednostka_id
                LEFT JOIN akty.akt a ON a.eli = j.eli
                WHERE nt.bieg = %s ORDER BY nt.id, j.id""", (bieg,)):
            klucz = ("T", teza_id) if teza_id else ("A", autoteza_id)
            wpis = f"{ozn}{' ' + dop if dop else ''} — {tytul.rstrip('.')}" if tytul and ozn else tekst
            if wpis and wpis not in NORMY.setdefault(klucz, []):
                NORMY[klucz].append(wpis)


def jednolinijkowo(t: str) -> str:
    return " ".join((t or "").split())


def bez_lamania(t: str) -> str:
    """Wiersz `Przepis:` bez złamań (tytuł aktu w bazie bywa wielowierszowy); pozostałe białe znaki bez zmian,
    by bieg odtwarzał co do znaku pliki już zapisane."""
    return RX_LAMANIE.sub(" ", t)


def sekcja(nazwa: str, pozycje: list[tuple[tuple[str, int], str]]) -> list[str]:
    if not pozycje:
        return []
    wiersze = [f"{nazwa}:"]
    wiele = len(pozycje) > 1
    for i, (klucz, tekst) in enumerate(pozycje, 1):
        wiersze.append(f"{i}. {jednolinijkowo(tekst)}" if wiele else jednolinijkowo(tekst))
        wiersze += [("   " if wiele else "") + f"Przepis: {bez_lamania(p)}" for p in NORMY.get(klucz, [])]
    return [*wiersze, ""]


def sciezka(nr: int, syg: str | None, data, organ: str | None) -> Path:
    katalog, _ = INSTANCJE.get(organ or "inny", INSTANCJE["inny"])
    rok = str(data.year) if data else "rok-nieustalony"
    sygn = RX_ZNAKI.sub("_", syg or "bez-sygnatury").strip("_")[:120] or "bez-sygnatury"
    return SKLAD / katalog / rok / f"{sygn}_{data.isoformat() if data else 'bez-daty'}_{nr}.txt"


def partia(nry: list[int], cel: Path | None = None) -> list[tuple[int, str, int]]:
    wynik = []
    wszystkie = nry + [d for n in nry for d in DUBLETY.get(n, [])]
    glowny = {n: n for n in nry} | {d: n for n in nry for d in DUBLETY.get(n, [])}
    with psycopg.connect(DSN) as c:
        orz = c.execute("""SELECT nr, sygnatura, data_orzeczenia, organ, sad_id, rodzaj, galaz, tresc
                           FROM orzecznictwo.orzeczenie WHERE nr = ANY(%s) ORDER BY nr""", (nry,)).fetchall()
        tezy, auto = defaultdict(list), defaultdict(list)
        for tid, onr, poch, tekst in c.execute("""SELECT id, orzeczenie_nr, pochodzenie, teza FROM pismiennictwo.teza
                                                  WHERE orzeczenie_nr = ANY(%s) AND duplikat_do IS NULL
                                                    AND NOT ('wyciek-generatora' = ANY(flagi)) ORDER BY id""",
                                               (wszystkie,)):
            (auto if poch.startswith("autoteza") else tezy)[glowny[onr]].append((("T", tid), tekst))
        for aid, onr, tekst in c.execute("""SELECT id, orzeczenie_nr, teza FROM pismiennictwo.autoteza
                                            WHERE orzeczenie_nr = ANY(%s) AND do_publikacji
                                            ORDER BY orzeczenie_nr, pozycja""", (wszystkie,)):
            auto[glowny[onr]].insert(0, (("A", aid), tekst))
    for nr, syg, data, organ, sad_id, rodzaj, galaz, tresc in orz:
        plik = sciezka(nr, syg, data, organ)
        if cel:
            plik = cel / plik.relative_to(SKLAD)
        if plik.exists():
            continue
        widziane: set[str] = set()
        sekcje = []
        for nazwa, lista in (("Teza", tezy[nr]), ("Autoteza", auto[nr])):
            unikalne = []
            for klucz, tekst in lista:
                k = jednolinijkowo(tekst)
                if k and k not in widziane:
                    widziane.add(k)
                    unikalne.append((klucz, tekst))
            sekcje += sekcja(nazwa, unikalne)
        sad = SADY.get(sad_id) or INSTANCJE.get(organ or "inny", INSTANCJE["inny"])[1]
        tekst = "\n".join([f"Sygnatura: {syg or ''}", f"Sąd: {sad}", f"Rodzaj: {rodzaj or ''}",
                           f"Data: {data.isoformat() if data else ''}", f"Gałąź: {galaz or ''}", f"DanacoLex: {nr}", "",
                           *sekcje, "Treść:", (tresc or "").strip()]) + "\n"
        plik.parent.mkdir(parents=True, exist_ok=True)
        plik.write_text(tekst, encoding="utf-8")
        wynik.append((nr, str(plik.relative_to(cel) if cel else plik.relative_to(KORZEN)), len(tekst)))
    return wynik


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--probka", type=int)
    g.add_argument("--wykonaj", action="store_true")
    g.add_argument("--nr", type=int, nargs="+", help="tylko wskazane orzeczenia (np. po zdjęciu wadliwego pliku)")
    g.add_argument("--przebuduj", type=Path, help="plik z numerami orzeczeń, których pliki trzeba zbudować od nowa")
    a.add_argument("--zdjete", help="nazwa katalogu na poprzednią postać plików, w katalogu biegów (z --przebuduj)")
    a.add_argument("--cel", type=Path, help="katalog próbki (poza składem)")
    a.add_argument("--procesy", type=int, default=8)
    a.add_argument("--wykaz", type=Path, help="TSV nr → plik, dopisywany w trakcie biegu")
    a.add_argument("--czesc", help="K/N — tylko K-ta z N rozłącznych części (partie co N-ta), do pracy równoległej")
    w = a.parse_args()
    wczytaj_slowniki()
    with psycopg.connect(DSN) as c:
        nry = [r[0] for r in c.execute("SELECT nr FROM orzecznictwo.orzeczenie WHERE duplikat_do IS NULL ORDER BY nr")]
    print(f"orzeczeń bez dubletów: {len(nry)}; dubletów dołączanych: {sum(map(len, DUBLETY.values()))}", flush=True)
    if w.probka:
        for nr, plik, znakow in partia(random.Random(19).sample(nry, w.probka), w.cel):
            print(nr, plik, znakow)
        return 0
    if w.przebuduj:
        if not w.zdjete:
            raise SystemExit("--przebuduj wymaga --zdjete")
        glowny = {d: g for g, ds in DUBLETY.items() for d in ds}
        wejscie = {int(x) for x in w.przebuduj.read_text(encoding="utf-8").split()}
        zadane = {glowny.get(n, n) for n in wejscie}
        # Zdjęty plik nie zostaje w bibliotece — biblioteka ma siedem gałęzi i nic poza
        # nimi. Poprzednia postać pliku idzie do katalogu biegów (baza/miejsca.py).
        cel_kw = _miejsca.roboczy("zdjete") / w.zdjete
        with psycopg.connect(DSN) as c:
            # Pliki schodzą do katalogu zdjętych i dla orzeczeń głównych (plik powstaje od nowa), i dla tych z wejścia,
            # które są teraz dubletami (dublet nie ma pliku — jego tezy idą do pliku głównego).
            wszystkie = c.execute("SELECT nr, sygnatura, data_orzeczenia, organ, duplikat_do FROM orzecznictwo.orzeczenie"
                                  " WHERE nr = ANY(%s)", (sorted(zadane | wejscie),)).fetchall()
        wiersze = [r[:4] for r in wszystkie if r[4] is None and r[0] in zadane]
        przeniesione = 0
        # Stary plik szukany po numerze DanacoLex w katalogu instancji i roku — nazwa mogła się zmienić
        # (nowa sygnatura w bazie). Numer, którego tam nie ma, szukany we wszystkich latach tej instancji —
        # naprawa 115 poprawiła też datę (rok), więc stary plik mógł zostać w katalogu innego roku.
        katalogi = defaultdict(set)
        for nr, syg, data, organ, _ in wszystkie:
            katalogi[sciezka(nr, syg, data, organ).parent].add(nr)
        do_przeniesienia, znalezione = [], set()
        for katalog, szukane in katalogi.items():
            if katalog.is_dir():
                for wpis in os.scandir(katalog):
                    nr_pliku = wpis.name.rsplit("_", 1)[-1].removesuffix(".txt")
                    if nr_pliku.isdigit() and int(nr_pliku) in szukane:
                        do_przeniesienia.append(Path(wpis.path))
                        znalezione.add(int(nr_pliku))
        brakujace = defaultdict(set)
        for katalog, szukane in katalogi.items():
            if szukane - znalezione:
                brakujace[katalog.parent] |= szukane - znalezione
        juz = set(do_przeniesienia)
        for instancja, szukane in brakujace.items():
            if instancja.is_dir():
                for rok in (r for r in os.scandir(instancja) if r.is_dir()):
                    for wpis in os.scandir(rok.path):
                        nr_pliku = wpis.name.rsplit("_", 1)[-1].removesuffix(".txt")
                        if nr_pliku.isdigit() and int(nr_pliku) in szukane and Path(wpis.path) not in juz:
                            do_przeniesienia.append(Path(wpis.path))
        for plik in do_przeniesienia:
            stary = cel_kw / plik.relative_to(SKLAD)
            stary.parent.mkdir(parents=True, exist_ok=True)
            if not stary.exists():
                os.rename(plik, stary)
                przeniesione += 1
        print(f"orzeczeń głównych: {len(wiersze)} z {len(zadane)} zadanych; starych plików zdjętych: {przeniesione}",
              flush=True)
        nowe = [r[0] for r in wiersze]
        partie = [nowe[i:i + PARTIA] for i in range(0, len(nowe), PARTIA)]
        zapisano = 0
        with mp.get_context("fork").Pool(w.procesy) as pula:
            for wynik in pula.imap_unordered(partia, partie):
                zapisano += len(wynik)
        print(f"zapisano plików: {zapisano}")
        return 0
    if w.nr:
        glowne = set(nry)
        if odrzucone := [n for n in w.nr if n not in glowne]:
            print(f"pominięte (dublet albo brak w bazie): {odrzucone}", flush=True)
        for nr, plik, znakow in partia([n for n in w.nr if n in glowne], w.cel):
            print(nr, plik, znakow)
        return 0
    partie = [nry[i:i + PARTIA] for i in range(0, len(nry), PARTIA)]
    if w.czesc:
        k, n = map(int, w.czesc.split("/"))
        partie = partie[k - 1::n]
    zapisano = 0
    wykaz = w.wykaz.open("a", encoding="utf-8") if w.wykaz else None
    with mp.get_context("fork").Pool(w.procesy) as pula:
        for k, wynik in enumerate(pula.imap_unordered(partia, partie), 1):
            zapisano += len(wynik)
            if wykaz:
                wykaz.writelines(f"{nr}\t{p}\t{z}\n" for nr, p, z in wynik)
            if k % 50 == 0:
                print(f"  … partii {k}/{len(partie)}, plików {zapisano}", flush=True)
    print(f"zapisano plików: {zapisano}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

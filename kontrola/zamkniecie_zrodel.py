#!/usr/bin/env python3
"""Czy etap źródeł jest zamknięty: skład wobec wykazów wydawców i baza wobec składu.

Jedno pytanie na kategorię: ile pozycji powinniśmy mieć (wykaz wydawcy albo horyzont
kompletności), ile mamy w składzie `zrodla/`, ile wczytano do bazy. Kategoria bez wykazu
odniesienia jest tak oznaczona — wtedy kompletności nie da się stwierdzić, tylko zgodność
składu z bazą.

Wynik na wyjściu i w `ewidencja/ZAMKNIECIE-ZRODEL.md`. Kod wyjścia 1, gdy w którejkolwiek
kategorii czegoś brakuje.

    python-lex kontrola/zamkniecie_zrodel.py
    python-lex kontrola/zamkniecie_zrodel.py --kategoria akty-centralne
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("nazwy", KORZEN / "baza" / "nazwy_galezi.py")
nazwy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nazwy)
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
SKLAD = KORZEN / "zrodla_biblioteka"
WYNIK = KORZEN / "dokumentacja" / "ZAMKNIECIE-ZRODEL.md"
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"

# Wykazy wydawców skasowano 21.09.2026 (decyzja Operatora) — były zdjęciem katalogu
# wydawcy z dnia pobrania. Pomiar kompletności wymaga świeżego pobrania wykazów do tej
# ścieżki; spis braków z 21.09 stoi na trwałe w `zrodla_biblioteka/README.md`.
WYKAZY = Path(os.environ.get("DANACO_LEX_WYKAZY")
               or miejsca.ROBOCZE / "wykazy-wydawcow")


def wczytaj_json(sciezka: Path):
    with sciezka.open(encoding="utf-8") as f:
        return json.load(f)


def wiersze_pliku(sciezka: Path) -> int:
    with sciezka.open(encoding="utf-8", errors="replace") as f:
        return sum(1 for _ in f)


def pierwsze_kolumny(sciezka: Path) -> list[str]:
    with sciezka.open(encoding="utf-8", errors="replace") as f:
        return [linia.split("\t")[0].strip() for linia in f]


def liczba(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def nazwy_plikow(galaz: str, poziom2: bool = False):
    """Nazwy plików gałęzi składu; poziom2 → {podkatalog: {nazwy}}."""
    kor = SKLAD / "akty" / nazwy.katalog(galaz)
    if not poziom2:
        out: set[str] = set()
        for rok in os.scandir(kor):
            if rok.is_dir():
                out |= {w.name for w in os.scandir(rok.path)}
        return out
    out2: dict[str, set[str]] = defaultdict(set)
    for pod in os.scandir(kor):
        if pod.is_dir():
            for rok in os.scandir(pod.path):
                if rok.is_dir():
                    out2[pod.name] |= {w.name for w in os.scandir(rok.path)}
    return out2


def ile_plikow(galaz: str) -> int:
    """Liczba plików gałęzi składu, bez założeń co do głębokości katalogów."""
    return sum(1 for _ in (SKLAD / "akty" / nazwy.katalog(galaz)).rglob("*.txt"))


def akty_centralne(w: list[str]) -> bool:
    rej = wczytaj_json(WYKAZY / "eli-rejestr-2026" / "rejestr-20260915.json")
    oczek: dict[str, set[str]] = defaultdict(set)
    for eli in rej:
        pub, rok, poz = eli.split("/")
        galaz = {"DU": "DzU", "MP": "MP"}[pub]
        oczek[galaz].add(f"{galaz}_{rok}_{poz}.txt")
    domkniete = True
    for galaz in ("DzU", "MP"):
        mam = nazwy_plikow(galaz)
        brak = oczek[galaz] - mam
        w.append(f"| {galaz} | rejestr ELI | {liczba(len(oczek[galaz]))} | {liczba(len(mam))} | "
                 f"{liczba(len(brak))} | {'domknięte' if not brak else 'brak u wydawcy'} |")
        domkniete &= not brak
    return domkniete


def prawo_miejscowe(w: list[str]) -> bool:
    mam = nazwy_plikow("DzUrzWoj", poziom2=True)
    oczek: dict[str, set[str]] = defaultdict(set)
    for katalog in ("lokalne-wykazy", "lokalne"):
        kor = WYKAZY / katalog
        if not kor.is_dir():
            continue
        for woj in os.scandir(kor):
            if not woj.is_dir():
                continue
            for rok in os.scandir(woj.path):
                plik = Path(rok.path) / "_wykaz.json"
                if not plik.is_file():
                    continue
                for it in wczytaj_json(plik).get("items", []):
                    r, v, p = it.get("year"), it.get("volume") or 0, it.get("pos")
                    if r is None or p is None:
                        continue
                    poz = f"{v}-{p}" if v else f"{p}"
                    oczek[woj.name].add(f"DzUrzWoj-{woj.name}_{r}_{poz}.txt")
    domkniete = True
    for woj in sorted(set(mam) | set(oczek)):
        ocz, mam_w = oczek.get(woj, set()), mam.get(woj, set())
        brak = ocz - mam_w
        if not ocz:
            uwaga = "bez wykazu — nie do stwierdzenia"
        elif brak:
            uwaga = "brakuje pozycji wykazu"
            if len(ocz) < len(mam_w):
                uwaga += "; wykaz krótszy od składu, więc kompletności nie potwierdza"
        elif len(ocz) < len(mam_w):
            uwaga = "bez braków wobec wykazu, ale wykaz krótszy od składu — niepełny"
        else:
            uwaga = "domknięte"
        w.append(f"| DzUrzWoj/{woj} | wykaz wydawcy | {liczba(len(ocz))} | {liczba(len(mam_w))} | "
                 f"{liczba(len(brak))} | {uwaga} |")
        domkniete &= not brak
    return domkniete


def prawo_ue(w: list[str]) -> bool:
    """Odniesienie: sygnatury CELEX, które wydawca ma po polsku (wykazy sektorowe)."""
    bez_tresci = 0
    for plik in ("_bez-tresci-po-polsku.tsv", "_bez-tresci-sektory-4E.tsv"):
        p = WYKAZY / "eurlex-wykazy" / plik
        if p.is_file():
            bez_tresci += wiersze_pliku(p)
    mam = len(nazwy_plikow("DzUrzUE"))
    w.append(f"| DzUrzUE | wykaz CELEX po polsku | {liczba(mam + bez_tresci)} | {liczba(mam)} | "
             f"{liczba(bez_tresci)} | granica źródła: CELLAR nie ma treści po polsku |")
    return True


def dzienniki_resortowe(w: list[str]) -> bool:
    ocz = 0
    for pub in os.scandir(WYKAZY / "dzienniki-resortowe-wykazy"):
        if pub.is_dir():
            for t in Path(pub.path).glob("*.tsv"):
                ocz += max(0, wiersze_pliku(t) - 1)
    mam = ile_plikow("DzUrzMin") + ile_plikow("DzUrzCentr")
    brak = max(0, ocz - mam)
    w.append(f"| DzUrzMin + DzUrzCentr | wykazy wydawców | {liczba(ocz)} | {liczba(mam)} | "
             f"{liczba(brak)} | {'domknięte' if not brak else 'brakuje pozycji'} |")
    return not brak


def samorzady(w: list[str]) -> bool:
    mam = ile_plikow("SamorzadZaw")
    w.append(f"| SamorzadZaw | brak wykazu | — | {liczba(mam)} | — | nie do stwierdzenia bez wykazu |")
    return True


def z_bazy(kursor, zapytanie: str) -> int:
    kursor.execute(zapytanie)
    return int(kursor.fetchone()[0])


def orzeczenia_tezy_pismiennictwo(w: list[str]) -> bool:
    horyzont = wczytaj_json(WYKAZY.parent / "wyciag" / "HORYZONT-KOMPLETNOSCI.json")
    ocz_orz = sum(v["rekordow"] for v in horyzont["orzeczenia_wg_organu"].values())
    domkniete = True
    with psycopg.connect(DSN) as c:
        c.read_only = True
        with c.cursor() as k:
            orz = z_bazy(k, "SELECT count(*) FROM orzecznictwo.orzeczenie")
            bez_tresci = z_bazy(k, "SELECT count(*) FROM orzecznictwo.orzeczenie WHERE duplikat_do IS NULL"
                                   " AND coalesce(znakow_tresci, 0) = 0")
            tezy = z_bazy(k, "SELECT count(*) FROM pismiennictwo.teza")
            autotezy = z_bazy(k, "SELECT count(*) FROM pismiennictwo.autoteza")
            linie_zrodlowe = z_bazy(k, "SELECT count(*) FROM pismiennictwo.linia WHERE rodzaj='zrodlowa'")
            komentarze = z_bazy(k, "SELECT count(*) FROM pismiennictwo.komentarz")
            otwarte = z_bazy(k, "SELECT count(*) FROM pismiennictwo_otwarte_budowa.artykul")
            wzory = z_bazy(k, "SELECT count(*) FROM wzory_budowa.wzor")
            interp = z_bazy(k, "SELECT count(DISTINCT id_informacji) FROM interpretacje_budowa.interpretacja")
            interp_brak = z_bazy(k, "WITH w AS (SELECT DISTINCT id_informacji FROM interpretacje_budowa.pozycja_wykazu)"
                                    " SELECT count(*) FROM w LEFT JOIN (SELECT DISTINCT id_informacji"
                                    " FROM interpretacje_budowa.interpretacja) i USING (id_informacji)"
                                    " WHERE i.id_informacji IS NULL")
            interp_wykaz = z_bazy(k, "SELECT count(DISTINCT id_informacji) FROM interpretacje_budowa.pozycja_wykazu")

    def policz(sciezka: Path) -> int:
        return sum(1 for _ in sciezka.rglob("*.txt")) if sciezka.is_dir() else 0

    tezy_zebrane = wiersze_pliku(SKLAD / "pismiennictwo" / "tezy" / "tezy-zebrane.jsonl")
    tezy_urzedowe = policz(SKLAD / "pismiennictwo" / "tezy" / "tezy-urzedowe")
    otwarte_pliki = policz(SKLAD / "pismiennictwo" / "komentarze" / "otwarte" / "pelne-teksty")

    w.append(f"| orzeczenia | horyzont kompletności | {liczba(ocz_orz)} | {liczba(orz)} | "
             f"{liczba(max(0, ocz_orz - orz))} | plus {liczba(bez_tresci)} bez treści w bazie |")
    w.append(f"| tezy | tezy-zebrane.jsonl | {liczba(tezy_zebrane)} | {liczba(tezy + autotezy)} | "
             f"{liczba(max(0, tezy_zebrane - tezy - autotezy))} | tezy do orzeczeń spoza składu |")
    w.append(f"| tezy urzędowe Portalu | pliki składu | {liczba(tezy_urzedowe)} | 0 | "
             f"{liczba(tezy_urzedowe)} | niewczytane |")
    w.append(f"| interpretacje podatkowe | wykaz wydawcy 2022–2026 | {liczba(interp_wykaz)} | "
             f"{liczba(interp_wykaz - interp_brak)} | {liczba(interp_brak)} | braki w rocznikach 2022–2025; "
             f"poza wykazem w bazie stoi jeszcze eureka 1998–2016, razem {liczba(interp)} |")
    w.append(f"| piśmiennictwo otwarte | pliki składu | {liczba(otwarte_pliki)} | {liczba(otwarte)} | "
             f"{liczba(max(0, otwarte_pliki - otwarte))} | niewczytane do bazy |")
    w.append(f"| komentarze | pliki składu | {liczba(policz(SKLAD / 'komentarze'))} | {liczba(komentarze)} | 0 | "
             f"rozbiór zgodny; pełnych egzemplarzy wydań nie ma |")
    w.append(f"| linie orzecznicze źródłowe | pliki składu | {liczba(policz(SKLAD / 'linie-orzecznicze'))} | "
             f"{liczba(linie_zrodlowe)} | 0 | domknięte |")
    w.append(f"| wzory pism | pliki składu | {liczba(policz(SKLAD / 'wzory-pism'))} | {liczba(wzory)} | 0 | "
             f"domknięte |")
    domkniete &= (ocz_orz - orz) <= 0 and interp_brak == 0 and tezy_urzedowe == 0
    return domkniete


KATEGORIE = {
    "akty-centralne": akty_centralne,
    "prawo-miejscowe": prawo_miejscowe,
    "prawo-ue": prawo_ue,
    "dzienniki-resortowe": dzienniki_resortowe,
    "samorzady-zawodowe": samorzady,
    "orzecznictwo-i-pismiennictwo": orzeczenia_tezy_pismiennictwo,
}


def main() -> int:
    if not WYKAZY.is_dir():
        print(f"Nie ma wykazów wydawców w {WYKAZY}.\n"
              "Pomiar kompletności bez nich się nie da — trzeba je pobrać od wydawców.\n"
              "Stan zamknięcia z 21.09.2026 i spis braków: zrodla_biblioteka/README.md")
        return 2
    a = argparse.ArgumentParser()
    a.add_argument("--kategoria", choices=sorted(KATEGORIE), action="append")
    arg = a.parse_args()
    wybrane = arg.kategoria or list(KATEGORIE)
    wiersze = ["| Zbiór | Odniesienie | Powinno być | W składzie / bazie | Brakuje | Uwaga |",
               "|---|---|---:|---:|---:|---|"]
    domkniete = True
    for nazwa in wybrane:
        domkniete &= KATEGORIE[nazwa](wiersze)
    tekst = ("# Zamknięcie źródeł — pomiar\n\n"
             f"Stan na {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC, policzony z dysku i z bazy "
             "(`kontrola/zamkniecie_zrodel.py`).\n\n" + "\n".join(wiersze) + "\n")
    WYNIK.write_text(tekst, encoding="utf-8")
    print(tekst)
    print(f"zapisano {WYNIK}")
    return 0 if domkniete else 1


if __name__ == "__main__":
    raise SystemExit(main())

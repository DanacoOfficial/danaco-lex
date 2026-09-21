#!/usr/bin/env python3
"""Komentarze do składu: jeden plik `.txt` na komentarz do przepisu, ułożony wedle aktu.

Treść komentarzy leżała tylko w paczkach `jsonl.zst` (zakup 2026 — 4 671 jednostek, stara baza — 3 378) i w bazie
`pismiennictwo.komentarz` (8 049 wierszy = obie paczki). Skład ma być wyłącznie `.txt`, więc każdy wiersz dostaje plik:
  zrodla/komentarze/<akt>/art-<numer>_<autor>_<DanacoLex>.txt
  metryczka (Akt, Artykuł, Tytuł, Autor, Publikacja, Wydawnictwo, Rok, Stan prawny, Licencja, Źródło, DanacoLex),
  pusty wiersz, „Treść:" i tekst komentarza bez zmian.
Plik istniejący nie jest nadpisywany. Położenia: `ewidencja/komentarze/pliki.tsv`.

    python-lex baza/naprawy/79_komentarze_do_skladu.py --na-sucho
    python-lex baza/naprawy/79_komentarze_do_skladu.py --wykonaj
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import unicodedata
from collections import Counter
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
SKLAD = KORZEN / "zrodla" / "komentarze"
WYKAZ = ROBOCZE / "komentarze" / "pliki.tsv"
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
# Skrót kodeksu w bazie → (katalog, nazwa aktu, gdy baza jej nie zna). Nazwy katalogów jak adresy strony.
AKTY = {
    "KC": ("kodeks-cywilny", None), "KPC": ("kodeks-postepowania-cywilnego", None), "KK": ("kodeks-karny", None),
    "OrdPod": ("ordynacja-podatkowa", "Ustawa z dnia 29 sierpnia 1997 r. - Ordynacja podatkowa"),
    "KKW": ("kodeks-karny-wykonawczy", None), "UoSUS": ("ustawa-o-systemie-ubezpieczen-spolecznych", None),
    "KPK": ("kodeks-postepowania-karnego", None), "PrProk": ("prawo-o-prokuraturze", None),
    "WarTechR": ("warunki-techniczne-budynkow", "Rozporządzenie w sprawie warunków technicznych, jakim powinny odpowiadać budynki i ich usytuowanie"),
    "KPA": ("kodeks-postepowania-administracyjnego", None), "UPOL": ("ustawa-o-podatkach-i-oplatach-lokalnych", None),
    "UoOS": ("ustawa-o-ochronie-sygnalistow", "Ustawa z dnia 14 czerwca 2024 r. o ochronie sygnalistów"),
    "USTAWA-O-RACHUNKOWOSCI": ("ustawa-o-rachunkowosci", "Ustawa z dnia 29 września 1994 r. o rachunkowości"),
    "USPN": ("ustawa-o-skardze-na-przewleklosc-postepowania", None),
    "USkPrzewl": ("ustawa-o-skardze-na-przewleklosc-postepowania", None),
    "DU/1999/931": ("przepisy-wprowadzajace-kodeks-karny-skarbowy", None),
    "UKSC": ("ustawa-o-kosztach-sadowych-w-sprawach-cywilnych", None),
    "UDorE": ("ustawa-o-doreczeniach-elektronicznych", "Ustawa z dnia 18 listopada 2020 r. o doręczeniach elektronicznych"),
    "DU/2020/2320": ("ustawa-o-doreczeniach-elektronicznych", None),
    "KSH": ("kodeks-spolek-handlowych", None), "UKWH": ("ustawa-o-ksiegach-wieczystych-i-hipotece", None),
    "UoODO": ("ustawa-o-ochronie-danych-osobowych", None), "PrAut": ("prawo-autorskie", None),
    "KKS": ("kodeks-karny-skarbowy", None),
    "DU/2013/403": ("ustawa-o-przeciwdzialaniu-nadmiernym-opoznieniom-w-transakcjach-handlowych", None),
    "PWKK": ("przepisy-wprowadzajace-kodeks-karny", "Ustawa z dnia 6 czerwca 1997 r. - Przepisy wprowadzające Kodeks karny"),
}
ZRODLA = {"zakup-2026": "komentarze kupione w 2026 r. (LEX)", "stara-baza": "komentarz ze starej bazy Danaco"}


def slug(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.replace("ł", "l").replace("Ł", "L")).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-")


def nazwisko(autor: str | None, zrodlo: str | None) -> str:
    """Nazwisko pierwszego autora. Stara baza zapisuje „Nazwisko Imię (red.)" albo „Nazwisko I.", zakup 2026 —
    „Imię Nazwisko"."""
    pierwszy = re.split(r"[,;]", autor or "")[0]
    slowa = [x for x in re.split(r"[\s.()]+", pierwszy)
             if len(x) >= 3 and x[0].isupper() and x.lower() not in ("red", "praca", "zbiorowa")]
    if not slowa:
        return ""
    return slug(slowa[-1] if zrodlo == "zakup-2026" and not re.search(r"\b[A-ZĄĆĘŁŃÓŚŹŻ]\.", pierwszy) else slowa[0])


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        tytuly = {}
        for kod in AKTY:
            r = c.execute("""SELECT tytul FROM akty.akt WHERE skrot = %s OR eli = %s
                             ORDER BY w_mocy DESC NULLS LAST, rok DESC LIMIT 1""", (kod, kod)).fetchone()
            tytuly[kod] = (r[0].rstrip(".") if r else None) or AKTY[kod][1] or kod
        wiersze = c.execute("""SELECT k.nr, k.kodeks, k.numer_artykulu, k.tytul_artykulu, k.autor, p.tytul, p.wydawnictwo,
                                      p.rok, k.stan_prawny, k.licencja, k.zrodlo, k.tresc
                               FROM pismiennictwo.komentarz k LEFT JOIN pismiennictwo.publikacja p ON p.id = k.publikacja_id
                               ORDER BY k.nr""").fetchall()
    liczby, zapisane = Counter(), []
    for nr, kod, art, tyt, autor, pub, wyd, rok, stan, lic, zrodlo, tresc in wiersze:
        if kod not in AKTY:
            liczby[f"nieznany skrót aktu: {kod}"] += 1
            continue
        oznaczenie = f"art-{slug(str(art))}" if art else "bez-artykulu"
        autor_s = nazwisko(autor, zrodlo)
        plik = SKLAD / AKTY[kod][0] / f"{oznaczenie}{'_' + autor_s if autor_s else ''}_{nr}.txt"
        if plik.exists():
            liczby["już jest"] += 1
            continue
        tekst = "\n".join([f"Akt: {tytuly[kod]}", f"Artykuł: {art or ''}", f"Tytuł: {' '.join((tyt or '').split())}",
                           f"Autor: {autor or ''}", f"Publikacja: {' '.join((pub or '').split())}", f"Wydawnictwo: {wyd or ''}",
                           f"Rok: {rok or ''}", f"Stan prawny: {stan or ''}", f"Licencja: {lic or ''}",
                           f"Źródło: {ZRODLA.get(zrodlo, zrodlo or '')}", f"DanacoLex: {nr}", "", "Treść:",
                           (tresc or "").strip()]) + "\n"
        liczby["do zapisu"] += 1
        if w.wykonaj:
            plik.parent.mkdir(parents=True, exist_ok=True)
            plik.write_text(tekst, encoding="utf-8")
            zapisane.append(f"{nr}\t{plik.relative_to(KORZEN)}\t{len(tekst)}\n")
    if zapisane:
        WYKAZ.parent.mkdir(parents=True, exist_ok=True)
        with WYKAZ.open("a", encoding="utf-8") as f:
            f.writelines(zapisane)
    for k, n in liczby.most_common():
        print(f"{k:40s} {n:>6}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

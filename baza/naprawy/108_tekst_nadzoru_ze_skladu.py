#!/usr/bin/env python3
"""Tekst aktów nadzoru w bazie (`nadzor_budowa.tresc`) wyrównany do pliku składu tej samej pozycji dziennika.

Akt nadzoru (rozstrzygnięcie nadzorcze wojewody, uchwała kolegium RIO) jest pozycją dziennika urzędowego
województwa, a jego pierwowzorem jest plik `zrodla/akty/DzUrzWoj/<woj>/<rok>/…_<poz>.txt`. Próba z 19.09.2026:
85 % tekstów w bazie różni się od pliku — baza wzięła je ze stron wojewodów (kanał `nadzorcze/*.html`), zwykle krótsze
(bez nagłówka dziennika, podpisu elektronicznego, czasem bez uzasadnienia). Naprawa 63 wymieniła wcześniej teksty
uszkodzone; tu reszta: tekst z pliku składu, o ile to ten sam akt — co najmniej 0,6 ośmioznakowych gontów tekstu
bazy (pierwsze 20 000 znaków szkieletu: same małe litery łacińskie i cyfry, więc pomyłki kodowania i polskie litery
nie liczą się) jest w pliku składu (albo co najmniej 10 % i znak sprawy organu z początku tekstu bazy stoi w pliku —
tekst bazy bywa zepsuty: sklejone wyrazy, pomieszane szpalty), a plik nie jest ponad trzykrotnie dłuższy od tekstu bazy (plik wspólny kilku
pozycji albo cały zeszyt — naprawa 113), ani plikiem, który po naprawie 113 nadal dzieli kilka pozycji (wykaz
`ewidencja/akty/DzUrzWoj/WSPOLNE-PLIKI-20260919-tura2.tsv`). Poniżej progu wiersz zostaje i trafia do wykazu
`ewidencja/akty/NADZOR-ROZNY-OD-SKLADU-20260919.tsv`. Rejestr: `naprawy.nadzor_tekst_ze_skladu_20260919`
(wspólny z naprawami 63 i 64; kolumna `zgodnosc` niesie podobieństwo).

    python-lex baza/naprawy/108_tekst_nadzoru_ze_skladu.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from collections import Counter
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
SKLAD = KORZEN / "zrodla" / "akty" / "DzUrzWoj"
REJESTR = "naprawy.nadzor_tekst_ze_skladu_20260919"
WYKAZ = ROBOCZE / "akty" / "NADZOR-ROZNY-OD-SKLADU-20260919.tsv"
PROG = 0.6
RX_SZKIELET = re.compile(r"[^a-z0-9]+")


def gonty(tekst: str, k: int = 8) -> set[str]:
    s = RX_SZKIELET.sub("", tekst.lower())[:20000]
    return {s[i:i + k] for i in range(len(s) - k + 1)}


RX_ZNAK = re.compile(r"\b[A-ZŁŚŻ]{2,}[A-Z0-9ŁŚŻ]*(?:[-.][A-Za-z0-9]+){2,}(?:/\d{2,4})?")


def ten_sam_znak(stary: str, nowy: str) -> bool:
    """Znak sprawy organu nadzoru z początku tekstu bazy („NK-II.4131.384.2011”) stoi też w pliku — ten sam akt, choć
    tekst bazy jest zepsuty (sklejone wyrazy, pomieszane szpalty) i gontów wspólnych jest mniej niż 60 %."""
    plik = re.sub(r"\s+", "", nowy)
    return any(re.sub(r"\s+", "", z) in plik for z in RX_ZNAK.findall(stary[:800]) if len(z) >= 8)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--z-wykazu", action="store_true", help="tylko akty z wykazu poprzedniego biegu (różne od składu)")
    w = a.parse_args()
    liczby, rozne, katalogi = Counter(), [], {}
    tylko = {int(x.split("\t")[0]) for x in WYKAZ.read_text(encoding="utf-8").splitlines()[1:]} if w.z_wykazu else None
    wykaz_wspolnych = ROBOCZE / "akty" / "DzUrzWoj" / "WSPOLNE-PLIKI-20260919-tura2.tsv"
    wspolne = {w.split("\t")[0] for w in wykaz_wspolnych.read_text(encoding="utf-8").splitlines()[1:]
               if not w.endswith("\twycięta")} if wykaz_wspolnych.exists() else set()
    with psycopg.connect(DSN) as c:
        wiersze = c.execute("""SELECT a.id, a.wojewodztwo, a.rok, a.pozycja, a.plik_zrodlowy, a.znakow_tresci, t.tekst
                               FROM nadzor_budowa.akt_nadzoru a JOIN nadzor_budowa.tresc t ON t.akt_id = a.id""").fetchall()
        for akt_id, woj, rok, poz, plik_z, znakow, stary in wiersze:
            if tylko is not None and akt_id not in tylko:
                continue
            d = SKLAD / woj / str(rok)
            if d not in katalogi:
                katalogi[d] = ({int(m[1]): n for n in os.listdir(d) if (m := re.search(rf"_{rok}_(?:\d+-)?(\d+)\.txt$", n))}
                               if d.is_dir() else {})
            nazwa = katalogi[d].get(poz)
            if not nazwa:
                liczby["brak-pliku"] += 1
                continue
            plik = d / nazwa
            nowy = plik.read_text(encoding="utf-8")
            if nowy == stary:
                liczby["zgodny"] += 1
                continue
            g_stary = gonty(stary)
            zg = len(gonty(nowy) & g_stary) / len(g_stary) if g_stary else 0.0
            if nazwa in wspolne:
                # Plik nadal dzielony z sąsiednią pozycją (naprawa 113 nie znalazła nagłówka) — niesie też cudzy akt.
                liczby["plik-wspolny"] += 1
                rozne.append(f"{akt_id}\t{woj}\t{rok}\t{poz}\t{plik.relative_to(KORZEN)}\tplik wspólny")
                continue
            if len(nowy) > 3 * len(stary) and len(nowy) > 30000:
                # Plik wspólny kilku pozycji albo cały zeszyt (naprawa 113) — nie jest tekstem tego aktu.
                liczby["plik-wiekszy-niz-akt"] += 1
                rozne.append(f"{akt_id}\t{woj}\t{rok}\t{poz}\t{plik.relative_to(KORZEN)}\t{zg:.2f} (plik {len(nowy)} zn.)")
                continue
            if zg < PROG and not (zg >= 0.1 and ten_sam_znak(stary, nowy)):
                liczby["rozny-akt"] += 1
                rozne.append(f"{akt_id}\t{woj}\t{rok}\t{poz}\t{plik.relative_to(KORZEN)}\t{zg:.2f}")
                continue
            liczby["wymiana"] += 1
            if w.wykonaj:
                c.execute(f"""INSERT INTO {REJESTR} (akt_id, stary_tekst, stary_plik, stary_znakow, nowy_plik, zgodnosc)
                              VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING""",
                          (akt_id, stary, plik_z, znakow, str(plik), round(zg, 3)))
                c.execute("UPDATE nadzor_budowa.tresc SET tekst = %s WHERE akt_id = %s", (nowy, akt_id))
                c.execute("UPDATE nadzor_budowa.akt_nadzoru SET plik_zrodlowy = %s, znakow_tresci = %s WHERE id = %s",
                          (str(plik), len(nowy), akt_id))
    print(dict(liczby))
    if w.wykonaj:
        WYKAZ.write_text("akt_id\twojewodztwo\trok\tpozycja\tplik_skladu\tpodobienstwo\n" + "".join(f"{r}\n" for r in rozne),
                         encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

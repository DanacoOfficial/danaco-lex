#!/usr/bin/env python3
"""Autotezy z dryfem generatora, których nie złapała naprawa 87: „Wpisz tutaj …” w środku tekstu, bełkot na końcu.

Pełny przegląd plików orzeczeń po przebudowach (19.09.2026) pokazał kilkanaście autotez, w których po poprawnej tezie
model dopisał polecenie („Wpisz tutaj treść tezy zredukowaną do schematu…”, „Polecam zajrzeć do sekcji XI”) albo
zdryfował w rozmowę („Trzymamy nerwy na wodzy! … Serio?? Naprawdę?”, „Co ja biore urlopy ???”), często z literami
w stronie 1250 („siê”). Reguły, po kolei, tylko dla pochodzenia autoteza-*:
  A. od „Wpisz tutaj” (także w nawiasie) do końca — wycięte;
  B. od pierwszego akapitu ze znamieniem dryfu (!!, ??, „ siê ”, „Serio”, „drodzy państwo”, „Podpisuję się”) — wycięte;
  C. tekst jednoakapitowy ze znamieniem dryfu — granicy dryfu w akapicie nie da się wskazać pewnie (bełkot zaczyna się
     zwykle wcześniej niż pierwsze „!!”), więc cała autoteza dostaje flagę `wyciek-generatora` i wypada z pliku;
  D. pozostałe „siê” → „się” (jedyna zepsuta litera w poprawnej tezie).
Udział powtórzeń (czterowyrazowe ciągi) sprawdzono i odrzucono jako znamię: przy 30–50 % trafia także w długie,
ale prawdziwe tezy złożone z kilku podobnych akapitów.
Po ucięciu mniej niż 60 znaków — także flaga `wyciek-generatora` (jak w naprawie 87), tekst bez zmian.
Rejestr `naprawy.autoteza_dryf_20260919`; numery orzeczeń do przebudowy plików: `ewidencja/orzeczenia/AUTOTEZY-DRYF-20260919.nr.txt`.

    python-lex baza/naprawy/106_autotezy_dryf_generatora.py [--wykonaj]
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
REJESTR = "naprawy.autoteza_dryf_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "AUTOTEZY-DRYF-20260919.nr.txt"
WYBOR = r"teza ~ 'Wpisz tutaj' OR teza ~ ' si[ê´] ' OR teza ~ '!!|\?\?|Serio|drodzy państwo|Trzymamy nerwy'"
RX_WPISZ = re.compile(r"\s*[(\[]?\s*Wpisz tutaj")
RX_DRYF = re.compile(r"!!|\?\?| si[ê´] |\bSerio\b|drodzy państwo|Podpisuję si|Trzymamy nerwy|Co ja |ja odbieram")


def popraw(t: str) -> tuple[str, str]:
    """(nowy tekst, reguła) — reguła „” gdy bez zmian, „wyciek” gdy nie zostaje teza."""
    nowy, regula = t, ""
    if m := RX_WPISZ.search(nowy):
        nowy, regula = nowy[:m.start()].rstrip(" .…[(„\"'\n") + ("." if not nowy[:m.start()].rstrip().endswith(".") else ""), "A"
    akapity = nowy.split("\n\n")
    zle = next((i for i, a in enumerate(akapity) if RX_DRYF.search(a)), None)
    if zle is not None and zle > 0:
        nowy, regula = "\n\n".join(akapity[:zle]).rstrip(), regula + "B"
    elif zle == 0 and len(akapity) == 1 and RX_DRYF.search(nowy.replace(" siê ", " się ").replace(" si´ ", " się ")):
        return t, "wyciek"
    if " siê " in nowy or " si´ " in nowy:
        nowy, regula = nowy.replace(" siê ", " się ").replace(" si´ ", " się "), regula + "D"
    if regula and len(nowy.strip()) < 60:
        return t, "wyciek"
    return nowy, regula


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    liczby, orzeczenia = Counter(), set()
    with psycopg.connect(DSN) as c:
        wiersze = c.execute(f"""SELECT id, orzeczenie_nr, teza, flagi FROM pismiennictwo.teza WHERE pochodzenie LIKE 'autoteza%'
                                AND NOT ('wyciek-generatora' = ANY(flagi)) AND ({WYBOR})""").fetchall()
        if w.wykonaj:
            c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (id bigint PRIMARY KEY, stara_teza text, regula text,"
                      " kiedy timestamptz NOT NULL DEFAULT now())")
        for tid, onr, tekst, flagi in wiersze:
            nowy, regula = popraw(tekst)
            if not regula:
                continue
            liczby[regula] += 1
            orzeczenia.add(onr)
            print(f"{tid} {regula}: {len(tekst)} → {len(nowy)} | …{nowy[-80:]!r}")
            if not w.wykonaj:
                continue
            c.execute(f"INSERT INTO {REJESTR} VALUES (%s, %s, %s) ON CONFLICT DO NOTHING", (tid, tekst, regula))
            if regula == "wyciek":
                c.execute("UPDATE pismiennictwo.teza SET flagi = array_append(flagi, 'wyciek-generatora') WHERE id = %s", (tid,))
            else:
                c.execute("UPDATE pismiennictwo.teza SET teza = %s WHERE id = %s", (nowy, tid))
    print(dict(liczby), "orzeczeń:", len(orzeczenia))
    if w.wykonaj:
        WYKAZ.write_text("".join(f"{n}\n" for n in sorted(orzeczenia)), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

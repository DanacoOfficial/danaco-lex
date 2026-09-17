#!/usr/bin/env python3
"""Rozdzielenie powodów braku tekstu w kolumnie `brak_tekstu_powod`.

Do 15.09.2026 `powod_braku()` zwracał `brak-w-eli` dla każdego aktu, którego
zbiór postaci w rejestrze nie był podzbiorem `{O}` ani `{O, W}` — a więc także
wtedy, gdy rejestr wykazywał postać `H` (HTML). Na 15 019 aktach w mocy dawało
to twierdzenie nieprawdziwe: próba trzydziestu pokazała, że wszystkie mają tekst
do wzięcia, 27 z nich w HTML o rozmiarze od 4,9 do 118 kB.

Brak tekstu u źródła i zaległość wczytania to dwie różne rzeczy: pierwsza jest
granicą materiału, druga zadaniem do wykonania. Ale samo istnienie postaci `H`
w rejestrze jeszcze o zaległości nie przesądza — reguła doboru postaci nie
przyjmuje `H` nigdy, bo przy akcie nowelizowanym `H` niesie brzmienie sprzed
nowelizacji (baza zastana stała na `H` i pokazywała Kodeks cywilny w brzmieniu
z 1964 r.). Zakaz ma jednak sens wyłącznie dla aktów nowelizowanych: przy akcie
nienowelizowanym brzmienie ogłoszone i obowiązujące to ten sam tekst.

Stąd trzy wartości zamiast jednej, wedle `postacie_w_rejestrze`
z `zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl` i kolumny `czy_nowelizowany`:

* `nie-wczytano` — jest postać tekstowa, akt nienowelizowany: materiał zaległy;
* `tylko-brzmienie-oglaszane` — jest postać tekstowa, akt nowelizowany:
  materiału nie wolno wziąć, bo pokazywałby stan sprzed nowelizacji;
* `brak-w-eli` — rejestr nie ma żadnej postaci tekstu.

Zmienia wyłącznie `brak_tekstu_powod`. Kopia cofnięcia w
`naprawy.powod_braku_20260915` trzyma pierwotną wartość każdego ruszonego aktu.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/19_powod_braku_tekstu.py --sucho
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/19_powod_braku_tekstu.py
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
WYKAZ = KORZEN / "zrodla" / "wyciag" / "akty-wykaz.jsonl"
DSN = (os.environ.get("DANACO_LEX_DSN") or os.environ.get("LEX_DSN")
       or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa")

# Postacie obrazowe rejestru ELI — wszystko poza nimi niesie tekst do wzięcia.
POSTACIE_OBRAZOWE = frozenset({"O", "W"})


def eli_z_tekstem_w_rejestrze() -> set[str]:
    """ELI aktów, przy których rejestr wykazuje postać inną niż obrazowa."""
    wynik = set()
    with WYKAZ.open(encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            rekord = json.loads(linia)
            postacie = set(rekord.get("postacie_w_rejestrze") or [])
            if postacie and not postacie <= POSTACIE_OBRAZOWE:
                wynik.add(rekord["eli"])
    return wynik


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sucho", action="store_true", help="policz, nic nie zapisuj")
    a = ap.parse_args()

    z_tekstem = eli_z_tekstem_w_rejestrze()
    print(f"wykaz: {len(z_tekstem)} aktów z postacią tekstową w rejestrze")

    with psycopg.connect(DSN, autocommit=False) as pol, pol.cursor() as kur:
        kur.execute("""select eli, czy_nowelizowany from akty.akt
                        where brak_tekstu_powod in
                              ('brak-w-eli', 'nie-pobrano', 'nie-wczytano',
                               'tylko-brzmienie-oglaszane')""")
        zastane = list(kur)
        nowelizowane = [e for e, now in zastane if e in z_tekstem and now]
        nienowelizowane = [e for e, now in zastane if e in z_tekstem and not now]
        print(f"baza: {len(zastane)} aktów bez tekstu z powodem do rozstrzygnięcia; "
              f"nienowelizowanych z postacią tekstową {len(nienowelizowane)}, "
              f"nowelizowanych {len(nowelizowane)}")
        if a.sucho:
            return 0

        kur.execute("""create table if not exists naprawy.powod_braku_20260915
                       (eli text primary key, bylo text not null)""")
        wszystkie = nienowelizowane + nowelizowane
        kur.execute("""insert into naprawy.powod_braku_20260915 (eli, bylo)
                       select eli, brak_tekstu_powod from akty.akt
                        where eli = any(%s) on conflict (eli) do nothing""",
                    (wszystkie,))
        zmienionych = {}
        for powod, lista in (("nie-wczytano", nienowelizowane),
                             ("tylko-brzmienie-oglaszane", nowelizowane)):
            kur.execute("""update akty.akt set brak_tekstu_powod = %s
                            where eli = any(%s) and brak_tekstu_powod <> %s""",
                        (powod, lista, powod))
            zmienionych[powod] = kur.rowcount
        pol.commit()
        print(f"przeklasyfikowanych: {zmienionych}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

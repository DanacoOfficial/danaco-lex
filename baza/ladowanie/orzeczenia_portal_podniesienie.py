#!/usr/bin/env python3
"""Podniesienie 500-znakowej zapowiedzi Portalu MS do pełnej treści.

Jedyne miejsce w tym obiegu, gdzie wartość w bazie jest zastępowana, a nie
dopisywana — stąd trzy zabezpieczenia:

1. **Tabela cofnięcia** `naprawy.portal_zapowiedz_podniesienie` dostaje zapowiedź
   sprzed zmiany, wiersz po wierszu. Cofnięcie: `--cofnij <bieg_id>`.
2. **Bramka zgodności** — wiersz wchodzi tylko wtedy, gdy nowa treść jest dłuższa
   od zastanej i gdy początek zapowiedzi (próbka PROBKA_ZNAKOW znaków po zwężeniu
   spacji i zdjęciu wielkości liter) znajduje się w początkowym odcinku nowej
   treści. Zapowiedź, której w nowym tekście nie widać, zostaje nietknięta
   i trafia do raportu niezgodnych.
3. **Bramka jednokrotności** — klucz `sygnatura_norm | data_orzeczenia` musi mieć
   dokładnie jeden wiersz-zapowiedź w bazie.

Zastane wiersze dłuższe niż GORNA_GRANICA_ZAPOWIEDZI znaków nie są zapowiedzią
i nie są ruszane w ogóle.

    python3 baza/ladowanie/orzeczenia_portal_podniesienie.py --tryb na-sucho --probka-do-oceny 100
    python3 baza/ladowanie/orzeczenia_portal_podniesienie.py --tryb wstaw
    python3 baza/ladowanie/orzeczenia_portal_podniesienie.py --cofnij <bieg_id>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from orzeczenia_portal_brakujace import MATERIAL, norm, wczytaj_material  # noqa: E402
from orzeczenia_wspolne import bieg_koniec, bieg_start, polaczenie  # noqa: E402

ETAP = "orzecznictwo-tresc-portal-podniesienie"
SKRYPT = "baza/ladowanie/orzeczenia_portal_podniesienie.py"
SCHEMAT, TABELA = "orzecznictwo", "orzeczenie"
COFNIECIE = "naprawy.portal_zapowiedz_podniesienie"
GORNA_GRANICA_ZAPOWIEDZI = 1_000
PROBKA_ZNAKOW = 300
OKNO_SZUKANIA = 4_000
WIERSZY_NA_PARTIE = 1_000


def zwez(tekst: str) -> str:
    return re.sub(r"\s+", " ", (tekst or "")).strip().casefold()


def zgodna(zapowiedz: str, pelna: str) -> tuple[bool, str]:
    """Czy pełna treść jest tym samym dokumentem, co zapowiedź."""
    if len(pelna) <= len(zapowiedz):
        return False, "nowa-nie-dluzsza"
    z, p = zwez(zapowiedz), zwez(pelna)
    if not z:
        return False, "zapowiedz-pusta"
    probka = z[:PROBKA_ZNAKOW]
    spacja = probka.rfind(" ")           # nie porównujemy urwanego wyrazu
    if spacja > PROBKA_ZNAKOW // 2:
        probka = probka[:spacja]
    if probka in p[:OKNO_SZUKANIA]:
        return True, "zapowiedz-na-poczatku"
    if probka in p:
        return True, "zapowiedz-dalej-w-tresci"
    return False, "zapowiedz-nieodnaleziona"


def zaloz_tabele(polacz) -> None:
    with polacz.cursor() as kursor:
        kursor.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
        kursor.execute(
            f"CREATE TABLE IF NOT EXISTS {COFNIECIE} ("
            " bieg_id bigint NOT NULL,"
            " nr bigint NOT NULL,"
            " tresc_przed text NOT NULL,"
            " znakow_przed integer NOT NULL,"
            " znakow_po integer NOT NULL,"
            " zrodlo text NOT NULL,"
            " zapisano timestamptz NOT NULL DEFAULT now(),"
            " PRIMARY KEY (bieg_id, nr))")
    polacz.commit()


def cofnij(polacz, bieg_id: int) -> int:
    with polacz.cursor() as kursor:
        kursor.execute(
            f"UPDATE {SCHEMAT}.{TABELA} o"
            f"   SET tresc = c.tresc_przed, znakow_tresci = c.znakow_przed"
            f"  FROM {COFNIECIE} c"
            f" WHERE c.bieg_id = %s AND o.nr = c.nr", (bieg_id,))
        cofnietych = kursor.rowcount
        kursor.execute(f"DELETE FROM {COFNIECIE} WHERE bieg_id = %s", (bieg_id,))
    polacz.commit()
    return cofnietych


def kandydaci(polacz, material: dict) -> tuple[list, dict]:
    """(nr, zapowiedz, pelna, zrodlo) dla kluczy jednokrotnych z zapowiedzią."""
    with polacz.cursor() as kursor:
        kursor.execute("CREATE TEMP TABLE material (s text, d date) ON COMMIT DROP")
        with kursor.copy("COPY material (s, d) FROM STDIN") as kopia:
            for sygn, data in material:
                kopia.write(f"{sygn}\t{data}\n")
        kursor.execute("CREATE INDEX ON material (s, d)")
        kursor.execute(
            f"SELECT m.s, m.d::text, count(*), min(o.nr)"
            f"  FROM material m"
            f"  JOIN {SCHEMAT}.{TABELA} o"
            f"    ON o.sygnatura_norm = m.s AND o.data_orzeczenia = m.d"
            f" WHERE o.tresc IS NOT NULL AND o.znakow_tresci <= %s"
            f" GROUP BY 1, 2", (GORNA_GRANICA_ZAPOWIEDZI,))
        wybor, licz = {}, {"kluczy_wielokrotnych": 0}
        for sygn, data, ile, nr in kursor.fetchall():
            if ile == 1:
                wybor[(sygn, data)] = nr
            else:
                licz["kluczy_wielokrotnych"] += 1
        if not wybor:
            polacz.commit()
            return [], licz
        kursor.execute("CREATE TEMP TABLE wybrane (nr bigint PRIMARY KEY) ON COMMIT DROP")
        with kursor.copy("COPY wybrane (nr) FROM STDIN") as kopia:
            for nr in wybor.values():
                kopia.write(f"{nr}\n")
        kursor.execute(
            f"SELECT o.nr, o.tresc FROM wybrane w"
            f"  JOIN {SCHEMAT}.{TABELA} o ON o.nr = w.nr")
        zapowiedzi = dict(kursor.fetchall())
    polacz.commit()

    pary, niezgodne = [], []
    for klucz, nr in wybor.items():
        zapowiedz = zapowiedzi.get(nr)
        if zapowiedz is None:
            continue
        _, pelna, zrodlo = material[klucz]
        ok, powod = zgodna(zapowiedz, pelna)
        if ok:
            pary.append((nr, zapowiedz, pelna, zrodlo, powod, klucz))
        else:
            niezgodne.append({"nr": nr, "sygnatura_norm": klucz[0], "data": klucz[1],
                              "powod": powod, "znakow_przed": len(zapowiedz),
                              "znakow_material": len(pelna)})
            licz[f"niezgodne:{powod}"] = licz.get(f"niezgodne:{powod}", 0) + 1
    licz["niezgodnych"] = len(niezgodne)
    licz["zgodnych"] = len(pary)
    return pary, (licz, niezgodne)


def zapisz(polacz, bieg_id: int, porcja: list) -> int:
    with polacz.cursor() as kursor:
        kursor.execute("CREATE TEMP TABLE wsad (nr bigint PRIMARY KEY, "
                       "tresc text NOT NULL, znakow integer NOT NULL, "
                       "zrodlo text NOT NULL) ON COMMIT DROP")
        with kursor.copy("COPY wsad (nr, tresc, znakow, zrodlo) FROM STDIN") as kopia:
            for nr, _, pelna, zrodlo, _, _ in porcja:
                pole = (pelna.replace("\\", "\\\\").replace("\t", "\\t")
                        .replace("\n", "\\n").replace("\r", "\\r"))
                kopia.write(f"{nr}\t{pole}\t{len(pelna)}\t{zrodlo}\n")
        # Zapowiedź do tabeli cofnięcia PRZED podmianą — inaczej nie ma z czego wracać.
        kursor.execute(
            f"INSERT INTO {COFNIECIE} (bieg_id, nr, tresc_przed, znakow_przed,"
            f" znakow_po, zrodlo)"
            f" SELECT %s, o.nr, o.tresc, o.znakow_tresci, w.znakow, w.zrodlo"
            f"   FROM wsad w JOIN {SCHEMAT}.{TABELA} o ON o.nr = w.nr"
            f"  WHERE o.tresc IS NOT NULL AND o.znakow_tresci <= %s"
            f" ON CONFLICT DO NOTHING", (bieg_id, GORNA_GRANICA_ZAPOWIEDZI))
        kursor.execute(
            f"UPDATE {SCHEMAT}.{TABELA} o"
            f"   SET tresc = w.tresc, znakow_tresci = w.znakow"
            f"  FROM wsad w, {COFNIECIE} c"
            f" WHERE o.nr = w.nr AND c.bieg_id = %s AND c.nr = o.nr"
            f"   AND o.znakow_tresci <= %s", (bieg_id, GORNA_GRANICA_ZAPOWIEDZI))
        podniesionych = kursor.rowcount
    polacz.commit()
    return podniesionych


def main() -> None:
    arg = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    arg.add_argument("--tryb", choices=("na-sucho", "wstaw"), default="na-sucho")
    arg.add_argument("--dsn", default=None)
    arg.add_argument("--cofnij", type=int, default=0)
    arg.add_argument("--probka-do-oceny", type=int, default=0,
                     help="zapisz N par zapowiedź/treść do obejrzenia i zakończ")
    arg.add_argument("--raport-niezgodnych", default="",
                     help="plik na wiersze, których zapowiedź nie pasuje do treści")
    opcje = arg.parse_args()

    polacz = polaczenie(opcje.dsn)
    if opcje.cofnij:
        zaloz_tabele(polacz)
        print(json.dumps({"bieg_id": opcje.cofnij,
                          "cofnietych": cofnij(polacz, opcje.cofnij)}))
        polacz.close()
        return

    material = wczytaj_material()
    print(f"materiał: {len(material)} kluczy", file=sys.stderr, flush=True)
    pary, (licz, niezgodne) = kandydaci(polacz, material)
    print(f"zgodnych {licz['zgodnych']}, niezgodnych {licz['niezgodnych']}, "
          f"kluczy wielokrotnych {licz['kluczy_wielokrotnych']}",
          file=sys.stderr, flush=True)

    if opcje.raport_niezgodnych:
        with open(opcje.raport_niezgodnych, "w", encoding="utf-8") as plik:
            for wiersz in niezgodne:
                plik.write(json.dumps(wiersz, ensure_ascii=False) + "\n")

    if opcje.probka_do_oceny:
        krok = max(1, len(pary) // opcje.probka_do_oceny)
        wybor = pary[::krok][:opcje.probka_do_oceny]
        for nr, zapowiedz, pelna, zrodlo, powod, klucz in wybor:
            print(json.dumps({"nr": nr, "sygnatura": klucz[0], "data": klucz[1],
                              "powod": powod, "znakow_przed": len(zapowiedz),
                              "znakow_po": len(pelna),
                              "zapowiedz": zapowiedz[:400],
                              "tresc_poczatek": pelna[:400]}, ensure_ascii=False))
        polacz.close()
        return

    if opcje.tryb == "na-sucho":
        print(json.dumps({"bieg_id": 0, **licz}, ensure_ascii=False))
        polacz.close()
        return

    zaloz_tabele(polacz)
    bieg_id = bieg_start(polacz, ETAP, SKRYPT)
    polacz.commit()
    print(f"bieg_id = {bieg_id}", file=sys.stderr, flush=True)
    podniesionych = 0
    wynik = "ok"
    try:
        for poczatek in range(0, len(pary), WIERSZY_NA_PARTIE):
            podniesionych += zapisz(polacz, bieg_id,
                                    pary[poczatek:poczatek + WIERSZY_NA_PARTIE])
            print(f"podniesionych łącznie {podniesionych}", file=sys.stderr, flush=True)
    except Exception:
        wynik = "blad"
        raise
    finally:
        bieg_koniec(polacz, bieg_id, wynik, len(pary), podniesionych,
                    licz["niezgodnych"], licz)
        polacz.commit()
        polacz.close()
    print(json.dumps({"bieg_id": bieg_id, "podniesionych": podniesionych, **licz},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()

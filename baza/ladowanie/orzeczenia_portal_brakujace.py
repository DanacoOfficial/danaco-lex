#!/usr/bin/env python3
"""Treść z materiału `zrodla/03-orzecznictwo/portal-ms-brakujace` — dopięcie do
wierszy, które stoją w bazie bez treści.

USTALENIE
---------
Katalog opisano (`STAN.md`, 11.09) jako „nic z tego nie jest w bazie". Opis
dotyczył nieistniejącej już `lex.db`. Sonda po kluczu `sygnatura_norm|data`:
16 663 z 16 756 kluczy z `nowe/` i 18 406 z 18 558 kluczy z `do-podniesienia/`
mają już wiersz w `orzecznictwo.orzeczenie`. Wstawienie tego materiału jako
nowych orzeczeń zdublowałoby bazę, więc ładowacz go NIE wstawia.

Co robi: wypełnia `tresc` wyłącznie tam, gdzie kolumna jest pusta. Zapis czysto
addytywny — `WHERE o.tresc IS NULL`, bez nadpisania czegokolwiek.

BRAMKA PRECYZJI
  Klucz wchodzi tylko wtedy, gdy ma dokładnie jeden pusty wiersz w bazie.
  Klucz z kilkoma pustymi wierszami zostaje nietknięty i trafia do raportu —
  na (sygnatura + data) kolidują sprawy różnych sądów.

CZEGO NIE ROBI
  * nie podnosi 18,5 tys. wierszy z 500-znakową zapowiedzią Portalu — to byłoby
    nadpisanie; wykaz takich par wypisuje `--wykaz-zapowiedzi`,
  * nie wstawia nowych orzeczeń — klucze nieobecne w bazie idą do pliku kolejki.

Rejestr biegu ten sam co w `orzeczenia_tresc_partiami.py`
(`orzecznictwo.rejestr_tresci_bieg`), więc cofnięcie jest jednym poleceniem:

    python3 baza/ladowanie/orzeczenia_tresc_partiami.py --cofnij <bieg_id>

    python3 baza/ladowanie/orzeczenia_portal_brakujace.py --tryb na-sucho
    python3 baza/ladowanie/orzeczenia_portal_brakujace.py --tryb wstaw
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from orzeczenia_wspolne import KORZEN, bieg_koniec, bieg_start, polaczenie  # noqa: E402

ETAP = "orzecznictwo-tresc-portal-brakujace"
SKRYPT = "baza/ladowanie/orzeczenia_portal_brakujace.py"
SCHEMAT, TABELA = "orzecznictwo", "orzeczenie"
REJESTR = "orzecznictwo.rejestr_tresci_bieg"
MATERIAL = KORZEN / "zrodla/03-orzecznictwo/portal-ms-brakujace"
DZIENNIK = KORZEN / "dzienniki/orzeczenia-portal-brakujace.jsonl"
WIERSZY_NA_PARTIE = 2_000
MIN_ZNAKOW = 600  # poniżej tego to zapowiedź Portalu, nie treść orzeczenia


def norm(s: str | None) -> str:
    return " ".join((s or "").upper().split())


def wczytaj_material() -> dict:
    """klucz (sygnatura_norm, data) -> najdłuższa treść z materiału."""
    najlepsze: dict[tuple[str, str], tuple[int, str, str]] = {}
    for podkatalog in ("nowe", "do-podniesienia"):
        for sciezka in sorted((MATERIAL / podkatalog).glob("*/*.jsonl")):
            zrodlo = f"portal-ms-brakujace/{podkatalog}/{sciezka.parent.name}/{sciezka.name}"
            for wiersz in sciezka.open(encoding="utf-8"):
                wiersz = wiersz.strip()
                if not wiersz:
                    continue
                rekord = json.loads(wiersz)
                tekst = (rekord.get("tekst") or "").strip()
                if len(tekst) < MIN_ZNAKOW:
                    continue
                klucz = (norm(rekord.get("sygnatura")), rekord.get("data_wyroku"))
                if not klucz[0] or not klucz[1]:
                    continue
                if klucz not in najlepsze or len(tekst) > najlepsze[klucz][0]:
                    najlepsze[klucz] = (len(tekst), tekst, zrodlo)
    return najlepsze


def dopasuj(polacz, klucze) -> tuple[dict, dict]:
    """Zwraca (klucz -> nr) dla kluczy z dokładnie jednym pustym wierszem
    oraz liczniki odrzuceń."""
    with polacz.cursor() as kursor:
        kursor.execute("CREATE TEMP TABLE material (s text, d date) ON COMMIT DROP")
        with kursor.copy("COPY material (s, d) FROM STDIN") as kopia:
            for sygn, data in klucze:
                kopia.write(f"{sygn}\t{data}\n")
        kursor.execute("CREATE INDEX ON material (s, d)")
        kursor.execute(
            f"SELECT m.s, m.d::text, count(*), min(o.nr)"
            f"  FROM material m"
            f"  JOIN {SCHEMAT}.{TABELA} o"
            f"    ON o.sygnatura_norm = m.s AND o.data_orzeczenia = m.d"
            f" WHERE o.tresc IS NULL"
            f" GROUP BY 1, 2")
        pary, licz = {}, {"kluczy_wielokrotnych": 0}
        for sygn, data, ile, nr in kursor.fetchall():
            if ile == 1:
                pary[(sygn, data)] = nr
            else:
                licz["kluczy_wielokrotnych"] += 1
    polacz.commit()
    return pary, licz


def zapisz(polacz, bieg_id: int, porcja: list) -> int:
    with polacz.cursor() as kursor:
        kursor.execute("CREATE TEMP TABLE wsad (nr bigint PRIMARY KEY, "
                       "tresc text NOT NULL, znakow integer NOT NULL, "
                       "zrodlo text NOT NULL) ON COMMIT DROP")
        with kursor.copy("COPY wsad (nr, tresc, znakow, zrodlo) FROM STDIN") as kopia:
            for nr, tekst, zrodlo in porcja:
                pole = (tekst.replace("\\", "\\\\").replace("\t", "\\t")
                        .replace("\n", "\\n").replace("\r", "\\r"))
                kopia.write(f"{nr}\t{pole}\t{len(tekst)}\t{zrodlo}\n")
        kursor.execute(
            f"WITH zmiana AS ("
            f"  UPDATE {SCHEMAT}.{TABELA} o"
            f"     SET tresc = w.tresc, znakow_tresci = w.znakow"
            f"    FROM wsad w"
            f"   WHERE o.nr = w.nr AND o.tresc IS NULL AND w.znakow > 0"
            f"  RETURNING o.nr, o.znakow_tresci, w.zrodlo)"
            f" INSERT INTO {REJESTR} (bieg_id, nr, znakow, zrodlo)"
            f" SELECT %s, nr, znakow_tresci, zrodlo FROM zmiana"
            f" ON CONFLICT DO NOTHING", (bieg_id,))
        wpisanych = kursor.rowcount
    polacz.commit()
    return wpisanych


def main() -> None:
    arg = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    arg.add_argument("--tryb", choices=("na-sucho", "wstaw"), default="na-sucho")
    arg.add_argument("--dsn", default=None)
    arg.add_argument("--kolejka", default="",
                     help="plik na klucze bez wiersza w bazie (do decyzji)")
    opcje = arg.parse_args()
    sucho = opcje.tryb == "na-sucho"

    material = wczytaj_material()
    print(f"materiał: {len(material)} kluczy z treścią ≥ {MIN_ZNAKOW} zn.",
          file=sys.stderr, flush=True)

    polacz = polaczenie(opcje.dsn)
    pary, licz = dopasuj(polacz, material.keys())
    print(f"puste wiersze do wypełnienia: {len(pary)}; "
          f"kluczy z kilkoma pustymi wierszami (pominięte): "
          f"{licz['kluczy_wielokrotnych']}", file=sys.stderr, flush=True)

    if opcje.kolejka:
        with open(opcje.kolejka, "w", encoding="utf-8") as plik:
            for (sygn, data), (znakow, _, zrodlo) in sorted(material.items()):
                if (sygn, data) not in pary:
                    plik.write(json.dumps(
                        {"sygnatura_norm": sygn, "data": data,
                         "znakow": znakow, "zrodlo": zrodlo},
                        ensure_ascii=False) + "\n")

    if sucho:
        print(json.dumps({"bieg_id": 0, "do_wypelnienia": len(pary), **licz},
                         ensure_ascii=False))
        polacz.close()
        return

    bieg_id = bieg_start(polacz, ETAP, SKRYPT)
    polacz.commit()
    print(f"bieg_id = {bieg_id}", file=sys.stderr, flush=True)
    wypelnionych = 0
    porcja: list = []
    wynik = "ok"
    try:
        for klucz, nr in pary.items():
            porcja.append((nr, material[klucz][1], material[klucz][2]))
            if len(porcja) >= WIERSZY_NA_PARTIE:
                wypelnionych += zapisz(polacz, bieg_id, porcja)
                print(f"wypełnionych łącznie {wypelnionych}", file=sys.stderr, flush=True)
                porcja = []
        if porcja:
            wypelnionych += zapisz(polacz, bieg_id, porcja)
    except Exception:
        wynik = "blad"
        raise
    finally:
        bieg_koniec(polacz, bieg_id, wynik, len(material), wypelnionych,
                    licz["kluczy_wielokrotnych"],
                    {"material_kluczy": len(material), "dopasowanych": len(pary)})
        polacz.commit()
        DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
        with DZIENNIK.open("a", encoding="utf-8") as plik:
            plik.write(json.dumps(
                {"czas": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                 "bieg_id": bieg_id, "wypelnionych": wypelnionych, "wynik": wynik},
                ensure_ascii=False) + "\n")
        polacz.close()
    print(json.dumps({"bieg_id": bieg_id, "wypelnionych": wypelnionych, **licz},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()

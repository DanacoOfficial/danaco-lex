#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Odtworzenie `akty.akt_tekst` ze składu tekstowego.

Rozstrzygnięcie Operatora: skład jest źródłem prawdy, baza ma być z niego
odtwarzalna. Bieg przepisuje treść pliku kanonicznego do bazy wszędzie tam,
gdzie odcisk md5 obu stron się rozchodzi — obejmuje to zarówno wiersze wadliwe
(baza urwana wobec składu), jak i różnice bez wagi treściowej: same białe znaki
oraz dwa przebiegi wydobycia tego samego dokumentu. Po biegu liczba rozjazdów
ma równać się liczbie rzeczywistych, nazwanych wad, a nie ich dziesięciokrotności.

Poza zakresem, z podaniem powodu:

- akty z wykazu `kontrola/sklad-z-wydawcy-pominiete-20260916.tsv` — tam plik
  składu został wadliwy, a wiersz bazy niesie treść pełniejszą albo inne
  wydanie; przepisanie skróciłoby bazę do zapowiedzi;
- akty ze znacznikiem `tekst-strony-dziennika-nie-aktu` oraz akty obecne
  w rejestrze `naprawy.sklad_strony_przed_20260917` — materiał biegu rozcinania
  stron dziennika na pozycje. Sam znacznik nie wystarcza: bieg rozcinania zdejmuje
  go z aktów, które rozciął, więc po rozcięciu akt znika z filtru po znaczniku,
  choć plik jest już cudzą robotą. Rejestr tamtego biegu jest kryterium pewnym;
- wiersze o postaci innej niż `tekst ogloszony` — pod pozycją wydania
  pierwotnego leży tam późniejsze wydanie scalone, a plik składu niesie tekst
  ogłoszony; przepisanie mieszałoby wydania. Wyjątkiem są wiersze ze znacznikiem
  `tekst-z-eli-T-nie-tekst-jednolity`, gdzie etykieta postaci jest błędna,
  a treść należy do tej pozycji.

Zapytanie mówi wprost, na której postaci pracuje: zapytanie bez filtru rusza
materiał, o którym autor nie wie, że go rusza.

Cofnięcie: poprzednia treść każdego ruszonego wiersza idzie do pliku
`baza/robocze/<bieg>/baza-przed.jsonl.zst`, a rejestr `naprawy.akt_tekst_przed_20260916`
trzyma odcisk i długość sprzed zapisu. Bieg jest wznawialny po rejestrze.

Tryby: probe | zapisz
"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys

import psycopg
from psycopg.types.json import Jsonb

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
BIEG = "sklad-zrodlem-prawdy-2026-09-16"
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
ODWROT = f"{COFNIECIE}/baza-przed.jsonl.zst"
POMINIECIA = f"{KORZEN}/kontrola/sklad-z-wydawcy-pominiete-20260916.tsv"
WADA_STRONY = "tekst-strony-dziennika-nie-aktu"
POSTAC_WLASNA = "tekst ogloszony"
WADA_ETYKIETY_ELI_T = "tekst-z-eli-T-nie-tekst-jednolity"
PARTIA = 200

REJESTR = """
CREATE TABLE IF NOT EXISTS naprawy.akt_tekst_przed_20260916 (
    akt_id      bigint PRIMARY KEY,
    bieg        text   NOT NULL,
    md5_przed   text   NOT NULL,
    znakow_przed integer NOT NULL,
    md5_po      text   NOT NULL,
    znakow_po   integer NOT NULL,
    klasa       text   NOT NULL,
    zapisano    timestamptz NOT NULL DEFAULT now()
)
"""

ZAPYTANIE = """
SELECT a.id, a.eli,
       md5(t.tekst),
       md5(btrim(regexp_replace(t.tekst, '\\s+', ' ', 'g'))),
       length(t.tekst)
  FROM akty.akt a JOIN akty.akt_tekst t ON t.akt_id = a.id
 WHERE NOT (%s = ANY (COALESCE(a.wady, ARRAY[]::text[])))
   AND (t.postac = %s
        OR %s = ANY (COALESCE(a.wady, ARRAY[]::text[])))
   AND NOT EXISTS (SELECT 1 FROM naprawy.sklad_strony_przed_20260917 r
                    WHERE r.akt_id = a.id)
"""


def sciezka_skladu(eli: str) -> str:
    pub, rok, poz = eli.split("/")
    kat = "DzU" if pub == "DU" else pub
    return f"{SKLAD}/{kat}/{rok}/{kat}_{rok}_{poz}.txt"


def md5(tekst: str) -> str:
    return hashlib.md5(tekst.encode("utf-8")).hexdigest()


def zwarty_md5(tekst: str) -> str:
    return md5(" ".join(tekst.split()))


def wykaz_pominiec() -> set[str]:
    """Adresy ELI aktów, których plik składu został wadliwy (wykaz z kroku 32)."""
    if not os.path.exists(POMINIECIA):
        return set()
    with open(POMINIECIA, encoding="utf-8") as f:
        next(f, None)
        return {w.split("\t")[0] for w in f if w.strip()}


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    con.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
    con.execute(REJESTR)
    con.commit()

    # Wznowienie po rejestrze: pomijamy wyłącznie te wiersze, dla których plik
    # składu nie zmienił się od zapisu. Gdy plik ruszył kolejny krok naprawy,
    # wiersz wchodzi ponownie, a rejestr dostaje nowy odcisk.
    zrobione = dict(con.execute(
        "SELECT akt_id, md5_po FROM naprawy.akt_tekst_przed_20260916 "
        "WHERE bieg = %s", (BIEG,)))
    pominiete = wykaz_pominiec()

    do_zapisu, licznik = [], {"zgodny": 0, "biale": 0, "rozjazd": 0,
                              "brak-pliku": 0, "pominiete-wykazem": 0,
                              "juz-zapisane": 0}
    for akt_id, eli, md5_baza, md5_baza_zwarty, znakow in con.execute(
            ZAPYTANIE, (WADA_STRONY, POSTAC_WLASNA, WADA_ETYKIETY_ELI_T)):
        plik = sciezka_skladu(eli)
        if not os.path.exists(plik):
            licznik["brak-pliku"] += 1
            continue
        with open(plik, encoding="utf-8", errors="replace") as f:
            tekst = f.read()
        if md5(tekst) == md5_baza:
            licznik["zgodny"] += 1
            continue
        if eli in pominiete:
            licznik["pominiete-wykazem"] += 1
            continue
        klasa = "biale" if zwarty_md5(tekst) == md5_baza_zwarty else "rozjazd"
        licznik[klasa] += 1
        if zrobione.get(akt_id) == md5(tekst):
            licznik["juz-zapisane"] += 1
            continue
        do_zapisu.append((akt_id, eli, tekst, md5_baza, znakow, klasa))

    for nazwa, ile in licznik.items():
        print(f"{nazwa:20s} {ile:>7d}")
    print(f"do zapisu w tym biegu: {len(do_zapisu)}")
    if tryb != "zapisz":
        print("\ntryb próbny — nic nie zapisano")
        return

    # Przegląd otwiera transakcję niejawną; bez jej zamknięcia partie zapisu
    # byłyby punktami zachowania w jednej transakcji na cały bieg, a rejestr
    # cofnięcia zobaczyłby światło dzienne dopiero na końcu — bieg przestałby
    # być wznawialny.
    con.commit()
    os.makedirs(COFNIECIE, exist_ok=True)
    czas = dt.datetime.now().replace(microsecond=0).isoformat()
    odwrot = subprocess.Popen(
        ["zstd", "-q", "-3", "-o", ODWROT, "-f", "-"],
        stdin=subprocess.PIPE, text=True, encoding="utf-8")
    zapisanych = 0
    try:
        for poczatek in range(0, len(do_zapisu), PARTIA):
            partia = do_zapisu[poczatek:poczatek + PARTIA]
            ident = [w[0] for w in partia]
            przed = {r[0]: r[1] for r in con.execute(
                "SELECT akt_id, tekst FROM akty.akt_tekst WHERE akt_id = ANY(%s)",
                (ident,))}
            with con.transaction():
                for akt_id, eli, tekst, md5_baza, znakow, klasa in partia:
                    odwrot.stdin.write(json.dumps(
                        {"akt_id": akt_id, "eli": eli,
                         "tekst": przed.get(akt_id, "")},
                        ensure_ascii=False) + "\n")
                    con.execute(
                        # `znakow` jest kolumną generowaną — przelicza ją baza.
                        "UPDATE akty.akt_tekst SET tekst = %s WHERE akt_id = %s",
                        (tekst, akt_id))
                    con.execute(
                        "INSERT INTO naprawy.akt_tekst_przed_20260916 "
                        "(akt_id, bieg, md5_przed, znakow_przed, md5_po, "
                        "znakow_po, klasa) VALUES (%s,%s,%s,%s,%s,%s,%s) "
                        "ON CONFLICT (akt_id) DO UPDATE SET "
                        "md5_po = EXCLUDED.md5_po, "
                        "znakow_po = EXCLUDED.znakow_po, "
                        "klasa = EXCLUDED.klasa, zapisano = now()",
                        (akt_id, BIEG, md5_baza, znakow, md5(tekst),
                         len(tekst), klasa))
                    zapisanych += 1
            con.commit()
            odwrot.stdin.flush()
            print(f"  zapisanych {zapisanych}/{len(do_zapisu)}", flush=True)
    finally:
        odwrot.stdin.close()
        odwrot.wait()

    con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
        "wejscie, wyjscie, odrzucone, metryka, wynik) "
        "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')",
        (BIEG, "baza/naprawy/38_baza_ze_skladu.py", czas, len(do_zapisu),
         zapisanych, licznik["pominiete-wykazem"] + licznik["brak-pliku"],
         Jsonb({"licznik": licznik,
                "opis": "odtworzenie akty.akt_tekst ze skladu",
                "odwrot": os.path.relpath(ODWROT, KORZEN),
                "rejestr": "naprawy.akt_tekst_przed_20260916"})),
    )
    con.commit()
    print(f"\nzapisanych wierszy: {zapisanych}")
    print(f"odwrót: {ODWROT}")


if __name__ == "__main__":
    main()

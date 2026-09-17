#!/usr/bin/env python3
"""Tekst bazy dla 91 aktów, których plik składu urwał się na nagłówku.

Te akty leżą w rejestrze biegu rozcinania stron dziennika
(`naprawy.sklad_strony_przed_20260917`), więc bieg 38 ich nie tyka — i słusznie:
tam plik składu bywa cudzą robotą. Tu jest inaczej — plik został dociągnięty
wprost od wydawcy (`pozyskiwanie/eli-sejm/dociag_krotkie.py`), więc jest
materiałem wydawcy, nie wynikiem cięcia.

Zapis wyłącznie gdy plik jest dłuższy od wiersza bazy. Stan przed zapisem idzie
do `naprawy.tekst_przed_dociagiem_20260917`; cofnięcie to jeden UPDATE z tego
rejestru.

    python3 baza/naprawy/44_tekst_po_dociagu_krotkich.py <wykaz-eli.txt> [zapisz]
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
REJESTR = """
CREATE TABLE IF NOT EXISTS naprawy.tekst_przed_dociagiem_20260917 (
  akt_id bigint PRIMARY KEY,
  eli text NOT NULL,
  tekst_przed text NOT NULL,
  znakow_przed integer NOT NULL,
  znakow_po integer NOT NULL,
  wpisano timestamptz NOT NULL DEFAULT now())
"""


def plik_skladu(eli: str) -> Path:
    pub, rok, poz = eli.split("/")
    galaz = "DzU" if pub == "DU" else "MP"
    return SKLAD / galaz / rok / f"{galaz}_{rok}_{poz}.txt"


def main() -> int:
    elis = [w.strip() for w in Path(sys.argv[1]).read_text().splitlines() if w.strip()]
    zapis = len(sys.argv) > 2 and sys.argv[2] == "zapisz"
    licz = {"dluzszy": 0, "nie-dluzszy": 0, "brak-pliku": 0, "brak-wiersza": 0}
    with psycopg.connect(os.environ["DANACO_LEX_DSN"]) as pol:
        pol.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
        pol.execute(REJESTR)
        pol.commit()
        with pol.cursor() as kur:
            for eli in elis:
                plik = plik_skladu(eli)
                if not plik.exists():
                    licz["brak-pliku"] += 1
                    continue
                tekst = plik.read_text(encoding="utf-8")
                kur.execute("""SELECT a.id, t.tekst FROM akty.akt a
                                 JOIN akty.akt_tekst t ON t.akt_id = a.id
                                WHERE a.eli = %s AND t.postac = 'tekst ogloszony'""", (eli,))
                w = kur.fetchone()
                if not w:
                    # Akt bez wiersza tekstu w bazie: treść odzyskaliśmy dziś
                    # (OCR skanu), więc wiersz trzeba założyć, a nie pominąć.
                    licz["brak-wiersza"] += 1
                    if not zapis:
                        continue
                    kur.execute("SELECT id FROM akty.akt WHERE eli = %s", (eli,))
                    a = kur.fetchone()
                    if not a:
                        continue
                    kur.execute("""INSERT INTO akty.akt_tekst
                                     (akt_id, postac, tekst, zrodlo_plik,
                                      odpowiada_stanowi_biezacemu, powod_oceny,
                                      sposob_wydobycia)
                                   VALUES (%s,'tekst ogloszony',%s,%s,false,
                                           'tekst ogloszony, nie brzmienie biezace',
                                           'ocr-skanu-2026-09-17')
                                   ON CONFLICT DO NOTHING""",
                                (a[0], tekst, str(plik.relative_to(KORZEN))))
                    kur.execute("""UPDATE akty.akt
                                      SET brak_tekstu_powod = NULL
                                    WHERE id = %s""", (a[0],))
                    licz["wiersz-zalozony"] = licz.get("wiersz-zalozony", 0) + 1
                    continue
                akt_id, przed = w
                if len(tekst) <= len(przed):
                    licz["nie-dluzszy"] += 1
                    continue
                licz["dluzszy"] += 1
                if not zapis:
                    continue
                kur.execute("""INSERT INTO naprawy.tekst_przed_dociagiem_20260917
                               (akt_id, eli, tekst_przed, znakow_przed, znakow_po)
                               VALUES (%s,%s,%s,%s,%s) ON CONFLICT (akt_id) DO NOTHING""",
                            (akt_id, eli, przed, len(przed), len(tekst)))
                kur.execute("""UPDATE akty.akt_tekst SET tekst = %s
                                WHERE akt_id = %s AND postac = 'tekst ogloszony'""",
                            (tekst, akt_id))
                kur.execute("""UPDATE akty.akt
                                  SET wady = array_remove(wady, 'brak-pliku-tresci')
                                WHERE id = %s""", (akt_id,))
            if zapis:
                pol.commit()
    print(("ZAPIS · " if zapis else "PRÓBA · ") + str(licz))
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Skróty robocze aktów → postać prawnicza.

Bieg przypięcia jednostek z 15.09.2026 nadał 31 aktom skróty wyprowadzone
maszynowo z tytułu: wersaliki z łącznikami, długie na całe zdanie
(`USTAWA-O-ZBIOROWYM-ZAOPATRZENIU-W-WODE-I-ZBIOROWYM-ODPROWADZANIU-SCIEKOW`).
Taka postać trafia do etykiety wyniku i do wektora, więc jest widoczna dla
prawnika — a prawnik pisze `UoZZW`, nie zdanie wersalikami.

Tablica niżej jest ręczna i zamknięta: 31 pozycji, każda sprawdzona z tytułem.
Skrypt nie zgaduje — akt spoza tablicy zostaje bez zmian.

Uruchomienie:

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/14_skroty_robocze.py --sucho
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/14_skroty_robocze.py
"""
from __future__ import annotations

import argparse
import os
import sys

import psycopg

DSN = (
    os.environ.get("DANACO_LEX_DSN")
    or os.environ.get("LEX_DSN")
    or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
)

# ELI → (skrót prawniczy, tytuł skrócony do kontroli wzrokowej)
SKROTY = {
    "DU/1982/80": ("UoSWG", "o scalaniu i wymianie gruntów"),
    "DU/1982/84": ("UoTS", "o Trybunale Stanu"),
    "DU/1983/163": ("UoSIP", "o społecznej inspekcji pracy"),
    "DU/1985/60": ("UoDP", "o drogach publicznych"),
    "DU/1990/179": ("UoPol", "o Policji"),
    "DU/1995/439": ("UoSP", "o statystyce publicznej"),
    "DU/1995/59": ("UoNIK", "o Najwyższej Izbie Kontroli"),
    "DU/1995/78": ("UoOGRiL", "o ochronie gruntów rolnych i leśnych"),
    "DU/1997/604": ("UoPP", "o partiach politycznych"),
    "DU/1997/938": ("UoNBP", "o Narodowym Banku Polskim"),
    "DU/2001/747": ("UoZZW", "o zbiorowym zaopatrzeniu w wodę"),
    "DU/2002/1271": ("PWPPSA", "Przepisy wprowadzające ustawę PPSA"),
    "DU/2002/1386": ("UoNorm", "o normalizacji"),
    "DU/2003/1176": ("UoUCO", "o udzielaniu cudzoziemcom ochrony"),
    "DU/2004/1207": ("UoPPE", "o pracowniczych programach emerytalnych"),
    "DU/2006/1119": ("UoNRF", "o nadzorze nad rynkiem finansowym"),
    "DU/2006/1121": ("UoORP", "o ochronie roszczeń pracowniczych"),
    "DU/2006/710": ("UoSKWiSWW", "o służbie funkcjonariuszy SKW i SWW"),
    "DU/2007/331": ("UoOKiK", "o ochronie konkurencji i konsumentów"),
    "DU/2009/1070": ("UoSZE", "o systemie zarządzania emisjami"),
    "DU/2010/1279": ("RozpRachBank", "w sprawie zasad rachunkowości banków"),
    "DU/2010/523": ("UoSW", "o Służbie Więziennej"),
    "DU/2011/1203": ("UoWet", "o weteranach działań poza granicami państwa"),
    "DU/2011/1385": ("UoUSP", "o usuwaniu skutków powodzi"),
    "DU/2011/789": ("UoEJ", "o inwestycjach w zakresie energetyki jądrowej"),
    "DU/2012/161": ("UoOP", "o obywatelstwie polskim"),
    "DU/2015/478": ("UoOZE", "o odnawialnych źródłach energii"),
    "DU/2017/938": ("RozpProkGen", "w sprawie Prokuratorii Generalnej"),
    "DU/2019/1532": ("UoSRSE", "o rekompensatach dla sektorów energochłonnych"),
    "DU/2021/1177": ("UoOPN", "o ochronie praw nabywcy lokalu"),
    "DU/2023/1106": ("RozpPARP", "w sprawie pomocy finansowej PARP"),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sucho", action="store_true", help="tylko pokaż, nic nie zapisuj")
    args = parser.parse_args()

    with psycopg.connect(DSN, autocommit=False, connect_timeout=15) as pol:
        with pol.cursor() as kur:
            kur.execute("set lock_timeout = '5s'")
            zmienionych, pominietych, kolizji = 0, 0, 0
            for eli, (nowy, opis) in SKROTY.items():
                kur.execute("select id, skrot from akty.akt where eli = %s", (eli,))
                wiersz = kur.fetchone()
                if wiersz is None:
                    print(f"POMINIĘTO  {eli:16} brak aktu w składzie")
                    pominietych += 1
                    continue
                akt_id, stary = wiersz
                if stary == nowy:
                    pominietych += 1
                    continue
                kur.execute("select eli from akty.akt where skrot = %s and id <> %s", (nowy, akt_id))
                zajety = kur.fetchone()
                if zajety:
                    print(f"KOLIZJA    {eli:16} skrót {nowy} nosi już {zajety[0]}")
                    kolizji += 1
                    continue
                print(f"{eli:16} {str(stary)[:44]:46} → {nowy:14} {opis}")
                if not args.sucho:
                    kur.execute("update akty.akt set skrot = %s where id = %s", (nowy, akt_id))
                zmienionych += 1
            if args.sucho:
                pol.rollback()
            else:
                pol.commit()
    print(f"\nzmienionych: {zmienionych} · pominiętych: {pominietych} · kolizji: {kolizji}"
          + (" · SUCHY BIEG, nic nie zapisano" if args.sucho else ""))
    return 1 if kolizji else 0


if __name__ == "__main__":
    raise SystemExit(main())

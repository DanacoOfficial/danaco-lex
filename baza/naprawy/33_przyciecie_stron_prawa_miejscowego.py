"""Przyciecie stron dziennika wojewodzkiego do stron wlasnej pozycji.

7 383 akty prawa miejscowego niosa w pliku cale strony dziennika z kilkoma
pozycjami (kolejka `prawo_miejscowe_budowa.kolejka_reczna`, powod „plik niesie
cala strone dziennika z kilkoma pozycjami"). Wada jest tego samego rodzaju, co
w galezi centralnej, ale ma inny ksztalt: pliki sasiednich pozycji **nie sa**
bajtowo identyczne — kazdy niesie wlasne wydobycie, przelewajace sie na strony
sasiadow.

Dlatego nie dzielimy strony miedzy pozycje, tylko **odcinamy cale strony, ktorych
pagina nie wymienia wlasnej pozycji**. Ciecie idzie wylacznie po granicy strony,
wiec nie dotyka ukladu dwulamowego — rozplatanie lamow zmierzono i odrzucono
(precyzja 0,6; `dokumentacja/WADA-ZYWA-PAGINA-OCR.md`).

Pagina wojewodzka jest kotwiczona nazwa publikatora z rejestru, a nie samym
`Poz.`: w tresci aktu prawa miejscowego roi sie od powolan `poz. 1504`, ktore
warunek ksztaltu wiersza z galezi centralnej przepuszcza.

Bramka wlasnego przedmiotu: przyciecie wchodzi tylko wtedy, gdy przedmiot aktu
z metryki zostaje w tekscie zachowanym i nie ma go w usunietym. Bramka liczy sie
na kazdym akcie, nie na probce — bez niej precyzja wynosi 0,8715.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/33_przyciecie_stron_prawa_miejscowego.py --na-sucho
    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/33_przyciecie_stron_prawa_miejscowego.py --wykonaj
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import itertools
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rozbior_stron_dziennika as rozbior
from dopasowanie_przyblizone import _bitap, znormalizuj

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
BIEG = "przyciecie-stron-prawa-miejscowego-2026-09-17"
KOPIE = KORZEN / "baza/robocze" / BIEG
POWOD = "plik niesie całą stronę dziennika z kilkoma pozycjami — wada rozcięcia stron"
# Uchwaly budzetowe z zalacznikami siegaja setek MB; bieg rozbioru wziął na nich
# 20 GB pamieci na proces. Tu najwiekszy plik kolejki ma 0,6 MB, ale prog zostaje.
PROG_PLIKU = 8 * 1024 * 1024
KOTWICA = "wojewodztwa"
NUMERY = re.compile(r"\d+")
OGON = re.compile(r"[\d\s.,;\-–—iI]{0,40}")


def _numery_paginy(wiersze, i):
    """Numery pozycji z paginy w wierszu i, albo None gdy to nie pagina.

    Pagina wojewodzka bywa dwuwierszowa (`Dziennik Urzędowy` / `Województwa
    Śląskiego Nr 117 — 18468 — Poz. 2962, 2963`), wiec kotwicy szukamy w wierszu
    i w poprzednim. Dopasowanie przyblizone znosi paginę pozbawioną liter przez
    OCR (`Wo ewódz wa Do noś ąsk ego`).
    """
    wiersz = wiersze[i]
    m = rozbior.POZ_B.search(wiersz) or rozbior.POZ_C.search(wiersz)
    if not m:
        return None
    okno, _ = znormalizuj((wiersze[i - 1] if i else "") + wiersz)
    if not _bitap(okno, KOTWICA, 3):
        return None
    ogon = wiersz[m.end():m.end() + 40].split("(")[0]
    surowe = NUMERY.findall(OGON.match(ogon).group(0))
    if not surowe:
        return None
    n = [int(x) for x in surowe]
    if re.search(r"\d\s*[-–—]\s*\d", ogon) and len(n) == 2 and 0 < n[1] - n[0] <= 40:
        n = list(range(n[0], n[1] + 1))
    return n


def strony(tekst):
    """[(pierwszy wiersz, za ostatnim, numery z paginy)] albo None."""
    wiersze = tekst.split("\n")
    pagina = {}
    for i in range(len(wiersze)):
        n = _numery_paginy(wiersze, i)
        if n:
            pagina[i] = n
    if not pagina:
        return None
    poczatki = [max(0, g - 1) if g and "ziennik" in wiersze[g - 1] else g for g in sorted(pagina)]
    granice = sorted({0, *poczatki, len(wiersze)})
    wyn = []
    for a, b in itertools.pairwise(granice):
        n = []
        for g, numery in pagina.items():
            if a <= g < b:
                n = numery
        wyn.append((a, b, n))
    return wyn


def przytnij(tekst, pozycja):
    """(tekst zachowany, tekst usuniety) albo (None, powod)."""
    strony_pliku = strony(tekst)
    if not strony_pliku:
        return None, "brak-paginy-wojewodzkiej"
    if any(not n for _, _, n in strony_pliku):
        return None, "strona-bez-paginy"
    moje = [i for i, (_, _, n) in enumerate(strony_pliku) if pozycja in n]
    if not moje:
        return None, "zadna-strona-nie-nazywa-tej-pozycji"
    if moje != list(range(moje[0], moje[-1] + 1)):
        return None, "strony-pozycji-nie-stoja-ciagiem"
    if len(moje) == len(strony_pliku):
        return None, "plik-niesie-juz-tylko-wlasne-strony"
    wiersze = tekst.split("\n")
    a, b = strony_pliku[moje[0]][0], strony_pliku[moje[-1]][1]
    zachowany = "\n".join(wiersze[a:b])
    usuniety = "\n".join(wiersze[:a]) + "\n" + "\n".join(wiersze[b:])
    if not zachowany.strip():
        return None, "po-przycieciu-nic-nie-zostaje"
    return (zachowany, usuniety), None


def brama_wlasnego_przedmiotu(zachowany, usuniety, przedmiot):
    """Przedmiot aktu zostaje w tekscie zachowanym i nie ma go w usunietym."""
    klucz, _ = znormalizuj(przedmiot or "")
    klucz = klucz[:60]
    if len(klucz) < 12:
        return False, "brak-przedmiotu-w-metryce"
    luz = max(1, len(klucz) // 8)
    if not _bitap(znormalizuj(zachowany)[0], klucz, luz):
        return False, "przedmiot-aktu-nie-zostal-w-tekscie"
    if _bitap(znormalizuj(usuniety)[0], klucz, luz):
        return False, "przedmiot-aktu-stoi-takze-w-usunietym"
    return True, None


def przemiel(pol):
    """[(klucz, akt_id, plik, zachowany)] oraz licznik powodow odrzutu."""
    zrobione = set()
    if pol.execute("SELECT to_regclass('naprawy.sklad_pm_strony_przed_20260917')").fetchone()[0]:
        zrobione = {r[0] for r in pol.execute(
            "SELECT klucz FROM naprawy.sklad_pm_strony_przed_20260917 WHERE bieg = %s",
            (BIEG,)).fetchall()}
    wiersze = pol.execute("""
        SELECT k.klucz, a.id, k.plik_zrodlowy, a.pozycja, a.przedmiot
          FROM prawo_miejscowe_budowa.kolejka_reczna k
          JOIN prawo_miejscowe_budowa.akt_miejscowy a ON a.klucz = k.klucz
         WHERE k.powod = %s""", (POWOD,)).fetchall()
    plon, powody = [], collections.Counter()
    for klucz, akt_id, plik, pozycja, przedmiot in wiersze:
        if klucz in zrobione:
            continue
        sciezka = Path(plik)
        if not sciezka.exists():
            powody["brak-pliku-skladu"] += 1
            continue
        if sciezka.stat().st_size > PROG_PLIKU:
            powody["plik-powyzej-progu"] += 1
            continue
        tekst = sciezka.read_text(encoding="utf-8", errors="replace")
        wynik, powod = przytnij(tekst, int(pozycja))
        if not wynik:
            powody[powod] += 1
            continue
        zachowany, usuniety = wynik
        przeszlo, powod = brama_wlasnego_przedmiotu(zachowany, usuniety, przedmiot)
        if not przeszlo:
            powody[powod] += 1
            continue
        plon.append((klucz, akt_id, sciezka, zachowany))
    return plon, powody


def zaloz_rejestr(pol):
    pol.execute("""
        CREATE TABLE IF NOT EXISTS naprawy.sklad_pm_strony_przed_20260917 (
            klucz        text        NOT NULL,
            akt_id       bigint      NOT NULL,
            plik         text        NOT NULL,
            kopia        text        NOT NULL,
            md5_przed    text        NOT NULL,
            znakow_przed integer     NOT NULL,
            md5_po       text        NOT NULL,
            znakow_po    integer     NOT NULL,
            bieg         text        NOT NULL,
            zapisano     timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (klucz, bieg)
        )""")


def wykonaj(pol, plon, partia):
    zaloz_rejestr(pol)
    pol.commit()
    KOPIE.mkdir(parents=True, exist_ok=True)
    zapisanych, start = 0, time.time()
    for i in range(0, len(plon), partia):
        do_zapisu = []
        with pol.transaction():
            for klucz, akt_id, sciezka, zachowany in plon[i:i + partia]:
                przed = sciezka.read_bytes()
                kopia = KOPIE / sciezka.name
                shutil.copy2(sciezka, kopia)
                pol.execute("""
                    INSERT INTO naprawy.sklad_pm_strony_przed_20260917
                        (klucz, akt_id, plik, kopia, md5_przed, znakow_przed, md5_po, znakow_po, bieg)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""", (
                    klucz, akt_id, str(sciezka), str(kopia.relative_to(KORZEN)),
                    hashlib.md5(przed).hexdigest(), len(przed.decode("utf-8", "replace")),
                    hashlib.md5(zachowany.encode("utf-8")).hexdigest(), len(zachowany), BIEG))
                pol.execute("""
                    UPDATE prawo_miejscowe_budowa.tekst_aktu
                       SET tekst = %s, liczba_znakow = %s WHERE akt_id = %s""",
                    (zachowany, len(zachowany), akt_id))
                # Powod zostaje: akt wciaz dzieli strone brzegowa z sasiadem.
                # Zawezamy go, zeby bylo widac, ze obce strony juz odpadly.
                pol.execute("""
                    INSERT INTO prawo_miejscowe_budowa.kolejka_reczna
                        (klucz, plik_zrodlowy, obszar, powod, szczegoly, stan, bieg)
                    VALUES (%s, %s, 'tekst', %s, %s, 'otwarte', %s)""", (
                    klucz, str(sciezka),
                    "strony obce odciete; zostaje strona brzegowa dzielona z sasiednia pozycja",
                    json.dumps({"bieg_przyciecia": BIEG}), BIEG))
                do_zapisu.append((sciezka, zachowany))
                zapisanych += 1
        for sciezka, zachowany in do_zapisu:
            sciezka.write_text(zachowany, encoding="utf-8")
        print(f"  zapisanych {zapisanych}/{len(plon)} — {time.time() - start:.0f} s", flush=True)
    return zapisanych, start


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true")
    p.add_argument("--wykonaj", action="store_true")
    p.add_argument("--partia", type=int, default=250)
    a = p.parse_args()
    if not (a.na_sucho or a.wykonaj):
        p.error("wskaz --na-sucho albo --wykonaj")
    pol = psycopg.connect(DSN, autocommit=False)
    plon, powody = przemiel(pol)
    print(f"aktow do przyciecia: {len(plon)}")
    print("zostaje w kolejce, powody:")
    for k, v in powody.most_common():
        print(f"  {k}: {v}")
    if a.na_sucho:
        return
    start_biegu = datetime.datetime.now().astimezone()
    zapisanych, start = wykonaj(pol, plon, a.partia)
    metryka = {
        "bieg": BIEG,
        "aktow_przycietych": zapisanych,
        "powody_odrzutu": dict(powody),
        "precyzja_wg_daty_podjecia": 0.9966,
        "precyzja_bez_bramy_przedmiotu": 0.8715,
        "cofniecie": (
            "przywroc pliki z kopia na plik wedle naprawy.sklad_pm_strony_przed_20260917, "
            "przepisz z nich prawo_miejscowe_budowa.tekst_aktu, "
            f"DELETE FROM prawo_miejscowe_budowa.kolejka_reczna WHERE bieg = '{BIEG}'"),
    }
    pol.execute("""
        INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)
        VALUES (%s, %s, %s, now(), %s, %s, %s, %s, 'ok')""", (
        "przyciecie-stron-prawa-miejscowego",
        "baza/naprawy/33_przyciecie_stron_prawa_miejscowego.py",
        start_biegu, len(plon), zapisanych, sum(powody.values()), json.dumps(metryka)))
    pol.commit()
    print(f"zapisano {zapisanych} aktow w {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()

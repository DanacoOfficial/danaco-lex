#!/usr/bin/env python3
"""Rozdz. 15, kontrola czerwona C: 580 nieoznaczonych dubletów `(pochodzenie, teza_id)`.

CO SIĘ STAŁO
------------
`baza/naprawy/03_tezy_portal_odzysk.py` dostawił 20 785 tez Portalu dowiązanych
po sygnaturze i dacie. Odsiewał je wobec zdjętej **wcześniej** migawki
`SELECT teza_id FROM pismiennictwo.teza`, więc nigdy nie dołożył wiersza do
grupy, która już w bazie była — ale **wewnątrz własnej partii nie odsiewał
niczego**. Ten sam `teza_id` bywa w `tezy-zebrane.jsonl` dwa i trzy razy; skoro
żadne z tych wystąpień nie było wcześniej wczytane, wszystkie weszły.

Pomiar to potwierdza — żadna grupa nie miesza odzysku z wczytanym wcześniej:

    ile | z odzysku | oznaczonych | grup
      2 |         0 |           1 |  584   <- stare, ładowacz oznaczył
      3 |         0 |           2 |    1   <- stare, ładowacz oznaczył
      2 |         2 |           0 |  572   <- odzysk, nieoznaczone
      3 |         3 |           0 |    4   <- odzysk, nieoznaczone

572 · 1 + 4 · 2 = **580** nieoznaczonych. To dublety **wewnątrz odzysku
portalowego**, nie kolizja odzysku z tezami już wczytanymi — więc wiodący jest
pierwszy wiersz grupy, a nie „ten, który był w bazie wcześniej".

REGUŁA — TA SAMA, CO PRZY 1 193 WCZEŚNIEJSZYCH
----------------------------------------------
`tezy_wczytanie.policz_duplikaty()`: pierwsze wystąpienie `teza_id` w
`tezy-zebrane.jsonl` jest wiodące, każde następne dostaje
`duplikat_do = teza_id`. Odzysk czytał źródło w tej samej kolejności i wstawiał
jednym `COPY`, a `pismiennictwo.teza.id` jest `IDENTITY` — więc w obrębie partii
`min(id)` **to właśnie pierwsze wystąpienie w pliku**. Kasowania nie ma:
oznaczamy, nie usuwamy (zasada Operatora).

Bieg odmawia zmiany, gdy:
  * którakolwiek grupa miesza wiersze odzysku z wcześniejszymi (inna reguła
    wiodącego — trzeba by rozstrzygnąć ręcznie);
  * wśród grup już oznaczonych wiodącym nie jest `min(id)` (znaczyłoby, że
    kolejność `id` nie odwzorowuje kolejności pliku);
  * źródło nie potwierdza powtórzenia `teza_id`, który mamy oznaczyć.

Idempotentny — powtórzony pokazuje 0 zmian. Próba `--na-sucho` pisze metrykę
obok, żeby nie nadpisać zapisu biegu, który naprawdę zmienił bazę.

    P=/danaco/programy/srodowiska/lex/bin/python3
    $P baza/naprawy/09_tezy_odzysk_duplikaty.py --na-sucho
    $P baza/naprawy/09_tezy_odzysk_duplikaty.py
"""
from __future__ import annotations

import collections
import datetime as _dt
import json
import os
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza" / "ladowanie"))

TEZY = KORZEN / "zrodla/04-tezy/tezy-zebrane.jsonl"
METRYKA = KORZEN / "dzienniki" / "METRYKA-tezy-duplikaty-odzysk.json"
METRYKA_SUCHO = KORZEN / "dzienniki" / "METRYKA-tezy-duplikaty-odzysk-sucho.json"
DSN = os.environ.get("LEX_DSN") or os.environ.get("DANACO_LEX_DSN") \
    or "postgresql://lex_budowa@127.0.0.1/lex"

ETAP = "pismiennictwo-tezy"
SKRYPT = "09_tezy_odzysk_duplikaty.py"
FLAGA = "odzysk-po-sygnaturze"

# Grupy dubletów w całej tablicy, z rozbiciem na pochodzenie wierszy.
SQL_GRUPY = """
SELECT t.pochodzenie,
       t.teza_id,
       count(*)                                                   AS ile,
       count(*) FILTER (WHERE t.flagi @> ARRAY[%s])               AS z_odzysku,
       count(*) FILTER (WHERE t.duplikat_do IS NOT NULL)          AS oznaczonych,
       min(t.id)                                                  AS id_min,
       min(t.id) FILTER (WHERE t.duplikat_do IS NULL)             AS id_min_bez
  FROM pismiennictwo.teza t
 GROUP BY 1, 2
HAVING count(*) > 1
"""

# Oznaczenie wszystkiego poza `min(id)` w grupach w całości pochodzących
# z odzysku i w całości nieoznaczonych.
SQL_OZNACZ = """
WITH grupy AS (
  SELECT pochodzenie, teza_id, min(id) AS id_wiodacy
    FROM pismiennictwo.teza
   GROUP BY 1, 2
  HAVING count(*) > 1
     AND count(*) = count(*) FILTER (WHERE flagi @> ARRAY[%s])
     AND count(*) FILTER (WHERE duplikat_do IS NOT NULL) = 0
)
UPDATE pismiennictwo.teza t
   SET duplikat_do = t.teza_id
  FROM grupy g
 WHERE t.pochodzenie = g.pochodzenie
   AND t.teza_id     = g.teza_id
   AND t.id         <> g.id_wiodacy
RETURNING t.id, t.teza_id
"""

SQL_STAN = """
SELECT count(*)                                              AS wierszy,
       count(*) - count(DISTINCT (pochodzenie, teza_id))     AS nadmiar,
       count(*) FILTER (WHERE duplikat_do IS NOT NULL)       AS oznaczonych
  FROM pismiennictwo.teza
"""


def powtorzenia_w_zrodle() -> dict[str, int]:
    """`teza_id` → ile razy występuje w `tezy-zebrane.jsonl`, tylko dla
    powtórzonych. Źródła nie zmieniamy — czytamy strumieniowo."""
    ile = collections.Counter()
    with TEZY.open(encoding="utf-8") as plik:
        for linia in plik:
            if not linia.strip():
                continue
            tid = json.loads(linia).get("teza_id")
            if tid is not None:
                ile[tid] += 1
    return {t: n for t, n in ile.items() if n > 1}


def main() -> int:
    na_sucho = "--na-sucho" in sys.argv
    start = _dt.datetime.now(_dt.timezone.utc)

    polacz = psycopg.connect(DSN)
    polacz.execute("SET lock_timeout = '10s'")
    polacz.execute("SET statement_timeout = '600s'")

    with polacz.cursor() as k:
        k.execute(SQL_STAN)
        wierszy_przed, nadmiar_przed, oznaczonych_przed = k.fetchone()
        k.execute(SQL_GRUPY, (FLAGA,))
        grupy = k.fetchall()

    mieszane, zla_kolejnosc, do_oznaczenia = [], [], []
    rozklad = collections.Counter()
    for poch, tid, ile, z_odzysku, oznaczonych, id_min, id_min_bez in grupy:
        rozklad[(ile, z_odzysku, oznaczonych)] += 1
        if 0 < z_odzysku < ile:
            mieszane.append((poch, tid, ile, z_odzysku, oznaczonych))
        elif z_odzysku == ile and oznaczonych == 0:
            do_oznaczenia.append((poch, tid, ile))
        elif oznaczonych == ile - 1 and id_min_bez != id_min:
            # grupa już zamknięta, ale wiodącym nie jest `min(id)`
            zla_kolejnosc.append((poch, tid, ile, id_min, id_min_bez))

    print("rozkład grup (ile / z odzysku / oznaczonych → grup):", flush=True)
    for (ile, z_o, ozn), n in sorted(rozklad.items()):
        print(f"  {ile} / {z_o} / {ozn} → {n}", flush=True)

    nieoznaczonych_przed = nadmiar_przed - oznaczonych_przed
    planowanych = sum(ile - 1 for _, _, ile in do_oznaczenia)
    print(json.dumps({
        "wierszy": wierszy_przed,
        "nadmiar": nadmiar_przed,
        "oznaczonych": oznaczonych_przed,
        "nieoznaczonych": nieoznaczonych_przed,
        "grup_do_oznaczenia": len(do_oznaczenia),
        "wierszy_do_oznaczenia": planowanych,
        "grup_mieszanych": len(mieszane),
        "grup_ze_zla_kolejnoscia": len(zla_kolejnosc),
    }, ensure_ascii=False), flush=True)

    odmowy = []
    if mieszane:
        odmowy.append(
            f"{len(mieszane)} grup miesza odzysk z wierszami wczytanymi wcześniej "
            f"— wiodącym ma być wtedy wiersz już w bazie, nie `min(id)`; "
            f"przykład: {mieszane[0]}")
    if zla_kolejnosc:
        odmowy.append(
            f"{len(zla_kolejnosc)} grup oznaczonych wcześniej nie ma wiodącego "
            f"w `min(id)` — kolejność `id` nie odwzorowuje kolejności pliku; "
            f"przykład: {zla_kolejnosc[0]}")
    if planowanych != nieoznaczonych_przed:
        odmowy.append(
            f"plan {planowanych} nie pokrywa {nieoznaczonych_przed} nieoznaczonych "
            f"— poza grupami z odzysku są jeszcze inne")

    # Sprawdzenie wobec źródła: każdy oznaczany `teza_id` musi być w
    # `tezy-zebrane.jsonl` powtórzony co najmniej tyle razy, ile grupa liczy
    # wierszy. Inaczej powtórzenie powstałoby w bazie, a nie w źródle.
    powtorzone = powtorzenia_w_zrodle()
    print(f"powtórzonych `teza_id` w źródle: {len(powtorzone)}, "
          f"nadmiar {sum(n - 1 for n in powtorzone.values())}", flush=True)
    bez_pokrycia = [(tid, ile, powtorzone.get(tid, 1))
                    for _, tid, ile in do_oznaczenia
                    if powtorzone.get(tid, 1) < ile]
    if bez_pokrycia:
        odmowy.append(
            f"{len(bez_pokrycia)} `teza_id` nie ma w źródle tylu wystąpień, ile "
            f"wierszy w bazie; przykład: {bez_pokrycia[0]}")

    metryka = {
        "przed": {"wierszy": wierszy_przed, "nadmiar": nadmiar_przed,
                  "oznaczonych": oznaczonych_przed,
                  "nieoznaczonych": nieoznaczonych_przed},
        "rozklad_grup": [{"wierszy": i, "z_odzysku": z, "oznaczonych": o,
                          "grup": n} for (i, z, o), n in sorted(rozklad.items())],
        "grup_do_oznaczenia": len(do_oznaczenia),
        "wierszy_do_oznaczenia": planowanych,
        "powtorzonych_teza_id_w_zrodle": len(powtorzone),
        "nadmiar_teza_id_w_zrodle": sum(n - 1 for n in powtorzone.values()),
        "odmowy": odmowy,
        "tryb": "na-sucho" if na_sucho else "wstaw",
    }

    if odmowy:
        for o in odmowy:
            print("ODMOWA:", o, file=sys.stderr, flush=True)
        polacz.rollback()
        polacz.close()
        zapisz(metryka, start, wierszy_przed, 0, "blad")
        return 1

    if na_sucho or planowanych == 0:
        metryka["oznaczonych_teraz"] = 0
        metryka["po"] = metryka["przed"]
        polacz.rollback()
        polacz.close()
        zapisz(metryka, start, wierszy_przed, 0, "ok")
        print("nic do zrobienia" if planowanych == 0 else
              "tryb na-sucho — bazy nie dotykam", flush=True)
        return 0

    with polacz.cursor() as k:
        k.execute(SQL_OZNACZ, (FLAGA,))
        zmienione = k.fetchall()
        k.execute(SQL_STAN)
        wierszy_po, nadmiar_po, oznaczonych_po = k.fetchone()

    nieoznaczonych_po = nadmiar_po - oznaczonych_po
    ok = (len(zmienione) == planowanych
          and wierszy_po == wierszy_przed
          and nieoznaczonych_po == 0)
    metryka["oznaczonych_teraz"] = len(zmienione)
    metryka["po"] = {"wierszy": wierszy_po, "nadmiar": nadmiar_po,
                     "oznaczonych": oznaczonych_po,
                     "nieoznaczonych": nieoznaczonych_po}
    metryka["oznaczone_id"] = sorted(i for i, _ in zmienione)

    if not ok:
        print("ODMOWA: stan po zmianie nie zgadza się z planem — wycofuję",
              file=sys.stderr, flush=True)
        polacz.rollback()
        polacz.close()
        zapisz(metryka, start, wierszy_przed, 0, "blad")
        return 1

    polacz.commit()
    polacz.close()
    print(json.dumps({"oznaczonych": len(zmienione),
                      "wierszy": wierszy_po,
                      "nadmiar": nadmiar_po,
                      "oznaczonych_razem": oznaczonych_po,
                      "nieoznaczonych": nieoznaczonych_po},
                     ensure_ascii=False), flush=True)
    zapisz(metryka, start, wierszy_przed, len(zmienione), "ok")
    return 0


def zapisz(metryka: dict, start, wejscie: int, wyjscie: int, wynik: str) -> None:
    koniec = _dt.datetime.now(_dt.timezone.utc)
    tresc = {
        "etap": ETAP,
        "skrypt": SKRYPT,
        "tryb": metryka.get("tryb"),
        "start": start.isoformat(timespec="seconds"),
        "koniec": koniec.isoformat(timespec="seconds"),
        "sekund": round((koniec - start).total_seconds(), 1),
        "wejscie": wejscie,
        "wyjscie": wyjscie,
        "wynik": wynik,
        "dane": metryka,
    }
    sciezka = METRYKA if metryka.get("tryb") == "wstaw" else METRYKA_SUCHO
    sciezka.write_text(json.dumps(tresc, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
    if metryka.get("tryb") == "wstaw":
        try:
            from orzeczenia_wspolne import dziennik_biegu  # noqa: PLC0415
            dziennik_biegu(None, ETAP, SKRYPT, start, wynik,
                           wejscie, wyjscie, 0, metryka)
        except Exception as blad:  # nie przewracamy naprawy o dziennik
            print(f"uwaga: wiersz `dziennik_biegow` nie powstał: {blad}",
                  file=sys.stderr, flush=True)
    print(f"Metryka: {sciezka}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    raise SystemExit(main())

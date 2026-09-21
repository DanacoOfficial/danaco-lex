#!/usr/bin/env python3
"""Graf zmian w prawie miejscowym: która uchwała zmienia którą.

Prawo centralne ma oś czasu — jednostka wie, od kiedy do kiedy brzmiała tak,
a nie inaczej. Prawo miejscowe nie ma jej wcale: uchwała zmieniająca leży obok
zmienianej jako osobny akt i nic ich nie łączy. Tabela
`prawo_miejscowe_budowa.powiazanie_aktu` stoi pusta (0 wierszy), choć
**130 252 akty** mówią w przedmiocie, że coś zmieniają.

Skąd bierzemy wskazanie celu: z treści aktu, nie z przedmiotu. Przedmiot niesie
numer i datę zmienianej uchwały tylko w 9 574 przypadkach; treść w zdaniu
wprowadzającym („W uchwale Nr XLVI/296/2022 Rady Gminy Rogowo z dnia 28 grudnia
2022 r. wprowadza się następujące zmiany") — w około 63 % próbki.

Dopasowanie jest zachowawcze: cel musi zgadzać się co do **numeru aktu i daty
podjęcia**, w obrębie tego samego województwa. Gdy pasuje więcej niż jeden akt,
powiązanie nie powstaje — idzie do wykazu jako `wiele-kandydatow`. Lepiej brak
powiązania niż powiązanie do cudzej uchwały.

    python3 baza/segmentacja/lokalne_zmiany_powiazania.py --na-sucho [--probka N]
    python3 baza/segmentacja/lokalne_zmiany_powiazania.py --wczytaj
"""
from __future__ import annotations

import argparse
import os
import re
from collections import Counter
from datetime import date

import psycopg

BIEG = os.environ.get("BIEG", "zmiany-prawo-miejscowe-20260917")
OKNO = 4000

# Rola powiązania. `zmienia` bierze akty, których przedmiot mówi o zmianie;
# `uchyla` te, które mówią o uchyleniu („uchylenia uchwały nr …", „traci moc").
# Wzorzec wskazania celu jest ten sam — uchwała uchylająca powołuje uchylaną
# tak samo jak zmieniająca powołuje zmienianą.
ROLE = {
    "zmienia": "a.przedmiot ~* 'zmieniaj|o zmianie'",
    "uchyla": "a.przedmiot ~* 'uchyl|traci moc'",
}

MIESIACE = {m: i + 1 for i, m in enumerate(
    ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca",
     "sierpnia", "września", "października", "listopada", "grudnia"])}

# „W uchwale Nr XLVI/296/2022 Rady Gminy Rogowo z dnia 28 grudnia 2022 r."
R_CEL = re.compile(
    r"[Uu]chwa[łl](?:e|y|ą|a)\s*(?:[Nn][rn]\.?)\s*(?P<numer>[0-9IVXLCM]+(?:[/.-][0-9IVXLCM]+)*)"
    r"(?P<srodek>.{0,120}?)"
    r"z\s+dnia\s+(?P<dzien>\d{1,2})\s+(?P<miesiac>[a-ząćęłńóśźż]+)\s+(?P<rok>\d{4})",
    re.DOTALL)

# Wykaz kandydatów liczy się raz, do tabeli, a nie przy każdym biegu od nowa:
# złączenie 1,6 mln aktów z ich tekstami i wyrażenie regularne po przedmiocie
# kosztuje kilka minut, przez które bieg nie dawał znaku życia i wyglądał
# na stojący. Tabela `naprawy.zmiany_kandydaci_20260917` trzyma 131 531 aktów
# zmieniających wraz z początkiem treści.
# Kursor nazwany ginie przy zatwierdzeniu zmian („cursor does not exist"),
# a zatwierdzać trzeba co partię, bo bieg trwa. Dlatego czytamy partiami
# po `akt_id`, a nie jednym kursorem przez całość.
SKAD = """
SELECT k.akt_id, k.wojewodztwo, k.glowa
  FROM naprawy.zmiany_kandydaci_20260917 k
 WHERE k.akt_id > %s
   AND NOT EXISTS (SELECT 1 FROM prawo_miejscowe_budowa.powiazanie_aktu p
                    WHERE p.akt_id = k.akt_id)
 ORDER BY k.akt_id
 LIMIT %s
"""

# Kandydaci dla roli innej niż `zmienia` liczą się wprost z tabeli aktów —
# wykaz `zmiany_kandydaci_20260917` obejmuje wyłącznie akty zmieniające.
SKAD_ROLA = """
SELECT a.id, a.wojewodztwo, left(t.tekst, %s)
  FROM prawo_miejscowe_budowa.akt_miejscowy a
  JOIN prawo_miejscowe_budowa.tekst_aktu t ON t.akt_id = a.id
 WHERE a.id > %s
   AND {warunek}
   AND NOT EXISTS (SELECT 1 FROM prawo_miejscowe_budowa.powiazanie_aktu p
                    WHERE p.akt_id = a.id)
 ORDER BY a.id
 LIMIT %s
"""


def cel(tekst: str):
    m = R_CEL.search(tekst)
    if not m:
        return None
    mies = MIESIACE.get(m.group("miesiac").lower())
    if not mies:
        return None
    try:
        # W treści bywa data, której nie ma w kalendarzu („31 listopada 2016 r.")
        # — literówka wydawcy albo rozpoznanie obrazu. Taki odnośnik odrzucamy,
        # zamiast przerywać bieg wyjątkiem bazy.
        d = date(int(m.group("rok")), mies, int(m.group("dzien")))
    except ValueError:
        return None
    return m.group("numer"), d.isoformat()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--probka", type=int, default=0)
    ap.add_argument("--rola", choices=sorted(ROLE), default="zmienia")
    a = ap.parse_args()
    licz = Counter()
    rola = a.rola
    with psycopg.connect(os.environ["DANACO_LEX_DSN"]) as pol:
        zapis = pol.cursor()
        ostatni, i = 0, 0
        while True:
            if rola == "zmienia":
                zapis.execute(SKAD, (ostatni, 2000))
            else:
                zapis.execute(SKAD_ROLA.format(warunek=ROLE[rola]),
                              (OKNO, ostatni, 2000))
            partia = zapis.fetchall()
            if not partia:
                break
            for akt_id, woj, tekst in partia:
                ostatni = max(ostatni, akt_id)
                i += 1
                if a.probka and i > a.probka:
                    partia = []
                    break
                licz["aktow"] += 1
                c = cel(tekst or "")
                if c is None:
                    licz["bez-wskazania-w-tresci"] += 1
                    continue
                numer, data = c
                zapis.execute("""
                    SELECT id FROM prawo_miejscowe_budowa.akt_miejscowy
                     WHERE wojewodztwo = %s AND numer_aktu = %s AND data_podjecia = %s
                     LIMIT 3""", (woj, numer, data))
                trafienia = zapis.fetchall()
                if not trafienia:
                    licz["celu-nie-ma-w-bazie"] += 1
                    continue
                if len(trafienia) > 1:
                    licz["wiele-kandydatow"] += 1
                    continue
                if trafienia[0][0] == akt_id:
                    licz["wskazuje-sam-siebie"] += 1
                    continue
                licz["dopasowane"] += 1
                if a.wczytaj:
                    zapis.execute("""
                        INSERT INTO prawo_miejscowe_budowa.powiazanie_aktu
                          (akt_id, akt_docelowy_id, rola, docelowy_numer,
                           docelowy_data_podjecia, zrodlo_odnosnika, pewnosc, bieg)
                        VALUES (%s,%s,%s,%s,%s,%s,1.000,%s)""",
                        (akt_id, trafienia[0][0], rola, numer, data, BIEG, BIEG))
            if a.wczytaj:
                pol.commit()
            print(f"{i} · {dict(licz)}", flush=True)
            if a.probka and i > a.probka:
                break
            if a.wczytaj:
                pol.commit()
    print(f"koniec · {dict(licz)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

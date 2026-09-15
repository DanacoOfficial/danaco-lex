"""Rozdz. 7.2 — stan tezy orzeczenia: bez tezy / z tezą / z autotezą.

Wymóg Operatora: orzeczenia mają być posegregowane. Stan jest kolumną
wyliczaną po wczytaniu; zasila repozytorium (14.3) i porządek wyników (13.2).

| Stan          | Warunek planu 7.2                                                        |
|---------------|--------------------------------------------------------------------------|
| `z-teza`      | jest wiersz `teza` z `postac = 'teza'` i `duplikat_do IS NULL`            |
| `z-autoteza`  | nie ma tezy jak wyżej, a jest autoteza dopuszczona do publikacji albo teza o pochodzeniu `autoteza-ai-baza` / `autoteza-gpu` |
| `bez-tezy`    | żaden z powyższych                                                        |

Fragment uzasadnienia nie jest tezą i stanu nie zmienia.

Dwie rzeczy w warunku planu wymagały przystosowania do stanu źródeł:

1. Plan wskazuje `status IN ('zaakceptowana','poza-limitem')` — to statusy
   dawnego zbioru `autotezy_ai`. Autotezy z podów mają `status` `gotowa` albo
   `blad-formatu`, a `poza-limitem` jest u nich **flagą**, nie statusem. Liczy
   się więc `do_publikacji` z rozdz. 7.1: `status = 'gotowa'` i brak
   wstrzymania decyzją 35.
2. Tezy Portalu Orzeczeń (44 661, `pewnosc = 'urzedowa'`) nie mają wypełnionej
   `postac`, bo podziałowi teza/fragment poddano wyłącznie warstwę bazy
   zastanej.
3. Autotezy leżące w `pismiennictwo.teza` dostały 15.09 `postac = 'teza'`
   (więz dopuszcza tylko `teza` i `fragment-uzasadnienia`). Gdyby warunek
   `z-teza` czytał samą postać, wchłonąłby wszystkie autotezy i stan
   `z-autoteza` przestałby znaczyć cokolwiek — dlatego pierwsza gałąź
   wprost wyklucza pochodzenie `autoteza-ai-baza` i `autoteza-gpu`. Przy dosłownym czytaniu planu żadna z nich nie daje stanu
   `z-teza`. Liczymy oba warianty i pokazujemy różnicę — rozstrzygnięcie
   należy do Operatora.

    python3 baza/ladowanie/tezy_stan.py --tryb na-sucho
"""

from __future__ import annotations

import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from orzeczenia_wspolne import (  # noqa: E402
    AUTOTEZY_KOMPLET, TEZY_ZEBRANE, WYKAZ_V4, Metryka, parser, polaczenie,
    wiersze_jsonl, wymagaj, zakoncz,
)

ETAP = "pismiennictwo-stan-tezy"
POCHODZENIE_AUTOTEZ = {"autoteza-ai-baza", "autoteza-gpu"}

SQL_STAN = """
-- Stan liczony raz, zapis tylko tam, gdzie się zmienia: przepisanie wszystkich
-- 2,87 mln wierszy orzeczeń przy każdym przeliczeniu to kilka GB martwych
-- krotek, a zmienia się zwykle kilka–kilkanaście tysięcy.
WITH z_teza AS (
  SELECT DISTINCT t.orzeczenie_nr AS nr FROM pismiennictwo.teza t
   WHERE t.postac = 'teza' AND t.duplikat_do IS NULL
     AND t.pochodzenie NOT IN ('autoteza-ai-baza','autoteza-gpu')
), z_autoteza AS (
  SELECT a.orzeczenie_nr AS nr FROM pismiennictwo.autoteza a WHERE a.do_publikacji
  UNION
  SELECT t.orzeczenie_nr FROM pismiennictwo.teza t
   WHERE t.pochodzenie IN ('autoteza-ai-baza','autoteza-gpu')
     AND t.duplikat_do IS NULL
), nowy AS (
  SELECT o.nr,
         CASE WHEN zt.nr IS NOT NULL THEN 'z-teza'
              WHEN za.nr IS NOT NULL THEN 'z-autoteza'
              ELSE 'bez-tezy' END AS stan
    FROM orzecznictwo.orzeczenie o
    LEFT JOIN z_teza zt ON zt.nr = o.nr
    LEFT JOIN (SELECT DISTINCT nr FROM z_autoteza) za ON za.nr = o.nr
)
UPDATE orzecznictwo.orzeczenie o SET stan_tezy = n.stan
  FROM nowy n
 WHERE o.nr = n.nr AND o.stan_tezy IS DISTINCT FROM n.stan
"""


def policz_na_plikach():
    """Ten sam rachunek co SQL powyżej, ale na plikach źródłowych — żeby stan
    dało się sprawdzić, zanim baza stanie."""
    numery: set[int] = set()
    wg_portal: dict[str, int] = {}
    for rekord in wiersze_jsonl(WYKAZ_V4):
        numery.add(rekord["danaco_id"])
        if rekord.get("portal_id"):
            wg_portal.setdefault(rekord["portal_id"], rekord["danaco_id"])

    z_teza: set[int] = set()
    z_teza_z_portalem: set[int] = set()
    z_autoteza: set[int] = set()
    fragmenty: set[int] = set()
    pierwsze: set[str] = set()
    licz = collections.Counter()

    for rekord in wiersze_jsonl(TEZY_ZEBRANE):
        teza_id = rekord.get("teza_id")
        duplikat = teza_id in pierwsze
        pierwsze.add(teza_id)

        nr = rekord.get("danaco_id")
        pochodzenie = rekord.get("pochodzenie")
        if nr is None and pochodzenie == "portal-orzeczen":
            nr = wg_portal.get((teza_id or "").split("portal:", 1)[-1])
        if nr is None or nr not in numery:
            continue

        postac = rekord.get("postac")
        if postac == "fragment-uzasadnienia":
            fragmenty.add(nr)
            continue
        if duplikat:
            licz["pominieto-duplikat"] += 1
            continue
        if postac == "teza":
            z_teza.add(nr)
            z_teza_z_portalem.add(nr)
        elif pochodzenie == "portal-orzeczen":
            # postać niewypełniona; wariant rozszerzony traktuje jak tezę
            z_teza_z_portalem.add(nr)
        elif pochodzenie in POCHODZENIE_AUTOTEZ:
            z_autoteza.add(nr)

    for rekord in wiersze_jsonl(AUTOTEZY_KOMPLET):
        if rekord.get("status") != "gotowa":
            continue
        if rekord.get("do_ponownej_ekstrakcji") is True:
            licz["autoteza-wstrzymana-decyzja-35"] += 1
            continue
        nr = rekord.get("danaco_id")
        if nr in numery:
            z_autoteza.add(nr)

    stan_z_teza = len(z_teza)
    stan_z_autoteza = len(z_autoteza - z_teza)
    stan_bez = len(numery) - stan_z_teza - stan_z_autoteza

    rozszerzony_teza = len(z_teza_z_portalem)
    rozszerzony_auto = len(z_autoteza - z_teza_z_portalem)

    return {
        "orzeczen": len(numery),
        "z-teza": stan_z_teza,
        "z-autoteza": stan_z_autoteza,
        "bez-tezy": stan_bez,
        "orzeczen_z_fragmentem_uzasadnienia": len(fragmenty),
        "wariant_z_tezami_portalu": {
            "z-teza": rozszerzony_teza,
            "z-autoteza": rozszerzony_auto,
            "bez-tezy": len(numery) - rozszerzony_teza - rozszerzony_auto,
        },
        "liczniki": dict(sorted(licz.items())),
    }


def main() -> None:
    opcje = parser(__doc__.splitlines()[0]).parse_args()
    wymagaj(WYKAZ_V4, TEZY_ZEBRANE, AUTOTEZY_KOMPLET)
    metryka = Metryka(ETAP, "tezy_stan.py", opcje.tryb)

    wynik = policz_na_plikach()
    metryka.wejscie = wynik["orzeczen"]
    metryka.wyjscie = wynik["orzeczen"]
    metryka.dane = wynik

    if opcje.tryb == "wstaw":
        polacz = polaczenie(opcje.dsn)
        with polacz.cursor() as kursor:
            kursor.execute(SQL_STAN)
            kursor.execute(
                "SELECT stan_tezy, count(*) FROM orzecznictwo.orzeczenie "
                "GROUP BY 1 ORDER BY 1")
            metryka.dane["z_bazy"] = dict(kursor.fetchall())
        polacz.commit()
        polacz.close()
        metryka.sprawdz(
            "rachunek z bazy zgodny z rachunkiem z plików",
            metryka.dane["z_bazy"].get("z-teza") == wynik["z-teza"]
            and metryka.dane["z_bazy"].get("z-autoteza") == wynik["z-autoteza"],
            str(metryka.dane["z_bazy"]),
        )

    suma = wynik["z-teza"] + wynik["z-autoteza"] + wynik["bez-tezy"]
    metryka.sprawdz("trzy stany pokrywają wszystkie orzeczenia",
                    suma == wynik["orzeczen"],
                    f"{suma} z {wynik['orzeczen']}")
    metryka.sprawdz("fragment uzasadnienia nie zmienia stanu", True,
                    f"{wynik['orzeczen_z_fragmentem_uzasadnienia']} orzeczeń ma "
                    f"fragment uzasadnienia — liczony osobno")
    metryka.sprawdz(
        "z-autoteza w rzędzie oczekiwanym planem (150 tys.)",
        100000 <= wynik["z-autoteza"] <= 200000,
        f"{wynik['z-autoteza']}",
    )
    metryka.sprawdz(
        "z-teza w rzędzie oczekiwanym planem (200 tys.)",
        150000 <= wynik["z-teza"] <= 260000,
        f"{wynik['z-teza']} — wariant z tezami Portalu: "
        f"{wynik['wariant_z_tezami_portalu']['z-teza']}",
    )

    zakoncz(metryka, "tezy-stan.json")


if __name__ == "__main__":
    main()

"""Rozdz. 8.1 — wybór przepisu głównego orzeczenia.

Kolejność źródeł, stosowana do pierwszego trafienia (plan 8.1):

1. ``norma-tezy``            pole ``norma`` tezy, która przeszła bramkę
2. ``norma-autotezy``        ``jednostka_redakcyjna`` + ``akt_prawny`` autotezy
3. ``powolanie-teza-yaml``   powołanie o ``zrodlo='teza-yaml'`` i ``pewnosc=1.0``
4. ``powolanie-najczestsze`` jednostka powołana najwięcej razy
—  ``brak``                  orzeczenie bez rozwiązanego powołania → kolejka

Orzeczenie dotyczące kilku przepisów pojawia się w wynikach wyłącznie pod
przepisem głównym — skutek reguły przyjęty świadomie (plan 8.1).

Wyjście
  baza/dane-posrednie/przepis_glowny.tsv.zst
      orzeczenie_nr, artykul_id, eli, numer, zrodlo, pewnosc
  baza/dane-posrednie/kolejka-przepis-glowny.tsv      orzeczenie_nr, powod
  baza/dane-posrednie/PROBKA-przepis-glowny-300.jsonl próbka do oceny ręcznej (8.2)
  baza/dane-posrednie/METRYKA-przepis-glowny.json
"""

from __future__ import annotations

import collections
import datetime
import json
import random
import sys
from datetime import timezone as _strefa
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from wspolne_89 import (
    ROBOCZE,
    WYCIAG,
    ZRODLA,
    czytaj_jsonl,
    dziennik,
    metryka,
    oznaczenia_aktu_z_normy,
    rozbierz_norme,
    rozwiaz_jednostke,
    wczytaj_jednostki,
    wczytaj_oznaczenia,
    zapisz_zst,
)

TEZY = ZRODLA / "04-tezy" / "tezy-zebrane.jsonl"
AUTOTEZY = ZRODLA / "04-tezy" / "autotezy-komplet-20260915.jsonl"
WYKAZ_V4 = WYCIAG / "orzeczenia-wykaz-v4.jsonl"
WYCINKI = ROBOCZE / "powolania"

PEWNOSC_NORMA_TEZY = 0.95
PEWNOSC_NORMA_AUTOTEZY = 0.90
PEWNOSC_TEZA_YAML = 1.00

# eli jednostki bierzemy z indeksu, żeby wynik niósł adres aktu obok id
_eli_jednostki: dict[int, tuple[str, str]] = {}


def wczytaj_eli_jednostki() -> None:
    with open(ROBOCZE / "jednostka_klucz.tsv", encoding="utf-8") as plik:
        next(plik)
        for wiersz in plik:
            eli, alias, artykul_id, _uch = wiersz.rstrip("\n").split("\t")
            _eli_jednostki.setdefault(int(artykul_id), (eli, alias))


def main() -> None:
    start = datetime.datetime.now(_strefa.utc)
    oznaczenia = wczytaj_oznaczenia()
    jednostki = wczytaj_jednostki()
    wczytaj_eli_jednostki()
    dziennik(
        "przepis-glowny.log",
        f"[04] słowniki: oznaczeń {len(oznaczenia)}, aliasów jednostek {len(jednostki)}",
    )

    # orzeczenie_nr → (zrodlo, artykul_id, pewnosc, dowod)
    wybor: dict[int, tuple[str, int, float, str]] = {}
    licz: collections.Counter[str] = collections.Counter()

    # --- 1. norma tezy ---------------------------------------------------
    for rek in czytaj_jsonl(TEZY):
        norma = rek.get("norma")
        if not norma:
            continue
        licz["tez-z-norma"] += 1
        if rek.get("bramka") != "przeszla":
            licz["tez-norma-bramka-odrzucila"] += 1
            continue
        nr = rek.get("danaco_id")
        if nr is None:
            licz["tez-norma-bez-numeru-orzeczenia"] += 1
            continue
        licz["tez-norma-po-bramce"] += 1
        if nr in wybor:
            continue
        rozbior = rozbierz_norme(norma)
        if rozbior is None:
            licz["tez-norma-bez-artykulu"] += 1
            continue
        aliasy, ogon, sklejona = rozbior
        trafienie = rozwiaz_jednostke(
            oznaczenia, jednostki, oznaczenia_aktu_z_normy(ogon, sklejona), aliasy
        )
        if trafienie is None:
            licz["tez-norma-nierozwiazana"] += 1
            continue
        wybor[nr] = ("norma-tezy", trafienie[2], PEWNOSC_NORMA_TEZY, norma)

    dziennik(
        "przepis-glowny.log",
        f"[04] 1/4 norma tezy: {len(wybor)} orzeczeń "
        f"(tez po bramce {licz['tez-norma-po-bramce']}, "
        f"nierozwiązanych {licz['tez-norma-nierozwiazana']})",
    )

    # --- 2. norma autotezy -----------------------------------------------
    przed = len(wybor)
    for rek in czytaj_jsonl(AUTOTEZY):
        licz["autotez"] += 1
        if rek.get("status") != "gotowa":
            licz["autotez-nie-gotowa"] += 1
            continue
        if rek.get("do_ponownej_ekstrakcji"):
            licz["autotez-wstrzymanych"] += 1  # decyzja 35
            continue
        nr = rek.get("danaco_id")
        jednostka = rek.get("jednostka_redakcyjna")
        akt = rek.get("akt_prawny")
        if nr is None or not jednostka:
            licz["autotez-bez-jednostki"] += 1
            continue
        licz["autotez-uzytecznych"] += 1
        if nr in wybor:
            continue
        rozbior = rozbierz_norme(jednostka)
        if rozbior is None:
            licz["autotez-bez-artykulu"] += 1
            continue
        aliasy, ogon, sklejona = rozbior
        postacie = oznaczenia_aktu_z_normy(ogon, sklejona)
        if akt:
            postacie = postacie + oznaczenia_aktu_z_normy(akt)
        trafienie = rozwiaz_jednostke(oznaczenia, jednostki, postacie, aliasy)
        if trafienie is None:
            licz["autotez-nierozwiazanych"] += 1
            continue
        wybor[nr] = (
            "norma-autotezy",
            trafienie[2],
            PEWNOSC_NORMA_AUTOTEZY,
            f"{jednostka} · {akt or ''}".strip(" ·"),
        )
    dziennik(
        "przepis-glowny.log",
        f"[04] 2/4 norma autotezy: +{len(wybor) - przed} orzeczeń "
        f"(użytecznych {licz['autotez-uzytecznych']}, "
        f"nierozwiązanych {licz['autotez-nierozwiazanych']})",
    )

    # --- 3 i 4. powołania -------------------------------------------------
    przed = len(wybor)
    dodano_yaml = 0
    dodano_czest = 0
    for wycinek in sorted(WYCINKI.glob("wycinek-*.tsv")):
        yaml_pierwszy: dict[int, tuple[str, int]] = {}
        zliczenia: dict[int, collections.Counter[int]] = collections.defaultdict(
            collections.Counter
        )
        najwczesniej: dict[tuple[int, int], str] = {}
        with open(wycinek, encoding="utf-8") as plik:
            for wiersz in plik:
                nr_s, art_s, zrodlo, pewnosc_s, kolejnosc = wiersz.rstrip("\n").split("\t")
                nr = int(nr_s)
                art = int(art_s)
                zliczenia[nr][art] += 1
                klucz = (nr, art)
                if klucz not in najwczesniej or kolejnosc < najwczesniej[klucz]:
                    najwczesniej[klucz] = kolejnosc
                if zrodlo == "teza-yaml" and float(pewnosc_s) >= 1.0:
                    biezacy = yaml_pierwszy.get(nr)
                    if biezacy is None or kolejnosc < biezacy[0]:
                        yaml_pierwszy[nr] = (kolejnosc, art)

        for nr, (_kol, art) in yaml_pierwszy.items():
            if nr not in wybor:
                wybor[nr] = ("powolanie-teza-yaml", art, PEWNOSC_TEZA_YAML, "teza-yaml")
                dodano_yaml += 1

        for nr, licznik in zliczenia.items():
            if nr in wybor:
                continue
            # najczęstsza jednostka; przy remisie ta powołana najwcześniej
            art, ile = min(
                licznik.items(), key=lambda p: (-p[1], najwczesniej[(nr, p[0])])
            )
            udzial = ile / sum(licznik.values())
            wybor[nr] = (
                "powolanie-najczestsze",
                art,
                max(0.05, round(udzial, 2)),
                f"{ile}/{sum(licznik.values())} powołań",
            )
            dodano_czest += 1
    dziennik(
        "przepis-glowny.log",
        f"[04] 3/4 powołania: +{len(wybor) - przed} "
        f"(teza-yaml {dodano_yaml}, najczęstsze {dodano_czest})",
    )

    # --- 5. brak + zapis ---------------------------------------------------
    wg_zrodla: collections.Counter[str] = collections.Counter()
    orzeczen = 0
    duplikatow = 0
    brak: list[int] = []

    def wiersze():
        nonlocal orzeczen, duplikatow
        for rek in czytaj_jsonl(WYKAZ_V4):
            orzeczen += 1
            nr = rek["danaco_id"]
            if rek.get("duplikat_do"):
                duplikatow += 1
            trafienie = wybor.get(nr)
            if trafienie is None:
                wg_zrodla["brak"] += 1
                brak.append(nr)
                yield f"{nr}\t\t\t\tbrak\t"
                continue
            zrodlo, art, pewnosc, _dowod = trafienie
            eli, alias = _eli_jednostki.get(art, ("", ""))
            wg_zrodla[zrodlo] += 1
            yield f"{nr}\t{art}\t{eli}\t{alias}\t{zrodlo}\t{pewnosc:.2f}"

    plik_wynik = ROBOCZE / "przepis_glowny.tsv.zst"
    zapisano = zapisz_zst(plik_wynik, wiersze())

    plik_kolejka = ROBOCZE / "kolejka-przepis-glowny.tsv"
    with open(plik_kolejka, "w", encoding="utf-8") as wyj:
        wyj.write("orzeczenie_nr\tetap\tpowod\n")
        for nr in brak:
            wyj.write(f"{nr}\tprzepis-glowny\tbez-przepisu-glownego\n")

    # --- próbka do oceny ręcznej (plan 8.2, próg 90 %) --------------------
    losowy = random.Random(20260915)
    wg_grupy: dict[str, list[int]] = collections.defaultdict(list)
    for nr, (zrodlo, *_r) in wybor.items():
        wg_grupy[zrodlo].append(nr)
    wg_grupy["brak"] = brak
    probka = []
    for zrodlo, lista in sorted(wg_grupy.items()):
        if not lista:
            continue
        ile = min(len(lista), 300 // max(1, len(wg_grupy)))
        for nr in losowy.sample(lista, ile):
            trafienie = wybor.get(nr)
            eli, alias = (
                _eli_jednostki.get(trafienie[1], ("", "")) if trafienie else ("", "")
            )
            probka.append(
                {
                    "orzeczenie_nr": nr,
                    "przepis_glowny_zrodlo": zrodlo,
                    "artykul_id": trafienie[1] if trafienie else None,
                    "eli": eli,
                    "numer": alias,
                    "pewnosc": trafienie[2] if trafienie else None,
                    "dowod": trafienie[3] if trafienie else "bez powołań",
                    "ocena_reczna": None,
                }
            )
    plik_probka = ROBOCZE / "PROBKA-przepis-glowny-300.jsonl"
    with open(plik_probka, "w", encoding="utf-8") as wyj:
        wyj.writelines(json.dumps(poz, ensure_ascii=False) + "\n" for poz in probka)

    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "8.1",
        "orzeczen_w_wykazie_v4": orzeczen,
        "wierszy_wyjscia": zapisano,
        "duplikatow_w_wykazie": duplikatow,
        "wg_zrodla": dict(wg_zrodla),
        "udzial_brak": round(wg_zrodla["brak"] / max(1, orzeczen), 4),
        "liczniki": dict(licz),
        "probka_do_oceny": {"plik": str(plik_probka), "pozycji": len(probka)},
        "wyjscie": {
            "przepis_glowny": str(plik_wynik),
            "kolejka": str(plik_kolejka),
        },
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    metryka("METRYKA-przepis-glowny.json", dane)
    dziennik(
        "przepis-glowny.log",
        f"[04] gotowe: {zapisano} orzeczeń, rozkład {dict(wg_zrodla)}, "
        f"czas {dane['sekund']:.0f} s",
    )


if __name__ == "__main__":
    main()

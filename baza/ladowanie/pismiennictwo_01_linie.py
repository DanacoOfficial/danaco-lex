"""Rozdz. 9.2 — linie orzecznicze źródłowe i budowane.

Źródłowa
  ``pismiennictwo/linie.0001.jsonl.zst`` + ``linia_orzeczenia.0001.jsonl.zst``
  + teksty ``zrodla/linie-orzecznicze/*.md``. Pary wiążą orzeczenie przez
  ``lex_nr`` (to **stare id bazy zastanej**) albo przez sygnaturę z wykazu v4.
  Para bez odwzorowania → kolejka ``linia-orzeczenie-bez-dopasowania``.

Budowana
  Dla każdej jednostki z co najmniej ``PROG_LINII`` orzeczeniami o tym przepisie
  głównym, połączonymi cytowaniami w jedną składową spójną, powstaje wiersz
  ``rodzaj = 'budowana'`` z orzeczeniem wiodącym (najczęściej cytowanym
  w składowej) i orzeczeniami uporządkowanymi po dacie. Linia budowana to wynik
  zapytania zapisany w tabeli — niesie wyłącznie numery, daty i krawędzie.

Przypięcie do przepisu
  ``jednostka_id`` linii źródłowej to przepis główny orzeczenia wiodącego, gdy
  ``PROG_ZGODNOSCI`` orzeczeń linii ma ten sam przepis główny; inaczej kolejka
  ``linia-bez-przepisu``.

Wyjście
  bazy/robocze/linia.tsv.zst              linia_id, rodzaj, tytul, autor, rok, status,
                                          dziedzina, artykul_id, eli, numer,
                                          orzeczenie_wiodace, orzeczen, plik_tekstu
  bazy/robocze/linia_orzeczenie.tsv.zst   linia_id, orzeczenie_nr, pozycja, sposob
  bazy/robocze/kolejka-linie.tsv
  bazy/robocze/METRYKA-linie.json
"""

from __future__ import annotations

import collections
import datetime
import re
import sys
from datetime import timezone as _strefa
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from wspolne_89 import (
    ROBOCZE,
    WYCIAG,
    ZRODLA,
    czytaj_json_zst,
    czytaj_jsonl,
    czytaj_zst,
    dziennik,
    metryka,
    wczytaj_mape_id,
    zapisz_zst,
)

LINIE = WYCIAG / "pismiennictwo" / "linie.0001.jsonl.zst"
LINIA_ORZECZENIA = WYCIAG / "pismiennictwo" / "linia_orzeczenia.0001.jsonl.zst"
TEKSTY = ZRODLA / "05-linie-orzecznicze" / "teksty-md"
WYKAZ_V4 = WYCIAG / "orzeczenia-wykaz-v4.jsonl"

PROG_LINII = 3          # [DO DECYZJI OPERATORA] — plan 9.2
PROG_ZGODNOSCI = 0.60   # plan 9.2


class Zbiory:
    """Union-find po numerach orzeczeń."""

    def __init__(self) -> None:
        self.rodzic: dict[int, int] = {}

    def znajdz(self, x: int) -> int:
        r = self.rodzic.setdefault(x, x)
        while r != self.rodzic[r]:
            self.rodzic[r] = self.rodzic[self.rodzic[r]]
            r = self.rodzic[r]
        return r

    def polacz(self, a: int, b: int) -> None:
        ra, rb = self.znajdz(a), self.znajdz(b)
        if ra != rb:
            self.rodzic[rb] = ra


def wczytaj_przepis_glowny() -> tuple[dict[int, int], dict[int, tuple[str, str]]]:
    """orzeczenie_nr → artykul_id oraz artykul_id → (eli, numer)."""
    pg: dict[int, int] = {}
    opis: dict[int, tuple[str, str]] = {}
    for wiersz in czytaj_zst(ROBOCZE / "przepis_glowny.tsv.zst"):
        czesci = wiersz.rstrip("\n").split("\t")
        if len(czesci) < 5 or not czesci[1]:
            continue
        nr, art, eli, numer = int(czesci[0]), int(czesci[1]), czesci[2], czesci[3]
        pg[nr] = art
        opis.setdefault(art, (eli, numer))
    return pg, opis


def wczytaj_wplyw() -> dict[int, int]:
    wplyw: dict[int, int] = {}
    with open(ROBOCZE / "graf-wplyw.tsv", encoding="utf-8") as plik:
        next(plik)
        for wiersz in plik:
            nr, ile = wiersz.rstrip("\n").split("\t")
            wplyw[int(nr)] = int(ile)
    return wplyw


def main() -> None:
    start = datetime.datetime.now(_strefa.utc)
    mapa_id = wczytaj_mape_id()
    przepis_glowny, opis_jednostki = wczytaj_przepis_glowny()
    wplyw = wczytaj_wplyw()
    dziennik(
        "pismiennictwo.log",
        f"[linie] przepis główny dla {len(przepis_glowny)} orzeczeń, "
        f"wpływ dla {len(wplyw)}",
    )

    # sygnatura znormalizowana → numer (rezerwowe odwzorowanie par)
    po_sygnaturze: dict[str, int] = {}
    daty: dict[int, str] = {}
    for rek in czytaj_jsonl(WYKAZ_V4):
        nr = rek["danaco_id"]
        daty[nr] = rek.get("data_wyroku") or ""
        syg = rek.get("sygnatura_norm") or rek.get("sygnatura")
        if syg:
            po_sygnaturze.setdefault(syg, nr)

    licz: collections.Counter[str] = collections.Counter()
    kolejka: list[tuple[str, str, str]] = []

    # --- linie źródłowe --------------------------------------------------
    naglowki = {rek["id"]: rek for rek in czytaj_json_zst(LINIE)}
    pary: dict[int, list[tuple[int, str]]] = collections.defaultdict(list)
    for rek in czytaj_json_zst(LINIA_ORZECZENIA):
        licz["par-wejscia"] += 1
        nr = None
        sposob = ""
        lex = rek.get("lex_nr")
        if lex is not None:
            try:
                nr = mapa_id.get(int(lex))
                sposob = "lex_nr"
            except (TypeError, ValueError):
                nr = None
        if nr is None and rek.get("sygnatura"):
            nr = po_sygnaturze.get(rek["sygnatura"])
            sposob = "sygnatura"
        if nr is None:
            licz["par-bez-dopasowania"] += 1
            kolejka.append(
                (
                    f"linia:{rek['linia_id']}",
                    "linia-orzeczenie-bez-dopasowania",
                    f"lex_nr={lex} sygnatura={rek.get('sygnatura')}",
                )
            )
            continue
        licz[f"par-po-{sposob}"] += 1
        pary[rek["linia_id"]].append((nr, sposob))

    # teksty źródłowe: nazwa pliku zaczyna się numerem linii
    teksty: dict[int, str] = {}
    if TEKSTY.exists():
        for plik in TEKSTY.glob("*.md"):
            dop = re.match(r"^(\d+)_", plik.name)
            if dop:
                teksty[int(dop.group(1))] = plik.name
    licz["tekstow-md"] = len(teksty)

    wiersze_linii: list[str] = []
    wiersze_par: list[str] = []
    licz["linii-naglowkow"] = len(naglowki)
    # rozkład zgodności: jaki udział orzeczeń linii dzieli jeden przepis główny
    zgodnosc_hist: collections.Counter[str] = collections.Counter()
    pokrycie_hist: collections.Counter[str] = collections.Counter()

    for linia_id, naglowek in sorted(naglowki.items()):
        lista = [nr for nr, _s in pary.get(linia_id, [])]
        lista = list(dict.fromkeys(lista))
        if not lista:
            licz["linii-bez-orzeczen"] += 1
            kolejka.append(
                (f"linia:{linia_id}", "linia-bez-orzeczen", "zero par odwzorowanych")
            )
        if lista:
            z_przepisem = [przepis_glowny[n] for n in lista if n in przepis_glowny]
            pokrycie_hist[f"{int(10 * len(z_przepisem) / len(lista)) * 10}%"] += 1
            if z_przepisem:
                _art, ile = collections.Counter(z_przepisem).most_common(1)[0]
                zgodnosc_hist[f"{int(10 * ile / len(lista)) * 10}%"] += 1
            else:
                zgodnosc_hist["0%"] += 1
        # orzeczenie wiodące: najczęściej cytowane w linii
        wiodace = max(lista, key=lambda n: (wplyw.get(n, 0), n)) if lista else None
        # przypięcie do przepisu
        artykul_id = ""
        eli = numer = ""
        if wiodace is not None:
            kandydat = przepis_glowny.get(wiodace)
            if kandydat is not None:
                zgodnych = sum(1 for n in lista if przepis_glowny.get(n) == kandydat)
                if zgodnych / len(lista) >= PROG_ZGODNOSCI:
                    artykul_id = str(kandydat)
                    eli, numer = opis_jednostki.get(kandydat, ("", ""))
                    licz["linii-zrodlowych-z-przepisem"] += 1
                else:
                    kolejka.append(
                        (
                            f"linia:{linia_id}",
                            "linia-bez-przepisu",
                            (
                                f"zgodnych {zgodnych}/{len(lista)} "
                                f"poniżej progu {PROG_ZGODNOSCI}"
                            ),
                        )
                    )
            else:
                kolejka.append(
                    (
                        f"linia:{linia_id}",
                        "linia-bez-przepisu",
                        "orzeczenie wiodące bez przepisu głównego",
                    )
                )
        licz["linii-zrodlowych"] += 1
        wiersze_linii.append(
            "\t".join(
                [
                    f"zrodlowa:{linia_id}",
                    "zrodlowa",
                    (naglowek.get("tytul") or "").replace("\t", " "),
                    (naglowek.get("autor") or "").replace("\t", " "),
                    str(naglowek.get("rok") or ""),
                    str(naglowek.get("status") or ""),
                    str(naglowek.get("dziedzina") or ""),
                    artykul_id,
                    eli,
                    numer,
                    str(wiodace or ""),
                    str(len(lista)),
                    teksty.get(linia_id, ""),
                ]
            )
        )
        for pozycja, nr in enumerate(
            sorted(lista, key=lambda n: (daty.get(n) or "", n)), 1
        ):
            wiersze_par.append(f"zrodlowa:{linia_id}\t{nr}\t{pozycja}\tzrodlowa")

    # --- linie budowane ---------------------------------------------------
    zbiory = Zbiory()
    krawedzi_w_grupie = 0
    for wiersz in czytaj_zst(ROBOCZE / "cytowanie.tsv.zst"):
        a_s, b_s, _p, _z = wiersz.rstrip("\n").split("\t")
        a, b = int(a_s), int(b_s)
        pa = przepis_glowny.get(a)
        if pa is None or pa != przepis_glowny.get(b):
            continue
        krawedzi_w_grupie += 1
        zbiory.polacz(a, b)

    skladowe: dict[int, list[int]] = collections.defaultdict(list)
    for nr in list(zbiory.rodzic):
        skladowe[zbiory.znajdz(nr)].append(nr)

    budowanych = 0
    rozklad: collections.Counter[int] = collections.Counter()
    for korzen, czlonkowie in skladowe.items():
        if len(czlonkowie) < PROG_LINII:
            continue
        artykul_id = przepis_glowny[czlonkowie[0]]
        wiodace = max(czlonkowie, key=lambda n: (wplyw.get(n, 0), n))
        budowanych += 1
        rozklad[min(len(czlonkowie), 50)] += 1
        eli, numer = opis_jednostki.get(artykul_id, ("", ""))
        linia_klucz = f"budowana:{artykul_id}:{korzen}"
        wiersze_linii.append(
            "\t".join(
                [
                    linia_klucz,
                    "budowana",
                    "",
                    "",
                    "",
                    "",
                    "",
                    str(artykul_id),
                    eli,
                    numer,
                    str(wiodace),
                    str(len(czlonkowie)),
                    "",
                ]
            )
        )
        for pozycja, nr in enumerate(
            sorted(czlonkowie, key=lambda n: (daty.get(n) or "", n)), 1
        ):
            wiersze_par.append(f"{linia_klucz}\t{nr}\t{pozycja}\tbudowana")

    plik_linia = ROBOCZE / "linia.tsv.zst"
    zapisz_zst(plik_linia, iter(wiersze_linii))
    plik_pary = ROBOCZE / "linia_orzeczenie.tsv.zst"
    zapisz_zst(plik_pary, iter(wiersze_par))
    plik_kolejka = ROBOCZE / "kolejka-linie.tsv"
    with open(plik_kolejka, "w", encoding="utf-8") as wyj:
        wyj.write("klucz\tpowod\tszczegol\n")
        wyj.writelines(f"{klucz}\t{powod}\t{szczegol}\n" for klucz, powod, szczegol in kolejka)

    # sprawdzenie planu: dla art. 415 k.c. ma istnieć linia budowana
    art415 = [
        w
        for w in wiersze_linii
        if w.startswith("budowana:") and "\tDU/1964/93\t415\t" in w
    ]

    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "9.2",
        "prog_linii_budowanej": PROG_LINII,
        "prog_zgodnosci_przepisu": PROG_ZGODNOSCI,
        "linii_zrodlowych": licz["linii-zrodlowych"],
        "linii_zrodlowych_z_przepisem": licz["linii-zrodlowych-z-przepisem"],
        "linii_budowanych": budowanych,
        "par_wejscia": licz["par-wejscia"],
        "par_odwzorowanych": licz["par-po-lex_nr"] + licz["par-po-sygnatura"],
        "par_po_lex_nr": licz["par-po-lex_nr"],
        "par_po_sygnaturze": licz["par-po-sygnatura"],
        "par_bez_dopasowania": licz["par-bez-dopasowania"],
        "tekstow_md": licz["tekstow-md"],
        "krawedzi_w_obrebie_przepisu": krawedzi_w_grupie,
        "rozklad_wielkosci_skladowych": dict(sorted(rozklad.items())),
        "w_kolejce": len(kolejka),
        "diagnoza_przypiecia_zrodlowych": {
            "udzial_orzeczen_linii_z_przepisem_glownym": dict(sorted(pokrycie_hist.items())),
            "najwiekszy_udzial_jednego_przepisu_w_linii": dict(sorted(zgodnosc_hist.items())),
            "uwaga": (
                "Próg 60 % z planu 9.2 przechodzi garść linii: linia źródłowa "
                "grupuje orzeczenia wokół zagadnienia, nie wokół jednego "
                "przepisu, a przepis główny 1,92 mln orzeczeń pochodzi "
                "z powołania najczęstszego. Próg jest do decyzji Operatora."
            ),
        },
        "linii_budowanych_dla_art_415_kc": len(art415),
        "wyjscie": {
            "linia": str(plik_linia),
            "linia_orzeczenie": str(plik_pary),
            "kolejka": str(plik_kolejka),
        },
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    metryka("METRYKA-linie.json", dane)
    dziennik(
        "pismiennictwo.log",
        f"[linie] źródłowych {licz['linii-zrodlowych']} "
        f"(z przepisem {licz['linii-zrodlowych-z-przepisem']}), "
        f"budowanych {budowanych}, par {dane['par_odwzorowanych']}/"
        f"{licz['par-wejscia']}, art. 415 k.c.: {len(art415)} linii",
    )


if __name__ == "__main__":
    main()

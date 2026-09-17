"""Rozdz. 9.2 — linie orzecznicze wedle decyzji 44 i 45 Operatora (15.09.2026).

Definicja obowiązująca (decyzja 44)
  **Cytowanie samo w sobie jest wiązaniem.** Jeśli orzeczenie jest cytowane
  przez inne orzeczenie sądu, to już jest linia orzecznicza — jedno cytowanie
  wystarczy. Linia = orzeczenie cytowane (wiodące) + wszystkie orzeczenia,
  które je cytują. Zmiany wobec poprzedniego przebiegu:

  * ``PROG_LINII``: 3 → **1**;
  * **wymóg wspólnego przepisu głównego znika** — linia powstaje z grafu
    cytowań, nie ze zgodności przepisu. Przepis główny orzeczenia wiodącego
    zostaje przy linii jako opis, nie jako warunek;
  * linie źródłowe (1 115 ze starej bazy) przestają być głównym nośnikiem —
    zostają jako materiał dodatkowy, oznaczone ``pochodzenie``.

Miernik dopasowania wiązania (decyzja 45)
  Wiązania w linii nie są równe. Przy każdym zapisujemy miernik 0–1 liczony
  wyłącznie z danych, które mamy:

  =========================  ====  ==========================================
  składnik                   waga  źródło
  =========================  ====  ==========================================
  siła przesłanki krawędzi   0,40  ``przeslanka`` z grafu v3; tor surowy bierze
                                   własną ``pewnosc``
  wspólny przepis główny     0,20  ``baza/dane-posrednie/przepis_glowny.tsv.zst``
  zgodność gałęzi prawa      0,15  ``galaz`` z wykazu v4
  ranga organu cytującego    0,15  ``organ`` z wykazu v4
  świeżość cytowania         0,10  ``data_wyroku`` cytującego
  =========================  ====  ==========================================

  Wiązanie o mierniku ≥ ``PROG_MIERNIKA`` jest **mocno dopasowane**; linia
  z co najmniej ``PROG_UGRUNTOWANIA`` takimi wiązaniami dostaje status
  **ugruntowanej**. Orzeczenia w linii idą po mierniku malejąco, więc pozycje
  1–10 to wprost „najbardziej dopasowane połączenia" z decyzji 45.

Ranking a wiązanie
  Do miar wpływu (``cytowan_rankingowych``, wybór orzeczenia wiodącego linii
  źródłowej) wchodzą **wyłącznie** krawędzie toru surowego oraz krawędzie v3
  o przesłance wiodącej ``data-pelna``, ``rodzaj`` albo
  ``jedyny-wyrok-lub-uchwala`` (80 640 w pliku v3, precyzja ~78 % z próbki 300).
  Przesłanki słabsze **tworzą wiązanie** — decyzja 44 nie stawia im warunku —
  ale są rozróżnialne polem ``przeslanka`` przy wiązaniu i nie liczą się do
  rankingu ani do progu ugruntowania.

Co zakłada linię, a co ją tylko zasila (``SLABE_ZAKLADAJA_LINIE``)
  Liczba linii z decyzji 44 — **552 351** — to liczba orzeczeń cytowanych
  w grafie rozdz. 9.1 (4 365 942 krawędzie). Linię zakłada więc wyłącznie
  krawędź tego grafu. Krawędź v3 o słabej przesłance jest *domysłem*, które
  orzeczenie autor miał na myśli: dokłada wiązanie do linii już istniejącej,
  ale sama linii nie zakłada — inaczej powstałoby 56 154 linii opartych
  wyłącznie na domyśle i wynik rozminąłby się z decyzją 44 (608 501 zamiast
  552 351). Przełącznik ``SLABE_ZAKLADAJA_LINIE`` pozwala to odwrócić;
  metryka podaje obie liczby niezależnie od jego ustawienia.

Wejście
  baza/dane-posrednie/cytowanie.tsv.zst            graf rozdz. 9.1: tor surowy + mocne v3
  zrodla/wyciag/naprawa/graf-cytowan-v3/…   przesłanki krawędzi, w tym słabe
  baza/dane-posrednie/przepis_glowny.tsv.zst       przepis główny orzeczenia (opis + miernik)
  zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl   data, gałąź, organ, sygnatura
  zrodla/wyciag/pismiennictwo/linie…        1 115 linii źródłowych ze starej bazy

Wyjście
  baza/dane-posrednie/linia.tsv.zst              klucz, rodzaj, pochodzenie, tytul, autor,
                                          rok, status, dziedzina, artykul_id, eli,
                                          numer, orzeczenie_wiodace, orzeczen,
                                          cytowan, cytowan_rankingowych,
                                          wiazan_mocnych, ugruntowana, plik_tekstu
  baza/dane-posrednie/linia_orzeczenie.tsv.zst   klucz, orzeczenie_nr, pozycja, sposob,
                                          przeslanka, do_rankingu, miernik
  baza/dane-posrednie/kolejka-linie.tsv
  baza/dane-posrednie/METRYKA-linie.json
"""

from __future__ import annotations

import collections
import datetime
import json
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
    czytaj_zst,
    dziennik,
    metryka,
    wczytaj_mape_id,
    zapisz_zst,
)

try:  # orjson jest w środowisku python-lex; json wystarczy, tylko wolniej
    import orjson

    def _wczytaj(wiersz: bytes) -> dict:
        return orjson.loads(wiersz)

except ImportError:  # pragma: no cover

    def _wczytaj(wiersz: bytes) -> dict:
        return json.loads(wiersz)


LINIE = WYCIAG / "pismiennictwo" / "linie.0001.jsonl.zst"
LINIA_ORZECZENIA = WYCIAG / "pismiennictwo" / "linia_orzeczenia.0001.jsonl.zst"
TEKSTY = ZRODLA / "05-linie-orzecznicze" / "teksty-md"
WYKAZ_V4 = WYCIAG / "orzeczenia-wykaz-v4.jsonl"
GRAF_V3 = WYCIAG / "naprawa" / "graf-cytowan-v3" / "krawedzie-v3-rozstrzygniecia.jsonl.zst"
KRAWEDZIE = ROBOCZE / "cytowanie.tsv.zst"

PROG_LINII = 1            # decyzja 44 — jedno cytowanie wystarczy
PROG_MIERNIKA = 0.70      # wiązanie mocno dopasowane (decyzja 45)
PROG_UGRUNTOWANIA = 6     # 6–10 mocnych wiązań = linia ugruntowana (decyzja 45)

# Linię zakłada krawędź grafu rozdz. 9.1 (552 351 orzeczeń cytowanych = liczba
# linii z decyzji 44). Słaba przesłanka v3 dokłada wiązanie do linii istniejącej,
# ale sama jej nie zakłada — patrz docstring.
SLABE_ZAKLADAJA_LINIE = False

WAGI = {
    "przeslanka": 0.40,
    "przepis": 0.20,
    "galaz": 0.15,
    "ranga": 0.15,
    "swiezosc": 0.10,
}

# kod przesłanki w spakowanym wiązaniu; 0–3 wchodzą do rankingu
KOD_PRZESLANKI = {
    "surowe": 0,
    "data-pelna": 1,
    "rodzaj": 2,
    "jedyny-wyrok-lub-uchwala": 3,
    "najblizsza-wczesniejsza-data": 4,
    "miasto-sadu": 5,
    "rok": 6,
    "organ": 7,
    "ten-sam-sad-co-cytujacy": 8,
}
KOD_SLABA_INNA = 9
NAZWA_PRZESLANKI = {kod: nazwa for nazwa, kod in KOD_PRZESLANKI.items()}
NAZWA_PRZESLANKI[KOD_SLABA_INNA] = "inna-slaba"
KODY_RANKINGOWE = frozenset({0, 1, 2, 3})

# siła przesłanki; tor surowy (kod 0) bierze pewnosc zapisaną przy krawędzi
SILA_PRZESLANKI = {1: 0.95, 2: 0.90, 3: 0.80}
SILA_SLABEJ = 0.40

RANGA_ORGANU = {
    "SN": 1.00,
    "TK": 1.00,
    "NSA": 1.00,
    "TSUE": 1.00,
    "ETPCz": 1.00,
    "SA": 0.85,
    "WSA": 0.85,
    "SO": 0.65,
    "KIO": 0.65,
    "SR": 0.45,
}
RANGA_DOMYSLNA = 0.50

MNOZNIK = 2048  # cytujacy * MNOZNIK + pewnosc(0–100) * 16 + kod(0–15)


def _kubelek(ile: int) -> str:
    for prog, etykieta in (
        (1, "1"),
        (2, "2"),
        (3, "3"),
        (4, "4"),
        (5, "5"),
        (10, "6-10"),
        (20, "11-20"),
        (50, "21-50"),
        (100, "51-100"),
        (500, "101-500"),
        (1000, "501-1000"),
    ):
        if ile <= prog:
            return etykieta
    return "powyzej-1000"


def _swiezosc(data_int: int) -> float:
    if not data_int:
        return 0.5
    rok = data_int // 10000
    return min(1.0, max(0.2, (rok - 1995) / 30.0))


# ------------------------------------------------------------------ wejście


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


def wczytaj_wykaz(
    sygnatury_szukane: set[str],
) -> tuple[dict[int, int], dict[int, int], dict[int, float], dict[str, int]]:
    """data (YYYYMMDD), kod gałęzi, ranga organu oraz mapa szukanych sygnatur."""
    daty: dict[int, int] = {}
    galezie: dict[int, int] = {}
    rangi: dict[int, float] = {}
    po_sygnaturze: dict[str, int] = {}
    kody_galezi: dict[str, int] = {}
    with open(WYKAZ_V4, "rb") as plik:
        for wiersz in plik:
            if not wiersz.strip():
                continue
            rek = _wczytaj(wiersz)
            nr = rek["danaco_id"]
            data = rek.get("data_wyroku") or ""
            if len(data) >= 10:
                try:
                    daty[nr] = int(data[:4] + data[5:7] + data[8:10])
                except ValueError:
                    pass
            galaz = rek.get("galaz")
            if galaz:
                kod = kody_galezi.get(galaz)
                if kod is None:
                    kod = kody_galezi[galaz] = len(kody_galezi) + 1
                galezie[nr] = kod
            ranga = RANGA_ORGANU.get(rek.get("organ") or "")
            if ranga is not None:
                rangi[nr] = ranga
            if sygnatury_szukane:
                syg = rek.get("sygnatura_norm") or rek.get("sygnatura")
                if syg and syg in sygnatury_szukane and syg not in po_sygnaturze:
                    po_sygnaturze[syg] = nr
    return daty, galezie, rangi, po_sygnaturze


def wczytaj_przeslanki_v3() -> tuple[dict[tuple[int, int], int], list[tuple[int, int, int, int]]]:
    """(cytujące, cytowane) → kod przesłanki oraz lista krawędzi słabych."""
    przeslanki: dict[tuple[int, int], int] = {}
    slabe: list[tuple[int, int, int, int]] = []
    for wiersz in czytaj_zst(GRAF_V3):
        if not wiersz.strip():
            continue
        rek = json.loads(wiersz)
        cel = rek.get("cel_danaco_id")
        if cel is None:
            continue
        zrodlo = rek.get("zrodlo_kanoniczny_danaco_id") or rek.get("zrodlo_danaco_id")
        if zrodlo is None or zrodlo == cel:
            continue
        wiodaca = (rek.get("przeslanka") or "").split("+", 1)[0]
        kod = KOD_PRZESLANKI.get(wiodaca, KOD_SLABA_INNA)
        przeslanki[(zrodlo, cel)] = kod
        if kod not in KODY_RANKINGOWE:
            pewnosc = round(float(rek.get("pewnosc") or 0.45) * 100)
            slabe.append((zrodlo, cel, pewnosc, kod))
    return przeslanki, slabe


# ------------------------------------------------------------------- główna


def main() -> None:
    start = datetime.datetime.now(_strefa.utc)
    licz: collections.Counter[str] = collections.Counter()
    kolejka: list[tuple[str, str, str]] = []

    # --- pary linii źródłowych (najpierw, żeby wiedzieć, jakich sygnatur szukać)
    mapa_id = wczytaj_mape_id()
    pary_surowe: list[tuple[int, object, str]] = []
    sygnatury_szukane: set[str] = set()
    for rek in czytaj_json_zst(LINIA_ORZECZENIA):
        licz["par-wejscia"] += 1
        syg = rek.get("sygnatura") or ""
        pary_surowe.append((rek["linia_id"], rek.get("lex_nr"), syg))
        if syg:
            sygnatury_szukane.add(syg)
    dziennik("pismiennictwo.log", f"[linie] par źródłowych na wejściu: {licz['par-wejscia']}")

    przepis_glowny, opis_jednostki = wczytaj_przepis_glowny()
    dziennik("pismiennictwo.log", f"[linie] przepis główny dla {len(przepis_glowny)} orzeczeń")

    daty, galezie, rangi, po_sygnaturze = wczytaj_wykaz(sygnatury_szukane)
    dziennik(
        "pismiennictwo.log",
        f"[linie] wykaz v4: daty {len(daty)}, gałęzie {len(galezie)}, "
        f"rangi {len(rangi)}, sygnatur dopasowanych {len(po_sygnaturze)}",
    )

    przeslanki_v3, slabe_v3 = wczytaj_przeslanki_v3()
    dziennik(
        "pismiennictwo.log",
        f"[linie] graf v3: przesłanek {len(przeslanki_v3)}, krawędzi słabych {len(slabe_v3)}",
    )

    # --- wiązania: cytowane → [cytujący * MNOZNIK + pewnosc * 16 + kod] -----
    wiazania: dict[int, list[int]] = collections.defaultdict(list)
    wplyw_rank: collections.Counter[int] = collections.Counter()
    rozklad_kodow: collections.Counter[str] = collections.Counter()

    for wiersz in czytaj_zst(KRAWEDZIE):
        a_s, b_s, p_s, zrodlo = wiersz.rstrip("\n").split("\t")
        a, b = int(a_s), int(b_s)
        pewnosc = round(float(p_s) * 100)
        if zrodlo == "surowe":
            kod = 0
        else:
            kod = przeslanki_v3.get((a, b), -1)
            if kod < 0:
                licz["v3-bez-odczytanej-przeslanki"] += 1
                kod = KOD_SLABA_INNA
        wiazania[b].append(a * MNOZNIK + pewnosc * 16 + kod)
        rozklad_kodow[NAZWA_PRZESLANKI[kod]] += 1
        licz["krawedzi-grafu"] += 1
        if kod in KODY_RANKINGOWE:
            wplyw_rank[b] += 1
            licz["krawedzi-rankingowych"] += 1
    dziennik(
        "pismiennictwo.log",
        f"[linie] graf rozdz. 9.1: {licz['krawedzi-grafu']} krawędzi, "
        f"{licz['krawedzi-rankingowych']} rankingowych, "
        f"{len(wiazania)} orzeczeń cytowanych",
    )
    licz["orzeczen-cytowanych-graf-rankingowy"] = len(wiazania)

    # --- krawędzie o słabej przesłance: wiążą, ale nie rankują --------------
    slabe_po_celu: dict[int, list[tuple[int, int, int]]] = collections.defaultdict(list)
    for a, b, pewnosc, kod in slabe_v3:
        slabe_po_celu[b].append((a, pewnosc, kod))
    for b, lista in slabe_po_celu.items():
        if b not in wiazania and not SLABE_ZAKLADAJA_LINIE:
            # cel nie jest cytowany w grafie rozdz. 9.1 — sama słaba przesłanka
            # linii nie zakłada (decyzja 44 liczy linie z tego grafu)
            licz["slabe-poza-grafem-wiazan-pominietych"] += len(lista)
            licz["linii-ktore-zalozylaby-sama-slaba-przeslanka"] += 1
            continue
        istniejace = {w // MNOZNIK for w in wiazania.get(b, ())}
        for a, pewnosc, kod in lista:
            if a in istniejace:
                licz["slabe-para-juz-w-grafie"] += 1
                continue
            istniejace.add(a)
            wiazania[b].append(a * MNOZNIK + pewnosc * 16 + kod)
            rozklad_kodow[NAZWA_PRZESLANKI[kod]] += 1
            licz["krawedzi-slabych-dolozonych"] += 1
    dziennik(
        "pismiennictwo.log",
        f"[linie] słabe przesłanki: dołożono {licz['krawedzi-slabych-dolozonych']} "
        f"wiązań; par już obecnych w grafie {licz['slabe-para-juz-w-grafie']}; "
        f"pominięto {licz['slabe-poza-grafem-wiazan-pominietych']} wiązań spoza grafu 9.1 "
        f"({licz['linii-ktore-zalozylaby-sama-slaba-przeslanka']} linii nie założono)",
    )

    wiersze_linii: list[str] = []
    wiersze_par: list[str] = []
    objete: set[int] = set()

    # --- linie z cytowań (decyzja 44) --------------------------------------
    rozklad_wielkosci: collections.Counter[str] = collections.Counter()
    rozklad_wiazan: collections.Counter[str] = collections.Counter()
    rozklad_mocnych: collections.Counter[str] = collections.Counter()
    # rozkład miernika co 0,05 — próg mocnego wiązania da się przesunąć bez liczenia od nowa
    rozklad_miernika: collections.Counter[str] = collections.Counter()
    linii_z_cytowan = 0
    ugruntowanych = 0
    wiazan_ogolem = 0
    wiazan_mocnych_ogolem = 0

    for cel, lista in wiazania.items():
        if len(lista) < PROG_LINII:
            continue
        pg_cel = przepis_glowny.get(cel)
        galaz_cel = galezie.get(cel)
        pozycje: list[tuple[float, int, int, int, int]] = []
        mocnych = 0
        rankingowych = 0
        widziani: set[int] = set()
        for spakowane in lista:
            kod = spakowane & 15
            pewnosc = (spakowane >> 4) & 127
            cyt = spakowane // MNOZNIK
            if cyt in widziani:
                continue
            widziani.add(cyt)
            if kod in KODY_RANKINGOWE:
                rankingowych += 1
            s_przes = pewnosc / 100.0 if kod == 0 else SILA_PRZESLANKI.get(kod, SILA_SLABEJ)
            pg_cyt = przepis_glowny.get(cyt)
            if pg_cel is None and pg_cyt is None:
                s_przepis = 0.5
            elif pg_cel is None or pg_cyt is None:
                s_przepis = 0.4
            else:
                s_przepis = 1.0 if pg_cel == pg_cyt else 0.0
            galaz_cyt = galezie.get(cyt)
            if galaz_cel is None or galaz_cyt is None:
                s_galaz = 0.5
            else:
                s_galaz = 1.0 if galaz_cel == galaz_cyt else 0.0
            s_ranga = rangi.get(cyt, RANGA_DOMYSLNA)
            data_cyt = daty.get(cyt, 0)
            miernik = (
                WAGI["przeslanka"] * s_przes
                + WAGI["przepis"] * s_przepis
                + WAGI["galaz"] * s_galaz
                + WAGI["ranga"] * s_ranga
                + WAGI["swiezosc"] * _swiezosc(data_cyt)
            )
            rozklad_miernika[f"{int(miernik * 20) * 5 / 100:.2f}"] += 1
            if miernik >= PROG_MIERNIKA:
                mocnych += 1
            pozycje.append((miernik, data_cyt, cyt, kod, 1 if kod in KODY_RANKINGOWE else 0))

        if not pozycje:
            continue
        pozycje.sort(key=lambda p: (-p[0], -p[1], p[2]))
        linii_z_cytowan += 1
        if rankingowych == 0:
            licz["linii-tylko-ze-slabej-przeslanki"] += 1
        wiazan_ogolem += len(pozycje)
        wiazan_mocnych_ogolem += mocnych
        ugruntowana = mocnych >= PROG_UGRUNTOWANIA
        if ugruntowana:
            ugruntowanych += 1
        rozklad_wiazan[_kubelek(len(pozycje))] += 1
        rozklad_wielkosci[_kubelek(len(pozycje) + 1)] += 1
        rozklad_mocnych[_kubelek(mocnych) if mocnych else "0"] += 1

        objete.add(cel)
        objete.update(p[2] for p in pozycje)

        eli = numer = ""
        artykul = ""
        if pg_cel is not None:
            artykul = str(pg_cel)
            eli, numer = opis_jednostki.get(pg_cel, ("", ""))
        klucz = f"z-cytowan:{cel}"
        wiersze_linii.append(
            "\t".join(
                [
                    klucz,
                    "budowana",
                    "linia_z_cytowan",
                    "",
                    "",
                    "",
                    "ugruntowana" if ugruntowana else "",
                    "",
                    artykul,
                    eli,
                    numer,
                    str(cel),
                    str(len(pozycje) + 1),
                    str(len(pozycje)),
                    str(rankingowych),
                    str(mocnych),
                    "1" if ugruntowana else "0",
                    "",
                ]
            )
        )
        wiersze_par.append(f"{klucz}\t{cel}\t1\twiodace\t\t0\t1.000")
        for pozycja, (miernik, _data, cyt, kod, rank) in enumerate(pozycje, 2):
            wiersze_par.append(
                f"{klucz}\t{cyt}\t{pozycja}\tcytujace\t"
                f"{NAZWA_PRZESLANKI[kod]}\t{rank}\t{miernik:.3f}"
            )

    dziennik(
        "pismiennictwo.log",
        f"[linie] z cytowań: {linii_z_cytowan} linii, {wiazan_ogolem} wiązań, "
        f"{ugruntowanych} ugruntowanych, orzeczeń objętych {len(objete)}",
    )

    # --- linie źródłowe (materiał dodatkowy) -------------------------------
    naglowki = {rek["id"]: rek for rek in czytaj_json_zst(LINIE)}
    pary: dict[int, list[int]] = collections.defaultdict(list)
    for linia_id, lex, syg in pary_surowe:
        nr = None
        sposob = ""
        if lex is not None:
            try:
                nr = mapa_id.get(int(lex))
                sposob = "lex_nr"
            except (TypeError, ValueError):
                nr = None
        if nr is None and syg:
            nr = po_sygnaturze.get(syg)
            sposob = "sygnatura"
        if nr is None:
            licz["par-bez-dopasowania"] += 1
            kolejka.append(
                (
                    f"linia:{linia_id}",
                    "linia-orzeczenie-bez-dopasowania",
                    f"lex_nr={lex} sygnatura={syg}",
                )
            )
            continue
        licz[f"par-po-{sposob}"] += 1
        pary[linia_id].append(nr)

    teksty: dict[int, str] = {}
    if TEKSTY.exists():
        for plik in TEKSTY.glob("*.md"):
            dop = re.match(r"^(\d+)_", plik.name)
            if dop:
                teksty[int(dop.group(1))] = plik.name
    licz["tekstow-md"] = len(teksty)

    zgodnosc_hist: collections.Counter[str] = collections.Counter()
    for linia_id, naglowek in sorted(naglowki.items()):
        lista = list(dict.fromkeys(pary.get(linia_id, [])))
        licz["linii-zrodlowych"] += 1
        if not lista:
            licz["linii-bez-orzeczen"] += 1
            kolejka.append(
                (f"linia:{linia_id}", "linia-bez-orzeczen", "zero par odwzorowanych")
            )
        # przepis przy linii źródłowej jest OPISEM, nie warunkiem (decyzja 44)
        artykul = eli = numer = ""
        udzial = 0.0
        if lista:
            z_przepisem = [przepis_glowny[n] for n in lista if n in przepis_glowny]
            if z_przepisem:
                art, ile = collections.Counter(z_przepisem).most_common(1)[0]
                udzial = ile / len(lista)
                artykul = str(art)
                eli, numer = opis_jednostki.get(art, ("", ""))
                licz["linii-zrodlowych-z-przepisem"] += 1
            zgodnosc_hist[f"{int(10 * udzial) * 10}%"] += 1
        wiodace = max(lista, key=lambda n: (wplyw_rank.get(n, 0), n)) if lista else None
        objete.update(lista)
        klucz = f"zrodlowa:{linia_id}"
        wiersze_linii.append(
            "\t".join(
                [
                    klucz,
                    "zrodlowa",
                    "linia_zrodlowa",
                    (naglowek.get("tytul") or "").replace("\t", " "),
                    (naglowek.get("autor") or "").replace("\t", " "),
                    str(naglowek.get("rok") or ""),
                    str(naglowek.get("status") or ""),
                    str(naglowek.get("dziedzina") or ""),
                    artykul,
                    eli,
                    numer,
                    str(wiodace or ""),
                    str(len(lista)),
                    "0",
                    "0",
                    "0",
                    "0",
                    teksty.get(linia_id, ""),
                ]
            )
        )
        for pozycja, nr in enumerate(
            sorted(lista, key=lambda n: (daty.get(n, 0), n)), 1
        ):
            wiersze_par.append(f"{klucz}\t{nr}\t{pozycja}\tzrodlowa\t\t0\t")

    # --- zapis -------------------------------------------------------------
    plik_linia = ROBOCZE / "linia.tsv.zst"
    zapisz_zst(plik_linia, iter(wiersze_linii))
    plik_pary = ROBOCZE / "linia_orzeczenie.tsv.zst"
    zapisz_zst(plik_pary, iter(wiersze_par))
    plik_kolejka = ROBOCZE / "kolejka-linie.tsv"
    with open(plik_kolejka, "w", encoding="utf-8") as wyj:
        wyj.write("klucz\tpowod\tszczegol\n")
        wyj.writelines(
            f"{klucz}\t{powod}\t{szczegol}\n" for klucz, powod, szczegol in kolejka
        )

    linii_jedno = rozklad_wiazan.get("1", 0)
    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "9.2",
        "podstawa": "decyzja 44 (cytowanie = wiązanie) i decyzja 45 (miernik dopasowania), 15.09.2026",
        "prog_linii_budowanej": PROG_LINII,
        "prog_zgodnosci_przepisu": None,
        "uwaga_o_przepisie": (
            "Wymóg wspólnego przepisu głównego zniesiony decyzją 44. Przepis przy "
            "linii jest opisem orzeczenia wiodącego, nie warunkiem jej powstania."
        ),
        "linii_ogolem": linii_z_cytowan + licz["linii-zrodlowych"],
        "linii_z_cytowan": linii_z_cytowan,
        "linii_zrodlowych": licz["linii-zrodlowych"],
        "orzeczen_objetych_liniami": len(objete),
        "orzeczen_cytowanych_w_grafie_rankingowym": licz["orzeczen-cytowanych-graf-rankingowy"],
        "linii_z_cytowan_z_wiazaniem_rankingowym": (
            linii_z_cytowan - licz["linii-tylko-ze-slabej-przeslanki"]
        ),
        "linii_tylko_ze_slabej_przeslanki": licz["linii-tylko-ze-slabej-przeslanki"],
        "v3_krawedzi_bez_odczytanej_przeslanki": licz["v3-bez-odczytanej-przeslanki"],
        "linii_z_jednym_cytowaniem": linii_jedno,
        "linii_z_wiecej_niz_jednym_cytowaniem": linii_z_cytowan - linii_jedno,
        "wiazan_ogolem": wiazan_ogolem,
        "wiazan_mocno_dopasowanych": wiazan_mocnych_ogolem,
        "linii_ugruntowanych": ugruntowanych,
        "prog_miernika": PROG_MIERNIKA,
        "prog_ugruntowania": PROG_UGRUNTOWANIA,
        "wagi_miernika": WAGI,
        "rozklad_wielkosci_linii_z_orzeczeniem_wiodacym": dict(rozklad_wielkosci),
        "rozklad_liczby_cytowan": dict(rozklad_wiazan),
        "rozklad_liczby_wiazan_mocnych": dict(rozklad_mocnych),
        "rozklad_miernika_co_005": dict(sorted(rozklad_miernika.items())),
        "rozklad_przeslanek_wiazan": dict(rozklad_kodow.most_common()),
        "krawedzi_grafu_rozdz_9_1": licz["krawedzi-grafu"],
        "krawedzi_rankingowych": licz["krawedzi-rankingowych"],
        "krawedzi_slabych_dolozonych": licz["krawedzi-slabych-dolozonych"],
        "krawedzi_slabych_juz_w_grafie": licz["slabe-para-juz-w-grafie"],
        "slabe_zakladaja_linie": SLABE_ZAKLADAJA_LINIE,
        "krawedzi_slabych_pominietych_poza_grafem": licz[
            "slabe-poza-grafem-wiazan-pominietych"
        ],
        "linii_ktore_zalozylaby_sama_slaba_przeslanka": licz[
            "linii-ktore-zalozylaby-sama-slaba-przeslanka"
        ],
        "zrodlowe": {
            "par_wejscia": licz["par-wejscia"],
            "par_odwzorowanych": licz["par-po-lex_nr"] + licz["par-po-sygnatura"],
            "par_po_lex_nr": licz["par-po-lex_nr"],
            "par_po_sygnaturze": licz["par-po-sygnatura"],
            "par_bez_dopasowania": licz["par-bez-dopasowania"],
            "linii_bez_orzeczen": licz["linii-bez-orzeczen"],
            "linii_z_opisem_przepisu": licz["linii-zrodlowych-z-przepisem"],
            "tekstow_md": licz["tekstow-md"],
            "udzial_najliczniejszego_przepisu": dict(sorted(zgodnosc_hist.items())),
        },
        "w_kolejce": len(kolejka),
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
        f"[linie] gotowe: z cytowań {linii_z_cytowan} (1 cytowanie {linii_jedno}, "
        f"więcej {linii_z_cytowan - linii_jedno}), ugruntowanych {ugruntowanych}, "
        f"źródłowych {licz['linii-zrodlowych']}, orzeczeń objętych {len(objete)}, "
        f"czas {dane['sekund']:.0f} s",
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""N6 — pełna segmentacja przepisów na całości korpusu aktów.

Silnik segmentacji jest ten sam, co w pilotażu: `baza/segmentacja/segmentuj_przepisy.py`
(art./§/ust./pkt/lit./tiret, indeksy górne `398⁹` i spłaszczone `3989`, pomijanie
przepisów cytowanych w nowelizacjach, oznaczanie wad). Ten plik dokłada wyłącznie
bieg masowy: dobór materiału, zrównoleglenie, wznawianie, scalanie i pomiar.

Materiał wejściowy — dwa szczeble:

  1. złączenie reguły 5.2 (`baza/dane-posrednie/akty/akty-tekst.jsonl`, tylko do odczytu):
     po jednym tekście na akt, postaci `U` (ujednolicony), `T` (jednolity ogłoszony),
     `O` (ogłoszony z PDF), `O-ocr`. Tu siedzą teksty ujednolicone, których
     w `zrodla/` nie ma w postaci tekstowej — wydobyto je z PDF-ów `eli-U`/`eli-T`;
  2. pozycje `eli-O-tekst`, `eli-O-ocr`, `eli-O-ocr-strony` nieobjęte złączeniem
     (pozycje spoza wykazu albo człony łańcucha, którym reguła 5.2 nie dała tekstu)
     — wchodzą ze znacznikiem `poza_zlaczeniem`, żeby nic z korpusu nie przepadło.

Gdy zadanie 4 wyprodukuje `akty-tekst-v3/`, bieg bierze stamtąd tekst dla tych
aktów, które tam są (przełącznik `--v3`, wykrywanie samoczynne). Reszta idzie
ze szczebli wyżej — bieg nie czeka na v3.

Wznawianie: praca podzielona na części po `--na-czesc` aktów. Część zapisuje
własny plik atomowo (`.part` → `rename`), więc gotowa część jest zawsze cała.
Powtórzony bieg pomija części, których pliki już leżą.

Wyjście: `zrodla/przepisy/przepisy-v2/pelny/`.
"""

from __future__ import annotations

import argparse
import collections
import difflib
import glob
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
sys.path.insert(0, str(KORZEN / "baza" / "segmentacja"))

import segmentuj_przepisy as sp  # silnik segmentacji z pilotażu

ZLACZENIE_52 = KORZEN / "baza/dane-posrednie/akty/akty-tekst.jsonl"
ARTYKULY = str(KORZEN / "zrodla_biblioteka/przepisy/artykuly/artykuly.0*.jsonl.zst")
OZNACZENIA = KORZEN / "baza/dane-posrednie/akt_oznaczenie.tsv"
KATALOGI_O = [
    KORZEN / "zrodla_biblioteka/akty-prawne/eli-O-tekst",
    KORZEN / "zrodla_biblioteka/akty-prawne/eli-O-ocr",
]
KATALOG_O_STRONY = KORZEN / "zrodla_biblioteka/akty-prawne/eli-O-ocr-strony"
KANDYDACI_V3 = [
    KORZEN / "zrodla_biblioteka/akty-prawne/wykaz/akty-tekst-v3",
    KORZEN / "zrodla_biblioteka/akty-prawne/akty-tekst-v3",
    KORZEN / "zrodla_biblioteka/przepisy/akty-tekst-v3",
    KORZEN / "baza/dane-posrednie/akty/akty-tekst-v3",
]

WYJSCIE = KORZEN / "zrodla_biblioteka/przepisy/przepisy-v2/pelny"
CZESCI = WYJSCIE / "czesci"
POSTEP = WYJSCIE / "POSTEP.log"

GORNE_ZN = "⁰¹²³⁴⁵⁶⁷⁸⁹"


# ------------------------------------------------------------------ materiał


def eli_z_nazwy(nazwa: str) -> str | None:
    m = re.match(r"^([DM])(\d{4})(\d{4})(?:\.p\d+)?\.txt$", nazwa)
    if not m:
        return None
    return f"{'DU' if m.group(1) == 'D' else 'MP'}/{m.group(2)}/{int(m.group(3))}"


def katalog_v3() -> Path | None:
    for k in KANDYDACI_V3:
        if k.is_dir() and any(k.iterdir()):
            return k
    return None


def indeks_v3(katalog: Path) -> dict[str, str]:
    """ELI → plik tekstu z produktu zadania 4, jeżeli ten produkt istnieje.

    Przyjmowane dwie postaci: indeks `akty-tekst-v3.jsonl` (pola `eli` oraz
    `tekst_v3`/`tekst_plik`) albo drzewo `<publikator>/<rok>/<pozycja>*.txt`.

    Z indeksu bierzemy wyłącznie pozycje o odzyskanym tekście (`zmieniony`) i
    wyłącznie pliki tekstowe: v3 wskazuje przy niezmienionych aktach materiał
    v2 — HTML i PDF — a segmentator czyta tekst, nie znaczniki.
    """
    mapa: dict[str, str] = {}
    wskaz = katalog / "akty-tekst-v3.jsonl"
    if wskaz.exists():
        for wiersz in wskaz.open(encoding="utf-8"):
            d = json.loads(wiersz)
            sciezka = d.get("tekst_v3") or d.get("tekst_plik") or d.get("plik")
            if d.get("tekst_v3") is not None and not d.get("zmieniony"):
                continue
            if not (d.get("eli") and sciezka and sciezka.endswith(".txt")):
                continue
            if os.path.exists(sciezka):
                mapa[d["eli"]] = sciezka
        return mapa
    for korzen, _, pliki in os.walk(katalog):
        czesci = Path(korzen).parts
        if len(czesci) < 2:
            continue
        publikator, rok = czesci[-2], czesci[-1]
        if publikator not in ("DU", "MP") or not re.fullmatch(r"\d{4}", rok):
            continue
        for nazwa in pliki:
            if not nazwa.endswith(".txt"):
                continue
            pozycja = re.split(r"[.]", nazwa)[0]
            if pozycja.isdigit():
                mapa[f"{publikator}/{rok}/{int(pozycja)}"] = os.path.join(korzen, nazwa)
    return mapa


def zbierz_akty(uzyj_v3: bool) -> tuple[list[dict], collections.Counter]:
    """Lista zadań: po jednym wpisie na akt (ELI), z drogą do tekstu."""
    licznik: collections.Counter = collections.Counter()
    akty: dict[str, dict] = {}
    pozycje_objete: set[str] = set()

    if not ZLACZENIE_52.exists():
        raise SystemExit(f"brak złączenia reguły 5.2: {ZLACZENIE_52}")
    for wiersz in ZLACZENIE_52.open(encoding="utf-8"):
        d = json.loads(wiersz)
        akty[d["eli"]] = {
            "eli": d["eli"],
            "postac": d["postac"],
            "tekst_plik": d["tekst_plik"],
            "zrodlo_pdf": d.get("plik"),
            "eli_pozycji": d.get("eli_pozycji"),
            "jakosc_ocr": d.get("jakosc_ocr"),
            "stan_na": d.get("stan_na") or None,
            "odpowiada_stanowi_biezacemu": d.get("odpowiada_stanowi_biezacemu"),
            "szczebel": "zlaczenie-5.2",
        }
        licznik["zlaczenie:" + d["postac"]] += 1
        if d.get("eli_pozycji"):
            pozycje_objete.add(d["eli_pozycji"])

    for baza in KATALOGI_O:
        if not baza.exists():
            continue
        for korzen, _, pliki in os.walk(baza, followlinks=True):
            for nazwa in sorted(pliki):
                eli = eli_z_nazwy(nazwa)
                if not eli or eli in akty or eli in pozycje_objete:
                    continue
                sciezka = os.path.join(korzen, nazwa)
                if os.path.getsize(sciezka) < 200:
                    licznik["poza-zlaczeniem:za-krotki"] += 1
                    continue
                akty[eli] = {
                    "eli": eli,
                    "postac": "O" if "eli-O-tekst" in korzen else "O-ocr",
                    "tekst_plik": sciezka,
                    "zrodlo_pdf": None,
                    "eli_pozycji": eli,
                    "jakosc_ocr": None,
                    "stan_na": None,
                    "odpowiada_stanowi_biezacemu": None,
                    "szczebel": "poza-zlaczeniem",
                }
                licznik["poza-zlaczeniem:" + akty[eli]["postac"]] += 1

    if KATALOG_O_STRONY.exists():
        strony: dict[str, list[tuple[int, str]]] = {}
        for korzen, _, pliki in os.walk(KATALOG_O_STRONY, followlinks=True):
            for nazwa in pliki:
                m = re.match(r"^([DM]\d{8})\.p(\d+)\.txt$", nazwa)
                if not m:
                    continue
                eli = eli_z_nazwy(m.group(1) + ".txt")
                if not eli or eli in akty or eli in pozycje_objete:
                    continue
                strony.setdefault(eli, []).append(
                    (int(m.group(2)), os.path.join(korzen, nazwa))
                )
        for eli, lista in strony.items():
            akty[eli] = {
                "eli": eli,
                "postac": "O-ocr",
                "tekst_plik": None,
                "czesci": [s for _, s in sorted(lista)],
                "zrodlo_pdf": None,
                "eli_pozycji": eli,
                "jakosc_ocr": None,
                "stan_na": None,
                "odpowiada_stanowi_biezacemu": None,
                "szczebel": "poza-zlaczeniem-strony",
            }
            licznik["poza-zlaczeniem:ocr-strony"] += 1

    if uzyj_v3:
        katalog = katalog_v3()
        if katalog:
            mapa = indeks_v3(katalog)
            for eli, sciezka in mapa.items():
                wpis = akty.get(eli)
                if wpis is None:
                    akty[eli] = {
                        "eli": eli, "postac": "O-v3", "tekst_plik": sciezka,
                        "zrodlo_pdf": None, "eli_pozycji": eli, "jakosc_ocr": None,
                        "stan_na": None, "odpowiada_stanowi_biezacemu": None,
                        "szczebel": "akty-tekst-v3",
                    }
                else:
                    wpis["tekst_plik"] = sciezka
                    wpis["szczebel"] = "akty-tekst-v3"
                    wpis.pop("czesci", None)
                licznik["v3:podmienione"] += 1
            licznik["v3:katalog"] = 1

    return sorted(akty.values(), key=lambda a: a["eli"]), licznik


# ------------------------------------------------------------------- numery


def numer_kanon(numer: str) -> str:
    """`415a_3` → `415a^3`; postać z tabeli `artykuly`."""
    return numer.replace("_", "^") if "_" in numer else numer


def numer_plaski(numer: str) -> str:
    """`415a_3` → `415a3`; postać używana przez powołania i tezy."""
    return numer.replace("_", "")


# ---------------------------------------------------------------- część biegu


def wczytaj_tekst(zadanie: dict) -> str:
    if zadanie.get("czesci"):
        return "\n".join(
            open(s, encoding="utf-8", errors="replace").read() for s in zadanie["czesci"]
        )
    return open(zadanie["tekst_plik"], encoding="utf-8", errors="replace").read()


STERUJACE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f�]")


def rozpoznaj_brak(tekst: str) -> tuple[str, float, int]:
    """Dlaczego akt nie dał ani jednej jednostki — powód, nie milczenie.

    `tekst-nieczytelny`: wydobycie z PDF-u bez tablicy `ToUnicode` daje ciąg
    znaków sterujących zamiast liter (widoczne w postaciach `U` i `T`).
    `naglowki-tylko-w-cytatach`: nagłówki są, ale wszystkie siedzą w cudzysłowie
    nowelizacji — segmentator pomija je celowo, to poprawny wynik dla aktu
    zmieniającego. `brak-naglowkow`: tekst czytelny, a nagłówków nie ma
    (obwieszczenie, komunikat, załącznik tabelaryczny).
    """
    sterujacych = len(STERUJACE.findall(tekst))
    udzial = sterujacych / max(1, len(tekst))
    naglowkow = sum(
        1 for w in tekst.split("\n")
        if sp.NAGLOWEK.match(w.strip()) or sp.NAGL_PRZYPIS.match(w.strip())
    )
    if udzial > 0.02:
        return "tekst-nieczytelny", round(udzial, 4), naglowkow
    if naglowkow:
        return "naglowki-tylko-w-cytatach", round(udzial, 4), naglowkow
    return "brak-naglowkow", round(udzial, 4), naglowkow


def przerob_czesc(argumenty: tuple[int, list[dict]]) -> dict:
    nr, zadania = argumenty
    try:
        os.nice(5)
    except OSError:
        pass
    plik_j = CZESCI / f"cz-{nr:05d}.jednostki.jsonl.zst"
    plik_a = CZESCI / f"cz-{nr:05d}.akty.jsonl"
    if plik_j.exists() and plik_a.exists():
        with plik_a.open(encoding="utf-8") as f:
            podsumowanie = [json.loads(w) for w in f]
        return {"nr": nr, "pominieta": True, "aktow": len(podsumowanie),
                "jednostek": sum(p["jednostek"] for p in podsumowanie)}

    tymczasowy_j = plik_j.with_suffix(plik_j.suffix + ".part")
    tymczasowy_a = plik_a.with_suffix(plik_a.suffix + ".part")
    zsuw = subprocess.Popen(
        ["zstd", "-q", "-3", "-T1", "-o", str(tymczasowy_j), "-f"],
        stdin=subprocess.PIPE, text=True, encoding="utf-8",
    )
    licznik: collections.Counter = collections.Counter()
    with tymczasowy_a.open("w", encoding="utf-8") as fa:
        for z in zadania:
            try:
                tekst = wczytaj_tekst(z)
            except OSError as blad:
                fa.write(json.dumps({"eli": z["eli"], "postac": z["postac"],
                                     "szczebel": z["szczebel"], "znakow": 0,
                                     "jednostek": 0, "podjednostek": 0,
                                     "blad": f"{type(blad).__name__}: {blad}"},
                                    ensure_ascii=False) + "\n")
                licznik["blad-odczytu"] += 1
                continue
            jednostki = sp.segmentuj(tekst)
            wady: collections.Counter = collections.Counter()
            podjednostek = 0
            for kolejnosc, j in enumerate(jednostki, 1):
                podjednostek += len(j["podjednostki"])
                for w in j["wady"]:
                    wady[w] += 1
                rekord = {
                    "eli": z["eli"], "postac": z["postac"], "szczebel": z["szczebel"],
                    "zrodlo": z.get("tekst_plik") or (z.get("czesci") or [None])[0],
                    "kolejnosc": kolejnosc, "typ": j["typ"], "numer": j["numer"],
                    "numer_kanon": numer_kanon(j["numer"]),
                    "numer_plaski": numer_plaski(j["numer"]),
                    "znakow": len(j["tekst"]), "tekst": j["tekst"],
                    "podjednostki": j["podjednostki"], "wady": j["wady"],
                }
                if j.get("uchylony"):
                    rekord["uchylony"] = True
                zsuw.stdin.write(json.dumps(rekord, ensure_ascii=False) + "\n")
            typy = {j["typ"] for j in jednostki}
            podsumowanie = {
                "eli": z["eli"], "postac": z["postac"], "szczebel": z["szczebel"],
                "stan_na": z.get("stan_na"),
                "odpowiada_stanowi_biezacemu": z.get("odpowiada_stanowi_biezacemu"),
                "znakow": len(tekst), "jednostek": len(jednostki),
                "podjednostek": podjednostek,
                "typ_glowny": (min(typy) if typy else None),
                "uchylonych": sum(1 for j in jednostki if j.get("uchylony")),
                "wady": dict(wady),
            }
            if not jednostki:
                powod, udzial, naglowkow = rozpoznaj_brak(tekst)
                podsumowanie["powod_braku_jednostek"] = powod
                podsumowanie["udzial_znakow_sterujacych"] = udzial
                podsumowanie["naglowkow_w_tekscie"] = naglowkow
                licznik["brak:" + powod] += 1
            fa.write(json.dumps(podsumowanie, ensure_ascii=False) + "\n")
            licznik["aktow"] += 1
            licznik["jednostek"] += len(jednostki)
    zsuw.stdin.close()
    if zsuw.wait() != 0:
        raise RuntimeError(f"zstd zwrócił {zsuw.returncode} dla części {nr}")
    os.replace(tymczasowy_a, plik_a)
    os.replace(tymczasowy_j, plik_j)
    return {"nr": nr, "pominieta": False, **licznik}


def zapisz_postep(tekst: str) -> None:
    with POSTEP.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {tekst}\n")
    print(tekst, flush=True)


def biegnij(na_czesc: int, procesow: int, uzyj_v3: bool, okres: int) -> None:
    CZESCI.mkdir(parents=True, exist_ok=True)
    akty, licznik = zbierz_akty(uzyj_v3)
    czesci = [
        (nr, akty[i:i + na_czesc])
        for nr, i in enumerate(range(0, len(akty), na_czesc), 1)
    ]
    (WYJSCIE / "ZADANIA.json").write_text(json.dumps({
        "aktow": len(akty), "czesci": len(czesci), "na_czesc": na_czesc,
        "procesow": procesow, "material": dict(licznik),
        "v3": str(katalog_v3()) if uzyj_v3 else None,
        "rozpoczeto": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    zapisz_postep(f"start: {len(akty)} aktów w {len(czesci)} częściach, "
                  f"{procesow} procesów, materiał {dict(licznik)}")

    gotowe = jednostek = aktow = pominietych = 0
    ostatni = time.time()
    poczatek = time.time()
    with ProcessPoolExecutor(max_workers=procesow) as pula:
        zlecenia = [pula.submit(przerob_czesc, c) for c in czesci]
        for przyszlosc in as_completed(zlecenia):
            wynik = przyszlosc.result()
            gotowe += 1
            jednostek += wynik.get("jednostek", 0)
            aktow += wynik.get("aktow", 0)
            pominietych += bool(wynik.get("pominieta"))
            if time.time() - ostatni >= okres or gotowe == len(czesci):
                ostatni = time.time()
                uplyw = time.time() - poczatek
                tempo = gotowe / max(uplyw, 1e-9)
                zostalo = (len(czesci) - gotowe) / tempo if tempo else 0
                zapisz_postep(
                    f"postęp: {gotowe}/{len(czesci)} części "
                    f"({100 * gotowe / len(czesci):.1f} %), "
                    f"{aktow} aktów, {jednostek} jednostek, "
                    f"{pominietych} części wznowionych, "
                    f"upłynęło {uplyw / 60:.1f} min, pozostało ~{zostalo / 60:.1f} min")
    zapisz_postep(f"koniec biegu: {gotowe} części gotowych")


# --------------------------------------------------------------- scalanie


def scal(na_shard: int) -> dict:
    pliki_j = sorted(CZESCI.glob("cz-*.jednostki.jsonl.zst"))
    pliki_a = sorted(CZESCI.glob("cz-*.akty.jsonl"))
    if not pliki_j:
        raise SystemExit("brak części do scalenia — najpierw --biegnij")

    with (WYJSCIE / "akty.jsonl").open("w", encoding="utf-8") as cel:
        for p in pliki_a:
            cel.write(p.read_text(encoding="utf-8"))

    shard = 0
    w_shardzie = 0
    zsuw = None
    razem = 0
    for p in pliki_j:
        if zsuw is None or w_shardzie >= na_shard:
            if zsuw is not None:
                zsuw.stdin.close()
                zsuw.wait()
            shard += 1
            w_shardzie = 0
            cel = WYJSCIE / f"jednostki.{shard:04d}.jsonl.zst"
            zsuw = subprocess.Popen(
                ["zstd", "-q", "-6", "-T2", "-o", str(cel), "-f"],
                stdin=subprocess.PIPE, text=True, encoding="utf-8")
        czytaj = subprocess.Popen(["zstdcat", str(p)], stdout=subprocess.PIPE,
                                  text=True, encoding="utf-8")
        for wiersz in czytaj.stdout:
            zsuw.stdin.write(wiersz)
            w_shardzie += 1
            razem += 1
        czytaj.wait()
    if zsuw is not None:
        zsuw.stdin.close()
        zsuw.wait()
    return {"shardow": shard, "jednostek": razem, "czesci": len(pliki_j)}


# ---------------------------------------------------------------- pomiary


def czytaj_jednostki():
    for p in sorted(WYJSCIE.glob("jednostki.*.jsonl.zst")):
        czytaj = subprocess.Popen(["zstdcat", str(p)], stdout=subprocess.PIPE,
                                  text=True, encoding="utf-8")
        for wiersz in czytaj.stdout:
            yield json.loads(wiersz)
        czytaj.wait()


def metryka(scalenie: dict) -> dict:
    wady: collections.Counter = collections.Counter()
    postacie: collections.Counter = collections.Counter()
    typy: collections.Counter = collections.Counter()
    szczeble: collections.Counter = collections.Counter()
    aktow = jednostek = podjednostek = uchylonych = bezjednostek = znakow = 0
    aktow_z_wada: collections.Counter = collections.Counter()
    powody: collections.Counter = collections.Counter()
    puste_postac: collections.Counter = collections.Counter()
    jednostek_postac: collections.Counter = collections.Counter()
    bledy: collections.Counter = collections.Counter()
    for wiersz in (WYJSCIE / "akty.jsonl").open(encoding="utf-8"):
        d = json.loads(wiersz)
        aktow += 1
        znakow += d.get("znakow", 0)
        jednostek += d["jednostek"]
        podjednostek += d["podjednostek"]
        uchylonych += d.get("uchylonych", 0)
        bezjednostek += not d["jednostek"]
        postacie[d["postac"]] += 1
        szczeble[d["szczebel"]] += 1
        jednostek_postac[d["postac"]] += d["jednostek"]
        if d.get("blad"):
            bledy[d["blad"].split(":")[0]] += 1
        if d.get("powod_braku_jednostek"):
            powody[d["powod_braku_jednostek"]] += 1
            puste_postac[f"{d['postac']}:{d['powod_braku_jednostek']}"] += 1
        if d.get("typ_glowny"):
            typy[d["typ_glowny"]] += 1
        for w, ile in (d.get("wady") or {}).items():
            wady[w] += ile
            aktow_z_wada[w] += 1
    return {
        "aktow_przerobionych": aktow,
        "aktow_bez_jednostek": bezjednostek,
        "aktow_z_jednostkami": aktow - bezjednostek,
        "jednostek": jednostek,
        "podjednostek": podjednostek,
        "jednostek_uchylonych": uchylonych,
        "znakow_wejscia": znakow,
        "postac_tekstu": dict(postacie.most_common()),
        "jednostek_wedle_postaci": dict(jednostek_postac.most_common()),
        "szczebel_materialu": dict(szczeble.most_common()),
        "typ_jednostki_glownej": dict(typy.most_common()),
        "wady_jednostek": dict(wady.most_common()),
        "aktow_dotknietych_wada": dict(aktow_z_wada.most_common()),
        "udzial_jednostek_z_wada": round(sum(wady.values()) / max(1, jednostek), 6),
        "powod_braku_jednostek": dict(powody.most_common()),
        "brak_jednostek_wedle_postaci": dict(puste_postac.most_common()),
        "bledy_odczytu": dict(bledy.most_common()),
        **scalenie,
    }


# -------------------------------------------------------- porównanie z bazą


def mapa_oznaczen() -> dict[str, str]:
    mapa: dict[str, str] = {}
    if not OZNACZENIA.exists():
        return mapa
    with OZNACZENIA.open(encoding="utf-8") as f:
        next(f, None)
        for wiersz in f:
            czesci = wiersz.rstrip("\n").split("\t")
            if len(czesci) >= 3:
                mapa.setdefault(czesci[0], czesci[2])
    return mapa


def klucz_skrotu(skrot: str) -> list[str]:
    s = (skrot or "").strip()
    warianty = [s, s.upper(), s.replace(".", "").upper()]
    m = re.match(r"^(DU|MP|Dz\.?\s?U\.?)[/ ](\d{4})[/ ](\d+)$", s, re.IGNORECASE)
    if m:
        pub = "DU" if m.group(1).upper().startswith("D") else "MP"
        warianty.append(f"{pub}/{m.group(2)}/{int(m.group(3))}")
    return warianty


def czytaj_stare_wiersze():
    for p in sorted(glob.glob(ARTYKULY)):
        czytaj = subprocess.Popen(["zstdcat", p], stdout=subprocess.PIPE,
                                  text=True, encoding="utf-8")
        for wiersz in czytaj.stdout:
            yield json.loads(wiersz)
        czytaj.wait()


def porownaj_z_artykulami(probka_tekstu: int) -> dict:
    """Porównanie numeracji z obecnymi jednostkami (`artykuly.*.jsonl.zst`).

    Klucz porównania to ELI aktu. `akt_skrot` z `artykuly` rozwiązywany przez
    słownik oznaczeń `baza/dane-posrednie/akt_oznaczenie.tsv` (adresy rejestru i ISAP,
    skróty, tytuły wersalikami).

    Dwa przejścia, żeby nie trzymać w pamięci dwóch korpusów naraz: pierwsze
    liczy numerację (same numery), drugie dobiera treść wyłącznie dla aktów
    z próbki i mierzy podobieństwo tekstu.
    """
    oznaczenia = mapa_oznaczen()
    stare: dict[str, set[str]] = collections.defaultdict(set)
    nierozwiazane: collections.Counter = collections.Counter()
    wierszy = 0

    def do_eli(skrot: str) -> str | None:
        for w in klucz_skrotu(skrot):
            if w in oznaczenia:
                return oznaczenia[w]
        return None

    for d in czytaj_stare_wiersze():
        wierszy += 1
        eli = do_eli(d.get("akt_skrot") or "")
        if not eli:
            nierozwiazane[d.get("akt_skrot") or ""] += 1
            continue
        stare[eli].add(sp.normalizuj_stary(d.get("numer") or ""))

    nowe: dict[str, set[str]] = collections.defaultdict(set)
    for j in czytaj_jednostki():
        nowe[j["eli"]].add(j["numer"])

    wspolne_akty = sorted(set(nowe) & set(stare))
    suma = collections.Counter()
    rozklad = []
    for eli in wspolne_akty:
        a, b = nowe[eli], stare[eli]
        wspolne = a & b
        suma["nowych"] += len(a)
        suma["obecnych"] += len(b)
        suma["wspolnych"] += len(wspolne)
        suma["aktow_zgodnych_numeracja"] += len(a) == len(b) == len(wspolne)
        suma["aktow_nowe_zawiera_obecne"] += b <= a
        # Druga miara, na numerze spłaszczonym. Obecne jednostki zapisują indeks
        # górny na cztery sposoby (`398⁹`, `398^9`, `398[9]`, `3989`), więc ten
        # sam artykuł liczy się w `artykuly` po kilka razy i zaniża pokrycie.
        ap = {numer_plaski(n) for n in a}
        bp = {numer_plaski(n) for n in b}
        suma["nowych_plaskich"] += len(ap)
        suma["obecnych_plaskich"] += len(bp)
        suma["wspolnych_plaskich"] += len(ap & bp)
        suma["aktow_zgodnych_plasko"] += ap == bp
        rozklad.append({
            "eli": eli, "nowych": len(a), "obecnych": len(b),
            "wspolnych": len(wspolne),
            "nowych_plaskich": len(ap), "obecnych_plaskich": len(bp),
            "wspolnych_plaskich": len(ap & bp),
            "tylko_nowe": sorted(a - b)[:20],
            "tylko_obecne": sorted(b - a)[:20],
            "tylko_obecne_plasko": sorted(bp - ap)[:20],
        })

    # Podobieństwo treści: próbka aktów, bo porównanie znak po znaku jest kosztowne.
    krok = max(1, len(wspolne_akty) // max(1, probka_tekstu))
    probka = set(wspolne_akty[::krok][:probka_tekstu])
    teksty_stare: dict[tuple[str, str], str] = {}
    for d in czytaj_stare_wiersze():
        eli = do_eli(d.get("akt_skrot") or "")
        if eli in probka:
            teksty_stare.setdefault(
                (eli, sp.normalizuj_stary(d.get("numer") or "")), d.get("tekst") or "")
    podobienstwa: list[float] = []
    nowe_teksty: dict[str, dict[str, str]] = collections.defaultdict(dict)
    for j in czytaj_jednostki():
        if j["eli"] in probka:
            nowe_teksty[j["eli"]].setdefault(j["numer"], j["tekst"])
    for eli in sorted(probka):
        for n in sorted(nowe[eli] & stare[eli])[:40]:
            y_zrodlo = teksty_stare.get((eli, n))
            if y_zrodlo is None:
                continue
            x = sp.prosty(nowe_teksty[eli].get(n, ""))[:1500]
            y = sp.prosty(re.sub(r"^\s*(Art\.|§|art\.)\s*\S+\s*", "", y_zrodlo))[:1500]
            podobienstwa.append(
                difflib.SequenceMatcher(None, x, y, autojunk=False).quick_ratio())

    with (WYJSCIE / "porownanie-artykuly.jsonl").open("w", encoding="utf-8") as f:
        for r in rozklad:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Dlaczego aktu z `artykuly` nie ma w nowej segmentacji — powód, nie milczenie.
    powody_braku: dict[str, str] = {}
    braki = KORZEN / "baza/dane-posrednie/akty/akty-bez-tekstu.jsonl"
    if braki.exists():
        for wiersz in braki.open(encoding="utf-8"):
            d = json.loads(wiersz)
            powody_braku[d["eli"]] = d.get("brak_tekstu_powod") or "nieznany"
    przerobione: dict[str, dict] = {}
    for wiersz in (WYJSCIE / "akty.jsonl").open(encoding="utf-8"):
        d = json.loads(wiersz)
        przerobione[d["eli"]] = d
    dlaczego: collections.Counter = collections.Counter()
    for eli in set(stare) - set(nowe):
        d = przerobione.get(eli)
        if d is None:
            dlaczego["brak tekstu aktu w korpusie: "
                     + powody_braku.get(eli, "nie ma go w wykazie")] += 1
        else:
            dlaczego["przerobiony, 0 jednostek: "
                     + (d.get("powod_braku_jednostek") or "?")] += 1

    return {
        "wierszy_artykuly": wierszy,
        "skrotow_nierozwiazanych": len(nierozwiazane),
        "wierszy_bez_eli": sum(nierozwiazane.values()),
        "najwieksze_skroty_bez_eli": dict(nierozwiazane.most_common(15)),
        "aktow_w_artykulach_z_eli": len(stare),
        "aktow_w_nowej_segmentacji": len(nowe),
        "aktow_porownywalnych": len(wspolne_akty),
        "aktow_tylko_w_nowej": len(set(nowe) - set(stare)),
        "aktow_tylko_w_artykulach": len(set(stare) - set(nowe)),
        "dlaczego_tylko_w_artykulach": dict(dlaczego.most_common()),
        "jednostek_nowych_w_porownywalnych": suma["nowych"],
        "jednostek_obecnych_w_porownywalnych": suma["obecnych"],
        "jednostek_wspolnych": suma["wspolnych"],
        "aktow_o_identycznej_numeracji": suma["aktow_zgodnych_numeracja"],
        "aktow_gdzie_nowa_obejmuje_obecna": suma["aktow_nowe_zawiera_obecne"],
        "precyzja_numerow": round(suma["wspolnych"] / max(1, suma["nowych"]), 4),
        "pokrycie_numerow": round(suma["wspolnych"] / max(1, suma["obecnych"]), 4),
        "udzial_aktow_identycznych": round(
            suma["aktow_zgodnych_numeracja"] / max(1, len(wspolne_akty)), 4),
        "na_numerze_splaszczonym": {
            "jednostek_nowych": suma["nowych_plaskich"],
            "jednostek_obecnych": suma["obecnych_plaskich"],
            "jednostek_wspolnych": suma["wspolnych_plaskich"],
            "aktow_o_identycznej_numeracji": suma["aktow_zgodnych_plasko"],
            "precyzja_numerow": round(
                suma["wspolnych_plaskich"] / max(1, suma["nowych_plaskich"]), 4),
            "pokrycie_numerow": round(
                suma["wspolnych_plaskich"] / max(1, suma["obecnych_plaskich"]), 4),
            "udzial_aktow_identycznych": round(
                suma["aktow_zgodnych_plasko"] / max(1, len(wspolne_akty)), 4),
        },
        "probka_tekstu_jednostek": len(podobienstwa),
        "podobienstwo_tekstu_srednie": (
            round(sum(podobienstwa) / len(podobienstwa), 4) if podobienstwa else None),
        "udzial_podobienstwa_ponad_09": (
            round(sum(1 for x in podobienstwa if x >= 0.9) / len(podobienstwa), 4)
            if podobienstwa else None),
    }


# ----------------------------------------- kontrola dopasowania tekstu do aktu

MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "września": 9, "wrzesnia": 9, "października": 10,
    "pazdziernika": 10, "listopada": 11, "grudnia": 12,
}
DATA_Z_TEKSTU = re.compile(
    r"z\s+dnia\s+(\d{1,2})\s+([a-ząćęłńóśźż]+)\s+(\d{4})\s*r", re.IGNORECASE)


def daty_z_naglowka(tekst: str, znakow: int = 8000) -> list[str]:
    """Wszystkie daty postaci „z dnia 17 listopada 1964 r." z początku tekstu.

    Bierzemy wszystkie, nie pierwszą: plik postaci `O` obejmuje zwykle cały
    zakres stron pozycji Dziennika, więc pierwsza data bywa datą sąsiedniej
    pozycji albo aktu przywołanego w podstawie prawnej.
    """
    wynik = []
    for m in DATA_Z_TEKSTU.finditer(tekst[:znakow]):
        miesiac = MIESIACE.get(m.group(2).lower())
        if miesiac:
            wynik.append(f"{m.group(3)}-{miesiac:02d}-{int(m.group(1)):02d}")
    return wynik


def kontrola_dopasowania() -> dict:
    """Czy tekst, z którego wzięto jednostki, jest tekstem TEGO aktu.

    Sprawdzian tani: czy `data_aktu` z wykazu pada w nagłówku tekstu w postaci
    „z dnia 17 listopada 1964 r.". Gdy nie pada ani razu, tekst pod aktem jest
    najpewniej cudzy — wtedy wszystkie jego jednostki są przypisane nie temu
    aktowi, co trzeba. Miara jest ostrożna w jedną stronę: brak daty w nagłówku
    nie dowodzi rozjazdu (bywa data „z dnia" dalej w tekście), więc liczba
    rozjazdów jest górnym oszacowaniem.
    """
    wykaz: dict[str, dict] = {}
    sciezka = KORZEN / "zrodla_biblioteka/akty-prawne/wykaz/akty-wykaz.jsonl"
    for wiersz in sciezka.open(encoding="utf-8"):
        d = json.loads(wiersz)
        wykaz[d["eli"]] = d

    licznik: collections.Counter = collections.Counter()
    rozjazdy = []
    for wiersz in (WYJSCIE / "akty.jsonl").open(encoding="utf-8"):
        d = json.loads(wiersz)
        if not d["jednostek"]:
            continue
        akt = wykaz.get(d["eli"])
        oczekiwane = {akt.get("data_aktu"), akt.get("data_aktu_z_tytulu")} if akt else set()
        oczekiwane.discard(None)
        if not oczekiwane:
            licznik["bez-daty-w-wykazie"] += 1
            continue
        zadanie = {"eli": d["eli"], "tekst_plik": None}
        plik = KORZEN / "baza/dane-posrednie/akty/tekst" / d["eli"].split("/")[0] \
            / d["eli"].split("/")[1] / f"{d['eli'].split('/')[2]}.{d['postac']}.txt"
        if not plik.exists():
            licznik["bez-pliku-tekstu"] += 1
            continue
        zadanie["tekst_plik"] = str(plik)
        daty = daty_z_naglowka(wczytaj_tekst(zadanie))
        if not daty:
            licznik["bez-daty-w-tekscie"] += 1
            continue
        if oczekiwane & set(daty):
            licznik["zgodne"] += 1
        else:
            licznik["rozjazd-daty"] += 1
            licznik["rozjazd:" + d["postac"]] += 1
            rozjazdy.append({
                "eli": d["eli"], "postac": d["postac"],
                "daty_aktu_z_wykazu": sorted(oczekiwane), "daty_z_tekstu": daty[:6],
                "jednostek": d["jednostek"], "tytul": akt.get("tytul"),
            })

    rozjazdy.sort(key=lambda r: -r["jednostek"])
    with (WYJSCIE / "KONTROLA-dopasowanie-tekstu.jsonl").open(
            "w", encoding="utf-8") as f:
        for r in rozjazdy:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    sprawdzonych = licznik["zgodne"] + licznik["rozjazd-daty"]
    return {
        **dict(licznik),
        "sprawdzonych": sprawdzonych,
        "udzial_zgodnych": round(licznik["zgodne"] / max(1, sprawdzonych), 4),
        "jednostek_w_aktach_z_rozjazdem": sum(r["jednostek"] for r in rozjazdy),
    }


# ------------------------------------------------------------------- wejście


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--biegnij", action="store_true")
    ap.add_argument("--scal", action="store_true")
    ap.add_argument("--porownaj", action="store_true")
    ap.add_argument("--kontrola", action="store_true",
                    help="czy tekst pod aktem jest tekstem tego aktu")
    ap.add_argument("--wszystko", action="store_true")
    ap.add_argument("--na-czesc", type=int, default=150)
    ap.add_argument("--na-shard", type=int, default=200000)
    ap.add_argument("--procesow", type=int, default=6)
    ap.add_argument("--okres", type=int, default=180, help="sekundy między wpisami postępu")
    ap.add_argument("--probka-tekstu", type=int, default=2000)
    ap.add_argument("--v3", dest="v3", action="store_true", default=True)
    ap.add_argument("--bez-v3", dest="v3", action="store_false")
    a = ap.parse_args()
    try:
        os.nice(10)
    except OSError:
        pass
    WYJSCIE.mkdir(parents=True, exist_ok=True)

    wynik: dict = {}
    if a.biegnij or a.wszystko:
        biegnij(a.na_czesc, a.procesow, a.v3, a.okres)
    if a.scal or a.wszystko:
        zapisz_postep("scalanie części w shardy")
        wynik["scalenie"] = scal(a.na_shard)
        wynik.update(metryka(wynik.pop("scalenie")))
        (WYJSCIE / "METRYKA-pelny.json").write_text(
            json.dumps(wynik, ensure_ascii=False, indent=2), encoding="utf-8")
        zapisz_postep("metryka zapisana: " + json.dumps(
            {k: v for k, v in wynik.items() if not isinstance(v, dict)},
            ensure_ascii=False))
    def dopisz_do_metryki(klucz: str, wartosc: dict) -> None:
        sciezka = WYJSCIE / "METRYKA-pelny.json"
        pelna = json.loads(sciezka.read_text(encoding="utf-8")) if sciezka.exists() else {}
        pelna[klucz] = wartosc
        pelna["wykonano"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        sciezka.write_text(json.dumps(pelna, ensure_ascii=False, indent=2),
                           encoding="utf-8")

    if a.porownaj or a.wszystko:
        zapisz_postep("porównanie z obecnymi jednostkami")
        dopisz_do_metryki("porownanie_z_artykuly",
                          porownaj_z_artykulami(a.probka_tekstu))
        zapisz_postep("porównanie zapisane")
    if a.kontrola or a.wszystko:
        zapisz_postep("kontrola dopasowania tekstu do aktu")
        dopisz_do_metryki("kontrola_dopasowania_tekstu", kontrola_dopasowania())
        zapisz_postep("kontrola zapisana")


if __name__ == "__main__":
    main()

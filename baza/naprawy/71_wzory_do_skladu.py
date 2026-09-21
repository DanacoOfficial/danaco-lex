#!/usr/bin/env python3
"""Wzory pism do składu: jeden plik `.txt` na wzór, wycięty z książki leżącej w poza-baza.

Ustalenia Operatora z 19.09.2026:
  zrodla/wzory-pism/<zbiór>/<nr>_<tytuł do ~80 znaków>.txt
  w pliku: metryczka `Tytuł:`, `Podstawa prawna:` (gdy jest w tytule), `Zbiór:`, `Nr:`, `Stan prawny:`,
  pusty wiersz, `Treść:` i pełny tekst wzoru (wzór, objaśnienia) bez wiersza tytułowego.
Granice jak w `baza/ladowanie/wzory_pism_wczytaj.py`: ze spisu treści wydawcy, od nagłówka wzoru do
nagłówka następnego; ostatni wzór kończy się na kresce przypisów albo nagłówku części „Literatura".
Przecinek złożony w EPUB znakiem U+201A zamieniany na zwykły. Istniejący plik nie jest nadpisywany;
z `--kwarantanna` plik o innej treści jest przenoszony do zrodla/kwarantanna/2026-09-19-orkiestra/wzory-pism
i dopiero wtedy zapisywany od nowa.

    python-lex baza/naprawy/71_wzory_do_skladu.py --na-sucho --porownaj-z-baza
    python-lex baza/naprawy/71_wzory_do_skladu.py --wykonaj --wykaz /sciezka/wykaz.tsv
    python-lex baza/naprawy/71_wzory_do_skladu.py --wykonaj --kwarantanna
"""
from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import unicodedata
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
ZRODLO = KORZEN / "zrodla" / "poza-baza" / "wzory-pism"
SKLAD = KORZEN / "zrodla" / "wzory-pism"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-orkiestra" / "wzory-pism"
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
SKROTY = {
    "wzory-pism-procesowych-w-sprawach-karnych-dla-obroncow-i-pelnomocnikow-z-objasnieniami":
        "wzory-pism-procesowych-w-sprawach-karnych",
}
RX_POZYCJA = re.compile(r"^\s*- (.+?)\s*$")
RX_WZOR = re.compile(r"^(\d{1,3})\.\s+(.+)$")
RX_ZNAKI = re.compile(r"[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż.-]+")
RX_KRESKA = re.compile(r"^-{20,}\s*$")
RX_KODEKS = re.compile(r"k\.p\.k\.|k\.k\.w\.|k\.k\.|dyrektywy \d{4}/\d+/UE")
RX_PRZEPIS = re.compile(r"art\.\s.*?(?:k\.p\.k\.|k\.k\.w\.|k\.k\.)")
POLSKIE = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def wyrownaj(tekst: str) -> str:
    return unicodedata.normalize("NFC", tekst).replace("‚", ",")


def klucz(tekst: str) -> str:
    return " ".join(wyrownaj(tekst).split())


def skrot_zbioru(stem: str, tytul: str) -> str:
    if stem in SKROTY:
        return SKROTY[stem]
    slowa = re.sub(r"[^a-z0-9]+", " ", tytul.translate(POLSKIE).lower()).split()
    return "-".join(slowa[:6]) or stem


def nazwa_pliku(nr: int, tytul: str) -> str:
    rdzen = RX_ZNAKI.sub("_", tytul).strip("_.-")
    if len(rdzen) > 80:
        rdzen = rdzen[:80]
        if "_" in rdzen[50:]:
            rdzen = rdzen[:rdzen.rfind("_")]
        rdzen = rdzen.rstrip("_.-")
    return f"{nr}_{rdzen}.txt"


def podstawa_z_tytulu(tytul: str) -> str | None:
    """Podstawa z końcówki tytułu po myślniku („– art. 22 k.p.k."), inaczej ostatni przepis w tytule.

    Zawsze dosłowny wycinek tytułu wydawcy: brakującego „art." (wzór 38: „– 180 § 2 k.p.k.") nie dopisujemy.
    """
    m = re.search(r" – (?=art\.\s|\d+[a-z]?\s*§)|\((?=art\.\s)", tytul)
    if m:
        ogon = tytul[m.end():].split(" (", 1)[0]
        konce = list(RX_KODEKS.finditer(ogon))
        if konce:
            return ogon[:konce[-1].end()].strip()
    trafienia = RX_PRZEPIS.findall(tytul)
    return trafienia[-1].strip() if trafienia else None


def rozbierz(sciezka: Path) -> dict:
    wiersze = sciezka.read_text(encoding="utf-8").split("\n")
    niepuste = [w.strip() for w in wiersze if w.strip() and not w.strip().startswith("[")]
    tytul_ksiazki = niepuste[0]
    stan = next((w.removeprefix("Stan prawny na").strip() for w in niepuste[:15] if w.startswith("Stan prawny na")), None)
    i_spis = next(i for i, w in enumerate(wiersze) if w.strip() == "Spis treści")
    spis, i = [], i_spis + 1
    while i < len(wiersze) and (not wiersze[i].strip() or RX_POZYCJA.match(wiersze[i])):
        if wiersze[i].strip():
            spis.append(RX_POZYCJA.match(wiersze[i]).group(1))
        i += 1
    cialo = i
    wzory, bledy, pozycja = [], [], cialo
    naglowki: list[tuple[int, int]] = []
    for idx, nazwa in enumerate(spis):
        m = RX_WZOR.match(nazwa)
        szukany = klucz(nazwa)
        trafienie = next((j for j in range(pozycja, len(wiersze)) if klucz(wiersze[j]) == szukany), None)
        if trafienie is None and m:
            podobne = [(difflib.SequenceMatcher(None, klucz(wiersze[j]), szukany).ratio(), j)
                       for j in range(pozycja, len(wiersze)) if wiersze[j].startswith(f"{m.group(1)}. ")]
            if podobne and max(podobne)[0] >= 0.9:
                trafienie = max(podobne)[1]
                bledy.append(f"nagłówek {m.group(1)} dopasowany przybliżenie ({max(podobne)[0]:.3f})")
        if trafienie is None:
            if m:
                bledy.append(f"brak nagłówka wzoru w treści: {nazwa[:80]}")
            continue
        naglowki.append((idx, trafienie))
        pozycja = trafienie + 1
    for k, (idx, start) in enumerate(naglowki):
        m = RX_WZOR.match(spis[idx])
        if not m:
            continue
        koniec = naglowki[k + 1][1] if k + 1 < len(naglowki) else len(wiersze)
        kreska = next((j for j in range(start + 1, koniec) if RX_KRESKA.match(wiersze[j])), None)
        if kreska is not None:
            koniec = kreska
        tresc = wyrownaj("\n".join(wiersze[start + 1:koniec])).strip("\n")
        tresc = re.sub(r"\n{3,}", "\n\n", tresc).strip()
        tytul = klucz(m.group(2))
        if len(tresc) < 200:
            bledy.append(f"wzór {m.group(1)}: treść krótsza niż 200 znaków ({len(tresc)})")
            continue
        podstawa = podstawa_z_tytulu(tytul)
        if podstawa and podstawa not in tytul:
            bledy.append(f"wzór {m.group(1)}: podstawa spoza tytułu ({podstawa})")
            continue
        wzory.append({"nr": int(m.group(1)), "tytul": tytul, "podstawa": podstawa,
                      "tresc": tresc, "naglowek_wiersz": start + 1})
    numery = [w["nr"] for w in wzory]
    if len(set(numery)) != len(numery):
        bledy.append("powtórzony numer wzoru")
    return {"tytul": tytul_ksiazki, "stan": stan, "wzory": wzory, "bledy": bledy,
            "pozycji_spisu": len(spis), "wzorow_w_spisie": sum(1 for s in spis if RX_WZOR.match(s))}


def tekst_pliku(w: dict, zbior: str, stan: str | None) -> str:
    metryka = [f"Tytuł: {w['tytul']}"]
    if w["podstawa"]:
        metryka.append(f"Podstawa prawna: {w['podstawa']}")
    metryka += [f"Zbiór: {zbior}", f"Nr: {w['nr']}"]
    if stan:
        metryka.append(f"Stan prawny: {stan}")
    return "\n".join([*metryka, "", "Treść:", w["tresc"]]) + "\n"


def splaszcz(tekst: str) -> str:
    return re.sub(r"\s+", "", wyrownaj(tekst))


def porownaj_z_baza(zbiory: dict[str, dict]) -> dict:
    import psycopg

    with psycopg.connect(DSN) as c:
        c.read_only = True
        wiersze = c.execute("SELECT zbior, numer, tytul, podstawa, tresc FROM wzory_budowa.wzor").fetchall()
    baza = {(z, n): (t, p, tr) for z, n, t, p, tr in wiersze}
    raport: dict = {"w_bazie": len(baza), "zgodne_tresc": 0, "roznice": [], "tylko_w_skladzie": [],
                    "tylko_w_bazie": [], "inny_tytul": [], "inna_podstawa": []}
    widziane = set()
    for stem, dane in zbiory.items():
        for w in dane["wzory"]:
            k = (stem, w["nr"])
            if k not in baza:
                raport["tylko_w_skladzie"].append(w["nr"])
                continue
            widziane.add(k)
            t, p, tr = baza[k]
            tr = re.sub(r"^\s*id=\"[^\"]*\"[^>]*>", "", tr)
            tr = re.sub(r"<\w*\s*$", "", tr).strip()
            tr = tr.split(klucz(t), 1)[-1] if klucz(t) in klucz(tr)[:len(t) + 20] else tr
            a, b = splaszcz(tr), splaszcz(w["tresc"])
            b_z_naglowkiem = splaszcz(f"{w['nr']}. {w['tytul']}") + b
            if a == b or a == b_z_naglowkiem or a.endswith(b):
                raport["zgodne_tresc"] += 1
            else:
                r = difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()
                raport["roznice"].append({"nr": w["nr"], "podobienstwo": round(r, 4),
                                          "znakow_baza": len(a), "znakow_sklad": len(b)})
            if klucz(t) != w["tytul"]:
                raport["inny_tytul"].append(w["nr"])
            if (p or None) != w["podstawa"]:
                raport["inna_podstawa"].append({"nr": w["nr"], "baza": p, "sklad": w["podstawa"]})
    raport["tylko_w_bazie"] = sorted(n for (z, n) in baza if (z, n) not in widziane)
    return raport


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    a.add_argument("--cel", type=Path, help="katalog zamiast zrodla/wzory-pism (próbka)")
    a.add_argument("--wykaz", type=Path, help="TSV nr → plik (poza zrodla/)")
    a.add_argument("--porownaj-z-baza", action="store_true", help="odczyt wzory_budowa.wzor i porównanie")
    a.add_argument("--kwarantanna", action="store_true", help="plik o innej treści do kwarantanny, potem zapis")
    w = a.parse_args()
    cel = w.cel or SKLAD
    if w.wykaz and SKLAD in w.wykaz.resolve().parents:
        a.error("wykaz nie może leżeć w zrodla/wzory-pism")
    if w.kwarantanna and (not w.wykonaj or w.cel):
        a.error("--kwarantanna tylko z --wykonaj i bez --cel")

    zbiory, wykaz, odlozone = {}, [], []
    liczby = {"zapisane": 0, "istnieje_zgodny": 0, "istnieje_inny": 0, "do_kwarantanny": 0}
    for plik in sorted(ZRODLO.glob("*.txt")):
        dane = rozbierz(plik)
        zbiory[plik.stem] = dane
        katalog = cel / skrot_zbioru(plik.stem, dane["tytul"])
        for wz in dane["wzory"]:
            docelowy = katalog / nazwa_pliku(wz["nr"], wz["tytul"])
            tekst = tekst_pliku(wz, dane["tytul"], dane["stan"])
            wykaz.append((plik.name, wz["nr"], str(docelowy), len(tekst), wz["naglowek_wiersz"]))
            if not w.wykonaj:
                continue
            if docelowy.exists():
                if docelowy.read_text(encoding="utf-8") == tekst:
                    liczby["istnieje_zgodny"] += 1
                    continue
                odlozony = KWARANTANNA / docelowy.relative_to(SKLAD)
                if not w.kwarantanna or odlozony.exists():
                    liczby["istnieje_inny"] += 1
                    continue
                odlozony.parent.mkdir(parents=True, exist_ok=True)
                os.rename(docelowy, odlozony)
                odlozone.append(str(odlozony))
                liczby["do_kwarantanny"] += 1
            docelowy.parent.mkdir(parents=True, exist_ok=True)
            with open(docelowy, "x", encoding="utf-8") as f:
                f.write(tekst)
            liczby["zapisane"] += 1
    if w.wykaz:
        w.wykaz.parent.mkdir(parents=True, exist_ok=True)
        w.wykaz.write_text("zrodlo\tnr\tplik\tznakow\twiersz_naglowka\n"
                           + "".join("\t".join(map(str, r)) + "\n" for r in wykaz), encoding="utf-8")
    wynik = {
        "tryb": "wykonaj" if w.wykonaj else "na-sucho",
        "zbiory": {s: {"tytul": d["tytul"], "stan": d["stan"], "pozycji_spisu": d["pozycji_spisu"],
                       "wzorow_w_spisie": d["wzorow_w_spisie"], "wzorow": len(d["wzory"]),
                       "z_podstawa": sum(1 for x in d["wzory"] if x["podstawa"]),
                       "znakow": sum(len(x["tresc"]) for x in d["wzory"]), "bledy": d["bledy"]}
                   for s, d in zbiory.items()},
        "pliki": liczby,
        "do_kwarantanny": odlozone,
        "probka": [r[2].rsplit("/", 1)[-1] for r in wykaz[:3]],
    }
    if w.porownaj_z_baza:
        wynik["baza"] = porownaj_z_baza(zbiory)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

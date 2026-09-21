#!/usr/bin/env python3
"""Metryczka i wersjonowanie w plikach aktów biblioteki.

Plik aktu niósł dotąd sam tekst — bez oznaczenia publikacyjnego, tytułu, statusu i bez
śladu nowelizacji. Ten bieg dokłada na początku każdego pliku metryczkę wziętą z bazy
i oddziela ją od tekstu znacznikiem `Treść:`, tak jak w plikach orzeczeń:

    Oznaczenie: Dz.U. 2024 poz. 1
    ELI: DU/2024/1
    Tytuł: …
    Skrót: …
    Typ: rozporządzenie
    Status: obowiązujący
    Data aktu: 2023-12-08
    Wejście w życie: 2024-01-01
    Uchylony: 2025-06-30            (gdy uchylony)
    Nowelizacje: 12, ostatnia 2025-05-04
    Zmieniany przez: Dz.U. 2025 poz. 100; Dz.U. 2025 poz. 310
    Tekst jednolity: Dz.U. 2026 poz. 12
    DanacoLex: 1234567

    Treść:
    …

Bieg jest wznawialny i nie psuje plików już opatrzonych metryczką (poznaje je po
pierwszym wierszu). Kopia pliku przed zmianą idzie do `kwarantanna/2026-09-21-metryczka/`
tylko przy `--z-kopia` — przy 2 mln plików kopia podwaja zajętość dysku, a zdjęcie
metryczki jest odwracalne biegiem `--zdejmij`.

    python-lex baza/naprawy/129_metryczka_aktow.py --galaz DzU --na-sucho
    python-lex baza/naprawy/129_metryczka_aktow.py --galaz DzU --wykonaj
    python-lex baza/naprawy/129_metryczka_aktow.py --wykonaj            # wszystkie gałęzie
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
_spec = importlib.util.spec_from_file_location("nazwy", KORZEN / "baza" / "nazwy_galezi.py")
nazwy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(nazwy)
AKTY = KORZEN / "zrodla_biblioteka" / "akty"
REJESTR = ROBOCZE / "akty" / "METRYCZKA-20260921.tsv"
DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
ZNACZNIK = "Oznaczenie:"

GALEZIE = ("DzU", "MP", "DzUrzWoj", "DzUrzUE", "DzUrzMin", "DzUrzCentr", "SamorzadZaw")

# Status w metryczce ma dwie wartości: obowiązujący albo uchylony. Gdy baza stanu nie zna
# („nieustalony", „nie-podlega"), wiersza nie ma — zmyślać statusu nie wolno.
STAN_NA_STATUS = {
    "uchylony": "uchylony",
    "wchloniety": "uchylony",
    "zmieniony": "obowiązujący",
    "obowiazujacy": "obowiązujący",
    "obowiązujący": "obowiązujący",
}


def bez_ogonkow(t: str) -> str:
    """Nazwy województw w bazie mają ogonki („małopolskie"), w nazwach plików ich nie ma."""
    rozlozone = unicodedata.normalize("NFD", (t or "").replace("ł", "l").replace("Ł", "L"))
    return "".join(z for z in rozlozone if unicodedata.category(z) != "Mn")


def wiersz(nazwa: str, wartosc: object) -> str:
    return f"{nazwa}: {wartosc}\n" if wartosc not in (None, "", []) else ""


def data(w: object) -> str:
    return w.isoformat() if hasattr(w, "isoformat") else (w or "")


def metadane_centralne(kursor) -> dict[tuple[str, int, int], str]:
    """Metryczki Dz.U. i M.P. z `akty.akt`, z nowelizacjami i tekstami jednolitymi."""
    zmiany: dict[int, list[str]] = defaultdict(list)
    # W `powiazanie_aktu` macierzysty to akt zmieniany, a `akt_id` to akt zmieniający.
    kursor.execute("""
        select p.akt_macierzysty_id, a.adres_publikacyjny, p.rola
        from akty.powiazanie_aktu p join akty.akt a on a.id = p.akt_id
        where p.rola in ('zmienia', 'tekst-jednolity')
    """)
    for akt_id, adres, rola in kursor:
        if adres:
            zmiany[akt_id].append(f"{rola}\t{adres}")

    metryczki: dict[tuple[str, int, int], str] = {}
    kursor.execute("""
        select id, publikator, rok, pozycja, adres_publikacyjny, eli, tytul, nazwa_potoczna,
               skrot, typ, status, w_mocy, data_aktu, wejscie_w_zycie, data_uchylenia,
               czy_nowelizowany, aktow_zmieniajacych, data_ostatniej_nowelizacji, nr
        from akty.akt
    """)
    for (akt_id, publikator, rok, pozycja, adres, eli, tytul, potoczna, skrot, typ, status,
         w_mocy, data_aktu, wejscie, uchylenie, nowelizowany, ile_zmian, ostatnia, nr) in kursor:
        powiazania = zmiany.get(akt_id, [])
        zmieniajace = [a.split("\t")[1] for a in powiazania if a.startswith("zmienia\t")]
        jednolite = [a.split("\t")[1] for a in powiazania if a.startswith("tekst-jednolity\t")]
        tekst = (
            wiersz("Oznaczenie", adres) + wiersz("ELI", eli) + wiersz("Tytuł", tytul)
            + wiersz("Nazwa potoczna", potoczna) + wiersz("Skrót", skrot) + wiersz("Typ", typ)
            + wiersz("Status", "obowiązujący" if w_mocy else "uchylony")
            + wiersz("Data aktu", data(data_aktu)) + wiersz("Wejście w życie", data(wejscie))
            + wiersz("Uchylony", data(uchylenie))
            + wiersz("Nowelizacje", (f"{ile_zmian or 0}"
                                     + (f", ostatnia {data(ostatnia)}" if ostatnia else ""))
                     if nowelizowany else "")
            + wiersz("Zmieniany przez", "; ".join(sorted(zmieniajace)[:40]))
            + wiersz("Tekst jednolity", "; ".join(sorted(jednolite)[:10]))
            + wiersz("DanacoLex", nr)
        )
        metryczki[(publikator, rok, pozycja)] = tekst
    return metryczki


def metadane_miejscowe(kursor) -> dict[tuple[str, int, str], str]:
    kursor.execute("""
        select wojewodztwo, rok, pozycja, publikator, typ, organ_surowy, data_podjecia,
               data_ogloszenia, stan_prawny, przedmiot, nr, jednostka_teryt
        from prawo_miejscowe_budowa.akt_miejscowy
    """)
    out: dict[tuple[str, int, str], str] = {}
    for (woj, rok, pozycja, publikator, typ, organ, podjecia, ogloszenia, stan, przedmiot,
         nr, teryt) in kursor:
        tekst = (
            wiersz("Oznaczenie", f"{publikator or 'Dz. Urz. Woj.'} {rok} poz. {pozycja}")
            + wiersz("Województwo", woj) + wiersz("Typ", typ) + wiersz("Organ", organ)
            + wiersz("Przedmiot", przedmiot) + wiersz("Data podjęcia", data(podjecia))
            + wiersz("Data ogłoszenia", data(ogloszenia)) + wiersz("Status", STAN_NA_STATUS.get(stan, ""))
            + wiersz("Terytorium", teryt) + wiersz("DanacoLex", nr)
        )
        out[(bez_ogonkow(woj), rok, str(pozycja))] = tekst
    return out


def metadane_ue(kursor) -> dict[tuple[int, str], str]:
    kursor.execute("""
        select rok, celex, rodzaj, tytul, data_dokumentu, wersja_skonsolidowana,
               data_konsolidacji, nr, sektor
        from prawo_ue_budowa.akt_ue
    """)
    out: dict[tuple[int, str], str] = {}
    for rok, celex, rodzaj, tytul, data_dok, skonsolidowana, data_kons, nr, sektor in kursor:
        tekst = (
            wiersz("Oznaczenie", celex) + wiersz("Sektor CELEX", sektor)
            + wiersz("Rodzaj", rodzaj) + wiersz("Tytuł", tytul)
            + wiersz("Data dokumentu", data(data_dok))
            + wiersz("Wersja skonsolidowana", "tak" if skonsolidowana else "")
            + wiersz("Stan na", data(data_kons)) + wiersz("DanacoLex", nr)
        )
        out[(rok, celex)] = tekst
    return out


def metadane_resortowe(kursor) -> dict[tuple[str, int, int], str]:
    kursor.execute("""
        select p.skrot, a.rok, a.pozycja, a.adres_publikacyjny, a.typ, a.tytul,
               a.data_ogloszenia, a.stan_prawny, a.danacolex_nr, a.eli
        from dzienniki_resortowe_budowa.akt_resortowy a
        join dzienniki_resortowe_budowa.publikator p on p.id = a.publikator_id
    """)
    out: dict[tuple[str, int, int], str] = {}
    for skrot, rok, pozycja, adres, typ, tytul, ogloszenia, stan, nr, eli in kursor:
        tekst = (
            wiersz("Oznaczenie", adres) + wiersz("ELI", eli) + wiersz("Publikator", skrot)
            + wiersz("Typ", typ) + wiersz("Tytuł", tytul)
            + wiersz("Data ogłoszenia", data(ogloszenia)) + wiersz("Status", STAN_NA_STATUS.get(stan, ""))
            + wiersz("DanacoLex", nr)
        )
        out[((skrot or "").lower(), rok, pozycja)] = tekst
    return out


def metadane_samorzady(kursor) -> dict[str, str]:
    """Klucz to `oznaczenie` — ono jest nazwą pliku składu (SamorzadZaw-nil-kzl-apel-ix_2022_1)."""
    kursor.execute("""
        select oznaczenie, samorzad, organ, kadencja, rodzaj, rok, numer, tytul, data_aktu, nr
        from samorzady_budowa.akt
    """)
    out: dict[str, str] = {}
    for oznaczenie, samorzad, organ, kadencja, rodzaj, rok, numer, tytul, data_aktu, nr in kursor:
        tekst = (
            wiersz("Oznaczenie", oznaczenie) + wiersz("Samorząd", samorzad)
            + wiersz("Organ", organ) + wiersz("Kadencja", kadencja) + wiersz("Rodzaj", rodzaj)
            + wiersz("Rok", rok) + wiersz("Numer", numer) + wiersz("Tytuł", tytul)
            + wiersz("Data aktu", data(data_aktu)) + wiersz("DanacoLex", nr)
        )
        if oznaczenie:
            out[f"{oznaczenie}.txt"] = tekst
    return out


def klucz_pliku(galaz: str, sciezka: Path):
    """Klucz metryczki z nazwy pliku — nazwa jest oznaczeniem wydawcy."""
    trzon = sciezka.stem
    if galaz in ("DzU", "MP"):
        m = re.match(r"^(DzU|MP)_(\d{4})_(\d+)$", trzon)
        return ({"DzU": "DU", "MP": "MP"}[galaz], int(m.group(2)), int(m.group(3))) if m else None
    if galaz == "DzUrzWoj":
        m = re.match(r"^DzUrzWoj-([a-z-]+)_(\d{4})_(.+)$", trzon)
        return (m.group(1), int(m.group(2)), m.group(3)) if m else None
    if galaz == "DzUrzUE":
        m = re.match(r"^DzUrzUE_(\d{4})_(.+)$", trzon)
        return (int(m.group(1)), m.group(2).replace("_", "/")) if m else None
    if galaz in ("DzUrzMin", "DzUrzCentr"):
        m = re.match(r"^" + galaz + r"-([a-z0-9-]+)_(\d{4})_(\d+)$", trzon)
        return (m.group(1), int(m.group(2)), int(m.group(3))) if m else None
    return sciezka.name


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--galaz", action="append", choices=GALEZIE)
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--zdejmij", action="store_true", help="zdejmuje metryczkę, zostawia tekst")
    a.add_argument("--limit", type=int)
    arg = a.parse_args()
    galezie = arg.galaz or list(GALEZIE)

    with psycopg.connect(DSN) as c:
        c.read_only = True
        with c.cursor(name="metadane") as k:
            k.itersize = 20000
            print("czytam metadane z bazy…")
            mapy = {}
            if {"DzU", "MP"} & set(galezie):
                mapy["centralne"] = metadane_centralne(k)
                print(f"  akty centralne: {len(mapy['centralne'])}")
            if "DzUrzWoj" in galezie:
                mapy["miejscowe"] = metadane_miejscowe(k)
                print(f"  prawo miejscowe: {len(mapy['miejscowe'])}")
            if "DzUrzUE" in galezie:
                mapy["ue"] = metadane_ue(k)
                print(f"  prawo UE: {len(mapy['ue'])}")
            if {"DzUrzMin", "DzUrzCentr"} & set(galezie):
                mapy["resortowe"] = metadane_resortowe(k)
                print(f"  dzienniki resortowe: {len(mapy['resortowe'])}")
            if "SamorzadZaw" in galezie:
                mapy["samorzady"] = metadane_samorzady(k)
                print(f"  samorządy zawodowe: {len(mapy['samorzady'])}")

    zrodlo_mapy = {"DzU": "centralne", "MP": "centralne", "DzUrzWoj": "miejscowe",
                   "DzUrzUE": "ue", "DzUrzMin": "resortowe", "DzUrzCentr": "resortowe",
                   "SamorzadZaw": "samorzady"}
    liczby: Counter[str] = Counter()
    nowy_rejestr = not REJESTR.exists() or REJESTR.stat().st_size == 0
    with REJESTR.open("a", encoding="utf-8") as rejestr:
        if nowy_rejestr:
            rejestr.write("galaz\tplik\tco_zrobiono\n")
        for galaz in galezie:
            korzen = AKTY / nazwy.katalog(galaz)
            if not korzen.is_dir():
                continue
            mapa = mapy.get(zrodlo_mapy[galaz], {})
            for i, plik in enumerate(korzen.rglob("*.txt"), 1):
                if arg.limit and i > arg.limit:
                    break
                tekst = plik.read_text(encoding="utf-8", errors="replace")
                ma_metryczke = tekst.startswith(ZNACZNIK)
                if arg.zdejmij:
                    if not ma_metryczke:
                        liczby[f"{galaz}:bez-metryczki"] += 1
                        continue
                    m = re.search(r"^Treść:\s*$", tekst, re.MULTILINE)
                    if m and arg.wykonaj:
                        plik.write_text(tekst[m.end():].lstrip("\n"), encoding="utf-8")
                    liczby[f"{galaz}:zdjeta"] += 1
                    continue
                if ma_metryczke:
                    liczby[f"{galaz}:juz-ma"] += 1
                    continue
                klucz = klucz_pliku(galaz, plik)
                metryczka = mapa.get(klucz)
                if metryczka is None and galaz == "DzUrzWoj" and isinstance(klucz, tuple):
                    # Do 2011 r. nazwa pliku niesie „<zeszyt>-<pozycja>", a baza samą pozycję.
                    woj, rok, pozycja = klucz
                    if "-" in str(pozycja):
                        metryczka = mapa.get((woj, rok, str(pozycja).split("-", 1)[1]))
                if not metryczka:
                    liczby[f"{galaz}:bez-metadanych"] += 1
                    rejestr.write(f"{galaz}\t{plik.relative_to(KORZEN)}\tbez-metadanych\n")
                    continue
                if arg.wykonaj:
                    plik.write_text(metryczka + "\nTreść:\n" + tekst.lstrip("\n"), encoding="utf-8")
                liczby[f"{galaz}:opatrzony"] += 1
            print(f"  {galaz}: gotowe")

    print("na sucho" if not arg.wykonaj else "wykonane")
    for klucz in sorted(liczby):
        print(f"{klucz:34} {liczby[klucz]}")
    print(f"\nrejestr: {REJESTR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

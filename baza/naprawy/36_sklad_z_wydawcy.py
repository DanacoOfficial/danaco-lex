#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Naprawa plików składu tam, gdzie skład jest urwany wobec bazy.

Rozstrzygnięcie Operatora: skład jest źródłem prawdy, a baza ma być z niego
odtwarzalna. Gdy plik składu niesie samą zapowiedź ELI albo tekst ucięty,
plik dostaje prawdziwą treść aktu. Kolejność wiarygodności źródeł:

1. postać HTML rejestru ELI (`eli-sejm-html`, `eli-html-wydania`, uzupełnienia),
2. bufor PDF wydawcy (`eli-sejm-pdf/*/*.tekst.txt`),
3. tekst wydobyty wcześniej (`eli-O-tekst`, `eli-O-ocr`),
4. treść z `akty.akt_tekst` — wyjątek od zasady, odnotowywany w pochodzeniu
   wprost jako `odtworzone-z-bazy`.

Kandydat z wydawcy wchodzi, gdy niesie więcej treści niż obecny plik składu.
Dopiero gdy wydawca nic obszerniejszego nie oddaje, plik odtwarzany jest
z bazy — i tylko wtedy, gdy wiersz bazy niesie treść **tej** pozycji.

Odtworzenia z bazy odmawiamy w dwóch wypadkach, bo zapisałoby pod pozycją
cudze albo późniejsze wydanie:

- znacznik `tekst-strony-dziennika-nie-aktu` lub `tekst-cudzy-wedle-naglowka`
  — pod wierszem leży tekst innej pozycji;
- `akt_tekst.postac` to `tekst jednolity` albo `tekst ujednolicony`, a akt nie
  jest obwieszczeniem o ogłoszeniu tekstu jednolitego — wiersz niesie wtedy
  późniejsze wydanie scalone, a nazwa pliku oznacza wydanie pierwotne. Wyjątkiem
  są akty ze znacznikiem `tekst-z-eli-T-nie-tekst-jednolity`: tam etykieta
  postaci jest błędna, a treść należy do tej pozycji.

Pominięte pozycje idą do wykazu, nie w ciszę.

Zapis addytywny: poprzednie brzmienie pliku do `baza/robocze/<bieg>/`,
pochodzenie do `POCHODZENIE-v2.tsv`, wpis w `wspolne.dziennik_biegow`.

Tryby: probe | napraw
"""
import csv
import datetime as dt
import glob
import importlib.util
import os
import shutil
import subprocess
import sys

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
ZRODLA = f"{KORZEN}/zrodla/01-akty-prawne"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
POCHODZENIE = f"{SKLAD}/POCHODZENIE-v2.tsv"
ROZJAZD = f"{KORZEN}/kontrola/rozjazd-sklad-baza-20260916.tsv"
BIEG = "sklad-zrodlem-prawdy-2026-09-16"
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
POMINIECIA = f"{KORZEN}/kontrola/sklad-z-wydawcy-pominiete-20260916.tsv"
WADY_TRESCI_CUDZEJ = ("tekst-strony-dziennika-nie-aktu", "tekst-cudzy-wedle-naglowka")
WADA_ETYKIETY_ELI_T = "tekst-z-eli-T-nie-tekst-jednolity"
POSTACI_SCALONE = ("tekst jednolity", "tekst ujednolicony")

_parser = None


def parser_html():
    """Parser HTML-a rejestru ELI — ten sam, którego używa ładowarka tekstów."""
    global _parser
    if _parser is None:
        opis = importlib.util.spec_from_file_location(
            "parsuj_eli_html", f"{KORZEN}/pozyskiwanie/eli-sejm/parsuj_eli_html.py"
        )
        modul = importlib.util.module_from_spec(opis)
        opis.loader.exec_module(modul)
        _parser = modul
    return _parser


def z_html(sciezka: str) -> str:
    akapity = []
    for jednostka in parser_html().parsuj(sciezka):
        tresc = (jednostka.get("tekst") or "").strip()
        if not tresc:
            continue
        oznaczenie = (jednostka.get("oznaczenie") or "").strip()
        akapity.append(f"{oznaczenie} {tresc}".strip() if oznaczenie else tresc)
    return "\n\n".join(akapity)


def z_pdf(sciezka: str) -> str:
    wynik = subprocess.run(
        ["pdftotext", "-layout", sciezka, "-"],
        capture_output=True, text=True, timeout=600,
    )
    return wynik.stdout


def niebiale(tekst: str) -> int:
    return sum(1 for znak in tekst if not znak.isspace())


def kandydaci(pub: str, rok: str, poz: str) -> list[tuple[str, str, str]]:
    """(nazwa źródła, ścieżka, postać) w kolejności wiarygodności."""
    lista = []
    litera = "D" if pub == "DU" else "M"
    numer = int(poz)
    for katalog in ("eli-sejm-html", "eli-html-wydania",
                    "eli-uzupelnienia-2026-09-16", "eli-uzupelnienia-2026-09-14"):
        sciezka = f"{ZRODLA}/{katalog}/{pub}/{rok}/{poz}.html"
        if os.path.exists(sciezka):
            lista.append((katalog, sciezka, "html"))
    for sciezka in glob.glob(f"{ZRODLA}/eli-sejm-pdf/*/{pub}_{rok}_{poz}.tekst.txt"):
        lista.append(("eli-sejm-pdf", sciezka, "txt"))
        break
    for sciezka in glob.glob(f"{ZRODLA}/eli-sejm-pdf/*/{pub}_{rok}_{poz}.pdf"):
        lista.append(("eli-sejm-pdf", sciezka, "pdf"))
        break
    for katalog in ("eli-O-tekst", "eli-O-ocr"):
        sciezka = f"{ZRODLA}/{katalog}/{pub}/{rok}/{litera}{rok}{numer:04d}.txt"
        if os.path.exists(sciezka):
            lista.append((katalog, sciezka, "txt"))
    return lista


NARZEDZIE = {"html": "parsuj_eli_html", "pdf": "pdftotext -layout", "txt": "kopia"}


def tekst_kandydata(sciezka: str, postac: str) -> str:
    if postac == "html":
        return z_html(sciezka)
    if postac == "pdf":
        return z_pdf(sciezka)
    with open(sciezka, encoding="utf-8", errors="replace") as f:
        return f.read()


def sciezka_skladu(pub: str, rok: str, poz: str) -> str:
    kat = "DzU" if pub == "DU" else pub
    return f"{SKLAD}/{kat}/{rok}/{kat}_{rok}_{poz}.txt"


def zachowaj(plik_skladu: str) -> None:
    """Poprzednie brzmienie do katalogu cofnięcia, z zachowaniem układu ścieżek."""
    wzgledna = os.path.relpath(plik_skladu, KORZEN)
    cel = os.path.join(COFNIECIE, wzgledna)
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    if os.path.exists(plik_skladu) and not os.path.exists(cel):
        shutil.copy2(plik_skladu, cel)


def wiersze_rozjazdu() -> list[dict]:
    with open(ROZJAZD, encoding="utf-8") as f:
        return [w for w in csv.DictReader(f, delimiter="\t")
                if w["werdykt"].startswith("sklad")]


def pliki_rozciete(con: psycopg.Connection) -> set[str]:
    """Pliki, które rozciął bieg rozcinania stron dziennika na pozycje.

    Ten bieg pracuje na tej samej gałęzi i ma mocniejsze kryterium poprawności:
    plik rozcięty niesie treść jednej pozycji, a nie odczyt całej strony.
    Jego rejestr jest kryterium pewnym — znacznik wady nie jest, bo bieg
    rozcinania zdejmuje go z aktów, które rozciął.
    """
    return {r[0] if os.path.isabs(r[0]) else os.path.join(KORZEN, r[0])
            for r in con.execute(
                "SELECT plik FROM naprawy.sklad_strony_przed_20260917")}


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])

    material = wiersze_rozjazdu()
    rozciete = pliki_rozciete(con)
    if limit:
        material = material[:limit]
    elis = ["/".join((w["pub"], w["rok"], w["poz"])) for w in material]

    teksty, wady, postaci = {}, {}, {}
    for eli, tekst, lista_wad, postac in con.execute(
        "SELECT a.eli, t.tekst, a.wady, t.postac FROM akty.akt a "
        "JOIN akty.akt_tekst t ON t.akt_id = a.id WHERE a.eli = ANY(%s)",
        (elis,),
    ):
        teksty[eli] = tekst
        wady[eli] = set(lista_wad or ())
        postaci[eli] = postac

    licznik = {"z-wydawcy": 0, "z-bazy": 0, "bez-poprawy": 0,
               "tresc-cudza-pominieta": 0, "baza-niesie-inne-wydanie": 0,
               "brak-wiersza-w-bazie": 0}
    zrodla_uzyte: dict[str, int] = {}
    pochodzenie, pominiecia = [], []
    czas = dt.datetime.now().replace(microsecond=0).isoformat()

    for wiersz in material:
        pub, rok, poz = wiersz["pub"], wiersz["rok"], wiersz["poz"]
        eli = f"{pub}/{rok}/{poz}"
        plik = sciezka_skladu(pub, rok, poz)
        if eli not in teksty:
            licznik["brak-wiersza-w-bazie"] += 1
            continue
        if plik in rozciete:
            licznik["oddane-rozcieciu"] = licznik.get("oddane-rozcieciu", 0) + 1
            continue
        obecny = ""
        if os.path.exists(plik):
            with open(plik, encoding="utf-8", errors="replace") as f:
                obecny = f.read()
        miara_skladu, miara_bazy = niebiale(obecny), niebiale(teksty[eli])

        najlepszy, miara, opis = None, miara_skladu, None
        for nazwa, sciezka, postac in kandydaci(pub, rok, poz):
            try:
                tresc = tekst_kandydata(sciezka, postac)
            except Exception:
                continue
            if niebiale(tresc) > miara:
                najlepszy, miara = tresc, niebiale(tresc)
                opis = (nazwa, sciezka, NARZEDZIE[postac])

        if najlepszy is not None and miara > miara_skladu * 1.02:
            nowa, zrodlo, narzedzie, pewnosc = (
                najlepszy, os.path.relpath(opis[1], KORZEN), opis[2], "z-wydawcy")
            licznik["z-wydawcy"] += 1
            zrodla_uzyte[opis[0]] = zrodla_uzyte.get(opis[0], 0) + 1
        elif wady[eli] & set(WADY_TRESCI_CUDZEJ):
            licznik["tresc-cudza-pominieta"] += 1
            pominiecia.append((eli, plik, "tresc-bazy-nie-jest-trescia-tej-pozycji",
                               miara_skladu, miara_bazy))
            continue
        elif (postaci.get(eli) in POSTACI_SCALONE
              and WADA_ETYKIETY_ELI_T not in wady[eli]):
            licznik["baza-niesie-inne-wydanie"] += 1
            pominiecia.append((eli, plik,
                               f"baza-niesie-{postaci[eli].replace(' ', '-')}",
                               miara_skladu, miara_bazy))
            continue
        elif miara_bazy > miara_skladu * 1.02:
            nowa, zrodlo, narzedzie, pewnosc = (
                teksty[eli], "akty.akt_tekst", "odczyt z bazy", "odtworzone-z-bazy")
            licznik["z-bazy"] += 1
        else:
            licznik["bez-poprawy"] += 1
            pominiecia.append((eli, plik, "brak-zrodla-obszerniejszego-od-skladu",
                               miara_skladu, miara_bazy))
            continue

        if tryb == "napraw":
            zachowaj(plik)
            os.makedirs(os.path.dirname(plik), exist_ok=True)
            with open(plik, "w", encoding="utf-8") as f:
                f.write(nowa if nowa.endswith("\n") else nowa + "\n")
        galaz = "DzU" if pub == "DU" else pub
        pochodzenie.append((os.path.basename(plik), galaz,
                            os.path.relpath(plik, KORZEN), zrodlo, narzedzie,
                            czas, pewnosc, BIEG))

    for nazwa, ile in licznik.items():
        print(f"{nazwa:26s} {ile:>6d}")
    print("źródła użyte:", zrodla_uzyte)

    if tryb != "napraw":
        print("\ntryb próbny — nic nie zapisano")
        return

    with open(POCHODZENIE, "a", encoding="utf-8") as f:
        for w in pochodzenie:
            f.write("\t".join(w) + "\n")
    with open(POMINIECIA, "w", encoding="utf-8") as f:
        f.write("eli\tplik_skladu\tpowod\tznakow_sklad\tznakow_baza\n")
        for w in pominiecia:
            f.write("\t".join(str(x) for x in w) + "\n")
    con.execute(
        "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
        "wejscie, wyjscie, odrzucone, metryka, wynik) "
        "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, %s)",
        (BIEG, "baza/naprawy/36_sklad_z_wydawcy.py", czas, len(material),
         licznik["z-wydawcy"] + licznik["z-bazy"],
         len(pominiecia),
         psycopg.types.json.Jsonb(
             {"licznik": licznik, "zrodla": zrodla_uzyte,
              "opis": "naprawa plikow skladu z postaci wydawcy i z bazy",
              "cofniecie": os.path.relpath(COFNIECIE, KORZEN),
              "pominiecia": os.path.relpath(POMINIECIA, KORZEN)}),
         "ok"),
    )
    con.commit()
    print(f"\npochodzenie dopisane: {len(pochodzenie)} wierszy")
    print(f"pominięcia: {POMINIECIA} ({len(pominiecia)})")
    print(f"cofnięcie: {COFNIECIE}")


if __name__ == "__main__":
    main()

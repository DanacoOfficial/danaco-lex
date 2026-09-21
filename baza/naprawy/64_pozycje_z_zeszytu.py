#!/usr/bin/env python3
"""Wycięcie pozycji dziennika wojewódzkiego z zeszytu, gdy pozycji brakuje w składzie.

CO SIĘ STAŁO
Część roczników sprzed 2012 leży w kanałach tylko jako cały zeszyt dziennika (`_ksiegi/NNNN.txt`),
a w składzie brakuje jego pozycji. Przykład: Dz. Urz. Woj. Kujawsko-Pomorskiego 2009 nr 31,
pozycje 628–675.

REGUŁA
Granice wyłącznie ze znaczników wydawcy. Nagłówek pozycji to jej numer w dwóch kolejnych wierszach
albo pojedynczy numer, po którym od razu stoi rodzaj aktu (UCHWAŁA, ZARZĄDZENIE…); pojedynczy numer
bez aktu za nim to znacznik końca strony, a numery spisu treści nie mają aktu za sobą. Pozycja kończy
się przed nagłówkiem następnej. Cięcie zapada tylko wtedy, gdy nagłówek jest jednoznaczny, w wycinku
nie stoi nagłówek innej pozycji, a początek pozycji zawiera słowa ze spisu treści zeszytu. Istniejący plik składu nigdy nie jest nadpisywany.
Z `--baza` tekst aktu nadzoru tej pozycji dostaje tekst nowego pliku; stary trafia do rejestru
`naprawy.nadzor_tekst_ze_skladu_20260919`, wspólnego z naprawą 63.

    python-lex baza/naprawy/64_pozycje_z_zeszytu.py ZESZYT WOJ ROK NR POZ [POZ …] --na-sucho
    python-lex baza/naprawy/64_pozycje_z_zeszytu.py ZESZYT WOJ ROK NR POZ [POZ …] --wykonaj --baza
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
SKLAD = KORZEN / "zrodla" / "akty" / "DzUrzWoj"
REJESTR = "naprawy.nadzor_tekst_ze_skladu_20260919"
# Wzorce „$" → „§" z biegu 123 Dz.U. (dawniej baza/czyszczenie/paragraf_z_dolara.py), bez wzorca na cyfrę 8 i literę S.
PARAGRAF = [
    re.compile(r"(?m)^[ \t]*\$[ \t]*(?=[0-9IlXV])"),
    re.compile(r"(?<!\d)(?<!\d )\$[ \t]*(?=\d)"),
    re.compile(r"(?m)^[ \t]*ę[ \t]*(?=\d+\s*[.,)])"),
]
RX_SLOWO = re.compile(r"[^\W\d_]{4,}")
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-wymienione-uszkodzone"
RODZAJE = ("UCHWAŁA|ZARZĄDZENIE|ROZPORZĄDZENIE|ROZSTRZYGNIĘCIE|INFORMACJA|OBWIESZCZENIE|POROZUMIENIE|"
           "SPRAWOZDANIE|ANEKS|POSTANOWIENIE|OGŁOSZENIE|KOMUNIKAT|UMOWA|STATUT|DECYZJA")
# Rodzaj aktu wersalikami, a w dziennikach sprzed ok. 2007 r. także zwykłą pisownią („Rozporządzenie Nr …").
RX_RODZAJ = re.compile(rf"^\s*(?:{RODZAJE}|{'|'.join(r.capitalize() for r in RODZAJE.split('|'))})\b")


def spis_tresci(wiersze: list[str]) -> str:
    """Wszystko przed pierwszym nagłówkiem pozycji, po którym stoi rodzaj aktu — to spis treści."""
    for i, w in enumerate(wiersze):
        if re.fullmatch(r"\s*\d{1,4}\s*", w):
            dalej = [x for x in wiersze[i + 1:i + 4] if x.strip()]
            if dalej and RX_RODZAJ.match(dalej[0]):
                return "\n".join(wiersze[:i])
    return ""


def blok_tytulu(tresc: str) -> str:
    """Wiersze od nagłówka do podstawy prawnej: rodzaj, organ, data i przedmiot aktu."""
    blok = []
    for w in tresc.split("\n")[1:14]:
        if w.strip().startswith("Na podstawie"):
            break
        blok.append(w)
    return " ".join(blok)


def podmien(tekst: str) -> tuple[str, int]:
    ile = 0
    for wzor in PARAGRAF:
        tekst, n = wzor.subn("§ ", tekst)
        ile += n
    return tekst, ile


def niepuste_po(wiersze: list[str], i: int, ile: int = 2) -> list[str]:
    return [w.strip() for w in wiersze[i + 1:i + 8] if w.strip()][:ile]


RX_PAGINA = re.compile(r"Poz\.\s*([\d,\si]+)")
OCR = False


def naglowek_ocr(wiersze: list[str], numer: int) -> int | None:
    """Tekst z OCR: samodzielny numer, a najbliższa pagina nad nim (ta sama strona, do 250 wierszy wstecz) wymienia
    ten numer; obok nie ma sąsiednich numerów (spis treści stawia je gęsto, jeden pod drugim)."""
    n = str(numer)
    kandydaci = []
    for i, w in enumerate(wiersze):
        if w.strip() != n:
            continue
        otoczenie = {x.strip() for x in wiersze[max(0, i - 4):i + 5]}
        if str(numer - 1) in otoczenie or str(numer + 1) in otoczenie:
            continue
        pagina = next((RX_PAGINA.findall(x) for x in reversed(wiersze[max(0, i - 250):i]) if RX_PAGINA.search(x)), [])
        if any(n in re.findall(r"\d+", p) for p in pagina):
            kandydaci.append(i)
    return kandydaci[0] if len(kandydaci) == 1 else None


def naglowek(wiersze: list[str], numer: int) -> int | None:
    if OCR:
        return naglowek_ocr(wiersze, numer)
    """Początek pozycji: numer w dwóch kolejnych wierszach („644 / 644", drugi bywa rozstrzelony: „12 16")
    albo pojedynczy numer, po którym od razu stoi rodzaj aktu. Pojedynczy numer bez aktu za nim to znacznik
    końca poprzedniej strony."""
    n = str(numer)

    def zwarty(x: str) -> str:
        return x.replace(" ", "").strip()

    kandydaci = []
    for i, w in enumerate(wiersze):
        if w.strip() != n or (i > 0 and zwarty(wiersze[i - 1]) == n):
            continue
        dalej = niepuste_po(wiersze, i)
        if dalej and zwarty(dalej[0]) == n:
            dalej = niepuste_po(wiersze, i + 1 + next(k for k, x in enumerate(wiersze[i + 1:]) if zwarty(x) == n))
        if dalej and RX_RODZAJ.match(dalej[0]):
            kandydaci.append(i)
    return kandydaci[0] if len(kandydaci) == 1 else None


def wytnij(tekst: str, numer: int) -> tuple[str | None, str]:
    wiersze = tekst.split("\n")
    poczatek = naglowek(wiersze, numer)
    if poczatek is None:
        return None, f"nagłówek {numer} nie jest jednoznaczny"
    koniec = None
    for nastepny in range(numer + 1, numer + 6):
        k = naglowek(wiersze, nastepny)
        if k is not None and k > poczatek:
            koniec = k
            break
    if koniec is None:
        pozniejsze = [i for i, w in enumerate(wiersze[poczatek + 1:], poczatek + 1)
                      if w.strip().isdigit() and int(w.strip()) > numer and naglowek(wiersze, int(w.strip())) == i]
        if pozniejsze:
            return None, f"brak nagłówka następnej pozycji za nagłówkiem {numer}"
        stopka = [i for i, w in enumerate(wiersze[poczatek + 1:], poczatek + 1)
                  if w.strip().startswith(("Sprzedaż Dziennika", "Wydawca:"))]
        koniec = stopka[0] if stopka else len(wiersze)
    for inny in range(numer - 5, numer + 6):
        k = naglowek(wiersze, inny) if inny not in (numer,) and inny > 0 else None
        if k is not None and poczatek < k < koniec:
            return None, f"w wycinku stoi nagłówek pozycji {inny}"
    return "\n".join(wiersze[poczatek:koniec]).strip() + "\n", "ok"


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("zeszyt", type=Path)
    a.add_argument("woj")
    a.add_argument("rok", type=int)
    a.add_argument("nr", type=int, help="numer zeszytu dziennika")
    a.add_argument("pozycje", type=int, nargs="+")
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    a.add_argument("--baza", action="store_true", help="wymień tekst aktu nadzoru tej pozycji")
    a.add_argument("--ocr", action="store_true", help="zeszyt z OCR: nagłówek wedle paginy, nie wedle rodzaju aktu")
    a.add_argument("--tytuly", type=Path, help="TSV: pozycja<TAB>tytuł z wykazu wydawcy; odniesienie tożsamości")
    a.add_argument("--zastap", action="store_true", help="uszkodzony plik tej pozycji idzie do kwarantanny, wycinek go zastępuje")
    a.add_argument("--zrodlo", help="pochodzenie zeszytu do POCHODZENIE-v2 (domyślnie ścieżka zeszytu)")
    w = a.parse_args()
    global OCR
    OCR = w.ocr
    w.zeszyt = w.zeszyt.resolve()
    tekst = w.zeszyt.read_text(encoding="utf-8")
    spis = spis_tresci(tekst.split("\n"))
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    zrodlo = w.zrodlo or (str(w.zeszyt.relative_to(KORZEN)) if w.zeszyt.is_relative_to(KORZEN) else str(w.zeszyt))
    tytuly = {}
    if w.tytuly:
        for wiersz in w.tytuly.read_text(encoding="utf-8").splitlines():
            n, _, t = wiersz.partition("\t")
            if n.strip().isdigit():
                tytuly[int(n)] = t
    katalog = SKLAD / w.woj / str(w.rok)
    wyciete = []
    for poz in w.pozycje:
        cel = katalog / f"DzUrzWoj-{w.woj}_{w.rok}_{w.nr}-{poz}.txt"
        stare = [katalog / n for n in os.listdir(katalog) if re.search(rf"_{w.rok}_(?:\d+-)?{poz}\.txt$", n)] if w.zastap else []
        if cel.exists() and not w.zastap:
            print(f"{poz}: plik już jest w składzie — pomijam ({cel.name})")
            continue
        tresc, powod = wytnij(tekst, poz)
        if tresc is None:
            print(f"{poz}: nie tnę — {powod}")
            continue
        tresc, paragrafow = podmien(tresc)
        if poz in tytuly:
            wzor = set(RX_SLOWO.findall(tytuly[poz].lower()))
            pokrycie = len(wzor & set(RX_SLOWO.findall(tresc[:4000].lower()))) / len(wzor) if wzor else 0.0
        elif w.ocr:
            # Przy OCR odniesieniem jest tytuł aktu z wykazu wydawcy (zapisany w bazie), nie spis treści zeszytu.
            with psycopg.connect(DSN) as c:
                tytul = c.execute("SELECT tytul FROM nadzor_budowa.akt_nadzoru WHERE wojewodztwo = %s AND rok = %s AND pozycja = %s",
                                  (w.woj, w.rok, poz)).fetchone()
            wzor = set(RX_SLOWO.findall((tytul[0] if tytul else "").lower()))
            pokrycie = len(wzor & set(RX_SLOWO.findall(tresc[:4000].lower()))) / len(wzor) if wzor else 0.0
        else:
            pierwsze = set(RX_SLOWO.findall(blok_tytulu(tresc).lower()))
            w_spisie = set(RX_SLOWO.findall(spis.lower()))
            pokrycie = len(pierwsze & w_spisie) / len(pierwsze) if pierwsze else 0.0
        if pokrycie < 0.5:
            print(f"{poz}: nie tnę — początek pozycji nie zgadza się ze spisem treści ({pokrycie:.2f})")
            continue
        print(f"{poz}: {len(tresc)} znaków, zgodność ze spisem {pokrycie:.2f}, „$” → „§”: {paragrafow} → {cel.name}")
        print("    " + " ".join(tresc.split())[:160])
        wyciete.append((poz, cel, tresc, stare))
    if not w.wykonaj:
        return 0
    with (ROBOCZE / "akty" / "POCHODZENIE-v2.tsv").open("a", encoding="utf-8") as pochodzenie:
        for poz, cel, tresc, stare in wyciete:
            for stary in stare:
                KWARANTANNA.mkdir(parents=True, exist_ok=True)
                os.rename(stary, KWARANTANNA / stary.name)
            cel.write_text(tresc, encoding="utf-8")
            pochodzenie.write(f"{cel.name}\tDzUrzWoj\t{cel.relative_to(KORZEN)}\t{zrodlo}"
                              f"\t64_pozycje_z_zeszytu\t{teraz}\tciecie-wedle-naglowkow\tpozycja {poz} z zeszytu nr {w.nr}\n")
    print(f"zapisano do składu: {len(wyciete)}")
    if w.baza and wyciete:
        with psycopg.connect(DSN) as c:
            for poz, cel, tresc, _ in wyciete:
                wiersz = c.execute("""SELECT a.id, t.tekst, a.plik_zrodlowy, a.znakow_tresci
                                      FROM nadzor_budowa.akt_nadzoru a LEFT JOIN nadzor_budowa.tresc t ON t.akt_id = a.id
                                      WHERE a.wojewodztwo = %s AND a.rok = %s AND a.pozycja = %s""",
                                   (w.woj, w.rok, poz)).fetchone()
                if not wiersz:
                    continue
                akt_id, stary, plik, znakow = wiersz
                c.execute(f"""INSERT INTO {REJESTR} (akt_id, stary_tekst, stary_plik, stary_znakow, nowy_plik, zgodnosc)
                              VALUES (%s, %s, %s, %s, %s, NULL)""", (akt_id, stary, plik, znakow, str(cel)))
                if c.execute("UPDATE nadzor_budowa.tresc SET tekst = %s WHERE akt_id = %s", (tresc, akt_id)).rowcount == 0:
                    c.execute("INSERT INTO nadzor_budowa.tresc (akt_id, tekst) VALUES (%s, %s)", (akt_id, tresc))
                c.execute("UPDATE nadzor_budowa.akt_nadzoru SET plik_zrodlowy = %s, znakow_tresci = %s WHERE id = %s",
                          (str(cel), len(tresc), akt_id))
                print(f"baza: akt nadzoru {akt_id} (pozycja {poz}) dostał tekst z nowego pliku składu")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

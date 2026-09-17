#!/usr/bin/env python3
"""Publikatory spoza Legislatora, spoza rejestru gov.pl i spoza zakresu ad7c8c5.

Dzialka rozlaczna, uzgodniona po wykazach `publikatory*.tsv`: GUS, WUG, UTK,
GUM, NBP, ABW, AW, ULC, GIOS, MGMiZS. Kazdy serwis ma wlasny uklad strony, wiec
zbieracz wykazu dobiera sie po kolumnie `silnik`.

Tresc kazdy z nich oddaje jako PDF — warstwy HTML nie maja. Zapisujemy wylacznie
tekst: PDF laduje do katalogu roboczego, `pdftotext -layout` wyjmuje warstwe
tekstowa, PDF znika. Nazwa pliku to oznaczenie publikacyjne wydawcy.

    python3 pozyskiwanie/dzienniki-resortowe/pobierz_poza_rejestrem.py --rozpoznanie
    python3 pozyskiwanie/dzienniki-resortowe/pobierz_poza_rejestrem.py --publikatory gus,wug --watki 8
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
ROBOCZY = Path("/danaco/uzytkownik/danaco-root/tmp/claude-1001/"
               "-danaco-projekty-danaco-lex/2e22b05e-4783-4c57-a2d8-20a9a5c815b3/"
               "scratchpad/pdf-robocze")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
# Certyfikaty czesci serwisow resortowych nie maja pelnego lancucha w naszym
# magazynie; bez tego polaczenie schodzi na HTTP i oddaje 301 (patrz
# dokumentacja/KANALY-POZYSKANIA.md, "Pulapki").
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

PUBLIKATORY = {
    "gus": {"grupa": "DzUrzCentr", "katalog": "glownego-urzedu-statystycznego",
            "silnik": "gus", "baza": "https://dziennikigus.stat.gov.pl",
            "lata": range(2003, 2027),
            "nazwa": "Dziennik Urzędowy Głównego Urzędu Statystycznego"},
    "wug": {"grupa": "DzUrzCentr", "katalog": "wyzszego-urzedu-gorniczego",
            "silnik": "wug", "baza": "http://edzienniki.wug.gov.pl",
            "lata": range(2012, 2027),
            "nazwa": "Dziennik Urzędowy Wyższego Urzędu Górniczego"},
    "utk": {"grupa": "DzUrzCentr", "katalog": "urzedu-transportu-kolejowego",
            "silnik": "utk", "baza": "https://dziennikurzedowy.utk.gov.pl",
            "lata": range(2012, 2027),
            "nazwa": "Dziennik Urzędowy Urzędu Transportu Kolejowego"},
}


def pobierz(url: str, czas: int = 60) -> bytes:
    zad = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept-Language": "pl,en;q=0.8"})
    return urllib.request.urlopen(zad, timeout=czas, context=CTX).read()


def tekst(url: str, czas: int = 60) -> str:
    return pobierz(url, czas).decode("utf-8", errors="replace")


# --- zbieracze wykazu: (poz, adres_pdf) dla rocznika ---------------------------

def wykaz_gus(kfg: dict, rok: int) -> list[tuple[int, str]]:
    """Strona rocznika GUS-u: `/dzienniki-urzedowe-gus/<rok>,arch.html`.

    Numer pozycji siedzi w nazwie pliku (`dz_24_poz007.pdf`), nie w tresci
    odnosnika — dlatego czytamy go stamtad, a nie z etykiety.
    """
    s = tekst(f"{kfg['baza']}/dzienniki-urzedowe-gus/{rok},arch.html")
    wynik = {}
    for m in re.finditer(r'href="([^"]*?poz(\d{1,4})[^"]*?\.pdf)"', s, re.I):
        wynik.setdefault(int(m.group(2)), urllib.parse.urljoin(kfg["baza"], m.group(1)))
    return sorted(wynik.items())


def wykaz_wug(kfg: dict, rok: int) -> list[tuple[int, str]]:
    """Strona rocznika WUG-u: `?<rok>`, pliki `files/DU_WUG-<rok>-<poz>.pdf`."""
    s = tekst(f"{kfg['baza']}/?{rok}")
    wynik = {}
    for m in re.finditer(r'href="([^"]*DU_WUG-(\d{4})-(\d{1,4})\.pdf)"', s, re.I):
        if int(m.group(2)) == rok:
            wynik.setdefault(int(m.group(3)), urllib.parse.urljoin(kfg["baza"] + "/", m.group(1)))
    return sorted(wynik.items())


def wykaz_utk(kfg: dict, rok: int) -> list[tuple[int, str]]:
    """Strona rocznika UTK z listowaniem po stronach (`?page=N`).

    Nazwa pliku ma postac `DU<rok><poz:04d><wydanie:02d>-sig.pdf`: po roku stoi
    czterocyfrowy numer pozycji i dwucyfrowy numer wydania pliku. Obcinanie
    koncowych zer dawalo dobry wynik tylko dla wydania `00` — przy wydaniu `01`
    i dalszych numer pozycji urastal stokrotnie (poz. 55 czytana jako 5501).
    """
    wynik: dict[int, str] = {}
    for strona in range(1, 40):
        adres = f"{kfg['baza']}/du/dzienniki/{rok}"
        if strona > 1:
            adres += f"?page={strona}"
        try:
            s = tekst(adres)
        except Exception:
            break
        znalezione = re.findall(r'href="([^"]*/DU' + str(rok) + r'(\d{2,6})-sig\.pdf)"', s, re.I)
        if not znalezione:
            break
        nowe = 0
        for sciezka, ogon in znalezione:
            poz = int(ogon[:-2] or "0") if len(ogon) > 2 else int(ogon)
            if poz and poz not in wynik:
                wynik[poz] = urllib.parse.urljoin(kfg["baza"], sciezka)
                nowe += 1
        if not nowe:
            break
    return sorted(wynik.items())


ZBIERACZE = {"gus": wykaz_gus, "wug": wykaz_wug, "utk": wykaz_utk}


# --- zapis ---------------------------------------------------------------------

def plik_docelowy(skrot: str, kfg: dict, rok: int, poz: int) -> Path:
    return (SKLAD / kfg["grupa"] / kfg["katalog"] / str(rok)
            / f"{kfg['grupa']}-{skrot}_{rok}_{poz:05d}.txt")


def jeden_akt(skrot: str, kfg: dict, rok: int, poz: int, adres: str) -> str:
    cel = plik_docelowy(skrot, kfg, rok, poz)
    if cel.exists() and cel.stat().st_size > 0:
        return "juz-bylo"
    ROBOCZY.mkdir(parents=True, exist_ok=True)
    tmp = ROBOCZY / f"{skrot}_{rok}_{poz:05d}.pdf"
    try:
        dane = pobierz(adres, czas=120)
    except Exception as e:
        return f"blad-pobrania:{type(e).__name__}"
    if not dane.startswith(b"%PDF"):
        return "nie-pdf"
    tmp.write_bytes(dane)
    try:
        wynik = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8",
                                str(tmp), "-"],
                               capture_output=True, timeout=180)
        tresc = wynik.stdout.decode("utf-8", errors="replace").strip()
    except Exception as e:
        tmp.unlink(missing_ok=True)
        return f"blad-wyjecia:{type(e).__name__}"
    finally:
        # PDF znika zawsze — skladem jest tekst, nie plik zrodlowy.
        tmp.unlink(missing_ok=True)
    if len(tresc) < 40:
        # Skan bez warstwy tekstowej. Nie zapisujemy pustego pliku, zeby nie
        # udawac pokrycia; taka pozycja wraca w nastepnym biegu.
        return "brak-warstwy-tekstowej"
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tresc + "\n", encoding="utf-8")
    return "pobrano"


def rozpoznanie(skroty: list[str]) -> int:
    calosc = {}
    for skrot in skroty:
        kfg = PUBLIKATORY[skrot]
        zbieracz = ZBIERACZE[kfg["silnik"]]
        per_rok, suma, w_skladzie = {}, 0, 0
        for rok in kfg["lata"]:
            try:
                poz = zbieracz(kfg, rok)
            except Exception as e:
                per_rok[rok] = f"blad:{type(e).__name__}"
                continue
            if not poz:
                continue
            mam = sum(1 for p, _ in poz if plik_docelowy(skrot, kfg, rok, p).exists())
            per_rok[rok] = {"deklarowane": len(poz), "w_skladzie": mam}
            suma += len(poz)
            w_skladzie += mam
        calosc[skrot] = {"nazwa": kfg["nazwa"], "deklarowane": suma,
                         "w_skladzie": w_skladzie, "brak": suma - w_skladzie,
                         "roczniki": per_rok}
        print(f"{skrot:6s} deklaruje {suma:6d}  w skladzie {w_skladzie:6d}  "
              f"brak {suma - w_skladzie:6d}", flush=True)
    (KORZEN / "dzienniki" / "METRYKA-publikatory-poza-rejestrem.json").write_text(
        json.dumps(calosc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


def bieg(skroty: list[str], watki: int) -> int:
    licz: dict[str, int] = {}
    for skrot in skroty:
        kfg = PUBLIKATORY[skrot]
        zbieracz = ZBIERACZE[kfg["silnik"]]
        zadania = []
        for rok in kfg["lata"]:
            try:
                for poz, adres in zbieracz(kfg, rok):
                    zadania.append((rok, poz, adres))
            except Exception as e:
                print(f"{skrot} {rok}: wykaz nieczytelny ({type(e).__name__})", flush=True)
        print(f"{skrot}: pozycji do sprawdzenia {len(zadania)}", flush=True)
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=watki) as pula:
            przyszle = {pula.submit(jeden_akt, skrot, kfg, r, p, a): (r, p)
                        for r, p, a in zadania}
            for i, f in enumerate(as_completed(przyszle), start=1):
                wynik = f.result()
                klucz = f"{skrot}:{wynik.split(':')[0]}"
                licz[klucz] = licz.get(klucz, 0) + 1
                if i % 200 == 0:
                    print(f"  {skrot} {i}/{len(zadania)} "
                          f"({i / max(time.time() - t0, 1):.1f}/s)", flush=True)
    print(json.dumps(licz, ensure_ascii=False, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--publikatory", default=",".join(PUBLIKATORY))
    ap.add_argument("--rozpoznanie", action="store_true")
    ap.add_argument("--watki", type=int, default=6)
    a = ap.parse_args()
    skroty = [s.strip() for s in a.publikatory.split(",") if s.strip()]
    nieznane = [s for s in skroty if s not in PUBLIKATORY]
    if nieznane:
        ap.error(f"nieznany publikator: {', '.join(nieznane)}")
    if not shutil.which("pdftotext"):
        print("brak pdftotext — bez niego nie ma jak wyjac warstwy tekstowej",
              file=sys.stderr)
        return 3
    if a.rozpoznanie:
        return rozpoznanie(skroty)
    return bieg(skroty, a.watki)


if __name__ == "__main__":
    raise SystemExit(main())

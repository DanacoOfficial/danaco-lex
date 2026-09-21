#!/usr/bin/env python3
"""Wymiana uszkodzonych plików składu Dz.U., M.P. i prawa UE na tekst pobrany od wydawcy.

Decyzja Operatora z 19.09.2026: naprawić, gdzie się da; gdzie niemożliwe — zakończyć na tym, co jest.
Dz.U. i M.P.: API ELI Sejmu, `text.pdf` (wydanie ogłoszone) → `pdftotext -layout`. Prawo UE: CELLAR,
`publications.europa.eu/resource/celex/<CELEX>` z `Accept-Language: pol`, HTML → tekst.
Nowy tekst wchodzi tylko wtedy, gdy ma najwyżej 5 krzaków `�`, a stary więcej, i niesie co najmniej połowę
słów starego (słowo = co najmniej 4 litery), chyba że krzaki to ponad 10 % starego pliku (bajty obrazka zapisane jako
tekst) — wtedy wystarczy czysty nowy tekst od 1000 znaków. Stary plik idzie do kwarantanny.

    python-lex baza/naprawy/67_wymiana_uszkodzonych_dzu_ue.py LISTA [--wykonaj]
"""
from __future__ import annotations

import argparse
import html
import importlib.util
import os
import re
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
AKTY = KORZEN / "zrodla" / "akty"
_spec = importlib.util.spec_from_file_location("braki", Path(__file__).with_name("65_braki_dziennikow_wojewodzkich.py"))
braki = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(braki)
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-wymienione-uszkodzone"
RX_PL = re.compile(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$")
RX_UE = re.compile(r"^DzUrzUE_\d{4}_(.+)\.txt$")
RX_SLOWO = re.compile(r"[^\W\d_]{4,}")
BLOKOWE = re.compile(r"</(p|div|tr|li|h[1-6]|table|td)\s*>|<br\s*/?>", re.IGNORECASE)


def z_html(surowy: bytes) -> str:
    t = surowy.decode("utf-8", errors="replace")
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", BLOKOWE.sub("\n", t)))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", "\n".join(w.strip() for w in t.split("\n"))).strip() + "\n"


def nowy_tekst(sciezka: Path, bufor: Path) -> tuple[str | None, str]:
    if m := RX_PL.match(sciezka.name):
        pub = "DU" if m[1] == "DzU" else "MP"
        url = f"https://api.sejm.gov.pl/eli/acts/{pub}/{m[2]}/{m[3]}/text.pdf"
        pdf = braki.pobierz_url(url, 300)
        return (braki.pdf_na_tekst(pdf, bufor) if pdf[:4] == b"%PDF" else None), url
    if m := RX_UE.match(sciezka.name):
        celex = m[1].replace("_", "/")
        url = f"http://publications.europa.eu/resource/celex/{celex}"
        zad = urllib.request.Request(url, headers={"User-Agent": braki.UA, "Accept-Language": "pol",
                                                   "Accept": "application/xhtml+xml"})
        try:
            with urllib.request.urlopen(zad, timeout=300) as odp:
                return (z_html(odp.read()) if "html" in odp.headers.get("Content-Type", "") else None), url
        except urllib.request.HTTPError as blad:
            if blad.code != 300:
                raise
            czesci = re.findall(r'href="([^"]+/DOC_(\d+))"', blad.read().decode("utf-8", errors="replace"))
        # Wersja skonsolidowana w kilku częściach: tekst w części XHTML, reszta to obrazki (rysunki, wzory).
        for adres, _ in sorted(set(czesci), key=lambda x: int(x[1])):
            zad = urllib.request.Request(adres, headers={"User-Agent": braki.UA})
            with urllib.request.urlopen(zad, timeout=300) as odp:
                if "html" in odp.headers.get("Content-Type", ""):
                    return z_html(odp.read()), adres
        return None, url
    return None, ""


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("lista", type=Path)
    a.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    bufor = Path(tempfile.mkdtemp(prefix="dzu-ue-", dir=w.lista.parent))
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for wiersz in w.lista.read_text(encoding="utf-8").split():
        sciezka = AKTY / wiersz.removeprefix("./")
        stary = sciezka.read_text(encoding="utf-8", errors="replace")
        try:
            nowy, url = nowy_tekst(sciezka, bufor)
        except (urllib.request.HTTPError, *braki.BLEDY) as blad:
            print(f"błąd {type(blad).__name__}: {sciezka.name}")
            continue
        k_stary, k_nowy = stary.count("�"), (nowy or "").count("�")
        # Stary tekst, w którym krzaki to ponad 10 % znaków, jest bajtami obrazka zapisanymi jako tekst — jego „słowa”
        # nie są miarą; czysty nowy tekst (co najmniej 1000 znaków) wchodzi wtedy bez porównania liczby słów.
        smieci = k_stary > 0.1 * len(stary) and nowy is not None and len(nowy) >= 1000
        lepszy = (nowy is not None and k_nowy <= 5 < k_stary
                  and (smieci or len(RX_SLOWO.findall(nowy)) >= 0.5 * len(RX_SLOWO.findall(stary))))
        print(f"{'WYMIANA' if lepszy else 'bez zmian'}: {sciezka.name} krzaki {k_stary} → {k_nowy if nowy else '-'},"
              f" znaków {len(stary)} → {len(nowy) if nowy else '-'}")
        if lepszy and w.wykonaj:
            KWARANTANNA.mkdir(parents=True, exist_ok=True)
            os.rename(sciezka, KWARANTANNA / sciezka.name)
            sciezka.write_text(nowy, encoding="utf-8")
            with (ROBOCZE / "akty" / "POCHODZENIE-v2.tsv").open("a", encoding="utf-8") as poch:
                poch.write(f"{sciezka.name}\t{sciezka.relative_to(AKTY).parts[0]}\t{sciezka.relative_to(KORZEN)}\t{url}"
                           f"\t67_wymiana_uszkodzonych_dzu_ue\t{teraz}\tponowne-pobranie\twymiana uszkodzonego pliku\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

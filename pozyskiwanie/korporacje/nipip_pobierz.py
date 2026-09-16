#!/usr/bin/env python3
"""Uchwały Naczelnej Rady Pielęgniarek i Położnych — z punktu REST WordPressa.

NIPiP jako jedyny z szesnastu samorządów ogłasza akty **jako strony, nie pliki**,
i jako jedyny daje natywny tekst zamiast skanu. Zbiór bierzemy więc nie z
odnośników do plików, tylko z punktu `wp-json/wp/v2/posts`, który oddaje treść
wpisu wprost i podaje w nagłówkach, ile wpisów jest i ile stron.

Oznaczenie aktu czytamy z **tytułu wpisu**, nie z treści: treść wychodzi z edytora
z połamanymi odstępami („585/VII / 2022", „z dnia 31 sierpnia 20 22"), a tytuł
wydawca zapisuje poprawnie.

Dwie pułapki, które wyszły dziś w innych gałęziach, i co na nie robimy:

* **zapowiedź zamiast treści** — wpis, który zapowiada akt, zamiast go nieść,
  jest krótki; bramka objętości go zatrzymuje, a próg jest ten sam, co w składzie;
* **wydruk strony zamiast aktu** — plik zaczynałby się od nazwy serwisu, nie od
  oznaczenia aktu. Nazwa pliku powstaje z oznaczenia odczytanego z tytułu, więc
  wpis bez oznaczenia w ogóle nie wchodzi do składu — idzie na listę do przeglądu.

Wpis zbiorczy („Uchwały od 2185/VIIP/2022 do 2198/VIIP/2022”) nie jest jednym
aktem i do składu nie wchodzi: nie niesie pojedynczego oznaczenia.

Użycie:
    python3 pozyskiwanie/korporacje/nipip_pobierz.py
    python3 pozyskiwanie/korporacje/nipip_pobierz.py --spis
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from samorzady_pobierz import (BEZ_OGONKOW, POZA, R_BLOK, R_SKRYPT,  # noqa: E402
                               R_ZNACZNIK, SKLAD, UA, ocena)

PUNKT = "https://nipip.pl/wp-json/wp/v2/posts"
SAMORZAD = "nipip"
NA_STRONE = 100
ODSTEP = 0.3
# Próg dla samej treści wpisu — ten sam, który obowiązuje w składzie.
PROG_TRESCI = 200

# „Uchwała Nr 585/VII/2022” — numer, kadencja rzymska, rok. Litera „P” przy
# kadencji („2185/VIIP/2022”) znaczy Prezydium i rozstrzyga o organie.
R_OZNACZENIE = re.compile(
    r"\b(Uchwał[aey]|Stanowisko|Apel|Obwieszczenie|Zarządzenie|Deklaracja)\b"
    r"[^0-9]{0,20}?Nr\s*(\d+[a-zA-Z]?)\s*/\s*([IVXL]+)(P?)\s*/\s*(\d{4})", re.I)
# Wpis zbiorczy: „Uchwały od 2185/… do 2198/…" albo „Uchwały nr 2056/… – 2074/…".
# To nie jest jeden akt i pod jednym oznaczeniem do składu nie wchodzi.
R_ZBIORCZY = re.compile(
    r"\bUchwał[ay]\s+od\b"
    r"|^\s*Uchwał[ay]\b[^.]{0,40}?\d+\s*/\s*[IVXL]+P?\s*/\s*\d{4}"
    r"\s*[\u2010-\u2015-]\s*\d", re.I | re.M)

ORGANY = (("Krajowego Zjazdu", "kzpip"), ("Prezydium", "pnrpip"),
          ("Naczelnej Rady", "nrpip"))


def na_tekst(kod: str) -> str:
    t = R_SKRYPT.sub(" ", kod)
    t = R_BLOK.sub("\n", t)
    t = html.unescape(R_ZNACZNIK.sub(" ", t))
    t = "\n".join(re.sub(r"[ \t\xa0]+", " ", w).strip() for w in t.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def strona(numer: int) -> tuple[list[dict], int]:
    adres = f"{PUNKT}?per_page={NA_STRONE}&page={numer}&orderby=id&order=asc"
    zadanie = urllib.request.Request(adres, headers=UA | {"Accept": "application/json"})
    with urllib.request.urlopen(zadanie, timeout=120) as o:
        ile = int(o.headers.get("X-WP-Total") or 0)
        return json.loads(o.read()), ile


R_ZALACZNIK_WPISU = re.compile(r'href="([^"]+\.(?:docx|doc|pdf))"', re.I)


def z_zalacznika(kod: str) -> str:
    """Treść aktu z załącznika wpisu.

    Część wpisów NIPiP to sama zapowiedź: w treści stoi „Uchwała Nr 1412" i nic
    więcej, a akt leży w załączonym pliku. Taki wpis przechodzi próg objętości
    siłą samego tytułu — i to jest dokładnie ta pułapka, przez którą do innych
    gałęzi weszły zaślepki. Dlatego próg mierzymy na treści, a gdy treści nie ma,
    sięgamy po załącznik.
    """
    m = R_ZALACZNIK_WPISU.search(kod)
    if m is None:
        return ""
    adres = html.unescape(m.group(1))
    try:
        zadanie = urllib.request.Request(adres, headers=UA)
        with urllib.request.urlopen(zadanie, timeout=120) as o:
            surowe = o.read()
    except Exception:                                               # noqa: BLE001
        return ""
    with tempfile.TemporaryDirectory(prefix="nipip-") as tmp:
        plik = Path(tmp) / adres.rsplit("/", 1)[-1]
        plik.write_bytes(surowe)
        if plik.suffix.lower() == ".pdf":
            w = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8",
                                str(plik), "-"], capture_output=True, timeout=240)
        else:
            w = subprocess.run(["pandoc", "-t", "plain", str(plik)],
                               capture_output=True, timeout=240)
        return w.stdout.decode("utf-8", errors="replace").strip()


def oznaczenie(tytul: str) -> str | None:
    """Nazwa pliku z tytułu wpisu. None, gdy tytuł nie niesie oznaczenia."""
    if R_ZBIORCZY.search(tytul):
        return None
    m = R_OZNACZENIE.search(tytul)
    if m is None:
        return None
    rodzaj = m.group(1).lower().translate(BEZ_OGONKOW)
    rodzaj = "uchwala" if rodzaj.startswith("uchwal") else rodzaj
    numer, kadencja, prezydium, rok = m.group(2), m.group(3), m.group(4), m.group(5)
    if not 1989 <= int(rok) <= 2027:
        return None
    organ = "pnrpip" if prezydium else None
    if organ is None:
        # Organ stoi między oznaczeniem a datą. Szukanie go w całym tytule bierze
        # nazwę organu z przedmiotu uchwały: „w sprawie ustalenia terminu
        # Krajowego Zjazdu" robiło z uchwały Naczelnej Rady uchwałę Zjazdu.
        glowa = tytul[m.end():]
        koniec = re.search(r"\bz\s+dnia\b", glowa, re.I)
        glowa = glowa[:koniec.start()] if koniec else glowa[:120]
        for etykieta, kod in ORGANY:
            if etykieta.lower() in glowa.lower():
                organ = kod
                break
    if organ is None:
        return None
    return (f"SamorzadZaw-{SAMORZAD}-{organ}-{rodzaj}-{kadencja.lower()}"
            f"_{rok}_{numer.lower()}.txt")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--spis", action="store_true")
    w = a.parse_args()

    cel = SKLAD / SAMORZAD
    przeglad = POZA / SAMORZAD / "do-przegladu.tsv"
    przeglad.parent.mkdir(parents=True, exist_ok=True)

    wpisy, ile = strona(1)
    stron = -(-ile // NA_STRONE)
    print(f"wpisów u wydawcy: {ile}, stron: {stron}", flush=True)
    if w.spis:
        z_oznaczeniem = sum(1 for p in wpisy
                            if oznaczenie(na_tekst(p["title"]["rendered"])))
        print(f"na pierwszej stronie z oznaczeniem aktu: {z_oznaczeniem}/{len(wpisy)}")
        return 0

    cel.mkdir(parents=True, exist_ok=True)
    liczniki = {"tekst": 0, "z_zalacznika": 0, "bez_oznaczenia": 0,
                "ponizej_progu": 0, "byly": 0, "blad": 0}
    with przeglad.open("a", encoding="utf-8") as odrzuty:
        for numer in range(1, stron + 1):
            try:
                wpisy = wpisy if numer == 1 else strona(numer)[0]
            except Exception as e:                                  # noqa: BLE001
                liczniki["blad"] += 1
                odrzuty.write(f"strona {numer}\tbłąd pobrania\t{type(e).__name__}: {e}\n")
                continue
            for wpis in wpisy:
                tytul = na_tekst(wpis["title"]["rendered"])
                nazwa = oznaczenie(tytul)
                if nazwa is None:
                    liczniki["bez_oznaczenia"] += 1
                    odrzuty.write(f"{wpis['link']}\ttytuł bez oznaczenia aktu\t{tytul[:120]}\n")
                    continue
                # Próg mierzymy na samej treści, nie na tytule z treścią —
                # inaczej zapowiedź przechodzi siłą tytułu i do składu wchodzi
                # zaślepka zamiast aktu.
                kod = wpis["content"]["rendered"]
                wlasciwa = na_tekst(kod)
                if len(wlasciwa.strip()) < PROG_TRESCI:
                    wlasciwa = z_zalacznika(kod) or wlasciwa
                    liczniki["z_zalacznika"] += 1
                # Tytuł staje na czele tekstu: niesie oznaczenie w poprawnym
                # zapisie, a treść z edytora ma odstępy połamane.
                tresc = tytul + "\n\n" + wlasciwa
                dobry, powod, _ = ocena(wlasciwa)
                if not dobry:
                    liczniki["ponizej_progu"] += 1
                    odrzuty.write(f"{wpis['link']}\t{powod}\t{tresc[:120]}\n")
                    continue
                plik = cel / nazwa
                if plik.exists():
                    liczniki["byly"] += 1
                    continue
                plik.write_text(tresc, encoding="utf-8")
                liczniki["tekst"] += 1
            print(f"  strona {numer}/{stron} · {liczniki}", flush=True)
            time.sleep(ODSTEP)
    print(f"koniec · {liczniki}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

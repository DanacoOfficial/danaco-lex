#!/usr/bin/env python3
"""OCR skanów samorządów zawodowych — z bramką jakości przed wejściem do składu.

Wydawcy (NIL, NIA) wystawiają skany, a warstwa tekstowa, którą sami do nich
dokładają, gubi polskie znaki: „Powotuje sie Ogrodek Bioetyki", „szezegdlnosci".
Taki tekst jest gorszy niż jego brak — nie da się po nim szukać ani cytować.
Dlatego treść powstaje z własnego OCR (tesseract, model `pol`, 300 dpi), a przed
zapisem przechodzi sprawdzian.

Sprawdzian jakości — próg dobrany pomiarem na skanie uchwały NRA IX/1/2024:
nasz OCR ma udział znaków diakrytycznych 0,028, a zepsuty OCR wydawcy 0,000.
Polski tekst prawny bez diakrytyki nie istnieje, więc to ta miara rozstrzyga.
Tekst poniżej progu NIE wchodzi ani do składu, ani do bazy — idzie na listę do
przeglądu. Lepiej zostawić akt bez tekstu niż wpisać bełkot.

Skany PDF zostają na dysku. Nie są kasowane: to jedyny egzemplarz obrazu,
a lepszy model OCR da kiedyś lepszy wynik tylko wtedy, gdy obraz przetrwa.

Bieg jest wznawialny — pomija akty, których tekst już leży w składzie. Obciąża
procesor, więc ustępuje pierwszeństwa pobieraniu; stan wstrzymanego biegu opisuje
`pozyskiwanie/korporacje/STAN-WZNOWIENIA.md`.

Użycie:
    python3 pozyskiwanie/korporacje/ocr_skanow.py --samorzad nia
    python3 pozyskiwanie/korporacje/ocr_skanow.py --samorzad nil --rownolegle 20
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "pozyskiwanie" / "eli-sejm" / "narzedzia-tekstu"))
import kodowanie_cp1250 as kod                                      # noqa: E402
ZRODLA = KORZEN / "zrodla" / "90-poza-baza" / "samorzady"
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity" / "SamorzadZaw"

ROZDZIELCZOSC = 300
POLSKIE = "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ"
PROG_ZNAKOW = 200
PROG_LITER = 0.60          # udział liter wśród znaków niebiałych
PROG_DIAKRYTYKI = 0.010    # udział polskich znaków wśród liter

# Numeracja NIL: „039/19/VIII" w NRL, „35/24/P-IX" w Prezydium, samo „011"
# na Krajowym Zjeździe. Litera przy numerze („030a") to oznaczenie wydawcy —
# zostaje, bo odróżnia załącznik od uchwały głównej.
R_NUMER_NIL = re.compile(r"(\d+[a-z]?)\s*/\s*(\d{2})\s*/\s*(P-)?([IVXL]+)", re.I)
R_NUMER_GOLY = re.compile(r"^\s*(\d+[a-z]?)\s*$", re.I)
# Skan jednego aktu bywa rozbity na kilka plików: „cz. 1", „cz.2". To jeden akt,
# więc i jeden plik w składzie — części łączymy w kolejności wydawcy.
R_CZESC = re.compile(r"cz(?:\.|ęść|esc)\s*(\d+)", re.I)
# Rodzaj aktu otwiera tytuł u wydawcy. Uchwała, apel i stanowisko numerowane są
# u NIL niezależnie, więc bez rodzaju numer nie jest jednoznaczny.
RODZAJE = ("Uchwała", "Stanowisko", "Apel", "Obwieszczenie", "Zarządzenie",
           "Rezolucja", "Oświadczenie", "Deklaracja")
BEZ_OGONKOW = str.maketrans("ąćęłńóśźż", "acelnoszz")
# Organ wydawcy -> człon nazwy pliku.
ORGAN_NIL = {"nrl": "nrl", "prezydium-nrl": "pnrl",
             "krajowy-zjazd-lekarzy": "kzl",
             "obwieszczenia-zarzadzenia-prezesa-nrl": "prezes"}
# Postacie, z których tekst bierze się wprost — to nie skany, OCR byłby stratą.
TEKSTOWE = {".rtf", ".doc", ".docx", ".odt"}


def miary(tekst: str) -> dict:
    bez_bialych = re.sub(r"\s", "", tekst)
    litery = [z for z in bez_bialych if z.isalpha()]
    diakrytyka = [z for z in litery if z in POLSKIE]
    return {
        "znakow": len(tekst.strip()),
        "udzial_liter": len(litery) / max(len(bez_bialych), 1),
        "udzial_diakrytyki": len(diakrytyka) / max(len(litery), 1),
    }


def ocena(tekst: str) -> tuple[bool, str, dict]:
    m = miary(tekst)
    if m["znakow"] < PROG_ZNAKOW:
        return False, f"tekst krótszy niż {PROG_ZNAKOW} znaków", m
    if m["udzial_liter"] < PROG_LITER:
        return False, f"udział liter {m['udzial_liter']:.3f} poniżej {PROG_LITER}", m
    if m["udzial_diakrytyki"] < PROG_DIAKRYTYKI:
        return False, (f"udział znaków diakrytycznych {m['udzial_diakrytyki']:.4f} "
                       f"poniżej {PROG_DIAKRYTYKI} — OCR zgubił polskie znaki"), m
    return True, "", m


def nazwa_nia(r: dict) -> str | None:
    if not (r.get("organ") and r.get("kadencja") and r.get("rok")):
        return None
    return (f"SamorzadZaw-nia-{r['organ']}-{r['kadencja']}"
            f"_{r['rok']}_{r['numer_w_kadencji']}.txt")


def _numer_bez_zer(s: str) -> str:
    """„030a" -> „30a". Zera wiodące są zapisem wydawcy, nie częścią numeru."""
    cyfry = re.match(r"0*(\d+)([a-z]?)", s, re.I)
    return f"{cyfry.group(1)}{cyfry.group(2).lower()}" if cyfry else s


def _rodzaj(tytul: str) -> str | None:
    poczatek = str(tytul or "").strip().lower()
    for r in RODZAJE:
        if poczatek.startswith(r.lower()):
            return r.lower().translate(BEZ_OGONKOW)
    return None


def nazwa_nil(r: dict) -> str | None:
    """Rok bierzemy z daty aktu, nie z dwucyfrowego skrótu w numerze."""
    organ = ORGAN_NIL.get(r.get("organ", ""))
    data = str(r.get("data") or "")
    rodzaj = _rodzaj(r.get("tytul"))
    if not organ or not rodzaj or not data[:4].isdigit():
        return None
    rok = int(data[:4])
    surowy = str(r.get("numer", ""))
    m = R_NUMER_NIL.search(surowy)
    if m:
        return (f"SamorzadZaw-nil-{organ}-{rodzaj}-{m.group(4).lower()}"
                f"_{rok}_{_numer_bez_zer(m.group(1))}.txt")
    g = R_NUMER_GOLY.match(surowy)
    if g:                       # Krajowy Zjazd numeruje bez roku i kadencji
        return f"SamorzadZaw-nil-{organ}-{rodzaj}_{rok}_{_numer_bez_zer(g.group(1))}.txt"
    return None


NAZWY = {"nia": nazwa_nia, "nil": nazwa_nil}


def z_postaci_tekstowej(plik: Path) -> str:
    """RTF, DOC, DOCX — wydawca dał tekst, nie obraz. OCR byłby tu stratą jakości."""
    with tempfile.TemporaryDirectory(prefix="konw-") as tmp:
        subprocess.run(["soffice", "--headless", "--convert-to", "txt:Text (encoded):UTF8",
                        "--outdir", tmp, str(plik)], capture_output=True, timeout=600,
                       check=False)
        wynik = list(Path(tmp).glob("*.txt"))
        if not wynik:
            return ""
        return wynik[0].read_text(encoding="utf-8", errors="replace").replace("\x00", "").strip()


def ocr(pdf: Path) -> str:
    """Skan → tekst. Strony renderowane osobno, żeby nie trzymać całości w pamięci."""
    with tempfile.TemporaryDirectory(prefix="ocr-") as tmp:
        wzor = Path(tmp) / "str"
        subprocess.run(["pdftoppm", "-r", str(ROZDZIELCZOSC), "-gray", "-png",
                        str(pdf), str(wzor)], capture_output=True, timeout=900, check=False)
        czesci = []
        for obraz in sorted(Path(tmp).glob("str-*.png")):
            # --psm 3, nie 1: przy układzie dwuszpaltowym „1" skleja szpalty.
            # OMP_THREAD_LIMIT=1, bo tesseract domyślnie rozkłada jedną stronę na
            # wszystkie rdzenie — bez tego pula N procesów zajmuje wielokrotność N
            # rdzeni i dławi serwer (bieg 2026-09-16: load 103 przy 24 rdzeniach).
            w = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol", "--psm", "3"],
                               capture_output=True, timeout=900,
                               env={**os.environ, "OMP_THREAD_LIMIT": "1"})
            czesci.append(w.stdout.decode("utf-8", errors="replace"))
    return "\n".join(czesci).replace("\x00", "").strip()


def sciezka_skanu(plik: str, samorzad: str) -> Path:
    """Wykazy wydawców zapisują ścieżkę różnie: NIA względem korzenia projektu,
    NIL względem własnego katalogu. Bez tego NIL-owi nie znajdował się ani jeden
    skan, OCR dostawał pusty plik, a bramka odrzucała wszystko jako tekst krótszy
    niż 200 znaków — bieg wyglądałby na wykonany, nie robiąc niczego."""
    pod_korzeniem = KORZEN / plik
    if pod_korzeniem.exists():
        return pod_korzeniem
    return ZRODLA / samorzad / plik


def przerob(zadanie: tuple[list[str], str, str]) -> dict:
    """Uruchamiane w osobnym procesie: sam odczyt treści i pomiar, bez zapisu."""
    pliki, klucz, samorzad = zadanie
    czesci = []
    try:
        for plik in pliki:
            sciezka = sciezka_skanu(plik, samorzad)
            if not sciezka.exists():
                return {"klucz": klucz, "blad": f"skan nieodnaleziony: {plik}"}
            if sciezka.suffix.lower() in TEKSTOWE:
                czesci.append(z_postaci_tekstowej(sciezka))
            elif sciezka.suffix.lower() == ".pdf":
                czesci.append(ocr(sciezka))
            else:
                return {"klucz": klucz, "blad": f"postać nieobsługiwana: {sciezka.suffix}"}
        tekst = "\n".join(c for c in czesci if c).strip()
    except Exception as e:
        return {"klucz": klucz, "blad": f"{type(e).__name__}: {e}"[:200]}
    # OCR bywa oddaje tekst z wada strony kodowej 1250. Naprawia to kodowanie_cp1250:
    # mapa wyliczona z obu stron kodowych, z oslona jednostek miary - "m3" zapisane
    # znakiem potegi jest poprawne i nie moze zamienic sie w "ml".
    naprawione = False
    if kod.dotkniety(tekst):
        po = kod.napraw(tekst)
        if kod.naprawa_bezpieczna(tekst, po):
            tekst, naprawione = po, True
    dobry, powod, m = ocena(tekst)
    return {"klucz": klucz, "tekst": tekst if dobry else "", "dobry": dobry,
            "powod": powod, "miary": m, "kodowanie": naprawione}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samorzad", required=True, choices=sorted(NAZWY))
    ap.add_argument("--rownolegle", type=int, default=20)
    ap.add_argument("--limit", type=int, default=0, help="próbka, 0 = wszystko")
    ap.add_argument("--wymus", action="store_true",
                    help="przerób też akty, które już mają tekst — do powtórki po "
                         "zmianie wariantu OCR; poprzednie brzmienie idzie do cofnięcia")
    a = ap.parse_args()

    wykaz_plik = ZRODLA / a.samorzad / "wykaz.jsonl"
    if not wykaz_plik.exists():
        print(f"brak wykazu: {wykaz_plik}", file=sys.stderr)
        return 1
    nazwij = NAZWY[a.samorzad]
    cel = SKLAD / a.samorzad
    cel.mkdir(parents=True, exist_ok=True)
    do_przegladu = ZRODLA / a.samorzad / "do-przegladu.tsv"

    grupy: dict[str, list[dict]] = {}
    pominiete = 0
    # split("\n"), nie splitlines(): to drugie dzieli takze na separatorach
    # Unicode (U+2028 i pokrewne), a wykaz wydawcy je w tytulach zawiera -
    # rekord rozpadal sie wtedy na dwa i bieg padal na niedomknietym JSON-ie.
    for linia in wykaz_plik.read_text(encoding="utf-8").split("\n"):
        if not linia.strip():
            continue
        r = json.loads(linia)
        nazwa = nazwij(r)
        if nazwa is None:
            pominiete += 1
            continue
        grupy.setdefault(nazwa, []).append(r)

    zadania, rekordy, kolizje = [], {}, []
    cofniecie = ZRODLA / a.samorzad / "cofniecie-poprzedniego-ocr"
    if a.wymus:
        cofniecie.mkdir(parents=True, exist_ok=True)
    for nazwa, wpisy in grupy.items():
        if (cel / nazwa).exists():
            if not a.wymus:
                continue
            shutil.copy2(cel / nazwa, cofniecie / nazwa)
        if len(wpisy) > 1:
            czesci = [(R_CZESC.search(str(w.get("tytul", ""))), w) for w in wpisy]
            if all(m for m, _ in czesci):
                # Jeden akt rozbity na części — łączymy w kolejności wydawcy.
                wpisy = [w for _, w in sorted(czesci, key=lambda x: int(x[0].group(1)))]
            else:
                kolizje.append((nazwa, [w["plik"] for w in wpisy]))
                continue
        rekordy[nazwa] = wpisy[0]
        zadania.append(([w["plik"] for w in wpisy], nazwa, a.samorzad))
    if a.limit:
        zadania = zadania[:a.limit]

    print(f"{a.samorzad}: {len(zadania)} plików do przerobienia, {pominiete} bez oznaczenia, "
          f"{len(kolizje)} kolizji nazw, {a.rownolegle} procesów", flush=True)
    liczniki = {"tekst": 0, "do_przegladu": 0, "blad": 0, "kodowanie": 0}
    start = time.time()
    with do_przegladu.open("a", encoding="utf-8") as przeglad, \
         ProcessPoolExecutor(max_workers=a.rownolegle) as pula:
        for nazwa, pliki in kolizje:
            przeglad.write(f"{nazwa}\t{';'.join(pliki)}\tkolizja nazwy\t"
                           f"{len(pliki)} wpisy wydawcy o tym samym oznaczeniu\n")
        biegi = {pula.submit(przerob, z): z[1] for z in zadania}
        for i, gotowe in enumerate(as_completed(biegi), 1):
            w = gotowe.result()
            nazwa = w["klucz"]
            if w.get("blad"):
                liczniki["blad"] += 1
                przeglad.write(f"{nazwa}\t{rekordy[nazwa]['plik']}\tbłąd\t{w['blad']}\n")
            elif not w["dobry"]:
                liczniki["do_przegladu"] += 1
                m = w["miary"]
                przeglad.write(f"{nazwa}\t{rekordy[nazwa]['plik']}\t{w['powod']}\t"
                               f"znakow={m['znakow']} liter={m['udzial_liter']:.3f} "
                               f"diakrytyki={m['udzial_diakrytyki']:.4f}\n")
            else:
                (cel / nazwa).write_text(w["tekst"], encoding="utf-8")
                liczniki["tekst"] += 1
                if w.get("kodowanie"):
                    liczniki["kodowanie"] += 1
            przeglad.flush()
            if i % 25 == 0:
                tempo = i / max(time.time() - start, 1)
                print(f"  {i}/{len(zadania)} · {liczniki} · {tempo:.1f}/s", flush=True)

    print(f"koniec · {liczniki} · skład {cel} · do przeglądu {do_przegladu}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

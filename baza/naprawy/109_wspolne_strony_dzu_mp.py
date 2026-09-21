#!/usr/bin/env python3
"""Pozycje Dz.U. i M.P. ze wspólnej strony: wycięcie własnego aktu z tekstu, który dzieli kilka pozycji.

Dla starszych roczników wydawca oddaje pod każdą pozycją PDF całej strony (albo kilku stron), na których ta pozycja
stoi — sąsiednie pozycje dostają więc ten sam plik. W składzie 19.09.2026: 8 031 grup identycznych plików (20 052
plików; DzU_1918_14 = DzU_1918_15 = strona 38 z pozycjami 14 i 15). Zasada Operatora: jeden akt — jeden plik.
Reguła (jak w naprawie 64 dla zeszytów dzienników wojewódzkich — granice wyłącznie ze znaczników druku):
  • nagłówek pozycji N to wiersz „N.” (także „N”, „N,”), po którym w najbliższych trzech niepustych wierszach stoi
    rodzaj aktu (USTAWA, DEKRET, ROZPORZĄDZENIE, …) albo słowo z tytułu z rejestru ELI; nagłówek musi być jedyny;
  • pozycja kończy się przed nagłówkiem następnej pozycji (N+1 … N+5), a ostatnia — na końcu tekstu;
  • tekst przed pierwszym nagłówkiem (koniec aktu z poprzedniej strony) odpada;
  • tożsamość: co najmniej 40 % słów tytułu z rejestru ELI w pierwszych 1 500 znakach wycinka;
  • każdy wycinek niesie treść: co najmniej 200 znaków i znamię treści (podstawa prawna, §, art., „ogłasza się”…)
    albo co najmniej 400 znaków — tekst PDF bez układu stawia czasem tytuły pozycji na końcu strony, a ich treść na
    początku (M.P. 2002 poz. 136–137), i cięcie dałoby same tytuły;
  • strona w dwóch szpaltach (ponad 20 % wierszy z przerwą co najmniej 6 spacji w środku) — bez cięcia, bo
    pdftotext -layout składa szpalty w jeden wiersz i cięcie wierszami pomieszałoby akty; z `--rozszpaltuj` strony
    wracają najpierw do kolejności czytania (rynna między szpaltami — funkcja `rozszpaltuj` naprawy 113) i dopiero
    wtedy, gdy tekst nie ma już dwóch szpalt, idą do cięcia (dalej te same reguły, z tożsamością wedle tytułu ELI).
Grupa jest cięta tylko wtedy, gdy wszystkie jej pozycje przejdą; inaczej zostaje bez zmian (wykaz powodów).
Stary plik do `zrodla/kwarantanna/2026-09-19-wspolne-strony/`, wykaz `ewidencja/akty/WSPOLNE-STRONY-20260919.tsv`,
wpis do `ewidencja/akty/POCHODZENIE-v2.tsv`. Bazę wyrównuje potem naprawa 85.

    python-lex baza/naprawy/109_wspolne_strony_dzu_mp.py MD5_LISTA [--wykonaj] [--probka N] [--rozszpaltuj]

MD5_LISTA: wynik `md5sum` plików `zrodla/akty/{DzU,MP}` (grupy liczone z niej).
"""
from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
REJESTR_ELI = ROBOCZE / "poza-baza" / "kanaly" / "akty-prawne" / "eli-rejestr-2026" / "rejestr-20260915.json"
KWARANTANNA = KORZEN / "zrodla" / "kwarantanna" / "2026-09-19-wspolne-strony"
WYKAZ = ROBOCZE / "akty" / "WSPOLNE-STRONY-20260919.tsv"
POCHODZENIE = ROBOCZE / "akty" / "POCHODZENIE-v2.tsv"
RODZAJE = re.compile(r"^\s*(USTAWA|DEKRET|ROZPORZĄDZENIE|ROZPORZADZENIE|OBWIESZCZENIE|UCHWAŁA|ZARZĄDZENIE|OŚWIADCZENIE|"
                     r"UMOWA|KONWENCJA|POSTANOWIENIE|ORZECZENIE|WYROK|ROZKAZ|OKÓLNIK|KOMUNIKAT|PROTOKÓŁ|TRAKTAT|"
                     r"POROZUMIENIE|UKŁAD|DEKLARACJA|STATUT|REGULAMIN|INSTRUKCJA|ZAWIADOMIENIE|OGŁOSZENIE|"
                     r"Ustawa|Dekret|Rozporządzenie|Obwieszczenie|Uchwała|Zarządzenie|Oświadczenie|Umowa|Konwencja)",
                     re.IGNORECASE)
RX_SLOWO = re.compile(r"[^\W\d_]{4,}")
RX_NAZWA = re.compile(r"^(DzU|MP)_(\d{4})_(\d+)\.txt$")


RODZAJE_ASCII = ["USTAWA", "DEKRET", "ROZPORZADZENIE", "OBWIESZCZENIE", "UCHWALA", "ZARZADZENIE", "OSWIADCZENIE",
                 "UMOWA", "KONWENCJA", "POSTANOWIENIE", "ORZECZENIE", "WYROK", "PROTOKOL", "TRAKTAT", "POROZUMIENIE",
                 "UKLAD", "DEKLARACJA", "STATUT", "REGULAMIN", "INSTRUKCJA", "ZAWIADOMIENIE", "OGLOSZENIE", "KOMUNIKAT",
                 "OKOLNIK", "ROZKAZ", "ZMIANY", "SPROSTOWANIE", "ZATWIERDZENIE", "PRZEPISY", "RATYFIKACJA"]
BEZ_OGONKOW = str.maketrans("ĄĆĘŁŃÓŚŹŻąćęłńóśźż", "ACELNOSZZacelnoszz")


def rodzaj_aktu(wiersz: str) -> bool:
    """Pierwsze słowo wiersza to rodzaj aktu — z tolerancją na błędy OCR („OSWIAD2ZENIE”, „ROZPORZ ĄDZENIE”)."""
    if RODZAJE.match(wiersz):
        return True
    slowo = re.sub(r"[^A-Z0-9]", "", wiersz.strip().split(" ")[0].translate(BEZ_OGONKOW).upper()) if wiersz.strip() else ""
    zwarte = re.sub(r"[^A-Z0-9]", "", wiersz.translate(BEZ_OGONKOW).upper())[:16]
    return any(difflib.SequenceMatcher(None, s, r).ratio() >= 0.8 for r in RODZAJE_ASCII for s in (slowo, zwarte[:len(r)])
               if len(s) >= 4)


def naglowek(wiersze: list[str], n: int) -> int | None:
    wzor = re.compile(rf"^\s*{n}\s*[.,]?\s*$")
    kandydaci = []
    for i, w in enumerate(wiersze):
        if not wzor.match(w):
            continue
        dalej = [x for x in wiersze[i + 1:i + 8] if x.strip()][:3]
        if any(rodzaj_aktu(x) for x in dalej):
            kandydaci.append(i)
    return kandydaci[0] if len(kandydaci) == 1 else None


def pokrycie(tytul: str, tekst: str) -> float:
    wzor = set(RX_SLOWO.findall(tytul.lower()))
    return len(wzor & set(RX_SLOWO.findall(tekst[:1500].lower()))) / len(wzor) if wzor else 0.0


RX_SZPALTY = re.compile(r"\S {6,}\S")
MIN_WYCINKA = 200
RX_TRESC = re.compile(r"Na podstawie|Na zasadzie|Na mocy|W wykonaniu|§|Art\.|ogłasza się|zarządza się|uchwala|"
                      r"postanawia|stwierdza|co następuje|prostuje się", re.IGNORECASE)


def ma_tresc(wycinek: str) -> bool:
    """Wycinek niesie treść aktu, nie sam nagłówek i tytuł: co najmniej 200 znaków i znamię treści (podstawa prawna,
    paragraf, artykuł, formuła „ogłasza się”…) albo co najmniej 400 znaków."""
    return len(wycinek.strip()) >= MIN_WYCINKA and (len(wycinek) >= 400 or bool(RX_TRESC.search(wycinek)))


ROZSZPALTUJ = False
_N113 = []


def modul_113():
    if not _N113:
        spec = importlib.util.spec_from_file_location("n113", Path(__file__).with_name("113_wspolne_pliki_dzurzwoj.py"))
        _N113.append(importlib.util.module_from_spec(spec))
        spec.loader.exec_module(_N113[0])
    return _N113[0]


def dwuszpaltowy(wiersze: list[str]) -> bool:
    pelne = [w for w in wiersze if len(w.strip()) > 20]
    return bool(pelne) and sum(bool(RX_SZPALTY.search(w.strip())) for w in pelne) > 0.2 * len(pelne)


def tnij(tekst: str, pozycje: list[int], tytuly: dict[int, str]) -> tuple[dict[int, str] | None, str]:
    wiersze = tekst.split("\n")
    # Strona w dwóch szpaltach (pdftotext -layout składa je w jeden wiersz): cięcie wierszami pomieszałoby akty.
    if dwuszpaltowy(wiersze):
        if not ROZSZPALTUJ:
            return None, "układ dwuszpaltowy"
        wiersze = modul_113().rozszpaltuj(tekst)[0].split("\n")
        if dwuszpaltowy(wiersze):
            return None, "układ dwuszpaltowy (także po rozszpaltowaniu)"
    naglowki = {}
    for p in pozycje:
        i = naglowek(wiersze, p)
        if i is None:
            return None, f"nagłówek {p} niejednoznaczny albo brak"
        naglowki[p] = i
    if sorted(naglowki.values()) != [naglowki[p] for p in sorted(pozycje)]:
        return None, "nagłówki nie w kolejności pozycji"
    wyniki = {}
    for p in sorted(pozycje):
        start = naglowki[p]
        dalsze = [i for q in range(p + 1, p + 6) if (i := naglowek(wiersze, q)) is not None and i > start]
        koniec = min(dalsze) if dalsze else len(wiersze)
        wycinek = "\n".join(wiersze[start:koniec]).strip() + "\n"
        if pokrycie(tytuly.get(p, ""), wycinek) < 0.4:
            return None, f"pozycja {p}: tytuł z rejestru nie pasuje ({pokrycie(tytuly.get(p, ''), wycinek):.2f})"
        wyniki[p] = wycinek
    # Tekst z PDF bez układu stawia czasem nagłówki i tytuły wszystkich pozycji strony na końcu, a treść na początku
    # (M.P. 2002 poz. 136–137): cięcie dałoby same tytuły, a treść by przepadła.
    if any(not ma_tresc(x) for x in wyniki.values()):
        return None, "wycinek bez treści (sam nagłówek i tytuł)"
    return wyniki, "ok"


def popraw(wykaz: Path, wykonaj: bool) -> int:
    """Grupy pocięte biegiem z `--rozszpaltuj` liczone od nowa z oryginału w kwarantannie — po zaostrzeniu rozpoznania
    szpalt w naprawie 113 (tabela brana była za dwie szpalty). Nowy wynik inny niż plik — zapis; grupy nie da się już
    pociąć — wraca plik wspólny. Nazwy zmienionych plików na wyjściu (dla naprawy 85)."""
    global ROZSZPALTUJ
    ROZSZPALTUJ = True
    rejestr = json.loads(REJESTR_ELI.read_text(encoding="utf-8"))
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    liczby, zmienione = Counter(), []
    with POCHODZENIE.open("a", encoding="utf-8") as poch:
        for wiersz in wykaz.read_text(encoding="utf-8").splitlines()[1:]:
            nazwy_txt, powod = wiersz.split("\t")
            if powod != "ok":
                continue
            nazwy = [RX_NAZWA.match(n) for n in nazwy_txt.split()]
            pub = "DU" if nazwy[0][1] == "DzU" else "MP"
            pozycje = [int(m[3]) for m in nazwy]
            tytuly = {p: (rejestr.get(f"{pub}/{nazwy[0][2]}/{p}") or {}).get("title", "") for p in pozycje}
            oryginal = (KWARANTANNA / nazwy[0][0]).read_text(encoding="utf-8")
            wyniki, powod = tnij(oryginal, pozycje, tytuly)
            for m in nazwy:
                plik = KORZEN / "zrodla" / "akty" / m[1] / m[2] / m[0]
                nowy = wyniki[int(m[3])] if wyniki else oryginal
                if plik.read_text(encoding="utf-8") == nowy:
                    liczby["bez zmian"] += 1
                    continue
                liczby["nowy wycinek" if wyniki else "przywrócony plik wspólny"] += 1
                zmienione.append(m[0])
                if wykonaj:
                    plik.write_text(nowy, encoding="utf-8")
                    poch.write(f"{m[0]}\t{m[1]}\t{plik.relative_to(KORZEN)}\t{(KWARANTANNA / nazwy[0][0]).relative_to(KORZEN)}"
                               f"\t109_wspolne_strony_dzu_mp --popraw\t{teraz}\t"
                               + ("ciecie-wedle-naglowkow\tpozycja wycięta ponownie (tabela nie jest układem dwuszpaltowym)"
                                  if wyniki else f"przywrocenie\tplik wspólny wraca: {powod}") + "\n")
    print(dict(liczby))
    for n in zmienione:
        print(n)
    return 0


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("md5", type=Path, help="lista MD5 (albo przy --popraw: wykaz biegu z --rozszpaltuj)")
    a.add_argument("--popraw", action="store_true", help="grupy biegu z --rozszpaltuj od nowa z kwarantanny")
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--probka", type=int)
    a.add_argument("--rozszpaltuj", action="store_true", help="strony dwuszpaltowe najpierw w kolejności czytania")
    a.add_argument("--wykaz", type=Path, default=WYKAZ, help="wykaz grup i powodów (drugi bieg — inna nazwa)")
    w = a.parse_args()
    if w.popraw:
        return popraw(w.md5, w.wykonaj)
    global ROZSZPALTUJ
    ROZSZPALTUJ = w.rozszpaltuj
    rejestr = json.loads(REJESTR_ELI.read_text(encoding="utf-8"))
    grupy = defaultdict(list)
    for wiersz in w.md5.read_text(encoding="utf-8").splitlines():
        if "  " in wiersz:
            h, p = wiersz.split("  ", 1)
            grupy[h].append(Path(p))
    grupy = [sorted(v) for v in grupy.values() if len(v) > 1]
    if w.probka:
        grupy = grupy[:w.probka]
    liczby, wykaz = Counter(), []
    teraz = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for pliki in grupy:
        nazwy = [RX_NAZWA.match(p.name) for p in pliki]
        if not all(nazwy) or len({(m[1], m[2]) for m in nazwy}) != 1:
            liczby["grupa-mieszana"] += 1
            wykaz.append(f"{' '.join(p.name for p in pliki)}\tgrupa z różnych roczników albo publikatorów")
            continue
        pub = "DU" if nazwy[0][1] == "DzU" else "MP"
        pozycje = [int(m[3]) for m in nazwy]
        tytuly = {p: (rejestr.get(f"{pub}/{nazwy[0][2]}/{p}") or {}).get("title", "") for p in pozycje}
        tekst = (KORZEN / pliki[0]).read_text(encoding="utf-8")
        wyniki, powod = tnij(tekst, pozycje, tytuly)
        liczby["pocieta" if wyniki else "bez-zmian"] += 1
        wykaz.append(f"{' '.join(p.name for p in pliki)}\t{powod}")
        if not wyniki or not w.wykonaj:
            continue
        KWARANTANNA.mkdir(parents=True, exist_ok=True)
        with POCHODZENIE.open("a", encoding="utf-8") as poch:
            for plik, m in zip(pliki, nazwy):
                p = int(m[3])
                cel = KORZEN / plik
                if not (KWARANTANNA / cel.name).exists():
                    os.rename(cel, KWARANTANNA / cel.name)
                cel.write_text(wyniki[p], encoding="utf-8")
                poch.write(f"{cel.name}\t{m[1]}\t{plik}\t{pliki[0]} (wspólna strona)\t109_wspolne_strony_dzu_mp\t{teraz}"
                           f"\tciecie-wedle-naglowkow\tpozycja {p} wycięta ze wspólnej strony\n")
    print(dict(liczby))
    if w.wykonaj:
        w.wykaz.write_text("pliki\twynik\n" + "".join(f"{x}\n" for x in wykaz), encoding="utf-8")
    for x in wykaz[:15]:
        print(x)
    print(Counter(x.split("\t")[1].split(":")[0].split(" (")[0] for x in wykaz).most_common(12))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

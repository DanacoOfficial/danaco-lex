#!/usr/bin/env python3
"""Strażnik źródeł — wykrywa materiał źródłowy prawa leżący poza biblioteką.

Powstał, bo pliki nie są na bieżąco przenoszone do katalogu źródeł: materiał źródłowy zostaje
w katalogach roboczych i w wynikach pracy agentów, a potem ktoś kasuje „katalog roboczy, który
wygląda na śmieci" i razem z nim znika jedyny egzemplarz źródła. Baza była już z tego powodu
budowana wielokrotnie i za każdym razem zostawało z niej mniej — dowodem jest 10 812 tekstów
prawa miejscowego województwa zachodniopomorskiego, dla których nie ma już żadnego PDF-a:
przepadło źródło, został wytwór. Strażnik ma tę drogę zamknąć: uruchamiany przed kasowaniem
czegokolwiek i w biegu kontrolnym, wypisuje każdy plik wyglądający na materiał źródłowy prawa,
a leżący poza `zrodla_biblioteka/`, i kończy się kodem różnym od zera, gdy coś takiego znajdzie.

Użycie:
    python3 kontrola/straznik_zrodel.py                 # katalogi robocze projektu
    python3 kontrola/straznik_zrodel.py <katalog> ...   # wskazane katalogi (np. przed rm -rf)
    python3 kontrola/straznik_zrodel.py --tsv           # wykaz w TSV, do dalszej obróbki

Kody wyjścia: 0 — czysto; 1 — materiał źródłowy poza biblioteką; 2 — błąd wywołania.
"""

import os
import re
import sys

KORZEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZRODLA = os.path.join(KORZEN, "zrodla_biblioteka")

# Katalogi robocze sprawdzane, gdy nie wskazano innych.
ROBOCZE = [
    "katalogowanie", "weryfikacja", "kontrola", "baza", "dzienniki", "uslugi",
    "most", "produkcja", "dokumentacja", ".narzedzia", ".danaco",
]

# Katalogi, w które nie ma sensu wchodzić: kod obcy, pamięci podręczne, wytwory budowy.
POMIJANE = {
    ".git", "node_modules", "__pycache__", "site-packages", ".venv", "venv", ".cache",
    "dist", "build", ".next", ".mypy_cache", ".pytest_cache", ".ruff_cache", "target",
    "mamba", "ocr", "bin",
    # Rejestry cofnięcia biegów naprawczych: odpisy tego, co stało w składzie
    # przed zmianą. Nie są źródłem — źródłem jest plik w składzie.
    "robocze",
}

# Formaty, w których materiał źródłowy prawa przychodzi z zewnątrz.
DOKUMENTY = {".pdf", ".rtf", ".doc", ".docx", ".odt", ".epub", ".parquet",
             ".zip", ".7z", ".rar", ".tar.gz", ".tgz"}
TEKSTOWE = {".txt", ".html", ".htm", ".xml", ".json", ".jsonl", ".ndjson", ".tsv", ".csv"}
# Opis (`.md`) nie jest materiałem źródłowym, choćby cytował przepisy — dokumentacja
# repozytorium zawsze je cytuje. Strażnik pilnuje dokumentów, nie opisów.

# Ślady treści prawa: publikator, jednostka redakcyjna, organ orzekający.
TRESC_PRAWA = re.compile(
    r"Dz\.\s?U\.|Dz\.\s?Urz\.|M\.\s?P\.|sygn\.\s?akt|Sąd Najwyższy|Naczelny Sąd Administracyjny|"
    r"Trybuna[łl] Konstytucyjny|Wojewódzki Sąd Administracyjny|DZIENNIK URZĘDOWY|"
    r"uchwala się, co następuje|zarządza się, co następuje|ustawa z dnia|rozporządzenie \w+ z dnia|"
    r"wyrok z dnia|postanowienie z dnia|uchwała z dnia|§\s?\d+\.|Art\.\s?\d+\.",
)

# Wytwór roboczy: dziennik biegu, raport, metryka, plik postępu, wykaz kontrolny.
WYTWOR = re.compile(
    r"(^|/)(METRYKA|PROBKA|RAPORT|WYNIK|BILANS|POSTEP|USTALENIA|KONTROLA|PLAN|README|MANIFEST)[-._]|"
    r"\.(log|out|err|pid|lock|kursor|stan)$|"
    r"(^|/)(dziennik|dzienniki|logi|raporty|metryki|__pycache__)(/|$)",
    re.IGNORECASE,
)

PROG_TRAFIEN = 3          # ile śladów treści prawa musi paść, żeby uznać plik za źródło
MIN_ROZMIAR = 1024        # poniżej tego nie ma treści aktu ani orzeczenia
PROBKA = 64 * 1024        # ile bajtów czytamy na próbę

# Oznaczenie aktu w nazwie albo ścieżce: D20070399Lj.pdf, DU_2007_399.txt, .../DU/2007/399.U.txt
ID_ISAP = re.compile(r"(?<![0-9A-Za-z])([DM])(\d{4})(\d{4})")
ID_PODKR = re.compile(r"\b(DU|MP)[_-](\d{4})[_-](\d+)\b")
ID_SCIEZKA = re.compile(r"/(DU|MP)/(\d{4})/(\d+)")


def oznaczenie_aktu(sciezka, nazwa):
    """Zwraca (publikator, rok, pozycja) aktu albo None, gdy nazwa nic nie mówi."""
    m = ID_ISAP.search(nazwa)
    if m:
        return ("DU" if m.group(1) == "D" else "MP", m.group(2), str(int(m.group(3))))
    m = ID_PODKR.search(nazwa)
    if m:
        return (m.group(1), m.group(2), str(int(m.group(3))))
    m = ID_SCIEZKA.search(sciezka)
    if m:
        n = re.match(r"(\d+)", nazwa)
        return (m.group(1), m.group(2), str(int(n.group(1)) if n else int(m.group(3))))
    return None


def oznaczenia_w_zrodlach():
    """Zbiór oznaczeń aktów, dla których w bibliotece leży jakikolwiek plik."""
    znane = set()
    for katalog, podkatalogi, pliki in os.walk(ZRODLA):
        podkatalogi[:] = [d for d in podkatalogi if d not in POMIJANE]
        for nazwa in pliki:
            ozn = oznaczenie_aktu(os.path.join(katalog, nazwa), nazwa)
            if ozn:
                znane.add(ozn)
    return znane


def rozszerzenie(nazwa):
    n = nazwa.lower()
    if n.endswith(".tar.gz"):
        return ".tar.gz"
    return os.path.splitext(n)[1]


def w_zrodlach(sciezka):
    return os.path.abspath(sciezka).startswith(ZRODLA + os.sep)


def zbadaj(sciezka, rozmiar, ext):
    """Zwraca powód uznania pliku za materiał źródłowy albo None."""
    if ext in DOKUMENTY:
        return "format dokumentu zewnętrznego"
    if ext not in TEKSTOWE:
        return None
    try:
        with open(sciezka, "rb") as f:
            tekst = f.read(PROBKA).decode("utf-8", "replace")
    except OSError:
        return None
    trafienia = TRESC_PRAWA.findall(tekst)
    if len(trafienia) < PROG_TRAFIEN:
        return None
    return f"treść prawa w pliku ({len(trafienia)} śladów na {PROBKA // 1024} kB)"


def przeszukaj(korzenie, znane):
    znalezione = []
    for korzen in korzenie:
        for katalog, podkatalogi, pliki in os.walk(korzen):
            if w_zrodlach(katalog):
                podkatalogi[:] = []
                continue
            podkatalogi[:] = [d for d in podkatalogi if d not in POMIJANE]
            for nazwa in pliki:
                sciezka = os.path.join(katalog, nazwa)
                if os.path.islink(sciezka):
                    continue
                try:
                    rozmiar = os.path.getsize(sciezka)
                except OSError:
                    continue
                if rozmiar < MIN_ROZMIAR:
                    continue
                ext = rozszerzenie(nazwa)
                powod = zbadaj(sciezka, rozmiar, ext)
                if not powod:
                    continue
                ozn = oznaczenie_aktu(sciezka, nazwa)
                if ozn and ozn in znane:
                    continue          # ten sam akt leży już w bibliotece — wytwór, zostaje na miejscu
                wytwor = bool(WYTWOR.search(sciezka))
                znalezione.append((sciezka, rozmiar, powod, wytwor))
    znalezione.sort(key=lambda w: -w[1])
    return znalezione


def main(argv):
    tsv = "--tsv" in argv
    argv = [a for a in argv if not a.startswith("--")]
    if argv:
        korzenie = [os.path.abspath(a) for a in argv]
        for k in korzenie:
            if not os.path.exists(k):
                print(f"straznik_zrodel: nie ma katalogu {k}", file=sys.stderr)
                return 2
    else:
        korzenie = [os.path.join(KORZEN, d) for d in ROBOCZE
                    if os.path.isdir(os.path.join(KORZEN, d))]

    znalezione = przeszukaj(korzenie, oznaczenia_w_zrodlach())
    pewne = [z for z in znalezione if not z[3]]
    watpliwe = [z for z in znalezione if z[3]]

    if tsv:
        print("sciezka\trozmiar\tpowod\tocena")
        for sciezka, rozmiar, powod, wytwor in znalezione:
            print(f"{sciezka}\t{rozmiar}\t{powod}\t{'wytwor-roboczy?' if wytwor else 'zrodlo'}")
    else:
        if not znalezione:
            print("Strażnik źródeł: czysto — poza biblioteką nie ma materiału źródłowego prawa.")
        else:
            print(f"Strażnik źródeł: {len(znalezione)} plików poza biblioteką wygląda na materiał "
                  f"źródłowy prawa ({len(pewne)} do odzyskania, {len(watpliwe)} do rozstrzygnięcia).")
            print()
            if pewne:
                print("DO ODZYSKANIA — przenieś do biblioteki przed jakimkolwiek kasowaniem.")
                print("Wykaz katalogami; pełna lista plików: --tsv")
                print()
                grupy = {}
                for sciezka, rozmiar, _, _ in pewne:      # pewne są posortowane malejąco
                    g = grupy.setdefault(os.path.dirname(sciezka), [0, 0, os.path.basename(sciezka)])
                    g[0] += 1
                    g[1] += rozmiar
                for katalog, (ile, bajty, przyklad) in sorted(
                        grupy.items(), key=lambda p: -p[1][1]):
                    print(f"  {bajty:>15,} B  {ile:>5} plik(ów)  {katalog}")
                    print(f"  {'':>15}    największy: {przyklad}")
                print()
            if watpliwe:
                print("DO ROZSTRZYGNIĘCIA — nazwa wskazuje na wytwór roboczy, treść na źródło:")
                for sciezka, rozmiar, _, _ in watpliwe[:50]:
                    print(f"  {rozmiar:>12,} B  {sciezka}")
                if len(watpliwe) > 50:
                    print(f"  ... i {len(watpliwe) - 50} dalszych (użyj --tsv)")

    return 1 if znalezione else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

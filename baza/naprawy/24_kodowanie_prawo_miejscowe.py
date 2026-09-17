#!/usr/bin/env python3
"""Naprawa pomylki kodowania w prawie miejscowym - plik skladu i baza razem.

Dzienniki wojewodzkie sprzed 2012 roku maja tekst zapisany bajtami strony kodowej
1250, a odczytany wedle strony 1252: "Dziennik Urzêdowy", "Odp³atnoœæ", "TREŒÆ".
Pomylka idzie bajt w bajt, wiec jest odwracalna co do znaku - mape wylicza
z obu stron kodowych narzedzia-tekstu/kodowanie_cp1250.py, nic w niej uznaniowego.

Naprawia obie strony naraz, bo tresc prawa miejscowego stoi w dwoch miejscach:
w pliku skladu i w prawo_miejscowe_budowa.tekst_aktu. Rozjechanie sie tych dwoch
juz raz sie w tym projekcie zdarzylo i dlugo nie bylo widoczne.

Bieg jest pętla: material wciaz przyrasta, bo pobieranie schodzi rocznikami do 1999.
Przebieg powtarza sie, dopoki znajduje cokolwiek nowego, a z opcja --pilnuj wraca
co zadany czas po pliki dolozone w miedzyczasie.
"""
import argparse
import os
import shutil
import sys
import time

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity/DzUrzWoj"
sys.path.insert(0, f"{KORZEN}/pozyskiwanie/eli-sejm/narzedzia-tekstu")
import kodowanie_cp1250 as kod

BIEG = os.environ.get("BIEG", "kodowanie-prawo-miejscowe-20260916")
COFNIECIE = f"{KORZEN}/baza/robocze/{BIEG}"
RAPORT = f"{KORZEN}/kontrola/kodowanie-pm-odrzucone.tsv"
PACZKA = 500
# Próg długości tekstu, powyżej którego nie puszczamy wyrażenia regularnego.
# Najdłuższy akt prawa miejscowego ma 288 136 100 znaków; dopasowanie wzorca do
# takiej wartości żąda bufora ponad 1 GB, a PostgreSQL odmawia:
# „invalid memory alloc request size 1152593972" (17.09.2026, 03:33). Zapytanie
# padało razem ze swoimi procesami pomocniczymi, czyli kontrola kodowania nie
# dawała wyniku dla ŻADNEGO aktu, nie tylko dla tego jednego.
# Akty powyżej progu nie znikają w ciszy — idą do raportu z powodem.
PROG_TEKSTU = int(os.environ.get("DANACO_LIMIT_TEKSTU", "40000000"))


def pliki_z_wada():
    """Wykaz plikow skladu ze znamionami pomylki - szuka ripgrepem, bo plikow jest milion."""
    import subprocess
    w = subprocess.run(
        ["/danaco/programy/narzedzia/rg", "-l", "--no-messages",
         f"[{kod.ZNAMIONA_PEWNE}]", SKLAD],
        capture_output=True, text=True, check=False)
    return [p for p in w.stdout.splitlines() if p.endswith(".txt")]


def napraw_plik(sciezka, raport, L):
    try:
        with open(sciezka, encoding="utf-8", errors="replace") as f:
            tekst = f.read()
    except OSError:
        L["plik-nieczytelny"] += 1
        return False
    nowy = kod.napraw(tekst)
    if nowy == tekst:
        L["plik-bez-zmian"] += 1
        return False
    if not kod.naprawa_bezpieczna(tekst, nowy):
        L["plik-odrzucony"] += 1
        raport.write(f"{sciezka}\tniezmiennik-naruszony\t{BIEG}\n")
        return False
    shutil.copy2(sciezka, f"{COFNIECIE}/{os.path.basename(sciezka)}")
    with open(sciezka, "w", encoding="utf-8") as f:
        f.write(nowy)
    L["plik-naprawiony"] += 1
    return True


def napraw_baze(pol, raport, L):
    # Akty ponad progiem: wymieniamy je z powodu, zanim cokolwiek policzymy.
    with pol.cursor() as k:
        k.execute("SELECT akt_id FROM prawo_miejscowe_budowa.tekst_aktu "
                  "WHERE length(tekst) > %s", (PROG_TEKSTU,))
        ponad = [w[0] for w in k.fetchall()]
    for akt_id in ponad:
        raport.write(f"akt_id={akt_id}\ttekst-ponad-prog-kontroli-kodowania\t{BIEG}\n")
    L["baza-ponad-progiem"] = len(ponad)

    # Kursor po stronie serwera: wierszy z wadą bywa dużo, a każdy niesie cały
    # tekst aktu — fetchall wciągał je wszystkie do pamięci procesu naraz.
    L["baza-znaleziono"] = 0
    partia = []
    with pol.cursor(name="kodowanie_pm") as k:
        k.itersize = 200
        # Sam warunek długości nie wystarcza: planista i tak potrafi policzyć
        # wyrażenie regularne przed nim i pada na najdłuższym akcie. `OFFSET 0`
        # w podzapytaniu jest zaporą optymalizatora — dopiero wtedy wzorzec widzi
        # wyłącznie wiersze poniżej progu. Zmierzone 17.09: wersja płaska padała
        # po 29 s, wersja z zaporą przechodzi całą tabelę w 4 min 33 s.
        k.execute(f"""
            SELECT akt_id, tekst FROM (
              SELECT akt_id, tekst FROM prawo_miejscowe_budowa.tekst_aktu
               WHERE length(tekst) <= %s OFFSET 0) z
             WHERE z.tekst ~ '[{kod.ZNAMIONA_PEWNE}]'""", (PROG_TEKSTU,))
        wiersze = list(k)
    L["baza-znaleziono"] = len(wiersze)
    for akt_id, tekst in wiersze:
        nowy = kod.napraw(tekst)
        if nowy == tekst:
            continue
        if not kod.naprawa_bezpieczna(tekst, nowy):
            L["baza-odrzucony"] += 1
            raport.write(f"akt_id={akt_id}\tniezmiennik-naruszony\t{BIEG}\n")
            continue
        partia.append((nowy, akt_id))
        if len(partia) >= PACZKA:
            zapisz(pol, partia, L)
            partia = []
    if partia:
        zapisz(pol, partia, L)


def zapisz(pol, partia, L):
    """Dlugosc tekstu sie nie zmienia, wiec liczba_znakow zostaje zgodna sama z siebie."""
    for proba in range(6):
        try:
            with pol.cursor() as k:
                k.executemany(
                    "UPDATE prawo_miejscowe_budowa.tekst_aktu SET tekst = %s WHERE akt_id = %s",
                    partia)
            pol.commit()
            L["baza-naprawiony"] += len(partia)
            return
        except psycopg.errors.DeadlockDetected:
            pol.rollback()
            time.sleep(2 * (proba + 1))
    L["baza-zakleszczenie"] += len(partia)


def przebieg(numer):
    L = {"plik-naprawiony": 0, "plik-bez-zmian": 0, "plik-odrzucony": 0,
         "plik-nieczytelny": 0, "baza-naprawiony": 0, "baza-odrzucony": 0,
         "baza-zakleszczenie": 0, "baza-znaleziono": 0}
    os.makedirs(COFNIECIE, exist_ok=True)
    with open(RAPORT, "a", buffering=1) as raport:
        wykaz = pliki_z_wada()
        print(f"[{numer}] plikow ze znamionami: {len(wykaz)}", flush=True)
        for i, p in enumerate(wykaz, 1):
            napraw_plik(p, raport, L)
            if i % 5000 == 0:
                print(f"[{numer}] {i}/{len(wykaz)}", L, flush=True)
        with psycopg.connect(dbname="lex", user=os.environ.get("PGUSER", "lex_budowa")) as pol:
            napraw_baze(pol, raport, L)
    print(f"[{numer}] KONIEC", L, flush=True)
    return L["plik-naprawiony"] + L["baza-naprawiony"]


def main():
    r = argparse.ArgumentParser()
    r.add_argument("--pilnuj", type=int, default=0,
                   help="odstep w sekundach miedzy nawrotami; 0 - jeden przebieg do wyczerpania")
    r.add_argument("--nawrotow", type=int, default=0, help="ile nawrotow przy --pilnuj; 0 - bez konca")
    a = r.parse_args()

    numer = 0
    while True:
        numer += 1
        zrobione = przebieg(numer)
        if not a.pilnuj:
            if zrobione == 0:
                break
            continue
        if a.nawrotow and numer >= a.nawrotow:
            break
        print(f"czekam {a.pilnuj} s na material dolozony przez biegi pobierajace", flush=True)
        time.sleep(a.pilnuj)


if __name__ == "__main__":
    main()

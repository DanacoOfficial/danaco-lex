"""Część wspólna zbioru TSUE z bazy zastanej i świeżego kanału CELLAR.

Kanał CELLAR nazywa pliki numerem CELEX, na przykład `62015CJ0074.xhtml`. Numer składa
się z sektora (6 — orzecznictwo), roku wpływu sprawy, dwuliterowego deskryptora i numeru
sprawy. Pierwsza litera deskryptora wskazuje sąd (C — Trybunał Sprawiedliwości,
T — Sąd, F — dawny Sąd do spraw Służby Publicznej), druga rodzaj dokumentu
(J — wyrok, O — postanowienie, C — opinia rzecznika generalnego, P — stanowisko,
V — opinia Trybunału). Z numeru CELEX odtwarzamy sygnaturę sprawy w postaci używanej
w bazie zastanej („C-74/15"), bo to jedyny wspólny klucz obu zbiorów.

Opinie rzecznika generalnego (CC, CP) liczymy osobno: nie są orzeczeniem i nie powinny
powiększać ani braku, ani pokrycia w zbiorze orzeczeń.

Katalog kanału jest w trakcie pobierania, więc czytamy go tylko do odczytu i zapisujemy
w metryce moment zdjęcia stanu wraz z liczbą plików — inaczej liczba pokrycia byłaby
nieporównywalna z kolejnym przebiegiem.
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import normalizuj_sygnature  # noqa: E402

KATALOG_CELLAR = "/danaco/projekty/danaco-lex/zrodla/orzeczenia/tsue-cellar"
KATALOG_TSUE = "/danaco/projekty/danaco-lex/zrodla/wyciag/orzeczenia/TSUE"

RE_CELEX = re.compile(r"^6(\d{4})([CTF])([A-Z])(\d{4})$")

RODZAJ_DOKUMENTU = {
    "J": "wyrok", "O": "postanowienie", "A": "wyrok", "B": "postanowienie",
    "V": "opinia-trybunalu", "X": "inne",
    "C": "opinia-rzecznika", "P": "stanowisko-rzecznika",
}
# Dokumenty, które są rozstrzygnięciem sądu. Reszta to głos rzecznika generalnego.
ORZECZENIA = {"J", "O", "A", "B", "V"}


def sygnatura_z_celex(celex):
    """Zwraca (sygnatura znormalizowana, litera dokumentu) albo (None, None).

    Rok w numerze CELEX jest czterocyfrowy, a w sygnaturze dwucyfrowy. Sprawa z roku
    2015 ma sygnaturę „C-74/15", sprawa z 1995 — „C-74/95". Skracamy do dwóch cyfr,
    bo tak zapisuje ją baza zastana; kolizja stuleci jest niemożliwa, bo numer sprawy
    i tak wchodzi do klucza razem z rokiem.
    """
    m = RE_CELEX.match(celex)
    if not m:
        return None, None
    rok, sad, dokument, numer = m.group(1), m.group(2), m.group(3), m.group(4)
    return normalizuj_sygnature(f"{sad}-{int(numer)}/{rok[2:]}"), dokument


def klucze_bazy_zastanej():
    """Sygnatury TSUE z bazy zastanej. Jedna pozycja bywa opisana dwiema sprawami
    połączonymi („C-401/12 i C-403/12") — rozbijamy je, bo kanał niesie każdą sprawę
    osobno i bez rozbicia druga liczyłaby się jako brakująca."""
    klucze = {}
    for nazwa in sorted(os.listdir(KATALOG_TSUE)):
        if not nazwa.endswith(".jsonl.zst"):
            continue
        proces = subprocess.Popen(["zstd", "-dcq", os.path.join(KATALOG_TSUE, nazwa)],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  bufsize=1 << 20)
        reszta = b""
        while True:
            porcja = proces.stdout.read(8 << 20)
            if not porcja:
                break
            bufor = reszta + porcja
            wiersze = bufor.split(b"\n")
            reszta = wiersze.pop()
            for surowy in wiersze:
                if not surowy.strip():
                    continue
                try:
                    rek = json.loads(surowy)
                except Exception:
                    continue
                syg = rek.get("sygnatura") or ""
                for czesc in re.findall(r"[CTF]\s*[-‑–]\s*\d{1,4}\s*/\s*\d{2,4}", syg):
                    klucze.setdefault(normalizuj_sygnature(czesc), rek.get("danaco_id"))
        proces.wait()
    return klucze


def main():
    wyjscie = sys.argv[1] if len(sys.argv) > 1 else "/tmp/tsue-czesc-wspolna.json"
    znacznik = datetime.now(timezone.utc).isoformat(timespec="seconds")

    pliki = [n[:-6] for n in os.listdir(KATALOG_CELLAR) if n.endswith(".xhtml")]
    sciezka_listy = os.path.join(KATALOG_CELLAR, "_celex.txt")
    zapowiedziane = []
    if os.path.exists(sciezka_listy):
        with open(sciezka_listy, "rb") as f:
            zapowiedziane = [w.decode("utf-8", "replace").strip()
                             for w in f.read().split(b"\n") if w.strip()]

    zastane = klucze_bazy_zastanej()

    stan = {
        "znacznik_odczytu": znacznik,
        "plikow_pobranych": len(pliki),
        "celex_zapowiedzianych": len(zapowiedziane),
        "sygnatur_w_bazie_zastanej": len(zastane),
    }

    for etykieta, lista in (("pobrane", pliki), ("zapowiedziane", zapowiedziane)):
        orzeczen, opinii, nierozpoznanych = set(), set(), 0
        for celex in lista:
            syg, dokument = sygnatura_z_celex(celex)
            if not syg:
                nierozpoznanych += 1
                continue
            (orzeczen if dokument in ORZECZENIA else opinii).add(syg)
        wspolne = orzeczen & set(zastane)
        stan[etykieta] = {
            "spraw_orzeczniczych": len(orzeczen),
            "spraw_z_opinia_rzecznika": len(opinii),
            "celex_nierozpoznanych": nierozpoznanych,
            "czesc_wspolna_z_baza": len(wspolne),
            "w_kanale_brak_w_bazie": len(orzeczen - set(zastane)),
            "w_bazie_brak_w_kanale": len(set(zastane) - orzeczen),
        }
        if etykieta == "zapowiedziane":
            brakujace = sorted(orzeczen - set(zastane))
            stan["probka_brakujacych_w_bazie"] = brakujace[:50]
            nadmiarowe = sorted(set(zastane) - orzeczen)
            stan["probka_spoza_kanalu"] = nadmiarowe[:50]

    with open(wyjscie, "w", encoding="utf-8") as f:
        json.dump(stan, f, ensure_ascii=False, indent=1)
    print(json.dumps(stan, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

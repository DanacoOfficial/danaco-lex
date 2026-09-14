"""Etap 5 — kontrola gotowego wykazu.

Trzy pytania, na które etapy wcześniejsze nie odpowiadają wprost:

1. Ile spornych sygnatur to różnica rzeczywista, a ile tylko zapis. „INs 1379/11"
   kontra „I Ns 1379/11" to ta sama sprawa zapisana bez spacji — liczenie tego jako
   wady zawyżałoby zarzut. Rzeczywista wada to inny kod repertorium, czyli sygnatura
   innego postępowania, najczęściej pierwszej instancji.
2. Czy poza interpretacjami podatkowymi w materiale leży coś, co orzeczeniem nie jest.
   Sprawdzamy to po polu `rodzaj` i po organie wydającym, nie po samej sygnaturze.
3. Czy reguła duplikatu po trójce nie łapie zbyt szeroko — pobieramy próbki grup,
   żeby Operator mógł zobaczyć, co zostało oznaczone i dlaczego.
"""

import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import odczytaj_kod_repertorium  # noqa: E402

SCIEZKA_WYKAZU = sys.argv[1]
SCIEZKA_WYNIKU = sys.argv[2]

_BEZ_OZDOB = re.compile(r"[^A-Z0-9]+")

# Rodzaje pism, które nie są orzeczeniem sądu rozstrzygającym sprawę. Zarządzenie
# przewodniczącego i pismo urzędowe trafiły do tej samej tabeli co wyroki, a nie są
# orzeczeniem — muszą być widoczne jako osobna kategoria, nie utopione w rachunku.
WZORCE_NIE_ORZECZENIA = (
    ("interpretacja", "interpretacja podatkowa organu, nie orzeczenie sądu"),
    ("pismo", "pismo urzędowe"),
    ("opinia", "opinia, nie rozstrzygnięcie"),
    ("odpowiedź", "odpowiedź organu"),
    ("komunikat", "komunikat"),
    ("informacja", "informacja"),
    ("stanowisko", "stanowisko"),
    ("broszura", "materiał informacyjny"),
    ("wyjaśnienie", "wyjaśnienie"),
)


def _goly(s):
    return _BEZ_OZDOB.sub("", (s or "").upper())


def main():
    rodzaje = Counter()
    rodzaje_podejrzane = defaultdict(Counter)
    syg_roznice = Counter()
    przyklady_syg = defaultdict(list)
    grupy_dup = defaultdict(list)
    liczby = Counter()
    organy_nieorzecznicze = Counter()

    with open(SCIEZKA_WYKAZU, "rb") as f:
        for wiersz in f:
            if not wiersz.strip():
                continue
            r = json.loads(wiersz)
            liczby["wierszy"] += 1
            rodzaj = (r.get("rodzaj") or "brak").strip().lower()
            rodzaje[rodzaj[:60]] += 1
            for wzorzec, powod in WZORCE_NIE_ORZECZENIA:
                if wzorzec in rodzaj:
                    rodzaje_podejrzane[powod][rodzaj[:60]] += 1
                    organy_nieorzecznicze[r.get("organ")] += 1
                    liczby["podejrzanych_nie_orzeczen"] += 1
                    break

            if "sygnatura-rozna-od-naglowka" in (r.get("wady") or []):
                a = r.get("sygnatura_norm")
                b = r.get("sygnatura_z_naglowka")
                if _goly(a) == _goly(b):
                    syg_roznice["tylko-zapis"] += 1
                    rodzaj_r = "tylko-zapis"
                else:
                    kod_a = odczytaj_kod_repertorium(a)
                    kod_b = odczytaj_kod_repertorium(
                        __import__("wspolne").normalizuj_sygnature(b))
                    if kod_a and kod_b and kod_a != kod_b:
                        syg_roznice["inny-kod-repertorium"] += 1
                        rodzaj_r = "inny-kod-repertorium"
                    else:
                        syg_roznice["inny-numer-tego-samego-kodu"] += 1
                        rodzaj_r = "inny-numer-tego-samego-kodu"
                if len(przyklady_syg[rodzaj_r]) < 8:
                    przyklady_syg[rodzaj_r].append({
                        "danaco_id": r.get("danaco_id"), "organ": r.get("organ"),
                        "metryka": a, "tresc": b, "data": r.get("data_wyroku")})

            if r.get("duplikat_do"):
                klucz = r.get("rodzaj_duplikatu")
                if len(grupy_dup[klucz]) < 8:
                    grupy_dup[klucz].append({
                        "danaco_id": r.get("danaco_id"),
                        "duplikat_do": r.get("duplikat_do"),
                        "sygnatura": r.get("sygnatura"), "data": r.get("data_wyroku"),
                        "sad": r.get("sad"), "rodzaj": r.get("rodzaj"),
                        "znakow": r.get("znakow_tresci"), "plik": r.get("plik")})

    wynik = {
        "opis": "Kontrola wykazu: natura spornych sygnatur, pozycje nieorzecznicze poza "
                "interpretacjami, próbki oznaczonych duplikatów.",
        "wierszy_w_wykazie": liczby["wierszy"],
        "sygnatury_sporne_wedlug_natury": dict(syg_roznice.most_common()),
        "sygnatury_przyklady": dict(przyklady_syg),
        "pozycji_nieorzeczniczych_poza_interpretacjami": liczby["podejrzanych_nie_orzeczen"],
        "nieorzecznicze_wedlug_powodu": {k: dict(v.most_common(15))
                                         for k, v in rodzaje_podejrzane.items()},
        "nieorzecznicze_wedlug_organu": dict(organy_nieorzecznicze.most_common()),
        "rodzaje_w_wykazie": dict(rodzaje.most_common(40)),
        "duplikaty_probki": dict(grupy_dup),
    }
    with open(SCIEZKA_WYNIKU, "w", encoding="utf-8") as f:
        json.dump(wynik, f, ensure_ascii=False, indent=1)
    print("gotowe:", SCIEZKA_WYNIKU, flush=True)


if __name__ == "__main__":
    main()

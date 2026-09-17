"""Pelne teksty Biblioteki Nauki z tych stron wykazu, ktore juz leza na dysku.

Bieg towarzyszacy: nie czeka na domkniecie wykazu, tylko bierze zapisane strony wynikow
i sciaga z nich pelne teksty. Gotowe pliki sa pomijane, wiec biegnie obok biegu glownego
bez powtarzania jego pracy.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from bibliotekanauki import STRONY, pobierz_pozycje
from wspolne import KORZEN, zapisz_json


def main() -> None:
    pozycje: list[dict] = []
    widziane: set[str] = set()
    for plik in sorted(STRONY.glob("strona-*.json")):
        try:
            dane = json.loads(plik.read_text("utf-8"))
        except json.JSONDecodeError:
            continue
        for dokument in dane.get("documents") or []:
            klucz = str(dokument.get("publicationId"))
            if klucz in widziane:
                continue
            widziane.add(klucz)
            pozycje.append(dokument)
    pozycje.reverse()  # bieg glowny idzie od poczatku wykazu, ten od konca
    print(f"pozycji z zapisanych stron: {len(pozycje)}", flush=True)

    licznik: dict[str, int] = {}
    for numer, pozycja in enumerate(pozycje, 1):
        try:
            wynik = pobierz_pozycje(pozycja)
        except Exception as blad:  # noqa: BLE001 - pojedyncza pozycja nie konczy biegu
            wynik = f"blad:{type(blad).__name__}"
        klucz = wynik.split(":")[0]
        licznik[klucz] = licznik.get(klucz, 0) + 1
        if numer % 50 == 0:
            print(f"{numer}/{len(pozycje)} {licznik}", flush=True)
    print(f"koniec: {licznik}", flush=True)
    zapisz_json(KORZEN / "stan" / "bibliotekanauki-teksty-podsumowanie.json", licznik)


if __name__ == "__main__":
    main()

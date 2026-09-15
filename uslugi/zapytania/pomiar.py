#!/usr/bin/env python3
"""Pomiar warstwy zapytań wg rozdz. 13 — trafność torów, RRF i budżet czasu.

Progu nie deklarujemy z góry: zapisujemy pomiar, tak jak robi to
`zrodla/wyciag/wektory/KONTROLA.md` dla warstwy wektorowej. Plan wskazuje
budżety (10 ms adresowane, 90–120 ms opisowe, złożenie rząd 20 ms na jednostkę)
i pomiar mówi, czy są dotrzymane w tym składzie, który stoi.

Wynik do `uslugi/zapytania/KONTROLA-ZAPYTAN.md`.

    /danaco/programy/srodowiska/wiedza/bin/python -m uslugi.zapytania.pomiar
"""
from __future__ import annotations

import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi import wspolne
from uslugi.zapytania import rozbior as rz
from uslugi.zapytania.usluga import Silnik

WYNIK = Path(__file__).resolve().parent / "KONTROLA-ZAPYTAN.md"

# Te same zapytania, na których mierzona była warstwa wektorowa (KONTROLA.md) —
# porównanie ma sens tylko wtedy, gdy materiał pomiarowy jest ten sam.
ADRESOWANE = [
    ("art. 415 kc", "Art. 415", "Kodeks cywilny"),
    ("art. 233 kpc", "Art. 233", "Kodeks postępowania cywilnego"),
    ("art. 7 kpk", "Art. 7", "Kodeks postępowania karnego"),
    ("art. 178a kk", "Art. 178a", "Kodeks karny"),
]
OPISOWE = [
    ("odpowiedzialność za szkodę wyrządzoną z winy własnej", "Kodeks cywilny"),
    ("swobodna ocena dowodów przez sąd", None),
    ("jazda samochodem po pijanemu", "Kodeks karny"),
    ("rozwiązanie umowy o pracę bez wypowiedzenia", "Kodeks pracy"),
    ("zachowek dla pominiętego w testamencie", "Kodeks cywilny"),
    ("przedawnienie roszczeń majątkowych", "Kodeks cywilny"),
]
ROZBIOR = [
    ("art. 415 kc", "przepis"),
    ("[DanacoLex nr 0000922791]", "numer"),
    ("III CZP 34/20", "sygnatura"),
    ("ELI DU/1964/93", "eli"),
    ("DU/1964/93 art. 415", "przepis"),
    ("ustawa o ochronie danych osobowych", "akt"),
    ("przedawnienie roszczeń majątkowych", "opisowe"),
]


def pierwsza_etykieta(odpowiedz: dict) -> str:
    wyniki = odpowiedz.get("wyniki") or []
    return (wyniki[0].get("etykieta") or "") if wyniki else ""


class PrzezUsluge:
    """Pomiar przez działającą usługę — to jest czas, który widzi agent.

    Osobny silnik w procesie pomiaru wczytałby **drugi** model zanurzeń obok
    tego, który trzyma usługa; dwa modele BGE-M3 na jednym procesorze biją się
    o wątki i pomiar wychodzi kilkakrotnie gorszy, niż jest naprawdę. Dlatego
    pomiar idzie przez punkt usługi, a własny silnik powstaje tylko wtedy, gdy
    usługa nie stoi.
    """

    def __init__(self, adres: str) -> None:
        self.adres = adres

    def zapytanie(self, tekst: str, limit: int = 10, zloz_rag: bool = True,
                  **_reszta) -> dict:
        import requests

        odpowiedz = requests.post(
            f"{self.adres}/zapytanie",
            json={"tekst": tekst, "limit": limit, "zlozenie": zloz_rag},
            timeout=300,
        )
        odpowiedz.raise_for_status()
        return odpowiedz.json()


def zrodlo_pomiaru(adres: str) -> tuple[object, str, Silnik]:
    """Zwraca to, czym mierzymy, i skąd wzięty jest stan torów."""
    import requests

    try:
        if requests.get(f"{adres}/stan", timeout=3).status_code == 200:
            return PrzezUsluge(adres), f"przez usługę {adres}", Silnik()
    except requests.RequestException:
        pass
    silnik = Silnik()
    silnik.rozgrzej()
    return silnik, "w procesie pomiaru (usługa nie stoi)", silnik


def main() -> int:
    adres = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8713"
    mierzony, skad, silnik = zrodlo_pomiaru(adres)
    tryb = wspolne.tryb()
    linie = [
        "# Kontrola warstwy zapytań (rozdz. 13)",
        "",
        f"Pomiar z {time.strftime('%d.%m.%Y %H:%M')}. Skład danych: **{tryb}**. "
        f"Mierzone {skad}. Progu nie deklarujemy — zapisujemy wynik.",
        "",
        "## Rozbiór zapytania (13.1)",
        "",
        "| Zapytanie | Rozpoznano | Oczekiwano | Zgodne |",
        "|---|---|---|---|",
    ]
    trafny_rozbior = 0
    for zapytanie, oczekiwany in ROZBIOR:
        wynik = rz.rozbierz(zapytanie)
        zgodne = wynik.rodzaj == oczekiwany
        trafny_rozbior += zgodne
        linie.append(f"| `{zapytanie}` | {wynik.rodzaj} | {oczekiwany} | "
                     f"{'tak' if zgodne else 'NIE'} |")
    linie += ["", f"**Rozbiór: {trafny_rozbior}/{len(ROZBIOR)}**", ""]

    linie += ["## Trafienie adresowane — tor dosłowny zwiera obwód", "",
              "| Zapytanie | Pozycja 1 | Tor | Czas | Trafione |", "|---|---|---|---|---|"]
    trafne_a = 0
    czasy_a: list[float] = []
    for zapytanie, artykul, akt in ADRESOWANE:
        odpowiedz = mierzony.zapytanie(zapytanie, limit=5, zloz_rag=False)
        etykieta = pierwsza_etykieta(odpowiedz)
        trafione = etykieta.lower().startswith(artykul.lower()) and akt in etykieta
        trafne_a += trafione
        czasy_a.append(odpowiedz["czas_ms"]["razem"])
        linie.append(f"| `{zapytanie}` | {etykieta[:70] or '—'} | {odpowiedz['tor']} | "
                     f"{odpowiedz['czas_ms']['razem']:.1f} ms | "
                     f"{'tak' if trafione else 'NIE'} |")

    linie += ["", "## Trafienie opisowe — RRF po torze pełnotekstowym i wektorowym", "",
              "| Zapytanie | Pozycja 1 | Tory | Czas | Akt zgodny |",
              "|---|---|---|---|---|"]
    trafne_o = 0
    czasy_o: list[float] = []
    for zapytanie, akt in OPISOWE:
        odpowiedz = mierzony.zapytanie(zapytanie, limit=5, zloz_rag=False)
        etykieta = pierwsza_etykieta(odpowiedz)
        zgodne = bool(etykieta) and (akt is None or akt in etykieta)
        trafne_o += zgodne
        czasy_o.append(odpowiedz["czas_ms"]["razem"])
        tory = (odpowiedz["wyniki"][0].get("tory") if odpowiedz["wyniki"] else []) or []
        linie.append(f"| `{zapytanie}` | {etykieta[:70] or '—'} | {'+'.join(tory)} | "
                     f"{odpowiedz['czas_ms']['razem']:.1f} ms | "
                     f"{'tak' if zgodne else 'nie'} |")

    linie += ["", f"**Adresowane: {trafne_a}/{len(ADRESOWANE)} · "
              f"Opisowe: {trafne_o}/{len(OPISOWE)}**", ""]

    # Złożenie RAG mierzone osobno — plan liczy je poza budżetem wyszukiwania.
    linie += ["## Złożenie RAG (13.2)", "",
              "| Zapytanie | Orzeczeń razem | Linii | Komentarzy | Czas złożenia |",
              "|---|---:|---:|---:|---:|"]
    czasy_z: list[float] = []
    for zapytanie, _a, _b in ADRESOWANE:
        start = time.perf_counter()
        odpowiedz = mierzony.zapytanie(zapytanie, limit=1, zloz_rag=True)
        czas = (time.perf_counter() - start) * 1000
        czasy_z.append(odpowiedz["czas_ms"].get("zlozenie", czas))
        pierwszy = (odpowiedz.get("wyniki") or [{}])[0]
        linie.append(
            f"| `{zapytanie}` | {pierwszy.get('orzeczen_razem', '—')} | "
            f"{len(pierwszy.get('linie') or [])} | "
            f"{len(pierwszy.get('komentarze') or [])} | "
            f"{odpowiedz['czas_ms'].get('zlozenie', 0):.1f} ms |"
        )

    def mediana(wartosci: list[float]) -> float:
        return round(statistics.median(wartosci), 1) if wartosci else 0.0

    linie += ["", "## Budżet czasu (13.1, 13.3)", "",
              "| Rodzaj | Budżet planu | Mediana pomiaru | Dotrzymany |",
              "|---|---|---|---|",
              f"| adresowane, bez złożenia | 10 ms | {mediana(czasy_a)} ms | "
              f"{'tak' if mediana(czasy_a) <= 10 else 'NIE'} |",
              f"| opisowe, bez złożenia | 90–120 ms | {mediana(czasy_o)} ms | "
              f"{'tak' if mediana(czasy_o) <= 120 else 'NIE'} |",
              f"| złożenie RAG na jednostkę | rząd 20 ms | {mediana(czasy_z)} ms | "
              f"{'tak' if mediana(czasy_z) <= 20 else 'NIE'} |",
              "",
              "## Stan torów", "",
              f"- tor dosłowny: {'gotowy' if silnik.doslowny.gotowy else 'brak indeksu'}",
              f"- tor pełnotekstowy: {silnik.pelnotekstowy.pelnia}",
              f"- tor wektorowy: {'gotowy' if silnik.wektorowy.gotowy else 'Qdrant nie odpowiada'}",
              f"- skład danych: {tryb}",
              ""]

    WYNIK.write_text("\n".join(linie) + "\n", encoding="utf-8")
    print("\n".join(linie))
    return 0


if __name__ == "__main__":
    sys.exit(main())

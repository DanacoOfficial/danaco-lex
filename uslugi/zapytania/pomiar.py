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

import os
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from uslugi import wspolne
from uslugi.zapytania import rozbior as rz
from uslugi.zapytania import skroty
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
# Skróty, którymi prawnik powołuje przepis w piśmie. Mierzymy nie samo
# „czy coś wróciło", tylko **czy wrócił ten akt, o który pytał** — zapytanie
# adresowane, które spadło na tor opisowy, oddaje cudzy przepis o tym samym
# numerze i wprowadza w błąd. `None` w kolumnie ELI znaczy: aktu nie ma
# w korpusie DU/MP i usługa ma to powiedzieć wprost, a nie zgadywać.
SKROTY_PRAWNICZE = [
    ("art. 415 kc", "DU/1964/93"),
    ("art. 233 kpc", "DU/1964/296"),
    ("art. 148 kk", "DU/1997/553"),
    ("art. 7 kpk", "DU/1997/555"),
    ("art. 7 kpa", "DU/1960/168"),
    ("art. 145 ppsa", "DU/2002/1270"),
    ("art. 201 ksh", "DU/2000/1037"),
    ("art. 23 kro", "DU/1964/59"),
    ("art. 52 kp", "DU/1974/141"),
    ("art. 21 OrdPod", "DU/1997/926"),
    ("art. 69 PrBank", "DU/1997/939"),
    ("art. 4 kkw", "DU/1997/557"),
    ("art. 51 kw", "DU/1971/114"),
    ("art. 54 kks", "DU/1999/930"),
    ("art. 11 PrUpad", "DU/2003/535"),
    ("art. 1 PrSpółdz", "DU/1982/210"),
    ("art. 1 UoDO", "DU/2018/1000"),
    ("art. 6 RODO", None),
]
# Jednostki z osią czasu — punkt `…/brzmienia` ma oddać wszystkie brzmienia
# w porządku czasowym, bez nachodzących zakresów i z jednym brzmieniem bieżącym.
BRZMIENIA = [
    ("DU/1964/93", "art-415"),      # art. 415 k.c.
    ("DU/1997/741", "art-37"),      # ustawa o gospodarce nieruchomościami — 16 brzmień
    ("DU/2002/1270", "art-145"),    # art. 145 p.p.s.a.
    ("DU/2004/593", "art-145"),     # akt bez skrótu w `akty.akt`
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


def obciazenie() -> str:
    """Średnie obciążenie z ostatniej minuty, pięciu i piętnastu."""
    try:
        return " · ".join(f"{x:.2f}" for x in os.getloadavg())
    except OSError:
        return "nieznane"


def pobierz_brzmienia(adres: str, silnik: Silnik, eli: str, jednostka: str) -> list[dict]:
    """Brzmienia jednostki punktem usługi, a gdy usługa nie stoi — wprost ze składu."""
    import requests

    try:
        odpowiedz = requests.get(f"{adres}/akty/{eli}/{jednostka}/brzmienia", timeout=120)
        if odpowiedz.status_code == 200:
            return odpowiedz.json().get("brzmienia") or []
        return []
    except requests.RequestException:
        pass
    from uslugi.zapytania.usluga import _klucz_z_adresu

    klucz = _klucz_z_adresu(eli, jednostka)
    return silnik.sklad.brzmienia(klucz) if klucz else []


def oś_czasu_spójna(brzmienia: list[dict]) -> tuple[bool, bool]:
    """Czy brzmienia idą po czasie rosnąco i czy zakresy dat są rozłączne.

    Zakres `obowiazuje` jest domknięty od dołu i otwarty od góry, więc koniec
    poprzedniego brzmienia równy początkowi następnego to styk, nie nachodzenie.
    """
    rosnie = rozlaczne = True
    poprzedni: tuple[str | None, str | None] | None = None
    for b in brzmienia:
        od, do = b.get("obowiazuje_od"), b.get("obowiazuje_do")
        if poprzedni is not None:
            poprz_od, poprz_do = poprzedni
            if od is not None and poprz_od is not None and od < poprz_od:
                rosnie = False
            if poprz_do is None or (od is not None and od < poprz_do):
                rozlaczne = False
        poprzedni = (od, do)
    return rosnie, rozlaczne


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
        # Model zanurzeń liczy na procesorze, więc cudzy bieg (OCR, wektory)
        # podnosi czas zapytań opisowych kilkakrotnie. Bez tej liczby nie
        # wiadomo, czy pomiar mówi o warstwie, czy o obciążeniu maszyny.
        f"Obciążenie maszyny w chwili pomiaru: **{obciazenie()}** "
        f"(rdzeni: {os.cpu_count()}).",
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

    linie += ["", "## Rozwiązywanie skrótów aktów (13.1)", ""]
    stan_skrotow = skroty.SLOWNIK.stan()
    linie += [
        f"Słownik skrótów: **{stan_skrotow['kluczy']}** kluczy porównawczych "
        f"({stan_skrotow['zrodla'].get('akty.akt', 0)} skrótów z `akty.akt`, "
        f"{stan_skrotow['zrodla'].get('skrot-eli', 0)} z wykazu skróconego, "
        f"{stan_skrotow['zrodla'].get('nazwa-potoczna', 0)} nazw potocznych, "
        f"{stan_skrotow['aliasow']} aliasów), "
        f"**{stan_skrotow['poprawek_v3']}** skróty przekierowane warstwą poprawki v3.",
        "",
        "| Zapytanie | Pozycja 1 | Tor | ELI | Oczekiwany ELI | Zgodne |",
        "|---|---|---|---|---|---|",
    ]
    trafne_s = 0
    for zapytanie, oczekiwany in SKROTY_PRAWNICZE:
        odpowiedz = mierzony.zapytanie(zapytanie, limit=1, zloz_rag=False)
        pierwszy = (odpowiedz.get("wyniki") or [{}])[0]
        etykieta = pierwsza_etykieta(odpowiedz)
        if oczekiwany is None:
            # Akt spoza korpusu: poprawnie jest **nie** udawać trafienia
            # adresowanego i powiedzieć o tym w uwagach rozbioru.
            zgodne = (odpowiedz["tor"] != "dosłowny"
                      and any("poza korpusem" in u
                              for u in odpowiedz["rozbior"].get("uwagi") or []))
            oczekiwany_opis = "poza korpusem"
        else:
            zgodne = (pierwszy.get("tor") == "dosłowny"
                      and pierwszy.get("eli") == oczekiwany)
            oczekiwany_opis = oczekiwany
        trafne_s += zgodne
        linie.append(f"| `{zapytanie}` | {etykieta[:52] or '—'} | {odpowiedz['tor']} | "
                     f"{pierwszy.get('eli') or '—'} | {oczekiwany_opis} | "
                     f"{'tak' if zgodne else 'NIE'} |")
    linie += ["", f"**Skróty: {trafne_s}/{len(SKROTY_PRAWNICZE)}**", ""]

    linie += ["## Trafienie opisowe — RRF po torze pełnotekstowym i wektorowym", "",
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

    linie += ["", "## Oś czasu brzmień — `GET /akty/{eli}/{jednostka}/brzmienia`", "",
              "| Adres | Brzmień | Porządek czasowy | Zakresy rozłączne | Bieżących |",
              "|---|---:|---|---|---:|"]
    brzmien_ok = 0
    for eli, jednostka in BRZMIENIA:
        lista = pobierz_brzmienia(adres, silnik, eli, jednostka)
        rosnie, rozlaczne = oś_czasu_spójna(lista)
        biezacych = sum(1 for b in lista if b.get("postac") == "bieżące")
        dobre = bool(lista) and rosnie and rozlaczne and biezacych == 1
        brzmien_ok += dobre
        linie.append(f"| `/akty/{eli}/{jednostka}/brzmienia` | {len(lista)} | "
                     f"{'rosnący' if rosnie else 'NIE'} | "
                     f"{'tak' if rozlaczne else 'NIE'} | {biezacych} |")
    linie += ["", f"**Oś czasu: {brzmien_ok}/{len(BRZMIENIA)}**", ""]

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

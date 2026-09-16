"""Krok 2. Duplikaty: bajtowe, rejestrowe i część wspólna korpusów.

Trzy różne rzeczy nazywane jednym słowem, więc liczymy je osobno:

1. Duplikat bajtowy — ten sam plik pod dwiema ścieżkami. Rozdzielamy przypadek
   „ten sam akt, dwa korpusy" (spodziewany, bo pobierano niezależnie) od
   „dwa różne akty, ta sama treść" (podejrzany: albo błąd pobierania, albo
   jeden akt ogłoszony dwa razy).
2. Ten sam akt pod wieloma pozycjami rejestru — łańcuch tekstów jednolitych.
   Obwieszczenie z tekstem jednolitym jest osobną pozycją Dziennika Ustaw,
   ale nie osobnym aktem, więc w wykazie musi zniknąć w pozycji macierzystej.
3. Część wspólna nalegalu i ELI — ile aktów mają oba zbiory, ile tylko jeden.

Wynik: wynik/duplikaty.json, wynik/duplikaty-grupy.jsonl, wynik/lancuchy.json
"""

import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reguly import KATALOG_WYNIKU, PLIK_REJESTRU  # noqa: E402

# Klucze odsyłaczy rejestru wiążące obwieszczenie z aktem macierzystym.
KLUCZ_TJ_DLA_AKTU = "Tekst jednolity dla aktu"
KLUCZ_INFO_O_TJ = "Inf. o tekście jednolitym"


def wczytaj_indeksy():
    wpisy = []
    for nazwa in ("indeks-plikow.jsonl", "indeks-starych.jsonl"):
        sciezka = os.path.join(KATALOG_WYNIKU, nazwa)
        if not os.path.exists(sciezka):
            print(f"UWAGA: brak {sciezka}")
            continue
        with open(sciezka, encoding="utf-8") as plik:
            for wiersz in plik:
                wpisy.append(json.loads(wiersz))
    return wpisy


def duplikaty_bajtowe(wpisy):
    wedlug_sumy = collections.defaultdict(list)
    for wpis in wpisy:
        suma = wpis.get("sha256")
        if suma:
            wedlug_sumy[suma].append(wpis)

    grupy = []
    licznik = collections.Counter()
    for suma, lista in wedlug_sumy.items():
        if len(lista) < 2:
            continue
        elis = set()
        for wpis in lista:
            elis.update(wpis.get("eli") or [])
        korpusy = sorted({w["korpus"] for w in lista})
        if len(elis) <= 1:
            rodzaj = (
                "ten-sam-akt-w-wielu-korpusach"
                if len(korpusy) > 1
                else "ten-sam-akt-dwa-pliki-w-korpusie"
            )
        else:
            rodzaj = "rozne-akty-ta-sama-tresc"
        licznik[rodzaj] += 1
        licznik["plikow-w-grupach"] += len(lista)
        grupy.append(
            {
                "sha256": suma,
                "rodzaj": rodzaj,
                "plikow": len(lista),
                "korpusy": korpusy,
                "eli": sorted(elis),
                "rozmiar": lista[0].get("rozmiar"),
                "sciezki": [w["sciezka"] for w in lista],
            }
        )
    return grupy, licznik


def zbuduj_lancuchy(rejestr):
    """Mapa akt macierzysty -> pozycje łańcucha tekstów jednolitych.

    Kierunek wiodący to `Tekst jednolity dla aktu` na obwieszczeniu, bo to on
    jest w rejestrze wypełniony konsekwentnie. Odsyłacz odwrotny
    `Inf. o tekście jednolitym` służy wyłącznie do kontroli zgodności — jego
    rozbieżności odnotowujemy, ale nie budujemy na nim łańcucha.
    """
    rodzice = {}
    for eli, pozycja in rejestr.items():
        odsylacze = pozycja.get("references") or {}
        cele = [w.get("id") for w in odsylacze.get(KLUCZ_TJ_DLA_AKTU, []) if w.get("id")]
        cele = [c for c in cele if c in rejestr and c != eli]
        if cele:
            rodzice[eli] = sorted(set(cele))

    def korzenie(eli, sciezka=()):
        """Korzeń łańcucha. Rejestr bywa niespójny i potrafi wskazać cykl,
        więc przerywamy przy powtórzeniu i zapisujemy to jako wadę."""
        if eli not in rodzice:
            return [eli], False
        if eli in sciezka:
            return [eli], True
        wynik, cykl = [], False
        for rodzic in rodzice[eli]:
            podwynik, podcykl = korzenie(rodzic, sciezka + (eli,))
            wynik.extend(podwynik)
            cykl = cykl or podcykl
        return sorted(set(wynik)), cykl

    lancuchy = collections.defaultdict(set)
    cykle = set()
    wielu_rodzicow = {}
    for eli in rejestr:
        korzen_lista, cykl = korzenie(eli)
        if cykl:
            cykle.add(eli)
        if eli in rodzice:
            if len(korzen_lista) > 1:
                wielu_rodzicow[eli] = korzen_lista
            for korzen in korzen_lista:
                lancuchy[korzen].add(eli)
        else:
            lancuchy.setdefault(eli, set())

    # Kontrola zgodności kierunku odwrotnego.
    niezgodnosci = []
    for eli, pozycja in rejestr.items():
        deklarowane = {
            w.get("id")
            for w in (pozycja.get("references") or {}).get(KLUCZ_INFO_O_TJ, [])
            if w.get("id")
        }
        rzeczywiste = lancuchy.get(eli, set())
        brakujace = deklarowane - rzeczywiste
        if brakujace:
            niezgodnosci.append(
                {"eli": eli, "zadeklarowane_a_niepowiazane": sorted(brakujace)}
            )

    return lancuchy, cykle, wielu_rodzicow, niezgodnosci


def main():
    with open(PLIK_REJESTRU, encoding="utf-8") as plik:
        rejestr = json.load(plik)
    wpisy = wczytaj_indeksy()
    print(f"wpisów w indeksach: {len(wpisy)}", flush=True)

    grupy, licznik = duplikaty_bajtowe(wpisy)
    sciezka_grup = os.path.join(KATALOG_WYNIKU, "duplikaty-grupy.jsonl")
    with open(sciezka_grup, "w", encoding="utf-8") as plik:
        for grupa in sorted(grupy, key=lambda g: -g["plikow"]):
            plik.write(json.dumps(grupa, ensure_ascii=False) + "\n")
    print(f"grup duplikatów bajtowych: {len(grupy)}", flush=True)

    lancuchy, cykle, wielu_rodzicow, niezgodnosci = zbuduj_lancuchy(rejestr)
    sciezka_lancuchow = os.path.join(KATALOG_WYNIKU, "lancuchy.json")
    with open(sciezka_lancuchow, "w", encoding="utf-8") as plik:
        json.dump(
            {k: sorted(v) for k, v in lancuchy.items()},
            plik,
            ensure_ascii=False,
        )
    wielopozycyjne = sum(1 for v in lancuchy.values() if v)
    wchlonietych = sum(len(v) for v in lancuchy.values())

    # Część wspólna nalegalu i ELI liczona na pozycjach rejestru.
    eli_wg_korpusu = collections.defaultdict(set)
    for wpis in wpisy:
        for eli in wpis.get("eli") or []:
            eli_wg_korpusu[wpis["korpus"]].add(eli)
    eli_nalegalu = eli_wg_korpusu["nalegalu"]
    eli_eli = set()
    for korpus in ("eli-U", "eli-T", "eli-W", "eli-sejm-html", "eli-sejm-pdf"):
        eli_eli |= eli_wg_korpusu[korpus]

    podsumowanie = {
        "duplikaty_bajtowe": {
            "grup": len(grupy),
            "plikow_w_grupach": licznik["plikow-w-grupach"],
            "plikow_nadmiarowych": licznik["plikow-w-grupach"] - len(grupy),
            "wg_rodzaju": {
                k: v for k, v in licznik.items() if k != "plikow-w-grupach"
            },
        },
        "lancuchy_tekstow_jednolitych": {
            "aktow_po_scaleniu": len(lancuchy),
            "pozycji_rejestru": len(rejestr),
            "pozycji_wchlonietych_jako_teksty_jednolite": wchlonietych,
            "aktow_z_co_najmniej_jednym_tekstem_jednolitym": wielopozycyjne,
            "pozycji_z_cyklem_odsylaczy": len(cykle),
            "obwieszczen_dla_wielu_aktow_macierzystych": len(wielu_rodzicow),
            "pozycji_z_niezgodnym_odsylaczem_zwrotnym": len(niezgodnosci),
        },
        "czesc_wspolna_nalegalu_eli": {
            "nalegalu_pozycji": len(eli_nalegalu),
            "eli_pozycji_z_plikiem": len(eli_eli),
            "w_obu": len(eli_nalegalu & eli_eli),
            "tylko_nalegalu": len(eli_nalegalu - eli_eli),
            "tylko_eli": len(eli_eli - eli_nalegalu),
        },
        "pokrycie_wg_korpusu": {
            k: len(v) for k, v in sorted(eli_wg_korpusu.items())
        },
    }
    sciezka_podsumowania = os.path.join(KATALOG_WYNIKU, "duplikaty.json")
    with open(sciezka_podsumowania, "w", encoding="utf-8") as plik:
        json.dump(podsumowanie, plik, ensure_ascii=False, indent=2)

    with open(
        os.path.join(KATALOG_WYNIKU, "lancuchy-usterki.json"), "w", encoding="utf-8"
    ) as plik:
        json.dump(
            {
                "cykle": sorted(cykle),
                "wielu_rodzicow": wielu_rodzicow,
                "niezgodnosci_odsylacza_zwrotnego": niezgodnosci[:2000],
                "niezgodnosci_lacznie": len(niezgodnosci),
            },
            plik,
            ensure_ascii=False,
            indent=2,
        )

    print(json.dumps(podsumowanie, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

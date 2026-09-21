#!/usr/bin/env python3
"""Spina kanoniczne pliki 6 komponentów Danaco LEX w jeden spójny widok.

Tylko czyta zrodla/ i naprawa/. Zapisuje wyłącznie do zrodla/wyciag/baza-finalna/.
Idempotentny: ponowne uruchomienie odtwarza ten sam widok. Nie kasuje i nie
nadpisuje plików źródłowych. Domyślnie ufa liczbom z MANIFEST-BAZY.json; z flagą
--policz tylko przelicza wiersze kanonicznych plików strumieniowo i NIC nie zapisuje.

Każda kanoniczna ścieżka jest sprawdzana przed budową: brak pliku to wyraźny
błąd z nazwą komponentu i ścieżką, nigdy cicha budowa na niepełnych danych.
Orzeczenia: kanoniczny jest wykaz v4; gdy go nie ma, skrypt cofa się do v3
z ostrzeżeniem (v3 nie zawiera nowego materiału N12).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
WYCIAG = KORZEN / "zrodla_biblioteka" / "wyciag"
MANIFEST = WYCIAG / "MANIFEST-BAZY.json"
WYJSCIE = WYCIAG / "baza-finalna"

# Ścieżki kanoniczne po przebudowie drzewa zrodla/ (15.09 00:52, zrodla/DRZEWO.md);
# stare ścieżki zrodla/wyciag/... to dowiązania symboliczne do tych samych plików.
ORZECZENIA_V4 = "zrodla_biblioteka/orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl"
ORZECZENIA_V3 = "zrodla_biblioteka/orzecznictwo/wykaz/orzeczenia-wykaz-v3.jsonl"
ID_ORZECZEN = 3


def policz_jsonl(sciezka: Path) -> int:
    with sciezka.open("rb") as strumien:
        return sum(1 for _ in strumien)


def policz_zst(sciezka: Path) -> int:
    proces = subprocess.run(
        ["zstdcat", str(sciezka)], stdout=subprocess.PIPE, check=True
    )
    return proces.stdout.count(b"\n")


def rozwin(sciezka_manifestu: str) -> list[Path]:
    """Zamienia ścieżkę z manifestu (może mieć `{a,b}` i ` + `) na listę plików."""
    wynik: list[Path] = []
    for czesc in sciezka_manifestu.split(" + "):
        czesc = czesc.split("(")[0].strip()
        if not czesc:
            continue
        if "{" in czesc:
            przed, reszta = czesc.split("{", 1)
            srodek, po = reszta.split("}", 1)
            warianty = []
            for w in srodek.split(","):
                if ".." in w:
                    a, b = w.split("..")
                    szer = len(a)
                    warianty += [str(i).zfill(szer) for i in range(int(a), int(b) + 1)]
                else:
                    warianty.append(w)
            wynik += [KORZEN / f"{przed}{w}{po}" for w in warianty]
        else:
            wynik.append(KORZEN / czesc)
    return wynik


def policz_pliki(pliki: list[Path]) -> int:
    return sum(policz_zst(p) if p.suffix == ".zst" else policz_jsonl(p) for p in pliki)


def wczytaj_manifest() -> dict:
    if not MANIFEST.exists():
        sys.exit(f"Brak manifestu: {MANIFEST}. Uruchom najpierw krok manifestu.")
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def wybierz_orzeczenia(skl: dict) -> None:
    """Przełącza orzeczenia na v4; brak v4 → cofnięcie do v3 z ostrzeżeniem."""
    if (KORZEN / ORZECZENIA_V4).exists():
        skl["kanoniczny_plik"] = ORZECZENIA_V4
        return
    if (KORZEN / ORZECZENIA_V3).exists():
        print(
            f"OSTRZEŻENIE: brak {ORZECZENIA_V4} — cofam orzeczenia do {ORZECZENIA_V3} "
            "(bez nowego materiału N12; liczba z manifestu nie będzie się zgadzać).",
            file=sys.stderr,
        )
        skl["kanoniczny_plik"] = ORZECZENIA_V3
        skl["stan"] = "awaryjnie v3"
        return
    sys.exit(f"BŁĄD: brak wykazu orzeczeń — ani {ORZECZENIA_V4}, ani {ORZECZENIA_V3}.")


def sprawdz_istnienie(manifest: dict) -> dict[int, list[Path]]:
    """Zwraca pliki każdego komponentu; przerywa z wyraźnym błędem, gdy czegoś brak."""
    braki: list[str] = []
    pliki: dict[int, list[Path]] = {}
    for skl in manifest["komponenty"]:
        if skl["id"] == ID_ORZECZEN:
            wybierz_orzeczenia(skl)
        lista = rozwin(skl["kanoniczny_plik"])
        for p in lista:
            if not p.exists():
                braki.append(f"  [{skl['id']}] {skl['nazwa']}: brak {p}")
        pliki[skl["id"]] = lista
    if braki:
        sys.exit("BŁĄD: brak kanonicznych plików — budowa przerwana:\n" + "\n".join(braki))
    return pliki


AUTOTEZY_PODY = "zrodla_biblioteka/tezy/autotezy-komplet-20260915.jsonl"
ID_TEZ = 4

# Reguły budowy — poprawiane w budowie, nie w źródłach (decyzje Operatora 30, 34, 35; kontrole S3–S5).
REGULY_BUDOWY = [
    "tezy: tezy z flagą bramka-cytatu:nie-przeszla ZOSTAJĄ (reguła 30 — kontrole tylko oznaczają), pewność niska",
    "autotezy z podów: rekord z do_ponownej_ekstrakcji=true (błąd gałęzi k.k./k.c., decyzja 35) "
    "NIE wchodzi do publikacji — orzeczenie zostaje, teza wstrzymana do regeneracji",
    "S3: klucze obce w powiązaniach i grafie to stare id → złączać przez zrodla/orzecznictwo/mapa-id-danaco.tsv",
    "S5: klauzula_orzeczenia błędne w 100 % → wykluczone z budowy",
    "S4: eli-T zawiera 1 121 orzeczeń TK i 380 plików starej konwencji → filtr przy komponencie aktów",
    "interpretacje Eureka i interpretacje-podatkowe: poza 6 komponentami — nie wchodzą do wykazu orzeczeń",
]


def wstrzymane_autotezy() -> dict:
    """Liczy autotezy z podów i te wstrzymane (do_ponownej_ekstrakcji) — bez wczytywania całości do pamięci."""
    p = KORZEN / AUTOTEZY_PODY
    if not p.exists():
        return {"plik": AUTOTEZY_PODY, "brak_pliku": True}
    razem = wstrzymane = 0
    with p.open(encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            razem += 1
            if json.loads(linia).get("do_ponownej_ekstrakcji") is True:
                wstrzymane += 1
    return {"plik": AUTOTEZY_PODY, "rekordow": razem, "wstrzymane_do_ponownej_ekstrakcji": wstrzymane,
            "publikowane": razem - wstrzymane}


def zbuduj_widok(manifest: dict) -> dict:
    komponenty = []
    for skl in manifest["komponenty"]:
        wpis = {
            "id": skl["id"],
            "nazwa": skl["nazwa"],
            "kanoniczny_plik": skl["kanoniczny_plik"],
            "rekordow_manifest": skl["liczba_rekordow"],
            "stan": skl["stan"],
        }
        if skl["id"] == ID_TEZ:
            wpis["autotezy_pody"] = wstrzymane_autotezy()
        komponenty.append(wpis)
    return {
        "widok": "Danaco LEX — kanoniczny widok źródeł",
        "uwaga": "Nie jest to baza wyszukiwawcza — brak indeksacji i wektorów.",
        "zrodlo_liczb": "manifest",
        "komponentow": len(komponenty),
        "komponenty": komponenty,
        "reguly_budowy": REGULY_BUDOWY,
    }


def tryb_policz(manifest: dict, pliki: dict[int, list[Path]]) -> int:
    """Tylko liczy wiersze kanonicznych plików; nic nie zapisuje."""
    kod = 0
    for skl in manifest["komponenty"]:
        try:
            n = policz_pliki(pliki[skl["id"]])
        except (subprocess.CalledProcessError, OSError) as blad:
            print(f"  [{skl['id']}] {skl['nazwa']}: BŁĄD liczenia — {blad}")
            kod = 1
            continue
        zgodne = "zgodne" if n == skl["liczba_rekordow"] else "NIEZGODNE"
        print(
            f"  [{skl['id']}] {skl['nazwa']}: policzono {n}, "
            f"manifest {skl['liczba_rekordow']} — {zgodne} ({skl['kanoniczny_plik']})"
        )
        if n != skl["liczba_rekordow"]:
            kod = 1
    return kod


def main() -> int:
    parser = argparse.ArgumentParser(description="Buduje kanoniczny widok bazy LEX.")
    parser.add_argument(
        "--policz",
        action="store_true",
        help="Tylko policz wiersze kanonicznych plików (strumieniowo); nic nie zapisuj.",
    )
    args = parser.parse_args()

    manifest = wczytaj_manifest()
    pliki = sprawdz_istnienie(manifest)

    if args.policz:
        print("Tryb --policz: liczę wiersze kanonicznych plików, nic nie zapisuję.")
        return tryb_policz(manifest, pliki)

    widok = zbuduj_widok(manifest)
    WYJSCIE.mkdir(parents=True, exist_ok=True)
    cel = WYJSCIE / "WIDOK-KANONICZNY.json"
    cel.write_text(
        json.dumps(widok, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Zapisano {cel} — {widok['komponentow']} komponentów.")
    for skl in widok["komponenty"]:
        print(f"  [{skl['id']}] {skl['nazwa']}: {skl['rekordow_manifest']} ({skl['stan']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

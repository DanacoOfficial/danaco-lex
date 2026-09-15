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
WYCIAG = KORZEN / "zrodla" / "wyciag"
MANIFEST = WYCIAG / "MANIFEST-BAZY.json"
WYJSCIE = WYCIAG / "baza-finalna"

ORZECZENIA_V4 = "zrodla/wyciag/orzeczenia-wykaz-v4.jsonl"
ORZECZENIA_V3 = "zrodla/wyciag/orzeczenia-wykaz-v3.jsonl"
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


def zbuduj_widok(manifest: dict) -> dict:
    komponenty = [
        {
            "id": skl["id"],
            "nazwa": skl["nazwa"],
            "kanoniczny_plik": skl["kanoniczny_plik"],
            "rekordow_manifest": skl["liczba_rekordow"],
            "stan": skl["stan"],
        }
        for skl in manifest["komponenty"]
    ]
    return {
        "widok": "Danaco LEX — kanoniczny widok źródeł",
        "uwaga": "Nie jest to baza wyszukiwawcza — brak indeksacji i wektorów.",
        "zrodlo_liczb": "manifest",
        "komponentow": len(komponenty),
        "komponenty": komponenty,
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

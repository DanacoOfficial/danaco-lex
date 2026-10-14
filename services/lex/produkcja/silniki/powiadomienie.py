#!/usr/bin/env python3
"""Silnik powiadomienia e-mail o zakresie aktualizacji bazy lex.

Po każdym biegu, który zapisał do bazy roboczej, warstwa silników wysyła list
wskazujący zakres aktualizacji i decyzję (weszło / cofnięte / bez zmian).

Ustawienia SMTP z pliku środowiska (domyślnie ten sam serwer poczty, którego
używa usługa kont witryny). Sekretów nie ma w kodzie — czytamy je ze
zmiennych środowiska:

    LEX_AKT_SMTP_HOST / _PORT / _UZYTKOWNIK / _HASLO / _NADAWCA / _ODBIORCA

Gdy SMTP nie jest skonfigurowany, list nie ginie: ląduje jako plik w
`/danaco-server/danaco-projects/danaco-lex/environments/production/data/updates/<data>/powiadomienie.txt` i wiersz trafia do dziennika.
Silnik nie obiecuje wysyłki, której środowisko nie utrzymuje.

    /danaco-server/danaco-services/runtimes/venv-lex-updates/app/bin/python3 produkcja/silniki/powiadomienie.py --zakres zakres.json
"""
from __future__ import annotations

import argparse
import json
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from pathlib import Path


def _ust(nazwa: str, domyslne: str = "") -> str:
    return os.environ.get(f"LEX_AKT_SMTP_{nazwa}") or os.environ.get(
        f"LEX_KONTA_SMTP_{nazwa}", domyslne)


def zredaguj(zakres: dict) -> tuple[str, str]:
    """Temat i treść listu z opisu zakresu aktualizacji."""
    data = zakres.get("data", "")
    decyzja = zakres.get("decyzja", "nieznana")
    temat = f"Danaco LEX — aktualizacja {data}: {decyzja}"
    w = zakres.get("wniesiono", {})
    wiersze = [
        f"Aktualizacja bazy Danaco LEX z {data}.",
        "",
        f"Decyzja: {decyzja}.",
        "",
        "Zakres:",
        f"  akty nowe:          {w.get('akty_nowe', 0)}",
        f"  akty znowelizowane: {w.get('akty_znowelizowane', 0)}",
        f"  orzeczenia:         {w.get('orzeczenia', 0)}",
        f"  tezy:               {w.get('tezy', 0)}",
    ]
    galezie = w.get("galezie") or []
    if galezie:
        wiersze.append(f"  gałęzie:            {', '.join(galezie)}")
    test = zakres.get("test") or {}
    if test:
        wiersze += ["", "Test:", f"  werdykt: {test.get('werdykt', '—')}",
                    f"  wskaźnik trafień @5: {test.get('wskaznik_5', '—')}"]
    if zakres.get("powod"):
        wiersze += ["", f"Powód: {zakres['powod']}"]
    wiersze += ["", "— automat aktualizacji Danaco LEX"]
    return temat, "\n".join(wiersze)


def wyslij(temat: str, tresc: str) -> bool:
    host = _ust("HOST")
    nadawca = _ust("NADAWCA")
    odbiorca = _ust("ODBIORCA") or os.environ.get("LEX_AKT_ODBIORCA", "")
    if not (host and nadawca and odbiorca):
        return False
    msg = EmailMessage()
    msg["Subject"] = temat
    msg["From"] = nadawca
    msg["To"] = odbiorca
    msg.set_content(tresc)
    port = int(_ust("PORT", "587"))
    uzyt, haslo = _ust("UZYTKOWNIK"), _ust("HASLO")
    with smtplib.SMTP(host, port, timeout=30) as s:
        s.starttls(context=ssl.create_default_context())
        if uzyt and haslo:
            s.login(uzyt, haslo)
        s.send_message(msg)
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zakres", required=True, help="plik JSON z opisem zakresu aktualizacji")
    ap.add_argument("--kat", default="", help="katalog aktualizacji na zapasowy zapis listu")
    args = ap.parse_args()

    zakres = json.loads(Path(args.zakres).read_text(encoding="utf-8"))
    temat, tresc = zredaguj(zakres)

    try:
        wyslane = wyslij(temat, tresc)
    except Exception as blad:
        wyslane = False
        print(f"wysyłka nieudana: {blad}", file=sys.stderr)

    if not wyslane and args.kat:
        Path(args.kat).mkdir(parents=True, exist_ok=True)
        (Path(args.kat) / "powiadomienie.txt").write_text(
            f"{temat}\n\n{tresc}\n", encoding="utf-8")

    print(json.dumps({"temat": temat, "wyslane": wyslane}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wiersz polecenia Code CLI usługi wyszukiwania z miejsca `lex-pl/search-service`.

Program, model, model zapasowy, instrukcja systemowa, plik ustawień, narzędzia, tryb uprawnień, limit tur i zmienne
środowiska pochodzą ze złożonej konfiguracji miejsca (`danaco-code-cli polecenie lex-pl/search-service`; źródło:
`danaco-config/danaco-code-cli-config/danaco-lex-pl-config/search-service/`). Kod usługi dokłada tylko to, co zależy od
żądania: treść polecenia, schemat odpowiedzi, format wyjścia, konfigurację MCP, profil konta i piaskownicę.
Gdy polecenia miejsca nie da się pobrać, bieg się nie zaczyna: usługa nie ma drugiej, zapasowej konfiguracji.
"""

import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

MIEJSCE = "lex-pl/search-service"
CODE_CLI = os.environ.get("DANACO_CODE_CLI", "/usr/local/sbin/danaco-code-cli")
CZAS_POLECENIA_S = 20.0
MAKS_POWODU = 300
PREFIKS_BLEDU = "danaco-code-cli: "
WZOR_MIEJSCA = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}/[a-z0-9][a-z0-9-]{0,62}$")
# Flagi, które ustawia kod usługi przy każdym biegu; w poleceniu miejsca oznaczałyby drugie źródło.
ARGUMENTY_USLUGI = ("--output-format", "--json-schema", "--no-session-persistence", "--mcp-config",
                    "--max-budget-usd", "--verbose", "--input-format", "--session-id", "--resume", "--continue")


class BladMiejsca(Exception):
    """Konfiguracja miejsca jest niedostępna albo niepoprawna; komunikat nie zawiera sekretów."""


@dataclass(frozen=True)
class PolecenieMiejsca:
    miejsce: str
    program: str
    argumenty: tuple
    zmienne: tuple

    def argument(self, nazwa: str):
        """Wartość flagi z argumentów (`--model x` daje `x`); None, gdy flagi nie ma."""
        if nazwa not in self.argumenty:
            return None
        indeks = self.argumenty.index(nazwa) + 1
        return self.argumenty[indeks] if indeks < len(self.argumenty) else None

    @property
    def model(self):
        return self.argument("--model")

    @property
    def katalog(self) -> str:
        """Katalog konfiguracji złożonej miejsca (ustawienia, instrukcja)."""
        return str(Path(self.argument("--settings")).parent)

    def zmienne_biegu(self) -> dict:
        """Zmienne miejsca bez pól do uzupełnienia przez uruchamiającego (wartości zaczynające się od `<`)."""
        return {k: v for k, v in self.zmienne if not v.startswith("<")}

    def wiersz(self, tresc_polecenia: str, zastap: dict = None, dodaj=()) -> list:
        """Pełny wiersz polecenia: program, `-p`, treść, argumenty miejsca (z podmienionymi wartościami `zastap`:
        flaga -> wartość, brakująca flaga jest dopisywana) i argumenty `dodaj` kodu usługi."""
        argumenty = list(self.argumenty[1:])
        for flaga, wartosc in (zastap or {}).items():
            if flaga in argumenty:
                argumenty[argumenty.index(flaga) + 1] = wartosc
            else:
                argumenty += [flaga, wartosc]
        return [self.program, "-p", tresc_polecenia, *argumenty, *dodaj]


def _blad(opis: str) -> BladMiejsca:
    return BladMiejsca(f"konfiguracja Code CLI miejsca {MIEJSCE} jest niepoprawna: {opis}")


def z_danych(dane) -> PolecenieMiejsca:
    """Sprawdza wynik `danaco-code-cli polecenie` i zwraca go jako `PolecenieMiejsca`."""
    if not isinstance(dane, dict):
        raise _blad("wynik nie jest obiektem JSON")
    program, argumenty, zmienne = dane.get("program"), dane.get("argumenty"), dane.get("zmienne")
    if not isinstance(program, str) or not os.path.isabs(program):
        raise _blad("brak bezwzględnej ścieżki programu")
    if not isinstance(argumenty, list) or not all(isinstance(a, str) for a in argumenty):
        raise _blad("argumenty nie są listą tekstów")
    if not isinstance(zmienne, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in zmienne.items()):
        raise _blad("zmienne nie są słownikiem tekstów")
    if dane.get("tryb") != "pelne":
        raise _blad("miejsce musi być pełnym wywołaniem Code CLI (z modelem), a nie nakładką")
    if argumenty[:1] != ["-p"]:
        raise _blad("argumenty nie zaczynają się od -p (tryb bezinterakcyjny)")
    sporne = sorted(set(argumenty) & set(ARGUMENTY_USLUGI))
    if sporne:
        raise _blad(f"argumenty {', '.join(sporne)} ustawia kod usługi")
    polecenie = PolecenieMiejsca(dane.get("miejsce") or MIEJSCE, program, tuple(argumenty), tuple(sorted(zmienne.items())))
    for flaga in ("--model", "--settings", "--system-prompt-file"):
        if not polecenie.argument(flaga):
            raise _blad(f"brak argumentu {flaga}")
    if not os.access(program, os.X_OK):
        raise BladMiejsca(f"program Code CLI miejsca {MIEJSCE} ({program}) nie istnieje albo nie jest wykonywalny")
    return polecenie


def _powod(tekst: str) -> str:
    wiersze = [w.strip() for w in tekst.splitlines() if w.strip()]
    return (wiersze[-1] if wiersze else "brak opisu błędu").removeprefix(PREFIKS_BLEDU)[:MAKS_POWODU]


def wczytaj(miejsce: str = MIEJSCE, code_cli: str = "", uruchom=subprocess.run) -> PolecenieMiejsca:
    """Pobiera wiersz polecenia miejsca; każdy problem kończy się `BladMiejsca`."""
    code_cli = code_cli or CODE_CLI
    if not WZOR_MIEJSCA.match(miejsce):
        raise _blad("nazwa miejsca nie ma postaci projekt/miejsce")
    try:
        wynik = uruchom([code_cli, "polecenie", miejsce], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                        stdin=subprocess.DEVNULL, timeout=CZAS_POLECENIA_S, check=False,
                        env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LC_ALL": "C.UTF-8"})
    except FileNotFoundError as blad:
        raise BladMiejsca(f"brak polecenia {code_cli}, z którego usługa bierze konfigurację Code CLI") from blad
    except subprocess.TimeoutExpired as blad:
        raise BladMiejsca(f"{code_cli} nie podało konfiguracji miejsca {miejsce} w ciągu {CZAS_POLECENIA_S:g} s") from blad
    except OSError as blad:
        raise BladMiejsca(f"nie udało się uruchomić {code_cli} ({blad.strerror})") from blad
    if wynik.returncode != 0:
        raise BladMiejsca(f"konfiguracja Code CLI miejsca {miejsce} jest niedostępna: "
                          + _powod(wynik.stderr.decode("utf-8", errors="replace")))
    try:
        dane = json.loads(wynik.stdout)
    except ValueError as blad:
        raise _blad("wynik nie jest poprawnym JSON") from blad
    return z_danych(dane)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rotacja kont modelu Danaco Official dla silnika wyszukiwarki danaco-lex.pl (F1.3, decyzja D5).

Zamiast czterech własnych profili `profil-*` silnik może brać konta z pomiaru zapasu `danaco-model-accounts`
(faza F1.2): pomiar wskazuje konto z największym zapasem poniżej progu 90%, a token konta leży w
`/etc/danaco/secrets/api/model-accounts/konto-N`. Tryb włącza zmienna `LEX_SILNIK_KONTA=rotacja`; bez niej silnik
pracuje jak dotąd na profilach z `LEX_SILNIK_PROFILE`.

Warunki włączenia na produkcji (wykonuje wydanie, nie ten moduł):
- konto usługi (`danaco-lex-silnik`) musi mieć ACL: `x` na `/etc/danaco/secrets` i `api/`, `rx` na `api/model-accounts`,
  `r` na `konto-*` (bez tego `token()` zwraca None, a silnik wraca do tokenu z profilu, jeśli istnieje);
- katalog profili kont (`KATALOG_PROFILI`) musi leżeć w ścieżce zapisu usługi (`ReadWritePaths`).

Wartość tokenu nie jest nigdzie wypisywana ani zapisywana; dziennik zawiera wyłącznie nazwę konta i źródło wyboru.
Moduł używa tylko biblioteki standardowej.
"""

import os
import subprocess

KONTA = ("konto-1", "konto-2", "konto-3", "konto-4", "konto-5")
KATALOG_TOKENOW = os.environ.get("LEX_SILNIK_TOKENY_KONT", "/etc/danaco/secrets/api/model-accounts")
POLECENIE_POMIARU = (os.environ.get("DANACO_MODEL_ACCOUNTS_PROGRAM")
                     or "/usr/local/sbin/danaco-model-accounts")
KATALOG_PROFILI = os.environ.get(
    "LEX_SILNIK_PROFILE_KONT",
    "/danaco-server/danaco-projects/danaco-lex/environments/production/data/search-service/konta-modelu")
CZAS_POMIARU_S = 10


def profile() -> list:
    """Katalogi konfiguracji Claude Code, po jednym na konto (klucz karencji i `CLAUDE_CONFIG_DIR` procesu)."""
    return [os.path.join(KATALOG_PROFILI, konto) for konto in KONTA]


def przygotuj_profil(profil: str) -> None:
    """Zakłada katalog profilu konta (0700); brak prawa zapisu zostawia sprawę procesowi CLI, który zgłosi błąd."""
    try:
        os.makedirs(profil, mode=0o700, exist_ok=True)
    except OSError:
        pass


def kolejnosc_z_pomiaru(konta=KONTA, program: str = "", wykonaj=subprocess.run) -> list:
    """Konta z listy uporządkowane wg `danaco-model-accounts pick` (kolejne wywołania z `--exclude`); pusta lista,
    gdy pomiar nie odpowiada. Program czyta tylko stan pomiaru, nie tokeny."""
    program = program or POLECENIE_POMIARU
    wynik: list = []
    for _ in konta:
        wiersz = [program, "pick"] + [a for k in wynik for a in ("--exclude", k)]
        try:
            proces = wykonaj(wiersz, capture_output=True, text=True, timeout=CZAS_POMIARU_S, check=False,
                             env={"PATH": "/usr/local/sbin:/usr/local/bin:/usr/bin:/bin"})
        except (OSError, subprocess.SubprocessError):
            break
        wybrane = proces.stdout.strip()
        if proces.returncode != 0 or not wybrane or wybrane in wynik:
            break
        wynik.append(wybrane)
    return [k for k in wynik if k in konta]


def kolejnosc_profili(profile_kont: list, program: str = "", wykonaj=subprocess.run) -> tuple:
    """(profile w kolejności prób, źródło): najpierw wg pomiaru zapasu, potem pozostałe w kolejności stałej."""
    konta = [os.path.basename(p) for p in profile_kont]
    z_pomiaru = kolejnosc_z_pomiaru(konta, program, wykonaj)
    kolejnosc = z_pomiaru + [k for k in konta if k not in z_pomiaru]
    por = {os.path.basename(p): p for p in profile_kont}
    return [por[k] for k in kolejnosc], ("pomiar" if z_pomiaru else "kolejnosc-stala")


def token(konto: str, katalog: str = "") -> str:
    """Token konta z pliku `<katalog>/<konto>`; None, gdy plik jest nieczytelny dla konta usługi albo pusty."""
    if konto not in KONTA:
        return None
    try:
        with open(os.path.join(katalog or KATALOG_TOKENOW, konto), encoding="utf-8") as plik:
            return plik.read().strip() or None
    except OSError:
        return None

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Testy rotacji kont modelu silnika (F1.3): kolejność z pomiaru, tokeny kont, karencja i dziennik wyboru.

Uruchomienie: python3 test_konta_rotacja.py
Program pomiaru jest atrapą (skrypt powłoki), tokeny leżą w katalogu próbnym; nic nie woła API ani prawdziwych kont.
"""

import importlib.util
import io
import os
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

KATALOG = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KATALOG)
import konta_rotacja  # noqa: E402


class Podstawa(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tokeny = os.path.join(self._tmp.name, "tokeny")
        os.makedirs(self.tokeny)
        for numer in range(1, 6):
            with open(os.path.join(self.tokeny, "konto-%d" % numer), "w", encoding="utf-8") as plik:
                plik.write("sk-ant-oat01-proba%d\n" % numer)
        self.pomiar = os.path.join(self._tmp.name, "pomiar")

    def zapisz_pomiar(self, kolejnosc: list) -> None:
        """Atrapa `pick`: kolejne wywołania z `--exclude` zwracają kolejne konta z `kolejnosc`."""
        with open(self.pomiar, "w", encoding="utf-8") as plik:
            plik.write("#!/bin/sh\nfor k in %s; do\n  case \" $* \" in *\" $k \"*) continue;; esac\n"
                       "  echo \"$k\"; exit 0\ndone\nexit 1\n" % " ".join(kolejnosc))
        os.chmod(self.pomiar, os.stat(self.pomiar).st_mode | stat.S_IXUSR)


class Kolejnosc(Podstawa):
    def test_kolejnosc_z_pomiaru_i_reszta_w_kolejnosci_stalej(self) -> None:
        self.zapisz_pomiar(["konto-3", "konto-2"])
        profile = konta_rotacja.profile()
        kolejnosc, zrodlo = konta_rotacja.kolejnosc_profili(profile, self.pomiar)
        self.assertEqual([os.path.basename(p) for p in kolejnosc],
                         ["konto-3", "konto-2", "konto-1", "konto-4", "konto-5"])
        self.assertEqual(zrodlo, "pomiar")

    def test_brak_pomiaru_to_kolejnosc_stala(self) -> None:
        kolejnosc, zrodlo = konta_rotacja.kolejnosc_profili(konta_rotacja.profile(), os.path.join(self._tmp.name, "brak"))
        self.assertEqual([os.path.basename(p) for p in kolejnosc], list(konta_rotacja.KONTA))
        self.assertEqual(zrodlo, "kolejnosc-stala")

    def test_obce_konto_z_pomiaru_jest_pomijane(self) -> None:
        self.zapisz_pomiar(["konto-9", "konto-2"])
        self.assertEqual(konta_rotacja.kolejnosc_z_pomiaru(program=self.pomiar), ["account-2"])


class Tokeny(Podstawa):
    def test_token_konta_z_pliku_bez_bialych_znakow(self) -> None:
        self.assertEqual(konta_rotacja.token("account-2", self.tokeny), "sk-ant-oat01-proba2")

    def test_nieczytelny_albo_obcy_token_to_none(self) -> None:
        os.remove(os.path.join(self.tokeny, "account-4"))
        self.assertIsNone(konta_rotacja.token("account-4", self.tokeny))
        self.assertIsNone(konta_rotacja.token("../etc/passwd", self.tokeny))


class SerwerWTrybieRotacji(Podstawa):
    """Silnik załadowany z LEX_SILNIK_KONTA=rotacja: wybór konta, karencja, token w środowisku CLI i wpis w dzienniku."""

    def zaladuj(self):
        srodowisko = {"LEX_SILNIK_KONTA": "rotacja", "LEX_SILNIK_TOKENY_KONT": self.tokeny,
                      "LEX_SILNIK_PROFILE_KONT": os.path.join(self._tmp.name, "profile"),
                      "DANACO_MODEL_ACCOUNTS_PROGRAM": self.pomiar,
                      "LEX_SILNIK_KARENCJE": os.path.join(self._tmp.name, "karencje.json")}
        stare = {k: os.environ.get(k) for k in srodowisko}
        os.environ.update(srodowisko)
        self.addCleanup(lambda: [os.environ.pop(k) if v is None else os.environ.__setitem__(k, v) for k, v in stare.items()])
        for nazwa in ("konta_rotacja", "serwer_rotacja_proba"):
            sys.modules.pop(nazwa, None)
        spec = importlib.util.spec_from_file_location("serwer_rotacja_proba", os.path.join(KATALOG, "serwer.py"))
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        return modul

    def test_wybiera_konto_z_pomiaru_i_zapisuje_je_w_dzienniku(self) -> None:
        self.zapisz_pomiar(["konto-3", "konto-2"])
        serwer = self.zaladuj()
        wyjscie = io.StringIO()
        with redirect_stdout(wyjscie):
            profil = serwer.nastepny_profil()
        self.assertEqual(os.path.basename(profil), "konto-3")
        self.assertIn("silnik-lex rotacja konto=konto-3 zrodlo=pomiar", wyjscie.getvalue())
        self.assertNotIn("sk-ant-oat01", wyjscie.getvalue())

    def test_konto_w_karencji_jest_pomijane(self) -> None:
        self.zapisz_pomiar(["konto-3", "konto-2"])
        serwer = self.zaladuj()
        serwer._limity[serwer.PROFILE[2]] = 9999999999.0
        with redirect_stdout(io.StringIO()):
            self.assertEqual(os.path.basename(serwer.nastepny_profil()), "konto-2")

    def test_srodowisko_cli_dostaje_token_konta_i_katalog_profilu(self) -> None:
        self.zapisz_pomiar(["konto-5"])
        serwer = self.zaladuj()
        profil = serwer.PROFILE[4]
        srodowisko = serwer.srodowisko_cli(profil)
        self.assertEqual(srodowisko["CLAUDE_CODE_OAUTH_TOKEN"], "sk-ant-oat01-proba5")
        self.assertEqual(srodowisko["CLAUDE_CONFIG_DIR"], profil)
        self.assertTrue(os.path.isdir(profil))


if __name__ == "__main__":
    unittest.main()

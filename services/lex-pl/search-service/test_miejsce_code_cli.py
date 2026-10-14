#!/usr/bin/env python3
"""Testy odczytu polecenia miejsca Code CLI `lex-pl/search-service` (miejsce_code_cli.py), bez uruchamiania Code CLI.

Uruchomienie: python3 test_miejsce_code_cli.py
"""

import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import miejsce_code_cli as m  # noqa: E402

DANE = {
    "miejsce": "lex-pl/search-service", "program": sys.executable, "tryb": "pelne",
    "argumenty": ["-p", "--permission-prompts", "none", "--model", "claude-test", "--setting-sources", "",
                  "--settings", "/tmp/miejsce/ustawienia.json", "--tools", "ToolSearch",
                  "--system-prompt-file", "/tmp/miejsce/instrukcja.txt", "--strict-mcp-config"],
    "zmienne": {"A": "1", "B": "<do uzupełnienia>"},
}


def uruchamiacz(kod=0, stdout=b"", stderr=b""):
    def uruchom(polecenie, **k):
        uruchom.wywolania.append((polecenie, k))
        return subprocess.CompletedProcess(polecenie, kod, stdout, stderr)
    uruchom.wywolania = []
    return uruchom


class OdczytPolecenia(unittest.TestCase):
    def test_poprawne_polecenie(self):
        polecenie = m.z_danych(dict(DANE))
        self.assertEqual(polecenie.model, "claude-test")
        self.assertEqual(polecenie.katalog, "/tmp/miejsce")
        self.assertEqual(polecenie.zmienne_biegu(), {"A": "1"})

    def test_wiersz_podmienia_wartosci_i_dopisuje_brakujace(self):
        polecenie = m.z_danych(dict(DANE))
        wiersz = polecenie.wiersz("pytanie", {"--model": "inny", "--fallback-model": "zapas"}, ("--output-format", "json"))
        self.assertEqual(wiersz[:3], [sys.executable, "-p", "pytanie"])
        self.assertEqual(wiersz[wiersz.index("--model") + 1], "inny")
        self.assertEqual(wiersz.count("--model"), 1)
        self.assertEqual(wiersz[wiersz.index("--fallback-model") + 1], "zapas")
        self.assertEqual(wiersz[-2:], ["--output-format", "json"])
        self.assertEqual(wiersz[wiersz.index("--setting-sources") + 1], "")

    def test_odrzuca_nakladke_i_flagi_kodu(self):
        for zmiana in ({"tryb": "nakladka"}, {"argumenty": DANE["argumenty"] + ["--output-format", "json"]},
                       {"argumenty": ["--model", "x"]}, {"program": "claude"},
                       {"argumenty": [a for a in DANE["argumenty"] if a != "--system-prompt-file"][:-1]}):
            with self.assertRaises(m.BladMiejsca, msg=zmiana):
                m.z_danych({**DANE, **zmiana})

    def test_brak_programu_wykonywalnego(self):
        with self.assertRaises(m.BladMiejsca):
            m.z_danych({**DANE, "program": "/nie/ma/programu"})


class PobranieMiejsca(unittest.TestCase):
    def test_wywoluje_danaco_code_cli_polecenie(self):
        uruchom = uruchamiacz(stdout=json.dumps(DANE).encode())
        polecenie = m.wczytaj(code_cli="/usr/local/sbin/danaco-code-cli", uruchom=uruchom)
        self.assertEqual(uruchom.wywolania[0][0], ["/usr/local/sbin/danaco-code-cli", "polecenie", "lex-pl/search-service"])
        self.assertEqual(polecenie.miejsce, "lex-pl/search-service")

    def test_bledy_pobrania(self):
        for uruchom in (uruchamiacz(kod=1, stderr=b"danaco-code-cli: miejsce niezlozone\n"),
                        uruchamiacz(stdout=b"nie json"),
                        uruchamiacz(stdout=b"[]")):
            with self.assertRaises(m.BladMiejsca):
                m.wczytaj(code_cli="/usr/local/sbin/danaco-code-cli", uruchom=uruchom)

    def test_brak_polecenia_i_czas(self):
        def brak(*a, **k):
            raise FileNotFoundError()

        def czas(*a, **k):
            raise subprocess.TimeoutExpired("x", 1)

        for uruchom in (brak, czas):
            with self.assertRaises(m.BladMiejsca):
                m.wczytaj(code_cli="/nie/ma", uruchom=uruchom)

    def test_zla_nazwa_miejsca(self):
        with self.assertRaises(m.BladMiejsca):
            m.wczytaj("../zle", uruchom=uruchamiacz())


if __name__ == "__main__":
    unittest.main(verbosity=1)

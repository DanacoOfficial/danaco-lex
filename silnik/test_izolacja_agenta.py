#!/usr/bin/env python3
"""Testy izolacji agentów trasy /szukaj: każdy agent ładuje wyłącznie własny zestaw (prompt, ustawienia),
bez warstwy serwera i bez sekretu usługi w środowisku CLI.

Uruchomienie: python3 test_izolacja_agenta.py
Testy jednostkowe działają bez CLI. Próba kontekstu na atrapie API (proba_kontekstu.py) biegnie tylko
po ustawieniu PROBA_KONTEKSTU=1, na serwerze z bwrap, Claude Code CLI i zarządzanym /etc/claude-code.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

KATALOG = os.path.dirname(os.path.abspath(__file__))
_TMP = tempfile.TemporaryDirectory()
PROFIL = os.path.join(_TMP.name, "konto@example.pl")
MCP = os.path.join(_TMP.name, "mcp.json")
SEKRET = "sekret-silnika-testowy"
AGENCI = ("danaco-lex", "e-kancelaria")


def _zaladuj():
    os.makedirs(PROFIL, exist_ok=True)
    with open(MCP, "w", encoding="utf-8") as f:
        f.write("{}")
    with open(os.path.join(PROFIL, "oauth-token"), "w", encoding="utf-8") as f:
        f.write("token-testowy")
    srodowisko = {
        "LEX_SILNIK_SEKRET": SEKRET, "LEX_SILNIK_PROFILE": PROFIL, "LEX_SILNIK_MCP": MCP,
        "LEX_SILNIK_KATALOG_PRACY": os.path.join(_TMP.name, "praca"),
        "LEX_SILNIK_KARENCJE": os.path.join(_TMP.name, "karencje.json"),
    }
    with mock.patch.dict(os.environ, srodowisko):
        sys.path.insert(0, KATALOG)
        spec = importlib.util.spec_from_file_location("serwer_izolacja", os.path.join(KATALOG, "serwer.py"))
        modul = importlib.util.module_from_spec(spec)
        with mock.patch("builtins.print"):
            spec.loader.exec_module(modul)
    return modul


S = _zaladuj()

KOPERTA = json.dumps({"result": json.dumps({
    "odpowiedz": [{"zdanie": "Termin przedawnienia wynosi sześć lat.", "kotwica": "art. 118 KC"}],
    "zapytania": [], "przepisy": [], "orzeczenia": [], "dalej": [], "brak_trafien": False}),
    "modelUsage": {"claude-sonnet-5": {}}})


def czytaj(sciezka: str) -> str:
    with open(sciezka, encoding="utf-8") as f:
        return f.read()


def bieg(dane: dict, piaskownica: str = "bwrap") -> tuple:
    """uruchom_cli z atrapą subprocess.run; zwraca (wynik, polecenie, środowisko) lub (wynik, None, None)."""
    zapis = {}

    def run(polecenie, *a, **k):
        zapis["polecenie"], zapis["env"] = polecenie, k.get("env")
        return subprocess.CompletedProcess(polecenie, 0, KOPERTA, "")

    with mock.patch.object(S.subprocess, "run", run), mock.patch.object(S, "PIASKOWNICA", piaskownica), \
            mock.patch.object(S, "BWRAP", sys.executable), \
            mock.patch.dict(os.environ, {"LEX_SILNIK_SEKRET": SEKRET}), mock.patch("builtins.print"):
        wynik = S.uruchom_cli(dane, wymuszony_profil=PROFIL)
    return wynik, zapis.get("polecenie"), zapis.get("env")


def wartosc(polecenie: list, przelacznik: str) -> str:
    return polecenie[polecenie.index(przelacznik) + 1]


def zamontowane(polecenie: list) -> list:
    """Źródła montowań --ro-bind/--bind poza korzeniem tylko do odczytu (bez --ro-bind-try katalogów CLI)."""
    return [polecenie[i + 1] for i, p in enumerate(polecenie) if p in ("--ro-bind", "--bind") and polecenie[i + 1] != "/"]


class ZestawyAgentow(unittest.TestCase):
    def test_zestawy_kompletne(self):
        self.assertEqual(sorted(S.ZESTAWY_AGENTOW), sorted(AGENCI))
        for nazwa, z in S.ZESTAWY_AGENTOW.items():
            self.assertTrue(os.path.isfile(z.prompt), nazwa)
            self.assertTrue(os.path.isfile(z.ustawienia), nazwa)
            self.assertTrue(os.path.isfile(os.path.join(z.katalog, "README.md")), nazwa)

    def test_ustawienia_wylaczaja_kontekst_fabryczny(self):
        for nazwa, z in S.ZESTAWY_AGENTOW.items():
            u = json.loads(czytaj(z.ustawienia))
            for klucz in ("disableBundledSkills", "disableClaudeAiConnectors", "disableWorkflows"):
                self.assertIs(u.get(klucz), True, f"{nazwa}: {klucz}")
            for klucz in ("autoMemoryEnabled", "includeGitInstructions", "attribution"):
                self.assertIs(u.get(klucz), False, f"{nazwa}: {klucz}")

    def test_prompt_e_kancelarii_na_start_bez_zmian_merytorycznych(self):
        self.assertEqual(czytaj(S.ZESTAWY_AGENTOW["e-kancelaria"].prompt),
                         czytaj(S.ZESTAWY_AGENTOW["danaco-lex"].prompt))

    def test_rozne_pliki_kazdego_agenta(self):
        a, b = S.ZESTAWY_AGENTOW["danaco-lex"], S.ZESTAWY_AGENTOW["e-kancelaria"]
        self.assertNotEqual(a.katalog, b.katalog)
        self.assertNotEqual(a.prompt, b.prompt)
        self.assertNotEqual(a.ustawienia, b.ustawienia)

    def test_wybor_zestawu(self):
        self.assertEqual(S.zestaw_agenta({}).nazwa, "danaco-lex")
        self.assertEqual(S.zestaw_agenta({"agent": ""}).nazwa, "danaco-lex")
        self.assertEqual(S.zestaw_agenta({"agent": "e-kancelaria"}).nazwa, "e-kancelaria")
        self.assertIsNone(S.zestaw_agenta({"agent": "czat"}))

    def test_petla_rozmowy_uzywa_promptu_danaco_lex(self):
        self.assertEqual(S.PROMPT, S.ZESTAWY_AGENTOW["danaco-lex"].prompt)


class PolecenieCli(unittest.TestCase):
    def test_kazdy_agent_laduje_wlasny_zestaw(self):
        for nazwa in AGENCI:
            wynik, polecenie, _ = bieg({"pytanie": "przedawnienie", "agent": nazwa})
            self.assertTrue(wynik["ok"], wynik)
            self.assertEqual(wynik["wynik"]["_meta"]["agent"], nazwa)
            z = S.ZESTAWY_AGENTOW[nazwa]
            self.assertEqual(wartosc(polecenie, "--system-prompt-file"), z.prompt)
            self.assertEqual(wartosc(polecenie, "--settings"), z.ustawienia)
            self.assertEqual(wartosc(polecenie, "--setting-sources"), "")
            self.assertEqual(wartosc(polecenie, "--tools"), "ToolSearch")
            self.assertEqual(wartosc(polecenie, "--permission-mode"), "dontAsk")
            self.assertIn("--strict-mcp-config", polecenie)
            self.assertEqual(wartosc(polecenie, "--mcp-config"), MCP)

    def test_zadanie_bez_pola_agent_to_danaco_lex(self):
        wynik, polecenie, _ = bieg({"pytanie": "przedawnienie"})
        self.assertEqual(wynik["wynik"]["_meta"]["agent"], "danaco-lex")
        self.assertEqual(wartosc(polecenie, "--system-prompt-file"), S.ZESTAWY_AGENTOW["danaco-lex"].prompt)

    def test_nieznany_agent_nie_uruchamia_cli(self):
        wynik, polecenie, _ = bieg({"pytanie": "przedawnienie", "agent": "obcy"})
        self.assertEqual(wynik["kod"], "nieznany_agent")
        self.assertIsNone(polecenie)

    def test_srodowisko_z_bialej_listy_bez_sekretu(self):
        _, _, env = bieg({"pytanie": "przedawnienie", "agent": "e-kancelaria"})
        self.assertNotIn("LEX_SILNIK_SEKRET", env)
        self.assertNotIn(SEKRET, env.values())
        self.assertFalse([k for k in env if k.startswith("LEX_")])
        for k, v in S.ZMIENNE_IZOLACJI_CLI.items():
            self.assertEqual(env.get(k), v, k)
        self.assertEqual(env.get("CLAUDE_CODE_OAUTH_TOKEN"), "token-testowy")

    def test_piaskownica_zaslania_warstwe_serwera(self):
        _, polecenie, _ = bieg({"pytanie": "przedawnienie", "agent": "e-kancelaria"})
        self.assertEqual(polecenie[0], sys.executable)
        ukryte = [polecenie[i + 1] for i, p in enumerate(polecenie) if p == "--tmpfs"]
        for sciezka in ("/etc/claude-code", "/danaco-server", "/tmp", "/var/lib"):
            if os.path.isdir(sciezka) and not os.path.islink(sciezka):
                self.assertIn(sciezka, ukryte)
        self.assertIn("--unshare-pid", polecenie)
        i = polecenie.index("--setenv")
        self.assertEqual(polecenie[i:i + 3], ["--setenv", "CLAUDE_CONFIG_DIR", S.KONFIGURACJA_CLI_W_PIASKOWNICY])
        self.assertEqual(polecenie[polecenie.index("--") + 1], "claude")

    def test_piaskownica_montuje_tylko_wlasny_zestaw(self):
        for nazwa in AGENCI:
            _, polecenie, _ = bieg({"pytanie": "przedawnienie", "agent": nazwa})
            montowania = zamontowane(polecenie)
            self.assertEqual(sorted(montowania), sorted([S.ZESTAWY_AGENTOW[nazwa].katalog, MCP]))
            inny = next(n for n in AGENCI if n != nazwa)
            self.assertNotIn(S.ZESTAWY_AGENTOW[inny].katalog, montowania)
            self.assertNotIn(KATALOG, montowania)
            self.assertNotIn(PROFIL, montowania)

    def test_brak_bwrap_odrzuca_bieg(self):
        with mock.patch.object(S, "BWRAP", "/nie/ma/bwrap"), mock.patch.object(S, "PIASKOWNICA", "bwrap"):
            with mock.patch.object(S.subprocess, "run") as run:
                wynik = S.uruchom_cli({"pytanie": "x", "agent": "e-kancelaria"}, wymuszony_profil=PROFIL)
        self.assertEqual(wynik["kod"], "brak_piaskownicy")
        run.assert_not_called()

    def test_bez_piaskownicy_polecenie_bez_owijki(self):
        _, polecenie, env = bieg({"pytanie": "x", "agent": "e-kancelaria"}, piaskownica="brak")
        self.assertEqual(polecenie[0], "claude")
        self.assertNotIn(SEKRET, env.values())


class TrasaSzukaj(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.serwer = S.ThreadingHTTPServer(("127.0.0.1", 0), S.Uchwyt)
        cls.adres = "http://127.0.0.1:%d" % cls.serwer.server_address[1]
        threading.Thread(target=cls.serwer.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.serwer.shutdown()

    def _post(self, cialo: dict):
        zadanie = urllib.request.Request(self.adres + "/szukaj", data=json.dumps(cialo).encode(), method="POST",
                                         headers={"X-Lex-Sekret": S.SEKRET, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(zadanie, timeout=10) as o:
                return o.status, json.loads(o.read())
        except urllib.error.HTTPError as blad:
            return blad.code, json.loads(blad.read())

    def test_nieznany_agent_400(self):
        with mock.patch.object(S, "uruchom_z_rotacja") as uruchom, mock.patch("builtins.print"):
            kod, tresc = self._post({"pytanie": "x", "agent": "obcy"})
        self.assertEqual(kod, 400)
        self.assertEqual(tresc["agenci"], sorted(AGENCI))
        uruchom.assert_not_called()

    def test_pole_agent_dociera_do_biegu(self):
        for cialo, oczekiwany in (({"pytanie": "x"}, None), ({"pytanie": "x", "agent": "e-kancelaria"}, "e-kancelaria")):
            with mock.patch.object(S, "uruchom_z_rotacja", return_value={"ok": True, "wynik": {}}) as uruchom, \
                    mock.patch("builtins.print"):
                kod, _ = self._post(cialo)
            self.assertEqual(kod, 200)
            self.assertEqual(uruchom.call_args[0][0].get("agent"), oczekiwany)

    def test_stan_podaje_zestawy(self):
        with mock.patch("builtins.print"), mock.patch.object(S, "_stan_mostu", return_value="sprawny"):
            with urllib.request.urlopen(self.adres + "/stan", timeout=10) as o:
                stan = json.loads(o.read())
        self.assertEqual(stan["agenci"], {n: True for n in AGENCI})
        self.assertIn("piaskownica", stan)


@unittest.skipUnless(os.environ.get("PROBA_KONTEKSTU") == "1", "próba kontekstu tylko przy PROBA_KONTEKSTU=1")
class ProbaKontekstu(unittest.TestCase):
    def test_brak_warstwy_serwera_i_sekretu_w_kontekscie(self):
        proces = subprocess.run([sys.executable, os.path.join(KATALOG, "proba_kontekstu.py"), "--json"],
                                capture_output=True, text=True, timeout=600)
        self.assertEqual(proces.returncode, 0, proces.stdout[-2000:] + proces.stderr[-2000:])
        raport = json.loads(proces.stdout)
        for r in raport["agenci"]:
            self.assertTrue(r["wlasny_prompt"], r)
            self.assertTrue(r["piaskownica"], r)
            self.assertEqual(r["obce_warstwy"], [], r)
            self.assertFalse(r["sekret_w_srodowisku_cli"], r)


if __name__ == "__main__":
    unittest.main(verbosity=1)

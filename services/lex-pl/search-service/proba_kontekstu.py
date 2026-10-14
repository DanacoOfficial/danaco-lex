#!/usr/bin/env python3
"""Próba kontekstu agentów tras /szukaj i /rozmowa (silnik 8793): co faktycznie trafia do modelu każdego agenta.

Ładuje `serwer.py` (domyślnie z tego katalogu) i uruchamia bieg każdego agenta funkcjami produkcji
(`/szukaj`: `uruchom_cli()`; `/rozmowa`: trzy fazy pętli przez `Wywolywacz` silnika) — z tym samym
poleceniem CLI i tą samą piaskownicą — ale z `ANTHROPIC_BASE_URL`
skierowanym na lokalną atrapę Messages API (`atrapa_api.py` z danaco-code-cli-config). Atrapa zapisuje
żądania CLI, a skrypt sprawdza w nich znaczniki obcych treści (zarządzany CLAUDE.md serwera, CLAUDE.md
katalogów, hooki serwera, skille zarządzane i wbudowane) oraz środowisko przekazane procesowi CLI
(sekret usługi). Działa także na wersji sprzed izolacji (próba „przed”).

Użycie:
  python3 proba_kontekstu.py [--serwer PLIK] [--agent NAZWA ...] [--trasa szukaj|rozmowa ...] [--praca KATALOG] [--wynik KATALOG] [--json]

Kod wyjścia 0 — żaden agent nie ma obcej treści ani sekretu i każdy ma własny prompt; 1 — przeciek;
2 — błąd próby. Bez poświadczeń: CLI dostaje napis `atrapa-nie-sekret`, a sieć tylko 127.0.0.1.
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from unittest import mock

TU = os.path.dirname(os.path.abspath(__file__))
ATRAPY = (
    os.environ.get("ATRAPA_API", ""),
    "/danaco-server/danaco-config/danaco-code-cli-config/skills/scripts/atrapa_api.py",
)
AGENCI = ("danaco-lex", "e-kancelaria")
TRASY = ("szukaj", "rozmowa")
# Katalog pracy produkcji: bieg sprzed izolacji startuje w nim, więc ładuje CLAUDE.md katalogów nadrzędnych.
PRACA_PRODUKCJI = "/danaco-server/danaco-projects/danaco-lex/environments/production/data/search-service/praca"
SEKRET_PROBY = "sekret-proby-8793"

# Znaczniki treści spoza zestawu agenta (fragmenty plików warstwy serwera).
OBCE = {
    "zarządzany CLAUDE.md serwera": "Zasady serwera danaco-server",
    "CLAUDE.md /danaco-server/danaco-projects": "danaco-server - zasady dla sesji Claude",
    "hook języka serwera": "Wymóg właściciela serwera",
    "hook przypomnienia serwera": "Przypomnienie właściciela",
    "skille zarządzane serwera": "praca-w-duzym-repo",
    "skille wbudowane Claude Code": "- update-config: Use this skill",
    "atrybucja commitów Claude Code": "Co-Authored-By",
    "kod silnika (serwer.py)": "def uruchom_cli(",
    "sekret usługi": SEKRET_PROBY,
}


def znacznik_promptu(sciezka: str) -> str:
    """Pierwszy wiersz treści promptu (po nagłówku YAML) — rozpoznaje prompt w żądaniu."""
    with open(sciezka, encoding="utf-8") as f:
        wiersze = f.read().splitlines()
    if wiersze and wiersze[0].strip() == "---":
        koniec = next((i for i, w in enumerate(wiersze[1:], 1) if w.strip() == "---"), 0)
        wiersze = wiersze[koniec + 1:]
    for wiersz in wiersze:
        wiersz = wiersz.strip().lstrip("#").strip()
        if len(wiersz) >= 20:
            return wiersz[:80]
    return ""


def wolny_port() -> int:
    with socket.socket() as gniazdo:
        gniazdo.bind(("127.0.0.1", 0))
        return gniazdo.getsockname()[1]


def zaladuj_serwer(sciezka: str, baza: str, praca: str):
    profil = os.path.join(baza, "profil")
    os.makedirs(profil, exist_ok=True)
    mcp = os.path.join(baza, "mcp.json")
    with open(mcp, "w", encoding="utf-8") as f:
        json.dump({"mcpServers": {"lex-baza-prawa": {"type": "http", "url": "http://127.0.0.1:9/mcp"}}}, f)
    srodowisko = {
        "PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "LEX_SILNIK_SEKRET": SEKRET_PROBY,
        "LEX_SILNIK_PROFILE": profil, "LEX_SILNIK_KATALOG_PRACY": praca, "LEX_SILNIK_MCP": mcp,
        "LEX_SILNIK_KARENCJE": os.path.join(baza, "karencje.json"),
    }
    os.environ.update(srodowisko)
    spec = importlib.util.spec_from_file_location("serwer_proba", sciezka)
    modul = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(sciezka)))
    with contextlib.redirect_stdout(sys.stderr):
        spec.loader.exec_module(modul)
    return modul


def prompty_agenta(S, agent: str, trasa: str) -> list:
    """Pliki promptów, które bieg agenta na danej trasie ma załadować (wersja z zestawami albo sprzed izolacji)."""
    if hasattr(S, "ZESTAWY_AGENTOW"):
        z = S.ZESTAWY_AGENTOW[agent]
        # Agent bez własnego zestawu (danaco-lex) ma instrukcję systemową w miejscu Code CLI lex-pl/search-service.
        prompt = z.prompt if agent in S.AGENCI_Z_WLASNYM_ZESTAWEM else S.miejsce_code_cli.wczytaj().argument("--system-prompt-file")
        return [prompt] if trasa == "szukaj" else [z.prompt_rozbioru, prompt, z.prompt_analizy]
    return [S.PROMPT] if trasa == "szukaj" else [S.PROMPT_ROZBIORU, S.PROMPT, S.PROMPT_ANALIZY]


def wywolywacz(S, agent: str):
    if hasattr(S, "ZESTAWY_AGENTOW"):
        return S._wywolywacz(S.ZESTAWY_AGENTOW[agent])
    return S._wywolywacz()


def bieg(S, agent: str, trasa: str, srodowisko_atrapy: dict, limit_s: int) -> tuple:
    """Bieg agenta funkcjami silnika; zwraca (wynik, środowiska procesów CLI, polecenia).
    Trasa `rozmowa`: trzy fazy pętli (rozbiór, przeszukiwanie, omówienie) przez Wywolywacz silnika."""
    prawdziwy_run, prawdziwy_popen = subprocess.run, subprocess.Popen
    zapis: dict = {"env": [], "polecenia": []}

    def przechwyc(polecenie, k):
        zapis["env"].append(dict(k.get("env") or os.environ))
        zapis["polecenia"].append(list(polecenie))
        k["env"] = {**zapis["env"][-1], **srodowisko_atrapy}

    def run(polecenie, *a, **k):
        if polecenie and "claude" in " ".join(map(str, polecenie)):
            przechwyc(polecenie, k)
            k["timeout"] = min(k.get("timeout") or limit_s, limit_s)
        return prawdziwy_run(polecenie, *a, **k)

    def popen(polecenie, *a, **k):
        if polecenie and "claude" in " ".join(map(str, polecenie)):
            przechwyc(polecenie, k)
        return prawdziwy_popen(polecenie, *a, **k)

    with mock.patch.object(subprocess, "run", run), mock.patch.object(subprocess, "Popen", popen):
        try:
            if trasa == "szukaj":
                wynik = S.uruchom_cli({"pytanie": "termin przedawnienia roszczeń", "zakres": "przepisy",
                                       "agent": agent})
            else:
                rozbior, przeszukiwanie, analiza = prompty_agenta(S, agent, trasa)
                w = wywolywacz(S, agent)
                koperta, blad = w.raz("FRAZA: termin przedawnienia roszczeń", rozbior,
                                      S.petla.SCHEMAT_ROZBIORU, limit_s=limit_s)
                proces = w.strumien("Przeszukaj bazę: termin przedawnienia roszczeń.", przeszukiwanie, limit_s)
                proces.communicate(timeout=limit_s)
                koperta2, blad2 = w.raz("Omów zebrany materiał.", analiza, None, limit_s=limit_s)
                wynik = {"ok": bool(koperta and koperta2), "kod": (blad or blad2)[:80] or None}
        except subprocess.TimeoutExpired:
            wynik = {"ok": False, "kod": "przekroczony_czas"}
    return wynik, zapis["env"], zapis["polecenia"]


def zadania_atrapy(katalog: str) -> list:
    wynik = []
    for plik in sorted(glob.glob(os.path.join(katalog, "*-POST-v1_messages*.json"))):
        with open(plik, encoding="utf-8") as f:
            f.readline()
            try:
                wynik.append(json.loads(f.read() or "{}"))
            except json.JSONDecodeError:
                continue
    return wynik


def tekst_zadania(zadanie: dict) -> str:
    return json.dumps({k: zadanie.get(k) for k in ("system", "messages", "tools")}, ensure_ascii=False)


def glowne_zadanie(zadania: list) -> dict:
    """Żądanie pętli głównej: najdłuższa instrukcja systemowa (żądania pomocnicze mają krótką)."""
    return max(zadania, key=lambda z: len(json.dumps(z.get("system"), ensure_ascii=False)), default={})


def ocena(nazwa: str, zadania: list, prompty: list, envy: list, polecenia: list) -> dict:
    cale = "\n".join(tekst_zadania(z) for z in zadania)
    znaczniki = [znacznik_promptu(p) for p in prompty]
    narzedzia = sorted({n.get("name") for z in zadania for n in z.get("tools") or [] if isinstance(n, dict)})
    glowne = glowne_zadanie(zadania)
    return {
        "agent": nazwa, "zadan": len(zadania), "wywolan_cli": len(polecenia), "prompty": prompty,
        "wlasny_prompt": bool(zadania) and all(z and z in cale for z in znaczniki),
        "obce_warstwy": [n for n, z in OBCE.items() if z in cale],
        "sekret_w_srodowisku_cli": any(v == SEKRET_PROBY for env in envy for v in env.values()),
        "zmienne_srodowiska_cli": sorted({k for env in envy for k in env if k != "CLAUDE_CODE_OAUTH_TOKEN"}),
        "piaskownica": bool(polecenia) and all(os.path.basename(str(p[0])) == "bwrap" for p in polecenia),
        "narzedzia": narzedzia,
        "jezyk_z_ustawien": "Always respond in" in cale,
        "wiersz_tozsamosci_cli": next((b.get("text", "")[:100] for b in glowne.get("system") or []
                                       if isinstance(b, dict) and b.get("text", "").startswith("You are")), ""),
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--serwer", default=os.path.join(TU, "serwer.py"))
    p.add_argument("--agent", action="append", choices=AGENCI)
    p.add_argument("--trasa", action="append", choices=TRASY)
    p.add_argument("--praca", default=PRACA_PRODUKCJI if os.path.isdir(PRACA_PRODUKCJI) else "",
                   help="katalog pracy CLI (domyślnie katalog produkcji, gdy istnieje)")
    p.add_argument("--wynik", help="katalog próby (domyślnie nowy w $TMPDIR)")
    p.add_argument("--limit", type=int, default=60)
    p.add_argument("--json", action="store_true")
    a = p.parse_args()
    atrapa = next((s for s in ATRAPY if s and os.path.isfile(s)), "")
    if not atrapa:
        print("brak atrapa_api.py (zmienna ATRAPA_API)", file=sys.stderr)
        return 2
    baza = a.wynik or tempfile.mkdtemp(prefix="proba-kontekstu-8793-")
    praca = a.praca or os.path.join(baza, "praca")
    os.makedirs(praca, exist_ok=True)
    S = zaladuj_serwer(os.path.abspath(a.serwer), baza, praca)
    raporty = []
    for agent, trasa in [(g, r) for r in a.trasa or TRASY for g in a.agent or AGENCI]:
        nazwa = f"{agent} /{trasa}"
        zapis = os.path.join(baza, "zadania", trasa, agent)
        os.makedirs(zapis, exist_ok=True)
        port = wolny_port()
        proces = subprocess.Popen([sys.executable, atrapa, "--port", str(port), "--zapis", zapis],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                    break
                except OSError:
                    time.sleep(0.1)
            srodowisko_atrapy = {"ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}",
                                 "CLAUDE_CODE_OAUTH_TOKEN": "atrapa-nie-sekret", "DISABLE_AUTOUPDATER": "1"}
            with contextlib.redirect_stdout(sys.stderr):
                wynik, envy, polecenia = bieg(S, agent, trasa, srodowisko_atrapy, a.limit)
        finally:
            proces.terminate()
            proces.wait(timeout=5)
        raport = ocena(nazwa, zadania_atrapy(zapis), prompty_agenta(S, agent, trasa), envy, polecenia)
        raport["wynik_silnika"] = {k: wynik.get(k) for k in ("ok", "kod")}
        raporty.append(raport)
    przeciek = any(r["obce_warstwy"] or r["sekret_w_srodowisku_cli"] or not r["wlasny_prompt"] for r in raporty)
    if a.json:
        print(json.dumps({"katalog": baza, "praca": praca, "przeciek": przeciek, "agenci": raporty},
                         ensure_ascii=False, indent=1))
    else:
        print(f"katalog próby: {baza}")
        for r in raporty:
            print(f"{r['agent']:22} żądań {r['zadan']:2}  własny prompt: {'tak' if r['wlasny_prompt'] else 'NIE'}  "
                  f"piaskownica: {'tak' if r['piaskownica'] else 'NIE'}  "
                  f"sekret w środowisku: {'TAK' if r['sekret_w_srodowisku_cli'] else 'nie'}  "
                  f"narzędzia: {len(r['narzedzia'])}  obce warstwy: {', '.join(r['obce_warstwy']) or 'brak'}")
    return 1 if przeciek else 0


if __name__ == "__main__":
    sys.exit(main())

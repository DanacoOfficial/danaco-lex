#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Danaco LEX — backend Asystenta AI (warstwa kliencka platformy danaco-lex).
Wzorzec Danaco Hub: headless Claude Code CLI (`claude -p`) uwierzytelniony
tokenem po stronie serwera (CLAUDE_CODE_OAUTH_TOKEN z `claude setup-token`),
połączony z bazą LEX przez serwer MCP LexAI Pro (Bearer DANACO_MCP_TOKEN).

Zasada Danaco Core: token NIGDY w kodzie front-endu — wyłącznie tutaj, w env.
Reglamentacja warstwy ogólnodostępnej: limit zapytań na IP/dobę + limit
długości odpowiedzi (użytkownik niezarejestrowany). Subskrypcja/kredyty i
pełny Danaco LexAI Pro — warstwa wyższa (poza tym prototypem).
© 2025–2026 Danaco Holding Group Sp. z o.o.
"""
from __future__ import annotations
import json, os, re, subprocess, tempfile, threading, time, datetime, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ---------- konfiguracja z env ----------
def _env(k, d=""): return os.environ.get(k, d)

PORT           = int(_env("ASYSTENT_PORT", "8771"))
ADRES          = _env("ASYSTENT_ADRES", "127.0.0.1")
CLAUDE_BIN     = _env("CLAUDE_BIN", "/danaco-server/danaco-services/code-cli/bin/claude-produkcja")
OAUTH_TOKEN    = _env("CLAUDE_CODE_OAUTH_TOKEN", "")
# Rotacja kont (07.10.2026): CLAUDE_CODE_OAUTH_TOKENY = tokeny po przecinku; przy limicie
# albo odmowie konta zapytanie przechodzi na kolejne konto.
TOKENY         = [t.strip() for t in _env("CLAUDE_CODE_OAUTH_TOKENY", "").split(",") if t.strip()] or ([OAUTH_TOKEN] if OAUTH_TOKEN else [])
MCP_TOKEN      = _env("DANACO_MCP_TOKEN", "")
MCP_URL        = _env("DANACO_MCP_URL", "http://127.0.0.1:8760/mcp")
MODEL          = _env("ASYSTENT_MODEL", "")            # np. claude-sonnet-4-5; puste = domyślny konta
CONFIG_DIR     = _env("ASYSTENT_CONFIG_DIR", "/danaco-server/danaco-projects/danaco-lex/environments/production/data/assistant/claude-config")
LIMIT_IP       = int(_env("ASYSTENT_LIMIT_IP", "3"))    # zapytań na IP/dobę (niezarejestrowany)
MAX_ZNAKOW     = int(_env("ASYSTENT_MAX_ZNAKOW", "900"))# limit długości odpowiedzi (niezarejestrowany)
MAX_PYTANIE    = int(_env("ASYSTENT_MAX_PYTANIE", "600"))
TIMEOUT        = int(_env("ASYSTENT_TIMEOUT", "150"))

NARZEDZIA = ",".join("mcp__lex__" + t for t in [
    "lex_szukaj", "lex_artykul", "lex_orzecznictwo", "lex_pakiet",
    "lex_wiernosc_cytatu", "lex_stan", "lex_prowenancja_orzeczenia", "lex_aktualnosc",
])

SYSTEM = (
    "Jesteś Asystentem Danaco LEX — udzielasz zwięzłych, rzeczowych odpowiedzi na pytania "
    "z zakresu prawa polskiego WYŁĄCZNIE na podstawie bazy Danaco LEX, którą przeszukujesz "
    "narzędziami MCP (lex_szukaj, lex_artykul, lex_orzecznictwo, lex_pakiet, lex_wiernosc_cytatu). "
    "ŻELAZNE ZASADY: (1) każde przywołanie przepisu i orzeczenia musi pochodzić z narzędzi i być "
    "opatrzone numerem ewidencyjnym DanacoLex oraz oznaczeniem (sygnatura / art.); nie cytuj z pamięci. "
    "(2) Jeżeli narzędzia nie potwierdzają tezy — napisz to wprost, nie zmyślaj. (3) Odpowiadaj po polsku, "
    "profesjonalnie, bez zbędnego wstępu; zwięźle. (4) Zakończ krótką listą źródeł (przepisy, sygnatury, DanacoLex). "
    "Nie udzielasz porady prawnej — dostarczasz zweryfikowaną informację prawną."
)

# ---------- reglamentacja (per IP / doba) ----------
_lock = threading.Lock()
_liczniki: dict[str, tuple[str, int]] = {}
def _dzis(): return datetime.date.today().isoformat()
def zuzyj(ip: str):
    with _lock:
        d, n = _liczniki.get(ip, ("", 0))
        if d != _dzis(): d, n = _dzis(), 0
        if n >= LIMIT_IP:
            return False, 0
        _liczniki[ip] = (_dzis(), n + 1)
        return True, LIMIT_IP - (n + 1)

# ---------- konfiguracja MCP (plik prywatny 0600, token z env) ----------
_MCP_CFG = None
def mcp_config_path():
    global _MCP_CFG
    if _MCP_CFG: return _MCP_CFG
    cfg = {"mcpServers": {"lex": {"type": "http", "url": MCP_URL,
                                  "headers": {"Authorization": f"Bearer {MCP_TOKEN}"}}}}
    fd, p = tempfile.mkstemp(prefix="lex-mcp-", suffix=".json"); os.close(fd)
    os.chmod(p, 0o600)
    with open(p, "w", encoding="utf-8") as f: json.dump(cfg, f)
    _MCP_CFG = p
    return p

def aktywny() -> bool:
    return bool(TOKENY and MCP_TOKEN and os.path.exists(CLAUDE_BIN))

# ---------- wywołanie modelu ----------
WZORCE_ZMIANY_KONTA = ("session limit", "usage limit", "weekly limit", "rate limit",
                       "failed to authenticate", "has been revoked", "disabled claude subscription",
                       "invalid api key", "not logged in", "oauth token has expired")
_kolejka_kont = iter(range(10**12))

def zapytaj_model(pytanie: str) -> dict:
    start = next(_kolejka_kont)
    wynik = {"ok": False, "powod": "Brak skonfigurowanego konta."}
    for i in range(len(TOKENY)):
        wynik = _zapytaj_kontem(pytanie, TOKENY[(start + i) % len(TOKENY)])
        if wynik.get("ok") or not wynik.pop("_zmien_konto", False):
            break
    wynik.pop("_zmien_konto", None)
    return wynik

def _zapytaj_kontem(pytanie: str, token: str) -> dict:
    env = dict(os.environ)
    env.pop("CLAUDE_CODE_OAUTH_TOKENY", None)
    env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    env["CLAUDE_CONFIG_DIR"] = CONFIG_DIR
    env.setdefault("HOME", "/danaco-server/danaco-projects/danaco-lex/environments/production/data/assistant")
    cmd = [CLAUDE_BIN, "-p", pytanie,
           "--output-format", "json",
           "--mcp-config", mcp_config_path(),
           "--allowedTools", NARZEDZIA,
           "--append-system-prompt", SYSTEM]
    if MODEL:
        cmd += ["--model", MODEL]
    try:
        r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return {"ok": False, "powod": "Przekroczono czas odpowiedzi modelu."}
    if r.returncode != 0 or '"is_error":true' in (r.stdout or "").replace(" ", ""):
        surowe = ((r.stdout or "") + (r.stderr or "")).lower()
        return {"ok": False, "powod": "Błąd wywołania modelu.", "_stderr": r.stderr[-500:],
                "_zmien_konto": any(w in surowe for w in WZORCE_ZMIANY_KONTA)}
    tekst = ""
    try:
        d = json.loads(r.stdout)
        tekst = d.get("result") or d.get("text") or ""
    except Exception:
        tekst = (r.stdout or "").strip()
    tekst = tekst.strip()
    if not tekst:
        return {"ok": False, "powod": "Model nie zwrócił treści."}
    obciete = False
    if len(tekst) > MAX_ZNAKOW:
        tekst = tekst[:MAX_ZNAKOW].rsplit(" ", 1)[0] + "…"
        obciete = True
    return {"ok": True, "odpowiedz": tekst, "obciete": obciete}

# ---------- HTTP ----------
class H(BaseHTTPRequestHandler):
    def _json(self, kod, obj):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)
    def _ip(self):
        return (self.headers.get("X-Forwarded-For", "") or self.client_address[0]).split(",")[0].strip()
    def do_GET(self):
        if self.path.rstrip("/") in ("/stan", "/api/asystent/stan"):
            return self._json(200, {"ok": True, "aktywny": aktywny(),
                                    "limit_ip": LIMIT_IP, "max_znakow": MAX_ZNAKOW,
                                    "wersja": "beta"})
        return self._json(404, {"ok": False, "powod": "Nieznana ścieżka."})
    def do_POST(self):
        if self.path.rstrip("/") not in ("/asystent", "/api/asystent"):
            return self._json(404, {"ok": False, "powod": "Nieznana ścieżka."})
        try:
            dl = int(self.headers.get("Content-Length", "0"))
            dane = json.loads(self.rfile.read(dl) or b"{}")
        except Exception:
            return self._json(400, {"ok": False, "powod": "Niepoprawne żądanie."})
        pytanie = (dane.get("pytanie") or "").strip()[:MAX_PYTANIE]
        if not pytanie:
            return self._json(400, {"ok": False, "powod": "Puste pytanie."})
        if not aktywny():
            return self._json(503, {"ok": False, "nieaktywny": True,
                "powod": "Asystent AI nie jest jeszcze aktywny na tym podglądzie (brak tokenu). "
                         "Dostępna makieta poglądowa."})
        ok, pozostalo = zuzyj(self._ip())
        if not ok:
            return self._json(429, {"ok": False, "limit": True,
                "powod": f"Wykorzystano dzienny limit {LIMIT_IP} zapytań AI dla tego adresu. "
                         "Zarejestruj się, aby korzystać z asystenta w ramach wersji beta."})
        wynik = zapytaj_model(pytanie)
        wynik["pozostalo_zapytan"] = pozostalo
        wynik["wersja"] = "beta"
        wynik.pop("_stderr", None)
        return self._json(200 if wynik.get("ok") else 502, wynik)
    def log_message(self, *a): pass

def main():
    print(f"[danaco-lex-asystent] start {ADRES}:{PORT} · aktywny={aktywny()} · "
          f"limit_ip={LIMIT_IP} · max_znakow={MAX_ZNAKOW}", flush=True)
    ThreadingHTTPServer((ADRES, PORT), H).serve_forever()

if __name__ == "__main__":
    main()

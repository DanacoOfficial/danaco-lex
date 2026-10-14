#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Danaco LEX — backend kont i reglamentacji (warstwa dostępu platformy).
Rejestracja/logowanie (SQLite, hasła scrypt), sesje w ciasteczku HttpOnly,
7-dniowy trial, subskrypcja, twardy limit wyszukań na IP/dobę dla
niezalogowanych. Zasada Danaco Core: sekrety i logika po stronie serwera.
Minimalizacja danych (RODO) — magazyn testowy wersji próbnej.
© 2025–2026 Danaco Holding Group Sp. z o.o.
"""
from __future__ import annotations
import json, os, re, sqlite3, hashlib, hmac, secrets, time, datetime, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def _env(k, d=""): return os.environ.get(k, d)
PORT       = int(_env("KONTA_PORT", "8772"))
ADRES      = _env("KONTA_ADRES", "127.0.0.1")
DB         = _env("KONTA_DB", "/var/lib/danaco-lex-konta/konta-backend.db")
LIMIT_IP   = int(_env("KONTA_LIMIT_IP", "3"))
TRIAL_DNI  = int(_env("KONTA_TRIAL_DNI", "7"))
SESJA_DNI  = int(_env("KONTA_SESJA_DNI", "14"))
SECURE     = _env("KONTA_SECURE", "1") == "1"

_lock = threading.Lock()

def polacz():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA busy_timeout=20000")
    return c

def init_db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = polacz()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS uzytkownicy(
      id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, haslo TEXT NOT NULL,
      imie TEXT, typ TEXT, utworzono TEXT, trial_do TEXT, subskrypcja TEXT, aktywny INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS sesje(
      token TEXT PRIMARY KEY, uzytkownik_id INTEGER, wygasa TEXT);
    CREATE TABLE IF NOT EXISTS limity(
      ip TEXT, dzien TEXT, licznik INTEGER, PRIMARY KEY(ip,dzien));
    """)
    c.commit(); c.close()

# ---------- hasła ----------
def hasuj(haslo: str) -> str:
    sol = secrets.token_bytes(16)
    h = hashlib.scrypt(haslo.encode(), salt=sol, n=16384, r=8, p=1, dklen=32)
    return "scrypt$" + sol.hex() + "$" + h.hex()
def sprawdz_haslo(haslo: str, zapis: str) -> bool:
    try:
        _, sol_hex, h_hex = zapis.split("$")
        h = hashlib.scrypt(haslo.encode(), salt=bytes.fromhex(sol_hex), n=16384, r=8, p=1, dklen=32)
        return hmac.compare_digest(h.hex(), h_hex)
    except Exception:
        return False

def dzis(): return datetime.date.today().isoformat()
def teraz(): return datetime.datetime.utcnow()

# ---------- sesje / konto ----------
def utworz_sesje(uid: int) -> str:
    tok = secrets.token_urlsafe(32)
    wyg = (teraz() + datetime.timedelta(days=SESJA_DNI)).isoformat()
    c = polacz(); c.execute("INSERT INTO sesje(token,uzytkownik_id,wygasa) VALUES(?,?,?)", (tok, uid, wyg)); c.commit(); c.close()
    return tok

def konto_z_tokenu(tok: str):
    if not tok: return None
    c = polacz()
    r = c.execute("SELECT s.wygasa,u.* FROM sesje s JOIN uzytkownicy u ON u.id=s.uzytkownik_id WHERE s.token=? AND u.aktywny=1", (tok,)).fetchone()
    c.close()
    if not r: return None
    if r["wygasa"] < teraz().isoformat(): return None
    trial_do = r["trial_do"]
    trial_dni = 0
    if trial_do:
        d = (datetime.date.fromisoformat(trial_do[:10]) - datetime.date.today()).days
        trial_dni = max(0, d)
    sub = r["subskrypcja"] or ""
    return {"email": r["email"], "imie": r["imie"], "typ": r["typ"],
            "trial_dni": trial_dni, "subskrybent": bool(sub) or trial_dni > 0,
            "subskrypcja": sub, "pelny_dostep": bool(sub) or trial_dni > 0}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")

class H(BaseHTTPRequestHandler):
    def _ip(self): return (self.headers.get("X-Forwarded-For","") or self.client_address[0]).split(",")[0].strip()
    def _cookie(self, nazwa):
        for kawalek in (self.headers.get("Cookie","") or "").split(";"):
            if "=" in kawalek:
                k,v = kawalek.strip().split("=",1)
                if k == nazwa: return v
        return ""
    def _json(self, kod, obj, cookie=None):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(kod)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control","no-store")
        if cookie is not None:
            atryb = "danaco_sesja=%s; HttpOnly; SameSite=Lax; Path=/; Max-Age=%d" % (cookie, SESJA_DNI*86400)
            if SECURE: atryb += "; Secure"
            if cookie == "": atryb = "danaco_sesja=; HttpOnly; Path=/; Max-Age=0"
            self.send_header("Set-Cookie", atryb)
        self.end_headers(); self.wfile.write(b)
    def _body(self):
        try: return json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))) or b"{}")
        except Exception: return {}

    def do_GET(self):
        p = self.path.rstrip("/")
        if p in ("/api/konto/stan","/api/konto"):
            k = konto_z_tokenu(self._cookie("danaco_sesja"))
            return self._json(200, {"zalogowany": bool(k), "konto": k})
        return self._json(404, {"ok": False})

    def do_POST(self):
        p = self.path.rstrip("/"); d = self._body()
        if p == "/api/konto/rejestracja":
            email = (d.get("email") or "").strip().lower()
            haslo = d.get("haslo") or ""
            imie  = (d.get("imie") or "").strip()[:120]
            typ   = (d.get("typ") or "prawnik")[:60]
            if not EMAIL_RE.match(email): return self._json(400, {"ok": False, "powod": "Podaj prawidłowy adres e-mail."})
            if len(haslo) < 8: return self._json(400, {"ok": False, "powod": "Hasło musi mieć co najmniej 8 znaków."})
            trial_do = (datetime.date.today() + datetime.timedelta(days=TRIAL_DNI)).isoformat()
            with _lock:
                c = polacz()
                if c.execute("SELECT 1 FROM uzytkownicy WHERE email=?", (email,)).fetchone():
                    c.close(); return self._json(409, {"ok": False, "powod": "Konto z tym adresem już istnieje. Zaloguj się."})
                cur = c.execute("INSERT INTO uzytkownicy(email,haslo,imie,typ,utworzono,trial_do,subskrypcja) VALUES(?,?,?,?,?,?,'')",
                                (email, hasuj(haslo), imie, typ, teraz().isoformat(), trial_do))
                uid = cur.lastrowid; c.commit(); c.close()
            tok = utworz_sesje(uid)
            return self._json(200, {"ok": True, "konto": konto_z_tokenu(tok)}, cookie=tok)
        if p == "/api/konto/logowanie":
            email = (d.get("email") or "").strip().lower(); haslo = d.get("haslo") or ""
            c = polacz(); r = c.execute("SELECT * FROM uzytkownicy WHERE email=? AND aktywny=1", (email,)).fetchone(); c.close()
            if not r or not sprawdz_haslo(haslo, r["haslo"]):
                return self._json(401, {"ok": False, "powod": "Nieprawidłowy e-mail lub hasło."})
            tok = utworz_sesje(r["id"])
            return self._json(200, {"ok": True, "konto": konto_z_tokenu(tok)}, cookie=tok)
        if p == "/api/konto/wyloguj":
            tok = self._cookie("danaco_sesja")
            if tok:
                c = polacz(); c.execute("DELETE FROM sesje WHERE token=?", (tok,)); c.commit(); c.close()
            return self._json(200, {"ok": True}, cookie="")
        if p == "/api/limit/szukaj":
            # zalogowani (trial/subskrypcja) — bez limitu
            k = konto_z_tokenu(self._cookie("danaco_sesja"))
            if k and k.get("pelny_dostep"):
                return self._json(200, {"ok": True, "bez_limitu": True})
            ip = self._ip()
            with _lock:
                c = polacz()
                row = c.execute("SELECT licznik FROM limity WHERE ip=? AND dzien=?", (ip, dzis())).fetchone()
                n = row["licznik"] if row else 0
                if n >= LIMIT_IP:
                    c.close(); return self._json(200, {"ok": False, "limit": True, "pozostalo": 0, "limit_dobowy": LIMIT_IP})
                c.execute("INSERT INTO limity(ip,dzien,licznik) VALUES(?,?,1) ON CONFLICT(ip,dzien) DO UPDATE SET licznik=licznik+1", (ip, dzis()))
                c.commit(); c.close()
            return self._json(200, {"ok": True, "pozostalo": LIMIT_IP - (n+1), "limit_dobowy": LIMIT_IP})
        return self._json(404, {"ok": False})
    def log_message(self, *a): pass

def main():
    init_db()
    print(f"[danaco-lex-konta] {ADRES}:{PORT} · limit_ip={LIMIT_IP} · trial={TRIAL_DNI}d · db={DB}", flush=True)
    ThreadingHTTPServer((ADRES, PORT), H).serve_forever()

if __name__ == "__main__":
    main()

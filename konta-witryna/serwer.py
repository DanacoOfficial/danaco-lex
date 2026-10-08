#!/usr/bin/env python3
"""Usluga kont danaco-lex.pl: rejestracja linkiem, sesje, okres bezplatny,
kredyty, subskrypcje, zapisane, historia biegow, poczta serwisowa.
Stoi na danaco-server, nasluch tylko na 127.0.0.1 (za witryna), sekret w X-Lex-Sekret.
O dostepie rozstrzyga wylacznie bramka_dostepu po stronie serwera.
"""

import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import smtplib
import sqlite3
import ssl
import threading
import time
import uuid
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KATALOG = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, KATALOG)
import szablony  # noqa: E402

ADRES = os.environ.get("LEX_KONTA_ADRES", "127.0.0.1")
PORT = int(os.environ.get("LEX_KONTA_PORT", "8794"))
SEKRET = os.environ.get("LEX_KONTA_SEKRET", "")
BAZA = os.environ.get("LEX_KONTA_BAZA", "/var/lib/danaco-lex-konta/konta.db")
WITRYNA = os.environ.get("LEX_KONTA_WITRYNA", "https://danaco-lex.pl")

OKRES_PROBNY_DNI = int(os.environ.get("LEX_KONTA_PROBNY_DNI", "7"))
KREDYTY_PROBNE = int(os.environ.get("LEX_KONTA_KREDYTY_PROBNE", "20"))
KREDYTY_PRO = int(os.environ.get("LEX_KONTA_KREDYTY_PRO", "200"))
SESJA_DNI = int(os.environ.get("LEX_KONTA_SESJA_DNI", "30"))
LINK_REJESTRACJA_S = 24 * 3600
LINK_LOGOWANIE_S = 30 * 60
LIMIT_LINKOW_NA_ADRES_H = int(os.environ.get("LEX_KONTA_LIMIT_LINKOW", "4"))
LIMIT_LINKOW_NA_IP_H = int(os.environ.get("LEX_KONTA_LIMIT_LINKOW_IP", "12"))

SMTP_HOST = os.environ.get("LEX_KONTA_SMTP_HOST", "127.0.0.1")
SMTP_PORT = int(os.environ.get("LEX_KONTA_SMTP_PORT", "587"))
SMTP_UZYTKOWNIK = os.environ.get("LEX_KONTA_SMTP_UZYTKOWNIK", "noreply@danaco-lex.pl")
SMTP_HASLO = os.environ.get("LEX_KONTA_SMTP_HASLO", "")
SMTP_NADAWCA = os.environ.get("LEX_KONTA_SMTP_NADAWCA", "noreply@danaco-lex.pl")
POCZTA_PROBY = 5
POCZTA_PRZERWY_S = (60, 300, 900, 3600, 7200)

_zamek = threading.RLock()


# baza
def polacz() -> sqlite3.Connection:
    c = sqlite3.connect(BAZA, timeout=30, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA busy_timeout=20000")
    c.execute("PRAGMA foreign_keys=ON")
    return c


SCHEMAT = """
CREATE TABLE IF NOT EXISTS uzytkownicy (
  id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, utworzono TEXT NOT NULL,
  potwierdzono TEXT, probny_do TEXT, rola TEXT NOT NULL DEFAULT 'uzytkownik',
  stan_poczty TEXT NOT NULL DEFAULT 'ok', ostatnie_logowanie TEXT, usunieto TEXT,
  zgoda_regulamin TEXT, zrodlo TEXT);
CREATE TABLE IF NOT EXISTS linki_magiczne (
  id TEXT PRIMARY KEY, skrot_tokenu TEXT UNIQUE NOT NULL, email TEXT NOT NULL,
  cel TEXT NOT NULL, metadane TEXT, wygasa TEXT NOT NULL, utworzono TEXT NOT NULL, uzyto TEXT);
CREATE TABLE IF NOT EXISTS sesje (
  id TEXT PRIMARY KEY, skrot_tokenu TEXT UNIQUE NOT NULL, uzytkownik_id TEXT NOT NULL,
  utworzono TEXT NOT NULL, wygasa TEXT NOT NULL, uzyto_ostatnio TEXT, agent TEXT,
  FOREIGN KEY(uzytkownik_id) REFERENCES uzytkownicy(id));
CREATE TABLE IF NOT EXISTS subskrypcje (
  id TEXT PRIMARY KEY, uzytkownik_id TEXT NOT NULL, stan TEXT NOT NULL,
  okres_od TEXT, okres_do TEXT, stripe_klient TEXT, stripe_subskrypcja TEXT UNIQUE,
  anulowana_na_koniec INTEGER NOT NULL DEFAULT 0, utworzono TEXT NOT NULL, zaktualizowano TEXT NOT NULL,
  FOREIGN KEY(uzytkownik_id) REFERENCES uzytkownicy(id));
CREATE TABLE IF NOT EXISTS kredyty_okres (
  id TEXT PRIMARY KEY, uzytkownik_id TEXT NOT NULL, okres_od TEXT NOT NULL, okres_do TEXT NOT NULL,
  przydzial INTEGER NOT NULL, zuzyto INTEGER NOT NULL DEFAULT 0, rodzaj TEXT NOT NULL,
  FOREIGN KEY(uzytkownik_id) REFERENCES uzytkownicy(id));
CREATE TABLE IF NOT EXISTS kredyty_zdarzenia (
  id TEXT PRIMARY KEY, uzytkownik_id TEXT NOT NULL, zmiana INTEGER NOT NULL, powod TEXT NOT NULL,
  bieg_id TEXT, utworzono TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS platnosci (
  id TEXT PRIMARY KEY, uzytkownik_id TEXT NOT NULL, stripe_id TEXT UNIQUE, rodzaj TEXT NOT NULL,
  kwota_grosze INTEGER, waluta TEXT, stan TEXT NOT NULL, faktura_url TEXT, utworzono TEXT NOT NULL, surowe TEXT);
CREATE TABLE IF NOT EXISTS zapisane (
  id TEXT PRIMARY KEY, uzytkownik_id TEXT NOT NULL, rodzaj TEXT NOT NULL, klucz TEXT NOT NULL,
  tytul TEXT, dane TEXT, utworzono TEXT NOT NULL, UNIQUE(uzytkownik_id, rodzaj, klucz));
CREATE TABLE IF NOT EXISTS biegi_wyszukiwarki (
  id TEXT PRIMARY KEY, uzytkownik_id TEXT NOT NULL, pytanie TEXT NOT NULL, zakres TEXT,
  kontekst TEXT, wynik TEXT, ok INTEGER NOT NULL, kod TEXT, czas_ms INTEGER, konto TEXT,
  kredyt INTEGER NOT NULL DEFAULT 0, utworzono TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS biegi_uz ON biegi_wyszukiwarki(uzytkownik_id, utworzono);
CREATE TABLE IF NOT EXISTS limity_zadan (klucz TEXT PRIMARY KEY, okno_od TEXT NOT NULL, licznik INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS poczta_kolejka (
  id TEXT PRIMARY KEY, adres TEXT NOT NULL, szablon TEXT NOT NULL, dane TEXT NOT NULL,
  proby INTEGER NOT NULL DEFAULT 0, stan TEXT NOT NULL DEFAULT 'oczekuje', nastepna_proba TEXT NOT NULL,
  utworzono TEXT NOT NULL, ostatni_blad TEXT);
CREATE TABLE IF NOT EXISTS poczta_log (
  id TEXT PRIMARY KEY, adres TEXT NOT NULL, szablon TEXT NOT NULL, wynik TEXT NOT NULL,
  utworzono TEXT NOT NULL, kolejka_id TEXT);
CREATE TABLE IF NOT EXISTS dziennik (
  id INTEGER PRIMARY KEY AUTOINCREMENT, kiedy TEXT NOT NULL, rodzaj TEXT NOT NULL,
  uzytkownik_id TEXT, szczegoly TEXT);
CREATE TABLE IF NOT EXISTS pobrania_pdf (
  id TEXT PRIMARY KEY, uzytkownik_id TEXT NOT NULL, klucz TEXT NOT NULL, rodzaj TEXT NOT NULL,
  utworzono TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS pobrania_uz ON pobrania_pdf(uzytkownik_id, utworzono);
"""


def przygotuj_baze() -> None:
    os.makedirs(os.path.dirname(BAZA), exist_ok=True)
    c = polacz()
    with c:
        c.executescript(SCHEMAT)
    c.close()


# narzedzia
def teraz() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso(t: dt.datetime) -> str:
    return t.replace(microsecond=0).isoformat()


def z_iso(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    return dt.datetime.fromisoformat(s)


def skrot(tekst: str) -> str:
    return hashlib.sha256(tekst.encode()).hexdigest()


def nowy_token() -> str:
    return secrets.token_urlsafe(32)


def nowe_id() -> str:
    return uuid.uuid4().hex


def zapisz_dziennik(c: sqlite3.Connection, rodzaj: str, uzytkownik_id: str | None = None, **szczegoly) -> None:
    c.execute("INSERT INTO dziennik(kiedy, rodzaj, uzytkownik_id, szczegoly) VALUES (?,?,?,?)",
              (iso(teraz()), rodzaj, uzytkownik_id, json.dumps(szczegoly, ensure_ascii=False) if szczegoly else None))


def poprawny_email(s: str) -> bool:
    if not s or len(s) > 254 or "@" not in s:
        return False
    lokalna, _, domena = s.rpartition("@")
    return bool(lokalna) and "." in domena and " " not in s and not domena.startswith(".")


def za_duzo(c: sqlite3.Connection, klucz: str, limit: int, okno_s: int = 3600) -> bool:
    t = teraz()
    w = c.execute("SELECT okno_od, licznik FROM limity_zadan WHERE klucz=?", (klucz,)).fetchone()
    if w and (t - z_iso(w["okno_od"])).total_seconds() < okno_s:
        if w["licznik"] >= limit:
            return True
        c.execute("UPDATE limity_zadan SET licznik=licznik+1 WHERE klucz=?", (klucz,))
        return False
    c.execute("INSERT OR REPLACE INTO limity_zadan(klucz, okno_od, licznik) VALUES (?,?,1)", (klucz, iso(t)))
    return False


class BladZadania(Exception):
    def __init__(self, status: int, kod: str, opis: str = ""):
        super().__init__(kod)
        self.status, self.kod, self.opis = status, kod, opis


# poczta
def zakolejkuj_list(c: sqlite3.Connection, adres: str, szablon: str, dane: dict) -> str:
    kid = nowe_id()
    c.execute("INSERT INTO poczta_kolejka(id, adres, szablon, dane, nastepna_proba, utworzono) VALUES (?,?,?,?,?,?)",
              (kid, adres, szablon, json.dumps(dane, ensure_ascii=False), iso(teraz()), iso(teraz())))
    return kid


def wyslij_smtp(adres: str, szablon: str, dane: dict) -> None:
    tresc = szablony.zbuduj(szablon, dane)
    msg = EmailMessage()
    msg["From"] = formataddr((szablony.NADAWCA_NAZWA, SMTP_NADAWCA))
    msg["To"] = adres
    msg["Subject"] = tresc["temat"]
    msg["Message-ID"] = make_msgid(domain=SMTP_NADAWCA.split("@")[-1])
    msg["List-Unsubscribe"] = f"<{WITRYNA}/panel>"
    msg["Auto-Submitted"] = "auto-generated"
    msg.set_content(tresc["tekst"])
    msg.add_alternative(tresc["html"], subtype="html")
    # Serwer poczty stoi na tym samym hoscie; polaczenie nie opuszcza petli
    # zwrotnej, a certyfikat jest wystawiony na nazwe publiczna, nie 127.0.0.1.
    ctx = ssl.create_default_context()
    if SMTP_HOST in ("127.0.0.1", "localhost", "::1"):
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as s:
        s.ehlo()
        s.starttls(context=ctx)
        s.ehlo()
        s.login(SMTP_UZYTKOWNIK, SMTP_HASLO)
        s.send_message(msg)


def _obsluz_kolejke() -> None:
    c = polacz()
    try:
        t = teraz()
        wiersze = c.execute("SELECT * FROM poczta_kolejka WHERE stan='oczekuje' AND nastepna_proba<=? ORDER BY utworzono LIMIT 20",
                            (iso(t),)).fetchall()
        for w in wiersze:
            dane = json.loads(w["dane"])
            try:
                wyslij_smtp(w["adres"], w["szablon"], dane)
                with c:
                    c.execute("UPDATE poczta_kolejka SET stan='wyslano', proby=proby+1 WHERE id=?", (w["id"],))
                    c.execute("INSERT INTO poczta_log(id, adres, szablon, wynik, utworzono, kolejka_id) VALUES (?,?,?,?,?,?)",
                              (nowe_id(), w["adres"], w["szablon"], "wyslano", iso(teraz()), w["id"]))
            except smtplib.SMTPRecipientsRefused as b:
                with c:
                    c.execute("UPDATE poczta_kolejka SET stan='porzucono', proby=proby+1, ostatni_blad=? WHERE id=?",
                              (str(b)[:300], w["id"]))
                    c.execute("UPDATE uzytkownicy SET stan_poczty='niedostarczalny' WHERE email=?", (w["adres"],))
                    c.execute("INSERT INTO poczta_log(id, adres, szablon, wynik, utworzono, kolejka_id) VALUES (?,?,?,?,?,?)",
                              (nowe_id(), w["adres"], w["szablon"], "odrzucony_adres", iso(teraz()), w["id"]))
            except Exception as b:  # noqa: BLE001 — kazdy blad transportu to ponowienie
                proby = w["proby"] + 1
                if proby >= POCZTA_PROBY:
                    stan, kiedy = "porzucono", iso(teraz())
                else:
                    stan = "oczekuje"
                    kiedy = iso(teraz() + dt.timedelta(seconds=POCZTA_PRZERWY_S[min(proby, len(POCZTA_PRZERWY_S)) - 1]))
                with c:
                    c.execute("UPDATE poczta_kolejka SET stan=?, proby=?, nastepna_proba=?, ostatni_blad=? WHERE id=?",
                              (stan, proby, kiedy, str(b)[:300], w["id"]))
                    if stan == "porzucono":
                        c.execute("INSERT INTO poczta_log(id, adres, szablon, wynik, utworzono, kolejka_id) VALUES (?,?,?,?,?,?)",
                                  (nowe_id(), w["adres"], w["szablon"], "porzucono", iso(teraz()), w["id"]))
                        zapisz_dziennik(c, "poczta_porzucona", None, adres=w["adres"], szablon=w["szablon"], blad=str(b)[:200])
    finally:
        c.close()


def watek_poczty() -> None:
    while True:
        try:
            _obsluz_kolejke()
        except Exception as b:  # noqa: BLE001
            print("kolejka poczty:", b, flush=True)
        time.sleep(15)


# okres i kredyty
def okres_biezacy(c: sqlite3.Connection, u: sqlite3.Row) -> sqlite3.Row | None:
    t = iso(teraz())
    return c.execute("SELECT * FROM kredyty_okres WHERE uzytkownik_id=? AND okres_od<=? AND okres_do>? ORDER BY okres_od DESC LIMIT 1",
                     (u["id"], t, t)).fetchone()


def subskrypcja_aktywna(c: sqlite3.Connection, uid: str) -> sqlite3.Row | None:
    t = iso(teraz())
    return c.execute("SELECT * FROM subskrypcje WHERE uzytkownik_id=? AND stan IN ('aktywna','zalegla') AND okres_do>? ORDER BY okres_do DESC LIMIT 1",
                     (uid, t)).fetchone()


def zapewnij_okres_pro(c: sqlite3.Connection, u: sqlite3.Row, sub: sqlite3.Row) -> sqlite3.Row:
    """Kazdy oplacony okres subskrypcji ma jeden przydzial kredytow."""
    w = c.execute("SELECT * FROM kredyty_okres WHERE uzytkownik_id=? AND rodzaj='pro' AND okres_od=?",
                  (u["id"], sub["okres_od"] or "")).fetchone()
    if w:
        return w
    # Webhook potrafi przyslac subskrypcje bez dat okresu; bez tego zabezpieczenia
    # INSERT padalby na NOT NULL i kazde /sesja tego uzytkownika konczyloby sie 500.
    od = sub["okres_od"] or iso(teraz())
    do = sub["okres_do"] or iso(teraz() + dt.timedelta(days=31))
    c.execute("INSERT INTO kredyty_okres(id, uzytkownik_id, okres_od, okres_do, przydzial, rodzaj) VALUES (?,?,?,?,?,?)",
              (nowe_id(), u["id"], od, do, KREDYTY_PRO, "pro"))
    return c.execute("SELECT * FROM kredyty_okres WHERE uzytkownik_id=? AND rodzaj='pro' AND okres_od=?",
                     (u["id"], od)).fetchone()


def bramka_dostepu(c: sqlite3.Connection, u: sqlite3.Row) -> dict:
    """Jedyne miejsce, ktore rozstrzyga, co uzytkownik moze."""
    t = teraz()
    sub = subskrypcja_aktywna(c, u["id"])
    if sub:
        okres = zapewnij_okres_pro(c, u, sub)
        return {"stan": "pro", "repozytorium": True, "wyszukiwarka": okres["zuzyto"] < okres["przydzial"],
                "okres_do": sub["okres_do"], "anulowana_na_koniec": bool(sub["anulowana_na_koniec"]),
                "kredyty": {"przydzial": okres["przydzial"], "zuzyto": okres["zuzyto"], "okres_do": okres["okres_do"]}}
    probny_do = z_iso(u["probny_do"])
    if probny_do and probny_do > t:
        okres = c.execute("SELECT * FROM kredyty_okres WHERE uzytkownik_id=? AND rodzaj='probny'", (u["id"],)).fetchone()
        return {"stan": "probny", "repozytorium": True, "wyszukiwarka": bool(okres) and okres["zuzyto"] < okres["przydzial"],
                "okres_do": u["probny_do"], "dni_pozostale": max(0, (probny_do - t).days),
                "kredyty": {"przydzial": okres["przydzial"] if okres else 0, "zuzyto": okres["zuzyto"] if okres else 0,
                            "okres_do": u["probny_do"]}}
    return {"stan": "wygasly", "repozytorium": False, "wyszukiwarka": False, "okres_do": u["probny_do"],
            "kredyty": {"przydzial": 0, "zuzyto": 0, "okres_do": None}}


def odejmij_kredyt(c: sqlite3.Connection, u: sqlite3.Row, bieg_id: str) -> bool:
    d = bramka_dostepu(c, u)
    if not d["wyszukiwarka"]:
        return False
    rodzaj = "pro" if d["stan"] == "pro" else "probny"
    if rodzaj == "pro":
        sub = subskrypcja_aktywna(c, u["id"])
        okres = zapewnij_okres_pro(c, u, sub)
        n = c.execute("UPDATE kredyty_okres SET zuzyto=zuzyto+1 WHERE id=? AND zuzyto<przydzial", (okres["id"],)).rowcount
    else:
        n = c.execute("UPDATE kredyty_okres SET zuzyto=zuzyto+1 WHERE uzytkownik_id=? AND rodzaj='probny' AND zuzyto<przydzial",
                      (u["id"],)).rowcount
    if n != 1:
        return False
    c.execute("INSERT INTO kredyty_zdarzenia(id, uzytkownik_id, zmiana, powod, bieg_id, utworzono) VALUES (?,?,?,?,?,?)",
              (nowe_id(), u["id"], -1, "bieg_wyszukiwarki", bieg_id, iso(teraz())))
    d2 = bramka_dostepu(c, u)
    if not d2["wyszukiwarka"]:
        zakolejkuj_list(c, u["email"], "kredyty_wyczerpane", {"data": (d2["kredyty"]["okres_do"] or "")[:10]})
    return True


# sesje
def uzytkownik_z_sesji(c: sqlite3.Connection, token: str | None) -> tuple[sqlite3.Row | None, sqlite3.Row | None]:
    if not token:
        return None, None
    s = c.execute("SELECT * FROM sesje WHERE skrot_tokenu=?", (skrot(token),)).fetchone()
    if not s or z_iso(s["wygasa"]) < teraz():
        return None, None
    u = c.execute("SELECT * FROM uzytkownicy WHERE id=? AND usunieto IS NULL", (s["uzytkownik_id"],)).fetchone()
    if not u:
        return None, None
    c.execute("UPDATE sesje SET uzyto_ostatnio=? WHERE id=?", (iso(teraz()), s["id"]))
    return u, s


def wymagaj(c: sqlite3.Connection, dane: dict) -> sqlite3.Row:
    u, _ = uzytkownik_z_sesji(c, dane.get("sesja"))
    if not u:
        raise BladZadania(401, "brak_sesji")
    return u


def nowa_sesja(c: sqlite3.Connection, u: sqlite3.Row, agent: str) -> str:
    token = nowy_token()
    t = teraz()
    c.execute("INSERT INTO sesje(id, skrot_tokenu, uzytkownik_id, utworzono, wygasa, uzyto_ostatnio, agent) VALUES (?,?,?,?,?,?,?)",
              (nowe_id(), skrot(token), u["id"], iso(t), iso(t + dt.timedelta(days=SESJA_DNI)), iso(t), (agent or "")[:200]))
    c.execute("UPDATE uzytkownicy SET ostatnie_logowanie=? WHERE id=?", (iso(t), u["id"]))
    return token


def widok_uzytkownika(u: sqlite3.Row) -> dict:
    return {"id": u["id"], "email": u["email"], "utworzono": u["utworzono"], "potwierdzono": u["potwierdzono"],
            "probny_do": u["probny_do"], "rola": u["rola"]}


# operacje
def op_link(c: sqlite3.Connection, dane: dict, ip: str) -> dict:
    email = (dane.get("email") or "").strip().lower()
    cel = dane.get("cel")
    if not poprawny_email(email):
        raise BladZadania(400, "zly_email", "Podaj poprawny adres poczty.")
    if cel not in ("rejestracja", "logowanie"):
        raise BladZadania(400, "zly_cel")
    if za_duzo(c, "link:" + email, LIMIT_LINKOW_NA_ADRES_H) or za_duzo(c, "ip:" + ip, LIMIT_LINKOW_NA_IP_H):
        raise BladZadania(429, "za_duzo", "Za dużo prób w krótkim czasie. Sprawdź skrzynkę albo odczekaj godzinę.")
    istnieje = c.execute("SELECT * FROM uzytkownicy WHERE email=? AND usunieto IS NULL", (email,)).fetchone()
    if cel == "rejestracja":
        if not dane.get("zgoda_regulamin"):
            raise BladZadania(400, "brak_zgody", "Rejestracja wymaga akceptacji regulaminu.")
        if istnieje and istnieje["potwierdzono"]:
            cel = "logowanie"  # znany adres dostaje link logowania, nie drugie konto
    else:
        if not istnieje or not istnieje["potwierdzono"]:
            # Nie zdradzamy, czy adres jest w bazie — odpowiedz jest identyczna,
            # a list mowi wprost, ze konta nie ma i jak je zalozyc.
            zapisz_dziennik(c, "logowanie_nieznany_adres", None, email=email)
            return {"ok": True, "cel": cel}
    if istnieje and istnieje["stan_poczty"] == "niedostarczalny":
        raise BladZadania(400, "adres_niedostarczalny", "Na ten adres nie da się dostarczyć poczty.")
    token = nowy_token()
    t = teraz()
    ttl = LINK_REJESTRACJA_S if cel == "rejestracja" else LINK_LOGOWANIE_S
    powrot = dane.get("powrot") if isinstance(dane.get("powrot"), str) and dane.get("powrot", "").startswith("/") and not dane.get("powrot", "").startswith("//") else None
    meta = {"powrot": (powrot or "")[:200] or None, "zgoda_regulamin": bool(dane.get("zgoda_regulamin")), "zrodlo": (dane.get("zrodlo") or "")[:100]}
    c.execute("INSERT INTO linki_magiczne(id, skrot_tokenu, email, cel, metadane, wygasa, utworzono) VALUES (?,?,?,?,?,?,?)",
              (nowe_id(), skrot(token), email, cel, json.dumps(meta), iso(t + dt.timedelta(seconds=ttl)), iso(t)))
    adres = f"{WITRYNA}/potwierdz-email?token={token}&cel={cel}"
    kid = zakolejkuj_list(c, email, "potwierdzenie" if cel == "rejestracja" else "logowanie", {"adres": adres, "dni": OKRES_PROBNY_DNI})
    zapisz_dziennik(c, "link_wyslany", istnieje["id"] if istnieje else None, cel=cel, kolejka=kid)
    return {"ok": True, "cel": cel}


def op_potwierdz(c: sqlite3.Connection, dane: dict, agent: str) -> dict:
    token = dane.get("token") or ""
    if not token or len(token) > 200:
        raise BladZadania(400, "zly_token")
    link = c.execute("SELECT * FROM linki_magiczne WHERE skrot_tokenu=?", (skrot(token),)).fetchone()
    if not link:
        raise BladZadania(400, "link_nieznany", "Ten link jest nieprawidłowy albo został już użyty.")
    if link["uzyto"]:
        raise BladZadania(400, "link_uzyty", "Ten link został już użyty. Poproś o nowy.")
    if z_iso(link["wygasa"]) < teraz():
        raise BladZadania(400, "link_wygasl", "Ten link wygasł. Poproś o nowy.")
    meta = json.loads(link["metadane"] or "{}")
    t = teraz()
    c.execute("UPDATE linki_magiczne SET uzyto=? WHERE id=?", (iso(t), link["id"]))
    u = c.execute("SELECT * FROM uzytkownicy WHERE email=? AND usunieto IS NULL", (link["email"],)).fetchone()
    nowy = False
    if not u:
        uid = nowe_id()
        c.execute("INSERT INTO uzytkownicy(id, email, utworzono, zgoda_regulamin, zrodlo) VALUES (?,?,?,?,?)",
                  (uid, link["email"], iso(t), iso(t) if meta.get("zgoda_regulamin") else None, meta.get("zrodlo")))
        u = c.execute("SELECT * FROM uzytkownicy WHERE id=?", (uid,)).fetchone()
        nowy = True
    if not u["potwierdzono"]:
        # Okres bezplatny liczy sie od potwierdzenia adresu, nie od rejestracji.
        probny_do = t + dt.timedelta(days=OKRES_PROBNY_DNI)
        c.execute("UPDATE uzytkownicy SET potwierdzono=?, probny_do=? WHERE id=?", (iso(t), iso(probny_do), u["id"]))
        c.execute("INSERT INTO kredyty_okres(id, uzytkownik_id, okres_od, okres_do, przydzial, rodzaj) VALUES (?,?,?,?,?,?)",
                  (nowe_id(), u["id"], iso(t), iso(probny_do), KREDYTY_PROBNE, "probny"))
        u = c.execute("SELECT * FROM uzytkownicy WHERE id=?", (u["id"],)).fetchone()
        nowy = True
    sesja = nowa_sesja(c, u, agent)
    zapisz_dziennik(c, "potwierdzono" if nowy else "zalogowano", u["id"], cel=link["cel"])
    return {"ok": True, "sesja": sesja, "sesja_dni": SESJA_DNI, "nowy": nowy, "powrot": meta.get("powrot"),
            "uzytkownik": widok_uzytkownika(u), "dostep": bramka_dostepu(c, u)}


def op_sesja(c: sqlite3.Connection, dane: dict) -> dict:
    u, s = uzytkownik_z_sesji(c, dane.get("sesja"))
    if not u:
        return {"ok": True, "zalogowany": False}
    return {"ok": True, "zalogowany": True, "uzytkownik": widok_uzytkownika(u), "dostep": bramka_dostepu(c, u)}


def op_wyloguj(c: sqlite3.Connection, dane: dict) -> dict:
    tok = dane.get("sesja")
    if tok:
        c.execute("DELETE FROM sesje WHERE skrot_tokenu=?", (skrot(tok),))
    return {"ok": True}


def op_bramka_szukaj(c: sqlite3.Connection, dane: dict) -> dict:
    u = wymagaj(c, dane)
    d = bramka_dostepu(c, u)
    if d["stan"] == "wygasly":
        return {"ok": False, "kod": "wygasly", "dostep": d}
    if not d["wyszukiwarka"]:
        return {"ok": False, "kod": "brak_kredytow", "dostep": d}
    return {"ok": True, "dostep": d}


def op_bieg(c: sqlite3.Connection, dane: dict) -> dict:
    """Zapis biegu po stronie silnika; kredyt odejmowany wylacznie po ok=True."""
    u = wymagaj(c, dane)
    b = dane.get("bieg") or {}
    bid = nowe_id()
    ok = bool(b.get("ok"))
    c.execute("INSERT INTO biegi_wyszukiwarki(id, uzytkownik_id, pytanie, zakres, kontekst, wynik, ok, kod, czas_ms, konto, utworzono) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
              (bid, u["id"], (b.get("pytanie") or "")[:500], b.get("zakres"), (b.get("kontekst") or "")[:1200],
               json.dumps(b.get("wynik"), ensure_ascii=False) if ok else None, 1 if ok else 0, b.get("kod"), b.get("czas_ms"),
               b.get("konto"), iso(teraz())))
    kredyt = odejmij_kredyt(c, u, bid) if ok else False
    c.execute("UPDATE biegi_wyszukiwarki SET kredyt=? WHERE id=?", (1 if kredyt else 0, bid))
    return {"ok": True, "bieg_id": bid, "kredyt_odjety": kredyt, "dostep": bramka_dostepu(c, u)}


def op_historia(c: sqlite3.Connection, dane: dict) -> dict:
    u = wymagaj(c, dane)
    if dane.get("bieg_id"):
        w = c.execute("SELECT * FROM biegi_wyszukiwarki WHERE id=? AND uzytkownik_id=?", (dane["bieg_id"], u["id"])).fetchone()
        if not w:
            raise BladZadania(404, "brak_biegu")
        return {"ok": True, "bieg": {**dict(w), "wynik": json.loads(w["wynik"]) if w["wynik"] else None}}
    ws = c.execute("SELECT id, pytanie, zakres, ok, kod, czas_ms, kredyt, utworzono FROM biegi_wyszukiwarki WHERE uzytkownik_id=? ORDER BY utworzono DESC LIMIT 100",
                   (u["id"],)).fetchall()
    return {"ok": True, "biegi": [dict(w) for w in ws]}


def op_zapisane(c: sqlite3.Connection, dane: dict) -> dict:
    u = wymagaj(c, dane)
    dzialanie = dane.get("dzialanie", "lista")
    if dzialanie == "dodaj":
        rodzaj, klucz = dane.get("rodzaj"), (dane.get("klucz") or "")[:300]
        if rodzaj not in ("przepis", "orzeczenie", "wyszukanie", "akt") or not klucz:
            raise BladZadania(400, "zle_dane")
        c.execute("INSERT OR IGNORE INTO zapisane(id, uzytkownik_id, rodzaj, klucz, tytul, dane, utworzono) VALUES (?,?,?,?,?,?,?)",
                  (nowe_id(), u["id"], rodzaj, klucz, (dane.get("tytul") or "")[:300], json.dumps(dane.get("dane") or {}, ensure_ascii=False), iso(teraz())))
    elif dzialanie == "usun":
        c.execute("DELETE FROM zapisane WHERE uzytkownik_id=? AND rodzaj=? AND klucz=?", (u["id"], dane.get("rodzaj"), dane.get("klucz")))
    ws = c.execute("SELECT rodzaj, klucz, tytul, dane, utworzono FROM zapisane WHERE uzytkownik_id=? ORDER BY utworzono DESC LIMIT 500", (u["id"],)).fetchall()
    return {"ok": True, "zapisane": [{**dict(w), "dane": json.loads(w["dane"] or "{}")} for w in ws]}


def op_panel(c: sqlite3.Connection, dane: dict) -> dict:
    u = wymagaj(c, dane)
    d = bramka_dostepu(c, u)
    sub = subskrypcja_aktywna(c, u["id"])
    platnosci = c.execute("SELECT rodzaj, kwota_grosze, waluta, stan, faktura_url, utworzono FROM platnosci WHERE uzytkownik_id=? ORDER BY utworzono DESC LIMIT 24", (u["id"],)).fetchall()
    liczby = {
        "zapisane": c.execute("SELECT COUNT(*) FROM zapisane WHERE uzytkownik_id=?", (u["id"],)).fetchone()[0],
        "biegi": c.execute("SELECT COUNT(*) FROM biegi_wyszukiwarki WHERE uzytkownik_id=?", (u["id"],)).fetchone()[0],
        "pobrania_pdf_dzis": c.execute("SELECT COUNT(*) FROM pobrania_pdf WHERE uzytkownik_id=? AND utworzono>=?", (u["id"], iso(teraz())[:10])).fetchone()[0],
    }
    return {"ok": True, "uzytkownik": widok_uzytkownika(u), "dostep": d,
            "subskrypcja": dict(sub) if sub else None, "platnosci": [dict(p) for p in platnosci], "liczby": liczby}


def op_wypisz(c: sqlite3.Connection, dane: dict) -> dict:
    """Usuniecie konta: dane osobowe znikaja, liczniki zostaja zanonimizowane."""
    u = wymagaj(c, dane)
    if subskrypcja_aktywna(c, u["id"]) and not dane.get("potwierdzam_aktywna_subskrypcje"):
        raise BladZadania(409, "aktywna_subskrypcja", "Najpierw wyłącz subskrypcję.")
    t = iso(teraz())
    c.execute("DELETE FROM sesje WHERE uzytkownik_id=?", (u["id"],))
    c.execute("DELETE FROM zapisane WHERE uzytkownik_id=?", (u["id"],))
    c.execute("UPDATE biegi_wyszukiwarki SET pytanie='[usunięte]', kontekst=NULL, wynik=NULL WHERE uzytkownik_id=?", (u["id"],))
    c.execute("DELETE FROM linki_magiczne WHERE email=?", (u["email"],))
    c.execute("UPDATE uzytkownicy SET email=?, usunieto=? WHERE id=?", (f"usuniete-{u['id'][:12]}@usuniete.invalid", t, u["id"]))
    zapisz_dziennik(c, "konto_usuniete", u["id"])
    return {"ok": True}


def op_subskrypcja_ustaw(c: sqlite3.Connection, dane: dict) -> dict:
    """Wejscie dla webhooka platnosci (etap E). Wolane z sekretem, nie z sesja."""
    email = (dane.get("email") or "").strip().lower()
    u = c.execute("SELECT * FROM uzytkownicy WHERE email=? AND usunieto IS NULL", (email,)).fetchone() if email else None
    if not u and dane.get("uzytkownik_id"):
        u = c.execute("SELECT * FROM uzytkownicy WHERE id=? AND usunieto IS NULL", (dane["uzytkownik_id"],)).fetchone()
    if not u:
        raise BladZadania(404, "brak_uzytkownika")
    s = dane.get("subskrypcja") or {}
    stan = s.get("stan")
    if stan not in ("aktywna", "zalegla", "anulowana", "wygasla"):
        raise BladZadania(400, "zly_stan")
    t = iso(teraz())
    if stan == "aktywna" and not s.get("okres_do"):
        s["okres_od"] = s.get("okres_od") or t
        s["okres_do"] = iso(teraz() + dt.timedelta(days=31))
    ident = s.get("stripe_subskrypcja")
    istn = c.execute("SELECT * FROM subskrypcje WHERE stripe_subskrypcja=?", (ident,)).fetchone() if ident else None
    if istn:
        c.execute("UPDATE subskrypcje SET stan=?, okres_od=COALESCE(?,okres_od), okres_do=COALESCE(?,okres_do), stripe_klient=COALESCE(?,stripe_klient), anulowana_na_koniec=?, zaktualizowano=? WHERE id=?",
                  (stan, s.get("okres_od"), s.get("okres_do"), s.get("stripe_klient"), 1 if s.get("anulowana_na_koniec") else 0, t, istn["id"]))
    else:
        c.execute("INSERT INTO subskrypcje(id, uzytkownik_id, stan, okres_od, okres_do, stripe_klient, stripe_subskrypcja, anulowana_na_koniec, utworzono, zaktualizowano) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (nowe_id(), u["id"], stan, s.get("okres_od"), s.get("okres_do"), s.get("stripe_klient"), ident, 1 if s.get("anulowana_na_koniec") else 0, t, t))
    p = dane.get("platnosc")
    if p and p.get("stripe_id"):
        c.execute("INSERT OR IGNORE INTO platnosci(id, uzytkownik_id, stripe_id, rodzaj, kwota_grosze, waluta, stan, faktura_url, utworzono, surowe) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  (nowe_id(), u["id"], p["stripe_id"], p.get("rodzaj", "faktura"), p.get("kwota_grosze"), p.get("waluta", "pln"), p.get("stan", "oplacona"), p.get("faktura_url"), t, json.dumps(p.get("surowe") or {})[:4000]))
    szablon = dane.get("list")
    if szablon in ("subskrypcja_potwierdzona", "platnosc_nieudana", "rezygnacja"):
        zakolejkuj_list(c, u["email"], szablon, {"data": (s.get("okres_do") or "")[:10]})
    zapisz_dziennik(c, "subskrypcja_" + stan, u["id"], stripe=ident)
    return {"ok": True, "dostep": bramka_dostepu(c, u)}


def op_pdf(c: sqlite3.Connection, dane: dict) -> dict:
    """Licznik pobran PDF — jedyne miejsce, ktorym tresc bazy wychodzi w skali."""
    u = wymagaj(c, dane)
    d = bramka_dostepu(c, u)
    if not d["repozytorium"]:
        return {"ok": False, "kod": "wygasly", "dostep": d}
    limit = int(os.environ.get("LEX_KONTA_PDF_PRO", "30")) if d["stan"] == "pro" else int(os.environ.get("LEX_KONTA_PDF_PROBNY", "5"))
    rodzaj = dane.get("rodzaj", "orzeczenie")
    if rodzaj == "pakiet":
        limit = max(1, limit // 5)
    dzis = iso(teraz())[:10]
    n = c.execute("SELECT COUNT(*) FROM pobrania_pdf WHERE uzytkownik_id=? AND rodzaj=? AND utworzono>=?", (u["id"], rodzaj, dzis)).fetchone()[0]
    if n >= limit:
        return {"ok": False, "kod": "limit_pdf", "limit": limit, "zuzyto": n}
    if dane.get("zapisz", True):
        c.execute("INSERT INTO pobrania_pdf(id, uzytkownik_id, klucz, rodzaj, utworzono) VALUES (?,?,?,?,?)",
                  (nowe_id(), u["id"], (dane.get("klucz") or "")[:300], rodzaj, iso(teraz())))
    return {"ok": True, "znak_wodny": d["stan"] != "pro", "limit": limit, "zuzyto": n + 1}


def op_administracja(c: sqlite3.Connection, dane: dict) -> dict:
    u = wymagaj(c, dane)
    if u["rola"] != "administrator":
        raise BladZadania(403, "brak_uprawnien")
    t = teraz()
    d7 = iso(t - dt.timedelta(days=7)); d30 = iso(t - dt.timedelta(days=30))
    q = lambda sql, *a: c.execute(sql, a).fetchone()[0]  # noqa: E731
    raport = {
        "konta": {"razem": q("SELECT COUNT(*) FROM uzytkownicy WHERE usunieto IS NULL"),
                  "potwierdzone": q("SELECT COUNT(*) FROM uzytkownicy WHERE usunieto IS NULL AND potwierdzono IS NOT NULL"),
                  "nowe_7d": q("SELECT COUNT(*) FROM uzytkownicy WHERE utworzono>=?", d7),
                  "w_okresie_probnym": q("SELECT COUNT(*) FROM uzytkownicy WHERE usunieto IS NULL AND probny_do>?", iso(t)),
                  "usuniete": q("SELECT COUNT(*) FROM uzytkownicy WHERE usunieto IS NOT NULL")},
        "subskrypcje": {"aktywne": q("SELECT COUNT(*) FROM subskrypcje WHERE stan='aktywna' AND okres_do>?", iso(t)),
                        "zalegle": q("SELECT COUNT(*) FROM subskrypcje WHERE stan='zalegla'"),
                        "anulowane_30d": q("SELECT COUNT(*) FROM subskrypcje WHERE stan='anulowana' AND zaktualizowano>=?", d30)},
        "platnosci_30d": {"liczba": q("SELECT COUNT(*) FROM platnosci WHERE utworzono>=? AND stan='oplacona'", d30),
                          "suma_grosze": q("SELECT COALESCE(SUM(kwota_grosze),0) FROM platnosci WHERE utworzono>=? AND stan='oplacona'", d30)},
        "biegi_7d": {"razem": q("SELECT COUNT(*) FROM biegi_wyszukiwarki WHERE utworzono>=?", d7),
                     "udane": q("SELECT COUNT(*) FROM biegi_wyszukiwarki WHERE utworzono>=? AND ok=1", d7),
                     "sredni_czas_ms": q("SELECT COALESCE(AVG(czas_ms),0) FROM biegi_wyszukiwarki WHERE utworzono>=? AND ok=1", d7),
                     "po_kodzie": [dict(w) for w in c.execute("SELECT kod, COUNT(*) AS n FROM biegi_wyszukiwarki WHERE utworzono>=? AND ok=0 GROUP BY kod", (d7,)).fetchall()],
                     "po_koncie": [dict(w) for w in c.execute("SELECT konto, COUNT(*) AS n FROM biegi_wyszukiwarki WHERE utworzono>=? GROUP BY konto", (d7,)).fetchall()]},
        "kredyty_7d": q("SELECT COUNT(*) FROM kredyty_zdarzenia WHERE utworzono>=?", d7),
        "lejek_7d": {"linki": q("SELECT COUNT(*) FROM linki_magiczne WHERE utworzono>=? AND cel='rejestracja'", d7),
                     "potwierdzenia": q("SELECT COUNT(*) FROM linki_magiczne WHERE utworzono>=? AND cel='rejestracja' AND uzyto IS NOT NULL", d7)},
        "poczta": {"oczekuje": q("SELECT COUNT(*) FROM poczta_kolejka WHERE stan='oczekuje'"),
                   "porzucone_7d": q("SELECT COUNT(*) FROM poczta_kolejka WHERE stan='porzucono' AND utworzono>=?", d7),
                   "wyslane_7d": q("SELECT COUNT(*) FROM poczta_log WHERE wynik='wyslano' AND utworzono>=?", d7)},
        "najaktywniejsi_30d": [dict(w) for w in c.execute("SELECT u.email, COUNT(*) AS biegi FROM biegi_wyszukiwarki b JOIN uzytkownicy u ON u.id=b.uzytkownik_id WHERE b.utworzono>=? GROUP BY u.email ORDER BY biegi DESC LIMIT 20", (d30,)).fetchall()],
    }
    return {"ok": True, "raport": raport, "wygenerowano": iso(t)}


def op_stan(c: sqlite3.Connection) -> dict:
    t = teraz()
    najstarszy = c.execute("SELECT MIN(utworzono) FROM poczta_kolejka WHERE stan='oczekuje'").fetchone()[0]
    return {"ok": True, "usluga": "danaco-lex-konta", "czas": iso(t),
            "uzytkownicy": c.execute("SELECT COUNT(*) FROM uzytkownicy WHERE usunieto IS NULL").fetchone()[0],
            "sesje_aktywne": c.execute("SELECT COUNT(*) FROM sesje WHERE wygasa>?", (iso(t),)).fetchone()[0],
            "poczta_oczekuje": c.execute("SELECT COUNT(*) FROM poczta_kolejka WHERE stan='oczekuje'").fetchone()[0],
            "poczta_najstarszy_s": int((t - z_iso(najstarszy)).total_seconds()) if najstarszy else 0,
            "poczta_porzucone_24h": c.execute("SELECT COUNT(*) FROM poczta_kolejka WHERE stan='porzucono' AND utworzono>=?", (iso(t - dt.timedelta(days=1)),)).fetchone()[0],
            "smtp_skonfigurowany": bool(SMTP_HASLO)}


OPERACJE = {
    "/link": lambda c, d, k: op_link(c, d, k["ip"]),
    "/potwierdz": lambda c, d, k: op_potwierdz(c, d, k["agent"]),
    "/sesja": lambda c, d, k: op_sesja(c, d),
    "/wyloguj": lambda c, d, k: op_wyloguj(c, d),
    "/bramka-szukaj": lambda c, d, k: op_bramka_szukaj(c, d),
    "/bieg": lambda c, d, k: op_bieg(c, d),
    "/historia": lambda c, d, k: op_historia(c, d),
    "/zapisane": lambda c, d, k: op_zapisane(c, d),
    "/panel": lambda c, d, k: op_panel(c, d),
    "/wypisz": lambda c, d, k: op_wypisz(c, d),
    "/subskrypcja/ustaw": lambda c, d, k: op_subskrypcja_ustaw(c, d),
    "/pdf": lambda c, d, k: op_pdf(c, d),
    "/administracja": lambda c, d, k: op_administracja(c, d),
}


# zadania tla
def _zadania_dobowe() -> None:
    """Listy o koncu okresu bezplatnego (dzien 5 i 7) i porzadki."""
    c = polacz()
    try:
        t = teraz()
        with c:
            for u in c.execute("SELECT * FROM uzytkownicy WHERE usunieto IS NULL AND potwierdzono IS NOT NULL AND probny_do IS NOT NULL").fetchall():
                if subskrypcja_aktywna(c, u["id"]):
                    continue
                koniec = z_iso(u["probny_do"])
                pozostalo = (koniec - t).total_seconds() / 86400
                for szablon, warunek in (("koniec_probnego_5", 1.0 < pozostalo <= 2.0), ("koniec_probnego_7", -1.0 < pozostalo <= 0.0)):
                    if warunek and not c.execute("SELECT 1 FROM poczta_kolejka WHERE adres=? AND szablon=?", (u["email"], szablon)).fetchone():
                        zakolejkuj_list(c, u["email"], szablon, {"data": koniec.strftime("%d.%m.%Y")})
            c.execute("DELETE FROM linki_magiczne WHERE wygasa<?", (iso(t - dt.timedelta(days=7)),))
            c.execute("DELETE FROM sesje WHERE wygasa<?", (iso(t),))
            c.execute("DELETE FROM limity_zadan WHERE okno_od<?", (iso(t - dt.timedelta(days=1)),))
            c.execute("DELETE FROM poczta_kolejka WHERE stan!='oczekuje' AND utworzono<?", (iso(t - dt.timedelta(days=90)),))
    finally:
        c.close()


def watek_dobowy() -> None:
    while True:
        try:
            _zadania_dobowe()
        except Exception as b:  # noqa: BLE001
            print("zadania dobowe:", b, flush=True)
        time.sleep(3600)


# HTTP
class Uchwyt(BaseHTTPRequestHandler):
    server_version = "danaco-lex-konta/1.0"

    def log_message(self, fmt, *args):  # noqa: D102 — dziennik bez adresow i tokenow
        pass

    def _odpowiedz(self, status: int, dane: dict) -> None:
        tresc = json.dumps(dane, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(tresc)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(tresc)

    def do_GET(self):  # noqa: N802
        if self.path == "/stan":
            c = polacz()
            try:
                self._odpowiedz(200, op_stan(c))
            finally:
                c.close()
            return
        self._odpowiedz(404, {"ok": False, "kod": "brak_trasy"})

    def do_POST(self):  # noqa: N802
        if not SEKRET or not hmac.compare_digest(self.headers.get("X-Lex-Sekret", ""), SEKRET):
            self._odpowiedz(403, {"ok": False, "kod": "obce_zrodlo"})
            return
        sciezka = self.path.split("?")[0]
        op = OPERACJE.get(sciezka)
        if not op:
            self._odpowiedz(404, {"ok": False, "kod": "brak_trasy"})
            return
        try:
            dl = int(self.headers.get("Content-Length", "0"))
            dane = json.loads(self.rfile.read(dl) or b"{}") if dl else {}
            if not isinstance(dane, dict):
                raise ValueError
        except (ValueError, json.JSONDecodeError):
            self._odpowiedz(400, {"ok": False, "kod": "zle_zadanie"})
            return
        kontekst = {"ip": (dane.pop("_ip", "") or "")[:64], "agent": (dane.pop("_agent", "") or "")[:200]}
        c = polacz()
        try:
            with _zamek, c:
                wynik = op(c, dane, kontekst)
            self._odpowiedz(200, wynik)
        except BladZadania as b:
            self._odpowiedz(b.status, {"ok": False, "kod": b.kod, "opis": b.opis})
        except Exception as b:  # noqa: BLE001
            print("blad operacji", sciezka, repr(b), flush=True)
            self._odpowiedz(500, {"ok": False, "kod": "blad_uslugi"})
        finally:
            c.close()


def main() -> None:
    if not SEKRET:
        raise SystemExit("LEX_KONTA_SEKRET nie jest ustawiony")
    przygotuj_baze()
    threading.Thread(target=watek_poczty, daemon=True, name="poczta").start()
    threading.Thread(target=watek_dobowy, daemon=True, name="dobowy").start()
    serwer = ThreadingHTTPServer((ADRES, PORT), Uchwyt)
    print(f"danaco-lex-konta nasluchuje na {ADRES}:{PORT}", flush=True)
    serwer.serve_forever()


if __name__ == "__main__":
    main()

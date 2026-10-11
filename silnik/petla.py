#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pętla wielorundowa wyszukiwarki analitycznej Danaco LEX.

Trzy fazy podprocesu `claude -p`, jedna sesja użytkownika:

  1. ROZBIÓR        — bez narzędzi, schemat `lex.rozbior` (+ ewentualne pytanie).
  2. PRZESZUKIWANIE — z narzędziami MCP, `--output-format stream-json`.
                      Serwer czyta strumień na żywo, buduje `rejestr_trafien`
                      i EGZEKWUJE warunki stopu — kończy podproces po PID,
                      gdy warunek zapadnie. Zebrany materiał nie ginie,
                      bo rejestr powstaje po stronie serwera, nie w modelu.
  3. ANALIZA        — bez narzędzi, schemat `schemat_analizy` z kontraktu.
                      Wynik przechodzi przez walidator U2; jedna runda poprawki.

Dlaczego stop przez zakończenie podprocesu, a nie przez prośbę w prompcie:
prompt nie jest warunkiem stopu, tylko życzeniem. Limit rund, czasu i budżetu
ma być mierzony i wymuszony przez serwer, bo to serwer odpowiada użytkownikowi
za `powod` zakończenia.

Model NIE jest tu dobierany — bierzemy ten sam, który stoi w `serwer.py`
(dobór modeli to osobny, późniejszy etap).

Danaco Core CRS v1.0.0 / © Danaco Holding Group
"""

import json
import os
import re
import signal
import subprocess
import threading
import time
import uuid

import walidator_u2

# Silnik Code CLI z magazynu serwera (przypięcie produkcji); stara instalacja claude-code nie jest używana.
PROGRAM_CLAUDE = os.environ.get("LEX_SILNIK_CLAUDE_BIN", "/danaco-server/danaco-services/code-cli/bin/claude-produkcja")

KATALOG = os.path.dirname(os.path.abspath(__file__))
SCIEZKA_KONTRAKTU = os.environ.get(
    "LEX_ROZMOWA_KONTRAKT",
    os.path.join(KATALOG, "kontrakt.json"))

REPOZYTORIA = ("przepisy", "orzecznictwo", "komentarze", "linie")

# Rundą jest wywołanie NARZĘDZIA BAZY, nie dowolne wywołanie narzędzia.
# Zmierzone 05.09: model wołał najpierw `ToolSearch` (wyszukanie definicji
# narzędzi), a potem nieistniejące `lex_szukaj_z_parametrami` — obie „rundy"
# szły na licznik i zjadały budżet, choć baza nie została odpytana ani razu.
NARZEDZIA_BAZY = frozenset((
    "lex_szukaj", "lex_pakiet", "lex_artykul",
    "lex_orzecznictwo", "lex_komentarz", "lex_wiernosc_cytatu",
))


# ── Budżet: wartości z kontraktu, nadpisywalne środowiskiem ─────────────────

BUDZET_DOMYSLNY = {
    "rundy_maks": 6,
    "rundy_maks_zlozone": 10,
    "czas_do_pierwszego_wyniku_s": 20,
    "czas_calkowity_s": 90,
    "brak_postepu_rund": 2,
    "pytania_maks_sesja": 2,
    "pytania_maks_tura": 1,
    "pytanie_ttl_s": 120,
    "limit_domyslny": 12,
    "limit_maks": 50,
    "wywolan_szukaj_maks": 24,
    "wywolan_modelu_maks": 10,
    "tokeny_material_maks": 90000,
    "sesja_ttl_s": 900,
    "bufor_ramek": 500,
    "sse_retry_ms": 3000,
    "sse_puls_s": 15,
    "poprawek_walidatora_maks": 1,
    # Zmierzone 05.09: rozbiór z pełnym promptem wyszukiwania (22 KB) zajmował
    # 87 s przy ttft 66 s — sam prompt systemowy był kosztem. Faza 1 dostała
    # własny, wąski prompt; limit zostaje z zapasem na wolniejszą odpowiedź.
    "czas_rozbioru_s": 150,
    # Zmierzone 05.09 na materiale 13 trafień (6 725 znaków, polecenie
    # 12 019 znaków): omówienie schodzi w 151,3 s przy jednej turze. Limit
    # 240 s trafiał w wahania obciążenia maszyny i kończył się pustym
    # omówieniem, więc jest podniesiony z zapasem na rundę poprawki.
    "czas_analizy_s": 420,
    "max_budget_usd": 0.60,
}


def wczytaj_budzet(log=print) -> dict:
    """Kontrakt → środowisko. Każde nadpisanie jest logowane przy starcie
    (kontrakt § budzet: `log_nadpisan`)."""
    budzet = dict(BUDZET_DOMYSLNY)
    try:
        with open(SCIEZKA_KONTRAKTU, encoding="utf-8") as f:
            z_kontraktu = (json.load(f) or {}).get("budzet") or {}
        for k, v in z_kontraktu.items():
            if k in budzet and isinstance(v, (int, float)):
                budzet[k] = v
        log("rozmowa: budzet wczytany z kontraktu %s" % SCIEZKA_KONTRAKTU)
    except Exception as blad:  # noqa: BLE001
        log("rozmowa: kontrakt niedostepny (%s) — budzet domyslny" % blad)
    for klucz in list(budzet):
        zmienna = "DANACO_LEX_ROZMOWA_" + klucz.upper()
        if zmienna in os.environ:
            try:
                stara = budzet[klucz]
                budzet[klucz] = type(stara)(os.environ[zmienna])
                log("rozmowa: budzet %s nadpisany %r -> %r (%s)"
                    % (klucz, stara, budzet[klucz], zmienna))
            except ValueError:
                log("rozmowa: %s ma niepoprawna wartosc, zostaje %r"
                    % (zmienna, budzet[klucz]))
    return budzet


POWODY_TEKST = {
    "pokrycie": "Zakończono: każdy rozpoznany wątek zapytania ma trafienie.",
    "limit_rund": "Zakończono po {rund} rundach (limit {limit}). "
                  "Wyniki mogą być niepełne.",
    "limit_czasu": "Zakończono po {sekundy} s (limit {limit_s} s). "
                   "Wyniki mogą być niepełne.",
    "budzet": "Zakończono: wyczerpany budżet sesji. Wyniki mogą być niepełne.",
    "brak_postepu": "Zakończono: dwie kolejne rundy nie przyniosły nowych "
                    "trafień.",
}


# ── Rejestr trafień — budowany z wyników narzędzi, po stronie serwera ───────

class Rejestr:
    """Zbiór trafień sesji. Model niczego tu nie zgłasza — wpisy powstają
    z odpowiedzi narzędzi MCP, przechwyconych ze strumienia."""

    def __init__(self):
        self.rekordy = {}          # identyfikator_stabilny -> rekord
        self.kolejnosc = []
        self.material_niepelny = False
        self.zamrozony = False

    def dodaj(self, rekord: dict) -> bool:
        if self.zamrozony:
            return False
        ident = rekord.get("identyfikator_stabilny")
        if not ident or ident in self.rekordy:
            return False
        self.rekordy[ident] = rekord
        self.kolejnosc.append(ident)
        return True

    def wedlug_repozytorium(self, rep: str):
        return [self.rekordy[i] for i in self.kolejnosc
                if self.rekordy[i].get("repozytorium") == rep]

    def __len__(self):
        return len(self.rekordy)

    def do_walidatora(self) -> dict:
        rej = walidator_u2.rejestr_z_trafien(
            [self.rekordy[i] for i in self.kolejnosc])
        rej["material_niepelny"] = self.material_niepelny
        return rej


def _skrot_aktu(akt: str, mapa: dict) -> str:
    """Pełna nazwa aktu → skrót używany w identyfikatorze stabilnym.
    Gdy skrótu nie znamy, identyfikator niesie nazwę znormalizowaną —
    nadal jednoznaczną i nadal odczytywalną jednym SELECT po `akty.nazwa`."""
    klucz = walidator_u2.normalizuj_akt(akt)
    return mapa.get(klucz) or klucz.replace(" ", "-")


def rekordy_z_wyniku(tekst: str, mapa_skrotow: dict):
    """Wyciąga rekordy z odpowiedzi narzędzia MCP (JSON w polu tekstowym).

    Idziemy po strukturze rekurencyjnie, bo każde z sześciu narzędzi zwraca
    inny kształt (`tekstowo`/`pojeciowo`/`scalone`, pakiet sekcjami, pojedynczy
    artykuł). Rozpoznajemy rekord po polach, nie po ścieżce — dzięki temu nowe
    narzędzie nie wymaga zmiany tego kodu.
    """
    try:
        dane = json.loads(tekst)
    except (json.JSONDecodeError, TypeError):
        return []
    znalezione = []
    _przejdz(dane, znalezione, mapa_skrotow)
    return znalezione


def _przejdz(wezel, wynik, mapa, glebokosc=0):
    if glebokosc > 6:
        return
    if isinstance(wezel, list):
        for w in wezel:
            _przejdz(w, wynik, mapa, glebokosc + 1)
        return
    if not isinstance(wezel, dict):
        return
    rekord = _rozpoznaj(wezel, mapa)
    if rekord:
        wynik.append(rekord)
    for wartosc in wezel.values():
        if isinstance(wartosc, (list, dict)):
            _przejdz(wartosc, wynik, mapa, glebokosc + 1)


def _rozpoznaj(w: dict, mapa: dict):
    if w.get("sygnatura"):
        ident_klucz = w.get("id") or w.get("_id") or w.get("danaco_id")
        if ident_klucz is None:
            return None
        return {
            "repozytorium": "orzecznictwo",
            "identyfikator_stabilny": "orzeczenie:%s" % ident_klucz,
            "sygnatura": w.get("sygnatura"),
            "sad": w.get("sad") or "",
            "sad_typ": w.get("sad_typ") or "",
            "data": w.get("data_wyroku") or w.get("data") or "",
            "rodzaj": w.get("rodzaj") or "",
            "tytul": w.get("tytul") or "",
            "teza": w.get("teza") or "",
            "fragment": w.get("fragment") or w.get("tekst") or "",
            "przypis": w.get("przypis") or "",
        }
    numer = w.get("numer_kanon") or w.get("numer")
    if w.get("akt") and numer is not None and (
            w.get("tekst") or w.get("jednostka") or w.get("cytat")):
        akt = w["akt"]
        kanon = walidator_u2.normalizuj_numer(str(numer))
        return {
            "repozytorium": "przepisy",
            "identyfikator_stabilny": "przepis:%s:%s"
                                      % (_skrot_aktu(akt, mapa), kanon),
            "akt": akt,
            "numer": str(w.get("numer") or ""),
            "numer_kanon": str(w.get("numer_kanon") or numer),
            "jednostka": w.get("jednostka") or ("art. %s" % numer),
            "cytat": w.get("cytat") or "",
            "tytul": w.get("tytul") or "",
            "tekst": w.get("tekst") or "",
            "publikator": w.get("publikator") or "",
        }
    if w.get("kodeks") and w.get("numer_artykulu") is not None:
        ident_klucz = w.get("id")
        if ident_klucz is None:
            return None
        return {
            "repozytorium": "komentarze",
            "identyfikator_stabilny": "komentarz:%s" % ident_klucz,
            "kodeks": w.get("kodeks"),
            "akt": w.get("kodeks"),
            "numer": str(w.get("numer_artykulu")),
            "numer_artykulu": str(w.get("numer_artykulu")),
            "autor": w.get("autor") or "",
            "wydawnictwo": w.get("wydawnictwo") or "",
            "rok": w.get("rok") or "",
            "tytul": w.get("tytul") or "",
            "tresc": w.get("tresc") or w.get("tresc_pelna") or "",
        }
    if w.get("id") is not None and (w.get("omowienie_pelne") or
                                    (w.get("tresc") and w.get("dziedzina")
                                     and w.get("liczba_orzeczen") is not None)):
        return {
            "repozytorium": "linie",
            "identyfikator_stabilny": "linia:%s" % w["id"],
            "tytul": w.get("tytul") or "",
            "dziedzina": w.get("dziedzina") or "",
            "omowienie_pelne": w.get("omowienie_pelne") or w.get("tresc") or "",
            "sygnatury": w.get("sygnatury") or [],
        }
    return None


# ── Sesja i strumień ramek ──────────────────────────────────────────────────

class Sesja:
    """Stan jednej rozmowy. Ramki trafiają do bufora, żeby `Last-Event-ID`
    mógł je odtworzyć bez przerywania biegu."""

    def __init__(self, fraza: str, budzet: dict, log=print):
        self.id = str(uuid.uuid4())
        self.fraza = fraza
        self.budzet = budzet
        self.log = log
        self.stan = "utworzona"
        self.nr = 0
        self.ramki = []
        self.zamek = threading.Lock()
        self.zdarzenie = threading.Condition(self.zamek)
        self.rejestr = Rejestr()
        self.wymiary = []
        self.zlozone = False
        self.rundy = 0
        self.rund_maks = budzet["rundy_maks"]
        self.zapytania = []
        self.pytan_sesja = 0
        self.wariantowe = False
        self.pytanie_biezace = None
        self.odpowiedz_uzytkownika = None
        self.start = time.time()
        # Budżet czasu z kontraktu (`czas_calkowity_s`, `czas_do_pierwszego_
        # _wyniku_s`) jest budżetem PRZESZUKIWANIA, nie całej tury: maszyna
        # stanów stawia rozbiór PRZED przeszukiwaniem, a stop `limit_czasu`
        # prowadzi z pętli rund do odpowiedzi. Liczony od utworzenia sesji
        # zjadał całe przeszukiwanie na rozbiorze (zmierzone 05.09: rozbiór
        # 94 s, rund wykonanych 0). Czas całej tury raportujemy osobno.
        self.start_przeszukiwania = None
        self.schemat_pelny = None   # pelny schemat z kontraktu (kontrola)
        self.powod = None
        self.zamknieta = False
        self.zuzycie = {"tokeny_wej": 0, "tokeny_wyj": 0,
                        "wywolan_modelu": 0, "wywolan_szukaj": 0,
                        "koszt_usd": 0.0}
        self.rundy_bez_postepu = 0
        self.pierwsze_trafienia_o = None
        self.proces = None
        self.ostatni_dotyk = time.time()

    # ── ramki ──
    def emituj(self, typ: str, tresc: dict):
        with self.zdarzenie:
            self.nr += 1
            ramka = {"typ": typ, "id_sesji": self.id, "nr": self.nr,
                     "czas": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            ramka.update(tresc)
            self.ramki.append(ramka)
            limit = self.budzet["bufor_ramek"]
            if len(self.ramki) > limit:
                del self.ramki[:len(self.ramki) - limit]
            self.ostatni_dotyk = time.time()
            self.zdarzenie.notify_all()
        self.log("rozmowa %s nr=%d %s" % (self.id[:8], ramka["nr"], typ))
        return ramka

    def ramki_po(self, nr: int):
        with self.zamek:
            return [r for r in self.ramki if r["nr"] > nr]

    def czekaj_na_ramke(self, nr: int, limit_s: float):
        with self.zdarzenie:
            koniec = time.time() + limit_s
            while not self.ramki or self.ramki[-1]["nr"] <= nr:
                if self.zamknieta:
                    return []
                pozostalo = koniec - time.time()
                if pozostalo <= 0:
                    return []
                self.zdarzenie.wait(pozostalo)
            return [r for r in self.ramki if r["nr"] > nr]

    # ── stop ──
    def uplynelo(self) -> float:
        """Czas PRZESZUKIWANIA — podstawa wszystkich warunków stopu."""
        return time.time() - (self.start_przeszukiwania or self.start)

    def uplynelo_sesji(self) -> float:
        """Czas całej tury, od żądania użytkownika. To on jedzie na ekran."""
        return time.time() - self.start

    def sprawdz_stop(self):
        """Zwraca kod powodu stopu albo None. Kolejność ma znaczenie:
        pokrycie jest jedynym powodem oznaczającym komplet."""
        if self._pokrycie_pelne():
            return "pokrycie"
        if self.rundy >= self.rund_maks:
            return "limit_rund"
        if self.uplynelo() > self.budzet["czas_calkowity_s"]:
            return "limit_czasu"
        if self.zuzycie["wywolan_szukaj"] >= self.budzet["wywolan_szukaj_maks"]:
            return "budzet"
        if self.zuzycie["koszt_usd"] >= self.budzet["max_budget_usd"]:
            return "budzet"
        if self.rundy_bez_postepu >= self.budzet["brak_postepu_rund"]:
            return "brak_postepu"
        return None

    def _pokrycie_pelne(self) -> bool:
        if not self.wymiary or not len(self.rejestr):
            return False
        return all(w.get("_pokryty") for w in self.wymiary)

    def powod_tekst(self, powod: str) -> str:
        return POWODY_TEKST[powod].format(
            rund=self.rundy, limit=self.rund_maks,
            limit_s=self.budzet["czas_calkowity_s"],
            sekundy=int(self.uplynelo()))

    def zakoncz(self, powod: str):
        self.powod = powod
        self.rejestr.zamrozony = True
        self.emituj("lex.zakonczono", {
            "powod": powod,
            "powod_tekst": self.powod_tekst(powod),
            "rund_wykonanych": self.rundy,
            "czas_calkowity_ms": int(self.uplynelo_sesji() * 1000),
            "czas_przeszukiwania_ms": int(self.uplynelo() * 1000),
            "czas_do_pierwszego_wyniku_ms":
                int(self.pierwsze_trafienia_o * 1000)
                if self.pierwsze_trafienia_o is not None else None,
            "trafien_lacznie": len(self.rejestr),
            "zapytania_wykonane": self.zapytania,
            "zuzycie": {k: v for k, v in self.zuzycie.items()
                        if k != "koszt_usd"},
        })
        with self.zdarzenie:
            self.zamknieta = True
            self.stan = "zamknieta"
            self.zdarzenie.notify_all()

    def blad(self, kod: str, komunikat: str, mozna_ponowic: bool = True):
        self.emituj("lex.blad", {"kod": kod, "komunikat": komunikat,
                                 "mozna_ponowic": mozna_ponowic})


# ── Uruchamianie podprocesu CLI ─────────────────────────────────────────────

class Wywolywacz:
    """Cienka warstwa nad `claude -p`. Bierze budowanie polecenia i profil
    konta z `serwer.py`, żeby rotacja kont pozostała w jednym miejscu."""

    def __init__(self, model, model_zapasowy, mcp, narzedzia_lex,
                 narzedzia_zakazane, katalog_pracy, srodowisko_profilu, log=print,
                 argumenty_zestawu=(), owijka=None):
        self.model = model
        self.model_zapasowy = model_zapasowy
        self.mcp = mcp
        self.narzedzia_lex = narzedzia_lex
        self.narzedzia_zakazane = narzedzia_zakazane
        self.katalog_pracy = katalog_pracy
        self.srodowisko_profilu = srodowisko_profilu
        self.log = log
        # Izolacja agenta: ustawienia zestawu (--settings, --setting-sources "") i piaskownica
        # z serwer.py (owijka: polecenie -> polecenie w bwrap).
        self.argumenty_zestawu = list(argumenty_zestawu)
        self.owijka = owijka or (lambda cmd: cmd)

    def _podstawa(self, prompt_plik, schemat, z_narzedziami, budzet_usd):
        cmd = [PROGRAM_CLAUDE, "-p",
               "--model", self.model,
               "--fallback-model", self.model_zapasowy,
               "--system-prompt-file", prompt_plik,
               *self.argumenty_zestawu,
               "--permission-mode", "dontAsk",
               # Wbudowane narzędzia CLI: przy przeszukiwaniu tylko ToolSearch (odroczone definicje MCP).
               "--tools", "ToolSearch" if z_narzedziami else "",
               "--no-session-persistence"]
        if schemat is not None:
            cmd += ["--json-schema", json.dumps(schemat, ensure_ascii=False)]
        if budzet_usd:
            cmd += ["--max-budget-usd", str(budzet_usd)]
        if z_narzedziami:
            cmd += ["--mcp-config", self.mcp, "--strict-mcp-config",
                    "--allowed-tools", *self.narzedzia_lex,
                    "--disallowed-tools", *self.narzedzia_zakazane]
        else:
            # Faza bez narzędzi: model ma pracować na materiale, który już
            # zebraliśmy. Odcięcie narzędzi jest jedynym pewnym sposobem —
            # zakaz w prompcie bywa omijany.
            cmd += ["--strict-mcp-config",
                    "--disallowed-tools", *(self.narzedzia_zakazane +
                                            self.narzedzia_lex)]
        return cmd

    def raz(self, polecenie_tekst, prompt_plik, schemat=None,
            limit_s=120, budzet_usd=None):
        """Jedno wywołanie bez narzędzi, odpowiedź w JSON."""
        cmd = self._podstawa(prompt_plik, schemat, False, budzet_usd)
        cmd = self.owijka(cmd + ["--output-format", "json", polecenie_tekst])
        proces = subprocess.run(cmd, cwd=self.katalog_pracy,
                                env=self.srodowisko_profilu(),
                                capture_output=True, text=True, timeout=limit_s)
        surowe = (proces.stdout or "") + (proces.stderr or "")
        if proces.returncode != 0:
            return None, surowe[:600]
        try:
            koperta = json.loads(proces.stdout)
        except json.JSONDecodeError:
            return None, proces.stdout[:600]
        return koperta, ""

    def strumien(self, polecenie_tekst, prompt_plik, limit_s):
        """Wywołanie Z narzędziami, strumień NDJSON na stdout."""
        cmd = self._podstawa(prompt_plik, None, True, None)
        cmd = self.owijka(cmd + ["--output-format", "stream-json", "--verbose", polecenie_tekst])
        return subprocess.Popen(cmd, cwd=self.katalog_pracy,
                                env=self.srodowisko_profilu(),
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                text=True, bufsize=1,
                                start_new_session=True)


# ── Schematy faz ────────────────────────────────────────────────────────────

SCHEMAT_ROZBIORU = {
    "type": "object",
    "additionalProperties": False,
    "required": ["wymiary", "ocena_okreslonosci", "okreslonosc_slownie",
                 "zbiory_planowane", "zlozone", "plan_rund", "pytanie"],
    "properties": {
        "wymiary": {
            "type": "array", "minItems": 1, "maxItems": 8,
            "description": "Rozłączne wątki, na które rozpada się pytanie. "
                           "Każdy musi dać się osobno wyszukać w bazie.",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["id", "nazwa", "rodzaj", "wartosc_rozpoznana"],
                "properties": {
                    "id": {"type": "string",
                           "description": "w1, w2, w3 — kolejno."},
                    "nazwa": {"type": "string", "minLength": 3,
                              "description": "Nazwa wątku po polsku."},
                    "rodzaj": {"enum": ["instytucja", "jednostka_redakcyjna",
                                        "podmiot", "czynnosc", "termin",
                                        "kwota", "sad", "dziedzina", "okres"]},
                    "wartosc_rozpoznana": {
                        "type": ["string", "null"],
                        "description": "Konkretna wartość, jeśli daje się "
                                       "odczytać z pytania (np. 'art. 646 "
                                       "Kodeksu cywilnego'); inaczej null. "
                                       "NIE zgadujesz.",
                    },
                },
            },
        },
        "ocena_okreslonosci": {
            "type": "number", "minimum": 0, "maximum": 1,
            "description": "0 = pytanie ogólne, 1 = w pełni określone.",
        },
        "okreslonosc_slownie": {
            "enum": ["ogolne", "czesciowo_okreslone", "okreslone"],
            "description": "Progi: <0.34 ogolne, <0.67 czesciowo_okreslone, "
                           ">=0.67 okreslone.",
        },
        "zbiory_planowane": {
            "type": "array", "minItems": 1, "maxItems": 4,
            "items": {"enum": list(REPOZYTORIA)},
        },
        "zlozone": {
            "type": "boolean",
            "description": "true wyłącznie wtedy, gdy wątków jest co najmniej "
                           "cztery ALBO pytanie łączy dwie różne dziedziny "
                           "prawa. Podnosi limit rund z 6 do 10.",
        },
        "plan_rund": {
            "type": "array", "maxItems": 10, "items": {"type": "string"},
            "description": "Po jednym zdaniu na planowaną rundę: co szukasz "
                           "i w którym zbiorze.",
        },
        "pytanie": {
            "type": ["object", "null"],
            "additionalProperties": False,
            "description": "Pytanie do użytkownika albo null. REGUŁA PROGOWA: "
                           "pytasz WYŁĄCZNIE wtedy, gdy odpowiedź ZMIENI ZBIÓR "
                           "wyników — czyli skieruje wyszukiwanie do innych "
                           "przepisów albo innych orzeczeń. Pytanie, które "
                           "tylko doprecyzuje OPIS wyników, jest zabronione: "
                           "wtedy zwracasz null i szukasz.",
            "required": ["tresc", "opcje", "czym_zmienia"],
            "properties": {
                "tresc": {"type": "string", "minLength": 1, "maxLength": 300},
                "opcje": {
                    "type": "array", "minItems": 2, "maxItems": 4,
                    "items": {
                        "type": "object", "additionalProperties": False,
                        "required": ["wartosc", "etykieta", "skutek"],
                        "properties": {
                            "wartosc": {"type": "string"},
                            "etykieta": {"type": "string", "maxLength": 80},
                            "skutek": {
                                "type": "string", "maxLength": 120,
                                "description": "Jak ta odpowiedź zmieni ZBIÓR "
                                               "wyników — które przepisy albo "
                                               "które orzeczenia wejdą.",
                            },
                        },
                    },
                },
                "czym_zmienia": {
                    "type": "string", "minLength": 1, "maxLength": 200,
                    "description": "Jakie zbiory albo filtry rozdziela "
                                   "odpowiedź. Bez tego pytanie jest odrzucane.",
                },
            },
        },
    },
}


def _do_postaci_drutowej(schemat: dict) -> dict:
    """Kontraktowy `schemat_analizy` → postać, którą przyjmuje wyjście
    strukturalne CLI.

    Zmierzone 05.09 na tym samym koncie i modelu:

    | postać schematu | wynik |
    |---|---|
    | z `$schema` | kod 1 po 1,4 s: „not a valid JSON Schema: no schema with key or ref …" |
    | z `if`/`then`, `oneOf`, `maxItems: 0` | kod 1 po 137,8 s: `error_max_structured_output_retries`, 7 tur |

    **Kontrakt się nie zmienia — zmienia się tylko postać na drucie.**
    Każdy więz zdjęty tutaj jest egzekwowany przez `walidator_u2`, który
    jest bramką po stronie serwera, a więc mocniejszy niż schemat:

    | zdjęte ze schematu | kto pilnuje |
    |---|---|
    | `if stanowisko=rozbiezne then required stanowiska` | naruszenie `usrednienie_rozbieznosci` |
    | `oneOf[zdanie, const "brak"]` w sekcjach warunkowych | naruszenie `budzet_nieoznaczony` (sekcja luki pusta bez jawnego „brak") |
    | `maxItems: 0` na `luka.przypisy` | naruszenie `przypis_spoza_rejestru` |
    """
    schemat.pop("$schema", None)
    schemat.pop("reguly_dodatkowe", None)

    def przejdz(w):
        if isinstance(w, list):
            return [przejdz(x) for x in w]
        if not isinstance(w, dict):
            return w
        w.pop("if", None)
        w.pop("then", None)
        if "oneOf" in w:
            warianty = w.pop("oneOf")
            odniesienie = next((x for x in warianty if "$ref" in x), None)
            stale = [x["const"] for x in warianty if "const" in x]
            if stale:
                # Odniesienia użyć się NIE da: `#/$defs/zdanie` wymaga
                # minLength 20 i zakończenia kropką, więc słowo „brak"
                # nigdy by go nie przeszło — a to jest jedyna dozwolona
                # postać pustej sekcji warunkowej (F10).
                w.pop("$ref", None)
                w["type"] = "string"
                w["minLength"] = 1
                w["maxLength"] = 400
                w["description"] = (
                    w.get("description", "") +
                    " Jedno zdanie po polsku zakonczone kropka ALBO doslownie "
                    "%s, gdy sekcji nie ma." % " / ".join(
                        "'%s'" % s for s in stale)).strip()
            elif odniesienie:
                w.update(odniesienie)
            else:
                w["type"] = "string"
        if w.get("type") == "array" and w.get("maxItems") == 0:
            w["maxItems"] = 1
            w["description"] = (w.get("description", "") +
                                " Ta tablica MUSI byc pusta.").strip()
        return {k: przejdz(v) for k, v in w.items()}

    return przejdz(schemat)


def bledy_schematu(analiza, schemat_pelny: dict, limit: int = 8):
    """Sprawdza omówienie wobec PEŁNEGO schematu z kontraktu — razem z `if`/
    `then` (rozbieżność wymaga dwóch stanowisk), `oneOf` (sekcja warunkowa albo
    zdanie, albo dosłowne `brak`) i `maxItems: 0` (luka bez przypisów).

    Dlaczego po stronie serwera, a nie przez `--json-schema`: wyjście
    strukturalne CLI tego schematu nie unosi. Zmierzone 05.09, ten sam model
    i konto, trzy postacie schematu:

    | postać | wynik |
    |---|---|
    | z `$schema` | kod 1 po 1,4 s — CLI odrzuca sam schemat |
    | postać drutowa (odniesienia + wzorce) | 189,2 s, `error_max_structured_output_retries`, 6 tur |
    | płaska, bez wzorców i odniesień | 17,9 s, `error_max_structured_output_retries`, 6 tur |

    Ponowienia CLI nie wystawiają na zewnątrz ani jednego komunikatu o tym,
    czego modelowi zabrakło — użytkownik dostawał wyniki bez jednego zdania
    omówienia i bez powodu. Kontrola serwerowa mówi wprost, co jest nie tak,
    i pozwala oddać modelowi jedną rundę poprawki z listą błędów.
    """
    try:
        import jsonschema
    except ImportError:
        return []
    walidator = jsonschema.Draft202012Validator(schemat_pelny)
    bledy = []
    for blad in sorted(walidator.iter_errors(analiza), key=lambda b: b.path):
        sciezka = ".".join(str(c) for c in blad.path) or "(korzen)"
        bledy.append("%s: %s" % (sciezka, blad.message[:160]))
        if len(bledy) >= limit:
            break
    return bledy


def _dolóż_pola_ramki(schemat: dict) -> dict:
    """Dokłada dwa pola ramki `lex.analiza`, których kontrakt nie trzyma
    w `schemat_analizy`, bo tam opisuje same sekcje. Muszą trafić do OBU
    postaci — inaczej kontrola serwerowa zgłasza je jako pola nadmiarowe
    we własnym wyjściu (zmierzone 05.09)."""
    schemat["properties"]["kolejnosc_repozytoriow"] = {
        "type": "array", "minItems": 4, "maxItems": 4,
        "items": {"enum": list(REPOZYTORIA)},
        "description": "Kolejność, w jakiej użytkownik ma zobaczyć cztery "
                       "repozytoria. Ustalasz ją TY, nie kod. Wszystkie "
                       "cztery, także puste.",
    }
    schemat["properties"]["budzet_niepelny"] = {
        "type": "boolean",
        "description": "true, gdy w materiale stoi adnotacja, że budżet nie "
                       "objął całości. Wtedy sekcja luki musi to powiedzieć.",
    }
    schemat["required"] = list(schemat["required"]) + \
        ["kolejnosc_repozytoriow", "budzet_niepelny"]
    return schemat


def schemat_analizy(kontrakt: dict) -> dict:
    """Postać DRUTOWA — ta jedzie do modelu w poleceniu jako opis wyjścia.
    Objętość 4–6 zdań wymuszona STRUKTURĄ (cztery sekcje obowiązkowe i dwie
    warunkowe, po jednym zdaniu), nie prośbą w prompcie."""
    baza = (kontrakt or {}).get("schemat_analizy")
    if not baza:
        raise RuntimeError("kontrakt.json nie zawiera schemat_analizy")
    return _dolóż_pola_ramki(_do_postaci_drutowej(json.loads(json.dumps(baza))))


def schemat_analizy_pelny(kontrakt: dict) -> dict:
    """Postać PEŁNA — zostaje na serwerze i rozstrzyga o przyjęciu odpowiedzi.
    Zachowuje `if`/`then`, `oneOf` i `maxItems: 0` z kontraktu; zdejmuje tylko
    `$schema` (biblioteka bierze wersję z klasy walidatora)."""
    baza = (kontrakt or {}).get("schemat_analizy")
    if not baza:
        raise RuntimeError("kontrakt.json nie zawiera schemat_analizy")
    schemat = json.loads(json.dumps(baza))
    schemat.pop("$schema", None)
    schemat.pop("reguly_dodatkowe", None)
    return _dolóż_pola_ramki(schemat)


# ── Faza 1: rozbiór ─────────────────────────────────────────────────────────

def faza_rozbior(sesja: Sesja, wyw: Wywolywacz, prompt_plik: str) -> bool:
    sesja.stan = "rozbior"
    polecenie = (
        "FAZA 1 — ROZBIÓR.\n\n"
        "PYTANIE UŻYTKOWNIKA:\n%s\n\n"
        "Rozłóż je na wątki, oceń określoność i zaplanuj rundy. "
        "Nie wyszukujesz — nie masz teraz narzędzi.\n"
        "Pytanie do użytkownika zadajesz TYLKO, gdy odpowiedź zmieni ZBIÓR "
        "wyników. W tej sesji zadano dotąd %d z %d pytań.\n"
        "Zwróć JSON zgodny ze schematem."
        % (sesja.fraza, sesja.pytan_sesja, sesja.budzet["pytania_maks_sesja"]))
    koperta, blad = wyw.raz(polecenie, prompt_plik, SCHEMAT_ROZBIORU,
                            limit_s=sesja.budzet["czas_rozbioru_s"],
                            budzet_usd=sesja.budzet["max_budget_usd"] / 4)
    sesja.zuzycie["wywolan_modelu"] += 1
    if koperta is None:
        sesja.log("rozmowa %s rozbior nieudany: %s" % (sesja.id[:8], blad[:200]))
        # Rozbiór jest pomocą, nie warunkiem. Bez niego idziemy w jedną rundę
        # po całej frazie — użytkownik dostanie wynik, nie komunikat o awarii.
        sesja.wymiary = [{"id": "w1", "nazwa": sesja.fraza[:120],
                          "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                          "_pokryty": False}]
        sesja.emituj("lex.rozbior", {
            "wymiary": [{k: v for k, v in w.items() if not k.startswith("_")}
                        for w in sesja.wymiary],
            "ocena_okreslonosci": 0.5,
            "okreslonosc_slownie": "czesciowo_okreslone",
            "zbiory_planowane": list(REPOZYTORIA),
            "zlozone": False,
            "plan_rund": ["runda 1 — cała fraza we wszystkich zbiorach"],
        })
        return True

    _zlicz_zuzycie(sesja, koperta)
    dane = _wytnij_json(koperta.get("result") or "")
    if not dane:
        sesja.wymiary = [{"id": "w1", "nazwa": sesja.fraza[:120],
                          "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                          "_pokryty": False}]
    else:
        sesja.wymiary = [dict(w, _pokryty=False)
                         for w in (dane.get("wymiary") or [])]
        sesja.zlozone = bool(dane.get("zlozone"))
        if sesja.zlozone:
            sesja.rund_maks = sesja.budzet["rundy_maks_zlozone"]
    if not sesja.wymiary:
        sesja.wymiary = [{"id": "w1", "nazwa": sesja.fraza[:120],
                          "rodzaj": "instytucja", "wartosc_rozpoznana": None,
                          "_pokryty": False}]

    sesja.emituj("lex.rozbior", {
        "wymiary": [{k: v for k, v in w.items() if not k.startswith("_")}
                    for w in sesja.wymiary],
        "ocena_okreslonosci": (dane or {}).get("ocena_okreslonosci", 0.5),
        "okreslonosc_slownie": (dane or {}).get("okreslonosc_slownie",
                                                "czesciowo_okreslone"),
        "zbiory_planowane": (dane or {}).get("zbiory_planowane",
                                             list(REPOZYTORIA)),
        "zlozone": sesja.zlozone,
        "plan_rund": (dane or {}).get("plan_rund") or [],
    })

    pytanie = (dane or {}).get("pytanie")
    if pytanie and _pytanie_dopuszczalne(sesja, pytanie):
        sesja.pytan_sesja += 1
        sesja.stan = "dopytanie"
        sesja.pytanie_biezace = {
            "id_pytania": "p%d" % sesja.pytan_sesja,
            "tresc": pytanie["tresc"],
            "opcje": pytanie["opcje"],
            "czy_mozna_pominac": True,
            "pole_wlasne": True,
            "zmienia_zbior": True,
            "czym_zmienia": pytanie["czym_zmienia"],
            "numer_pytania": sesja.pytan_sesja,
        }
        sesja.emituj("lex.pytanie", dict(sesja.pytanie_biezace))
        return _czekaj_na_odpowiedz(sesja)
    return True


def _pytanie_dopuszczalne(sesja: Sesja, pytanie: dict) -> bool:
    """Bramka progowa po stronie serwera. Prompt prosi, serwer sprawdza."""
    if sesja.pytan_sesja >= sesja.budzet["pytania_maks_sesja"]:
        sesja.log("rozmowa %s pytanie odrzucone: limit %d na sesje"
                  % (sesja.id[:8], sesja.budzet["pytania_maks_sesja"]))
        return False
    opcje = pytanie.get("opcje") or []
    if not (2 <= len(opcje) <= 4):
        sesja.log("rozmowa %s pytanie odrzucone: %d opcji (wymagane 2-4)"
                  % (sesja.id[:8], len(opcje)))
        return False
    if not (pytanie.get("czym_zmienia") or "").strip():
        sesja.log("rozmowa %s pytanie odrzucone: brak czym_zmienia"
                  % sesja.id[:8])
        return False
    # Każda opcja musi powiedzieć, co zmienia w ZBIORZE. Opcja bez skutku
    # to pytanie o opis, nie o zbiór.
    for o in opcje:
        if not (o.get("skutek") or "").strip():
            sesja.log("rozmowa %s pytanie odrzucone: opcja bez skutku"
                      % sesja.id[:8])
            return False
    return True


def _czekaj_na_odpowiedz(sesja: Sesja) -> bool:
    """Czeka na `lex.odpowiedz_na_pytanie`. Po `pytanie_ttl_s` przechodzi
    do wyszukiwania wariantowego — użytkownik nie zostaje z pustym ekranem."""
    koniec = time.time() + sesja.budzet["pytanie_ttl_s"]
    with sesja.zdarzenie:
        while sesja.odpowiedz_uzytkownika is None and not sesja.zamknieta:
            pozostalo = koniec - time.time()
            if pozostalo <= 0:
                break
            sesja.zdarzenie.wait(min(pozostalo, 1.0))
        odp = sesja.odpowiedz_uzytkownika
    if odp is None or odp.get("pominieto"):
        sesja.wariantowe = True
        sesja.log("rozmowa %s wyszukiwanie WARIANTOWE (pytanie %s)"
                  % (sesja.id[:8], "pominiete" if odp else "bez odpowiedzi"))
    else:
        sesja.fraza = "%s\n\nDOPRECYZOWANIE UŻYTKOWNIKA: %s" % (
            sesja.fraza, odp.get("wybrana_opcja") or odp.get("tekst") or "")
    sesja.stan = "odpowiedz_uzytkownika"
    sesja.pytanie_biezace = None
    return True


# ── Faza 2: przeszukiwanie ze strumienia ────────────────────────────────────

def faza_przeszukiwanie(sesja: Sesja, wyw: Wywolywacz, prompt_plik: str,
                        mapa_skrotow: dict) -> str:
    sesja.stan = "przeszukiwanie"
    sesja.start_przeszukiwania = time.time()
    polecenie = _polecenie_przeszukiwania(sesja)
    limit = sesja.budzet["czas_calkowity_s"] + 30
    try:
        proces = wyw.strumien(polecenie, prompt_plik, limit)
    except Exception as blad:  # noqa: BLE001
        sesja.blad("api_niedostepne", "Nie udało się uruchomić wyszukiwania.")
        sesja.log("rozmowa %s strumien nie wstal: %s" % (sesja.id[:8], blad))
        return "budzet"
    sesja.proces = proces

    powod = None
    czekajace = {}          # tool_use_id -> (narzedzie, argumenty, czas)
    straznik = threading.Thread(target=_straznik_czasu,
                                args=(sesja, proces), daemon=True)
    straznik.start()
    try:
        for linia in proces.stdout:
            linia = linia.strip()
            if not linia:
                continue
            try:
                zdarzenie = json.loads(linia)
            except json.JSONDecodeError:
                continue
            _obsluz_zdarzenie(sesja, zdarzenie, czekajace, mapa_skrotow)
            powod = sesja.sprawdz_stop()
            if powod:
                sesja.log("rozmowa %s STOP=%s po rundzie %d (%.1f s)"
                          % (sesja.id[:8], powod, sesja.rundy, sesja.uplynelo()))
                _zabij(sesja, proces)
                break
    finally:
        try:
            proces.stdout.close()
        except Exception:  # noqa: BLE001
            pass
        if proces.poll() is None:
            _zabij(sesja, proces)
        proces.wait(timeout=10)
        sesja.proces = None

    if powod is None:
        # Model skończył sam. Powód nazywamy po tym, co faktycznie zaszło —
        # nie wpisujemy „pokrycie" tylko dlatego, że proces wyszedł zerem.
        powod = sesja.sprawdz_stop() or (
            "pokrycie" if sesja._pokrycie_pelne() else "brak_postepu")
    return powod


def _polecenie_przeszukiwania(sesja: Sesja) -> str:
    watki = "\n".join(
        "  %s. %s (%s)%s" % (w["id"], w["nazwa"], w["rodzaj"],
                             " = %s" % w["wartosc_rozpoznana"]
                             if w.get("wartosc_rozpoznana") else "")
        for w in sesja.wymiary)
    czesci = [
        "FAZA 3 — PRZESZUKIWANIE.",
        "",
        "PYTANIE UŻYTKOWNIKA:",
        sesja.fraza,
        "",
        "WĄTKI DO POKRYCIA (każdy musi dostać co najmniej jedno trafienie):",
        watki,
        "",
        "BUDŻET TEJ TURY: najwyżej %d rund, najwyżej %d s, najwyżej %d "
        "wywołań narzędzi." % (sesja.rund_maks,
                               sesja.budzet["czas_calkowity_s"],
                               sesja.budzet["wywolan_szukaj_maks"]),
        "Jedna runda = jedno wywołanie narzędzia bazy. Po każdym wywołaniu "
        "oceniasz zwrot i decydujesz, czego brakuje.",
        "",
        "NARZĘDZIA BAZY — masz dokładnie te sześć i żadnych innych. Nazwy "
        "przepisujesz co do znaku; narzędzia o innej nazwie NIE ISTNIEJE "
        "i jego wywołanie jest stratą rundy:",
        "  lex_pakiet(fraza, limit_przepisy, limit_orzeczenia, limit_komentarze)"
        " — przepisy, orzecznictwo i komentarze naraz; tym zaczynasz",
        "  lex_szukaj(fraza, typ, limit) — typ: 'orzeczenie' | 'artykul' "
        "| 'komentarz'",
        "  lex_artykul(akt, numer) — dokładne brzmienie jednostki; akt pełną "
        "nazwą",
        "  lex_orzecznictwo(sygnatura, fraza, limit)",
        "  lex_komentarz(akt, numer, fraza)",
        "  lex_wiernosc_cytatu(teza_pisma, sygnatura)",
        "Serwer liczy rundy i czas SAM i przerwie bieg po limicie — dlatego "
        "najważniejsze wątki bierz w pierwszych rundach.",
        "",
        "Nie pisz omówienia. Omówienie powstaje w osobnej fazie, na materiale, "
        "który tu zbierzesz. Twoim zadaniem jest POKRYCIE wątków.",
    ]
    if sesja.wariantowe:
        czesci += ["", "UWAGA: użytkownik pominął pytanie doprecyzowujące. "
                       "Prowadzisz WYSZUKIWANIE WARIANTOWE — pokrywasz KAŻDY "
                       "z możliwych wariantów osobną rundą, żaden nie wypada."]
    return "\n".join(czesci)


def _straznik_czasu(sesja: Sesja, proces):
    """Limit czasu musi zadziałać także wtedy, gdy model milczy i strumień
    nie przynosi ani jednej linii — pętla po `stdout` nie ma wtedy okazji
    sprawdzić warunku."""
    granica = sesja.budzet["czas_calkowity_s"]
    pierwszy = sesja.budzet["czas_do_pierwszego_wyniku_s"]
    ostrzegl = False
    while proces.poll() is None:
        time.sleep(0.5)
        uplyw = sesja.uplynelo()
        if not ostrzegl and uplyw >= pierwszy and \
                sesja.pierwsze_trafienia_o is None:
            ostrzegl = True
            sesja.emituj("lex.postep_wyszukiwania", {
                "numer_rundy": max(sesja.rundy, 1),
                "rund_maks": sesja.rund_maks,
                "zapytanie_wykonane": {},
                "liczba_trafien": 0, "liczba_nowych": 0,
                "opis": "po %d s baza nie oddała jeszcze żadnego trafienia — "
                        "szukam dalej" % pierwszy,
                "wymiary_pokryte": [],
                "czas_od_startu_ms": int(uplyw * 1000),
            })
        if uplyw > granica:
            sesja.log("rozmowa %s straznik czasu: %.1f s > %d s"
                      % (sesja.id[:8], uplyw, granica))
            _zabij(sesja, proces)
            return


def _zabij(sesja: Sesja, proces):
    """Kończymy PO PID własnej grupy procesów, nigdy wzorcem nazwy."""
    if proces.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proces.pid), signal.SIGTERM)
        sesja.log("rozmowa %s SIGTERM do grupy pid=%d"
                  % (sesja.id[:8], proces.pid))
    except Exception:  # noqa: BLE001
        try:
            proces.terminate()
        except Exception:  # noqa: BLE001
            pass
    for _ in range(20):
        if proces.poll() is not None:
            return
        time.sleep(0.1)
    try:
        os.killpg(os.getpgid(proces.pid), signal.SIGKILL)
        sesja.log("rozmowa %s SIGKILL do grupy pid=%d"
                  % (sesja.id[:8], proces.pid))
    except Exception:  # noqa: BLE001
        pass


def _obsluz_zdarzenie(sesja, zdarzenie, czekajace, mapa_skrotow):
    typ = zdarzenie.get("type")
    if typ == "assistant":
        for blok in _bloki(zdarzenie):
            if blok.get("type") != "tool_use":
                continue
            nazwa = (blok.get("name") or "").split("__")[-1]
            czekajace[blok.get("id")] = (nazwa, blok.get("input") or {},
                                         time.time())
        return
    if typ == "user":
        for blok in _bloki(zdarzenie):
            if blok.get("type") != "tool_result":
                continue
            _wynik_narzedzia(sesja, blok, czekajace, mapa_skrotow)
        return
    if typ == "result":
        _zlicz_zuzycie(sesja, zdarzenie)


def _bloki(zdarzenie):
    wiadomosc = zdarzenie.get("message") or {}
    tresc = wiadomosc.get("content")
    if isinstance(tresc, list):
        return [b for b in tresc if isinstance(b, dict)]
    return []


def _wynik_narzedzia(sesja, blok, czekajace, mapa_skrotow):
    nazwa, argumenty, start = czekajace.pop(
        blok.get("tool_use_id"), ("nieznane", {}, time.time()))
    tekst = _tekst_wyniku(blok)

    if nazwa not in NARZEDZIA_BAZY:
        # Narzędzie pomocnicze albo nazwa wymyślona przez model. Baza nie
        # została odpytana, więc to nie jest runda i nie kosztuje budżetu.
        # Mówimy o tym w strumieniu, żeby błądzenie modelu było widoczne,
        # a nie ciche.
        sesja.emituj("lex.postep_wyszukiwania", {
            "numer_rundy": max(sesja.rundy, 1),
            "rund_maks": sesja.rund_maks,
            "zapytanie_wykonane": {"narzedzie": nazwa, "argumenty": argumenty},
            "liczba_trafien": 0, "liczba_nowych": 0,
            "opis": "pominięto wywołanie %s — to nie jest narzędzie bazy "
                    "Danaco LEX; runda nie została policzona" % nazwa,
            "wymiary_pokryte": [],
            "czas_od_startu_ms": int(sesja.uplynelo() * 1000),
        })
        sesja.log("rozmowa %s wywolanie spoza bazy: %r (runda nie liczona)"
                  % (sesja.id[:8], nazwa))
        return

    rekordy = rekordy_z_wyniku(tekst, mapa_skrotow)

    sesja.rundy += 1
    sesja.zuzycie["wywolan_szukaj"] += 1
    nowe_wg_rep = {}
    for rek in rekordy:
        if sesja.rejestr.dodaj(rek):
            nowe_wg_rep.setdefault(rek["repozytorium"], []).append(rek)
    liczba_nowych = sum(len(v) for v in nowe_wg_rep.values())

    if liczba_nowych == 0:
        sesja.rundy_bez_postepu += 1
    else:
        sesja.rundy_bez_postepu = 0
        if sesja.pierwsze_trafienia_o is None:
            sesja.pierwsze_trafienia_o = sesja.uplynelo()

    pokryte = _odswiez_pokrycie(sesja, rekordy)

    zapytanie = {"narzedzie": nazwa,
                 "zapytanie": argumenty.get("fraza") or
                              argumenty.get("sygnatura") or
                              argumenty.get("numer") or "",
                 "argumenty": argumenty,
                 "zbiory": _zbiory_narzedzia(nazwa, argumenty),
                 "filtry": {},
                 "limit": argumenty.get("limit") or
                          sesja.budzet["limit_domyslny"],
                 "od": 0,
                 "trafien": len(rekordy)}
    sesja.zapytania.append(zapytanie)

    sesja.emituj("lex.postep_wyszukiwania", {
        "numer_rundy": sesja.rundy,
        "rund_maks": sesja.rund_maks,
        "zapytanie_wykonane": zapytanie,
        "liczba_trafien": len(rekordy),
        "liczba_nowych": liczba_nowych,
        "opis": "runda %d/%d — %s: %s" % (
            sesja.rundy, sesja.rund_maks, nazwa,
            (zapytanie["zapytanie"] or "materiał do zagadnienia")[:120]),
        "wymiary_pokryte": pokryte,
        "czas_od_startu_ms": int(sesja.uplynelo() * 1000),
    })

    for rep, lista in nowe_wg_rep.items():
        sesja.emituj("lex.trafienia_czastkowe", {
            "repozytorium": rep,
            "numer_rundy": sesja.rundy,
            "rekordy": lista,
            # API oddaje dziś tylko liczby z okna — liczby z bazy nie znamy
            # i NIE podstawiamy pod nią długości tablicy (kontrakt § 3).
            "liczba_wszystkich_w_repozytorium": None,
            "zakres_liczby": "okno",
            "pokazano_od": len(sesja.rejestr.wedlug_repozytorium(rep)) - len(lista),
            "przyrostowo": True,
        })


def _tekst_wyniku(blok) -> str:
    tresc = blok.get("content")
    if isinstance(tresc, str):
        return tresc
    if isinstance(tresc, list):
        return "\n".join(c.get("text") or "" for c in tresc
                         if isinstance(c, dict))
    return ""


def _zbiory_narzedzia(nazwa, argumenty):
    if nazwa == "lex_artykul":
        return ["przepisy"]
    if nazwa == "lex_orzecznictwo":
        return ["orzecznictwo"]
    if nazwa == "lex_komentarz":
        return ["komentarze"]
    if nazwa == "lex_pakiet":
        return ["przepisy", "orzecznictwo", "komentarze"]
    if nazwa == "lex_szukaj":
        return {"orzeczenie": ["orzecznictwo"], "artykul": ["przepisy"],
                "komentarz": ["komentarze"]}.get(
            argumenty.get("typ") or "orzeczenie", ["orzecznictwo"])
    return []


def _odswiez_pokrycie(sesja, rekordy):
    """Wątek uznajemy za pokryty, gdy jego słowa nośne występują w treści
    któregoś z nowych trafień. To heurystyka serwerowa — model nie deklaruje
    pokrycia, bo deklaracja modelu nie jest dowodem."""
    tekst = " ".join(str(r.get("teza") or "") + " " + str(r.get("tekst") or "")
                     + " " + str(r.get("tytul") or "") + " "
                     + str(r.get("tresc") or "")
                     for r in rekordy)
    # Porównanie po RDZENIU, nie po całym słowie: „przedawnienie" i
    # „przedawnieniu" to ten sam wątek. Porównanie dosłowne przepuszczało
    # pokrycie tylko przy przypadkowej zgodności przypadka — ta sama pułapka
    # co klasa znaków bez wielkich liter polskich z § 7 specyfikacji.
    rdzenie_trafien = {_rdzen(t) for t in walidator_u2._tokeny(tekst)}
    pokryte_teraz = []
    for w in sesja.wymiary:
        if w.get("_pokryty"):
            continue
        cel = "%s %s" % (w.get("nazwa") or "", w.get("wartosc_rozpoznana") or "")
        rdzenie_celu = {_rdzen(t) for t in walidator_u2._tokeny(cel)}
        if not rdzenie_celu:
            continue
        wspolne = rdzenie_celu & rdzenie_trafien
        if len(wspolne) >= max(1, min(2, len(rdzenie_celu))):
            w["_pokryty"] = True
            pokryte_teraz.append(w["id"])
    return pokryte_teraz


def _rdzen(token: str) -> str:
    """Sześć pierwszych znaków tokenu. Prymitywne, ale znosi polską fleksję
    na tyle, na ile potrzeba do stwierdzenia, że wątek dostał trafienie."""
    return token[:6]


# ── Faza 3: analiza ─────────────────────────────────────────────────────────

def faza_analiza(sesja: Sesja, wyw: Wywolywacz, prompt_plik: str,
                 schemat: dict, prompt_analizy: str) -> dict:
    sesja.stan = "selekcja"
    sesja.rejestr.zamrozony = True
    material, niepelny = _material_dla_modelu(sesja)
    sesja.rejestr.material_niepelny = niepelny
    sesja.stan = "odpowiedz"

    if not len(sesja.rejestr):
        # Bez materiału nie ma czego omawiać. Wołanie modelu byłoby proszeniem
        # go o zdania bez źródeł — czyli o dokładnie to, czego zabrania U2.
        # Zmierzone 05.09: taki bieg kręcił się 240 s i kończył przekroczeniem
        # czasu, a użytkownik widział „awarię silnika" zamiast prawdy.
        sesja.log("rozmowa %s pusty rejestr — faza omowienia pominieta"
                  % sesja.id[:8])
        sesja.emituj("lex.analiza", {
            "sekcje": _sekcje_brak(),
            "rejestr_przypisow": [],
            "kolejnosc_repozytoriow": list(REPOZYTORIA),
            "wariantowe": sesja.wariantowe,
            "budzet_niepelny": False,
            "zastrzezenie": "To nie jest porada prawna.",
            "walidacja": {"u2": "przeszla", "poprawek": 0},
        })
        sesja.blad("api_niedostepne",
                   "Baza nie zwróciła materiału do tego zapytania, więc "
                   "omówienie nie powstało. Spróbuj innego sformułowania.",
                   mozna_ponowic=True)
        return {"ok": False, "walidacja": None, "powod": "pusty_rejestr"}

    polecenie = _polecenie_analizy(sesja, material, niepelny, schemat)
    analiza, wynik_walidacji, poprawek = None, None, 0
    for proba in range(sesja.budzet["poprawek_walidatora_maks"] + 1):
        # Bez `--json-schema`: schemat jedzie w poleceniu, a wymuszamy go
        # sami (patrz `bledy_schematu`). Structured output CLI tego schematu
        # nie unosi i nie mówi, dlaczego.
        try:
            koperta, blad = wyw.raz(
                polecenie, prompt_analizy, None,
                limit_s=sesja.budzet["czas_analizy_s"],
                budzet_usd=sesja.budzet["max_budget_usd"] / 2)
        except subprocess.TimeoutExpired:
            # Przekroczony czas omówienia to NIE jest awaria silnika: wyniki
            # z bazy są kompletne i mają zostać na ekranie. Kończymy pętlę
            # poprawek i schodzimy do jawnego „brak" niżej.
            sesja.log("rozmowa %s omowienie przekroczylo %d s"
                      % (sesja.id[:8], sesja.budzet["czas_analizy_s"]))
            koperta, blad = None, "przekroczony czas fazy omowienia"
        sesja.zuzycie["wywolan_modelu"] += 1
        if koperta is None:
            sesja.log("rozmowa %s analiza nieudana (CLI): %s"
                      % (sesja.id[:8], blad[:400]))
            break
        _zlicz_zuzycie(sesja, koperta)
        kandydat = _wytnij_json(koperta.get("result") or "")
        if not kandydat:
            sesja.log("rozmowa %s analiza bez JSON: subtype=%r result=%r"
                      % (sesja.id[:8], koperta.get("subtype"),
                         str(koperta.get("result"))[:400]))
            break
        analiza = kandydat
        bledy = bledy_schematu(kandydat, sesja.schemat_pelny or schemat)
        wynik_walidacji = walidator_u2.sprawdz(kandydat,
                                               sesja.rejestr.do_walidatora())
        wynik_walidacji["bledy_schematu"] = bledy
        if wynik_walidacji["ok"] and not bledy:
            break
        wynik_walidacji["ok"] = False
        # `poprawek` to liczba RUND POPRAWKI, nie prob. Kontrakt dopuszcza
        # 0..1; liczenie prob dawalo 2 i lamalo wlasny kontrakt.
        poprawek = proba
        if proba >= sesja.budzet["poprawek_walidatora_maks"]:
            break
        sesja.log("rozmowa %s odrzucone (schemat: %d, U2: %s) — runda poprawki"
                  % (sesja.id[:8], len(bledy),
                     ", ".join(wynik_walidacji["kody"]) or "-"))
        polecenie = _polecenie_poprawki(polecenie, wynik_walidacji)

    if analiza is None or wynik_walidacji is None or not wynik_walidacji["ok"]:
        # Twarde odrzucenie: sekcje idą jako „brak", wyniki repozytoriów
        # ZOSTAJĄ widoczne — pochodzą z bazy, nie z modelu.
        sesja.emituj("lex.analiza", {
            "sekcje": _sekcje_brak(),
            "rejestr_przypisow": [],
            "kolejnosc_repozytoriow": list(REPOZYTORIA),
            "wariantowe": sesja.wariantowe,
            "budzet_niepelny": niepelny,
            "zastrzezenie": "To nie jest porada prawna.",
            "walidacja": {"u2": "nieudana", "poprawek": poprawek},
        })
        kody = (wynik_walidacji or {}).get("kody") or ["brak_odpowiedzi_modelu"]
        sesja.blad("walidacja_nieudana",
                   "Omówienie nie przeszło kontroli źródeł (%s). Wyniki "
                   "wyszukiwania poniżej pochodzą z bazy i są kompletne."
                   % ", ".join(kody), mozna_ponowic=True)
        return {"ok": False, "walidacja": wynik_walidacji}

    sesja.emituj("lex.analiza", {
        "sekcje": {k: v for k, v in analiza.items()
                   if k in walidator_u2.SEKCJE_WSZYSTKIE},
        "rejestr_przypisow": _rejestr_przypisow(analiza),
        "kolejnosc_repozytoriow": analiza.get("kolejnosc_repozytoriow")
                                  or list(REPOZYTORIA),
        "wariantowe": sesja.wariantowe,
        "budzet_niepelny": bool(analiza.get("budzet_niepelny")),
        "zastrzezenie": "To nie jest porada prawna.",
        "walidacja": {"u2": "przeszla", "poprawek": poprawek},
    })
    return {"ok": True, "walidacja": wynik_walidacji}


def _sekcje_brak():
    puste = {"zdanie": "brak", "obecna": False}
    return {"ustalenie": puste, "podstawa": puste, "warunek": puste,
            "orzecznictwo": puste, "luka": puste, "kierunek": puste}


def _rejestr_przypisow(analiza):
    wynik, widziane = [], set()
    for nazwa in walidator_u2.SEKCJE_WSZYSTKIE:
        sekcja = analiza.get(nazwa)
        if not isinstance(sekcja, dict):
            continue
        for p in sekcja.get("przypisy") or []:
            klucz = (p.get("nr"), p.get("trafienie"))
            if klucz in widziane:
                continue
            widziane.add(klucz)
            wynik.append({"nr": p.get("nr"),
                          "identyfikator_stabilny": p.get("trafienie")})
    return wynik


def _material_dla_modelu(sesja: Sesja):
    """Przepisy i tezy IDĄ W CAŁOŚCI. Ucinamy dopiero, gdy budżet znaków się
    kończy — i wtedy mówimy o tym modelowi wprost, żeby zaznaczył to
    w omówieniu (§ 8 specyfikacji). Nigdy nie ucinamy pojedynczej jednostki."""
    limit_znakow = sesja.budzet["tokeny_material_maks"] * 3
    czesci, uzyte, pominietych = [], 0, 0
    kolejnosc = ["przepisy", "orzecznictwo", "komentarze", "linie"]
    for rep in kolejnosc:
        rekordy = sesja.rejestr.wedlug_repozytorium(rep)
        if not rekordy:
            continue
        czesci.append("\n### %s (%d)" % (rep.upper(), len(rekordy)))
        for rek in rekordy:
            blok = _blok_materialu(rep, rek)
            if uzyte + len(blok) > limit_znakow:
                pominietych += 1
                continue
            czesci.append(blok)
            uzyte += len(blok)
    return "\n".join(czesci), pominietych > 0


def _blok_materialu(rep: str, rek: dict) -> str:
    ident = rek["identyfikator_stabilny"]
    if rep == "przepisy":
        return ("\n[%s] %s, %s — %s\n%s\n"
                % (ident, rek.get("akt", ""), rek.get("jednostka", ""),
                   rek.get("tytul", ""), rek.get("tekst", "")))
    if rep == "orzecznictwo":
        tresc = rek.get("teza") or rek.get("fragment") or ""
        oznaczenie = "TEZA" if rek.get("teza") else "FRAGMENT UZASADNIENIA"
        return ("\n[%s] %s, %s, %s (%s)\n%s: %s\n"
                % (ident, rek.get("sad", ""), rek.get("rodzaj", ""),
                   rek.get("sygnatura", ""), rek.get("data", ""),
                   oznaczenie, tresc))
    if rep == "komentarze":
        return ("\n[%s] komentarz do art. %s %s — %s\n%s\n"
                % (ident, rek.get("numer", ""), rek.get("akt", ""),
                   rek.get("autor", ""), rek.get("tresc", "")))
    return ("\n[%s] linia orzecznicza: %s\n%s\n"
            % (ident, rek.get("tytul", ""), rek.get("omowienie_pelne", "")))


def _polecenie_analizy(sesja: Sesja, material: str, niepelny: bool,
                       schemat: dict) -> str:
    czesci = [
        "FAZA 5 — OMÓWIENIE.",
        "",
        "PYTANIE UŻYTKOWNIKA:",
        sesja.fraza,
        "",
        "MATERIAŁ POBRANY Z BAZY W TEJ SESJI. To jest JEDYNE dopuszczalne "
        "źródło. Każda sygnatura, każdy artykuł i każdy cytat w Twoim "
        "omówieniu musi pochodzić stąd. Identyfikator w nawiasie "
        "kwadratowym jest wartością pola `trafienie` w przypisie.",
        material or "(baza nie zwróciła materiału)",
        "",
        "Nie masz narzędzi. Niczego nie dopisujesz z pamięci.",
    ]
    if niepelny:
        czesci += ["", "UWAGA: budżet nie objął całego zebranego materiału. "
                       "Ustaw `budzet_niepelny` na true i powiedz o tym "
                       "w sekcji luki."]
    if sesja.wariantowe:
        czesci += ["", "UWAGA: użytkownik pominął pytanie doprecyzowujące. "
                       "Wyszukiwanie było wariantowe — powiedz w sekcji "
                       "kierunku, który wariant zawęzi wynik."]
    czesci += [
        "",
        "SCHEMAT WYJŚCIA. Zwracasz obiekt JSON dokładnie tej postaci — bez "
        "tekstu obok, bez płotków, bez pól spoza schematu. Serwer sprawdza go "
        "maszynowo i odrzuca odpowiedź niezgodną:",
        json.dumps(schemat, ensure_ascii=False, indent=1),
        "",
        "Sześć sekcji, po jednym zdaniu każda. Sekcje `ustalenie`, `podstawa`, "
        "`warunek` i `orzecznictwo` mają co najmniej jeden przypis. Sekcja "
        "`luka` nie ma przypisów. Przy `stanowisko: \"rozbiezne\"` podajesz "
        "co najmniej dwa `stanowiska`.",
    ]
    return "\n".join(czesci)


def _polecenie_poprawki(polecenie: str, wynik: dict) -> str:
    linie = ["  - niezgodnosc ze schematem, %s" % b
             for b in wynik.get("bledy_schematu") or []]
    linie += ["  - %s w sekcji %s: %s (%s)" % (n["kod"], n["sekcja"],
                                               n["szczegol"][:70], n["opis"])
              for n in wynik["naruszenia"]]
    lista = "\n".join(linie)
    return (polecenie + "\n\n"
            "POPRZEDNIA ODPOWIEDŹ ZOSTAŁA ODRZUCONA PRZEZ KONTROLĘ.\n"
            "Naruszenia:\n" + lista + "\n\n"
            "Popraw je i zwróć całe omówienie od nowa. Masz JEDNĄ próbę — "
            "po niej odpowiedź przepada, a użytkownik zobaczy same wyniki "
            "bez omówienia.")


# ── Pomocnicze ──────────────────────────────────────────────────────────────

def _zlicz_zuzycie(sesja: Sesja, koperta: dict):
    uzycie = koperta.get("usage") or {}
    sesja.zuzycie["tokeny_wej"] += int(uzycie.get("input_tokens") or 0)
    sesja.zuzycie["tokeny_wej"] += int(
        uzycie.get("cache_read_input_tokens") or 0)
    sesja.zuzycie["tokeny_wyj"] += int(uzycie.get("output_tokens") or 0)
    koszt = koperta.get("total_cost_usd")
    if isinstance(koszt, (int, float)):
        sesja.zuzycie["koszt_usd"] = max(sesja.zuzycie["koszt_usd"],
                                         float(koszt))


def _wytnij_json(tresc: str):
    tresc = (tresc or "").strip()
    if not tresc:
        return None
    kandydaci = [tresc]
    if "```" in tresc:
        for c in tresc.split("```")[1:]:
            c = c.strip()
            if c.startswith("json"):
                c = c[4:].strip()
            if c.startswith("{"):
                kandydaci.append(c)
    poczatek = tresc.find("{")
    if poczatek >= 0:
        glebokosc = 0
        for i in range(poczatek, len(tresc)):
            if tresc[i] == "{":
                glebokosc += 1
            elif tresc[i] == "}":
                glebokosc -= 1
                if glebokosc == 0:
                    kandydaci.append(tresc[poczatek:i + 1])
                    break
    for k in kandydaci:
        try:
            dane = json.loads(k)
        except (json.JSONDecodeError, TypeError):
            continue
        if isinstance(dane, dict):
            return dane
    return None


def wczytaj_mape_skrotow(sciezka_bazy: str, log=print) -> dict:
    """`akty.nazwa` → `akty.skrot`, żeby identyfikator stabilny przepisu
    miał postać z kontraktu (`przepis:KC:118`).

    Silnik stoi na danaco-system, a baza na danaco-data — dlatego pierwszym
    źródłem jest plik `skroty-aktow.json` odczytany z bazy `mode=ro` przy
    wdrożeniu. Odczyt z samej bazy zostaje jako droga zapasowa i też jest
    wyłącznie `mode=ro`; silnik NIGDY nie pisze do lex.db.
    """
    mapa = {}
    plik = os.path.join(KATALOG, "skroty-aktow.json")
    try:
        with open(plik, encoding="utf-8") as f:
            mapa = json.load(f)
        log("rozmowa: mapa skrotow z pliku %s (%d pozycji)"
            % (plik, len(mapa)))
        return mapa
    except Exception as blad:  # noqa: BLE001
        log("rozmowa: brak pliku mapy skrotow (%s) — probuje bazy" % blad)
    try:
        import sqlite3
        polaczenie = sqlite3.connect(
            "file:%s?mode=ro" % sciezka_bazy, uri=True, timeout=30)
        polaczenie.execute("PRAGMA busy_timeout=120000")
        for nazwa, skrot in polaczenie.execute(
                "SELECT nazwa, skrot FROM akty WHERE skrot IS NOT NULL "
                "AND nazwa IS NOT NULL"):
            mapa[walidator_u2.normalizuj_akt(nazwa)] = skrot
        polaczenie.close()
        log("rozmowa: mapa skrotow aktow wczytana (%d pozycji)" % len(mapa))
    except Exception as blad:  # noqa: BLE001
        log("rozmowa: mapa skrotow niedostepna (%s) — identyfikator przepisu "
            "poniesie nazwe znormalizowana" % blad)
    return mapa


# ── Przebieg całej tury ─────────────────────────────────────────────────────

def przeprowadz(sesja: Sesja, wyw: Wywolywacz, prompt_plik: str,
                prompt_analizy: str, schemat: dict, mapa_skrotow: dict,
                prompt_rozbioru: str = ""):
    """Jedna tura: rozbiór → (dopytanie) → przeszukiwanie → selekcja →
    omówienie → zakończono. Wyjątek nie może zostawić strumienia otwartego."""
    try:
        faza_rozbior(sesja, wyw, prompt_rozbioru or prompt_plik)
        powod = faza_przeszukiwanie(sesja, wyw, prompt_plik, mapa_skrotow)
        faza_analiza(sesja, wyw, prompt_plik, schemat, prompt_analizy)
        sesja.zakoncz(powod)
    except Exception as blad:  # noqa: BLE001
        sesja.log("rozmowa %s awaria: %r" % (sesja.id[:8], blad))
        sesja.blad("api_niedostepne", "Wyszukiwanie przerwane awarią silnika.")
        if not sesja.zamknieta:
            sesja.zakoncz(sesja.powod or "budzet")

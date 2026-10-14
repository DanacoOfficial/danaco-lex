#!/usr/bin/env python3
"""Silnik wyszukiwarki danaco-lex.pl — Claude Code CLI z miejsca `lex-pl/search-service`.

Uzytkownik pisze zwyklym jezykiem, czego szuka. Silnik uklada za niego
zapytania do bazy prawa Danaco LEX (most MCP przez tunel do danaco-data),
wykonuje je i zwraca zestaw zrodel wraz z krotkim omowieniem oraz jawna
lista wykonanych zapytan. Nasluch wylacznie na adresie tunelu WireGuard.

Konta: cztery subskrypcje Operatora uzywane wymiennie (rotacja karuzelowa),
konto na limicie dostaje karencje i oddaje prace nastepnemu.

Konfiguracje Code CLI (program, model, model zapasowy, instrukcja systemowa, ustawienia, narzedzia, tryb uprawnien,
limit tur, zmienne srodowiska) daje miejsce `lex-pl/search-service` (`miejsce_code_cli.py`, `danaco-code-cli polecenie`).
Kod dokłada tylko to, co zalezy od zadania: tresc polecenia, schemat odpowiedzi, format wyjscia, konfiguracje MCP,
profil konta i piaskownice.
"""

import calendar
import itertools
import json
import hmac
import os
import re
import shutil
import subprocess
import threading
import time
import types
import uuid
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KATALOG = os.path.dirname(os.path.abspath(__file__))

ADRES = os.environ.get("LEX_SILNIK_ADRES", "127.0.0.1")
PORT = int(os.environ.get("LEX_SILNIK_PORT", "8793"))
SEKRET = os.environ.get("LEX_SILNIK_SEKRET", "")
KATALOG_PRACY = os.environ.get("LEX_SILNIK_KATALOG_PRACY",
                               "/var/lib/danaco-lex-silnik/praca")
LIMIT_ROWNOLEGLYCH = int(os.environ.get("LEX_SILNIK_ROWNOLEGLE", "4"))
LIMIT_CZASU_S = int(os.environ.get("LEX_SILNIK_LIMIT_CZASU", "180"))
MCP_KONFIGURACJA = os.environ.get("LEX_SILNIK_MCP",
                                  os.path.join(KATALOG, "mcp-lex.json"))

# Zestawy agentów (izolacja agenta C, 08.10.2026): trasa /szukaj obsługuje dwa różne agenty — wyszukiwarkę
# danaco-lex.pl i rozmowę z bazą e-kancelaria.app. Każdy ma katalog agenci/<nazwa> z promptami faz /rozmowa;
# bieg ładuje wyłącznie swój zestaw, a piaskownica montuje tylko jego katalog.
# Instrukcję systemową i ustawienia agenta danaco-lex daje miejsce Code CLI `lex-pl/search-service`.
# Agent e-kancelaria do czasu własnego miejsca ma w zestawie własny prompt systemowy, ustawienia i modele,
# które zastępują wartości miejsca (nadpisania_agenta).
KATALOG_AGENTOW = os.path.realpath(os.environ.get("LEX_SILNIK_AGENCI", os.path.join(KATALOG, "agenci")))


def _zestaw(nazwa: str) -> types.SimpleNamespace:
    katalog = os.path.join(KATALOG_AGENTOW, nazwa)
    # prompt-systemowy.md i ustawienia.json: tylko agent z własnym zestawem (AGENCI_Z_WLASNYM_ZESTAWEM);
    # prompt-rozbioru.md, prompt-analizy.md: fazy rozbioru i omówienia pętli /rozmowa.
    return types.SimpleNamespace(nazwa=nazwa, katalog=katalog,
                                 prompt=os.path.join(katalog, "prompt-systemowy.md"),
                                 prompt_rozbioru=os.path.join(katalog, "prompt-rozbioru.md"),
                                 prompt_analizy=os.path.join(katalog, "prompt-analizy.md"),
                                 ustawienia=os.path.join(katalog, "ustawienia.json"))


ZESTAWY_AGENTOW = {n: _zestaw(n) for n in ("danaco-lex", "e-kancelaria")}
AGENCI_Z_WLASNYM_ZESTAWEM = ("e-kancelaria",)
# Żądanie /szukaj albo /rozmowa bez pola `agent` pochodzi od witryny danaco-lex.pl (kontrakt sprzed izolacji).
AGENT_DOMYSLNY = "danaco-lex"


def zestaw_kompletny(zestaw: types.SimpleNamespace) -> bool:
    pliki = [zestaw.prompt_rozbioru, zestaw.prompt_analizy]
    if zestaw.nazwa in AGENCI_Z_WLASNYM_ZESTAWEM:
        pliki += [zestaw.prompt, zestaw.ustawienia]
    return all(os.path.isfile(p) for p in pliki)


# Model i model zapasowy agenta danaco-lex pochodzą z miejsca (flagi --model i --fallback-model).
# Modele agenta z własnym zestawem (polecenie właściciela z 09.10.2026): e-kancelaria na Sonnet 5.5, zapasowy
# Haiku 5.5 — do czasu własnego miejsca tego agenta.
MODELE_AGENTOW = {
    "e-kancelaria": (os.environ.get("LEX_SILNIK_MODEL_EKANCELARIA", "claude-sonnet-5-5"),
                     os.environ.get("LEX_SILNIK_MODEL_ZAPASOWY_EKANCELARIA", "claude-haiku-5-5")),
}


def nadpisania_agenta(zestaw: types.SimpleNamespace) -> dict:
    """Flagi, którymi agent z własnym zestawem zastępuje wiersz miejsca; agent danaco-lex nie nadpisuje niczego."""
    if zestaw.nazwa not in AGENCI_Z_WLASNYM_ZESTAWEM:
        return {}
    model, model_zapasowy = MODELE_AGENTOW[zestaw.nazwa]
    return {"--model": model, "--fallback-model": model_zapasowy,
            "--system-prompt-file": zestaw.prompt, "--settings": zestaw.ustawienia}


def model_miejsca() -> str:
    """Model agenta danaco-lex z miejsca (do /stan i dziennika); "niedostepny", gdy miejsca nie da się pobrać."""
    try:
        return miejsce_code_cli.wczytaj().model
    except miejsce_code_cli.BladMiejsca:
        return "niedostepny"

# Konta modelu. Tryb "rotacja" (F1.3, D5): pieciu kont Danaco Official wg pomiaru zapasu `danaco-model-accounts`,
# tokeny z /etc/danaco/secrets/api/model-accounts (patrz konta_rotacja.py). Tryb "profile" (domyslny): cztery
# dotychczasowe profile Operatora, uzywane wymiennie.
KONTA_TRYB = os.environ.get("LEX_SILNIK_KONTA", "profile")
import konta_rotacja  # noqa: E402

if KONTA_TRYB == "rotacja":
    PROFILE = konta_rotacja.profile()
else:
    PROFILE = [s.strip() for s in os.environ.get(
        "LEX_SILNIK_PROFILE",
        "/var/lib/danaco-lex-silnik/profil-core,"
        "/var/lib/danaco-lex-silnik/profil-group,"
        "/var/lib/danaco-lex-silnik/profil-dnaharnowicz,"
        "/var/lib/danaco-lex-silnik/profil-dnacompl").split(",") if s.strip()]

# Karencja liczy sie z czasu resetu podanego przez CLI. Stale ponizej sa
# uzywane TYLKO wtedy, gdy komunikat nie da sie odczytac (W-27: stala 6 h
# bywala krotsza niz czas do resetu i konto wracalo wciaz zablokowane).
KARENCJA_LIMITU_S = int(os.environ.get("LEX_SILNIK_KARENCJA_LIMITU", "3600"))
KARENCJA_TYGODNIA_S = int(os.environ.get("LEX_SILNIK_KARENCJA_TYGODNIA", "86400"))
# Zapas po resecie — konto wraca chwile po odnowieniu okna, nie w jego sekundzie.
KARENCJA_MARGINES_S = int(os.environ.get("LEX_SILNIK_KARENCJA_MARGINES", "120"))
# Sufit karencji. Najdluzsze okno to tydzien; dluzszy wynik odczytu znaczy,
# ze komunikat byl nietypowy — nie wolno wtedy odstawic konta na rok.
KARENCJA_MAKS_S = int(os.environ.get("LEX_SILNIK_KARENCJA_MAKS", "691200"))
PLIK_KARENCJI = os.environ.get(
    "LEX_SILNIK_KARENCJE", "/var/lib/danaco-lex-silnik/karencje.json")
_limity: dict = {}
_licznik_profilu = itertools.count()
_zamek_profilu = threading.Lock()

# Limit pojedynczej odpowiedzi (§ 5.3). Dotyczy WYLACZNIE wyszukiwarki.
# 0 = bez limitu. Wejscie nie jest ograniczane po stronie serwisu.
# Pomiar 07.09.2026 pokazal, ze 1000 znakow i 500 tokenow nie miesci
# kompletu elementow — wartosci zapada Operator, tu jest tylko mechanizm.
LIMIT_ZNAKOW_ODPOWIEDZI = int(os.environ.get("LEX_SILNIK_LIMIT_ZNAKOW", "0"))
MAKS_TOKENOW_WYJSCIA = os.environ.get("LEX_SILNIK_MAKS_TOKENOW", "").strip()

WZORCE_LIMITU = ("session limit", "usage limit", "weekly limit",
                 "rate limit", '"api_error_status":429')

# Narzedzia (ToolSearch i sześć narzędzi bazy prawa serwera MCP lex-baza-prawa) oraz zakazy (Bash, Read, Write, Edit,
# Glob, Grep, WebSearch, WebFetch, Agent, Skill, Workflow) są w miejscu `lex-pl/search-service`:
# `narzedzia.json` i `permissions.deny` w `ustawienia.json`. Uzasadnienie zakazu Skill i Workflow: pomiar 05.09
# w biegu „art. 415 Kodeksu cywilnego" — model wykonał 8 wywołań `Skill` i jedno `Workflow`, przepalił całe 90 s okna
# przeszukiwania i ani razu nie dotknął bazy. `ToolSearch` zostaje dozwolone: w tej wersji CLI definicje narzędzi MCP
# bywają odroczone i bez niego model do nich nie sięga.

ZAKRESY = {
    "wszystko": "przepisy, orzecznictwo, komentarze i linie orzecznicze",
    "przepisy": "wylacznie przepisy (artykuly aktow prawnych)",
    "orzecznictwo": "wylacznie orzeczenia sadow",
    "komentarze": "wylacznie komentarze do przepisow",
    "linie": "wylacznie linie orzecznicze",
}

SCHEMAT = {
    "type": "object",
    "additionalProperties": False,
    "required": ["odpowiedz", "zapytania", "przepisy", "orzeczenia", "dalej",
                 "brak_trafien"],
    "properties": {
        "brak_trafien": {
            "type": "boolean",
            "description": "true, gdy baza nie zwrocila materialu odpowiadajacego na "
                           "pytanie albo zwrocone trafienia sa nie na temat. Wtedy listy "
                           "`przepisy` i `orzeczenia` sa PUSTE (nie dosypujesz trafien nie "
                           "na temat), a w `odpowiedz` stoi JEDNO zdanie mowiace to wprost, "
                           "np. 'Nie znalazlem w bazie Danaco LEX materialu odpowiadajacego "
                           "na to pytanie.', z pusta kotwica. false, gdy masz material. "
                           "true przy niepustej liscie zrodel jest sprzecznoscia.",
        },
        "odpowiedz": {
            "type": "array",
            "description": "Odpowiedz zdanie po zdaniu. KAZDE zdanie niosace twierdzenie "
                           "o prawie ma kotwice do jednostki redakcyjnej — zdanie bez "
                           "kotwicy nie trafia na ekran (zasada nadrzedna DESIGN-VIEW). "
                           "Wyjatek: przy `brak_trafien` = true stoi tu jedno zdanie "
                           "z pusta kotwica, mowiace wprost, ze nie znalazles materialu.",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["zdanie", "kotwica"],
                "properties": {
                    "zdanie": {
                        "type": "string",
                        "description": "Jedno zdanie po polsku, twierdzace cos o prawie "
                                       "i wynikajace z materialu pobranego w tym biegu. "
                                       "Nie opisujesz tu przebiegu wyszukiwania i nie "
                                       "asekurujesz sie obok zrodel, ktore masz. Bez nazw "
                                       "obcych wydawnictw (WKP, Legalis, C.H. Beck, "
                                       "LexisNexis, StandardyPrawa) i bez skrotow aktow.",
                    },
                    "kotwica": {
                        "type": "string",
                        "description": "Cytat przepisu w pelnej formie albo sygnatura, "
                                       "z ktorej wynika to zdanie, np. 'art. 118 Kodeksu "
                                       "cywilnego' albo 'III CZP 29/16'. Bez skrotow aktow. "
                                       "Pusty ciag WYLACZNIE dla zdania porzadkujacego, "
                                       "ktore niczego o prawie nie twierdzi.",
                    },
                },
            },
        },
        "zapytania": {
            "type": "array",
            "description": "Zapytania faktycznie wykonane w bazie, w kolejnosci.",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["narzedzie", "fraza", "trafien"],
                "properties": {
                    "narzedzie": {
                        "type": "string",
                        "description": "Nazwa narzedzia, ktore faktycznie wywolales "
                                       "(lex_pakiet, lex_szukaj, lex_artykul, "
                                       "lex_orzecznictwo, lex_komentarz).",
                    },
                    "fraza": {
                        "type": "string",
                        "description": "Fraza przekazana narzedziu, doslownie. Bez nazw "
                                       "obcych wydawnictw.",
                    },
                    "trafien": {
                        "type": "integer",
                        "description": "Liczba trafien, ktora narzedzie faktycznie zwrocilo. "
                                       "Przepisujesz ja z wyniku — NIE szacujesz, NIE "
                                       "zaokraglasz i NIE podajesz liczby zrodel, ktore "
                                       "wybrales do odpowiedzi. Zero jest poprawna wartoscia.",
                    },
                },
            },
        },
        "przepisy": {
            "type": "array",
            "description": "Przepisy pobrane w tym biegu i istotne dla pytania. Pusta lista "
                           "przy `brak_trafien` = true. NIE uzupelniasz jej przepisami nie na "
                           "temat ani z wlasnej pamieci.",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["akt", "jednostka", "tytul", "fragment"],
                "properties": {
                    "akt": {"type": "string",
                            "description": "Pelna nazwa aktu (np. 'Kodeks cywilny'); bez skrotu."},
                    "jednostka": {
                        "type": "string",
                        "description": "Oznaczenie jednostki redakcyjnej doslownie z "
                                       "narzedzia, np. 'art. 118', 'art. 385(1)', "
                                       "'§ 3'. Numer przepisujesz znak w znak, razem "
                                       "z litera i indeksem gornym.",
                    },
                    "cytat": {"type": "string",
                              "description": "Pelna forma cytowania z narzedzia, "
                                             "np. 'art. 118 Kodeksu cywilnego'."},
                    "tytul": {
                        "type": "string",
                        "description": "Tytul jednostki albo aktu zwrocony przez narzedzie. "
                                       "Gdy narzedzie tytulu nie oddalo, zostawiasz pusty "
                                       "ciag — nie wymyslasz go i nie streszczasz nim tresci.",
                    },
                    "fragment": {"type": "string",
                                 "description": "DOSLOWNE i PELNE brzmienie jednostki "
                                                "zwrocone przez narzedzie. Przepisz je w calosci, "
                                                "znak w znak. NIE skracaj, NIE streszczaj, NIE "
                                                "parafrazuj i NIE dopisuj wielokropka ani zadnego "
                                                "innego znaku urwania. Jesli jednostka jest dluga, "
                                                "i tak podaj ja w calosci."},
                    "publikator": {
                        "type": "string",
                        "description": "Publikator (Dziennik Ustaw) WYLACZNIE wtedy, gdy "
                                       "narzedzie go zwrocilo. Nie odtwarzasz go z pamieci. "
                                       "Nie wpisujesz tu nazw obcych wydawnictw.",
                    },
                    "dlaczego": {
                        "type": "string",
                        "description": "Jedno zdanie: dlaczego ten przepis odpowiada na "
                                       "zadane pytanie. Nie streszczasz tu tresci przepisu "
                                       "(od tego jest `fragment`) i nie powolujesz obcych "
                                       "wydawnictw.",
                    },
                },
            },
        },
        "orzeczenia": {
            "type": "array",
            "description": "Orzeczenia pobrane w tym biegu i istotne dla pytania. Pusta lista "
                           "przy `brak_trafien` = true. Kazda pozycja pochodzi z wyniku "
                           "narzedzia — orzeczenia z pamieci tu nie wchodza.",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["sygnatura", "sad", "teza"],
                "properties": {
                    "sygnatura": {
                        "type": "string",
                        "description": "Sygnatura DOSLOWNIE z wyniku narzedzia, np. "
                                       "'III CZP 29/16'. NIE tworzysz sygnatur z pamieci "
                                       "i NIE poprawiasz zwroconej. Sygnatura, ktorej "
                                       "narzedzie nie zwrocilo w tym biegu, nie moze sie "
                                       "tu pojawic — wymyslona sygnatura jest ciezsza wada "
                                       "niz brak orzeczenia.",
                    },
                    "sad": {
                        "type": "string",
                        "description": "Pelna nazwa sadu z wyniku narzedzia (np. 'Sad "
                                       "Najwyzszy', 'Sad Apelacyjny w Krakowie'), nie kod "
                                       "techniczny i nie nazwa wydawnictwa.",
                    },
                    "data": {
                        "type": "string",
                        "description": "Data orzeczenia zwrocona przez narzedzie. Gdy "
                                       "narzedzie jej nie oddalo, zostawiasz pusty ciag.",
                    },
                    "teza": {"type": "string",
                             "description": "PELNA teza orzeczenia z narzedzia, przepisana "
                                            "doslownie i w calosci. NIE skracaj, NIE streszczaj "
                                            "i NIE dopisuj wielokropka. Gdy narzedzie nie oddaje "
                                            "tezy, podaj pelny fragment uzasadnienia, ktory "
                                            "narzedzie zwrocilo — rowniez bez skracania. "
                                            "Gdy sad w tresci powolal wydawnictwo "
                                            "('II PK 252/11, Legalis'), przepisujesz to "
                                            "razem z reszta — usuniecie byloby przerobieniem "
                                            "dokumentu urzedowego."},
                    "dlaczego": {
                        "type": "string",
                        "description": "Jedno zdanie: dlaczego to orzeczenie odpowiada na "
                                       "zadane pytanie. Nie streszczasz tu tezy (od tego "
                                       "jest `teza`) i nie powolujesz obcych wydawnictw.",
                    },
                },
            },
        },
        "dalej": {
            "type": "array",
            "description": "Od 2 do 4 propozycji kolejnego kroku wyszukiwania, "
                           "gotowych do klikniecia przez uzytkownika.",
            "items": {
                "type": "string",
                "description": "Propozycja sformulowana jak zdanie uzytkownika, np. 'pokaz "
                               "orzecznictwo do art. 118 Kodeksu cywilnego z ostatnich "
                               "pieciu lat'. Akty WYLACZNIE pelna nazwa — zadnych skrotow "
                               "(KC, k.c., KPC, KRO, OP). Zadnych sygnatur spoza materialu "
                               "pobranego w tym biegu i zadnych obcych wydawnictw.",
            },
        },
    },
}


def _to_limit(tekst: str) -> bool:
    t = (tekst or "").lower()
    return any(w in t for w in WZORCE_LIMITU)


def _limit_tygodniowy(tekst: str) -> bool:
    return "weekly limit" in (tekst or "").lower()


# CLI podaje czas resetu w samym komunikacie odmowy, np.
# "You've hit your weekly limit · resets Sep 5, 6am (UTC)" albo
# "... resets 11pm (UTC)". Karencja ma sie opierac na tym czasie, nie na
# stalej — inaczej konto wraca do rotacji wciaz zablokowane (W-27).
_MIESIACE = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
             "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
_WZORZEC_RESETU = re.compile(
    r"resets?\s+(?:at\s+)?(?:(?P<mies>[A-Za-z]{3})[a-z]*\s+(?P<dzien>\d{1,2})\s*,?\s*)?"
    r"(?P<godz>\d{1,2})(?::(?P<min>\d{2}))?\s*(?P<pol>am|pm)?",
    re.IGNORECASE)


def czas_resetu(tekst: str, teraz: float = 0.0) -> float:
    """Znacznik czasu UTC resetu limitu odczytany z komunikatu CLI.
    0.0, gdy komunikat nie niesie czasu albo ma nieznana postac."""
    dopasowanie = _WZORZEC_RESETU.search(tekst or "")
    if not dopasowanie:
        return 0.0
    teraz = teraz or time.time()
    baza = time.gmtime(teraz)
    godzina = int(dopasowanie.group("godz"))
    minuta = int(dopasowanie.group("min") or 0)
    polowa = (dopasowanie.group("pol") or "").lower()
    if polowa == "pm" and godzina < 12:
        godzina += 12
    if polowa == "am" and godzina == 12:
        godzina = 0
    if godzina > 23 or minuta > 59:
        return 0.0
    mies = _MIESIACE.get((dopasowanie.group("mies") or "").lower()[:3], 0)
    dzien = int(dopasowanie.group("dzien") or 0)
    if mies and dzien:
        # Rok nie jest podawany: bierzemy ten, przy ktorym reset wypada
        # najblizej w przyszlosci wzgledem chwili obecnej.
        najlepszy = 0.0
        for rok in (baza.tm_year - 1, baza.tm_year, baza.tm_year + 1):
            try:
                kandydat = calendar.timegm(
                    (rok, mies, dzien, godzina, minuta, 0, 0, 0, 0))
            except (ValueError, OverflowError):
                continue
            if kandydat > teraz and (not najlepszy or kandydat < najlepszy):
                najlepszy = kandydat
        return najlepszy
    # Sama godzina — najblizsze jej wystapienie, dzis albo jutro.
    dzisiaj = calendar.timegm((baza.tm_year, baza.tm_mon, baza.tm_mday,
                              godzina, minuta, 0, 0, 0, 0))
    return dzisiaj if dzisiaj > teraz else dzisiaj + 86400


def oznacz_limit(profil: str, surowe: str = "") -> float:
    """Karencja nigdy krotsza niz czas do resetu limitu. Gdy CLI nie poda
    czasu resetu, zostaje stala zapasowa i wpis w dzienniku."""
    teraz = time.time()
    reset = czas_resetu(surowe, teraz)
    if teraz < reset <= teraz + KARENCJA_MAKS_S:
        okres = reset - teraz + KARENCJA_MARGINES_S
        zrodlo = "reset"
    else:
        okres = KARENCJA_TYGODNIA_S if _limit_tygodniowy(surowe) else KARENCJA_LIMITU_S
        zrodlo = "stala"
    with _zamek_profilu:
        _limity[profil] = teraz + okres
    print("silnik-lex karencja konto=%s zrodlo=%s sekund=%d do=%s" % (
        os.path.basename(profil), zrodlo, int(okres),
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(teraz + okres))),
        flush=True)
    zapisz_karencje()
    return okres


# Karencje w samej pamieci znikaly przy restarcie jednostki (Restart=always),
# wiec konto na limicie tygodniowym wracalo do rotacji po pieciu sekundach.
def zapisz_karencje() -> None:
    with _zamek_profilu:
        migawka = dict(_limity)
    try:
        katalog = os.path.dirname(PLIK_KARENCJI)
        if katalog:
            os.makedirs(katalog, exist_ok=True)
        with open(PLIK_KARENCJI, "w", encoding="utf-8") as f:
            json.dump(migawka, f)
    except OSError as blad:
        print("silnik-lex karencje: zapis nieudany (%s)" % blad, flush=True)


def wczytaj_karencje() -> int:
    try:
        with open(PLIK_KARENCJI, encoding="utf-8") as f:
            dane = json.load(f) or {}
    except (OSError, ValueError):
        return 0
    teraz = time.time()
    with _zamek_profilu:
        for profil, do_kiedy in dane.items():
            if isinstance(do_kiedy, (int, float)) and do_kiedy > teraz:
                _limity[profil] = float(do_kiedy)
        return len(_limity)


def nastepny_profil() -> str:
    with _zamek_profilu:
        teraz = time.time()
        if KONTA_TRYB == "rotacja":
            # Konto z najwiekszym zapasem wg pomiaru, z pominieciem kont w karencji (pomiar odswieza sie co 5 min,
            # karencja po bledzie limitu dziala od razu).
            kolejnosc, zrodlo = konta_rotacja.kolejnosc_profili(PROFILE)
            for kandydat in kolejnosc:
                if _limity.get(kandydat, 0) <= teraz:
                    print("silnik-lex rotacja konto=%s zrodlo=%s" % (os.path.basename(kandydat), zrodlo), flush=True)
                    return kandydat
        for _ in range(len(PROFILE)):
            kandydat = PROFILE[next(_licznik_profilu) % len(PROFILE)]
            if _limity.get(kandydat, 0) <= teraz:
                return kandydat
        return PROFILE[next(_licznik_profilu) % len(PROFILE)]


def zbuduj_polecenie(dane: dict) -> str:
    pytanie = (dane.get("pytanie") or "").strip()
    zakres = dane.get("zakres") or "wszystko"
    czesci = [
        "CZEGO SZUKA UZYTKOWNIK:",
        pytanie,
        "",
        "ZAKRES: %s" % ZAKRESY.get(zakres, ZAKRESY["wszystko"]),
    ]
    if dane.get("kontekst"):
        czesci += ["", "KONTEKST POPRZEDNIEGO KROKU:", str(dane["kontekst"])[:2000]]
    czesci += ["", "Wyszukaj w bazie i zwroc JSON zgodny ze schematem."]
    return "\n".join(czesci)


def zestaw_agenta(dane: dict):
    """Zestaw agenta wskazany polem `agent` żądania; brak pola = danaco-lex.pl, nieznana nazwa = None."""
    return ZESTAWY_AGENTOW.get(str(dane.get("agent") or AGENT_DOMYSLNY))


# Środowisko procesu CLI z białej listy. Reszta środowiska usługi (LEX_SILNIK_SEKRET) nie trafia do modelu.
ZMIENNE_CLI = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "PYTHONUNBUFFERED")


def srodowisko_cli(profil: str, miejsce: miejsce_code_cli.PolecenieMiejsca) -> dict:
    """Środowisko procesu CLI: biała lista zmiennych usługi, zmienne miejsca (kontekst fabryczny CLI jest w miejscu
    wyłączony) i token jednego profilu."""
    srodowisko = {k: v for k, v in os.environ.items() if k in ZMIENNE_CLI}
    srodowisko.update(miejsce.zmienne_biegu())
    srodowisko.setdefault("PATH", "/usr/local/bin:/usr/bin:/bin")
    srodowisko["CLAUDE_CONFIG_DIR"] = profil
    srodowisko["HOME"] = os.path.dirname(profil)
    plik_tokenu = os.path.join(profil, "oauth-token")
    token_konta = None
    if KONTA_TRYB == "rotacja":
        konta_rotacja.przygotuj_profil(profil)
        token_konta = konta_rotacja.token(os.path.basename(profil))
        if token_konta:
            srodowisko["CLAUDE_CODE_OAUTH_TOKEN"] = token_konta
    if not token_konta and os.path.isfile(plik_tokenu):
        with open(plik_tokenu, encoding="utf-8") as f:
            srodowisko["CLAUDE_CODE_OAUTH_TOKEN"] = f.read().strip()
    # CLI 2.1.207 nie ma przelacznika max-tokens; limit wyjscia da sie
    # narzucic wylacznie zmienna srodowiskowa procesu (§ 5.3).
    if MAKS_TOKENOW_WYJSCIA:
        srodowisko["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = MAKS_TOKENOW_WYJSCIA
    return srodowisko


# Piaskownica procesu CLI (wzorzec silnika 8792). System plików tylko do odczytu; zasłonięte: zarządzana
# konfiguracja Claude Code serwera, katalogi projektów (kod silnika, zestawy innych agentów), profile kont,
# sekrety i dane usług. Widoczne: CLI, zestaw tego agenta i konfiguracja MCP. Własna przestrzeń PID odcina
# /proc procesu silnika (LEX_SILNIK_SEKRET w environ).
PIASKOWNICA = os.environ.get("LEX_SILNIK_PIASKOWNICA", "bwrap")
BWRAP = os.environ.get("LEX_SILNIK_BWRAP", "/usr/bin/bwrap")
UKRYTE_W_PIASKOWNICY = (
    "/var/lib", "/etc/danaco", "/run", "/tmp", "/home", "/root", "/srv", "/mnt", "/opt",
    "/danaco-server",
    "/etc/claude-code",
)
# Konfiguracja CLI w biegu: ulotny katalog w /tmp piaskownicy, osobny dla każdego biegu (bez profilu konta).
KONFIGURACJA_CLI_W_PIASKOWNICY = "/tmp/konfiguracja-cli"
# Katalogi silnika Code CLI (bin/ i wersje/<wersja>/ magazynu) dobiera katalogi_cli z łańcucha dowiązań programu.
ODCZYT_W_PIASKOWNICY = ("/run/systemd/resolve",)


def katalogi_cli(program: str) -> list:
    """Katalogi całego łańcucha dowiązań programu CLI (code-cli/bin/claude-produkcja → wersje/<wersja>/claude)."""
    sciezka = shutil.which(program, path=os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"))
    katalogi: list = []
    for _ in range(10):
        if not sciezka:
            break
        katalog = os.path.dirname(os.path.abspath(sciezka))
        if katalog not in katalogi:
            katalogi.append(katalog)
        if not os.path.islink(sciezka):
            break
        cel = os.readlink(sciezka)
        sciezka = cel if os.path.isabs(cel) else os.path.normpath(os.path.join(katalog, cel))
    return katalogi


def polecenie_w_piaskownicy(polecenie: list, zestaw: types.SimpleNamespace,
                            miejsce: miejsce_code_cli.PolecenieMiejsca) -> list:
    """Polecenie CLI owinięte w bwrap: widoczne są konfiguracja miejsca i zestaw `zestaw`, zapis tylko w ulotnym /tmp."""
    if PIASKOWNICA != "bwrap":
        return polecenie
    if not os.path.isfile(BWRAP):
        raise RuntimeError("brak_piaskownicy: " + BWRAP)
    w = [BWRAP, "--die-with-parent", "--unshare-pid", "--unshare-ipc", "--unshare-uts",
         "--unshare-cgroup-try", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc"]
    for sciezka in UKRYTE_W_PIASKOWNICY:
        # Dowiązanie nie przyjmie tmpfs; jego cel jest ukryty osobno.
        if os.path.isdir(sciezka) and not os.path.islink(sciezka):
            w += ["--tmpfs", sciezka]
    for sciezka in ODCZYT_W_PIASKOWNICY + tuple(katalogi_cli(miejsce.program)):
        w += ["--ro-bind-try", sciezka, sciezka]
    for sciezka in (miejsce.katalog, zestaw.katalog, MCP_KONFIGURACJA):
        if sciezka and os.path.exists(sciezka):
            w += ["--ro-bind", sciezka, sciezka]
    w += ["--setenv", "CLAUDE_CONFIG_DIR", KONFIGURACJA_CLI_W_PIASKOWNICY, "--setenv", "HOME", "/tmp",
          "--chdir", "/tmp", "--"]
    return w + polecenie


def uruchom_cli(dane: dict, wymuszony_profil: str = "") -> dict:
    zestaw = zestaw_agenta(dane)
    if zestaw is None:
        return {"ok": False, "kod": "nieznany_agent", "opis": str(dane.get("agent"))[:60]}
    try:
        miejsce = miejsce_code_cli.wczytaj()
    except miejsce_code_cli.BladMiejsca as blad:
        return {"ok": False, "kod": "brak_konfiguracji_miejsca", "opis": str(blad)[:300]}
    # Z miejsca: program, model, instrukcja, ustawienia, narzędzia, tryb uprawnień, limit tur. Z kodu: treść zadania,
    # schemat odpowiedzi, format wyjścia i konfiguracja MCP (serwer lex-baza-prawa nie ma wpisu w rejestrze miejsc).
    polecenie = miejsce.wiersz(
        zbuduj_polecenie(dane), nadpisania_agenta(zestaw),
        ("--output-format", "json",
         "--json-schema", json.dumps(SCHEMAT, ensure_ascii=False),
         "--no-session-persistence",
         "--mcp-config", MCP_KONFIGURACJA))

    profil = wymuszony_profil or nastepny_profil()
    srodowisko = srodowisko_cli(profil, miejsce)
    try:
        polecenie = polecenie_w_piaskownicy(polecenie, zestaw, miejsce)
    except RuntimeError as blad:
        return {"ok": False, "kod": "brak_piaskownicy", "opis": str(blad)[:200]}

    start = time.time()
    proces = subprocess.run(
        polecenie, cwd=KATALOG_PRACY, env=srodowisko,
        capture_output=True, text=True, timeout=LIMIT_CZASU_S,
    )
    czas_ms = int((time.time() - start) * 1000)
    surowe = (proces.stdout or "") + (proces.stderr or "")

    if _to_limit(surowe):
        oznacz_limit(profil, surowe)
        print("silnik-lex limit_konta konto=%s tygodniowy=%s czas_ms=%d opis=%r" % (
            os.path.basename(profil), _limit_tygodniowy(surowe), czas_ms,
            surowe.strip()[:200]), flush=True)
        return {"ok": False, "kod": "limit_konta", "opis": surowe.strip()[:300],
                "czas_ms": czas_ms, "profil": profil}
    if "could not be refreshed" in surowe.lower() or "Failed to authenticate" in surowe:
        return {"ok": False, "kod": "brak_autoryzacji", "opis": surowe.strip()[:300],
                "czas_ms": czas_ms}
    if proces.returncode != 0:
        print("silnik-lex blad_cli konto=%s kod=%s czas_ms=%d opis=%r" % (
            os.path.basename(profil), proces.returncode, czas_ms, surowe.strip()[:200]), flush=True)
        return {"ok": False, "kod": "blad_cli", "opis": surowe.strip()[:500],
                "czas_ms": czas_ms, "profil": profil}

    try:
        koperta = json.loads(proces.stdout)
    except json.JSONDecodeError:
        return {"ok": False, "kod": "zla_koperta", "opis": proces.stdout[:500],
                "czas_ms": czas_ms}

    wynik = wytnij_json(koperta.get("result") or "")
    if wynik is None:
        return {"ok": False, "kod": "brak_json",
                "opis": (koperta.get("result") or "")[:500], "czas_ms": czas_ms}

    odchwaszcz_odpowiedz(wynik)

    wynik["_meta"] = {
        "silnik": "code-cli",
        "agent": zestaw.nazwa,
        "konto": os.path.basename(profil),
        "model": nadpisania_agenta(zestaw).get("--model") or miejsce.model,
        "modele_uzyte": sorted((koperta.get("modelUsage") or {}).keys()),
        "wykonano": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "czas_ms": czas_ms,
    }
    return {"ok": True, "wynik": wynik, "czas_ms": czas_ms}


# ── Odchwaszczanie podpowiedzi (prezentacja, 05.09.2026) ────────────────────
# Nad wynikami stalo zdanie modelu: „Z przekazanych trafien dwa sa na temat …
# Jednak same przepisy i orzeczenia nie zawieraja jasnego okreslenia samego
# terminu”. Dla uzytkownika to komunikat „nie wiem” postawiony na samej gorze
# strony. Zakaz jest w prompcie, ale prompt bywa omijany — dlatego widok
# dostaje material juz przefiltrowany: zdanie, ktore opowiada o samym
# wyszukiwaniu (trafienia, material, wyniki) albo przyznaje, ze zrodla czegos
# nie okreslaja, nie jedzie do przegladarki. Gdy nie zostanie zadne zdanie,
# `odpowiedz` jest pusta — witryna pokazuje wtedy same zrodla, bez podpowiedzi.
#
# Poprawka 05.09.2026 (E8): filtr obowiazuje WYLACZNIE wtedy, gdy sa zrodla.
# Przy pustych listach `przepisy` i `orzeczenia` kasowal jedyne uczciwe zdanie
# („nie znalazlem"), zostawiajac uzytkownikowi pusta strone nie do odroznienia
# od awarii. Brak wyniku ma byc nazwany wprost — to druga strona progu
# trafnosci: wyszukiwarka albo pokazuje material na temat, albo mowi, ze go
# nie ma. Nigdy nie dosypuje trafien i nigdy nie milczy.

import re as _re

_META_PODPOWIEDZI = _re.compile(
    r"(przekazan\w*\s+trafie|z\s+trafie|w[śs]r[óo]d\s+trafie|trafie\w*\s+(?:dwa|trzy|jedno|kilka)"
    r"|wyszukiwar\w*\s+(?:nie|zwr[óo]ci|nie\s+zwr[óo]ci)"
    r"|(?:baza|materia[łl]|wyniki|zapytani\w+|dokument\w*)\s+\w*\s*nie\s+(?:zawiera|zawieraj|da|daj|przynios|wskazuj|okre[śs]l)"
    r"|nie\s+uda[łl]o\s+si[ęe]\s+(?:znale|ustali|odnale)"
    r"|nie\s+znalaz[łl]\w*)",
    _re.IGNORECASE)

_PRZYZNANIE_BRAKU = _re.compile(
    r"(nie\s+zawieraj\w*\s+(?:jasn|wyra[źz]n|jednoznaczn|precyzyjn|wprost)"
    r"|jasnego\s+okre[śs]lenia|wprost\s+nie\s+okre[śs]l"
    r"|nie\s+(?:okre[śs]laj\w*|precyzuj\w*|wskazuj\w*|podaj\w*|rozstrzygaj\w*)\s+(?:jednoznacznie|wprost|jasno)"
    r"|brak\s+(?:jasn|wyra[źz]n|jednoznaczn|informacj|odpowiedzi\b|przepisu\s+wprost)"
    r"|nie\s+sposób\s+ustali|nie\s+spos[óo]b\s+ustali"
    r"|nie\s+odpowiadaj\w*\s+(?:wprost\s+)?na\s+(?:to\s+)?pytanie"
    r"|same\s+(?:przepisy|orzeczenia)\s+nie)",
    _re.IGNORECASE)


# Prompt wymienia szesc sekcji odpowiedzi, a schemat `/szukaj` jest plaska
# lista zdan — model wstawial wiec zdania-naglowki „Ustalenie:", „Podstawa:"
# z pusta kotwica. Naglowek z trescia zostaje bez zmian; odpada sam
# naglowek, ktory dla czytelnika nie niesie nic.
_NAGLOWEK_SEKCJI = _re.compile(
    r"^\s*(ustalenie|podstawa(?:\s+prawna)?|warunek|warunki|orzecznictwo|luka|luki|kierunek)\s*[:\-–—]?\s*$",
    _re.IGNORECASE)


def sam_naglowek_sekcji(zdanie: str) -> bool:
    """Zdanie jest wylacznie nazwa sekcji, bez tresci pod nia."""
    return bool(_NAGLOWEK_SEKCJI.match((zdanie or "").strip()))


def _zdanie_do_wyrzucenia(zdanie: str) -> bool:
    tekst = (zdanie or "").strip()
    if not tekst:
        return True
    return bool(_META_PODPOWIEDZI.search(tekst) or _PRZYZNANIE_BRAKU.search(tekst))


ZDANIE_BRAKU = ("Nie znalazłem w bazie Danaco LEX materiału odpowiadającego "
                "na to pytanie.")


def _bez_zrodel(wynik: dict) -> bool:
    """Bieg nie przyniosl ani jednego przepisu i ani jednego orzeczenia."""
    return not (wynik.get("przepisy") or []) and not (wynik.get("orzeczenia") or [])


def odchwaszcz_odpowiedz(wynik: dict) -> dict:
    """Przy zrodlach: usuwa z pola `odpowiedz` zdania meta i zdania asekuracyjne;
    zdanie porzadkujace bez kotwicy zostaje tylko obok zdania z kotwica.
    Bez zrodel: odwrotnie — zostawia zdanie o braku trafien, a gdy modelu na nie
    nie stac, dopisuje je sam, zeby pusty wynik nie wygladal jak awaria."""
    zdania = wynik.get("odpowiedz")
    if not isinstance(zdania, list):
        zdania = []

    if _bez_zrodel(wynik):
        wynik["brak_trafien"] = True
        zostaje = [z for z in zdania
                   if isinstance(z, dict) and (z.get("zdanie") or "").strip()][:2]
        wlasne = not zostaje
        if wlasne:
            zostaje = [{"zdanie": ZDANIE_BRAKU, "kotwica": ""}]
        wynik["odpowiedz"] = zostaje
        wynik.setdefault("_uzupelnienia", {})["brak_trafien_zdanie_silnika"] = wlasne
        print("silnik-lex brak trafien: zdan=%d zdanie_silnika=%s"
              % (len(zostaje), wlasne), flush=True)
        return wynik

    wynik["brak_trafien"] = False
    zostaje = []
    naglowkow = 0
    for z in zdania:
        if not isinstance(z, dict) or _zdanie_do_wyrzucenia(z.get("zdanie", "")):
            continue
        if sam_naglowek_sekcji(z.get("zdanie", "")) \
                and not (z.get("kotwica") or "").strip():
            naglowkow += 1
            continue
        zostaje.append(z)
    if naglowkow:
        print("silnik-lex naglowki sekcji: usunieto %d zdanie/zdan bez tresci"
              % naglowkow, flush=True)
    usuniete = len(zdania) - len(zostaje)
    if not any((z.get("kotwica") or "").strip() for z in zostaje):
        usuniete = len(zdania)
        zostaje = []
    if usuniete:
        print("silnik-lex podpowiedz: usunieto %d zdanie/zdan bez wartosci "
              "(zostalo %d)" % (usuniete, len(zostaje)), flush=True)
    wynik["odpowiedz"] = domknij_w_granicy(zostaje, wynik)
    return wynik


def domknij_w_granicy(zdania: list, wynik: dict) -> list:
    """Granica merytoryczna § 5.3 liczona osobno dla tej odpowiedzi.
    Odcinamy CALYMI zdaniami — odpowiedz nigdy nie urywa sie w polowie.
    Przy LIMIT_ZNAKOW_ODPOWIEDZI = 0 mechanizm nie zmienia niczego."""
    if LIMIT_ZNAKOW_ODPOWIEDZI <= 0 or not zdania:
        return zdania
    zostaje, uzyte = [], 0
    for z in zdania:
        dlugosc = len((z.get("zdanie") or "").strip())
        if zostaje and uzyte + dlugosc + 1 > LIMIT_ZNAKOW_ODPOWIEDZI:
            break
        zostaje.append(z)
        uzyte += dlugosc + 1
    if len(zostaje) < len(zdania):
        wynik.setdefault("_uzupelnienia", {})["odpowiedz_przycieta"] = True
        print("silnik-lex granica odpowiedzi: %d z %d zdan, %d znakow "
              "(limit %d)" % (len(zostaje), len(zdania), uzyte,
                              LIMIT_ZNAKOW_ODPOWIEDZI), flush=True)
    return zostaje


# Bledy, przy ktorych warto powtorzyc bieg na innym koncie. Poza limitem sa to
# awarie przejsciowe (CLI wrocilo niezerowym kodem, model oddal odpowiedz nie
# w kontrakcie) — jedno konto potrafi je zwrocic, gdy pozostale trzy odpowiadaja
# poprawnie. Przekroczonego czasu NIE powtarzamy: uzytkownik czekalby dwa razy.
KODY_DO_POWTORKI = {"limit_konta", "blad_cli", "zla_koperta", "brak_json",
                    "brak_autoryzacji"}


def _blad_schematu(wynik: dict) -> bool:
    """CLI nie zmiescilo odpowiedzi modelu w schemacie JSON mimo ponowien.
    To nie jest wina konta — zmiana konta nic tu nie daje, a kosztuje drugi bieg."""
    return wynik.get("kod") == "blad_cli" and "max_structured_output" in (wynik.get("opis") or "")


def uruchom_z_rotacja(dane: dict) -> dict:
    wynik = uruchom_cli(dane)
    if not wynik.get("ok") and _blad_schematu(wynik):
        print("silnik-lex powtorka na tym samym koncie po bledzie schematu konto=%s"
              % os.path.basename(wynik.get("profil") or ""), flush=True)
        wynik = uruchom_cli(dane, wymuszony_profil=wynik.get("profil") or "")
    if wynik.get("ok") or len(PROFILE) < 2:
        return wynik
    if wynik.get("kod") not in KODY_DO_POWTORKI:
        return wynik

    # Obchodzimy wszystkie pozostale konta bez karencji, nie jedno zapasowe.
    # Przy dwoch kontach na limicie poprzednia wersja oddawala blad, choc
    # dwa konta odpowiadaly poprawnie.
    zuzyte = {wynik.get("profil")}
    pierwszy_blad = wynik
    while True:
        kandydat = next((p for p in PROFILE if p not in zuzyte
                         and _limity.get(p, 0) <= time.time()), "")
        if not kandydat:
            return pierwszy_blad
        zuzyte.add(kandydat)
        powtorka = uruchom_cli(dane, wymuszony_profil=kandydat)
        if powtorka.get("ok"):
            return powtorka
        if powtorka.get("kod") not in KODY_DO_POWTORKI:
            return powtorka


def _miedzy_plotkami(tekst: str):
    if "```" not in tekst:
        return None
    czesci = tekst.split("```")
    for c in czesci[1:]:
        c = c.strip()
        if c.startswith("json"):
            c = c[4:].strip()
        if c.startswith("{"):
            return c
    return None


def _pierwszy_obiekt(tekst: str):
    poczatek = tekst.find("{")
    if poczatek < 0:
        return None
    glebokosc = 0
    for i in range(poczatek, len(tekst)):
        if tekst[i] == "{":
            glebokosc += 1
        elif tekst[i] == "}":
            glebokosc -= 1
            if glebokosc == 0:
                return tekst[poczatek:i + 1]
    return None


def wytnij_json(tresc: str):
    tresc = (tresc or "").strip()
    if not tresc:
        return None
    for kandydat in (tresc, _miedzy_plotkami(tresc), _pierwszy_obiekt(tresc)):
        if not kandydat:
            continue
        try:
            dane = json.loads(kandydat)
        except json.JSONDecodeError:
            continue
        if isinstance(dane, dict):
            return dane
    return None


_bramka = threading.Semaphore(LIMIT_ROWNOLEGLYCH)
_zamek = threading.Lock()
_licznik = {"razem": 0, "w_toku": 0, "bledy": 0}


# ── Wyszukiwarka analityczna: pętla wielorundowa i strumień SSE ─────────────
# Trasa /szukaj zostaje bez zmian — obsługuje dzisiejszą witrynę. Rozmowa
# analityczna to osobny zestaw tras, żeby wdrożenie jednej nie kładło drugiej.

import miejsce_code_cli  # noqa: E402
import petla  # noqa: E402
import walidator_u2  # noqa: E402

SCIEZKA_BAZY = os.environ.get("LEX_SCIEZKA_BAZY", "/srv/danaco/lex/lex.db")
# Prompty faz pętli są w zestawie agenta (prompt_rozbioru, prompt_analizy). Faza rozbioru dostaje
# wlasny, waski prompt: pelny prompt wyszukiwania kosztowal 66 s samego czasu do pierwszego tokenu.

_budzet_rozmowy = {}
_schemat_analizy = None
_schemat_pelny = None
_mapa_skrotow = {}
_sesje = {}
_zamek_sesji = threading.Lock()


def _log(tekst):
    print("silnik-lex %s" % tekst, flush=True)


def _srodowisko_profilu(miejsce: miejsce_code_cli.PolecenieMiejsca):
    """Zwraca środowisko z kolejnym kontem rotacji — ta sama karuzela,
    z której korzysta trasa /szukaj. Biała lista zmiennych, bez sekretu usługi."""
    return srodowisko_cli(nastepny_profil(), miejsce)


def _wywolywacz(zestaw: types.SimpleNamespace):
    """Wywołania CLI pętli /rozmowa: konfiguracja z miejsca (przy każdym wywołaniu), nadpisania agenta z własnym
    zestawem i piaskownica jak w /szukaj."""
    return petla.Wywolywacz(lambda: miejsce_code_cli.wczytaj(), nadpisania_agenta(zestaw), MCP_KONFIGURACJA,
                            KATALOG_PRACY, _srodowisko_profilu, _log,
                            owijka=lambda polecenie, miejsce: polecenie_w_piaskownicy(polecenie, zestaw, miejsce))


def _watek_rozmowy(sesja) -> threading.Thread:
    zestaw = sesja.zestaw
    return threading.Thread(
        target=petla.przeprowadz,
        args=(sesja, _wywolywacz(zestaw), zestaw.prompt, zestaw.prompt_analizy,
              _schemat_analizy, _mapa_skrotow, zestaw.prompt_rozbioru),
        daemon=True)


def przygotuj_rozmowe():
    """Wczytuje budżet, schemat analizy i mapę skrótów aktów. Wołane raz,
    przy starcie — żeby każda rozmowa nie odpytywała bazy od nowa."""
    global _schemat_analizy, _schemat_pelny, _mapa_skrotow
    _budzet_rozmowy.update(petla.wczytaj_budzet(_log))
    try:
        with open(petla.SCIEZKA_KONTRAKTU, encoding="utf-8") as f:
            kontrakt = json.load(f)
        # Dwie postacie tego samego schematu. Drutowa jedzie do modelu jako
        # czytelny opis wyjscia; pelna (z `if`/`then`, `oneOf`, `maxItems: 0`)
        # zostaje na serwerze i to ona rozstrzyga o przyjeciu odpowiedzi.
        _schemat_analizy = petla.schemat_analizy(kontrakt)
        _schemat_pelny = petla.schemat_analizy_pelny(kontrakt)
        _log("rozmowa: schemat analizy wczytany z kontraktu "
             "(drutowy %d B, pelny %d B)"
             % (len(json.dumps(_schemat_analizy)),
                len(json.dumps(_schemat_pelny))))
    except Exception as blad:  # noqa: BLE001
        _schemat_analizy = None
        _schemat_pelny = None
        _log("rozmowa: BRAK schematu analizy (%s) — trasa /rozmowa oddaje 503"
             % blad)
    _mapa_skrotow = petla.wczytaj_mape_skrotow(SCIEZKA_BAZY, _log)


def _sprzataj_sesje():
    granica = time.time() - _budzet_rozmowy.get("sesja_ttl_s", 900)
    with _zamek_sesji:
        do_usuniecia = [i for i, s in _sesje.items()
                        if s.ostatni_dotyk < granica]
        for i in do_usuniecia:
            del _sesje[i]
    if do_usuniecia:
        _log("rozmowa: usunieto %d wygaslych sesji" % len(do_usuniecia))


def _sesja(id_sesji):
    with _zamek_sesji:
        return _sesje.get(id_sesji)


_most_bufor = {"czas": 0.0, "stan": "nieznany"}
_MOST_URL = os.environ.get("LEX_MOST_URL", "http://127.0.0.1:8014/mcp")


def _stan_mostu() -> str:
    """Most MCP na danaco-data: kazda odpowiedz HTTP = zyje (406 bez naglowkow MCP tez),
    blad polaczenia = niedostepny. Wynik trzymany 10 s, zeby /stan nie odpytywal mostu w kolko."""
    teraz = time.time()
    if teraz - _most_bufor["czas"] < 10:
        return _most_bufor["stan"]
    try:
        urllib.request.urlopen(urllib.request.Request(_MOST_URL, method="GET"), timeout=2)
        stan = "sprawny"
    except urllib.error.HTTPError:
        stan = "sprawny"
    except Exception:  # noqa: BLE001
        stan = "niedostepny"
    _most_bufor.update({"czas": teraz, "stan": stan})
    return stan


class Uchwyt(BaseHTTPRequestHandler):
    server_version = "DanacoLexSilnik/1.0"

    def log_message(self, format, *args):  # noqa: A002
        print("silnik-lex %s - %s" % (self.client_address[0], format % args), flush=True)

    def _odpowiedz(self, kod: int, tresc: dict):
        cialo = json.dumps(tresc, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cialo)))
        self.end_headers()
        self.wfile.write(cialo)

    def _sekret_zgodny(self) -> bool:
        if not SEKRET:
            return False
        return hmac.compare_digest(self.headers.get("X-Lex-Sekret", ""), SEKRET)

    # ── SSE ──
    def _otworz_strumien(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache, no-transform")
        # Odpowiedź nie ma Content-Length, więc jedynym sygnałem końca dla
        # klienta jest zamknięcie połączenia. Bez tego klient po ramce
        # `lex.zakonczono` wisi do własnego limitu czasu — zmierzone 05.09.
        self.send_header("Connection", "close")
        self.close_connection = True
        # Bez tego nginx buforuje strumień i użytkownik widzi wszystko naraz
        # na końcu — czyli dokładnie to, czego strumień miał uniknąć.
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        self._pisz(": otwarto\n")
        self._pisz("retry: %d\n\n" % _budzet_rozmowy.get("sse_retry_ms", 3000))

    def _pisz(self, tekst):
        self.wfile.write(tekst.encode("utf-8"))
        self.wfile.flush()

    def _ramka(self, ramka):
        self._pisz("id: %d\nevent: %s\ndata: %s\n\n"
                   % (ramka["nr"], ramka["typ"],
                      json.dumps(ramka, ensure_ascii=False)))

    def _pompuj(self, sesja, od_nr):
        """Wypycha ramki sesji do klienta aż do `lex.zakonczono`."""
        puls = _budzet_rozmowy.get("sse_puls_s", 15)
        ostatni = od_nr
        for ramka in sesja.ramki_po(ostatni):
            self._ramka(ramka)
            ostatni = ramka["nr"]
        while True:
            nowe = sesja.czekaj_na_ramke(ostatni, puls)
            if not nowe:
                if sesja.zamknieta and not sesja.ramki_po(ostatni):
                    return
                self._pisz(": puls\n\n")
                continue
            for ramka in nowe:
                self._ramka(ramka)
                ostatni = ramka["nr"]
                if ramka["typ"] == "lex.zakonczono":
                    return

    def do_GET(self):
        if self.path.startswith("/rozmowa/strumien"):
            self._wznow_strumien()
            return
        if self.path != "/stan":
            self._odpowiedz(404, {"blad": "nieznana sciezka"})
            return
        with _zamek:
            stan = dict(_licznik)
        stan.update({"model": model_miejsca(), "miejsce": miejsce_code_cli.MIEJSCE, "profile": len(PROFILE),
                     "na_karencji": sum(1 for v in _limity.values() if v > time.time()),
                     "limit_znakow": LIMIT_ZNAKOW_ODPOWIEDZI,
                     "maks_tokenow": MAKS_TOKENOW_WYJSCIA or "bez limitu",
                     "piaskownica": PIASKOWNICA,
                     "agenci": {n: zestaw_kompletny(z) for n, z in ZESTAWY_AGENTOW.items()},
                     "most": _stan_mostu()})
        self._odpowiedz(200, stan)

    def _wznow_strumien(self):
        if not self._sekret_zgodny():
            self._odpowiedz(401, {"blad": "brak uprawnienia"})
            return
        from urllib.parse import parse_qs, urlparse
        pytanie = parse_qs(urlparse(self.path).query)
        id_sesji = (pytanie.get("id_sesji") or [""])[0]
        sesja = _sesja(id_sesji)
        if sesja is None:
            self._odpowiedz(410, {"blad": "sesja wygasla",
                                  "kod": "sesja_wygasla"})
            return
        try:
            od_nr = int(self.headers.get("Last-Event-ID") or 0)
        except ValueError:
            od_nr = 0
        with sesja.zamek:
            najstarsza = sesja.ramki[0]["nr"] if sesja.ramki else 0
        self._otworz_strumien()
        if od_nr and najstarsza > od_nr + 1:
            # Bufor nie sięga tak daleko wstecz. Mówimy to wprost i oddajemy
            # pełny stan zamiast udawać ciągłość.
            self._ramka({"nr": 0, "typ": "lex.blad", "kod": "luka_w_dzienniku",
                         "id_sesji": sesja.id,
                         "komunikat": "Część zdarzeń wypadła z bufora; "
                                      "poniżej pełny stan sesji.",
                         "mozna_ponowic": False})
            od_nr = 0
        try:
            self._pompuj(sesja, od_nr)
        except (BrokenPipeError, ConnectionResetError):
            _log("rozmowa %s klient odlaczyl sie od strumienia" % sesja.id[:8])

    def _czytaj_cialo(self):
        try:
            dlugosc = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(dlugosc) or b"{}")
        except Exception:  # noqa: BLE001
            return None

    def _rozmowa_start(self):
        if not self._sekret_zgodny():
            self._odpowiedz(401, {"blad": "brak uprawnienia"})
            return
        if _schemat_analizy is None:
            self._odpowiedz(503, {"blad": "brak kontraktu",
                                  "opis": "kontrakt.json ze schematem analizy "
                                          "nie jest wczytany"})
            return
        dane = self._czytaj_cialo()
        if dane is None:
            self._odpowiedz(400, {"blad": "zle zadanie"})
            return
        fraza = (dane.get("fraza") or dane.get("pytanie") or "").strip()
        if not (1 <= len(fraza) <= 2000):
            self._odpowiedz(400, {"blad": "fraza ma miec 1..2000 znakow"})
            return
        zestaw = zestaw_agenta(dane)
        if zestaw is None:
            self._odpowiedz(400, {"blad": "nieznany agent", "agenci": sorted(ZESTAWY_AGENTOW)})
            return

        _sprzataj_sesje()
        sesja = petla.Sesja(fraza, dict(_budzet_rozmowy), _log)
        sesja.schemat_pelny = _schemat_pelny
        # Agent sesji jest stały: doprecyzowanie biegnie w tym samym zestawie.
        sesja.zestaw = zestaw
        with _zamek_sesji:
            _sesje[sesja.id] = sesja
        _log("rozmowa %s START agent=%s fraza=%r" % (sesja.id[:8], zestaw.nazwa, fraza[:80]))

        _watek_rozmowy(sesja).start()

        self._otworz_strumien()
        self._ramka({"nr": 0, "typ": "lex.utworzona", "id_sesji": sesja.id,
                     "czas": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                     "fraza": fraza})
        try:
            self._pompuj(sesja, 0)
        except (BrokenPipeError, ConnectionResetError):
            _log("rozmowa %s klient odlaczyl sie; bieg trwa dalej"
                 % sesja.id[:8])

    def _rozmowa_odpowiedz(self):
        if not self._sekret_zgodny():
            self._odpowiedz(401, {"blad": "brak uprawnienia"})
            return
        dane = self._czytaj_cialo()
        if dane is None:
            self._odpowiedz(400, {"blad": "zle zadanie"})
            return
        sesja = _sesja(dane.get("id_sesji") or "")
        if sesja is None:
            self._odpowiedz(410, {"blad": "sesja wygasla"})
            return
        wybrana = dane.get("wybrana_opcja")
        tekst = dane.get("tekst")
        pominieto = bool(dane.get("pominieto"))
        podane = sum(1 for w in (wybrana, tekst) if w) + (1 if pominieto else 0)
        if podane != 1:
            self._odpowiedz(400, {
                "blad": "dokladnie jedno z wybrana_opcja / tekst / pominieto"})
            return
        if sesja.pytanie_biezace is None:
            self._odpowiedz(409, {"blad": "sesja nie czeka na odpowiedz"})
            return
        with sesja.zdarzenie:
            sesja.odpowiedz_uzytkownika = {
                "wybrana_opcja": wybrana, "tekst": tekst,
                "pominieto": pominieto}
            sesja.zdarzenie.notify_all()
        self._odpowiedz(200, {"ok": True, "id_sesji": sesja.id,
                              "wariantowe": pominieto})

    def _rozmowa_doprecyzuj(self):
        if not self._sekret_zgodny():
            self._odpowiedz(401, {"blad": "brak uprawnienia"})
            return
        dane = self._czytaj_cialo()
        if dane is None:
            self._odpowiedz(400, {"blad": "zle zadanie"})
            return
        sesja = _sesja(dane.get("id_sesji") or "")
        if sesja is None:
            self._odpowiedz(410, {"blad": "sesja wygasla"})
            return
        fraza = (dane.get("fraza") or "").strip()
        if not fraza:
            self._odpowiedz(400, {"blad": "pusta fraza"})
            return
        # Doprecyzowanie DOKŁADA do rejestru, nie kasuje go — numeracja
        # przypisów jest ciągła w obrębie sesji (kontrakt § 1.2).
        sesja.rejestr.zamrozony = False
        sesja.fraza = fraza
        sesja.zamknieta = False
        sesja.powod = None
        sesja.rundy = 0
        sesja.rundy_bez_postepu = 0
        sesja.start = time.time()
        for w in sesja.wymiary:
            w["_pokryty"] = False
        _watek_rozmowy(sesja).start()
        self._odpowiedz(200, {"ok": True, "id_sesji": sesja.id,
                              "strumien": "/rozmowa/strumien?id_sesji=%s"
                                          % sesja.id})

    def do_POST(self):
        if self.path == "/rozmowa":
            self._rozmowa_start()
            return
        if self.path == "/rozmowa/odpowiedz":
            self._rozmowa_odpowiedz()
            return
        if self.path == "/rozmowa/doprecyzuj":
            self._rozmowa_doprecyzuj()
            return
        if self.path != "/szukaj":
            self._odpowiedz(404, {"blad": "nieznana sciezka"})
            return
        if not self._sekret_zgodny():
            self._odpowiedz(401, {"blad": "brak uprawnienia"})
            return
        try:
            dlugosc = int(self.headers.get("Content-Length") or 0)
            dane = json.loads(self.rfile.read(dlugosc) or b"{}")
        except Exception:
            self._odpowiedz(400, {"blad": "zle zadanie"})
            return
        if not (dane.get("pytanie") or "").strip():
            self._odpowiedz(400, {"blad": "puste pytanie"})
            return
        if zestaw_agenta(dane) is None:
            self._odpowiedz(400, {"blad": "nieznany agent", "agenci": sorted(ZESTAWY_AGENTOW)})
            return

        zapytanie_id = str(uuid.uuid4())
        with _zamek:
            _licznik["razem"] += 1
            przed_nami = _licznik["w_toku"]
            _licznik["w_toku"] += 1
        with _bramka:
            try:
                wynik = uruchom_z_rotacja(dane)
            except subprocess.TimeoutExpired:
                wynik = {"ok": False, "kod": "przekroczony_czas",
                         "czas_ms": LIMIT_CZASU_S * 1000}
            except Exception as blad:  # noqa: BLE001
                wynik = {"ok": False, "kod": "blad_silnika", "opis": str(blad)[:300]}
            finally:
                with _zamek:
                    _licznik["w_toku"] -= 1
                    if not wynik.get("ok"):
                        _licznik["bledy"] += 1
        wynik["zapytanie_id"] = zapytanie_id
        wynik["przed_nami"] = przed_nami
        if wynik.get("ok"):
            wynik["wynik"].setdefault("_meta", {})["przed_nami"] = przed_nami
        self._odpowiedz(200 if wynik.get("ok") else 502, wynik)


def main() -> None:
    if not SEKRET:
        raise SystemExit("Brak LEX_SILNIK_SEKRET — silnik nie wstaje bez sekretu.")
    os.makedirs(KATALOG_PRACY, exist_ok=True)
    wznowione = wczytaj_karencje()
    if wznowione:
        print("silnik danaco-lex: wznowiono karencje %d konta/kont"
              % wznowione, flush=True)
    przygotuj_rozmowe()
    for nazwa, zestaw in ZESTAWY_AGENTOW.items():
        if not zestaw_kompletny(zestaw):
            print("UWAGA: niekompletny zestaw agenta %s w %s — jego biegi skończą się błędem CLI"
                  % (nazwa, zestaw.katalog), flush=True)
    serwer = ThreadingHTTPServer((ADRES, PORT), Uchwyt)
    print("silnik danaco-lex: nasluch %s:%s, model %s, profile %d"
          % (ADRES, PORT, model_miejsca(), len(PROFILE)), flush=True)
    print("silnik danaco-lex: rozmowa analityczna rundy<=%d (zlozone %d), "
          "czas<=%d s, pierwszy wynik<=%d s, wywolan szukaj<=%d"
          % (_budzet_rozmowy.get("rundy_maks"),
             _budzet_rozmowy.get("rundy_maks_zlozone"),
             _budzet_rozmowy.get("czas_calkowity_s"),
             _budzet_rozmowy.get("czas_do_pierwszego_wyniku_s"),
             _budzet_rozmowy.get("wywolan_szukaj_maks")), flush=True)
    serwer.serve_forever()


if __name__ == "__main__":
    main()

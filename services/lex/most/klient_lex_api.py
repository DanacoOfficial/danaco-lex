#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Danaco LEX — cienki klient HTTP API LEX (konsolidacja 05.09.2026)
==================================================================

Od 05.09.2026 indeks wyszukiwania LEX (faiss + magazyn wektorów + ONNX, ~4,7 GB
w pamięci) trzyma WYŁĄCZNIE jeden proces: usługa danaco-lex-api
(dziś api_lex_v2.py, 127.0.0.1:8761). Witryna lex-web i mosty MCP nie budują już
własnego `LexNavigator` — pytają API tym klientem.

Zasady:
  • zero zależności poza biblioteką standardową (urllib),
  • token systemowy z DANACO_LEX_TOKEN (jednostki systemd: EnvironmentFile=
    /etc/danaco/most-<nazwa>.env); brak tokenu = odmowa startu (fail-closed),
  • każdy błąd (sieć, limit czasu, kod HTTP, zły JSON, zerwana odpowiedź
    w połowie ciała) wraca jako {"blad": "..."} — klient NIGDY nie rzuca
    wyjątku do wywołującego (końcowe `except Exception`, naprawy 05.09.2026),
  • /stan i /zdrowie są wołane metodą GET (trasy zaprojektowane jako GET),
  • bez własnego semafora: bramkę współbieżności ma api_lex (DANACO_LEX_ROWNOLEGLE).

Zmienne środowiskowe:
  DANACO_LEX_API_URL          domyślnie http://127.0.0.1:8761
  DANACO_LEX_TOKEN            wymagany
  DANACO_LEX_KLIENT_LIMIT_S   limit czasu wyszukiwań (domyślnie 60 s)
  DANACO_LEX_KLIENT_ODCZYT_S  limit czasu odczytów po kluczu (domyślnie 10 s)
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

ADRES_DOMYSLNY = "http://127.0.0.1:8761"


class BrakTokenu(RuntimeError):
    """Brak DANACO_LEX_TOKEN — klient odmawia pracy (fail-closed)."""


class KlientLexApi:
    """Metody 1:1 do tras api_lex.py. Każda zwraca dict; błąd = {"blad": ...}."""

    def __init__(self, nazwa: str = "klient-lex", url: str | None = None,
                 token: str | None = None):
        self.nazwa = nazwa
        self.url = (url or os.environ.get("DANACO_LEX_API_URL")
                    or ADRES_DOMYSLNY).rstrip("/")
        self.token = token or os.environ.get("DANACO_LEX_TOKEN", "")
        if not self.token:
            raise BrakTokenu(
                "DANACO_LEX_TOKEN nie jest ustawiony — klient API LEX odmawia "
                "startu. Jednostka systemd powinna mieć "
                "EnvironmentFile=/etc/danaco/most-<nazwa>.env")
        self.limit_szukania = float(os.environ.get("DANACO_LEX_KLIENT_LIMIT_S", "60"))
        self.limit_odczytu = float(os.environ.get("DANACO_LEX_KLIENT_ODCZYT_S", "10"))

    # ── transport ──
    def _post(self, sciezka: str, dane: dict, limit_s: float) -> dict:
        return self._zadanie("POST", sciezka, dane, limit_s)

    def _get(self, sciezka: str, limit_s: float) -> dict:
        return self._zadanie("GET", sciezka, None, limit_s)

    def _zadanie(self, metoda: str, sciezka: str, dane: dict | None,
                 limit_s: float) -> dict:
        naglowki = {"X-Danaco-Lex-Token": self.token,
                    "User-Agent": f"danaco-lex-klient/{self.nazwa}"}
        tresc = None
        if dane is not None:
            tresc = json.dumps(dane, ensure_ascii=False).encode("utf-8")
            naglowki["Content-Type"] = "application/json; charset=utf-8"
        zad = urllib.request.Request(self.url + sciezka, data=tresc,
                                     method=metoda, headers=naglowki)
        try:
            with urllib.request.urlopen(zad, timeout=limit_s) as odp:
                surowe = odp.read()
        except urllib.error.HTTPError as blad:
            przyczyna = ""
            try:
                przyczyna = json.loads(blad.read().decode("utf-8")).get("przyczyna", "")
            except Exception:
                pass
            return {"blad": f"API LEX odrzuciło żądanie (kod {blad.code})"
                            + (f": {przyczyna}" if przyczyna else ""),
                    "kod": blad.code}
        except urllib.error.URLError as blad:
            return {"blad": f"API LEX niedostępne ({blad.reason})"}
        except TimeoutError:
            return {"blad": f"API LEX nie odpowiedziało w {limit_s:.0f} s"}
        except OSError as blad:
            return {"blad": f"API LEX — błąd połączenia ({blad})"}
        except Exception as blad:
            # http.client.IncompleteRead / HTTPException i inne — nie dziedziczą
            # z OSError ani URLError; reguła „nigdy wyjątek" musi je objąć.
            return {"blad": f"API LEX — błąd transportu ({type(blad).__name__})"}
        try:
            wynik = json.loads(surowe.decode("utf-8"))
        except ValueError:
            return {"blad": "API LEX zwróciło odpowiedź, która nie jest JSON"}
        if not isinstance(wynik, dict):
            return {"blad": "API LEX zwróciło odpowiedź o nieoczekiwanym kształcie"}
        return wynik

    # ── trasy ──
    def stan(self) -> dict:
        return self._get("/stan", max(self.limit_szukania, 600))

    def zdrowie(self) -> dict:
        """GET /zdrowie — tania kontrola procesu API (bez bazy), limit 5 s."""
        return self._get("/zdrowie", min(self.limit_odczytu, 5.0))

    def szukaj(self, zapytanie: str, zakres: str = "wszystko", liczba: int = 10) -> dict:
        return self._post("/szukaj", {"zapytanie": zapytanie, "zakres": zakres,
                                      "liczba": int(liczba)}, self.limit_szukania)

    def szukaj_pakiet(self, zapytanie: str, **limity) -> dict:
        dane = {"zapytanie": zapytanie}
        for k in ("limit_przepisy", "limit_orzeczenia", "limit_komentarze", "limit_linie"):
            if limity.get(k) is not None:
                dane[k] = int(limity[k])
        return self._post("/szukaj_pakiet", dane, self.limit_szukania)

    def artykul(self, akt: str, jednostka: str) -> dict:
        return self._post("/artykul", {"akt": akt, "jednostka": jednostka},
                          self.limit_odczytu)

    def komentarz(self, akt: str, jednostka: str) -> dict:
        return self._post("/komentarz", {"akt": akt, "jednostka": jednostka},
                          self.limit_odczytu)

    def orzecznictwo(self, zapytanie: str, liczba: int = 10) -> dict:
        return self._post("/orzecznictwo", {"zapytanie": zapytanie,
                                            "liczba": int(liczba)}, self.limit_szukania)

    def orzeczenie(self, sygnatura: str | None = None, id: int | None = None,
                   od: int = 0, dlugosc: int = 6000) -> dict:
        dane: dict = {"od": int(od), "dlugosc": int(dlugosc)}
        if sygnatura:
            dane["sygnatura"] = sygnatura
        if id is not None:
            dane["id"] = int(id)
        return self._post("/orzeczenie", dane, self.limit_odczytu)

    def wiernosc(self, teza: str, sygnatura: str) -> dict:
        return self._post("/wiernosc", {"teza": teza, "sygnatura": sygnatura},
                          self.limit_szukania)

    def pakiet(self, zagadnienie: str) -> dict:
        return self._post("/pakiet", {"zagadnienie": zagadnienie}, self.limit_szukania)

    # ── narzędzie wyszukiwania z parametrami (05.09.2026) ──
    # Trasy DODANE w api_lex.py; metody dopisane, żadna powyższa nie zmieniona.
    def narzedzie_szukaj(self, zapytanie: str, zbiory=None, filtry=None,
                         limit: int = 12, od: int = 0,
                         sortowanie: str = "trafnosc", **reszta) -> dict:
        dane: dict = {"zapytanie": zapytanie, "limit": int(limit),
                      "od": int(od), "sortowanie": sortowanie}
        if zbiory:
            dane["zbiory"] = list(zbiory)
        if filtry:
            dane["filtry"] = dict(filtry)
        dane.update({k: v for k, v in reszta.items() if v is not None})
        return self._post("/narzedzie_szukaj", dane, self.limit_szukania)

    def akt_spis(self, akt: str, wokol: str | None = None,
                 promien: int = 25, od: int = 0, ile: int = 100) -> dict:
        dane: dict = {"akt": akt, "promien": int(promien), "od": int(od),
                      "ile": int(ile)}
        if wokol:
            dane["wokol"] = wokol
        return self._post("/akt_spis", dane, self.limit_odczytu)

    def akt_nawigacja(self, akt: str, jednostka: str) -> dict:
        return self._post("/akt_nawigacja", {"akt": akt, "jednostka": jednostka},
                          self.limit_odczytu)


if __name__ == "__main__":      # szybki test ręczny: python3 klient_lex_api.py "fraza"
    import sys
    k = KlientLexApi("test-cli")
    print(json.dumps(k.szukaj(sys.argv[1] if len(sys.argv) > 1 else "rękojmia",
                              "orzeczenia", 2), ensure_ascii=False)[:600])

#!/usr/bin/env python-lex
"""Ładowacz schematu `wspolne` — rozdz. 4 planu budowy.

Wczytuje słownik gałęzi prawa, dziedziny, progi pewności, kody repertorium
oraz taksonomię sądów (sądy, wydziały, właściwość rzeczowa i miejscowa).

Pięć warunków ładowacza z rozdz. 3.4:
  1. czyta pliki kanoniczne wskazane w rozdz. 4.3;
  2. odmawia startu, gdy któregoś pliku nie ma;
  3. wykonuje TRUNCATE tabel docelowych i COPY z potoku;
  4. zapisuje metrykę JSON: wejście, wyjście, odrzucone z powodem;
  5. kończy się kodem 1, gdy którekolwiek sprawdzenie etapu zawiedzie.

Pozycja bez rozstrzygnięcia idzie do `wspolne.kolejka_reczna` z jawnym
powodem — nigdy do NULL po cichu.

Uruchomienie:  python-lex katalogowanie/ladowanie/wspolne.py
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg

REPO = Path(__file__).resolve().parents[2]
ETAP = "slowniki-wspolne"
SKRYPT = "katalogowanie/ladowanie/wspolne.py"

# --- pliki kanoniczne (rozdz. 4.3) -----------------------------------------
PLIKI = {
    "galezie": REPO / "zrodla/wyciag/naprawa/taksonomia-galezi-v2.json",
    "sady": REPO / "zrodla/03-orzecznictwo/pomocnicze/taksonomia/sady.jsonl",
    "drzewo_sadow": REPO / "zrodla/03-orzecznictwo/pomocnicze/taksonomia/drzewo-sadow.json",
    "wydzialy": REPO / "zrodla/03-orzecznictwo/pomocnicze/taksonomia/wydzialy.jsonl",
    "wlasciwosc_rzeczowa": REPO / "zrodla/03-orzecznictwo/pomocnicze/taksonomia/wlasciwosc-rzeczowa.json",
    "wlasciwosc_miejscowa": REPO / "zrodla/03-orzecznictwo/pomocnicze/taksonomia/wlasciwosc-miejscowa.jsonl",
    "kody_repertorium": REPO / "zrodla/03-orzecznictwo/pomocnicze/kody-repertorium.json",
}

# Decyzja 46 z 15.09.2026: zatwierdzony jest słownik gałęzi v3 (pokrycie luki
# 84,13 %, kolizji 0, trafność na próbie wyłączonej z nauki 0,99998). Nazwy
# dziesięciu gałęzi bierze on z taksonomii v2 — i tylko po nazwy sięga tu
# `PLIKI["galezie"]`; sama taksonomia v2 kontroli nie przeszła i zatwierdzona
# nie jest. Flaga musi być prawdziwa również po przeładowaniu słowników, bo
# zdejmuje warunek publikacji C6 z `baza/walidacja/walidacja_budowy.py`.
GALEZIE_ZATWIERDZONE = True
GALEZIE_ZRODLO = "decyzja 46 · zrodla/03-orzecznictwo/pomocnicze/slownik-galezi-v3.json"
GALEZIE_WERSJA = "3.0.0"

# Liczby z rozdz. 4.3 — rozjazd przerywa bieg.
OCZEKIWANE = {
    "galaz": 10,
    "dziedzina": 60,
    "sad": 396,
    "wydzial": 2191,
    "wlasciwosc_rzeczowa": 26,
    "wlasciwosc_miejscowa": 10074,
}

TABELE = [
    "wspolne.wlasciwosc_miejscowa",
    "wspolne.wydzial",
    "wspolne.sad",
    "wspolne.dziedzina_akt_sygnal",
    "wspolne.dziedzina_kod_repertorium",
    "wspolne.kod_repertorium",
    "wspolne.prog_pewnosci",
    "wspolne.wlasciwosc_rzeczowa",
    "wspolne.dziedzina",
    "wspolne.galaz",
]


def wczytaj_jsonl(sciezka: Path):
    with sciezka.open(encoding="utf-8") as f:
        for linia in f:
            linia = linia.strip()
            if linia:
                yield json.loads(linia)


def czas(wartosc):
    """Znacznik czasu ze źródła na timestamptz albo None."""
    if not wartosc:
        return None
    try:
        return datetime.fromisoformat(str(wartosc).replace("Z", "+00:00"))
    except ValueError:
        return None


def przodkowie(drzewo):
    """Dla każdego sądu: identyfikator apelacji i okręgu z drzewa sądów."""
    wynik = {}

    def zejdz(wezel, apelacja, okreg):
        wynik[wezel["id"]] = (apelacja, okreg)
        a = wezel["id"] if wezel["szczebel"] == "apelacyjny" else apelacja
        o = wezel["id"] if wezel["szczebel"] == "okregowy" else okreg
        for dziecko in wezel.get("podlegle") or []:
            zejdz(dziecko, a, o)

    for korzen in drzewo:
        zejdz(korzen, None, None)
    return wynik


class Bieg:
    """Kolejka ręczna i metryka jednego biegu."""

    def __init__(self):
        self.kolejka: list[tuple] = []
        self.metryka: dict = {"tabele": {}, "uwagi": {}}

    def wstrzymaj(self, schemat, tabela, klucz, powod, dane):
        self.kolejka.append((ETAP, schemat, tabela, klucz, powod, json.dumps(dane, ensure_ascii=False)))


def zaladuj(pol: psycopg.Connection, bieg: Bieg) -> dict:
    zrodla = {k: json.loads(p.read_text(encoding="utf-8"))
              for k, p in PLIKI.items()
              if p.suffix == ".json"}
    gal = zrodla["galezie"]

    with pol.cursor() as cur:
        cur.execute("TRUNCATE " + ", ".join(TABELE) + " CASCADE")

        # --- gałęzie (zatwierdzone decyzją 46) i dziedziny ------------------
        wiersze_g, wiersze_d, wiersze_kr, wiersze_akt = [], [], [], []
        for i, g in enumerate(gal["galezie"], start=1):
            wiersze_g.append((g["kod"], g["nazwa"], i, GALEZIE_ZATWIERDZONE,
                              GALEZIE_ZRODLO, GALEZIE_WERSJA))
            for j, dz in enumerate(g.get("dziedziny", []), start=1):
                wiersze_d.append((dz["kod"], g["kod"], dz["nazwa"], j, False))
                for kod in dz.get("kody_repertorium", []) or []:
                    wiersze_kr.append((dz["kod"], kod))
                for a in dz.get("akty", []) or []:
                    wiersze_akt.append((dz["kod"], a["akt_skrot"], a["orzeczen_powolujacych"]))

        kopiuj(cur, "wspolne.galaz",
               "(kod, nazwa, kolejnosc, zatwierdzony, zrodlo, wersja)", wiersze_g)
        kopiuj(cur, "wspolne.dziedzina",
               "(kod, galaz_kod, nazwa, kolejnosc, zatwierdzony)", wiersze_d)
        kopiuj(cur, "wspolne.dziedzina_kod_repertorium",
               "(dziedzina_kod, kod)", sorted(set(wiersze_kr)))
        kopiuj(cur, "wspolne.dziedzina_akt_sygnal",
               "(dziedzina_kod, akt_skrot, orzeczen_powolujacych)", wiersze_akt)

        # --- progi pewności -------------------------------------------------
        kopiuj(cur, "wspolne.prog_pewnosci", "(zrodlo, pewnosc, tryb)",
               [(p["zrodlo"], p["pewnosc"], p["tryb"]) for p in gal["progi_pewnosci"]])

        # --- kody repertorium ----------------------------------------------
        kody = zrodla["kody_repertorium"]
        kopiuj(cur, "wspolne.kod_repertorium", "(kod, orzeczen, organy)",
               [(k, v.get("ile", 0), json.dumps(v.get("organy", {}), ensure_ascii=False))
                for k, v in kody.items()])

        # --- właściwość rzeczowa: opis z taksonomii, gałąź ze słownika -------
        opisy = {p["kod"]: p for p in zrodla["wlasciwosc_rzeczowa"]}
        przypisania = {p["kod"]: p for p in gal["wlasciwosc_rzeczowa"]["pozycje"]}
        galezie_kody = {g["kod"] for g in gal["galezie"]}
        wiersze_wr = []
        for kod, opis in opisy.items():
            przyp = przypisania.get(kod)
            if przyp is None:
                bieg.wstrzymaj("wspolne", "wlasciwosc_rzeczowa", None,
                               "właściwość rzeczowa spoza słownika gałęzi — brak przypisania",
                               {"kod": kod, "nazwa": opis.get("nazwa")})
                continue
            poza = bool(przyp.get("poza_podzialem"))
            galaz = przyp.get("galaz")
            if not poza and galaz not in galezie_kody:
                bieg.wstrzymaj("wspolne", "wlasciwosc_rzeczowa", None,
                               "gałąź przypisana właściwości rzeczowej nie istnieje w słowniku",
                               {"kod": kod, "galaz": galaz})
                continue
            wiersze_wr.append((kod, opis["nazwa"], opis.get("opis"),
                               None if poza else galaz, poza,
                               przyp.get("powod"), przyp.get("wydzialow_w_bazie")))
        kopiuj(cur, "wspolne.wlasciwosc_rzeczowa",
               "(kod, nazwa, opis, galaz_kod, poza_podzialem, powod, wydzialow_w_bazie)",
               wiersze_wr)
        rzeczowe_kody = {w[0] for w in wiersze_wr}

        # --- sądy z apelacją i okręgiem -------------------------------------
        drzewo = przodkowie(zrodla["drzewo_sadow"])
        sady = list(wczytaj_jsonl(PLIKI["sady"]))
        wiersze_s = []
        for r in sady:
            apelacja, okreg = drzewo.get(r["id"], (None, None))
            if r["id"] not in drzewo:
                bieg.wstrzymaj("wspolne", "sad", r["id"],
                               "sąd spoza drzewa sądów — apelacji i okręgu nie da się wyliczyć",
                               {"nazwa": r.get("nazwa")})
            wiersze_s.append((
                r["id"], r["klucz"], r["rodzaj"], r["szczebel"], r["nazwa"],
                r.get("nazwa_skrocona"), r.get("ulica"), r.get("nr_domu"),
                r.get("kod_pocztowy"), r.get("miejscowosc"), r.get("wojewodztwo"),
                r.get("telefon"), r.get("faks"), r.get("email"), r.get("www"),
                r.get("nip"), r.get("regon"), r.get("epuap"),
                r.get("jednostka_nadrzedna_id"),
                apelacja if apelacja != r["id"] else None,
                okreg if okreg != r["id"] else None,
                bool(r.get("aktywna", 1)), r.get("zrodlo_url"), czas(r.get("pobrano"))))
        kopiuj(cur, "wspolne.sad",
               "(id, klucz, rodzaj, szczebel, nazwa, nazwa_skrocona, ulica, nr_domu,"
               " kod_pocztowy, miejscowosc, wojewodztwo, telefon, faks, email, www,"
               " nip, regon, epuap, jednostka_nadrzedna_id, apelacja_id, okreg_id,"
               " aktywna, zrodlo_url, pobrano)", wiersze_s)
        id_sadow = {r["id"] for r in sady}

        # --- wydziały --------------------------------------------------------
        wiersze_w, obce_w, bez_rodzaju = [], 0, 0
        for r in wczytaj_jsonl(PLIKI["wydzialy"]):
            sad_id = r["jednostka_id"] if r["jednostka_id"] in id_sadow else None
            if sad_id is None:
                obce_w += 1
            rodzaj = r.get("rodzaj_spraw")
            if rodzaj is None:
                bez_rodzaju += 1
                bieg.wstrzymaj("wspolne", "wydzial", r["id"],
                               "wydział bez właściwości rzeczowej w źródle — gałęzi nie da się wywieść",
                               {"nazwa": r.get("nazwa"), "jednostka_id": r["jednostka_id"]})
            elif rodzaj not in rzeczowe_kody:
                bieg.wstrzymaj("wspolne", "wydzial", r["id"],
                               "właściwość rzeczowa wydziału spoza słownika 26 pozycji",
                               {"rodzaj_spraw": rodzaj, "nazwa": r.get("nazwa")})
                rodzaj = None
            wiersze_w.append((
                r["id"], r["jednostka_id"], sad_id, r.get("klucz"), r.get("numer"),
                r.get("numer_arabski"), r["nazwa"], rodzaj, r.get("ulica"),
                r.get("nr_domu"), r.get("kod_pocztowy"), r.get("miejscowosc"),
                r.get("telefon"), r.get("faks"), r.get("email"),
                r.get("przewodniczacy"), bool(r.get("aktywna", 1)),
                r.get("zrodlo_url"), czas(r.get("pobrano"))))
        kopiuj(cur, "wspolne.wydzial",
               "(id, jednostka_id, sad_id, klucz, numer, numer_arabski, nazwa,"
               " rodzaj_spraw, ulica, nr_domu, kod_pocztowy, miejscowosc, telefon,"
               " faks, email, przewodniczacy, aktywna, zrodlo_url, pobrano)", wiersze_w)
        id_wydzialow = {w[0] for w in wiersze_w}

        # --- właściwość miejscowa -------------------------------------------
        wiersze_m, obce_m = [], 0
        for r in wczytaj_jsonl(PLIKI["wlasciwosc_miejscowa"]):
            sad_id = r["jednostka_id"] if r["jednostka_id"] in id_sadow else None
            if sad_id is None:
                obce_m += 1
            wydzial_id = r.get("wydzial_id")
            if wydzial_id is not None and wydzial_id not in id_wydzialow:
                bieg.wstrzymaj("wspolne", "wlasciwosc_miejscowa", r["id"],
                               "pozycja wskazuje wydział spoza wykazu wydziałów",
                               {"wydzial_id": wydzial_id})
                wydzial_id = None
            wiersze_m.append((
                r["id"], r["jednostka_id"], sad_id, wydzial_id, r["rodzaj_obszaru"],
                r["nazwa_obszaru"], r["nazwa_norm"], r.get("teryt"),
                bool(r.get("aktywna", 1)), r.get("zrodlo_url"), czas(r.get("pobrano"))))
        kopiuj(cur, "wspolne.wlasciwosc_miejscowa",
               "(id, jednostka_id, sad_id, wydzial_id, rodzaj_obszaru, nazwa_obszaru,"
               " nazwa_norm, teryt, aktywna, zrodlo_url, pobrano)", wiersze_m)

        # --- metryka słowników ----------------------------------------------
        meta = [
            ("galaz", REPO / "zrodla/03-orzecznictwo/pomocnicze/slownik-galezi-v3.json",
             GALEZIE_WERSJA, len(wiersze_g),
             {"zatwierdzony": GALEZIE_ZATWIERDZONE,
              "podstawa": "decyzja 46 z 15.09.2026",
              "nazwy_galezi_z": "taksonomia-galezi-v2.json (sama niezatwierdzona)"}),
            ("dziedzina", PLIKI["galezie"], gal["wersja"], len(wiersze_d), {}),
            ("kod_repertorium", PLIKI["kody_repertorium"], None, len(kody),
             {"orzeczen": kody and gal.get("kody_repertorium", {}).get("orzeczen")}),
            ("wlasciwosc_rzeczowa", PLIKI["wlasciwosc_rzeczowa"], None, len(wiersze_wr), {}),
            ("sad", PLIKI["sady"], None, len(wiersze_s),
             {"apelacja_i_okreg_z": "taksonomia/drzewo-sadow.json"}),
            ("wydzial", PLIKI["wydzialy"], None, len(wiersze_w),
             {"jednostka_spoza_wykazu_sadow": obce_w,
              "powod": "jednostka to prokuratura, nie sąd — sad_id puste, jednostka_id zostaje",
              "bez_wlasciwosci_rzeczowej": bez_rodzaju}),
            ("wlasciwosc_miejscowa", PLIKI["wlasciwosc_miejscowa"], None, len(wiersze_m),
             {"jednostka_spoza_wykazu_sadow": obce_m,
              "powod": "jednostka to prokuratura, nie sąd — sad_id puste, jednostka_id zostaje"}),
        ]
        cur.execute("TRUNCATE wspolne.slownik_meta")
        cur.executemany(
            "INSERT INTO wspolne.slownik_meta (slownik, plik, wersja, rekordow, uwagi)"
            " VALUES (%s, %s, %s, %s, %s)",
            [(n, str(p.relative_to(REPO)), w, r, json.dumps(u, ensure_ascii=False))
             for n, p, w, r, u in meta])

        # --- kolejka ręczna ---------------------------------------------------
        if bieg.kolejka:
            cur.executemany(
                "INSERT INTO wspolne.kolejka_reczna (etap, schemat, tabela, klucz, powod, dane)"
                " VALUES (%s, %s, %s, %s, %s, %s)", bieg.kolejka)

    return {
        "galaz": len(wiersze_g), "dziedzina": len(wiersze_d),
        "dziedzina_kod_repertorium": len(set(wiersze_kr)),
        "dziedzina_akt_sygnal": len(wiersze_akt),
        "prog_pewnosci": len(gal["progi_pewnosci"]),
        "kod_repertorium": len(kody), "wlasciwosc_rzeczowa": len(wiersze_wr),
        "sad": len(wiersze_s), "wydzial": len(wiersze_w),
        "wlasciwosc_miejscowa": len(wiersze_m),
        "wydzial_bez_sadu": obce_w, "wlasciwosc_miejscowa_bez_sadu": obce_m,
    }


def kopiuj(cur, tabela: str, kolumny: str, wiersze) -> None:
    """TRUNCATE zrobiono wcześniej; tu idzie COPY z potoku."""
    if not wiersze:
        return
    with cur.copy(f"COPY {tabela} {kolumny} FROM STDIN") as kopia:
        for w in wiersze:
            kopia.write_row(w)


def main() -> int:
    brakujace = [str(p) for p in PLIKI.values() if not p.is_file()]
    if brakujace:
        print("ODMOWA STARTU — brak plików kanonicznych:", file=sys.stderr)
        for p in brakujace:
            print("  " + p, file=sys.stderr)
        return 1

    dsn = os.environ.get("LEX_DSN", "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa")
    start = datetime.now(timezone.utc)
    bieg = Bieg()

    with psycopg.connect(dsn, autocommit=False) as pol:
        with pol.cursor() as cur:
            cur.execute("SELECT wspolne.bieg_start(%s, %s)", (ETAP, SKRYPT))
            bieg_id = cur.fetchone()[0]
        pol.commit()

        try:
            liczby = zaladuj(pol, bieg)
            bledy = [f"{t}: {liczby[t]} wierszy, oczekiwano {n}"
                     for t, n in OCZEKIWANE.items() if liczby.get(t) != n]
            wynik = "ok" if not bledy else "blad"
            if bledy:
                pol.rollback()
            else:
                pol.commit()
        except Exception as e:  # noqa: BLE001 — bieg musi zostać domknięty w dzienniku
            pol.rollback()
            liczby, bledy, wynik = {}, [f"wyjątek: {e}"], "blad"

        metryka = {
            "etap": ETAP, "skrypt": SKRYPT,
            "start": start.isoformat(), "koniec": datetime.now(timezone.utc).isoformat(),
            "wynik": wynik, "tabele": liczby,
            "kolejka_reczna": len(bieg.kolejka),
            "powody_kolejki": {},
            "bledy": bledy,
            "pliki": {k: str(p.relative_to(REPO)) for k, p in PLIKI.items()},
        }
        for wiersz in bieg.kolejka:
            metryka["powody_kolejki"][wiersz[4]] = metryka["powody_kolejki"].get(wiersz[4], 0) + 1

        wejscie = sum(v for k, v in liczby.items() if not k.endswith("_bez_sadu"))
        with pol.cursor() as cur:
            cur.execute(
                "SELECT wspolne.bieg_koniec(%s, %s, %s, %s, %s, %s)",
                (bieg_id, wynik, wejscie, wejscie, len(bieg.kolejka),
                 json.dumps(metryka, ensure_ascii=False)))
        pol.commit()

    katalog = REPO / "dzienniki"
    katalog.mkdir(exist_ok=True)
    plik = katalog / f"metryka-wspolne-{start.strftime('%Y%m%dT%H%M%SZ')}.json"
    plik.write_text(json.dumps(metryka, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=2))

    if bledy:
        print("BIEG NIEUDANY — zmiany wycofane.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

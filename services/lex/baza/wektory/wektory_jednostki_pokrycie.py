#!/usr/bin/env python3
"""Pokrycie wektorów jednostek art/par: tytuł z frazy zasadniczej + wektory BGE-M3.

Źródłem etykiety jest baza (akty.brzmienie bieżącego brzmienia), nie pliki wyciągu —
etykieta zgadza się ze stanem jednostki i daje się zjoinować po (eli, poziom, numer).

Tryby (bez --zatwierdz nic nie idzie do produkcyjnych kolekcji ani do bazy):
  --na-sucho / --probka N   próba: frazy, etykiety, N wektorów do scratchpada, metryki
  --pokrycie                pomiar pokrycia „przed" (scroll lex_przepisy ⋈ baza), tylko odczyt
  --precyzja                zgodność frazy z tytułem redakcyjnym (złoty standard), tylko odczyt
  --wczytaj                 zasilenie 3 kolekcji Qdrant partiami; wymaga --klucz i --zatwierdz

Interpreter: /danaco-server/danaco-projects/danaco-lex/lex-zapytania/srodowisko/bin/python3 (psycopg + onnxruntime + numpy).
Wektory: BGE-M3 ONNX, CPU, wymiar 1024, OKNO 128, normalizacja L2 (wzór licz_wektory_onnx.py).

Mapa kolekcji (potwierdzona odtworzeniem wektora produkcyjnego, cos=1.0000):
  lex_przepisy         wektor bez nazwy = „numer · nazwa · fraza"
  lex_przepisy_rozczl  wektory nazwane {numer, tresc110, tresc150}  (tresc = „nazwa · fraza")
  lex_przepisy_trzy    wektory nazwane {numer, akt, tytul}          (akt = nazwa, tytul = fraza)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
import unicodedata
from pathlib import Path

DSN = os.environ.get("LEX_DSN", "host=127.0.0.1 dbname=lex user=lex_budowa")
MODEL = "/danaco-server/danaco-projects/danaco-lex/lex-zapytania/modele/embedder"
QDRANT = os.environ.get("QDRANT_URL", "http://127.0.0.1:6333")
def _naglowki_qdrant() -> dict:
    """Nagłówek api-key Qdranta: LEX_QDRANT_KLUCZ albo wiersz QDRANT__SERVICE__API_KEY= z /etc/danaco/secrets/danaco-lex/qdrant.env."""
    klucz = os.environ.get("LEX_QDRANT_KLUCZ", "")
    if not klucz:
        try:
            with open(os.environ.get("LEX_QDRANT_KLUCZ_PLIK", "/etc/danaco/secrets/danaco-lex/qdrant.env"), encoding="utf-8") as plik:
                for wiersz in plik:
                    if wiersz.startswith("QDRANT__SERVICE__API_KEY="):
                        klucz = wiersz.split("=", 1)[1].strip()
        except OSError:
            pass
    return {"api-key": klucz} if klucz else {}

WYMIAR = 1024
OKNO = 128
WSAD = 32
KOLEKCJE = ("lex_przepisy", "lex_przepisy_rozczl", "lex_przepisy_trzy")
# Dawniej katalog roboczy sesji Claude konta danaco-root — zniknął przy przeprowadzce
# katalogów (05.10.2026); wynik próby idzie do katalogu biegów projektu.
SCRATCH_DOMYSLNY = "/danaco-server/danaco-projects/danaco-lex/biegi/wektory-jednostki-proba"

# ─────────────────────────────── wyrażenia ──────────────────────────────────
RX_WS = re.compile(r"\s+")
# desygnator: „Art. 42a." / „§ 1." / rzymskie „Art. XXI." / indeks „Art. 505[34]."
RX_DESYGN = re.compile(r"^\s*(?:Art\.|§)\s*[0-9IVXLC]+[a-zA-Z]*(?:\[[0-9]+\])?\.?\s*")
RX_NAGL = re.compile(r"^\s*\[([^\]]{2,})\]")                      # nagłówek Operatora → grupa 1
RX_SUB = re.compile(r"^\s*(?:§\s*\d+[a-z]?\.|\d+[a-z]?\.|\d+\))\s*")  # pod-§ / ustęp / odsyłacz
RX_KONIEC = re.compile(r"(?<![A-ZŁ])\.\s+(?=[A-ZĄĆĘŁŃÓŚŻŹ])")     # koniec pierwszego zdania
SKROTY = frozenset(("art", "ust", "pkt", "lit", "nr", "r", "tj", "np", "poz", "zm",
                    "dz", "u", "m", "p", "ss", "in"))
RXFORMULA = re.compile(
    r"^(?:Ustawa|Rozporządzenie|Dekret|Obwieszczenie|Uchwała|Zarządzenie|Postanowienie|"
    r"Komunikat|Orzeczenie|Umowa|Konwencja|Protokół)"
    # organ wystawiający bywa z przecinkami („Ministra Rozwoju, Pracy i Technologii") —
    # kotwicą jest „z dnia <d> <miesiąc> <rok> r.", więc dopuszczamy dowolne znaki niełapczywie
    r"(?:\s+.{0,120}?)?\s+z\s+dnia\s+\d{1,2}\s+\w+\s+\d{4}\s*r\.\s*[-–—]?\s*", re.IGNORECASE)
RXZM = re.compile(r"\bo\s+zmianie\b|zmieniaj[ąa]c", re.IGNORECASE)
RXTRESC_ZM = re.compile(r"^\s*(?:art\.|§)\s*\S+\.?\s+W\s+(?:ustawie|rozporz[ąa]dzeniu)\b",
                        re.IGNORECASE)
RXWEJSCIE = re.compile(r"wchodzi\s+w\s+życie", re.IGNORECASE)
RXTRACIMOC = re.compile(r"trac[ią]\s+moc", re.IGNORECASE)
RXUCHYL = re.compile(r"\(uchylony\)", re.IGNORECASE)
# przypis redakcyjny sklejony z desygnatorem („§ 24)W brzmieniu ustalonym przez…") —
# treść to adnotacja o nowelizacji, nie norma; kierujemy do kolejki
RX_ADNOTACJA = re.compile(
    r"^\)?\s*(?:W brzmieniu ustalonym|W tym brzmieniu|Dodan[ey]{1,2} przez|"
    r"Zmienion[ey]{1,2} przez|Oznaczenie zmienione|Ze zmianą wprowadzoną)", re.IGNORECASE)
RX_ALFANUM = re.compile(r"[0-9A-Za-zĄĆĘŁŃÓŚŻŹąćęłńóśżź]")


# ─────────────────────────────── tekst → fraza ──────────────────────────────

def norm(s: str) -> str:
    return RX_WS.sub(" ", (s or "").replace("\xad", "")).strip()


def skroc(s: str, n: int = 150) -> str:
    s = norm(s)
    if len(s) <= n:
        return s
    ciete = s[:n]
    spacja = ciete.rfind(" ")
    return (ciete[:spacja] if spacja > 40 else ciete).rstrip(" ,;·–-")


def utnij(tekst: str, limit: int) -> str:
    tekst = norm(tekst)
    if len(tekst) <= limit:
        return tekst
    ciete = tekst[:limit + 1]
    spacja = ciete.rfind(" ")
    ciete = ciete[:spacja] if spacja > limit // 2 else tekst[:limit]
    return ciete.rstrip(" ·,;:–-")


def nazwa_aktu(tytul: str, typ: str = "") -> str:
    """Zdejmuje formułę identyfikacyjną, zostawia to, czym akt się nazywa (wzór v2)."""
    bez = RXFORMULA.sub("", tytul or "").strip().rstrip(".").strip()
    if bez.lower().startswith("w sprawie"):
        bez = bez[len("w sprawie"):].strip()
    if bez.lower().startswith("o ") and typ:
        bez = f"{typ.lower()} {bez}"
    return bez or (tytul or "").rstrip(".")


def granica_zdania(t: str) -> int | None:
    """Koniec pierwszego zdania z pominięciem skrótów i numerów (kropka + wielka litera)."""
    for m in RX_KONIEC.finditer(t):
        przed = t[:m.start()].rstrip().split(" ")[-1].rstrip(".")
        if przed.lower() not in SKROTY and not przed[-1:].isdigit():
            return m.start() + 1
    return None


def fraza_zasadnicza(tekst: str, limit: int = 140) -> tuple[str, str]:
    """Zwraca (fraza, gałąź). Gałąź: 'naglowek' | 'fraza' | 'pusta'."""
    t = RX_DESYGN.sub("", norm(tekst))
    naglowek = RX_NAGL.match(t)
    if naglowek:
        tresc = utnij(naglowek.group(1), limit)
        if tresc:
            return tresc, "naglowek"
    t = RX_SUB.sub("", t)
    granice = []
    dwukropek = t.find(":")
    if dwukropek != -1:
        granice.append(dwukropek + 1)          # zostaw dwukropek — wprowadza wyliczenie
    koniec = granica_zdania(t)
    if koniec is not None:
        granice.append(koniec)
    ciecie = min(granice) if granice else len(t)
    fraza = t[:ciecie].strip()
    if len(fraza) > limit:
        ciete = fraza[:limit + 1]
        spacja = ciete.rfind(" ")
        fraza = (ciete[:spacja] if spacja > limit // 2 else fraza[:limit]).rstrip(" ,;·–-")
    return (fraza, "fraza") if fraza else ("", "pusta")


def powod_wykluczenia(tekst: str, nazwa: str, typ: str) -> str | None:
    """Przepisy o zerowej wartości wyszukiwawczej → do kolejki, nie do wektorów."""
    if RXZM.search(nazwa) or (typ and RXZM.search(typ)):
        return "nowelizacyjny-akt"
    if RXTRESC_ZM.search(tekst):
        return "tresc-zmieniajaca"
    czolo = tekst[:400]
    if RXWEJSCIE.search(czolo):
        return "wejscie-w-zycie"
    if RXTRACIMOC.search(czolo):
        return "traci-moc"
    if RXUCHYL.search(tekst):
        return "uchylony-w-tekscie"
    return None


def jakosc_tekstu(tekst: str) -> float:
    """1.0 = czysty; niżej = rozspacjowany OCR. Miara po udziale jednoliterowych tokenów."""
    t = norm(tekst)
    slowa = [w for w in t.split(" ") if RX_ALFANUM.search(w)]
    if not slowa:
        return 0.0
    jednoliterowe = sum(1 for w in slowa if len(RX_ALFANUM.findall(w)) == 1)
    return round(1.0 - min(1.0, 2.0 * jednoliterowe / len(slowa)), 3)


# ─────────────────────────────── etykiety ───────────────────────────────────

def numer_label(poziom: str, numer_kanon: str) -> str:
    return ("§ " if poziom == "par" else "art. ") + (numer_kanon or "").strip()


def zbuduj_etykiety(rekord: dict) -> dict:
    """Z wiersza bazy buduje frazę, nazwę aktu i teksty wektorów wszystkich kolekcji."""
    tytul = norm(rekord.get("tytul") or "")
    nazwa = nazwa_aktu(rekord["nazwa_src"] or "", rekord.get("typ") or "")
    fraza, galaz = fraza_zasadnicza(rekord["tekst"])
    if tytul:                                    # Człon B: gdy tytuł redakcyjny istnieje, ma pierwszeństwo
        fraza, galaz = tytul, "tytul-redakcyjny"
    numer = numer_label(rekord["poziom"], rekord["numer_kanon"])
    tresc = f"{nazwa} · {fraza}" if fraza else nazwa
    etyk_full = f"{numer} · {nazwa} · {skroc(fraza, 150)}" if fraza else f"{numer} · {nazwa}"
    return {
        "jednostka_id": rekord["id"], "eli": rekord["eli"], "poziom": rekord["poziom"],
        "oznaczenie": rekord["oznaczenie"], "numer_kanon": rekord["numer_kanon"],
        "numer": numer, "nazwa": nazwa, "fraza": fraza, "galaz": galaz,
        "jakosc": jakosc_tekstu(rekord["tekst"]),
        "etykieta": etyk_full,
        "tresc150": utnij(tresc, 150), "tresc110": utnij(tresc, 110),
        "znakow": len(etyk_full),
    }


def teksty_wektorow(e: dict) -> dict:
    """Tekst do zanurzenia dla każdego toru wektora (klucz = nazwa toru w Qdrant)."""
    return {
        "pelny": e["etykieta"],          # lex_przepisy (bez nazwy)
        "numer": e["numer"],             # rozczl.numer, trzy.numer
        "tresc150": e["tresc150"],       # rozczl.tresc150
        "tresc110": e["tresc110"],       # rozczl.tresc110
        "akt": e["nazwa"],               # trzy.akt
        "tytul": e["fraza"] or e["nazwa"],  # trzy.tytul
    }


# ─────────────────────────────── baza ───────────────────────────────────────

SQL_CEL = """
SELECT j.id, j.poziom, j.oznaczenie, j.numer_kanon, j.tytul,
       a.eli, a.rok, a.typ, coalesce(a.nazwa_potoczna, a.tytul) AS nazwa_src, b.tekst
  FROM akty.jednostka j
  JOIN akty.akt a ON a.id = j.akt_id
  JOIN akty.brzmienie b ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
 WHERE a.w_mocy AND NOT j.uchylony AND j.poziom IN ('art', 'par')
   AND (j.tytul IS NULL OR btrim(j.tytul) = '')
   AND a.rok >= %(rok)s
 ORDER BY md5(j.id::text || 'sól')
 LIMIT %(limit)s
"""


def pobierz_cel(rok: int, limit: int) -> list[dict]:
    import psycopg
    from psycopg.rows import dict_row
    with psycopg.connect(DSN) as con, con.cursor(row_factory=dict_row) as cur:
        cur.execute(SQL_CEL, {"rok": rok, "limit": limit})
        return cur.fetchall()


# ─────────────────────────────── wektory (ONNX) ─────────────────────────────

class Zanurzacz:
    """BGE-M3 ONNX, CPU, okno 128, L2. Cache po tekście — numer/nazwa powtarzają się masowo."""

    def __init__(self, watki: int = 12) -> None:
        import numpy as np
        import onnxruntime as ort
        from transformers import AutoTokenizer
        self.np = np
        self.tok = AutoTokenizer.from_pretrained(MODEL)
        opcje = ort.SessionOptions()
        opcje.intra_op_num_threads = watki
        opcje.inter_op_num_threads = 1
        self.sesja = ort.InferenceSession(f"{MODEL}/onnx/model.onnx", opcje,
                                          providers=["CPUExecutionProvider"])
        self.cache: dict[str, np.ndarray] = {}

    def licz(self, teksty: list[str]) -> np.ndarray:
        np = self.np
        brakujace = [t for t in dict.fromkeys(teksty) if t not in self.cache]
        for poczatek in range(0, len(brakujace), WSAD):
            paczka = brakujace[poczatek:poczatek + WSAD]
            kolejnosc = sorted(range(len(paczka)), key=lambda i: len(paczka[i]))
            wejscie = self.tok([paczka[i] for i in kolejnosc], padding=True, truncation=True,
                               max_length=OKNO, return_tensors="np")
            wynik = self.sesja.run(["sentence_embedding"],
                                   {"input_ids": wejscie["input_ids"],
                                    "attention_mask": wejscie["attention_mask"]})[0]
            wynik = wynik / np.linalg.norm(wynik, axis=1, keepdims=True)
            for miejsce, i in enumerate(kolejnosc):
                self.cache[paczka[i]] = wynik[miejsce].astype(np.float32)
        return np.stack([self.cache[t] for t in teksty])


# ─────────────────────────────── pokrycie „przed" ──────────────────────────

def _numer_z_oznaczenia(oznaczenie: str) -> tuple[str, str] | None:
    """'§ 1 RPSW' → ('par','1'); 'art. 30 DU/..' → ('art','30'). Zdejmuje skrót/adres z ogona."""
    o = norm(oznaczenie)
    if o.startswith("§"):
        poziom, reszta = "par", o[1:].strip()
    elif o.lower().startswith("art."):
        poziom, reszta = "art", o[4:].strip()
    else:
        return None
    numer = reszta.split(" ")[0] if reszta else ""
    return (poziom, numer) if numer else None


def klucze_qdrant(kolekcja: str = "lex_przepisy") -> set[tuple[str, str, str]]:
    """Zbiór (eli, poziom, numer) z ładunków — do joinu pokrycia z bazą."""
    import requests
    klucze: set[tuple[str, str, str]] = set()
    offset = None
    while True:
        ciało = {"limit": 4096, "with_payload": ["eli", "oznaczenie"], "with_vector": False}
        if offset is not None:
            ciało["offset"] = offset
        r = requests.post(f"{QDRANT}/collections/{kolekcja}/points/scroll", headers=_naglowki_qdrant(), json=ciało, timeout=120)
        r.raise_for_status()
        wynik = r.json()["result"]
        for p in wynik["points"]:
            eli = p["payload"].get("eli")
            rozbior = _numer_z_oznaczenia(p["payload"].get("oznaczenie") or "")
            if eli and rozbior:
                klucze.add((eli, rozbior[0], rozbior[1]))
        offset = wynik.get("next_page_offset")
        if offset is None:
            break
    return klucze


def pomiar_pokrycia() -> dict:
    """DISTINCT jednostek art+par w mocy nieuchylonych trafionych ładunkiem Qdrant."""
    import psycopg
    klucze = klucze_qdrant()
    with psycopg.connect(DSN) as con, con.cursor() as cur:
        cur.execute("""SELECT a.eli, j.poziom, j.numer_kanon
                         FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
                        WHERE a.w_mocy AND NOT j.uchylony AND j.poziom IN ('art','par')""")
        baza = cur.fetchall()
    baza_set = {(e, p, n) for e, p, n in baza}
    trafione = len(baza_set & klucze)
    return {
        "kluczy_w_qdrant": len(klucze),
        "art_par_w_mocy_nieuchyl": len(baza_set),
        "pokrytych_jednostek": trafione,
        "pokrycie_proc": round(100 * trafione / max(len(baza_set), 1), 1),
        "mianownik": "art+par w mocy nieuchylone (256 866), NIE 450 289",
    }


# ─────────────────────────────── tryb suchy ─────────────────────────────────

def rozklad(wartosci: list[int]) -> dict:
    if not wartosci:
        return {"n": 0}
    w = sorted(wartosci)
    return {"min": w[0], "mediana": w[len(w) // 2], "srednia": round(sum(w) / len(w), 1),
            "p90": w[int(len(w) * 0.9)], "max": w[-1]}


def tryb_suchy(args) -> dict:
    from collections import Counter
    wyjscie = Path(args.wyjscie)
    wyjscie.mkdir(parents=True, exist_ok=True)
    prog = args.prog_jakosci

    pokryte: set[tuple[str, str, str]] = set()
    pokrycie = None
    if not args.bez_pokrycia:
        try:
            pokryte = klucze_qdrant()
            pokrycie = pomiar_pokrycia()
        except Exception as e:                   # pokrycie jest dodatkiem — brak Qdrant nie blokuje próby
            pokrycie = {"blad": f"{type(e).__name__}: {e}"}

    wiersze = pobierz_cel(args.rok, args.probka * 8)
    przyjete: list[dict] = []
    kolejka: list[dict] = []
    powody = Counter()
    for r in wiersze:
        if len(przyjete) >= args.probka:
            break
        klucz = (r["eli"], r["poziom"], (r["numer_kanon"] or "").strip())
        if klucz in pokryte:                     # Człon B: tylko jednostki bez wektora
            powody["ma-wektor"] += 1
            continue
        e = zbuduj_etykiety(r)
        powod = powod_wykluczenia(r["tekst"], e["nazwa"], r["typ"])
        if not e["fraza"]:
            powod = powod or "pusta-fraza"
        elif RX_ADNOTACJA.match(e["fraza"]):
            powod = powod or "adnotacja-redakcyjna"
        if e["jakosc"] < prog:
            powod = powod or "niska-jakosc-ocr"
        if powod:
            powody[powod] += 1
            kolejka.append({**e, "powod": powod})
            continue
        przyjete.append(e)

    with (wyjscie / "etykiety-proba.jsonl").open("w", encoding="utf-8") as f:
        for e in przyjete:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    with (wyjscie / "kolejka-proba.jsonl").open("w", encoding="utf-8") as f:
        for e in kolejka:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    zanurzacz = Zanurzacz(args.watki)
    start = time.time()
    wektory = zanurzacz.licz([e["etykieta"] for e in przyjete])   # tor główny lex_przepisy
    czas = time.time() - start
    wektory.astype("float32").tofile(str(wyjscie / "wektory-proba.f32"))

    # self-cosinus spójności: powtórne zanurzenie tych samych etykiet ma dać 1.0000
    kontrola = zanurzacz.np.stack([zanurzacz.cache[e["etykieta"]] for e in przyjete[:50]])
    self_cos = float((kontrola * wektory[:50]).sum(axis=1).mean()) if przyjete else 0.0
    normy = zanurzacz.np.linalg.norm(wektory, axis=1) if len(przyjete) else zanurzacz.np.array([1.0])
    # spójność semantyczna: ile wnosi numer+nazwa nad samą frazę (trzy.tytul)
    fraz_vec = zanurzacz.licz([e["fraza"] or e["nazwa"] for e in przyjete])
    cos_full_fraza = float((wektory * fraz_vec).sum(axis=1).mean()) if przyjete else 0.0

    galezie = Counter(e["galaz"] for e in przyjete)
    dl_fraz = [len(e["fraza"]) for e in przyjete]
    tok_dl = [len(zanurzacz.tok(e["etykieta"], truncation=False)["input_ids"]) for e in przyjete]
    probka30 = [{"jednostka_id": e["jednostka_id"], "eli": e["eli"], "galaz": e["galaz"],
                 "etykieta": e["etykieta"], "jakosc": e["jakosc"]} for e in przyjete[:30]]

    metryka = {
        "tryb": "na-sucho", "probka_zadana": args.probka, "przyjetych": len(przyjete),
        "przeskanowanych": len(wiersze), "rok_od": args.rok, "prog_jakosci": prog,
        "wyjscie": str(wyjscie),
        "pliki": {"etykiety": "etykiety-proba.jsonl", "wektory": "wektory-proba.f32",
                  "kolejka": "kolejka-proba.jsonl"},
        "kolejka_powody": dict(powody.most_common()),
        "galezie": dict(galezie),
        "galaz_naglowka_proc": round(100 * galezie.get("naglowek", 0) / max(len(przyjete), 1), 1),
        "dlugosc_frazy_znaki": rozklad(dl_fraz),
        "dlugosc_etykiety_tokeny": rozklad(tok_dl),
        "etykiet_ponad_okno_128": sum(1 for d in tok_dl if d > OKNO),
        "wektory": {
            "policzonych": len(przyjete), "wymiar": WYMIAR, "okno": OKNO,
            "czas_s": round(czas, 2),
            "etykiet_na_sekunde": round(len(przyjete) / max(czas, 1e-9), 1),
            "norma_l2_min": round(float(normy.min()), 4),
            "norma_l2_max": round(float(normy.max()), 4),
            "self_cosinus_powtorzenia": round(self_cos, 4),
            "cos_pelny_vs_fraza": round(cos_full_fraza, 4),
            "szac_min_dla_166823_pkt": round(166823 / max(len(przyjete) / max(czas, 1e-9), 1e-9) / 60, 1),
        },
        "probka_30_etykiet": probka30,
        "pokrycie_przed": pokrycie,
    }
    (wyjscie / "METRYKA-proba.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
    return metryka


# ─────────────────────────────── tryb precyzji ─────────────────────────────

def _klucz_porownania(s: str, n: int = 60) -> str:
    s = unicodedata.normalize("NFKD", norm(s).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    return RX_WS.sub(" ", re.sub(r"[^a-z0-9 ]", "", s)).strip()[:n]


def tryb_precyzji(args) -> dict:
    import psycopg
    sql = """
      SELECT j.tytul, b.tekst FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
       JOIN akty.brzmienie b ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
      WHERE a.w_mocy AND NOT j.uchylony AND j.poziom IN ('art','par')
        AND j.tytul IS NOT NULL AND btrim(j.tytul) <> '' AND a.rok >= %s
      ORDER BY md5(j.id::text || 'sól') LIMIT %s
    """
    with psycopg.connect(DSN) as con, con.cursor() as cur:
        cur.execute(sql, (args.rok, args.probka))
        wiersze = cur.fetchall()
    pelne = prefiks = puste = 0
    for tytul, tekst in wiersze:
        fraza, _ = fraza_zasadnicza(tekst)
        if not fraza:
            puste += 1
            continue
        kt, kf = _klucz_porownania(tytul), _klucz_porownania(fraza)
        if kt == kf:
            pelne += 1
        krotszy, dluzszy = sorted((kt, kf), key=len)
        if krotszy and dluzszy.startswith(krotszy[:min(len(krotszy), 40)]):
            prefiks += 1
    n = max(len(wiersze), 1)
    return {"tryb": "precyzja", "rok_od": args.rok, "probka": len(wiersze), "pusta_fraza": puste,
            "klucz_60_identyczny_proc": round(100 * pelne / n, 1),
            "prefiks_40_zgodny_proc": round(100 * prefiks / n, 1)}


# ─────────────────────────────── tryb wczytania ────────────────────────────

def punkt_id(jednostka_id: int, klucz: str, offset: int) -> int:
    if klucz == "jednostka":
        return offset + jednostka_id
    if klucz == "nr":
        return offset + jednostka_id       # nr dołoży koordynator, jeśli wybierze ten klucz
    raise SystemExit("nieznany --klucz")


def zbuduj_punkty(e: dict, wek: dict, klucz: str, offset: int) -> dict:
    """Ładunki i wektory nazwane dla wszystkich trzech kolekcji (spójny punkt naraz)."""
    pid = punkt_id(e["jednostka_id"], klucz, offset)
    baza_pl = {"akt": None, "eli": e["eli"], "oznaczenie": e["oznaczenie"],
               "numer": e["numer"], "jednostka_id": e["jednostka_id"]}
    return {
        "lex_przepisy": {"id": pid, "vector": wek["pelny"],
                         "payload": {"etykieta": e["etykieta"], "eli": e["eli"],
                                     "oznaczenie": e["oznaczenie"], "jednostka_id": e["jednostka_id"],
                                     "uchylony": 0}},
        "lex_przepisy_rozczl": {"id": pid,
                                "vector": {"numer": wek["numer"], "tresc110": wek["tresc110"],
                                           "tresc150": wek["tresc150"]},
                                "payload": {**baza_pl, "etykieta150": e["tresc150"],
                                            "etykieta110": e["tresc110"]}},
        "lex_przepisy_trzy": {"id": pid,
                              "vector": {"numer": wek["numer"], "akt": wek["akt"], "tytul": wek["tytul"]},
                              "payload": {**baza_pl, "nazwa": e["nazwa"], "tytul": e["fraza"]}},
    }


def tryb_wczytania(args) -> dict:
    import requests
    if not args.zatwierdz:
        raise SystemExit("ODMOWA: --wczytaj wymaga --zatwierdz. Bez niej nic nie zapisuję.")
    if not args.klucz:
        raise SystemExit("ODMOWA: podaj --klucz {jednostka|nr}. Klucz punktu uzgadnia koordynator.")
    if args.klucz == "jednostka" and args.offset == 0 and not args.nadpisz_istniejace:
        raise SystemExit(
            "ODMOWA: klucz=jednostka z offset=0 nadpisze istniejące punkty (id z wyciągu ≠ "
            "jednostka.id). Podaj --offset albo świadomie --nadpisz-istniejace.")
    dziennik = Path(args.wyjscie) / "wczytanie-postep.json"
    zrobione = json.loads(dziennik.read_text()) if dziennik.exists() else {"ostatni_md5": ""}

    zanurzacz = Zanurzacz(args.watki)
    bufory: dict[str, list] = {k: [] for k in KOLEKCJE}
    wyslane = 0

    def wyslij(wsad: int = 256, wymus: bool = False) -> None:
        nonlocal wyslane
        for kol, punkty in bufory.items():
            if punkty and (wymus or len(punkty) >= wsad):
                r = requests.put(f"{QDRANT}/collections/{kol}/points?wait=false", headers=_naglowki_qdrant(),
                                 json={"points": punkty}, timeout=180)
                if r.status_code != 200:
                    raise SystemExit(f"Qdrant odmówił zapisu do {kol}: {r.status_code} {r.text[:200]}")
                if kol == KOLEKCJE[0]:
                    wyslane += len(punkty)
                bufory[kol] = []

    wiersze = pobierz_cel(args.rok, args.limit or 10_000_000)
    for r in wiersze:
        e = zbuduj_etykiety(r)
        if powod_wykluczenia(r["tekst"], e["nazwa"], r["typ"]) or not e["fraza"] \
                or RX_ADNOTACJA.match(e["fraza"]) or e["jakosc"] < args.prog_jakosci:
            continue
        wek = {n: v.tolist() for n, v in zip(teksty_wektorow(e), zanurzacz.licz(list(teksty_wektorow(e).values())))}
        punkty = zbuduj_punkty(e, wek, args.klucz, args.offset)
        for kol in KOLEKCJE:
            bufory[kol].append(punkty[kol])
        wyslij()
    wyslij(wymus=True)
    dziennik.write_text(json.dumps({"wyslane": wyslane}, ensure_ascii=False), encoding="utf-8")
    return {"tryb": "wczytaj", "wyslanych_punktow": wyslane, "kolekcje": list(KOLEKCJE)}


# ─────────────────────────────── wejście ────────────────────────────────────

def main() -> int:
    p = argparse.ArgumentParser(description="Pokrycie wektorów jednostek art/par z frazy zasadniczej.")
    p.add_argument("--na-sucho", action="store_true", help="tryb próby (domyślny)")
    p.add_argument("--pokrycie", action="store_true", help="pomiar pokrycia przed (tylko odczyt)")
    p.add_argument("--precyzja", action="store_true", help="zgodność frazy z tytułem redakcyjnym")
    p.add_argument("--wczytaj", action="store_true", help="zasilenie Qdrant (wymaga --zatwierdz)")
    p.add_argument("--probka", type=int, default=500, help="liczność próby / precyzji")
    p.add_argument("--rok", type=int, default=0, help="filtr a.rok >= (0 = cały korpus)")
    p.add_argument("--watki", type=int, default=12)
    p.add_argument("--prog-jakosci", type=float, default=0.6, help="niżej → do kolejki ręcznej")
    p.add_argument("--wyjscie", default=SCRATCH_DOMYSLNY)
    p.add_argument("--bez-pokrycia", action="store_true", help="próba bez czytania Qdrant")
    p.add_argument("--klucz", choices=["jednostka", "nr"], help="klucz punktu (uzgodnić z koordynatorem)")
    p.add_argument("--offset", type=int, default=0, help="przesunięcie id punktu (unik kolizji)")
    p.add_argument("--limit", type=int, default=0, help="limit wczytania (0 = wszystko)")
    p.add_argument("--nadpisz-istniejace", action="store_true")
    p.add_argument("--zatwierdz", action="store_true", help="dopuszcza zapis do produkcji")
    args = p.parse_args()

    if args.pokrycie:
        wynik = pomiar_pokrycia()
    elif args.precyzja:
        wynik = tryb_precyzji(args)
    elif args.wczytaj:
        wynik = tryb_wczytania(args)
    else:
        wynik = tryb_suchy(args)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

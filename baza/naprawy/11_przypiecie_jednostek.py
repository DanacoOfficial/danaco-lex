#!/usr/bin/env python3
"""Przypięcie jednostek cudzego aktu do aktu właściwego (wada z 15.09, WSKAZNIK-TRAFIEN).

SKĄD WADA
---------
Ładowacz rozdz. 5 (`baza/ladowanie/akty_jednostki.py::zbierz`) wyznacza akt jednostki
wyłącznie ze skrótu zbioru (`akt_skrot`) i nie patrzy na przyrostek oznaczenia ani na
numer. Rozpoznanie z 15.09 znalazło pięć mechanizmów, którymi jednostka trafia pod
cudzy akt:

1. kolizja skrótu — `UPOL` oznacza w źródle dwa zbiory: ustawę o podatkach i opłatach
   lokalnych (`art. N UPOL`) i ustawę o Policji (`art. N UPol`); obie serie trafiły do
   `DU/1991/31`;
2. imiennik — skrót zbioru rozwiązany na akt o tym samym tytule z innego rocznika
   (52 skróty z warstwy `baza/segmentacja/skroty/poprawka-skrotow.jsonl` i trzy nowe);
3. ogon innego aktu w zbiorze (`UPDOP` art. 41a–41e to ustawa o drogach publicznych);
4. wstęp obwieszczenia tekstu jednolitego pocięty na artykuły (`DU/2018/1914`);
5. cytaty nowelizacji w zbiorze aktu zmieniającego.

Grupy, z pewnością i doborem jednostek, leżą w `11_przypiecie_jednostek-grupy.json`.

REGUŁA
------
Pewność grupy decyduje, czy grupa w ogóle wchodzi: `niska` — nie; `średnia` — tylko
wtedy, gdy dane ją potwierdzą (co najmniej 5 kolizji numeru i co najmniej 80 % z nich
to ta sama treść); `wysoka` — tak.

O każdej jednostce rozstrzyga porównanie brzmień z jednostką aktu właściwego o tym
samym `numer_kanon`:

* brak jednostki o tym numerze → **przepięcie** (`akt_id` na akt właściwy, adres trwały
  na nowy akt, numer DanacoLex bez zmian);
* każde niepuste brzmienie ma w jednostce aktu właściwego brzmienie o tej samej treści →
  **dubel**: zależności (przepis główny orzeczeń, powołania, linie, komentarze,
  `artykul_jednostka`, `jednostka_klucz`) przechodzą na jednostkę istniejącą, dubel
  z brzmieniami i wpisem rejestru znika (zostaje w kopii, a wpis kopii rejestru niesie
  `nr_docelowy` — przekierowanie numeru);
* brzmienia obce stoją na końcu osi czasu jednostki aktu, który ma własne jednostki,
  a wcześniejsze są wyraźnie inne (art. 14 u.p.o.l.: trzy brzmienia podatkowe
  i bieżące policyjne) → **rozdzielenie**: obce brzmienia odchodzą, ostatnie własne
  wraca jako bieżące, oznaczenie traci przyrostek cudzego zbioru;
* treść różna, mieszana albo pusta bez zgodnego tytułu → **bez zmian**, opis w metryce.

„Ta sama treść”: słowa brzmienia bez nagłówka „Art. N.”, tytułu (w nawiasie albo
równego tytułowi jednostki), przypisów „W brzmieniu ustalonym…”, trailera „Rozdział …”
i cyfr; zgodne, gdy współczynnik dopasowania sekwencji słów ≥ 0,90 albo gdy jedno
brzmienie zawiera ≥ 95 % słów drugiego, a drugie ≥ 70 % pierwszego (stara baza
wstawiała w tekst tytuły paragrafów). Brzmienia krótsze niż 6 słów muszą być równe.

ZALEŻNOŚCI
----------
Zależność przechodzi na akt właściwy tylko wtedy, gdy nie przeczy jej reszta danych.
Gdy akt obecny ma własne jednostki (spoza grupy), powołanie i przepis główny są
spójne tylko wtedy, gdy to samo orzeczenie powołuje jakąkolwiek jednostkę aktu
właściwego; linia — gdy któreś z jej orzeczeń to robi; komentarz — gdy jego `kodeks`
rozwiązuje się w `akty.akt_oznaczenie` na akt właściwy. Dla UPOL rozpoznanie
wykazało, że 538 z 551 orzeczeń powołujących jednostki „UPol” to sprawy podatkowe
(powołują też jednostki u.p.o.l., Ordynację, p.p.s.a.) — jednostka z taką zależnością
zostaje bez zmian i trafia do opisu. Kolizja klucza powołania
`(orzeczenie_nr, jednostka_id, zrodlo)` też zostawia jednostkę bez zmian — scalenie
zmieniłoby liczbę `orzecznictwo.powolanie` wiązaną metryką etapu 8.

KOPIE I COFNIĘCIE
-----------------
Każda grupa to jedna transakcja. Przed zmianą każdy zmieniany wiersz trafia do
`naprawy.przypiecie_<tablica>_20260915` z kolumnami `bieg`, `grupa`, `dzialanie`.
Cofnięcie grupy jednym poleceniem:

    $P baza/naprawy/11_przypiecie_jednostek.py --cofnij 'UPOL-UPol'
    $P baza/naprawy/11_przypiecie_jednostek.py --cofnij wszystkie

(Qdrant cofa się z kopii `baza/dane-posrednie/przypiecie-jednostek/qdrant-przed.jsonl`.)
Bieg na sucho wykonuje wszystkie grupy w jednej transakcji, dla każdej sprawdza
cofnięcie (odcisk wierszy po cofnięciu = odcisk przed zmianą) i na końcu wycofuje
całość.

QDRANT
------
Punkty `lex_przepisy` jednostek przepiętych i rozstrzygniętych jako dubel (także tych,
które zostały w bazie tylko z powodu zależności — treść jest aktu właściwego) dostają
`eli`, `akt`, `oznaczenie` i etykietę „art. N · <nazwa aktu właściwego> · <tytuł>”.
Wektor liczy się tylko dla etykiety, która się zmieniła: gdy identyczna etykieta
jest już w kolekcji pod aktem właściwym, wektor jest kopiowany, inaczej liczony
BGE-M3 w ONNX (okno 128, jak `baza/wektory/licz_wektory_onnx.py`) w procesie
`srodowiska/wiedza`. Upsert z tymi samymi identyfikatorami punktów.

Uruchomienie (wznawialne — grupa zapisana w `naprawy.przypiecie_grupa_20260915`
jest pomijana, a jej ponowny bieg i tak nic by nie zmienił):

    P=/danaco/programy/srodowiska/lex/bin/python3
    $P baza/naprawy/11_przypiecie_jednostek.py --na-sucho
    $P baza/naprawy/11_przypiecie_jednostek.py                  # baza + Qdrant + sprawdzenia
    $P baza/naprawy/11_przypiecie_jednostek.py --etap qdrant
    $P baza/naprawy/11_przypiecie_jednostek.py --etap sprawdz
"""
from __future__ import annotations

import argparse
import collections
import difflib
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
ETAP = "naprawa-przypiecie-jednostek"
SKRYPT = "baza/naprawy/11_przypiecie_jednostek.py"
DATA = "20260915"
GRUPY = KORZEN / "baza/naprawy/11_przypiecie_jednostek-grupy.json"
METRYKA = KORZEN / "dzienniki/METRYKA-przypiecie-jednostek.json"
METRYKA_SUCHO = KORZEN / "dzienniki/METRYKA-przypiecie-jednostek-na-sucho.json"
ROBOCZE = KORZEN / "baza/dane-posrednie/przypiecie-jednostek"
QDRANT = "http://127.0.0.1:6333"
KOLEKCJA = "lex_przepisy"
USLUGA = "http://127.0.0.1:8713"
PY_WIEDZA = "/danaco/programy/srodowiska/wiedza/bin/python"
MODEL = "/danaco/programy/modele/embedder"
OKNO = 128

PROG_RATIO = 0.90
PROG_ZAWIERANIE = 0.95
PROG_ZAWIERANIE_DRUGIE = 0.70
MIN_SLOW = 6
PROG_POTWIERDZENIA = 0.80
MIN_KOLIZJI_POTWIERDZENIA = 5


def pisz(tekst: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {tekst}", flush=True)


def T(nazwa: str) -> str:
    return f"naprawy.przypiecie_{nazwa}_{DATA}"


# ───────────────────────────── porównanie treści ─────────────────────────────

RE_NAGLOWEK = re.compile(
    r"^\s*(?:art\.?|artykuł|§)\s*\d+[a-z]*(?:[\^⁰¹²³⁴⁵⁶⁷⁸⁹]+[0-9a-z]*)?\s*\.?", re.I)
RE_PRZYPIS = re.compile(
    r"\d{0,4}\)\s*(?:W brzmieniu|Ze zmian|Dodan|Uchylon|Zmienion|Przez art|Skreślon"
    r"|Utraci|Z dniem|Wszedł|Weszł|Stosuje się|Nie stosuje)[^\n]{0,600}?(?:\.\.|\.\s*$|$)",
    re.S)
RE_NAWIAS = re.compile(r"^\s*\[([^\]]{0,400})\]")
RE_TRAILER = re.compile(
    r"\s(?:Rozdział|ROZDZIAŁ|Dział|DZIAŁ|Oddział|ODDZIAŁ|Tytuł|TYTUŁ|Księga|KSIĘGA)"
    r"\s+[0-9IVXLC]+[a-z]*\b.{0,250}$", re.S)
RE_SLOWO = re.compile(r"[^\W\d_]+")
STATUS = {"uchylony": "uchylony", "uchylona": "uchylony", "uchylone": "uchylony",
          "skreślony": "uchylony", "skreślona": "uchylony", "pominięty": "uchylony"}


def slowa(tekst: str | None) -> list[str]:
    return RE_SLOWO.findall((tekst or "").lower())


def warianty(tekst: str, tytuly: list[str]) -> list[list[str]]:
    """Słowa treści brzmienia — bez tytułu i z nim (tytuł bywa początkiem treści)."""
    t = RE_NAGLOWEK.sub("", tekst or "", count=1)
    t = RE_PRZYPIS.sub(" ", t)
    m = RE_NAWIAS.match(t)
    if m:
        wnetrze = slowa(m.group(1))
        if wnetrze and (wnetrze[0] in STATUS or wnetrze[:2] in (["utracił", "moc"],
                                                               ["utraciła", "moc"])):
            t = m.group(1) + " " + t[m.end():]
        else:
            t = t[m.end():]
    t = RE_TRAILER.sub("", t)
    w = [STATUS.get(s, s) for s in slowa(t)]
    wynik = [w]
    for tytul in tytuly:
        tw = slowa(tytul)
        if tw and len(w) >= len(tw) and w[:len(tw)] == tw:
            wynik.append(w[len(tw):])
    return wynik


def zgodnosc(a: list[str], b: list[str]) -> float:
    """Miara zgodności w [0, 1]; ≥ 1 znaczy „ta sama treść” wg progów modułu."""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if min(len(a), len(b)) < MIN_SLOW:
        return 0.0
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if sm.real_quick_ratio() < 0.6 or sm.quick_ratio() < 0.6:
        return 0.0
    dop = sum(x.size for x in sm.get_matching_blocks())
    r = 2 * dop / (len(a) + len(b))
    ca, cb = dop / len(a), dop / len(b)
    if r >= PROG_RATIO or (max(ca, cb) >= PROG_ZAWIERANIE and min(ca, cb) >= PROG_ZAWIERANIE_DRUGIE):
        return 1.0
    return r * 0.999


def najlepsza(wu: list[list[str]], wv: list[list[str]]) -> float:
    best = 0.0
    for a in wu:
        if not a:
            continue
        for b in wv:
            s = zgodnosc(a, b)
            if s > best:
                best = s
                if best >= 1.0:
                    return best
    return best


# ────────────────────────────────── baza ─────────────────────────────────────

DDL = f"""
CREATE SCHEMA IF NOT EXISTS naprawy;
CREATE TABLE IF NOT EXISTS {T('grupa')} (
  bieg bigint NOT NULL, grupa text NOT NULL, stan text NOT NULL,
  zapisano timestamptz NOT NULL DEFAULT now(), metryka jsonb NOT NULL DEFAULT '{{}}',
  PRIMARY KEY (bieg, grupa));
CREATE TABLE IF NOT EXISTS {T('jednostka')} (
  bieg bigint NOT NULL, grupa text NOT NULL, dzialanie text NOT NULL,
  docelowa_id bigint, docelowy_nr bigint,
  id bigint NOT NULL, akt_id bigint NOT NULL, numer_kanon text NOT NULL, oznaczenie text,
  tytul text, sciezka ltree, uchylony boolean NOT NULL, zrodlowy_id bigint, nr bigint NOT NULL,
  poziom text, pozycja integer);
CREATE TABLE IF NOT EXISTS {T('brzmienie')} (
  bieg bigint NOT NULL, grupa text NOT NULL, dzialanie text NOT NULL,
  id bigint NOT NULL, jednostka_id bigint NOT NULL, obowiazuje daterange NOT NULL,
  tekst text NOT NULL, zrodlo text NOT NULL, pewnosc text, akt_zmieniajacy text[] NOT NULL);
CREATE TABLE IF NOT EXISTS {T('indeks')} (
  bieg bigint NOT NULL, grupa text NOT NULL, dzialanie text NOT NULL, nr_docelowy bigint,
  nr bigint NOT NULL, rodzaj text NOT NULL, schemat text NOT NULL, tabela text NOT NULL,
  klucz bigint NOT NULL, adres_trwaly text NOT NULL, nadano timestamptz NOT NULL);
CREATE TABLE IF NOT EXISTS {T('powolanie')} (
  bieg bigint NOT NULL, grupa text NOT NULL, jednostka_docelowa bigint NOT NULL,
  orzeczenie_nr bigint NOT NULL, jednostka_id bigint NOT NULL, zrodlo text NOT NULL,
  pewnosc numeric(3,2), powolan integer NOT NULL);
CREATE TABLE IF NOT EXISTS {T('orzeczenie')} (
  bieg bigint NOT NULL, grupa text NOT NULL, jednostka_docelowa bigint NOT NULL,
  nr bigint NOT NULL, przepis_glowny_id bigint NOT NULL);
CREATE TABLE IF NOT EXISTS {T('linia')} (
  bieg bigint NOT NULL, grupa text NOT NULL, jednostka_docelowa bigint NOT NULL,
  id bigint NOT NULL, jednostka_id bigint NOT NULL);
CREATE TABLE IF NOT EXISTS {T('komentarz')} (
  bieg bigint NOT NULL, grupa text NOT NULL, jednostka_docelowa bigint NOT NULL,
  id bigint NOT NULL, jednostka_id bigint NOT NULL);
CREATE TABLE IF NOT EXISTS {T('artykul_jednostka')} (
  bieg bigint NOT NULL, grupa text NOT NULL, jednostka_docelowa bigint NOT NULL,
  artykul_id bigint NOT NULL, jednostka_id bigint);
CREATE TABLE IF NOT EXISTS {T('jednostka_klucz')} (
  bieg bigint NOT NULL, grupa text NOT NULL, eli_docelowe text NOT NULL,
  eli text, alias text, artykul_id bigint, uchylony integer);
"""

SQL_PRZYROSTEK = r"COALESCE(substring(j.oznaczenie from '^\S+\s+\S+\s+(.*)$'), '')"


def warunek_grupy(g: dict) -> tuple[str, dict]:
    wybor = g["wybor"]
    czesci, par = [], {}
    if "przyrostek" in wybor:
        czesci.append(f"{SQL_PRZYROSTEK} = %(przyrostek)s")
        par["przyrostek"] = wybor["przyrostek"]
    if "numery" in wybor:
        czesci.append("j.numer_kanon = ANY(%(numery)s)")
        par["numery"] = wybor["numery"]
    if not czesci:
        raise SystemExit(f"grupa {g['id']} bez doboru jednostek")
    return " AND ".join(czesci), par


def proces_adresow_biegnie() -> bool:
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ")
        except OSError:
            continue
        if b"napraw_adresy_jednostek.py" in cmd:
            return True
    return False


def akt(kur, eli: str) -> dict | None:
    kur.execute("SELECT id, eli, tytul, typ, skrot FROM akty.akt WHERE eli = %s", (eli,))
    r = kur.fetchone()
    return dict(zip(("id", "eli", "tytul", "typ", "skrot"), r)) if r else None


# ─────────────────────────────── rozpoznanie ─────────────────────────────────


def rozpoznaj(kur, g: dict) -> dict:
    """Klasyfikacja jednostek grupy i sprawdzenie zależności. Nic nie zapisuje."""
    X, Y = akt(kur, g["eli_obecne"]), akt(kur, g["eli_wlasciwe"])
    wynik = {"grupa": g["id"], "pewnosc": g["pewnosc"], "decyzje": [], "stat": collections.Counter()}
    if not X or not Y:
        wynik["decyzja_grupy"] = "brak-aktu"
        return wynik
    wynik["X"], wynik["Y"] = X, Y
    war, par = warunek_grupy(g)
    par.update({"x": X["id"], "y": Y["id"]})
    kur.execute(f"""
        SELECT j.id, j.numer_kanon, j.oznaczenie, j.tytul, j.nr, j.poziom,
               v.id, v.tytul, v.nr
          FROM akty.jednostka j
          LEFT JOIN akty.jednostka v ON v.akt_id = %(y)s AND v.numer_kanon = j.numer_kanon
         WHERE j.akt_id = %(x)s AND {war}
         ORDER BY j.id""", par)
    jednostki = kur.fetchall()
    kur.execute(f"SELECT count(*) FROM akty.jednostka j WHERE j.akt_id = %(x)s AND NOT ({war})", par)
    wlasne_x = kur.fetchone()[0]
    wynik["wlasnych_jednostek_aktu_obecnego"] = wlasne_x
    wynik["jednostek"] = len(jednostki)

    ids = [r[0] for r in jednostki] + [r[6] for r in jednostki if r[6]]
    brz: dict[int, list] = collections.defaultdict(list)
    if ids:
        kur.execute("""SELECT jednostka_id, id, lower(obowiazuje), upper(obowiazuje), tekst
                         FROM akty.brzmienie WHERE jednostka_id = ANY(%s)
                        ORDER BY jednostka_id, lower(obowiazuje) NULLS FIRST""", (ids,))
        for jid, bid, od, do, tekst in kur.fetchall():
            brz[jid].append((bid, od, do, tekst))

    # Tytuły jednostek, które wcześniej (ta sama sesja naprawy) zlały się z jednostką
    # aktu właściwego — pozwalają rozpoznać jednostkę, której brzmienie to sam tytuł.
    tytuly_scalonych: dict[int, set[str]] = collections.defaultdict(set)
    vids = [r[6] for r in jednostki if r[6]]
    if vids:
        kur.execute(f"SELECT docelowa_id, tytul FROM {T('jednostka')} "
                    "WHERE docelowa_id = ANY(%s) AND tytul IS NOT NULL", (vids,))
        for vid, tyt in kur.fetchall():
            tytuly_scalonych[vid].add(" ".join(slowa(tyt)))

    for uid, numer, ozn, ut, unr, poziom, vid, vt, vnr in jednostki:
        d = {"id": uid, "numer_kanon": numer, "oznaczenie": ozn, "nr": unr, "v_id": vid, "v_nr": vnr}
        bu = brz.get(uid, [])
        if not bu:
            d["status"] = "bez-brzmien"
        elif vid is None:
            d["status"] = "przepiecie"
        else:
            tytuly = [t for t in (ut, vt) if t]
            wv = [w for b in brz.get(vid, []) for w in warianty(b[3], tytuly)]
            oceny = []
            for bid, od, do, tekst in bu:
                wu = warianty(tekst, tytuly)
                # Brzmienie złożone z samego tytułu (wariant bez tytułu jest pusty)
                # nie niesie treści — nie ma czego porównywać.
                if not all(wu):
                    oceny.append((bid, od, None, 0))
                    continue
                oceny.append((bid, od, najlepsza(wu, wv), max(len(x) for x in wu)))
            niepuste = [o for o in oceny if o[2] is not None]
            zgodne = [o for o in niepuste if o[2] >= 1.0]
            d["zgodnosc"] = [None if o[2] is None else round(o[2], 3) for o in oceny]
            if not niepuste:
                # Brzmienie to sam tytuł. Jednostka nie niesie treści; uznajemy ją za
                # dubel, gdy tytuł zgadza się z jednostką aktu właściwego albo gdy jego
                # słowa znaczące stoją w jej treści (stub tytułowy nad tym przepisem).
                tu = " ".join(slowa(ut))
                pocz = {" ".join(w[:len(tu.split())]) for w in
                        (slowa(RE_NAGLOWEK.sub("", b[3], count=1)) for b in brz.get(vid, []))}
                statusowy = bool(tu) and (slowa(ut)[0] in STATUS or slowa(ut)[:2] in
                                          (["utracił", "moc"], ["utraciła", "moc"], ["utraciły", "moc"]))
                znaczace = [] if statusowy else [x for x in slowa(ut) if len(x) >= 4]
                w_tresci = 0.0
                for b in brz.get(vid, []):
                    tresc = set(slowa(b[3]))
                    if znaczace:
                        w_tresci = max(w_tresci, sum(1 for x in znaczace if x in tresc) / len(znaczace))
                if tu and (tu == " ".join(slowa(vt)) or tu in tytuly_scalonych.get(vid, set())
                           or tu in pocz):
                    d["status"] = "dubel"
                    d["dowod"] = "tytul"
                elif znaczace and w_tresci >= 0.6:
                    d["status"] = "dubel"
                    d["dowod"] = "tytul-w-tresci"
                    d["tytul_w_tresci"] = round(w_tresci, 3)
                else:
                    d["status"] = "pusta"
            elif len(zgodne) == len(niepuste):
                d["status"] = "dubel"
                statusowe = all(o[3] < MIN_SLOW for o in zgodne)
                d["dowod"] = "status" if statusowe else "tresc"
            elif not zgodne:
                d["status"] = "rozna"
            else:
                od_zgodnych = min(o[1] for o in zgodne if o[1] is not None) if any(o[1] for o in zgodne) else None
                obce_na_koncu = od_zgodnych is not None and all(
                    (o[1] is not None and o[1] < od_zgodnych) for o in niepuste if o[2] < 1.0)
                wyraznie_inne = all(o[2] < 0.5 for o in niepuste if o[2] < 1.0)
                if wlasne_x and obce_na_koncu and wyraznie_inne:
                    d["status"] = "rozdzielenie"
                    d["brzmienia_obce"] = [o[0] for o in oceny if o[2] is not None and o[2] >= 1.0
                                           or (o[2] is None and o[1] is not None and o[1] >= od_zgodnych)]
                    d["brzmienia_wlasne"] = [o[0] for o in oceny if o[0] not in d["brzmienia_obce"]]
                else:
                    d["status"] = "mieszana"
        wynik["decyzje"].append(d)

    kolizje = [d for d in wynik["decyzje"] if d["v_id"] and d["status"] not in ("bez-brzmien", "pusta")]
    tresciowe = [d for d in kolizje if not (d["status"] == "dubel" and d.get("dowod") in ("status", "tytul"))]
    zgodnych = sum(1 for d in tresciowe if d["status"] in ("dubel", "rozdzielenie"))
    udzial = zgodnych / len(tresciowe) if tresciowe else None
    wynik["kolizji"] = len([d for d in wynik["decyzje"] if d["v_id"]])
    wynik["kolizji_tresciowych"] = len(tresciowe)
    wynik["udzial_zgodnych"] = None if udzial is None else round(udzial, 3)

    if g["pewnosc"] == "niska":
        decyzja = "pominieta-niska-pewnosc"
    elif g["pewnosc"] == "średnia":
        potw = len(tresciowe) >= MIN_KOLIZJI_POTWIERDZENIA and udzial is not None and udzial >= PROG_POTWIERDZENIA
        decyzja = "srednia-potwierdzona" if potw else "srednia-niepotwierdzona"
    else:
        decyzja = "wysoka"
    wynik["decyzja_grupy"] = decyzja
    wolno = decyzja in ("wysoka", "srednia-potwierdzona")
    # Przepięcie bez kolizji wymaga, żeby treść grupy nie przeczyła aktowi właściwemu.
    wolno_przepiac = wolno and (udzial is None or udzial >= 0.5)
    for d in wynik["decyzje"]:
        if not wolno and d["status"] in ("dubel", "przepiecie", "rozdzielenie"):
            d["pominieta"] = decyzja
        elif d["status"] == "przepiecie" and not wolno_przepiac:
            d["pominieta"] = "tresc-grupy-przeczy-przepieciu"

    zalezne(kur, wynik, X, Y, wlasne_x)
    wynik["stat"] = dict(collections.Counter(
        (d["status"] + ("" if not d.get("pominieta") else ":" + d["pominieta"])) for d in wynik["decyzje"]))
    return wynik


def zalezne(kur, wynik: dict, X: dict, Y: dict, wlasne_x: int) -> None:
    """Liczy zależności kandydatów i ich spójność z aktem właściwym."""
    kand = [d for d in wynik["decyzje"]
            if d["status"] in ("dubel", "przepiecie") and not d.get("pominieta")]
    if not kand:
        return
    kur.execute("CREATE TEMP TABLE IF NOT EXISTS _kand (u bigint PRIMARY KEY, v bigint) ON COMMIT DROP")
    kur.execute("TRUNCATE _kand")
    with kur.copy("COPY _kand (u, v) FROM STDIN") as kp:
        for d in kand:
            kp.write_row((d["id"], d["v_id"]))
    scisle = bool(wlasne_x)
    kur.execute("""
        WITH p AS (
          SELECT k.u, p.orzeczenie_nr, p.zrodlo, k.v,
                 EXISTS (SELECT 1 FROM orzecznictwo.powolanie p2
                           JOIN akty.jednostka j2 ON j2.id = p2.jednostka_id
                          WHERE p2.orzeczenie_nr = p.orzeczenie_nr AND j2.akt_id = %(y)s
                            AND p2.jednostka_id <> k.u) AS y_obecny,
                 (k.v IS NOT NULL AND EXISTS (SELECT 1 FROM orzecznictwo.powolanie p3
                          WHERE p3.orzeczenie_nr = p.orzeczenie_nr AND p3.jednostka_id = k.v
                            AND p3.zrodlo = p.zrodlo)) AS konflikt
            FROM _kand k JOIN orzecznictwo.powolanie p ON p.jednostka_id = k.u)
        SELECT u, count(*), count(*) FILTER (WHERE NOT y_obecny), count(*) FILTER (WHERE konflikt)
          FROM p GROUP BY u""", {"y": Y["id"]})
    pow_ = {u: (n, nsp, konf) for u, n, nsp, konf in kur.fetchall()}
    kur.execute("""
        SELECT k.u, count(*),
               count(*) FILTER (WHERE NOT EXISTS (
                   SELECT 1 FROM orzecznictwo.powolanie p2 JOIN akty.jednostka j2 ON j2.id = p2.jednostka_id
                    WHERE p2.orzeczenie_nr = o.nr AND j2.akt_id = %(y)s AND p2.jednostka_id <> k.u))
          FROM _kand k JOIN orzecznictwo.orzeczenie o ON o.przepis_glowny_id = k.u
         GROUP BY k.u""", {"y": Y["id"]})
    glowny = {u: (n, nsp) for u, n, nsp in kur.fetchall()}
    kur.execute("""
        SELECT k.u, count(*),
               count(*) FILTER (WHERE NOT EXISTS (
                   SELECT 1 FROM pismiennictwo.linia_orzeczenie lo
                     JOIN orzecznictwo.powolanie p2 ON p2.orzeczenie_nr = lo.orzeczenie_nr
                     JOIN akty.jednostka j2 ON j2.id = p2.jednostka_id
                    WHERE lo.linia_id = l.id AND j2.akt_id = %(y)s AND p2.jednostka_id <> k.u))
          FROM _kand k JOIN pismiennictwo.linia l ON l.jednostka_id = k.u
         GROUP BY k.u""", {"y": Y["id"]})
    linie = {u: (n, nsp) for u, n, nsp in kur.fetchall()}
    kur.execute("""
        SELECT k.u, count(*),
               count(*) FILTER (WHERE NOT EXISTS (
                   SELECT 1 FROM akty.akt_oznaczenie ao
                    WHERE lower(ao.oznaczenie) = lower(km.kodeks) AND ao.akt_id = %(y)s))
          FROM _kand k JOIN pismiennictwo.komentarz km ON km.jednostka_id = k.u
         GROUP BY k.u""", {"y": Y["id"]})
    komentarze = {u: (n, nsp) for u, n, nsp in kur.fetchall()}
    for d in kand:
        u = d["id"]
        zal = {"powolan": pow_.get(u, (0, 0, 0))[0], "przepis_glowny": glowny.get(u, (0, 0))[0],
               "linii": linie.get(u, (0, 0))[0], "komentarzy": komentarze.get(u, (0, 0))[0]}
        nsp = {"powolan": pow_.get(u, (0, 0, 0))[1], "przepis_glowny": glowny.get(u, (0, 0))[1],
               "linii": linie.get(u, (0, 0))[1], "komentarzy": komentarze.get(u, (0, 0))[1]}
        d["zaleznosci"] = zal
        if pow_.get(u, (0, 0, 0))[2]:
            d["pominieta"] = "konflikt-klucza-powolania"
        elif scisle and any(nsp.values()):
            d["pominieta"] = "zaleznosci-niespojne-z-aktem-wlasciwym"
            d["zaleznosci_niespojne"] = {k: v for k, v in nsp.items() if v}


# ─────────────────────────────── zastosowanie ────────────────────────────────


def odcisk(kur, u_ids: list[int], v_ids: list[int], nry: list[int], akty_ids: list[int]) -> str:
    """Odcisk wierszy, których dotyka grupa — do sprawdzenia cofnięcia."""
    ids = sorted(set(u_ids) | set(v_ids))
    zapytania = [
        ("SELECT id, akt_id, numer_kanon, oznaczenie, tytul, sciezka::text, uchylony, zrodlowy_id, nr, poziom, pozycja "
         "FROM akty.jednostka WHERE id = ANY(%(ids)s) OR akt_id = ANY(%(akty)s) ORDER BY id"),
        ("SELECT id, jednostka_id, obowiazuje::text, md5(tekst), zrodlo, pewnosc, akt_zmieniajacy "
         "FROM akty.brzmienie WHERE jednostka_id = ANY(%(ids)s) ORDER BY id"),
        ("SELECT nr, rodzaj, klucz, adres_trwaly, nadano FROM wspolne.indeks WHERE nr = ANY(%(nry)s) ORDER BY nr"),
        ("SELECT orzeczenie_nr, jednostka_id, zrodlo, pewnosc, powolan FROM orzecznictwo.powolanie "
         "WHERE jednostka_id = ANY(%(ids)s) ORDER BY 1, 2, 3"),
        ("SELECT nr, przepis_glowny_id FROM orzecznictwo.orzeczenie WHERE przepis_glowny_id = ANY(%(ids)s) ORDER BY nr"),
        ("SELECT id, jednostka_id FROM pismiennictwo.linia WHERE jednostka_id = ANY(%(ids)s) ORDER BY id"),
        ("SELECT id, jednostka_id FROM pismiennictwo.komentarz WHERE jednostka_id = ANY(%(ids)s) ORDER BY id"),
        ("SELECT artykul_id, jednostka_id FROM orzecznictwo_budowa.artykul_jednostka "
         "WHERE jednostka_id = ANY(%(ids)s) ORDER BY 1"),
    ]
    h = hashlib.md5()
    for sql in zapytania:
        kur.execute(sql, {"ids": ids, "nry": nry, "akty": akty_ids})
        for r in kur.fetchall():
            h.update(repr(r).encode())
    return h.hexdigest()


def zastosuj(kur, g: dict, rozp: dict, bieg: int) -> dict:
    """Jedna grupa — kopie, potem zmiany. Wywołujący zarządza transakcją."""
    X, Y = rozp["X"], rozp["Y"]
    grupa = g["id"]
    dub = [d for d in rozp["decyzje"] if d["status"] == "dubel" and not d.get("pominieta")]
    prz = [d for d in rozp["decyzje"] if d["status"] == "przepiecie" and not d.get("pominieta")]
    roz = [d for d in rozp["decyzje"] if d["status"] == "rozdzielenie" and not d.get("pominieta")]
    m = {"dubli_usunietych": 0, "przepietych": 0, "rozdzielonych": 0}
    if not (dub or prz or roz):
        return m
    par = {"b": bieg, "g": grupa, "x": X["id"], "y": Y["id"], "eli_y": Y["eli"], "eli_x": X["eli"]}

    kur.execute("CREATE TEMP TABLE IF NOT EXISTS _dz (u bigint PRIMARY KEY, v bigint, dz text, v_nr bigint) ON COMMIT DROP")
    kur.execute("TRUNCATE _dz")
    with kur.copy("COPY _dz (u, v, dz, v_nr) FROM STDIN") as kp:
        for d in dub:
            kp.write_row((d["id"], d["v_id"], "dubel", d["v_nr"]))
        for d in prz:
            kp.write_row((d["id"], None, "przepiecie", None))
        for d in roz:
            kp.write_row((d["id"], d["v_id"], "rozdzielenie", d["v_nr"]))

    # ── kopie ──
    kur.execute(f"""INSERT INTO {T('jednostka')} SELECT %(b)s, %(g)s,
          CASE z.dz WHEN 'dubel' THEN 'usunieta-dubel' WHEN 'przepiecie' THEN 'przepieta' ELSE 'rozdzielona' END,
          z.v, z.v_nr, j.id, j.akt_id, j.numer_kanon, j.oznaczenie, j.tytul, j.sciezka, j.uchylony,
          j.zrodlowy_id, j.nr, j.poziom, j.pozycja
        FROM _dz z JOIN akty.jednostka j ON j.id = z.u""", par)
    kur.execute(f"""INSERT INTO {T('brzmienie')} SELECT %(b)s, %(g)s, 'usuniete', b.id, b.jednostka_id,
          b.obowiazuje, b.tekst, b.zrodlo, b.pewnosc, b.akt_zmieniajacy
        FROM _dz z JOIN akty.brzmienie b ON b.jednostka_id = z.u WHERE z.dz = 'dubel'""", par)
    obce = [bid for d in roz for bid in d["brzmienia_obce"]]
    wlasne_ostatnie = []
    for d in roz:
        kur.execute("SELECT id FROM akty.brzmienie WHERE id = ANY(%s) ORDER BY lower(obowiazuje) DESC NULLS LAST LIMIT 1",
                    (d["brzmienia_wlasne"],))
        wlasne_ostatnie.append(kur.fetchone()[0])
    if roz:
        kur.execute(f"""INSERT INTO {T('brzmienie')} SELECT %(b)s, %(g)s, 'usuniete', b.id, b.jednostka_id,
              b.obowiazuje, b.tekst, b.zrodlo, b.pewnosc, b.akt_zmieniajacy
            FROM akty.brzmienie b WHERE b.id = ANY(%(obce)s)""", {**par, "obce": obce})
        kur.execute(f"""INSERT INTO {T('brzmienie')} SELECT %(b)s, %(g)s, 'zmienione', b.id, b.jednostka_id,
              b.obowiazuje, b.tekst, b.zrodlo, b.pewnosc, b.akt_zmieniajacy
            FROM akty.brzmienie b WHERE b.id = ANY(%(wl)s)""", {**par, "wl": wlasne_ostatnie})
    kur.execute(f"""INSERT INTO {T('indeks')} SELECT %(b)s, %(g)s,
          CASE z.dz WHEN 'dubel' THEN 'usuniety' ELSE 'adres' END, z.v_nr,
          i.nr, i.rodzaj, i.schemat, i.tabela, i.klucz, i.adres_trwaly, i.nadano
        FROM _dz z JOIN akty.jednostka j ON j.id = z.u
        JOIN wspolne.indeks i ON i.nr = j.nr
       WHERE z.dz IN ('dubel', 'przepiecie')""", par)
    for tabl, kol_klucz, zrodlo_sql in (
        ("powolanie", None,
         "SELECT %(b)s, %(g)s, z.v, p.orzeczenie_nr, p.jednostka_id, p.zrodlo, p.pewnosc, p.powolan "
         "FROM _dz z JOIN orzecznictwo.powolanie p ON p.jednostka_id = z.u WHERE z.dz = 'dubel'"),
        ("orzeczenie", None,
         "SELECT %(b)s, %(g)s, z.v, o.nr, o.przepis_glowny_id "
         "FROM _dz z JOIN orzecznictwo.orzeczenie o ON o.przepis_glowny_id = z.u WHERE z.dz = 'dubel'"),
        ("linia", None,
         "SELECT %(b)s, %(g)s, z.v, l.id, l.jednostka_id "
         "FROM _dz z JOIN pismiennictwo.linia l ON l.jednostka_id = z.u WHERE z.dz = 'dubel'"),
        ("komentarz", None,
         "SELECT %(b)s, %(g)s, z.v, k.id, k.jednostka_id "
         "FROM _dz z JOIN pismiennictwo.komentarz k ON k.jednostka_id = z.u WHERE z.dz = 'dubel'"),
        ("artykul_jednostka", None,
         "SELECT %(b)s, %(g)s, z.v, a.artykul_id, a.jednostka_id "
         "FROM _dz z JOIN orzecznictwo_budowa.artykul_jednostka a ON a.jednostka_id = z.u WHERE z.dz = 'dubel'"),
    ):
        kur.execute(f"INSERT INTO {T(tabl)} {zrodlo_sql}", par)
    kur.execute(f"""INSERT INTO {T('jednostka_klucz')} SELECT %(b)s, %(g)s, %(eli_y)s, k.eli, k.alias, k.artykul_id, k.uchylony
        FROM orzecznictwo_budowa.jednostka_klucz k
       WHERE k.eli = %(eli_x)s AND k.artykul_id IN (
             SELECT a.artykul_id FROM _dz z JOIN orzecznictwo_budowa.artykul_jednostka a ON a.jednostka_id = z.u
              WHERE z.dz IN ('dubel', 'przepiecie'))""", par)

    # ── zmiany: dubel ──
    if dub:
        kur.execute("""UPDATE orzecznictwo.powolanie p SET jednostka_id = z.v
                         FROM _dz z WHERE z.dz = 'dubel' AND p.jednostka_id = z.u""")
        m["powolan_przepietych"] = kur.rowcount
        kur.execute("""UPDATE orzecznictwo.orzeczenie o SET przepis_glowny_id = z.v
                         FROM _dz z WHERE z.dz = 'dubel' AND o.przepis_glowny_id = z.u""")
        m["przepisow_glownych_przepietych"] = kur.rowcount
        kur.execute("""UPDATE pismiennictwo.linia l SET jednostka_id = z.v
                         FROM _dz z WHERE z.dz = 'dubel' AND l.jednostka_id = z.u""")
        m["linii_przepietych"] = kur.rowcount
        kur.execute("""UPDATE pismiennictwo.komentarz k SET jednostka_id = z.v
                         FROM _dz z WHERE z.dz = 'dubel' AND k.jednostka_id = z.u""")
        m["komentarzy_przepietych"] = kur.rowcount
        kur.execute("""UPDATE orzecznictwo_budowa.artykul_jednostka a SET jednostka_id = z.v
                         FROM _dz z WHERE z.dz = 'dubel' AND a.jednostka_id = z.u""")
        m["artykul_jednostka_przepietych"] = kur.rowcount
    kur.execute("""UPDATE orzecznictwo_budowa.jednostka_klucz k SET eli = %(eli_y)s
                    WHERE k.eli = %(eli_x)s AND k.artykul_id IN (
                          SELECT a.artykul_id FROM _dz z
                            JOIN orzecznictwo_budowa.artykul_jednostka a ON a.jednostka_id = COALESCE(z.v, z.u)
                           WHERE z.dz IN ('dubel', 'przepiecie'))""", par)
    m["jednostka_klucz_przepietych"] = kur.rowcount
    if dub:
        kur.execute("DELETE FROM akty.brzmienie b USING _dz z WHERE z.dz = 'dubel' AND b.jednostka_id = z.u")
        m["brzmien_usunietych"] = kur.rowcount
        kur.execute("DELETE FROM akty.jednostka j USING _dz z WHERE z.dz = 'dubel' AND j.id = z.u")
        m["dubli_usunietych"] = kur.rowcount
        kur.execute(f"""DELETE FROM wspolne.indeks i USING {T('indeks')} c
                         WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND c.dzialanie = 'usuniety'
                           AND i.nr = c.nr AND i.rodzaj = 'jednostka'""", par)
        m["wpisow_rejestru_wycofanych"] = kur.rowcount

    # ── zmiany: przepięcie ──
    if prz:
        kur.execute("SELECT bool_and(pozycja = rn) FROM (SELECT pozycja, row_number() OVER "
                    "(ORDER BY numer_kanon COLLATE \"C\") rn FROM akty.jednostka WHERE akt_id = %(y)s) s", par)
        porzadek_y = kur.fetchone()[0]
        kur.execute("UPDATE akty.jednostka j SET akt_id = %(y)s FROM _dz z WHERE z.dz = 'przepiecie' AND j.id = z.u", par)
        m["przepietych"] = kur.rowcount
        # Adres jak w baza/napraw_adresy_jednostek.py: czysty, a przy zajętym — `/j-<id>`.
        kur.execute("""
            WITH d AS (
              SELECT j.nr, j.id, '/akty/' || %(eli_y)s || '/' || wspolne.adres_segment(j.poziom, j.numer_kanon) AS czysty
                FROM _dz z JOIN akty.jednostka j ON j.id = z.u WHERE z.dz = 'przepiecie')
            UPDATE wspolne.indeks i
               SET adres_trwaly = CASE WHEN EXISTS (SELECT 1 FROM wspolne.indeks i2
                                                     WHERE i2.adres_trwaly = d.czysty AND i2.nr <> i.nr)
                                       THEN d.czysty || '/j-' || d.id ELSE d.czysty END
              FROM d WHERE i.nr = d.nr AND i.rodzaj = 'jednostka'""", par)
        m["adresow_zmienionych"] = kur.rowcount
        if porzadek_y:
            kur.execute(f"""INSERT INTO {T('jednostka')} SELECT %(b)s, %(g)s, 'pozycja', NULL, NULL,
                  j.id, j.akt_id, j.numer_kanon, j.oznaczenie, j.tytul, j.sciezka, j.uchylony, j.zrodlowy_id,
                  j.nr, j.poziom, j.pozycja
                FROM (SELECT id, row_number() OVER (ORDER BY numer_kanon COLLATE "C") rn
                        FROM akty.jednostka WHERE akt_id = %(y)s) s
                JOIN akty.jednostka j ON j.id = s.id
               WHERE j.pozycja IS DISTINCT FROM s.rn
                 AND j.id NOT IN (SELECT u FROM _dz WHERE dz = 'przepiecie')""", par)
            kur.execute("""UPDATE akty.jednostka j SET pozycja = s.rn
                FROM (SELECT id, row_number() OVER (ORDER BY numer_kanon COLLATE "C") rn
                        FROM akty.jednostka WHERE akt_id = %(y)s) s
               WHERE j.id = s.id AND j.pozycja IS DISTINCT FROM s.rn""", par)
            m["pozycji_przeliczonych"] = kur.rowcount

    # ── zmiany: rozdzielenie ──
    if roz:
        kur.execute("DELETE FROM akty.brzmienie WHERE id = ANY(%s)", (obce,))
        m["brzmien_obcych_usunietych"] = kur.rowcount
        kur.execute("""UPDATE akty.brzmienie SET obowiazuje = daterange(lower(obowiazuje), NULL, '[)'),
                              zrodlo = 'biezace' WHERE id = ANY(%s)""", (wlasne_ostatnie,))
        kur.execute(r"""UPDATE akty.jednostka j
                          SET oznaczenie = substring(j.oznaczenie from '^(\S+\s+\S+)'), tytul = NULL
                         FROM _dz z WHERE z.dz = 'rozdzielenie' AND j.id = z.u""")
        m["rozdzielonych"] = kur.rowcount

    kontrola_po(kur, rozp, par, m)
    return m


def kontrola_po(kur, rozp: dict, par: dict, m: dict) -> None:
    """Twarde warunki po zmianie grupy — naruszenie wycofuje transakcję."""
    kur.execute("SELECT array_agg(u) FROM _dz WHERE dz = 'dubel'")
    usuniete = kur.fetchone()[0] or []
    if usuniete:
        kur.execute("""SELECT
              (SELECT count(*) FROM akty.brzmienie WHERE jednostka_id = ANY(%(u)s)),
              (SELECT count(*) FROM orzecznictwo.powolanie WHERE jednostka_id = ANY(%(u)s)),
              (SELECT count(*) FROM orzecznictwo.orzeczenie WHERE przepis_glowny_id = ANY(%(u)s)),
              (SELECT count(*) FROM pismiennictwo.linia WHERE jednostka_id = ANY(%(u)s)),
              (SELECT count(*) FROM pismiennictwo.komentarz WHERE jednostka_id = ANY(%(u)s)),
              (SELECT count(*) FROM orzecznictwo_budowa.artykul_jednostka WHERE jednostka_id = ANY(%(u)s)),
              (SELECT count(*) FROM akty.jednostka WHERE id = ANY(%(u)s))""", {"u": usuniete})
        sieroty = kur.fetchone()
        if any(sieroty):
            raise RuntimeError(f"ODMOWA {rozp['grupa']}: osierocone zależności usuniętych dubli {sieroty}")
    kur.execute("""SELECT count(*) FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
                     JOIN wspolne.indeks i ON i.nr = j.nr AND i.rodzaj = 'jednostka'
                    WHERE j.id IN (SELECT u FROM _dz)
                      AND i.adres_trwaly <> '/akty/' || a.eli || '/' || wspolne.adres_segment(j.poziom, j.numer_kanon)
                      AND i.adres_trwaly <> '/akty/' || a.eli || '/' || wspolne.adres_segment(j.poziom, j.numer_kanon)
                                            || '/j-' || j.id""")
    rozjazd = kur.fetchone()[0]
    kur.execute("""SELECT count(*) FROM akty.jednostka j WHERE j.id IN (SELECT u FROM _dz)
                     AND NOT EXISTS (SELECT 1 FROM wspolne.indeks i WHERE i.nr = j.nr AND i.rodzaj = 'jednostka')""")
    bez_wpisu = kur.fetchone()[0]
    kur.execute(f"""SELECT count(*) FROM {T('indeks')} c WHERE c.bieg = %(b)s AND c.grupa = %(g)s
                     AND c.dzialanie = 'usuniety'
                     AND EXISTS (SELECT 1 FROM akty.jednostka j WHERE j.nr = c.nr)""", par)
    wpis_bez = kur.fetchone()[0]
    kur.execute("""SELECT count(*) FROM (SELECT i.adres_trwaly FROM wspolne.indeks i
                     WHERE i.adres_trwaly IN (SELECT i2.adres_trwaly FROM wspolne.indeks i2
                                               JOIN akty.jednostka j ON j.nr = i2.nr WHERE j.id IN (SELECT u FROM _dz))
                     GROUP BY 1 HAVING count(*) > 1) s""")
    powtorzone = kur.fetchone()[0]
    m["kontrola"] = {"adresow_niezgodnych": rozjazd, "jednostek_bez_wpisu": bez_wpisu,
                     "wycofanych_wpisow_z_bytem": wpis_bez, "adresow_powtorzonych": powtorzone}
    if rozjazd or bez_wpisu or wpis_bez or powtorzone:
        raise RuntimeError(f"ODMOWA {rozp['grupa']}: kontrola po zmianie {m['kontrola']}")


def cofnij(kur, bieg: int, grupa: str) -> dict:
    """Odwraca zmiany grupy z kopii — jedna transakcja, wywołujący zatwierdza."""
    p = {"b": bieg, "g": grupa}
    m = {}
    kur.execute(f"""INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly, nadano)
                    SELECT nr, rodzaj, schemat, tabela, klucz, adres_trwaly, nadano FROM {T('indeks')}
                     WHERE bieg = %(b)s AND grupa = %(g)s AND dzialanie = 'usuniety'""", p)
    m["wpisow_przywroconych"] = kur.rowcount
    kur.execute(f"""UPDATE wspolne.indeks i SET adres_trwaly = '/w-cofaniu/jednostka/' || i.nr FROM {T('indeks')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND c.dzialanie = 'adres' AND i.nr = c.nr""", p)
    kur.execute(f"""UPDATE wspolne.indeks i SET adres_trwaly = c.adres_trwaly FROM {T('indeks')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND c.dzialanie = 'adres' AND i.nr = c.nr""", p)
    kur.execute(f"""INSERT INTO akty.jednostka (id, akt_id, numer_kanon, oznaczenie, tytul, sciezka, uchylony,
                                               zrodlowy_id, nr, poziom, pozycja) OVERRIDING SYSTEM VALUE
                    SELECT id, akt_id, numer_kanon, oznaczenie, tytul, sciezka, uchylony, zrodlowy_id, nr, poziom, pozycja
                      FROM {T('jednostka')} WHERE bieg = %(b)s AND grupa = %(g)s AND dzialanie = 'usunieta-dubel'""", p)
    m["jednostek_przywroconych"] = kur.rowcount
    kur.execute(f"""UPDATE akty.jednostka j SET akt_id = c.akt_id, oznaczenie = c.oznaczenie, tytul = c.tytul,
                           pozycja = c.pozycja
                      FROM {T('jednostka')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s
                       AND c.dzialanie IN ('przepieta', 'rozdzielona', 'pozycja') AND j.id = c.id""", p)
    m["jednostek_odwroconych"] = kur.rowcount
    kur.execute(f"""UPDATE akty.brzmienie b SET obowiazuje = c.obowiazuje, zrodlo = c.zrodlo FROM {T('brzmienie')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND c.dzialanie = 'zmienione' AND b.id = c.id""", p)
    kur.execute(f"""INSERT INTO akty.brzmienie (id, jednostka_id, obowiazuje, tekst, zrodlo, pewnosc, akt_zmieniajacy)
                    OVERRIDING SYSTEM VALUE
                    SELECT id, jednostka_id, obowiazuje, tekst, zrodlo, pewnosc, akt_zmieniajacy FROM {T('brzmienie')}
                     WHERE bieg = %(b)s AND grupa = %(g)s AND dzialanie = 'usuniete'""", p)
    m["brzmien_przywroconych"] = kur.rowcount
    kur.execute(f"""UPDATE orzecznictwo.powolanie x SET jednostka_id = c.jednostka_id FROM {T('powolanie')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND x.orzeczenie_nr = c.orzeczenie_nr
                       AND x.jednostka_id = c.jednostka_docelowa AND x.zrodlo = c.zrodlo""", p)
    m["powolan"] = kur.rowcount
    kur.execute(f"""UPDATE orzecznictwo.orzeczenie x SET przepis_glowny_id = c.przepis_glowny_id FROM {T('orzeczenie')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND x.nr = c.nr""", p)
    kur.execute(f"""UPDATE pismiennictwo.linia x SET jednostka_id = c.jednostka_id FROM {T('linia')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND x.id = c.id""", p)
    kur.execute(f"""UPDATE pismiennictwo.komentarz x SET jednostka_id = c.jednostka_id FROM {T('komentarz')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND x.id = c.id""", p)
    kur.execute(f"""UPDATE orzecznictwo_budowa.artykul_jednostka x SET jednostka_id = c.jednostka_id
                      FROM {T('artykul_jednostka')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND x.artykul_id = c.artykul_id""", p)
    kur.execute(f"""UPDATE orzecznictwo_budowa.jednostka_klucz x SET eli = c.eli FROM {T('jednostka_klucz')} c
                     WHERE c.bieg = %(b)s AND c.grupa = %(g)s AND x.artykul_id = c.artykul_id
                       AND x.eli = c.eli_docelowe AND x.alias IS NOT DISTINCT FROM c.alias""", p)
    for tabl in ("jednostka", "brzmienie", "indeks", "powolanie", "orzeczenie", "linia", "komentarz",
                 "artykul_jednostka", "jednostka_klucz"):
        kur.execute(f"DELETE FROM {T(tabl)} WHERE bieg = %(b)s AND grupa = %(g)s", p)
    kur.execute(f"UPDATE {T('grupa')} SET stan = 'cofnieta', zapisano = now() WHERE bieg = %(b)s AND grupa = %(g)s", p)
    return m


# ────────────────────────────────── Qdrant ───────────────────────────────────


def qzapytanie(sciezka: str, dane: dict | None = None, metoda: str = "POST") -> dict:
    req = urllib.request.Request(QDRANT + sciezka, data=None if dane is None else json.dumps(dane).encode(),
                                 headers={"Content-Type": "application/json"}, method=metoda)
    with urllib.request.urlopen(req, timeout=300) as odp:
        return json.loads(odp.read())


def punkty_aktu(eli: str, z_wektorem: bool = False) -> list[dict]:
    wynik, offset = [], None
    while True:
        dane = {"filter": {"must": [{"key": "eli", "match": {"value": eli}}]}, "limit": 1000,
                "with_payload": True, "with_vector": z_wektorem}
        if offset is not None:
            dane["offset"] = offset
        odp = qzapytanie(f"/collections/{KOLEKCJA}/points/scroll", dane)["result"]
        wynik.extend(odp["points"])
        offset = odp.get("next_page_offset")
        if offset is None:
            return wynik


RE_CZLON1 = re.compile(r"^\s*((?:art\.?|§)\s*[0-9]+[a-z]*(?:[\^⁰¹²³⁴⁵⁶⁷⁸⁹][0-9a-z]*)?)", re.I)
RE_NUMER = re.compile(r"^\s*(?:art\.?|§)\s*([0-9]+[a-z]*(?:[\^⁰¹²³⁴⁵⁶⁷⁸⁹][0-9a-z]*)?)", re.I)


def numer_punktu(oznaczenie: str | None) -> str | None:
    m = RE_NUMER.match(oznaczenie or "")
    return m.group(1).lower() if m else None


def nazwa_aktu(tytul: str, typ: str | None) -> str:
    sys.path.insert(0, str(KORZEN / "baza" / "wektory"))
    import buduj_etykiety_v2 as be  # noqa: E402 — ta sama reguła co etykiety v2
    return be.nazwa_aktu(tytul or "", typ or "")


def plan_qdrant(kur, grupy: list[dict], stany: dict) -> list[dict]:
    """Punkty do zmiany: jednostki o potwierdzonej treści aktu właściwego."""
    plan = []
    for g in grupy:
        st = stany.get(g["id"])
        if not st or st.get("decyzja_grupy") not in ("wysoka", "srednia-potwierdzona"):
            continue
        X, Y = st["X"], st["Y"]
        potwierdzone = {d["numer_kanon"].lower() for d in st["decyzje"]
                        if d["status"] in ("dubel", "przepiecie", "rozdzielenie")
                        and d.get("pominieta") in (None, "zaleznosci-niespojne-z-aktem-wlasciwym",
                                                  "konflikt-klucza-powolania")}
        wszystkie = {d["numer_kanon"].lower() for d in st["decyzje"]}
        punkty = punkty_aktu(X["eli"])
        if not punkty:
            continue
        kur.execute("SELECT lower(numer_kanon) FROM akty.jednostka WHERE akt_id = %s", (Y["id"],))
        numery_y = {r[0] for r in kur.fetchall()}
        nazwa = nazwa_aktu(Y["tytul"], Y["typ"])
        punkty_y = punkty_aktu(Y["eli"])
        akt_y = collections.Counter(p["payload"].get("akt") for p in punkty_y if p["payload"].get("akt"))
        akt_nowy = akt_y.most_common(1)[0][0] if akt_y else (Y["skrot"] or Y["eli"])
        etykiety_y = {p["payload"].get("etykieta"): p["id"] for p in punkty_y}
        wybor = g["wybor"]
        for p in punkty:
            pl = p["payload"]
            ozn = pl.get("oznaczenie") or ""
            numer = numer_punktu(ozn)
            if not numer:
                continue
            przyr = ozn[RE_CZLON1.match(ozn).end():].strip() if RE_CZLON1.match(ozn) else ""
            if "przyrostek" in wybor and przyr != wybor["przyrostek"]:
                continue
            if "numery" in wybor and numer not in {n.lower() for n in wybor["numery"]}:
                continue
            if g.get("qdrant_akt") and pl.get("akt") not in g["qdrant_akt"]:
                continue
            if numer in potwierdzone:
                powod = "tresc-potwierdzona"
            elif (numer not in wszystkie and numer in numery_y and g["pewnosc"] == "wysoka"
                  and "przyrostek" in wybor and g["rodzina"] == "kolizja-skrotu"):
                # Numer zbioru zlany przy ładowaniu z jednostką własną aktu (UPOL art. 1–24):
                # w bazie jednostki grupy nie ma, a punkt niesie treść aktu właściwego.
                powod = "numer-zlany-z-jednostka-wlasna"
            else:
                continue
            stara = pl.get("etykieta") or ""
            czlony = stara.split(" · ", 2)
            c1 = RE_CZLON1.match(czlony[0])
            c1 = c1.group(1) if c1 else f"art. {numer}"
            tytul = czlony[2] if len(czlony) == 3 else ""
            nowa = " · ".join(x for x in (c1, nazwa, tytul) if x)
            nowy = dict(pl, eli=Y["eli"], akt=akt_nowy, oznaczenie=f"{c1} {akt_nowy}", etykieta=nowa)
            plan.append({"grupa": g["id"], "id": p["id"], "powod": powod, "przed": pl, "po": nowy,
                         "wektor": "bez-zmian" if nowa == stara else
                                   ("skopiowany" if nowa in etykiety_y else "przeliczony"),
                         "wektor_z": etykiety_y.get(nowa)})
    return plan


def licz_wektory_onnx(wejscie: str, wyjscie: str) -> int:
    """Tryb podprocesu (środowisko wiedza): BGE-M3 ONNX, okno 128, normalizacja."""
    import numpy as np
    import onnxruntime as ort
    from transformers import AutoTokenizer
    teksty = [json.loads(x)["etykieta"] for x in Path(wejscie).read_text(encoding="utf-8").splitlines() if x.strip()]
    tok = AutoTokenizer.from_pretrained(MODEL)
    op = ort.SessionOptions()
    op.intra_op_num_threads = 4
    op.inter_op_num_threads = 1
    sesja = ort.InferenceSession(f"{MODEL}/onnx/model.onnx", op, providers=["CPUExecutionProvider"])
    wynik = np.empty((len(teksty), 1024), dtype=np.float32)
    kolejnosc = sorted(range(len(teksty)), key=lambda i: len(teksty[i]))
    for s in range(0, len(kolejnosc), 32):
        ind = kolejnosc[s:s + 32]
        paczka = tok([teksty[i] for i in ind], padding=True, truncation=True, max_length=OKNO, return_tensors="np")
        wy = sesja.run(["sentence_embedding"], {"input_ids": paczka["input_ids"],
                                               "attention_mask": paczka["attention_mask"]})[0]
        wy = wy / np.linalg.norm(wy, axis=1, keepdims=True)
        for k, i in enumerate(ind):
            wynik[i] = wy[k]
    np.save(wyjscie, wynik)
    return 0


def zastosuj_qdrant(plan: list[dict], na_sucho: bool) -> dict:
    m = {"punktow": len(plan), "wg_wektora": dict(collections.Counter(p["wektor"] for p in plan)),
         "wg_grupy": dict(collections.Counter(p["grupa"] for p in plan)),
         "wg_powodu": dict(collections.Counter(p["powod"] for p in plan))}
    ROBOCZE.mkdir(parents=True, exist_ok=True)
    with (ROBOCZE / ("etykiety-przepisy-v2-przypiecie" + ("-na-sucho" if na_sucho else "") + ".jsonl")).open(
            "w", encoding="utf-8") as f:
        for p in plan:
            f.write(json.dumps({"id": p["id"], "grupa": p["grupa"], "powod": p["powod"],
                                "eli_przed": p["przed"].get("eli"), "eli": p["po"]["eli"],
                                "etykieta_przed": p["przed"].get("etykieta"), "etykieta": p["po"]["etykieta"],
                                "akt": p["po"]["akt"], "oznaczenie": p["po"]["oznaczenie"],
                                "wektor": p["wektor"]}, ensure_ascii=False) + "\n")
    if na_sucho or not plan:
        return m
    # Kopia punktów sprzed zmiany (ładunek i wektor) — do cofnięcia.
    kopia = ROBOCZE / "qdrant-przed.jsonl"
    juz = set()
    if kopia.exists():
        juz = {json.loads(x)["id"] for x in kopia.read_text(encoding="utf-8").splitlines() if x.strip()}
    ids = [p["id"] for p in plan]
    stare = {}
    for s in range(0, len(ids), 200):
        for pt in qzapytanie(f"/collections/{KOLEKCJA}/points",
                             {"ids": ids[s:s + 200], "with_payload": True, "with_vector": True})["result"]:
            stare[pt["id"]] = pt
    with kopia.open("a", encoding="utf-8") as f:
        for i in ids:
            if i not in juz:
                f.write(json.dumps(stare[i], ensure_ascii=False) + "\n")
    wektory = {i: stare[i]["vector"] for i in ids}
    kopiowane = [p for p in plan if p["wektor"] == "skopiowany"]
    if kopiowane:
        zrodla = sorted({p["wektor_z"] for p in kopiowane})
        wz = {}
        for s in range(0, len(zrodla), 200):
            for pt in qzapytanie(f"/collections/{KOLEKCJA}/points",
                                 {"ids": zrodla[s:s + 200], "with_vector": True})["result"]:
                wz[pt["id"]] = pt["vector"]
        for p in kopiowane:
            wektory[p["id"]] = wz[p["wektor_z"]]
    liczone = [p for p in plan if p["wektor"] == "przeliczony"]
    if liczone:
        wej = ROBOCZE / "do-wektora.jsonl"
        wyj = ROBOCZE / "do-wektora.npy"
        wej.write_text("".join(json.dumps({"id": p["id"], "etykieta": p["po"]["etykieta"]}, ensure_ascii=False) + "\n"
                               for p in liczone), encoding="utf-8")
        t0 = time.time()
        subprocess.run([PY_WIEDZA, str(Path(__file__).resolve()), "--licz-wektory", str(wej), str(wyj)], check=True)
        m["sekund_liczenia_wektorow"] = round(time.time() - t0, 1)
        wynik = subprocess.run([PY_WIEDZA, "-c", "import numpy,json,sys; a=numpy.load(sys.argv[1]); "
                                "print(json.dumps(a.tolist()))", str(wyj)], check=True, capture_output=True, text=True)
        for p, w in zip(liczone, json.loads(wynik.stdout)):
            wektory[p["id"]] = w
    for s in range(0, len(plan), 100):
        paczka = [{"id": p["id"], "vector": wektory[p["id"]], "payload": p["po"]} for p in plan[s:s + 100]]
        qzapytanie(f"/collections/{KOLEKCJA}/points?wait=true", {"points": paczka}, metoda="PUT")
    # Sprawdzenie: ładunek zapisany, wektor znormalizowany.
    zle = 0
    for s in range(0, len(ids), 200):
        for pt in qzapytanie(f"/collections/{KOLEKCJA}/points",
                             {"ids": ids[s:s + 200], "with_payload": True, "with_vector": True})["result"]:
            p = next(x for x in plan if x["id"] == pt["id"])
            norma = sum(v * v for v in pt["vector"]) ** 0.5
            if pt["payload"] != p["po"] or abs(norma - 1.0) > 1e-3:
                zle += 1
    m["punktow_niezgodnych_po_zapisie"] = zle
    m["punktow_w_kolekcji"] = qzapytanie(f"/collections/{KOLEKCJA}", metoda="GET")["result"]["points_count"]
    return m


# ──────────────────────────────── sprawdzenia ────────────────────────────────

ZAPYTANIA = ["art. 135h ustawy o Policji", "art. 135h u.p.", "psy służbowe w Policji", "izby dziecka w Policji",
             "policyjna izba dziecka", "postępowanie dyscyplinarne wobec policjantów",
             "wejście w życie ustawy o Policji art. 158", "art. 158 UPol", "art. 145l upol",
             "podatek od nieruchomości stawki rada gminy", "art. 1 kkw",
             "art. 2 konstytucji demokratyczne państwo prawne",
             "art. 1 kodeksu postępowania w sprawach o wykroczenia",
             "ordynacja podatkowa art. 14b interpretacja indywidualna",
             "art. 41a ustawy o drogach publicznych nacisk osi",
             "prawo prasowe art. 100 ocena prawna uchwały NSA"]


def zapytaj_usluge(tekst: str) -> dict:
    req = urllib.request.Request(USLUGA + "/zapytanie", data=json.dumps({"tekst": tekst, "limit": 10}).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as odp:
        return json.loads(odp.read())


def liczby_kontrolne(kur) -> dict:
    """Te liczby walidator (baza/walidacja/walidacja_budowy.py) wiąże — nie mogą się rozjechać."""
    zap = {
        "powolan": "SELECT count(*) FROM orzecznictwo.powolanie",
        "orzeczen_bez_przepisu_glownego": "SELECT count(*) FROM orzecznictwo.orzeczenie WHERE przepis_glowny_id IS NULL",
        "orzeczen_zrodlo_brak": "SELECT count(*) FROM orzecznictwo.orzeczenie WHERE przepis_glowny_zrodlo = 'brak'",
        "orzeczen_bez_zrodla_przepisu": "SELECT count(*) FROM orzecznictwo.orzeczenie WHERE przepis_glowny_zrodlo IS NULL",
        "komentarzy": "SELECT count(*) FROM pismiennictwo.komentarz",
        "komentarzy_bez_jednostki": "SELECT count(*) FROM pismiennictwo.komentarz WHERE jednostka_id IS NULL",
        "linii_bez_jednostki": "SELECT count(*) FROM pismiennictwo.linia WHERE jednostka_id IS NULL",
        "jednostek": "SELECT count(*) FROM akty.jednostka",
        "brzmien": "SELECT count(*) FROM akty.brzmienie",
        "indeks_jednostka": "SELECT count(*) FROM wspolne.indeks WHERE rodzaj = 'jednostka'",
        "jednostek_bez_brzmienia": "SELECT count(*) FROM akty.jednostka j WHERE NOT EXISTS "
                                   "(SELECT 1 FROM akty.brzmienie b WHERE b.jednostka_id = j.id)",
    }
    wynik = {}
    for k, sql in zap.items():
        kur.execute(sql)
        wynik[k] = kur.fetchone()[0]
    return wynik


def osierocenia(kur) -> dict:
    zap = {
        "powolania_bez_jednostki": "SELECT count(*) FROM orzecznictwo.powolanie p LEFT JOIN akty.jednostka j "
                                   "ON j.id = p.jednostka_id WHERE j.id IS NULL",
        "przepis_glowny_bez_jednostki": "SELECT count(*) FROM orzecznictwo.orzeczenie o LEFT JOIN akty.jednostka j "
                                        "ON j.id = o.przepis_glowny_id WHERE o.przepis_glowny_id IS NOT NULL AND j.id IS NULL",
        "linie_bez_jednostki_w_bazie": "SELECT count(*) FROM pismiennictwo.linia l LEFT JOIN akty.jednostka j "
                                       "ON j.id = l.jednostka_id WHERE l.jednostka_id IS NOT NULL AND j.id IS NULL",
        "komentarze_bez_jednostki_w_bazie": "SELECT count(*) FROM pismiennictwo.komentarz k LEFT JOIN akty.jednostka j "
                                            "ON j.id = k.jednostka_id WHERE k.jednostka_id IS NOT NULL AND j.id IS NULL",
        "brzmienia_bez_jednostki": "SELECT count(*) FROM akty.brzmienie b LEFT JOIN akty.jednostka j "
                                   "ON j.id = b.jednostka_id WHERE j.id IS NULL",
        "artykul_jednostka_na_usunieta": f"SELECT count(*) FROM orzecznictwo_budowa.artykul_jednostka a "
                                         f"WHERE a.jednostka_id IN (SELECT id FROM {T('jednostka')} "
                                         f"WHERE dzialanie = 'usunieta-dubel')",
        "wpisy_rejestru_bez_jednostki": "SELECT count(*) FROM wspolne.indeks i WHERE i.rodzaj = 'jednostka' "
                                        "AND NOT EXISTS (SELECT 1 FROM akty.jednostka j WHERE j.nr = i.nr)",
        "jednostki_bez_wpisu_rejestru": "SELECT count(*) FROM akty.jednostka j WHERE NOT EXISTS "
                                        "(SELECT 1 FROM wspolne.indeks i WHERE i.nr = j.nr AND i.rodzaj = 'jednostka')",
        "adresy_niezgodne": """SELECT count(*) FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
             JOIN wspolne.indeks i ON i.nr = j.nr AND i.rodzaj = 'jednostka'
            WHERE i.adres_trwaly <> '/akty/' || a.eli || '/' || wspolne.adres_segment(j.poziom, j.numer_kanon)
              AND i.adres_trwaly <> '/akty/' || a.eli || '/' || wspolne.adres_segment(j.poziom, j.numer_kanon)
                                    || '/j-' || j.id""",
    }
    wynik = {}
    for k, sql in zap.items():
        kur.execute(sql)
        wynik[k] = kur.fetchone()[0]
    return wynik


def sprawdz(pol, grupy: list[dict], metryka: dict) -> dict:
    wynik: dict = {}
    with pol.cursor() as kur:
        kur.execute("SET statement_timeout = '20min'")
        # 1. Liczby jednostek aktów, których dotknęła naprawa.
        kur.execute("""SELECT a.eli, count(j.id) FROM akty.akt a LEFT JOIN akty.jednostka j ON j.akt_id = a.id
                        WHERE a.eli = ANY(%s) GROUP BY a.eli ORDER BY a.eli""",
                    ([g["eli_obecne"] for g in grupy] + [g["eli_wlasciwe"] for g in grupy],))
        teraz = dict(kur.fetchall())
        przed = metryka.get("jednostek_aktow_przed", {})
        wynik["jednostek_aktow"] = {e: {"przed": przed.get(e), "po": n} for e, n in teraz.items()
                                    if przed.get(e) != n or e in ("DU/1991/31", "DU/1990/179")}
        # 2. Próba 20 jednostek rozstrzygniętych — treść wobec aktu właściwego.
        kur.execute(f"""SELECT c.grupa, c.dzialanie, c.id, c.numer_kanon, c.docelowa_id, a.eli, c.tytul
                          FROM {T('jednostka')} c JOIN akty.akt a ON a.id = c.akt_id
                         WHERE c.dzialanie IN ('usunieta-dubel', 'przepieta') ORDER BY c.grupa, c.id""")
        wszystkie = kur.fetchall()
        rnd = random.Random(20260915)
        proba = rnd.sample(wszystkie, min(20, len(wszystkie)))
        grupy_po_id = {g["id"]: g for g in grupy}
        wiersze = []
        for grupa, dz, uid, numer, vid, eli_przed, tytul_u in proba:
            g = grupy_po_id[grupa]
            if dz == "usunieta-dubel":
                kur.execute(f"SELECT tekst FROM {T('brzmienie')} WHERE jednostka_id = %s AND dzialanie = 'usuniete' "
                            "ORDER BY upper(obowiazuje) DESC NULLS FIRST LIMIT 1", (uid,))
                r = kur.fetchone()
                tekst_u = r[0] if r else ""
                kur.execute("""SELECT a.eli, j.numer_kanon, j.tytul, b.tekst FROM akty.jednostka j
                                 JOIN akty.akt a ON a.id = j.akt_id JOIN akty.brzmienie b ON b.jednostka_id = j.id
                                WHERE j.id = %s""", (vid,))
                wv_rows = kur.fetchall()
                eli_teraz = wv_rows[0][0] if wv_rows else None
                tytuly = [t for t in (tytul_u, wv_rows[0][2] if wv_rows else None) if t]
                wv = [w for row in wv_rows for w in warianty(row[3], tytuly)]
                ocena = najlepsza(warianty(tekst_u, tytuly), wv)
                pasuje = eli_teraz == g["eli_wlasciwe"] and ocena >= 1.0
            else:
                kur.execute("""SELECT a.eli, b.tekst, t.tekst FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
                                 JOIN akty.brzmienie b ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
                                 LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id
                                WHERE j.id = %s LIMIT 1""", (uid,))
                r = kur.fetchone()
                eli_teraz, tekst_u, tekst_aktu = (r or (None, "", None))
                w = warianty(tekst_u or "", [])[0][:25]
                ocena = None
                if tekst_aktu:
                    wa = slowa(tekst_aktu)
                    sm = difflib.SequenceMatcher(None, w, wa, autojunk=False)
                    ocena = round(sum(x.size for x in sm.get_matching_blocks()) / max(len(w), 1), 3)
                pasuje = eli_teraz == g["eli_wlasciwe"] and (ocena is None or ocena >= 0.8)
            wiersze.append({"grupa": grupa, "dzialanie": dz, "jednostka": uid, "numer": numer,
                            "eli_przed": eli_przed, "eli_teraz": eli_teraz,
                            "ocena_tresci": None if ocena is None else round(ocena, 3),
                            "poczatek": " ".join(slowa(tekst_u)[:14]), "pasuje": pasuje})
        wynik["proba_20"] = {"pasuje": sum(1 for w in wiersze if w["pasuje"]), "z": len(wiersze), "jednostki": wiersze}
        # 3. Osierocenia i liczby wiązane walidatorem.
        wynik["osierocenia"] = osierocenia(kur)
        wynik["liczby_kontrolne_po"] = liczby_kontrolne(kur)
        pol.rollback()
    # 4. Usługa zapytań.
    przed_p = ROBOCZE / "zapytania-przed.json"
    przed = {}
    if przed_p.exists():
        przed = {z["zapytanie"]: z for z in json.loads(przed_p.read_text(encoding="utf-8"))["zapytania"]}
    zap = []
    for z in ZAPYTANIA:
        try:
            d = zapytaj_usluge(z)
        except Exception as blad:  # noqa: BLE001 — usługa bywa restartowana przez inną naprawę
            zap.append({"zapytanie": z, "blad": str(blad)})
            continue
        top = [(x.get("eli"), x.get("oznaczenie"), x.get("etykieta", "")[:90]) for x in d.get("wyniki", [])[:5]]
        pp = [(x["eli"], x["oznaczenie"]) for x in przed.get(z, {}).get("wyniki", [])[:5]]
        zap.append({"zapytanie": z, "po": top, "przed": pp})
    wynik["zapytania"] = zap
    (ROBOCZE / "zapytania-po.json").write_text(json.dumps(zap, ensure_ascii=False, indent=1), encoding="utf-8")
    return wynik


# ─────────────────────────────────── bieg ────────────────────────────────────


def zapisz_decyzje(stany: dict, na_sucho: bool) -> None:
    ROBOCZE.mkdir(parents=True, exist_ok=True)
    plik = ROBOCZE / ("decyzje" + ("-na-sucho" if na_sucho else "") + ".jsonl")
    with plik.open("w", encoding="utf-8") as f:
        for gid, st in stany.items():
            for d in st.get("decyzje", []):
                f.write(json.dumps({"grupa": gid, "eli_obecne": st.get("X", {}).get("eli"),
                                    "eli_wlasciwe": st.get("Y", {}).get("eli"), **d}, ensure_ascii=False) + "\n")


def streszczenie(st: dict) -> dict:
    return {k: v for k, v in st.items() if k not in ("decyzje", "X", "Y")} | {
        "eli_obecne": st.get("X", {}).get("eli"), "eli_wlasciwe": st.get("Y", {}).get("eli")}


def main() -> int:
    arg = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    arg.add_argument("--na-sucho", action="store_true")
    arg.add_argument("--grupa", action="append", default=[], help="identyfikator grupy (dokładny)")
    arg.add_argument("--etap", choices=("baza", "qdrant", "sprawdz", "wszystko"), default="wszystko")
    arg.add_argument("--cofnij", help="identyfikator grupy albo 'wszystkie'")
    arg.add_argument("--licz-wektory", nargs=2, metavar=("WEJ", "WYJ"), help=argparse.SUPPRESS)
    a = arg.parse_args()
    if a.licz_wektory:
        return licz_wektory_onnx(*a.licz_wektory)

    import psycopg

    grupy_wszystkie = json.loads(GRUPY.read_text(encoding="utf-8"))
    if len({g["id"] for g in grupy_wszystkie}) != len(grupy_wszystkie):
        raise SystemExit("powtórzony identyfikator grupy w konfiguracji")
    grupy = [g for g in grupy_wszystkie if not a.grupa or g["id"] in a.grupa]
    start = datetime.now(timezone.utc)
    metryka: dict = {"etap": ETAP, "skrypt": SKRYPT, "start": start.isoformat(timespec="seconds"),
                     "na_sucho": a.na_sucho, "grup_w_konfiguracji": len(grupy_wszystkie), "grup_w_biegu": len(grupy),
                     "progi": {"ratio": PROG_RATIO, "zawieranie": PROG_ZAWIERANIE,
                               "zawieranie_drugie": PROG_ZAWIERANIE_DRUGIE, "min_slow": MIN_SLOW,
                               "potwierdzenie_sredniej": PROG_POTWIERDZENIA,
                               "min_kolizji_potwierdzenia": MIN_KOLIZJI_POTWIERDZENIA}}

    pol = psycopg.connect(DSN, autocommit=False)
    kur = pol.cursor()
    kur.execute("SET lock_timeout = '30s'")
    kur.execute("SET statement_timeout = '30min'")

    if a.cofnij:
        kur.execute(DDL)
        kur.execute(f"SELECT bieg, grupa FROM {T('grupa')} WHERE stan = 'zastosowana'"
                    + ("" if a.cofnij == "wszystkie" else " AND grupa = %s") + " ORDER BY zapisano DESC",
                    () if a.cofnij == "wszystkie" else (a.cofnij,))
        for bieg, grupa in kur.fetchall():
            m = cofnij(kur, bieg, grupa)
            pisz(f"cofnięto {grupa} (bieg {bieg}): {m}")
        pol.commit()
        return 0

    metryka_poprzednia = {}
    if METRYKA.exists():
        metryka_poprzednia = json.loads(METRYKA.read_text(encoding="utf-8"))

    stany: dict = {}
    if a.etap in ("baza", "wszystko"):
        if proces_adresow_biegnie():
            raise SystemExit("ODMOWA — biegnie baza/napraw_adresy_jednostek.py; zapis do wspolne.indeks wstrzymany")
        kur.execute(DDL)
        pol.commit()
        metryka["liczby_kontrolne_przed"] = liczby_kontrolne(kur)
        kur.execute("SELECT a.eli, count(j.id) FROM akty.akt a LEFT JOIN akty.jednostka j ON j.akt_id = a.id "
                    "WHERE a.eli = ANY(%s) GROUP BY a.eli",
                    ([g["eli_obecne"] for g in grupy] + [g["eli_wlasciwe"] for g in grupy],))
        metryka["jednostek_aktow_przed"] = dict(kur.fetchall())
        pol.rollback()
        bieg = 0
        if not a.na_sucho:
            with psycopg.connect(DSN, autocommit=True) as p2:
                bieg = p2.execute("SELECT wspolne.bieg_start(%s, %s)", (ETAP, SKRYPT)).fetchone()[0]
        metryka["bieg"] = bieg
        kur.execute(f"SELECT grupa FROM {T('grupa')} WHERE stan = 'zastosowana'")
        zastosowane = {r[0] for r in kur.fetchall()}
        pol.rollback()
        razem = collections.Counter()
        for g in grupy:
            if g["id"] in zastosowane and not a.na_sucho:
                pisz(f"{g['id']}: zastosowana we wcześniejszym biegu — pomijam")
                continue
            if proces_adresow_biegnie():
                raise SystemExit("ODMOWA — w trakcie biegu ruszył baza/napraw_adresy_jednostek.py")
            t0 = time.time()
            if a.na_sucho:
                kur.execute("SAVEPOINT grupa")
            st = rozpoznaj(kur, g)
            stany[g["id"]] = st
            m = {}
            if st.get("decyzja_grupy") in ("wysoka", "srednia-potwierdzona"):
                dotkniete = [d for d in st["decyzje"] if d["status"] in ("dubel", "przepiecie", "rozdzielenie")
                             and not d.get("pominieta")]
                if dotkniete:
                    u_ids = [d["id"] for d in dotkniete]
                    v_ids = [d["v_id"] for d in dotkniete if d["v_id"]]
                    nry = [d["nr"] for d in dotkniete]
                    akty_ids = [st["Y"]["id"]] if any(d["status"] == "przepiecie" for d in dotkniete) else []
                    if a.na_sucho:
                        odc_przed = odcisk(kur, u_ids, v_ids, nry, akty_ids)
                    m = zastosuj(kur, g, st, bieg)
                    if a.na_sucho:
                        kur.execute("SAVEPOINT test_cofniecia")
                        mc = cofnij(kur, bieg, g["id"])
                        odc_po = odcisk(kur, u_ids, v_ids, nry, akty_ids)
                        m["test_cofniecia"] = "zgodny" if odc_po == odc_przed else "NIEZGODNY"
                        m["test_cofniecia_liczby"] = mc
                        kur.execute("ROLLBACK TO SAVEPOINT test_cofniecia")
                        if odc_po != odc_przed:
                            raise RuntimeError(f"ODMOWA {g['id']}: cofnięcie nie odtwarza stanu")
            st["zmiany"] = m
            kur.execute(f"INSERT INTO {T('grupa')} (bieg, grupa, stan, metryka) VALUES (%s, %s, %s, %s) "
                        "ON CONFLICT (bieg, grupa) DO UPDATE SET stan = EXCLUDED.stan, metryka = EXCLUDED.metryka",
                        (bieg, g["id"], "zastosowana" if m.get("dubli_usunietych") or m.get("przepietych")
                         or m.get("rozdzielonych") else "bez-zmian",
                         json.dumps(streszczenie(st), ensure_ascii=False, default=str)))
            if a.na_sucho:
                kur.execute("RELEASE SAVEPOINT grupa")
            else:
                pol.commit()
            for k, v in m.items():
                if isinstance(v, int):
                    razem[k] += v
            pisz(f"{g['id'][:70]} [{g['pewnosc']}] {st.get('decyzja_grupy')} jedn. {st.get('jednostek')} "
                 f"stat {st.get('stat')} zmiany {{{', '.join(f'{k}: {v}' for k, v in m.items() if not isinstance(v, dict))}}}"
                 f" ({time.time() - t0:.1f} s)")
        metryka["razem"] = dict(razem)
        metryka["liczby_kontrolne_po"] = liczby_kontrolne(kur)
        metryka["osierocenia_po"] = osierocenia(kur)
        if a.na_sucho:
            pol.rollback()
        else:
            pol.commit()
            with psycopg.connect(DSN, autocommit=True) as p2:
                p2.execute("SELECT wspolne.bieg_koniec(%s, 'ok', %s, %s, 0, %s)",
                           (bieg, sum(st.get("jednostek", 0) for st in stany.values()),
                            razem.get("dubli_usunietych", 0) + razem.get("przepietych", 0) + razem.get("rozdzielonych", 0),
                            json.dumps(metryka["razem"])))
        if not a.grupa:
            zapisz_decyzje(stany, a.na_sucho)
        metryka["grupy"] = {gid: streszczenie(st) for gid, st in stany.items()}
        metryka["pominiete_jednostki"] = dict(collections.Counter(
            f"{d['status']}:{d.get('pominieta') or ''}" for st in stany.values() for d in st.get("decyzje", [])
            if d.get("pominieta") or d["status"] in ("rozna", "mieszana", "pusta", "bez-brzmien")))
    else:
        metryka = {**metryka_poprzednia, **{k: v for k, v in metryka.items() if k in ("start",)}}

    if a.etap in ("qdrant", "wszystko"):
        if not stany:
            # Etap uruchomiony osobno — stan grup z kopii w bazie.
            for g in grupy:
                st = rozpoznaj(kur, g)
                kur.execute(f"SELECT numer_kanon, dzialanie FROM {T('jednostka')} WHERE grupa = %s "
                            "AND dzialanie IN ('usunieta-dubel', 'przepieta', 'rozdzielona')", (g["id"],))
                for numer, dz in kur.fetchall():
                    st["decyzje"].append({"numer_kanon": numer, "status": {"usunieta-dubel": "dubel",
                                          "przepieta": "przepiecie", "rozdzielona": "rozdzielenie"}[dz]})
                stany[g["id"]] = st
            pol.rollback()
        plan = plan_qdrant(kur, grupy, stany)
        pol.rollback()
        metryka["qdrant"] = zastosuj_qdrant(plan, a.na_sucho)
        pisz(f"qdrant: {metryka['qdrant']}")

    if a.etap in ("sprawdz", "wszystko") and not a.na_sucho:
        metryka["sprawdzenia"] = sprawdz(pol, grupy, metryka)
        pisz(f"sprawdzenia: próba {metryka['sprawdzenia']['proba_20']['pasuje']}/"
             f"{metryka['sprawdzenia']['proba_20']['z']}, osierocenia {metryka['sprawdzenia']['osierocenia']}")

    metryka["koniec"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if a.grupa and metryka_poprzednia:
        # Bieg na wybranych grupach nie kasuje metryki całości — dokłada się do niej.
        scalone = dict(metryka_poprzednia)
        scalone.setdefault("grupy", {}).update(metryka.get("grupy", {}))
        scalone["bieg_czesciowy"] = {"grupy": a.grupa, "koniec": metryka["koniec"],
                                     "zmiany": metryka.get("razem")}
        for klucz in ("qdrant", "sprawdzenia", "liczby_kontrolne_po", "osierocenia_po"):
            if klucz in metryka:
                scalone[klucz] = metryka[klucz]
        metryka = scalone
    cel = METRYKA_SUCHO if a.na_sucho else METRYKA
    cel.write_text(json.dumps(metryka, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    pisz(f"metryka: {cel}")
    pol.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

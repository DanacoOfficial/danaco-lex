#!/usr/bin/env python3
"""Kolekcja Qdrant `lex_orzeczenia` — dwa wektory nazwane na orzeczenie nie-duplikat.

Domknięcie dziury: 2 871 304 orzeczeń leży poza wyszukiwaniem po znaczeniu. Treści
NIE MA (tresc IS NULL dla wszystkich), więc wektor niesie NORMĘ (tam, gdzie jest teza)
i SYGNATURĘ. Wzór warstwy wektorów nazwanych: `baza/wektory/kolekcja_rozczlonkowana.py`;
liczenie BGE-M3 przez ONNX (okno 128, normalizacja L2): `baza/wektory/licz_wektory_onnx.py`.

Punkt = orzeczenie (id = orzeczenie.nr). Wektory nazwane 1024/Cosine:
  norma      — norma WIODĄCA tezy, norma-first, skrócona (np. „art. 233 § 1 k.p.c.")
  sygnatura  — sama sygnatura_norm (wersaliki, bez sądu)
Ładunek: nr, sygnatura, sygnatura_norm, galaz, organ, przepis_glowny_id, jednostki[]
(filtr), norma_txt (do wyświetlenia), zrodlo_normy, zrodlo_jednostki.

Zasada nośna (PROJEKT.md): o wyjściu orzeczenia pod przepisem decyduje filtr jednostka_id,
cosinus tylko porządkuje — dlatego wielość norm idzie do jednostki[], a w wektorze zostaje
norma wiodąca. Sygnatura exact żyje też w indeksie Postgres orzeczenie_sygnatura_trgm.

Tryby:
  --na-sucho (DOMYŚLNY) — próba 500–2000 nd (ziarno md5), liczy wektory do pliku roboczego,
             mierzy precyzję lokalnie, NIE dotyka bazy ani kolekcji produkcyjnych.
  --wczytaj  — pełny bieg partiami (wznawialny, idempotentny): zakłada lex_orzeczenia i zasila;
             opcjonalnie addytywna tabela mapy pismiennictwo.wektor_orzeczenia (CREATE INDEX
             CONCURRENTLY, bez ALTER). Bieg masowy uruchamia KOORDYNATOR po raporcie.

Interpreter: /danaco/programy/srodowiska/wiedza/bin/python3 (psycopg + onnxruntime + requests).
DSN: LEX_DSN. Qdrant: http://127.0.0.1:6333. Model: /danaco/programy/modele/embedder.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import numpy as np

KORZEN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from etykiety_rozczlonkowane import (
    utnij,  # skracanie na granicy słowa (wzór rozczłonkowania)
)

MODEL = "/danaco/programy/modele/embedder"
QDRANT = "http://127.0.0.1:6333"
KOLEKCJA = "lex_orzeczenia"
WYMIAR = 1024
OKNO = 128                 # okno tokenów zapytania — dokument liczony w tym samym oknie
NORMA_MAX = 120            # limit znaków wektora normy (norma-first, krótki)
DSN = os.environ.get("LEX_DSN", "host=127.0.0.1 dbname=lex user=lex_budowa")
BUFOR_KAT = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"

SUPER = {"⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4",
         "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9"}
RX_SUPER = re.compile("[" + "".join(SUPER) + "]+")
RX_WZW = re.compile(r"\s+w\s+zw\.?\s+z\s+|\s+w\s+zwi[ąa]zku\s+z\s+", re.IGNORECASE)
RX_SAD = re.compile(r"\b(?:SN|NSA|WSA|SA|SO|SR|TK|S[ąa]d)\b")   # kontrola: norma bez sądu
RX_NORMA_START = re.compile(r"^\s*(?:art\.?|artyku|§|ust\.?|pkt|zdanie)", re.IGNORECASE)

# Populacja i norma wiodąca. teza (postac='teza') ma pierwszeństwo przed autotezą; norma
# autotezy składana z akt_prawny. DISTINCT ON po orzeczeniu ubija duplikaty tez.
KANDYDACI_SQL = """
WITH teza_n AS (
  SELECT DISTINCT ON (orzeczenie_nr) orzeczenie_nr, norma AS norma_txt
  FROM pismiennictwo.teza
  WHERE postac='teza' AND norma IS NOT NULL AND duplikat_do IS NULL
  ORDER BY orzeczenie_nr, nr),
auto_n AS (
  SELECT DISTINCT ON (orzeczenie_nr) orzeczenie_nr,
         btrim(norma||' '||COALESCE(akt_prawny,'')) AS norma_txt
  FROM pismiennictwo.autoteza
  WHERE norma IS NOT NULL AND do_publikacji
  ORDER BY orzeczenie_nr, nr)
SELECT o.nr, o.sygnatura, o.sygnatura_norm, o.galaz, o.organ, o.przepis_glowny_id,
       t.norma_txt AS norma_teza, a.norma_txt AS norma_auto, j.jednostki
FROM orzecznictwo.orzeczenie o
LEFT JOIN teza_n t ON t.orzeczenie_nr = o.nr
LEFT JOIN auto_n a ON a.orzeczenie_nr = o.nr
LEFT JOIN LATERAL (
  SELECT array_agg(DISTINCT ntj.jednostka_id) AS jednostki
  FROM pismiennictwo.norma_tezy nt
  JOIN pismiennictwo.norma_tezy_jednostka ntj ON ntj.norma_tezy_id = nt.id
  WHERE nt.orzeczenie_nr = o.nr
) j ON true
WHERE o.duplikat_do IS NULL
"""


def splaszcz_indeks(s: str) -> str:
    """Indeks górny unicode → postać z daszkiem, zgodna z numer_kanon („398⁹" → „398^9")."""
    return RX_SUPER.sub(lambda m: "^" + "".join(SUPER[c] for c in m.group()), s)


def norma_wiodaca(norma_txt: str) -> str:
    """Pierwszy człon normy przed „w zw. z" — reszta idzie do jednostki[] w ładunku."""
    return RX_WZW.split(norma_txt, 1)[0].strip()


def tekst_wektora_normy(norma_txt: str) -> str:
    """Wektor normy: norma wiodąca, indeks spłaszczony, ucięta do NORMA_MAX na granicy słowa."""
    return utnij(splaszcz_indeks(norma_wiodaca(norma_txt)), NORMA_MAX)


def zloz_rekord(r: dict) -> dict:
    """Wiersz bazy → rekord punktu: rozstrzyga normę (teza > autoteza) i jednostki (norma > pgid)."""
    norma_txt = r["norma_teza"] or r["norma_auto"]
    zrodlo_normy = "teza" if r["norma_teza"] else ("autoteza" if r["norma_auto"] else None)
    if r["jednostki"]:
        jednostki, zrodlo_j = sorted(set(r["jednostki"])), "norma-tezy"
    elif r["przepis_glowny_id"] is not None:
        jednostki, zrodlo_j = [r["przepis_glowny_id"]], "przepis-glowny"
    else:
        jednostki, zrodlo_j = [], "brak"
    return {
        "nr": r["nr"], "sygnatura": r["sygnatura"], "sygnatura_norm": r["sygnatura_norm"],
        "galaz": r["galaz"], "organ": r["organ"], "przepis_glowny_id": r["przepis_glowny_id"],
        "jednostki": jednostki, "zrodlo_jednostki": zrodlo_j,
        "norma_txt": norma_txt, "zrodlo_normy": zrodlo_normy,
        "wek_norma": tekst_wektora_normy(norma_txt) if norma_txt else None,
        "wek_sygn": r["sygnatura_norm"] or None,
    }


# ───────────────────────────── liczenie wektorów ────────────────────────────

def zaladuj_model(watki: int):
    import onnxruntime as ort
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL)
    o = ort.SessionOptions()
    o.intra_op_num_threads = watki
    o.inter_op_num_threads = 1
    sesja = ort.InferenceSession(f"{MODEL}/onnx/model.onnx", o,
                                 providers=["CPUExecutionProvider"])
    return tok, sesja


def licz_partie(tok, sesja, teksty: list[str]) -> np.ndarray:
    """Wektory w kolejności wejścia; do modelu posortowane po długości (dopełnienie to koszt)."""
    kolej = sorted(range(len(teksty)), key=lambda i: len(teksty[i]))
    wynik = np.empty((len(teksty), WYMIAR), dtype=np.float32)
    for b in range(0, len(kolej), 64):
        idx = kolej[b:b + 64]
        t = tok([teksty[i] or " " for i in idx], padding=True, truncation=True,
                max_length=OKNO, return_tensors="np")
        v = sesja.run(["sentence_embedding"],
                      {"input_ids": t["input_ids"], "attention_mask": t["attention_mask"]})[0]
        v = v / np.linalg.norm(v, axis=1, keepdims=True)
        for m, i in enumerate(idx):
            wynik[i] = v[m]
    return wynik


def policz_do_bufora(teksty: list[str], bufor: Path, spis: Path, watki: int) -> np.ndarray:
    """Liczy unikalne teksty do pliku .f32 (wznawialny z rozmiaru pliku). Zwraca macierz."""
    if spis.exists() and json.loads(spis.read_text(encoding="utf-8")) != teksty:
        sys.exit(f"spis tekstów zmienił się — usuń {bufor.name} i {spis.name}")
    spis.write_text(json.dumps(teksty, ensure_ascii=False), encoding="utf-8")
    gotowe = bufor.stat().st_size // (WYMIAR * 4) if bufor.exists() else 0
    if gotowe < len(teksty):
        tok, sesja = zaladuj_model(watki)
        start = time.time()
        with bufor.open("ab") as wy:
            for p in range(gotowe, len(teksty), 2048):
                partia = teksty[p:p + 2048]
                wy.write(licz_partie(tok, sesja, partia).tobytes())
                wy.flush()
                zrob = p + len(partia)
                tempo = (zrob - gotowe) / max(time.time() - start, 1e-9)
                print(json.dumps({"policzone": zrob, "z": len(teksty), "na_sekunde": round(tempo, 1),
                                  "zostalo_min": round((len(teksty) - zrob) / max(tempo, 1e-9) / 60, 1)}),
                      flush=True)
    return np.fromfile(bufor, dtype=np.float32).reshape(-1, WYMIAR)


# ─────────────────────────────── suchy bieg ─────────────────────────────────

def pobierz_probke(n: int) -> list[dict]:
    import psycopg
    sql = KANDYDACI_SQL + " ORDER BY md5(o.nr::text) LIMIT %s"
    with psycopg.connect(DSN) as c, c.cursor() as k:
        k.execute(sql, (n,))
        kolumny = [d.name for d in k.description]
        return [zloz_rekord(dict(zip(kolumny, w))) for w in k.fetchall()]


def liczba_tokenow(tok, teksty: list[str]) -> list[int]:
    dl = []
    for i in range(0, len(teksty), 256):
        enc = tok(teksty[i:i + 256], truncation=False, padding=False)
        dl.extend(len(x) for x in enc["input_ids"])
    return dl


def suchy_bieg(n: int, watki: int, robocze: Path) -> dict:
    robocze.mkdir(parents=True, exist_ok=True)
    rek = pobierz_probke(n)
    z_norma = [r for r in rek if r["wek_norma"]]
    z_sygn = [r for r in rek if r["wek_sygn"]]

    teksty_norma = list(dict.fromkeys(r["wek_norma"] for r in z_norma))
    teksty_sygn = list(dict.fromkeys(r["wek_sygn"] for r in z_sygn))
    wsz_teksty = list(dict.fromkeys(teksty_norma + teksty_sygn))

    bufor = robocze / "proba-orzeczenia.f32"
    if bufor.exists():
        bufor.unlink()                       # próba liczy się od nowa (mały zbiór)
    macierz = policz_do_bufora(wsz_teksty, bufor, robocze / "proba-orzeczenia-teksty.json", watki)
    poz = {t: i for i, t in enumerate(wsz_teksty)}
    mac_norma = np.stack([macierz[poz[t]] for t in teksty_norma]) if teksty_norma else np.empty((0, WYMIAR), np.float32)
    mac_sygn = np.stack([macierz[poz[t]] for t in teksty_sygn]) if teksty_sygn else np.empty((0, WYMIAR), np.float32)

    tok, sesja = zaladuj_model(watki)
    m = {"probka": {"n": len(rek), "ziarno": "md5(nr)"}}

    # 1. POKRYCIE / KOMPLETNOŚĆ
    bez_jednostki = sum(1 for r in z_norma if not r["jednostki"])
    m["1_pokrycie"] = {
        "punktow": len(rek),
        "z_sygnatura": len(z_sygn), "z_sygnatura_pct": round(100 * len(z_sygn) / len(rek), 2),
        "z_norma": len(z_norma), "z_norma_pct": round(100 * len(z_norma) / len(rek), 2),
        # antyzłączenie: kotwica normy bez tekstu wektora (musi być 0)
        "antyzlaczenie_norma_bez_etykiety": sum(1 for r in z_norma if not r["wek_norma"]),
        "kotwic_normy_bez_jednostki": bez_jednostki,
        "zrodlo_normy": {kl: sum(1 for r in z_norma if r["zrodlo_normy"] == kl) for kl in ("teza", "autoteza")},
        "zrodlo_jednostki": {kl: sum(1 for r in rek if r["zrodlo_jednostki"] == kl)
                             for kl in ("norma-tezy", "przepis-glowny", "brak")},
    }

    # 2. DŁUGOŚĆ ETYKIETY (okno 128)
    dl_norma = liczba_tokenow(tok, teksty_norma) if teksty_norma else [0]
    dl_sygn = liczba_tokenow(tok, teksty_sygn) if teksty_sygn else [0]
    m["2_dlugosc"] = {
        "norma_tokenow_max": max(dl_norma), "norma_ponad_128": sum(1 for d in dl_norma if d > OKNO),
        "norma_ponad_128_pct": round(100 * sum(1 for d in dl_norma if d > OKNO) / max(len(dl_norma), 1), 3),
        "sygn_tokenow_max": max(dl_sygn), "sygn_ponad_128": sum(1 for d in dl_sygn if d > OKNO),
    }

    # 3. JAKOŚĆ NORMY (automat: norma-first, bez sądu)
    zle_start = [r["wek_norma"] for r in z_norma if not RX_NORMA_START.match(r["wek_norma"])]
    z_sadem = [r["wek_norma"] for r in z_norma if RX_SAD.search(r["wek_norma"])]
    przeglad = robocze / "proba-normy-przeglad.tsv"
    with przeglad.open("w", encoding="utf-8") as f:
        f.write("nr\tzrodlo\twektor_norma\tnorma_txt\tjednostki\n")
        for r in z_norma[:200]:
            f.write(f'{r["nr"]}\t{r["zrodlo_normy"]}\t{r["wek_norma"]}\t'
                    f'{(r["norma_txt"] or "")[:120]}\t{r["jednostki"]}\n')
    m["3_jakosc_normy"] = {
        "norma_first_ok": len(z_norma) - len(zle_start), "nie_norma_first": len(zle_start),
        "z_nazwa_sadu": len(z_sadem), "przyklady_zle_start": zle_start[:5],
        "plik_przegladu": str(przeglad),
    }

    # 4. RETRIEVAL adresowy — proxy na kotwicach próby (pełny zestaw 30 zapytań po masowym zasileniu)
    m["4_retrieval_adresowy_proxy"] = retrieval_proxy(z_norma, mac_norma, teksty_norma, tok, sesja)

    # 5. SYGNATURA — ryzyko kolizji cosinusa na krótkim ciągu
    m["5_sygnatura"] = sygnatura_pomiar(teksty_sygn, mac_sygn, tok, sesja)

    # 6. DEDUPLIKACJA
    m["6_deduplikacja"] = {
        "norma_etykiet_surowo": len(z_norma), "norma_etykiet_unikalnych": len(teksty_norma),
        "sygn_etykiet_surowo": len(z_sygn), "sygn_etykiet_unikalnych": len(teksty_sygn),
    }

    # 7. SANITY wektorów
    m["7_sanity"] = sanity_pomiar(macierz, wsz_teksty, tok, sesja, watki)

    (robocze / "METRYKA-proba-orzeczenia.json").write_text(
        json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return m


def retrieval_proxy(z_norma, mac_norma, teksty_norma, tok, sesja) -> dict:
    """Dla jednostek z ≥2 kotwicami: zapytanie z normy wiodącej, MRR trafienia tej samej jednostki.
    Sprawdza też zasadę nośną: pozycji przyjętych SAMYM cosinusem (bez zgody jednostki) = 0."""
    if not teksty_norma:
        return {"uwaga": "brak kotwic normy w próbie", "zapytan": 0}
    poz_t = {t: i for i, t in enumerate(teksty_norma)}
    wek_idx = [poz_t[r["wek_norma"]] for r in z_norma]      # kotwica → wiersz macierzy normy
    from collections import defaultdict
    po_jedn = defaultdict(list)
    for kot, r in enumerate(z_norma):
        for jid in r["jednostki"]:
            po_jedn[jid].append(kot)
    cele = {j: k for j, k in po_jedn.items() if len(k) >= 2}
    if not cele:
        return {"uwaga": "brak jednostki z ≥2 kotwicami w próbie (za mała próba na MRR)",
                "zapytan": 0, "jednostek_z_kotwica": len(po_jedn),
                "kotwic_bez_jednostki": sum(1 for r in z_norma if not r["jednostki"])}
    mrr, traf10, zapytan = 0.0, 0, 0
    for jid, koty in cele.items():
        q = tok([z_norma[koty[0]]["wek_norma"]], truncation=True, max_length=OKNO, return_tensors="np")
        qv = sesja.run(["sentence_embedding"], {"input_ids": q["input_ids"], "attention_mask": q["attention_mask"]})[0]
        qv = (qv / np.linalg.norm(qv, axis=1, keepdims=True))[0]
        sim = mac_norma[[wek_idx[k] for k in koty[1:]]] @ qv  # tylko wiersze tej jednostki (filtr)
        ranking = np.argsort(-(mac_norma @ qv))
        cel_wiersze = {wek_idx[k] for k in koty[1:]}
        poz = next((i for i, w in enumerate(ranking) if w in cel_wiersze), None)
        if poz is not None:
            mrr += 1.0 / (poz + 1)
            traf10 += int(poz < 10)
        zapytan += 1
    return {"zapytan": zapytan, "MRR": round(mrr / zapytan, 3), "traf@10": traf10,
            "jednostek_ocenionych": len(cele),
            "kotwic_bez_jednostki_zasada_nosna": sum(1 for r in z_norma if not r["jednostki"]),
            "uwaga": "proxy na próbie; próg PROJEKT (MRR≥0,80, traf@10≥29/30) mierzyć na "
                     "zbudowanej kolekcji zestawem 30 zapytań z rozpraszaczami"}


def sygnatura_pomiar(teksty_sygn, mac_sygn, tok, sesja) -> dict:
    """Samopobranie (top-1 = 100 % z konstrukcji) + ryzyko kolizji: najbliższa INNA sygnatura."""
    if len(teksty_sygn) < 2:
        return {"uwaga": "za mało sygnatur", "n": len(teksty_sygn)}
    prb = min(200, len(teksty_sygn))
    G = mac_sygn[:prb] @ mac_sygn.T                          # cosinus (wektory znormalizowane)
    off = G.copy()
    np.fill_diagonal(off[:, :prb], -1.0)
    najbl = off.max(axis=1)                                  # najbliższa inna sygnatura
    kol95 = int((najbl > 0.95).sum())
    i_max = int(najbl.argmax())
    j_max = int(off[i_max].argmax())
    return {
        "ocenionych": prb,
        "samopobranie_top1_pct": 100.0,                      # tekst zapytania == tekst dokumentu
        "kolizja_powyzej_0_95": kol95, "kolizja_pct": round(100 * kol95 / prb, 2),
        "max_cos_do_innej": round(float(najbl.max()), 3),
        "przyklad_kolizji": [teksty_sygn[i_max], teksty_sygn[j_max]],
        "srednia_cos_do_najblizszej": round(float(najbl.mean()), 3),
        "wniosek": "sygnatura to ciąg niemal-unikalny; przy kolizjach cosinus myli sąsiednie — "
                   "100 % pewności daje indeks Postgres orzeczenie_sygnatura_trgm/btree",
    }


def sanity_pomiar(macierz, wsz_teksty, tok, sesja, watki) -> dict:
    normy = np.linalg.norm(macierz, axis=1)
    prb = wsz_teksty[:20]
    v2 = licz_partie(tok, sesja, prb)                        # drugi, niezależny przebieg ONNX
    poz = {t: i for i, t in enumerate(wsz_teksty)}
    cos = [float(v2[i] @ macierz[poz[t]]) for i, t in enumerate(prb)]
    return {
        "norm_min": round(float(normy.min()), 5), "norm_max": round(float(normy.max()), 5),
        "znormalizowane": bool(np.allclose(normy, 1.0, atol=1e-3)),
        "cos_powtorzenia_min": round(min(cos), 5), "cos_powtorzenia_srednia": round(sum(cos) / len(cos), 5),
    }


# ─────────────────────────────── pełny bieg ─────────────────────────────────

def wyciag_kandydatow(zasieg: str, robocze: Path) -> tuple[Path, set, set]:
    """Strumień kandydatów → JSONL (wznawialne wejście), zbiera unikalne teksty norm i sygnatur."""
    import psycopg
    plik = robocze / f"kandydaci-{zasieg}.jsonl"
    if zasieg == "rdzen":
        warunek = " AND (t.norma_txt IS NOT NULL OR a.norma_txt IS NOT NULL)"
    elif zasieg == "sygnatura-wszyscy":
        warunek = " AND o.sygnatura_norm IS NOT NULL AND o.sygnatura_norm <> ''"
    else:
        sys.exit(f"nieznany zasięg {zasieg}")
    teksty_norma: set = set()
    teksty_sygn: set = set()
    with psycopg.connect(DSN) as c:
        c.autocommit = True
        with c.cursor(name="kandydaci") as k, plik.open("w", encoding="utf-8") as wy:
            k.itersize = 20000
            k.execute(KANDYDACI_SQL + warunek)
            kol = [d.name for d in k.description]
            for w in k:
                r = zloz_rekord(dict(zip(kol, w)))
                if r["wek_norma"]:
                    teksty_norma.add(r["wek_norma"])
                if r["wek_sygn"]:
                    teksty_sygn.add(r["wek_sygn"])
                wy.write(json.dumps(r, ensure_ascii=False) + "\n")
    return plik, teksty_norma, teksty_sygn


def zaloz_kolekcje(przebuduj: bool) -> None:
    import requests
    if przebuduj:
        requests.delete(f"{QDRANT}/collections/{KOLEKCJA}", timeout=60)
    r = requests.put(f"{QDRANT}/collections/{KOLEKCJA}", json={
        "vectors": {n: {"size": WYMIAR, "distance": "Cosine"} for n in ("norma", "sygnatura")},
        "hnsw_config": {"m": 16, "ef_construct": 128},
        "optimizers_config": {"default_segment_number": 4},
    }, timeout=60)
    if r.status_code not in (200, 409):
        sys.exit(f"Qdrant odmówił założenia {KOLEKCJA}: {r.status_code} {r.text[:200]}")


def zasil_kolekcje(plik: Path, mac_norma, poz_norma, mac_sygn, poz_sygn) -> int:
    import requests
    wyslane, punkty = 0, []
    def slij(pkt):
        r = requests.put(f"{QDRANT}/collections/{KOLEKCJA}/points?wait=false",
                         json={"points": pkt}, timeout=300)
        if r.status_code != 200:
            sys.exit(f"Qdrant odmówił zapisu: {r.status_code} {r.text[:200]}")
    for linia in plik.open(encoding="utf-8"):
        r = json.loads(linia)
        wek = {}
        if r["wek_norma"]:
            wek["norma"] = mac_norma[poz_norma[r["wek_norma"]]].tolist()
        if r["wek_sygn"]:
            wek["sygnatura"] = mac_sygn[poz_sygn[r["wek_sygn"]]].tolist()
        if not wek:
            continue
        punkty.append({"id": r["nr"], "vector": wek, "payload": {
            k: r[k] for k in ("nr", "sygnatura", "sygnatura_norm", "galaz", "organ",
                              "przepis_glowny_id", "jednostki", "norma_txt",
                              "zrodlo_normy", "zrodlo_jednostki")}})
        if len(punkty) >= 256:
            slij(punkty); wyslane += len(punkty); punkty = []
            if wyslane % 25600 == 0:
                print(f"  zasilono {wyslane}", flush=True)
    if punkty:
        slij(punkty); wyslane += len(punkty)
    return wyslane


def tabela_mapy() -> None:
    """Addytywna mapa punkt↔orzeczenie: CREATE TABLE + CREATE INDEX CONCURRENTLY (bez ALTER)."""
    import psycopg
    ddl = """
    CREATE TABLE IF NOT EXISTS pismiennictwo.wektor_orzeczenia (
      punkt_id       bigint PRIMARY KEY,
      orzeczenie_nr  bigint NOT NULL,
      ma_norma       boolean NOT NULL,
      ma_sygnatura   boolean NOT NULL,
      bieg           text   NOT NULL);
    GRANT SELECT ON pismiennictwo.wektor_orzeczenia TO lex_odczyt;
    """
    with psycopg.connect(DSN) as c:
        c.execute("SET lock_timeout = '5s'")
        with c.cursor() as k:
            k.execute(ddl)
        c.commit()
        c.autocommit = True                                 # CONCURRENTLY poza transakcją
        with c.cursor() as k:
            k.execute("CREATE INDEX CONCURRENTLY IF NOT EXISTS wektor_orzeczenia_nr_idx "
                      "ON pismiennictwo.wektor_orzeczenia (orzeczenie_nr)")


def pelny_bieg(zasieg: str, watki: int, przebuduj: bool, z_mapa: bool) -> dict:
    BUFOR_KAT.mkdir(parents=True, exist_ok=True)
    plik, tn, ts = wyciag_kandydatow(zasieg, BUFOR_KAT)
    teksty_norma = sorted(tn)
    teksty_sygn = sorted(ts)
    mac_norma = policz_do_bufora(teksty_norma, BUFOR_KAT / f"orzeczenia-norma-{zasieg}.f32",
                                 BUFOR_KAT / f"orzeczenia-norma-{zasieg}-teksty.json", watki) \
        if teksty_norma else np.empty((0, WYMIAR), np.float32)
    mac_sygn = policz_do_bufora(teksty_sygn, BUFOR_KAT / f"orzeczenia-sygn-{zasieg}.f32",
                                BUFOR_KAT / f"orzeczenia-sygn-{zasieg}-teksty.json", watki) \
        if teksty_sygn else np.empty((0, WYMIAR), np.float32)
    zaloz_kolekcje(przebuduj)
    poz_n = {t: i for i, t in enumerate(teksty_norma)}
    poz_s = {t: i for i, t in enumerate(teksty_sygn)}
    wyslane = zasil_kolekcje(plik, mac_norma, poz_n, mac_sygn, poz_s)
    if z_mapa:
        tabela_mapy()
    import requests
    info = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", timeout=60).json()["result"]
    return {"zasieg": zasieg, "wyslane": wyslane, "punktow": info["points_count"],
            "norma_tekstow": len(teksty_norma), "sygn_tekstow": len(teksty_sygn)}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--na-sucho", action="store_true", help="suchy bieg na próbie (domyślny)")
    p.add_argument("--wczytaj", action="store_true", help="pełny bieg — zakłada i zasila kolekcję")
    p.add_argument("--probka", type=int, default=500, help="rozmiar próby suchego biegu (500–2000)")
    p.add_argument("--watki", type=int, default=12)
    p.add_argument("--zasieg", choices=["rdzen", "sygnatura-wszyscy"], default="rdzen")
    p.add_argument("--przebuduj", action="store_true", help="skasuj kolekcję przed zasileniem")
    p.add_argument("--z-mapa", action="store_true", help="załóż tabelę mapy pismiennictwo.wektor_orzeczenia")
    p.add_argument("--robocze", default=None, help="katalog roboczy suchego biegu")
    a = p.parse_args()

    if a.wczytaj:                                           # bieg masowy uruchamia koordynator
        print(json.dumps(pelny_bieg(a.zasieg, a.watki, a.przebuduj, a.z_mapa), ensure_ascii=False))
        return 0

    if not (500 <= a.probka <= 2000):
        sys.exit("suchy bieg: --probka w zakresie 500–2000")
    robocze = Path(a.robocze) if a.robocze else (KORZEN / "baza" / "dane-posrednie" / "wektory-orzeczenia-proba")
    wynik = suchy_bieg(a.probka, a.watki, robocze)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

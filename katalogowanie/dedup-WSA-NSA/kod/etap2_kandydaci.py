#!/usr/bin/env python3
"""Etap 2 — pary kandydatów do porównania.

Użycie: etap2_kandydaci.py <katalog_przebiegu> <wycinek_wykazu.jsonl>

Dwa niezależne tory, bo każdy łapie inny rodzaj powtórzenia:

1. Grupy sprawy: ten sam organ + ta sama sygnatura znormalizowana (z wykazu). Porównujemy
   wszystkie pary w grupie — także sądy różne w zapisie, bo sąd sprawdza etap 3.
   To tor główny: zrzuty jednej sprawy z dwóch kanałów.
2. Grupy treści bez sygnatury: identyczny skrót korpusu albo zbliżony MinHash (LSH),
   w obu katalogach naraz (WSA i NSA). Łapie rekordy, którym kanał archiwum-danaco wpisał sygnaturę
   z orzeczenia cytowanego w sentencji — ich bliźniak ma inną sygnaturę w metryce.
   Do toru wchodzą tylko rekordy z korpusem co najmniej 200 znaków i treścią
   co najmniej 500 znaków: przy krótszym tekście zgodność treści nie jest dowodem
   tożsamości dokumentu (szablonowe postanowienia), a kadłubki porównujemy wyłącznie
   w obrębie tej samej sprawy, zgodnie z definicją.

LSH: 16 pasm po 8 koszy. Przy podobieństwie 0,95 szansa pominięcia pary wynosi
(1 − 0,95^8)^16 ≈ 3·10⁻⁸; przy 0,90 — 1·10⁻⁴. Kandydat z LSH przechodzi dalej, gdy
szacunek z pełnych 128 koszy wynosi co najmniej 0,80 (przy prawdziwym 0,95 odchylenie
szacunku to ok. 0,02, więc próg 0,80 jest 7 odchyleń niżej). Rozstrzyga dopiero
dokładne porównanie w etapie 3.
"""

import json
import os
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne_dup import klucz_sadu  # noqa: E402

import numpy as np  # noqa: E402

PRZEBIEG = sys.argv[1]
WYCINEK = sys.argv[2]

PASM = 16
KOSZY_W_PASMIE = 8
PROG_SZACUNKU = 0.80
MIN_KORPUS_TRESC = 200
MIN_ZNAKOW_TRESC = 500
DUZA_GRUPA = 400  # powyżej tej liczności grupy sprawy porównujemy pary wybiórczo (patrz niżej)

# Rodzaj rozstrzygnięcia. Tylko nazwy rozstrzygnięć tworzą sprzeczność; „uzasadnienie",
# „sentencja" czy brak rodzaju mówią o części dokumentu albo o braku wiedzy.
RODZAJE = {
    "wyrok": "wyrok", "wyrok sn": "wyrok",
    "postanowienie": "postanowienie", "postanowienie sn": "postanowienie",
    "zarządzenie": "zarzadzenie", "zarzadzenie": "zarzadzenie",
    "uchwała": "uchwala", "uchwala": "uchwala",
    "nakaz": "nakaz", "decyzja": "decyzja", "orzeczenie": "orzeczenie",
}


def rodzaj_klasa(r):
    if not r:
        return None
    return RODZAJE.get(str(r).strip().lower())


def main():
    t0 = time.time()
    wykaz = {}
    for w in open(WYCINEK, "rb"):
        r = json.loads(w)
        did = r.get("danaco_id")
        if did in wykaz:
            raise SystemExit(f"danaco_id powtórzony w wycinku wykazu WSA/NSA: {did}")
        wykaz[did] = (r.get("organ"), r.get("sygnatura_norm"), r.get("sad"), r.get("rodzaj"),
                      bool(r.get("data_pewna")), r.get("data_wyroku"))
    print(f"wykaz: {len(wykaz)} ({time.time() - t0:.0f} s)", flush=True)

    kat_c = f"{PRZEBIEG}/cechy"
    rdzenie = sorted(n[:-6] for n in os.listdir(kat_c) if n.endswith(".jsonl"))
    rekordy_sciezka = f"{PRZEBIEG}/rekordy.jsonl"
    idy = []
    sygnatury = []
    syg_nagl = []
    zn = []
    skroty = []
    kwalifikacja = []
    sygn_czesci = []
    licz = Counter()
    widziane = set()
    with open(rekordy_sciezka, "w", encoding="utf-8") as wr:
        for rdzen in rdzenie:
            sig = np.load(f"{PRZEBIEG}/sygnatury/{rdzen}.npy")
            sygn_czesci.append((sig & np.uint64(0xFFFFFFFF)).astype(np.uint32))
            n_w = 0
            for w in open(f"{kat_c}/{rdzen}.jsonl", "rb"):
                c = json.loads(w)
                did = c["id"]
                if did in widziane:
                    raise SystemExit(f"danaco_id powtórzony w plikach treści: {did}")
                widziane.add(did)
                wk = wykaz.get(did)
                if wk is None:
                    licz["brak_w_wykazie"] += 1
                    organ_w, syg_w, sad_w, rodzaj_w, pewna_w, data_w = c["organ"], c["syg"], c["sad_norm"], c["rodzaj"], False, c["data"]
                else:
                    organ_w, syg_w, sad_w, rodzaj_w, pewna_w, data_w = wk
                if organ_w != c["organ"]:
                    licz["organ_wykazu_inny_niz_katalog"] += 1
                if (syg_w or None) != (c["syg"] or None):
                    licz["sygnatura_wykazu_inna_niz_tresci"] += 1
                rek = {
                    "i": len(idy), "id": did, "lexid": c.get("lexid"), "organ": c["organ"],
                    "plik": c["plik"], "nr": c["nr"], "rdzen": rdzen, "off": c["off"], "dl": c["dl"],
                    "zrodlo": c["zrodlo"], "syg": syg_w, "syg_nagl": c["syg_nagl"],
                    "sadk": klucz_sadu(sad_w), "sad": sad_w, "sad_nagl": c["sad_nagl"], "sad_tresc": c["sad_tresc"], "rodzaj": rodzaj_klasa(rodzaj_w),
                    "rodzaj_surowy": rodzaj_w, "data": data_w, "pewna": pewna_w, "od": c["od"],
                    "zn": c["zn"], "n": c["n"], "h": c["h"], "moj": c["moj"], "fmt": c["fmt"],
                    "tezy_n": c["tezy_n"], "teza": c["teza"], "tp": c["tp"],
                }
                wr.write(json.dumps(rek, ensure_ascii=False) + "\n")
                idy.append(did)
                sygnatury.append(syg_w)
                syg_nagl.append(c["syg_nagl"])
                zn.append(c["zn"])
                skroty.append(c["h"])
                kwalifikacja.append(c["n"] >= MIN_KORPUS_TRESC and c["zn"] >= MIN_ZNAKOW_TRESC)
                n_w += 1
            if n_w != len(sig):
                raise SystemExit(f"{rdzen}: {n_w} rekordów, a sygnatur {len(sig)}")
    brak_tresci = len(set(wykaz) - widziane)
    N = len(idy)
    print(f"rekordów: {N}; w wykazie bez treści: {brak_tresci}; {dict(licz)} ({time.time() - t0:.0f} s)", flush=True)
    sig = np.concatenate(sygn_czesci)
    del sygn_czesci
    kwalifikacja = np.array(kwalifikacja, dtype=bool)

    pary = []  # krotki (i, j, tor)

    # ---- tor 1: grupy sprawy ----
    # Klucz grupy to sygnatura z nagłówka własnej treści, gdy jest, a obok niej sygnatura
    # z metryki (rekord może wejść do dwóch grup). Powód: kanał archiwum-danaco wpisał
    # części rekordów do metryki sygnaturę obcą (np. 367912: metryka „II OZ 816/07",
    # nagłówek „II SA/Bd 528/07"). Organu w kluczu NIE ma: część orzeczeń NSA sprzed
    # 2004 r. leży w katalogu WSA, więc para NSA↔WSA musi mieć szansę się spotkać;
    # sąd rozstrzyga etap 3 po nazwie z treści.
    grupy = defaultdict(list)
    for i in range(N):
        klucze_grupy = {k for k in (syg_nagl[i], sygnatury[i]) if k}
        for k in klucze_grupy:
            grupy[k].append(i)
    rozklad = Counter()
    duze = []
    for s, czl in grupy.items():
        m = len(czl)
        rozklad[min(m, 20)] += 1
        if m < 2:
            continue
        if m > DUZA_GRUPA:
            duze.append((s, m))
            # W bardzo licznej grupie jednej sygnatury porównujemy pary o szacunku
            # podobieństwa ≥ 0,5 oraz każdą parę z kadłubkiem (kadłubek może być zawarty
            # w pełnej treści, czego szacunek podobieństwa nie pokaże).
            a = np.array(czl)
            s_g = sig[a]
            kad = np.array([zn[i] < 500 for i in czl])
            for x in range(m):
                zg = (s_g[x + 1:] == s_g[x]).mean(axis=1)
                wyb = (zg >= 0.5) | kad[x + 1:] | kad[x]
                for y in np.nonzero(wyb)[0]:
                    pary.append((int(a[x]), int(a[x + 1 + y]), 1))
            continue
        for x in range(m):
            for y in range(x + 1, m):
                pary.append((czl[x], czl[y], 1))
    print(f"tor 1: grup {sum(1 for v in grupy.values() if len(v) > 1)}, par {len(pary)}; "
          f"duże grupy: {duze[:20]} ({time.time() - t0:.0f} s)", flush=True)
    del grupy

    def sygnatury_rekordu(i):
        return {k for k in (syg_nagl[i], sygnatury[i]) if k}

    # ---- tor 2a: identyczny skrót bez względu na sygnaturę i katalog ----
    klasy = defaultdict(list)
    for i in np.nonzero(kwalifikacja)[0].tolist():
        klasy[skroty[i]].append(i)
    reprezentanci = []
    rozmiary_klas = Counter()
    pary2 = []
    for czl in klasy.values():
        reprezentanci.append(czl[0])
        rozmiary_klas[min(len(czl), 50)] += 1
        if len(czl) > 1:
            for x in range(len(czl)):
                for y in range(x + 1, len(czl)):
                    if not (sygnatury_rekordu(czl[x]) & sygnatury_rekordu(czl[y])):
                        pary2.append((czl[x], czl[y], 2))
    print(f"tor 2a: klas skrótu {len(klasy)}, par bez wspólnej sygnatury {len(pary2)}; "
          f"rozkład klas {sorted(rozmiary_klas.items())} ({time.time() - t0:.0f} s)", flush=True)

    # ---- tor 2b: LSH na reprezentantach klas ----
    rep = np.array(reprezentanci, dtype=np.int64)
    s_rep = sig[rep].astype(np.uint64)
    mnoz = np.uint64(0x9E3779B97F4A7C15)
    czesci_kand = []
    rozmiary_kubelkow = Counter()
    with np.errstate(over="ignore"):
        for b in range(PASM):
            k = np.zeros(len(rep), dtype=np.uint64)
            for j in range(KOSZY_W_PASMIE):
                k = (k * mnoz) ^ s_rep[:, b * KOSZY_W_PASMIE + j]
            kol = np.argsort(k, kind="stable")
            ks = k[kol]
            granice = np.nonzero(np.diff(ks))[0] + 1
            poczatki = np.concatenate(([0], granice))
            konce = np.concatenate((granice, [len(ks)]))
            dl = konce - poczatki
            for m_val, cnt in zip(*np.unique(dl[dl >= 2], return_counts=True)):
                rozmiary_kubelkow[min(int(m_val), 1000)] += int(cnt)
            # kubełki małe (do 50): wszystkie pary wektorowo
            for m_val in np.unique(dl[(dl >= 2) & (dl <= 50)]).tolist():
                p = poczatki[dl == m_val]
                xs, ys = np.triu_indices(m_val, 1)
                a = kol[p[:, None] + xs[None, :]].ravel()
                c = kol[p[:, None] + ys[None, :]].ravel()
                czesci_kand.append(np.stack([np.minimum(a, c), np.maximum(a, c)], axis=1))
            # kubełki duże: pętla z filtrem szacunku, żeby nie tworzyć milionów par
            for p, q in zip(poczatki[dl > 50].tolist(), konce[dl > 50].tolist()):
                czl = kol[p:q]
                sg = s_rep[czl]
                for x in range(len(czl) - 1):
                    zg = (sg[x + 1:] == sg[x]).mean(axis=1)
                    ys = np.nonzero(zg >= PROG_SZACUNKU)[0]
                    if len(ys):
                        a = np.full(len(ys), czl[x])
                        c = czl[x + 1 + ys]
                        czesci_kand.append(np.stack([np.minimum(a, c), np.maximum(a, c)], axis=1))
            print(f"  pasmo {b}: części {len(czesci_kand)} ({time.time() - t0:.0f} s)", flush=True)
    kandydaci = np.unique(np.concatenate(czesci_kand), axis=0) if czesci_kand else np.zeros((0, 2), dtype=np.int64)
    del czesci_kand
    # filtr szacunku z pełnych 128 koszy, blokami
    zostaw = np.zeros(len(kandydaci), dtype=bool)
    for p in range(0, len(kandydaci), 1_000_000):
        blok = kandydaci[p:p + 1_000_000]
        zostaw[p:p + len(blok)] = (s_rep[blok[:, 0]] == s_rep[blok[:, 1]]).mean(axis=1) >= PROG_SZACUNKU
    print(f"tor 2b: par reprezentantów z LSH {len(kandydaci)}, po filtrze szacunku {int(zostaw.sum())} "
          f"({time.time() - t0:.0f} s)", flush=True)
    kandydaci = kandydaci[zostaw]
    # rozwinięcie reprezentantów na członków klas
    klasa_rep = {czl[0]: czl for czl in klasy.values()}
    for ra, rb in kandydaci.tolist():
        for i in klasa_rep[int(rep[ra])]:
            for j in klasa_rep[int(rep[rb])]:
                if not (sygnatury_rekordu(i) & sygnatury_rekordu(j)):
                    pary2.append((i, j, 3))
    print(f"tor 2b: par rekordów łącznie w torze 2: {len(pary2)}; "
          f"kubełki (największe) {sorted(rozmiary_kubelkow.items())[-10:]} ({time.time() - t0:.0f} s)", flush=True)

    wszystkie = np.array(pary + pary2, dtype=np.int64).reshape(-1, 3)
    lo = np.minimum(wszystkie[:, 0], wszystkie[:, 1])
    hi = np.maximum(wszystkie[:, 0], wszystkie[:, 1])
    wszystkie = np.stack([lo, hi, wszystkie[:, 2]], axis=1)
    # para z toru 1 ma pierwszeństwo oznaczenia (ta sama sprawa)
    kol = np.lexsort((wszystkie[:, 2], wszystkie[:, 1], wszystkie[:, 0]))
    wszystkie = wszystkie[kol]
    pierwsze = np.ones(len(wszystkie), dtype=bool)
    pierwsze[1:] = (np.diff(wszystkie[:, 0]) != 0) | (np.diff(wszystkie[:, 1]) != 0)
    wszystkie = wszystkie[pierwsze]
    np.save(f"{PRZEBIEG}/pary-kandydaci.npy", wszystkie)
    podsum = {
        "rekordow": N, "w_wykazie_bez_tresci": brak_tresci, "liczniki": dict(licz),
        "rozklad_grup_sprawy": dict(sorted(rozklad.items())),
        "duze_grupy": duze, "par_kandydatow": int(len(wszystkie)),
        "par_wedlug_toru": {int(k): int(v) for k, v in zip(*np.unique(wszystkie[:, 2], return_counts=True))},
        "klas_skrotu": len(klasy), "par_reprezentantow_lsh": int(len(kandydaci)),
        "rozmiary_kubelkow_lsh": {int(k): int(v) for k, v in sorted(rozmiary_kubelkow.items())},
    }
    with open(f"{PRZEBIEG}/etap2-podsumowanie.json", "w", encoding="utf-8") as f:
        json.dump(podsum, f, ensure_ascii=False, indent=1)
    print(json.dumps(podsum, ensure_ascii=False)[:3000], flush=True)


if __name__ == "__main__":
    main()

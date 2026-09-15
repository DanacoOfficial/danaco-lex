#!/usr/bin/env python3
"""Etap 4 — wybór wersji czystszej, plan scalenia i mapa przepięć.

Użycie: etap4_wybor_i_scalenie.py <katalog_przebiegu> <wycinek_wykazu.jsonl> <katalog_wyniku>
        [plik_par_wykluczonych.txt]

1. Graf par uznanych za duplikat (etap 3). W każdej spójnej składowej wybieramy rekord
   najlepszy według jakości i usuwamy WYŁĄCZNIE jego bezpośrednich bliźniaków
   (para spełniająca definicję wprost). Pozostałych członków składowej rozpatrujemy
   w kolejnej rundzie. Powód: podobieństwo nie jest przechodnie — A≈B i B≈C nie daje
   A≈C, więc usunięcie C „przez B" mogłoby usunąć rekord, który z ocalałym duplikatem
   nie jest. Każdy usunięty ma w mapie ocalałego, z którym para spełnia definicję.
2. Jakość (kolejność Operatora, porównanie leksykograficzne): pełna treść przed
   kadłubkiem; brak wad kodowania; własny nagłówek z sygnaturą i datą; data zgodna
   z treścią; dłuższy korpus właściwy. Remis: niższy danaco_id (stały wynik przy
   powtórzeniu biegu). Kanał pobrania nie jest kryterium.
3. Nic nie gubimy: ocalały przejmuje z usuniętych tezę, datę potwierdzoną treścią,
   konkretny sąd zamiast rodzajowego, wydział i gałąź — a identyfikatory usuniętych
   (danaco_id, id z lex.db, odnośniki źródłowe) zapisuje w polu `duplikaty_scalone`.
"""

import json
import multiprocessing as mp
import os
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import normalizacja as N  # noqa: E402
from wspolne_dup import KATALOG_ORZ, MAX_PROCESOW, wiersze_zst  # noqa: E402

PRZEBIEG = sys.argv[1]
WYCINEK = sys.argv[2]
WYNIK = sys.argv[3]
WYKLUCZONE = sys.argv[4] if len(sys.argv) > 4 else None

WADY_DATY = {"data-rozna-od-tresci", "data-podwazona-dwoma-odczytami", "brak-daty-w-metryce"}
WADY_SADU = {"sad-rodzajowy-bez-jednostki", "sad-bez-dopasowania-do-rejestru", "nazwa-sadu-z-drogi-zapasowej"}
KRYTERIA = ("pelna-tresc-wobec-kadlubka", "brak-wad-kodowania", "wlasny-naglowek-z-sygnatura-i-data",
            "data-zgodna-z-trescia", "dluzszy-korpus-wlasciwy")


def data_wydania(od):
    for s in ("kotwica", "zrzut", "portal"):
        if od.get(s):
            return od[s]
    return None


def jakosc(r, w):
    return (
        r["zn"] >= 500,
        r["moj"] == 0 and "uszkodzone-kodowanie" not in (w.get("wady") or []),
        bool(r["syg_nagl"]) and bool(data_wydania(r["od"])),
        bool(w.get("data_pewna")),
        r["n"],
        -r["id"],
    )


def powod_wyboru(js, jr):
    for k, (a, b) in enumerate(zip(js, jr)):
        if a != b:
            return KRYTERIA[k] if k < len(KRYTERIA) else "rowna-jakosc-nizszy-identyfikator"
    return "rowna-jakosc-nizszy-identyfikator"


def wyciagnij(zadanie):
    """Pola treści potrzebne do scalenia, dla wskazanych numerów wierszy pliku."""
    plik, numery = zadanie
    numery = set(numery)
    wynik = {}
    for nr, w in enumerate(wiersze_zst(f"{KATALOG_ORZ}/{plik}")):
        if nr not in numery:
            continue
        d = json.loads(w)
        _, tezy, _ = N.wydziel_korpus(d.get("tekst") or "")
        wynik[d["danaco_id"]] = {
            "danaco_id": d["danaco_id"], "id": d.get("id"), "zrodlo": d.get("zrodlo"),
            "zrodlo_ref": d.get("zrodlo_ref"), "lexlege_id": d.get("lexlege_id"),
            "sciezka": d.get("sciezka"), "hash": d.get("hash"), "plik": plik, "nr": nr,
            "teza": d.get("teza"), "teza_pochodna": d.get("teza_pochodna"), "tezy_sekcja": tezy,
            "sad": d.get("sad"), "sad_norm": d.get("sad_norm"), "data_wyroku": d.get("data_wyroku"),
            "duplikat_danaco_id": d.get("duplikat_danaco_id"),
        }
    return wynik


def main():
    t0 = time.time()
    os.makedirs(WYNIK, exist_ok=True)
    wykluczone = set()
    if WYKLUCZONE:
        for w in open(WYKLUCZONE):
            if w.strip() and not w.startswith("#"):
                a, b = w.split()[:2]
                wykluczone.add((min(int(a), int(b)), max(int(a), int(b))))

    krawedzie = defaultdict(set)
    para_info = {}
    licz = Counter()
    for w in open(f"{PRZEBIEG}/pary.jsonl", "rb"):
        p = json.loads(w)
        if not p["duplikat"]:
            continue
        a, b = p["a"], p["b"]
        if (min(a, b), max(a, b)) in wykluczone:
            licz["par_wykluczonych_po_probie"] += 1
            continue
        krawedzie[a].add(b)
        krawedzie[b].add(a)
        para_info[(min(a, b), max(a, b))] = {"tresc": p["tresc"], "j": p.get("j"), "tor": p["tor"]}
    print(f"par duplikatów: {len(para_info)}, rekordów w parach: {len(krawedzie)} ({time.time() - t0:.0f} s)", flush=True)

    rekordy = {}
    for w in open(f"{PRZEBIEG}/rekordy.jsonl", "rb"):
        r = json.loads(w)
        if r["id"] in krawedzie:
            rekordy[r["id"]] = r
    wykaz = {}
    for w in open(WYCINEK, "rb"):
        r = json.loads(w)
        if r["danaco_id"] in krawedzie:
            wykaz[r["danaco_id"]] = r

    # ---- składowe i rundy wyboru ----
    odwiedzone = set()
    usuniety_do = {}
    powod = {}
    ocalale = set()
    rundy = Counter()
    rozmiary = Counter()
    for start in krawedzie:
        if start in odwiedzone:
            continue
        skladowa = []
        stos = [start]
        odwiedzone.add(start)
        while stos:
            x = stos.pop()
            skladowa.append(x)
            for y in krawedzie[x]:
                if y not in odwiedzone:
                    odwiedzone.add(y)
                    stos.append(y)
        rozmiary[min(len(skladowa), 10)] += 1
        reszta = set(skladowa)
        runda = 0
        while True:
            z_krawedzia = [x for x in reszta if krawedzie[x] & reszta]
            if not z_krawedzia:
                break
            runda += 1
            s = max(z_krawedzia, key=lambda x: jakosc(rekordy[x], wykaz.get(x, {})))
            js = jakosc(rekordy[s], wykaz.get(s, {}))
            ocalale.add(s)
            for r in krawedzie[s] & reszta:
                usuniety_do[r] = s
                powod[r] = powod_wyboru(js, jakosc(rekordy[r], wykaz.get(r, {})))
                reszta.discard(r)
            reszta.discard(s)
        rundy[runda] += 1
    ocalale -= set(usuniety_do)  # ocalały nigdy nie jest usunięty (kontrola niżej)
    assert not (set(usuniety_do.values()) & set(usuniety_do)), "ocalały wskazany jako usunięty"
    print(f"usuniętych: {len(usuniety_do)}, ocalałych przyjmujących: {len(set(usuniety_do.values()))}; "
          f"rundy {dict(rundy)}, składowe {dict(sorted(rozmiary.items()))} ({time.time() - t0:.0f} s)", flush=True)

    # ---- wyciągnięcie pól treści ----
    potrzebne = defaultdict(list)
    for did in set(usuniety_do) | set(usuniety_do.values()):
        r = rekordy[did]
        potrzebne[r["plik"]].append(r["nr"])
    tresc = {}
    with mp.Pool(MAX_PROCESOW) as pula:
        zad = sorted(potrzebne.items(), key=lambda z: -os.path.getsize(f"{KATALOG_ORZ}/{z[0]}"))
        for czesc in pula.imap_unordered(wyciagnij, zad):
            tresc.update(czesc)
    print(f"wyciągnięto pól treści: {len(tresc)} ({time.time() - t0:.0f} s)", flush=True)

    # ---- plan scalenia ----
    grupy = defaultdict(list)
    for r, s in usuniety_do.items():
        grupy[s].append(r)
    with open(f"{WYNIK}/mapa-przepiec.jsonl", "w", encoding="utf-8") as wm, \
            open(f"{PRZEBIEG}/plan-scalenia.jsonl", "w", encoding="utf-8") as wp:
        for s, usuniete in grupy.items():
            usuniete.sort(key=lambda x: jakosc(rekordy[x], wykaz.get(x, {})), reverse=True)
            S, WS, TS = rekordy[s], wykaz[s], tresc[s]
            zm_tresc, zm_wykaz, przejete = {}, {}, {}
            wady = list(WS.get("wady") or [])

            # teza
            tezy_s = {N.klucz_tresci(t) for t in (TS["teza"], TS["tezy_sekcja"]) if t and t.strip()}
            kandydaci = []
            for r in usuniete:
                T = tresc[r]
                if T["teza"] and T["teza"].strip():
                    kandydaci.append((1 if T["teza_pochodna"] else 0, r, T["teza"], T["teza_pochodna"], "pole-teza"))
                if T["tezy_sekcja"] and T["tezy_sekcja"].strip():
                    kandydaci.append((0, r, T["tezy_sekcja"], 0, "sekcja-Tezy-w-tresci"))
            kandydaci.sort(key=lambda k: k[0])
            teza_nowa, tp_nowa = TS["teza"], TS["teza_pochodna"]
            dodatkowe = []
            for pochodna, r, tekst_tezy, tp, zrodlo in kandydaci:
                k = N.klucz_tresci(tekst_tezy)
                if k in tezy_s:
                    continue
                tezy_s.add(k)
                if not (teza_nowa and teza_nowa.strip()):
                    teza_nowa, tp_nowa = tekst_tezy, tp
                    przejete["teza"] = {"z": r, "zrodlo": zrodlo}
                elif tp_nowa and not pochodna and "teza" not in przejete:
                    # ocalały ma tylko tezę pochodną (akapit uzasadnienia), usunięty — prawdziwą:
                    # prawdziwa trafia do pola, pochodna nie ginie, tylko schodzi do dodatkowych
                    dodatkowe.append({"z_danaco_id": s, "teza": teza_nowa, "teza_pochodna": tp_nowa, "zrodlo": "pole-teza"})
                    teza_nowa, tp_nowa = tekst_tezy, tp
                    przejete["teza"] = {"z": r, "zrodlo": zrodlo, "zastapila_pochodna": True}
                else:
                    dodatkowe.append({"z_danaco_id": r, "teza": tekst_tezy, "teza_pochodna": tp, "zrodlo": zrodlo})
            if teza_nowa != TS["teza"]:
                zm_tresc["teza"] = teza_nowa
                zm_tresc["teza_pochodna"] = tp_nowa
            if dodatkowe:
                zm_tresc["tezy_dodatkowe"] = dodatkowe
                przejete.setdefault("tezy_dodatkowe", len(dodatkowe))
            if bool(teza_nowa and teza_nowa.strip()) != bool(WS.get("ma_teze")):
                zm_wykaz["ma_teze"] = bool(teza_nowa and teza_nowa.strip())

            # data potwierdzona treścią
            if not WS.get("data_pewna"):
                wlasna = data_wydania(S["od"]) or S["od"].get("rozpoznanie")
                for r in usuniete:
                    W = wykaz[r]
                    if W.get("data_pewna") and W.get("data_wyroku"):
                        if wlasna and wlasna != W["data_wyroku"]:
                            licz["data_nieprzejeta_sprzeczna_z_trescia_ocalalego"] += 1
                            continue
                        przejete["data_wyroku"] = {"z": r, "bylo": WS.get("data_wyroku"), "jest": W["data_wyroku"]}
                        zm_wykaz["data_wyroku"] = W["data_wyroku"]
                        zm_wykaz["data_pewna"] = True
                        zm_wykaz["powod_oceny_daty"] = "potwierdzona-trescia-przejeta-z-duplikatu"
                        wady = [x for x in wady if x not in WADY_DATY]
                        if TS["data_wyroku"] != W["data_wyroku"]:
                            zm_tresc["data_wyroku"] = W["data_wyroku"]
                        break

            # sąd konkretny zamiast rodzajowego
            ks = N.sad_kanoniczny(WS.get("sad"))
            if ks in (None, "WSA:?"):
                rodzina = "WSA:" if S["organ"] == "WSA" else "NSA"
                for r in usuniete:
                    W = wykaz[r]
                    kr = N.sad_kanoniczny(W.get("sad"))
                    if kr in (None, "WSA:?"):
                        continue
                    if not kr.startswith(rodzina):
                        licz["sad_konkretny_innego_organu_nieprzejety"] += 1
                        przejete.setdefault("sad_nieprzejety_inny_organ", {"z": r, "sad": W.get("sad")})
                        continue
                    przejete["sad"] = {"z": r, "bylo": WS.get("sad"), "jest": W.get("sad")}
                    zm_wykaz["sad"] = W.get("sad")
                    zm_wykaz["jednostka_id"] = W.get("jednostka_id")
                    zm_wykaz["metoda_nazwy_sadu"] = W.get("metoda_nazwy_sadu")
                    wady = [x for x in wady if x not in WADY_SADU] + [x for x in (W.get("wady") or []) if x in WADY_SADU]
                    sad_tresci = tresc[r]["sad_norm"] if N.sad_kanoniczny(tresc[r]["sad_norm"]) == kr else W.get("sad")
                    if TS["sad_norm"] != sad_tresci:
                        zm_tresc["sad_norm"] = sad_tresci
                    break

            # wydział
            if not WS.get("wydzial"):
                for r in usuniete:
                    if wykaz[r].get("wydzial"):
                        przejete["wydzial"] = {"z": r, "jest": wykaz[r]["wydzial"]}
                        zm_wykaz["wydzial"] = wykaz[r]["wydzial"]
                        zm_wykaz["powod_braku_wydzialu"] = None
                        break

            # gałąź
            if not WS.get("galaz"):
                for r in usuniete:
                    W = wykaz[r]
                    if W.get("galaz"):
                        przejete["galaz"] = {"z": r, "jest": W["galaz"]}
                        zm_wykaz["galaz"] = W["galaz"]
                        zm_wykaz["zrodlo_przypisania_galezi"] = W.get("zrodlo_przypisania_galezi")
                        if not WS.get("kod_repertorium") and W.get("kod_repertorium"):
                            zm_wykaz["kod_repertorium"] = W["kod_repertorium"]
                        wady = [x for x in wady if x != "brak-galezi"]
                        break

            if wady != list(WS.get("wady") or []):
                zm_wykaz["wady"] = wady
            # Klucze zagnieżdżone mają nazwy inne niż pola rekordu („danaco_id_scalonego",
            # „id_scalonego"): czytnik szukający w surowym wierszu napisu `"danaco_id": `
            # nie może trafić na identyfikator rekordu usuniętego zamiast własnego.
            scalone = [{"danaco_id_scalonego": tresc[r]["danaco_id"], "id_scalonego": tresc[r]["id"],
                        **{k: tresc[r][k] for k in ("zrodlo", "zrodlo_ref", "lexlege_id", "sciezka", "hash", "plik")}}
                       for r in usuniete]
            zm_tresc["duplikaty_scalone"] = scalone
            zm_wykaz["duplikaty_scalone"] = [r for r in usuniete]
            if przejete:
                zm_tresc["przejete_z_duplikatow"] = przejete
                zm_wykaz["przejete_z_duplikatow"] = przejete
                for k in przejete:
                    licz[f"przejete|{k}"] += 1
            wp.write(json.dumps({"danaco_id": s, "plik": S["plik"], "nr": S["nr"],
                                 "tresc": zm_tresc, "wykaz": zm_wykaz}, ensure_ascii=False) + "\n")
            for r in usuniete:
                R = rekordy[r]
                klucz_pary = (min(r, s), max(r, s))
                wm.write(json.dumps({
                    "danaco_id_usuniety": r, "id_usuniety": tresc[r]["id"],
                    "danaco_id_ocalaly": s, "id_ocalaly": TS["id"],
                    "organ_usuniety": R["organ"], "organ_ocalaly": S["organ"],
                    "plik_usuniety": R["plik"], "plik_ocalaly": S["plik"],
                    "zrodlo_usuniety": R["zrodlo"], "zrodlo_ocalaly": S["zrodlo"],
                    "sygnatura_usuniety": R["syg"], "sygnatura_ocalaly": S["syg"],
                    "powod_wyboru_ocalalego": powod[r],
                    "podstawa_duplikatu": para_info[klucz_pary],
                }, ensure_ascii=False) + "\n")
                licz[f"usuniety|{R['organ']}|{R['zrodlo']}"] += 1
                licz[f"powod|{powod[r]}"] += 1
                licz[f"para_kanalow|{R['zrodlo']}->{S['zrodlo']}"] += 1
                licz[f"podstawa|{para_info[klucz_pary]['tresc']}"] += 1
    with open(f"{PRZEBIEG}/usuniete-id.txt", "w") as f:
        for r in sorted(usuniety_do):
            f.write(f"{r}\n")
    podsum = {"usunietych": len(usuniety_do), "ocalalych_przyjmujacych": len(grupy),
              "rundy": dict(rundy), "skladowe": dict(sorted(rozmiary.items())), "liczniki": dict(sorted(licz.items()))}
    with open(f"{PRZEBIEG}/etap4-podsumowanie.json", "w", encoding="utf-8") as f:
        json.dump(podsum, f, ensure_ascii=False, indent=1)
    print(json.dumps(podsum, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

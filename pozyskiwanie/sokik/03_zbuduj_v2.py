#!/usr/bin/env python3
"""Etap 4: nowa tablica powiazan klauzula -> wyrok (v2).

Sklada wynik z warstw dopasowania po sygnaturze SOKiK znormalizowanej:
  korpus               -> sygnatura jest w orzeczenia-wykaz-v4 (korpus-trafienia.jsonl)
  korpus-normalizacja  -> sygnatura AmC odzyskana z korpusu dopiero po rozbiorze
                          kanonicznym (rok dwucyfrowy, zera wiodace, literowka numeru)
  korpus-apelacja      -> klauzula niesie sygnature apelacyjna (VI ACa / VII ACa /
                          VII AGa) i wyrok SA lezy w korpusie; etap 1 tego nie widzial,
                          bo filtrowal korpus bajtowo po `XVII`
  korpus-apelacja-luzne-> jak wyzej, ale czlon wydzialu w zrodle jest bledny albo go
                          brak; przyjete tylko przy zgodnej dacie i SA w Warszawie
  pobrane-portal       -> pobrane z Portalu Orzeczen (metadane/<klucz>.json, status ok)
  pobrane-uokik        -> pobrane ze strony szczegolow rejestru UOKiK (status ok-uokik)
  brak                 -> nadal bez wyroku

NIE nadpisuje starej tablicy klauzula_orzeczenia.0001.jsonl.zst. Tworzy nowy plik.
Idempotentny i wznawialny: mozna uruchamiac wielokrotnie w trakcie pobierania.

Wyjscie:
  zrodla/90-poza-baza/klauzule/klauzula_orzeczenia-v2.jsonl     (po jednym wierszu na klauzule)
  zrodla/90-poza-baza/klauzule/METRYKA-klauzula_orzeczenia-v2.json
  katalogowanie/pobieranie-sokik/nadal-brak.jsonl              (unikalne sygnatury nadal bez wyroku)
"""
import io
import json
import os
import re
import subprocess
from collections import defaultdict

ROOT = "/danaco/projekty/danaco-lex"
KLAUZULE = f"{ROOT}/zrodla/90-poza-baza/klauzule/klauzule_niedozwolone.0001.jsonl.zst"
TRAFIENIA = f"{ROOT}/katalogowanie/pobieranie-sokik/korpus-trafienia.jsonl"
META = f"{ROOT}/zrodla/03-orzecznictwo/sokik-klauzule/metadane"
OUT = f"{ROOT}/zrodla/90-poza-baza/klauzule/klauzula_orzeczenia-v2.jsonl"
METRYKA = f"{ROOT}/zrodla/90-poza-baza/klauzule/METRYKA-klauzula_orzeczenia-v2.json"
NADAL_BRAK = f"{ROOT}/katalogowanie/pobieranie-sokik/nadal-brak.jsonl"
ZWERYFIKOWANE = f"{ROOT}/katalogowanie/pobieranie-sokik/dopasowania-v3-zweryfikowane.jsonl"

# im wyzej, tym lepsze zrodlo wyroku dla tej samej sygnatury
PRIO = {
    "korpus": 6,
    "korpus-normalizacja": 5,
    "korpus-apelacja": 4,
    "korpus-apelacja-luzne": 3,
    "pobrane-portal": 2,
    "pobrane-uokik": 1,
    "brak": 0,
}
MA_WYROK = {z for z in PRIO if z != "brak"}


def norm(s):
    return re.sub(r"\s+", " ", (s or "").upper()).strip()


def klucz_pliku(sygn_norm):
    return re.sub(r"[^A-Za-z0-9]+", "_", sygn_norm).strip("_")


def zgodna_data(a, b):
    if not a or not b:
        return None
    return a[:10] == b[:10]


def main():
    # 1. korpus: sygn_norm -> lista wierszy korpusu
    korpus = defaultdict(list)
    if os.path.exists(TRAFIENIA):
        for l in open(TRAFIENIA, encoding="utf-8"):
            l = l.strip()
            if l:
                d = json.loads(l)
                korpus[d["sygn_sokik_norm"]].append(d)

    # 2. pobrane: sygn_norm -> rekord metadane (status ok / brak)
    pobrane = {}
    if os.path.isdir(META):
        for fn in os.listdir(META):
            if not fn.endswith(".json"):
                continue
            try:
                with open(f"{META}/{fn}", encoding="utf-8") as f:
                    d = json.load(f)
            except Exception:
                continue  # plik w trakcie zapisu
            pobrane[d.get("sygn_sokik_norm")] = d

    # 2b. dopasowania odzyskane pelnym skanem korpusu (etapy 04-06), juz zweryfikowane
    odzyskane = {}
    if os.path.exists(ZWERYFIKOWANE):
        for l in open(ZWERYFIKOWANE, encoding="utf-8"):
            l = l.strip()
            if l:
                d = json.loads(l)
                odzyskane[d["sygn_sokik_norm"]] = d

    # 3. przejdz klauzule i zbuduj wiersze v2
    liczniki = defaultdict(int)
    per_sygn_zrodlo = {}          # sygn_norm -> zrodlo_dopasowania (do metryki unikatowej)
    nadal_brak_syg = {}
    p = subprocess.Popen(["zstd", "-dc", KLAUZULE], stdout=subprocess.PIPE)
    n = 0
    with open(OUT, "w", encoding="utf-8") as out:
        for raw in io.TextIOWrapper(p.stdout, encoding="utf-8"):
            raw = raw.strip()
            if not raw:
                continue
            k = json.loads(raw)
            n += 1
            sn = norm(k.get("sygn_sokik_norm") or k.get("sygn_sokik"))
            data_kl = k.get("data_wyroku")
            dop = {"zrodlo_dopasowania": "brak"}

            kr = korpus.get(sn)
            pb = pobrane.get(sn)
            oz = odzyskane.get(sn)
            if kr:
                dop = {
                    "zrodlo_dopasowania": "korpus",
                    "korpus_danaco_id": [w["danaco_id"] for w in kr],
                    "korpus_organy": sorted({w["organ"] for w in kr if w["organ"]}),
                    "korpus_sygnatura": kr[0]["sygnatura"],
                    "zgodnosc_daty": any(zgodna_data(data_kl, w["data_wyroku"]) for w in kr) or None,
                }
            elif oz:
                dop = {
                    "zrodlo_dopasowania": oz["zrodlo_dopasowania"],
                    "korpus_danaco_id": [w["danaco_id"] for w in oz["korpus"]],
                    "korpus_organy": sorted({w["organ"] for w in oz["korpus"] if w["organ"]}),
                    "korpus_sygnatura": oz["korpus"][0]["sygnatura"],
                    "korpus_sady": sorted({w["sad"] for w in oz["korpus"] if w["sad"]}),
                    "kanon": oz.get("kanon"),
                    "podstawa_przyjecia": oz.get("podstawa_przyjecia"),
                    "zgodnosc_daty": True,
                }
                if pb and pb.get("status") == "ok" and pb.get("dokumenty"):
                    dop["takze_w_portalu"] = [x["portal_id"] for x in pb["dokumenty"]]
            elif pb and pb.get("status") == "ok" and pb.get("dokumenty"):
                docs = pb["dokumenty"]
                dop = {
                    "zrodlo_dopasowania": "pobrane-portal",
                    "portal_id": [x["portal_id"] for x in docs],
                    "tresc_pliki": [x["plik_tresc"] for x in docs if x.get("plik_tresc")],
                    "typy": sorted({x.get("type") for x in docs if x.get("type")}),
                    "zgodnosc_daty": any(zgodna_data(data_kl, x.get("date")) for x in docs) or None,
                }
            elif pb and pb.get("status") == "ok-uokik":
                dop = {
                    "zrodlo_dopasowania": "pobrane-uokik",
                    "uokik_plik": pb.get("uokik_plik"),
                    "details_id": k.get("details_id"),
                }
            else:
                dop = {"zrodlo_dopasowania": "brak", "details_id": k.get("details_id")}
                nadal_brak_syg[sn] = {
                    "sygn_sokik_norm": sn,
                    "details_id": k.get("details_id"),
                    "data_wyroku": data_kl,
                    "sad": k.get("sad"),
                }

            liczniki[dop["zrodlo_dopasowania"]] += 1
            # zapamietaj zrodlo per unikalna sygnatura wg PRIO
            z = dop["zrodlo_dopasowania"]
            if sn not in per_sygn_zrodlo or PRIO[z] > PRIO[per_sygn_zrodlo[sn]]:
                per_sygn_zrodlo[sn] = z

            out.write(json.dumps({
                "klauzula_id": k.get("id"),
                "numer": k.get("numer"),
                "sygn_sokik": k.get("sygn_sokik"),
                "sygn_sokik_norm": sn,
                "data_wyroku": data_kl,
                "details_id": k.get("details_id"),
                "dopasowanie": dop,
            }, ensure_ascii=False) + "\n")
    p.wait()

    # unikalne sygnatury wg zrodla
    uniq = defaultdict(int)
    for z in per_sygn_zrodlo.values():
        uniq[z] += 1

    with open(NADAL_BRAK, "w", encoding="utf-8") as f:
        for r in sorted(nadal_brak_syg.values(), key=lambda x: x["sygn_sokik_norm"]):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    kl_z_wyrokiem = sum(v for k, v in liczniki.items() if k in MA_WYROK)
    kl_bez = liczniki.get("brak", 0)
    sy_z_wyrokiem = sum(v for k, v in uniq.items() if k in MA_WYROK)
    sy_bez = uniq.get("brak", 0)

    metryka = {
        "plik": OUT,
        "klauzul": n,
        "klauzul_z_wyrokiem": kl_z_wyrokiem,
        "klauzul_bez_wyroku": kl_bez,
        "klauzul_z_wyrokiem_procent": round(100.0 * kl_z_wyrokiem / max(n, 1), 1),
        "wierszy_wg_zrodla_klauzule": dict(liczniki),
        "sygnatur_unikalnych": len(per_sygn_zrodlo),
        "sygnatur_z_wyrokiem": sy_z_wyrokiem,
        "sygnatur_bez_wyroku": sy_bez,
        "sygnatur_z_wyrokiem_procent": round(
            100.0 * sy_z_wyrokiem / max(len(per_sygn_zrodlo), 1), 1),
        "sygnatur_unikalnych_wg_zrodla": dict(uniq),
        "nadal_brak_sygnatur_unikalnych": len(nadal_brak_syg),
        "sufit_korpusu_amc": (
            "Korpus (2 871 304) niesie 1 339 unikalnych kanonicznych sygnatur AmC, "
            "z czego 1 033 pokrywa sie ze zbiorem klauzul. Sufit odzysku z korpusu "
            "dla I instancji SOKiK jest wyczerpany - reszty w korpusie po prostu nie ma."),
        "jedyne_pozostale_zrodlo": (
            "Wyrokow XVII AmC (I instancja SOKiK) dla pozostalych sygnatur nie ma w "
            "zadnym publicznym zrodle automatycznym: Portal Orzeczen publikuje z tego "
            "zakresu wylacznie apelacje SA (VI ACa / VII AGa), a rejestr UOKiK od "
            "18.04.2026 jest zanonimizowany i nigdy nie niosl pelnych tresci. "
            "Pozostaje wniosek do SOKiK albo do archiwum sadu - decyzja Operatora."),
        "uwaga": ("Plik idempotentny; buduj ponownie w miare postepu pobierania. "
                  "Stara tablica klauzula_orzeczenia.0001.jsonl.zst NIE zostala zmieniona "
                  "(jest bledna w 100 % - 2 267 z 2 318 wierszy wskazuje orzeczenie o innej "
                  "sygnaturze - i pozostaje wykluczona z budowy)."),
    }
    with open(METRYKA, "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    print(json.dumps(metryka, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

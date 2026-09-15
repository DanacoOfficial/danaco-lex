#!/usr/bin/env python3
"""Zlaczenie dwoch warstw grafu cytowan v2: tozsamosci krawedzi z kontekstem i charakterem cytowania.

Wynik obok: graf-cytowan-v2/krawedzie-v2-zlaczone.jsonl.zst i METRYKA-zlaczenia.json.
Co robi zlaczenie i dlaczego:
- klucz (zrodlo_id_lexdb, sygnatura_cel) — oba agenty pisaly ten sam klucz z grafu zastanego;
- charakter (precedens / historia-sprawy / niepewne) przechodzi na krawedz, bo tylko precedens
  swiadczy o wplywie; historia sprawy zostaje w grafie, ale z waga wplywu 0;
- krawedz niejednoznaczna jest rozstrzygana data stojaca przy sygnaturze w tekscie, gdy dokladnie
  jeden kandydat ma te date — to jedyny niezalezny sygnal, ktorego warstwa tozsamosci nie miala;
- cel i zrodlo usuniete przez deduplikacje WSA/NSA przepinane na rekord ocalaly wedlug mapy.
"""
import collections
import json
import os
import subprocess
import sys

GRAF = "/danaco/projekty/danaco-lex/zrodla/wyciag/graf-cytowan-v2"
MAPA = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/mapa-przepiec-duplikaty-WSA-NSA.jsonl"


def czytaj_zst(sciezka):
    proc = subprocess.Popen(["zstd", "-dc", sciezka], stdout=subprocess.PIPE)
    for w in proc.stdout:
        if w.strip():
            yield json.loads(w)
    proc.wait()


def main():
    przepiecie = {}
    for w in open(MAPA, encoding="utf-8").read().split("\n"):
        if w.strip():
            m = json.loads(w)
            przepiecie[m["danaco_id_usuniety"]] = m["danaco_id_ocalaly"]

    kontekst = {}
    for k in czytaj_zst(os.path.join(GRAF, "konteksty-v2.jsonl.zst")):
        daty = sorted({x.get("data_przy") for x in k.get("wystapienia") or [] if x.get("data_przy")})
        kontekst[(k["zrodlo_id_lexdb"], k["sygnatura_cel"])] = (k.get("charakter"), daty, tuple(k.get("sygnaly") or []))
    print("kontekstow", len(kontekst), flush=True)

    licz = collections.Counter()
    wyjscie = os.path.join(GRAF, "krawedzie-v2-zlaczone.jsonl.zst")
    zapis = subprocess.Popen(["zstd", "-q", "-f", "-o", wyjscie + ".part"], stdin=subprocess.PIPE)
    for e in czytaj_zst(os.path.join(GRAF, "krawedzie-v2.jsonl.zst")):
        licz["krawedzi"] += 1
        klucz = (e["zrodlo_id_lexdb"], e["sygnatura_cel"])
        charakter, daty, sygnaly = kontekst.get(klucz, (None, [], ()))
        e["charakter"] = charakter or "brak-kontekstu"
        e["daty_przy_sygnaturze"] = daty
        licz["charakter:" + e["charakter"]] += 1
        if e.get("cel_danaco_id") is None and e.get("kandydaci") and daty:
            trafione = [c for c in e["kandydaci"] if c.get("data") in daty]
            if len(trafione) == 1:
                e["cel_danaco_id"] = trafione[0]["danaco_id"]
                e["sposob_rozwiazania"] = "data-przy-sygnaturze"
                e["pewnosc"] = 0.8
                e["flagi"] = [f for f in e.get("flagi") or [] if f != "niejednoznaczny"] + ["rozstrzygniete-data-z-kontekstu"]
                licz["niejednoznaczne-rozstrzygniete-data"] += 1
        for pole in ("cel_danaco_id", "zrodlo_kanoniczny_danaco_id"):
            if e.get(pole) in przepiecie:
                e[pole] = przepiecie[e[pole]]
                licz["przepiete-deduplikacja:" + pole] += 1
        e["waga_wplywu"] = 0.0 if e["charakter"] == "historia-sprawy" else e.get("waga_szablonu", 1.0)
        if e.get("cel_danaco_id") is None:
            licz["bez-celu"] += 1
        zapis.stdin.write((json.dumps(e, ensure_ascii=False) + "\n").encode("utf-8"))
    zapis.stdin.close()
    zapis.wait()
    os.replace(wyjscie + ".part", wyjscie)
    json.dump(dict(licz), open(os.path.join(GRAF, "METRYKA-zlaczenia.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(dict(licz), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

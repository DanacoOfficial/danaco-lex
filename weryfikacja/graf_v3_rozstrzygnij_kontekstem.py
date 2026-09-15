#!/usr/bin/env python3
"""Krok 4 naprawy N16: rozstrzyganie niejednoznacznych krawedzi grafu cytowan trescia kontekstu.

Regula c_niejednoznaczny z grafu v2 zostawila 261 059 krawedzi bez celu — sama sygnatura
wskazywala kilka orzeczen. Tu kazda taka krawedz dostaje zestaw filtrow nakladanych na liste
kandydatow: data pelna przy powolaniu, miasto sadu, organ, rodzaj rozstrzygniecia, rok.
Filtr liczy sie tylko wtedy, gdy faktycznie zawezil liste i nie wyczyscil jej do zera.
Gdy po filtrach zostaje jeden kandydat — krawedz jest rozstrzygnieta, a pewnosc wynika z tego,
ktore przeslanki zadzialaly. Gdy zostaje wiecej — probuje sie slabych rozstrzygaczy
(jedyny wyrok lub uchwala, ten sam sad co cytujacy, najblizsza wczesniejsza data), oznaczonych
wyraznie nizsza pewnoscia. Czego nie rozstrzygnie zaden z nich, zostaje niejednoznaczne.
"""
import collections
import json
import os
import re
import subprocess

ROBOCZY = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/n16"
WYNIK = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/graf-cytowan-v3"

MIESIACE = {"stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6, "lipca": 7,
            "sierpnia": 8, "września": 9, "wrzesnia": 9, "października": 10, "pazdziernika": 10,
            "listopada": 11, "grudnia": 12}

RE_DATA_SLOWNA = re.compile(r"(\d{1,2})\s+(" + "|".join(sorted(MIESIACE, key=len, reverse=True)) + r")\s+(\d{4})")
RE_DATA_KROPKI = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b")
RE_DATA_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
RE_ROK = re.compile(r"(?<![/\d])\b(19\d{2}|20\d{2})\b")
RE_SPACJE = re.compile(r"\s+")

# Kolejnosc ma znaczenie: dluzsze i bardziej szczegolne wzorce przed skrotami, ktore sa ich czescia.
WZORCE_ORGANU = (
    ("NSA", ("naczelnego sądu administracyjnego", "naczelny sąd administracyjny", "naczelnym sądem administracyjnym", "nsa")),
    ("WSA", ("wojewódzkiego sądu administracyjnego", "wojewódzki sąd administracyjny", "wojewódzkim sądem administracyjnym", "wsa")),
    ("TK", ("trybunału konstytucyjnego", "trybunał konstytucyjny", "trybunałem konstytucyjnym", " tk ")),
    ("SN", ("sądu najwyższego", "sąd najwyższy", "sądem najwyższym", " sn ")),
    ("SA", ("sądu apelacyjnego", "sąd apelacyjny", "sądem apelacyjnym", " sa w ", " sa. ")),
    ("SO", ("sądu okręgowego", "sąd okręgowy", "sądem okręgowym", " so w ")),
    ("SR", ("sądu rejonowego", "sąd rejonowy", "sądem rejonowym", " sr w ")),
    ("KIO", ("krajowej izby odwoławczej", "krajowa izba odwoławcza", "kio")),
)
WZORCE_RODZAJU = (("uchwała", ("uchwał",)), ("postanowienie", ("postanowien",)), ("wyrok", ("wyrok",)),
                  ("zarządzenie", ("zarządzen", "zarzadzen",)))
SAD_NA_ORGAN = (("naczelny sąd administracyjny", "NSA"), ("wojewódzki sąd administracyjny", "WSA"),
                ("sąd najwyższy", "SN"), ("trybunał konstytucyjny", "TK"), ("sąd apelacyjny", "SA"),
                ("sąd okręgowy", "SO"), ("sąd rejonowy", "SR"), ("krajowa izba odwoławcza", "KIO"))
BAZA_PEWNOSCI = {"data-pelna": 0.9, "miasto-sadu": 0.8, "organ": 0.7, "rodzaj": 0.65, "rok": 0.6}


def normuj_rodzaj(s):
    t = (s or "").lower()
    for nazwa, trzony in WZORCE_RODZAJU:
        for trzon in trzony:
            if t.startswith(trzon):
                return nazwa
    return None


def organ_skuteczny(organ, sad):
    if organ in ("WSA", "NSA", "SN", "TK", "SA", "SO", "SR", "KIO"):
        return organ
    t = (sad or "").lower()
    for przedrostek, o in SAD_NA_ORGAN:
        if t.startswith(przedrostek):
            return o
    return organ or None


def miasto_sadu(sad):
    t = (sad or "").strip()
    for rozdzielnik in (" we ", " w "):
        i = t.lower().rfind(rozdzielnik)
        if i > 0:
            reszta = t[i + len(rozdzielnik):].strip(" .,")
            if reszta and reszta[0].isupper():
                return reszta.split()[0].lower()
    return None


def okno_wokol_sygnatury(tekst, sygnatura):
    """Zwraca (przed, calosc) — fragment poprzedzajacy powolanie niesie opis cytowanego orzeczenia."""
    if not tekst:
        return "", ""
    maly, syg = tekst.lower(), sygnatura.lower()
    i = maly.find(syg)
    if i < 0:
        wzor = re.compile(re.escape(syg).replace(r"\ ", r"\s+"), re.IGNORECASE)
        m = wzor.search(tekst)
        i = m.start() if m else -1
    if i < 0:
        return tekst[:int(len(tekst) * 0.6)], tekst
    return tekst[max(0, i - 170):i], tekst[max(0, i - 170):i + len(syg) + 90]


def sygnaly_z_kontekstu(kontekst, sygnatura):
    """Wyciaga z kontekstow cytowania daty, lata, organy i rodzaj rozstrzygniecia."""
    daty, lata, organy, rodzaje, teksty = set(), set(), set(), [], []
    for u in (kontekst or {}).get("wystapienia") or []:
        przed, calosc = okno_wokol_sygnatury(u.get("kontekst") or "", sygnatura)
        przed_m = RE_SPACJE.sub(" ", " " + przed.lower() + " ")
        teksty.append(calosc)
        for d, m, r in RE_DATA_SLOWNA.findall(przed_m):
            daty.add("%04d-%02d-%02d" % (int(r), MIESIACE[m], int(d)))
        for d, m, r in RE_DATA_KROPKI.findall(przed_m):
            daty.add("%04d-%02d-%02d" % (int(r), int(m), int(d)))
        for r, m, d in RE_DATA_ISO.findall(przed_m):
            daty.add("%s-%s-%s" % (r, m, d))
        if u.get("data_przy"):
            daty.add(u["data_przy"])
        lata.update(RE_ROK.findall(przed_m))
        for organ, trzony in WZORCE_ORGANU:
            if any(t in przed_m for t in trzony):
                organy.add(organ)
        if u.get("sad_przy"):
            organy.add(u["sad_przy"])
        ostatni, pozycja = None, -1
        for nazwa, trzony in WZORCE_RODZAJU:
            for trzon in trzony:
                p = przed_m.rfind(trzon)
                if p > pozycja:
                    ostatni, pozycja = nazwa, p
        if ostatni:
            rodzaje.append(ostatni)
    lata.update(d[:4] for d in daty)
    return {"daty": daty, "lata": lata, "organy": organy,
            "rodzaj": collections.Counter(rodzaje).most_common(1)[0][0] if rodzaje else None,
            "teksty": teksty}


def zastosuj(kand, warunek):
    """Filtr liczy sie tylko wtedy, gdy zawezil liste i czegos na niej nie skreslil do zera."""
    zostaja = [k for k in kand if warunek(k)]
    return (zostaja, True) if 0 < len(zostaja) < len(kand) else (kand, False)


def rozstrzygnij(e, meta, meta_zrodla, kontekst):
    kand = []
    for k in e.get("kandydaci") or []:
        m = meta.get(str(k["danaco_id"]))
        if m is None:
            kand.append({"id": k["danaco_id"], "organ": k.get("organ"), "sad": None, "rodzaj": normuj_rodzaj(k.get("rodzaj")),
                         "data": k.get("data"), "miasto": None})
        else:
            kand.append({"id": k["danaco_id"], "organ": organ_skuteczny(m[0], m[1]), "sad": m[1],
                         "rodzaj": normuj_rodzaj(m[3]) or normuj_rodzaj(k.get("rodzaj")),
                         "data": m[4] or k.get("data"), "miasto": miasto_sadu(m[1])})
    if len(kand) < 2:
        return None
    s = sygnaly_z_kontekstu(kontekst, e["sygnatura_cel"])
    przeslanki = []
    if s["daty"]:
        kand, zadzialal = zastosuj(kand, lambda k: k["data"] in s["daty"])
        if zadzialal:
            przeslanki.append("data-pelna")
    tekst_razem = " ".join(s["teksty"]).lower()
    if tekst_razem:
        kand, zadzialal = zastosuj(kand, lambda k: k["miasto"] is None or k["miasto"] in tekst_razem)
        if zadzialal:
            przeslanki.append("miasto-sadu")
    if s["organy"]:
        kand, zadzialal = zastosuj(kand, lambda k: k["organ"] is None or k["organ"] in s["organy"])
        if zadzialal:
            przeslanki.append("organ")
    if s["rodzaj"]:
        kand, zadzialal = zastosuj(kand, lambda k: k["rodzaj"] is None or k["rodzaj"] == s["rodzaj"])
        if zadzialal:
            przeslanki.append("rodzaj")
    if s["lata"]:
        kand, zadzialal = zastosuj(kand, lambda k: not k["data"] or k["data"][:4] in s["lata"])
        if zadzialal:
            przeslanki.append("rok")
    if len(kand) == 1 and przeslanki:
        pewnosc = min(0.95, max(BAZA_PEWNOSCI[p] for p in przeslanki) + 0.05 * (len(przeslanki) - 1))
        return {"cel": kand[0]["id"], "przeslanka": "+".join(przeslanki), "pewnosc": round(pewnosc, 2),
                "sposob": "kontekst-tresci", "pozostalo": 1}
    if len(kand) < 2:
        return None
    pozostale = {k["id"] for k in kand}
    pref = e.get("kandydat_preferowany")
    if isinstance(pref, dict):
        pref = pref.get("danaco_id")
    if pref in pozostale:
        return {"cel": pref, "przeslanka": "+".join(przeslanki + ["jedyny-wyrok-lub-uchwala"]),
                "pewnosc": 0.55, "sposob": "kontekst-wskazanie-slabe", "pozostalo": len(kand)}
    zrodlo_m = meta_zrodla.get(str(e.get("zrodlo_kanoniczny_danaco_id"))) or meta_zrodla.get(str(e.get("zrodlo_danaco_id")))
    if zrodlo_m and zrodlo_m[1]:
        swoje = [k for k in kand if k["sad"] == zrodlo_m[1]]
        if len(swoje) == 1:
            return {"cel": swoje[0]["id"], "przeslanka": "+".join(przeslanki + ["ten-sam-sad-co-cytujacy"]),
                    "pewnosc": 0.55, "sposob": "kontekst-wskazanie-slabe", "pozostalo": len(kand)}
    data_zrodla = (zrodlo_m[4] if zrodlo_m else None) or (kontekst or {}).get("zrodlo_data")
    if data_zrodla:
        wczesniejsi = [k for k in kand if k["data"] and k["data"] <= data_zrodla]
        if wczesniejsi:
            najblizszy = max(wczesniejsi, key=lambda k: k["data"])
            if sum(1 for k in wczesniejsi if k["data"] == najblizszy["data"]) == 1:
                return {"cel": najblizszy["id"], "przeslanka": "+".join(przeslanki + ["najblizsza-wczesniejsza-data"]),
                        "pewnosc": 0.45, "sposob": "kontekst-wskazanie-slabe", "pozostalo": len(kand)}
    return None


def main():
    os.makedirs(WYNIK, exist_ok=True)
    meta = json.load(open(os.path.join(ROBOCZY, "meta-kandydaci.json"), encoding="utf-8"))
    meta_zrodla = json.load(open(os.path.join(ROBOCZY, "meta-zrodla.json"), encoding="utf-8"))
    konteksty = {}
    for w in open(os.path.join(ROBOCZY, "konteksty-niejednoznaczne.jsonl"), encoding="utf-8"):
        r = json.loads(w)
        konteksty[(r["zrodlo_id_lexdb"], r["sygnatura_cel"])] = r
    liczniki = collections.Counter()
    per_przeslanka = collections.Counter()
    zapis = subprocess.Popen(["zstd", "-q", "-f", "-10", "-T4", "-o",
                              os.path.join(WYNIK, "krawedzie-v3-rozstrzygniecia.jsonl.zst")], stdin=subprocess.PIPE)
    dowody = open(os.path.join(ROBOCZY, "dowody.jsonl"), "w", encoding="utf-8")
    for w in open(os.path.join(ROBOCZY, "niejednoznaczne.jsonl"), encoding="utf-8"):
        e = json.loads(w)
        liczniki["wejscie"] += 1
        kontekst = konteksty.get((e.get("zrodlo_id_lexdb"), e["sygnatura_cel"]))
        liczniki["z_kontekstem" if kontekst else "bez_kontekstu"] += 1
        wynik = rozstrzygnij(e, meta, meta_zrodla, kontekst)
        rek = {"zrodlo_danaco_id": e["zrodlo_danaco_id"],
               "zrodlo_kanoniczny_danaco_id": e["zrodlo_kanoniczny_danaco_id"],
               "zrodlo_id_lexdb": e.get("zrodlo_id_lexdb"), "sygnatura_cel": e["sygnatura_cel"],
               "charakter": e.get("charakter"), "kandydatow": len(e.get("kandydaci") or [])}
        if wynik is None:
            liczniki["nierozstrzygniete"] += 1
            rek.update({"cel_danaco_id": None, "sposob_rozwiazania": "niejednoznaczny", "pewnosc": 0.5,
                        "flagi": ["niejednoznaczny", "kontekst-nie-rozstrzygnal"], "przeslanka": None,
                        "kandydaci": e.get("kandydaci")})
        else:
            liczniki["rozstrzygniete"] += 1
            liczniki[wynik["sposob"]] += 1
            per_przeslanka[wynik["przeslanka"]] += 1
            rek.update({"cel_danaco_id": wynik["cel"], "sposob_rozwiazania": wynik["sposob"],
                        "pewnosc": wynik["pewnosc"], "przeslanka": wynik["przeslanka"],
                        "flagi": ["rozstrzygniete-kontekstem-v3", "przeslanka:" + wynik["przeslanka"]],
                        "kandydaci": e.get("kandydaci")})
            dowody.write(json.dumps({"rek": rek, "kontekst": [u.get("kontekst") for u in (kontekst or {}).get("wystapienia") or []],
                                     "zrodlo_sygnatura": (kontekst or {}).get("zrodlo_sygnatura"),
                                     "zrodlo_organ": (kontekst or {}).get("zrodlo_organ"),
                                     "zrodlo_data": (kontekst or {}).get("zrodlo_data"),
                                     "meta_kandydatow": {str(k["danaco_id"]): meta.get(str(k["danaco_id"]))
                                                         for k in e.get("kandydaci") or []}}, ensure_ascii=False) + "\n")
        zapis.stdin.write((json.dumps(rek, ensure_ascii=False) + "\n").encode("utf-8"))
    zapis.stdin.close()
    zapis.wait()
    dowody.close()
    json.dump({"liczniki": dict(liczniki), "per_przeslanka": dict(per_przeslanka.most_common())},
              open(os.path.join(ROBOCZY, "liczniki-krok4.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"liczniki": dict(liczniki), "top_przeslanki": per_przeslanka.most_common(20)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Próba kontrolna autotez: losowanie warstwowe po organie i kontrole automatyczne.

Nic nie odrzuca i nic nie zmienia w wynikach — czyta `wyniki-poprawione/` i zapisuje
osobny plik z werdyktami wstępnymi (`ocena-pilotazu-probka.jsonl`). Treść orzeczenia
dociągana po `danaco_id` z paczek wejściowych `zrodla/wyciag/autotezy-paczki/`.

Kontrole automatyczne: dane osobowe i realia sprawy (wzorce z generuj_autotezy.py
rozszerzone o nazwiska, inicjały i publikator), zakotwiczenie jednostki redakcyjnej
w tekście orzeczenia, obecność aktu prawnego w tekście, pokrycie leksykalne tezy
przez orzeczenie, najdłuższy wspólny ciąg wyrazów, wykrywanie relacji przebiegu sprawy.

Użycie: python3 ocena_pilotazu.py [liczba-na-warstwe] [ziarno]
"""
import collections
import glob
import json
import os
import random
import re
import subprocess
import sys

KATALOG = os.path.dirname(os.path.abspath(__file__))
WYNIKI = os.path.join(KATALOG, "wyniki-poprawione")
PACZKI = "/danaco/projekty/danaco-lex/zrodla/wyciag/autotezy-paczki"
ZIARNO = 20260914
WARSTWY = ("SN", "SA", "SO")

WZORCE_OSOBOWE = {
    "oznaczenie-strony": re.compile(
        r"\b(powod(?:a|owi|em|zie)?|powód|pozwan\w*|oskarżon\w*|skarżąc\w*|wnioskodawc\w*|"
        r"uczestni\w*|odwołując\w*|ubezpieczon\w*|apelując\w*)\b", re.I),
    "nazwa-sadu": re.compile(r"\bSąd(?:u|owi|em|zie)?\s+(Najwyższ|Okręgow|Rejonow|Apelacyjn)\w*", re.I),
    "meta-tekst": re.compile(r"w niniejszej sprawie|w rozpoznawanej sprawie|zdaniem sądu|jak wynika z uzasadnienia", re.I),
    "sygnatura": re.compile(r"\b[IVXLC]+\s+[A-Za-z]+\s+\d+/\d+"),
    "kwota": re.compile(r"\d+[ ,.]\d*\s*(zł|złotych)"),
    "data": re.compile(r"\b\d{1,2}\s+(stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|"
                       r"września|października|listopada|grudnia)\s+\d{4}|\b\d{1,2}\.\d{1,2}\.\d{2,4}\b", re.I),
    "inicjaly": re.compile(r"\b[A-ZŁŚŻĆŃÓĄĘ]\.\s?[A-ZŁŚŻĆŃÓĄĘ]\.|\b(?:spółka|firma)\s+[A-ZŁŚŻ]\b"),
    "publikator": re.compile(r"Dz\.\s?U\.|poz\.\s?\d|M\.\s?P\."),
    "skrot-aktu": re.compile(r"\bk\.\s?[ckpw]\.(\s?[ackpsw]\.)?|\bu\.s\.u\.s\.", re.I),
}
# Nazwisko: wielka litera w środku zdania, poza początkiem i poza terminami ustawowymi.
DOZWOLONE_WIELKIE = {"Sąd", "Trybunał", "Skarb", "Państwa", "Konstytucji", "Konstytucja", "Kodeks",
                     "Kodeksu", "Rzeczypospolitej", "Polskiej", "Unii", "Europejskiej", "Prezes",
                     "Zakład", "Ubezpieczeń", "Społecznych", "Kodeksie", "Rady", "Ministrów"}

RELACJA_SPRAWY = re.compile(
    r"\bsąd\s+(pierwszej|drugiej|meriti|odwoławczy|a\s+quo)|"
    r"\bsąd\w*\s+(uznał|przyjął|oddalił|uwzględnił|zasądził|ustalił|stwierdził|orzekł|wskazał)|"
    r"\b(apelacj\w+|kasacj\w+|zażalen\w+|skarg\w+)\s+(została|zasługiwała|okazała|podlegała|jest\s+zasadn)|"
    r"\bzaskarżon\w+\s+(wyrok|orzeczen|postanowien)|"
    r"\bw\s+(realiach|okolicznościach)\s+(niniejszej|rozpoznawanej|badanej)\s+sprawy", re.I)

SKROTY_AKTOW = {
    "Kodeks postępowania cywilnego": r"k\.?\s?p\.?\s?c\.?|kodeks(?:u|em|ie)?\s+post[eę]powania\s+cywilnego",
    "Kodeks postępowania karnego": r"k\.?\s?p\.?\s?k\.?|kodeks(?:u|em|ie)?\s+post[eę]powania\s+karnego",
    "Kodeks karny wykonawczy": r"k\.?\s?k\.?\s?w\.?|kodeks(?:u|em|ie)?\s+karn\w*\s+wykonawcz\w*",
    "Kodeks karny skarbowy": r"k\.?\s?k\.?\s?s\.?|kodeks(?:u|em|ie)?\s+karn\w*\s+skarbow\w*",
    "Kodeks karny": r"k\.?\s?k\.?|kodeks(?:u|em|ie)?\s+karn\w*",
    "Kodeks cywilny": r"k\.?\s?c\.?|kodeks(?:u|em|ie)?\s+cywiln\w*",
    "Kodeks pracy": r"k\.?\s?p\.?|kodeks(?:u|em|ie)?\s+pracy",
    "Kodeks wykroczeń": r"k\.?\s?w\.?|kodeks(?:u|em|ie)?\s+wykrocze",
    "Kodeks postępowania w sprawach o wykroczenia": r"k\.?\s?p\.?\s?[sw]\.?\s?w\.?|post[eę]powania\s+w\s+sprawach\s+o\s+wykroczenia",
    "Kodeks rodzinny i opiekuńczy": r"k\.?\s?r\.?\s?o\.?|kodeks(?:u|em|ie)?\s+rodzinn\w*",
    "Kodeks postępowania administracyjnego": r"k\.?\s?p\.?\s?a\.?|kodeks(?:u|em|ie)?\s+post[eę]powania\s+administracyjnego",
    "Kodeks spółek handlowych": r"k\.?\s?s\.?\s?h\.?|kodeks(?:u|em|ie)?\s+spółek\s+handlowych",
}

STOP = set("""a aby albo ale ani bez bo być była było były będzie co czy dla do gdy gdyby i ich ich
ile im inne iż ja jak jako je jednak jego jej jest jeśli jeżeli już która które których którego którym
który lecz lub ma mają może można mu na nad nie nim niż o od oraz po pod pomiędzy ponieważ przed przez
przy się są ta tak takie tej temu tego tych tym to tu ty tylko w we wobec z za ze że żeby oni ono""".split())


def slowa(t):
    return re.findall(r"\w+", (t or "").lower())


def ngramy(l, n):
    return {tuple(l[i:i + n]) for i in range(len(l) - n + 1)}


def najdluzszy_wspolny(a, b, maks=40):
    """Najdłuższy wspólny ciąg wyrazów tezy i orzeczenia (wyszukiwanie binarne po długości)."""
    lo, hi, wynik = 1, min(maks, len(a)), 0
    zb_b = {}
    while lo <= hi:
        n = (lo + hi) // 2
        if n not in zb_b:
            zb_b[n] = ngramy(b, n)
        if ngramy(a, n) & zb_b[n]:
            wynik, lo = n, n + 1
        else:
            hi = n - 1
    return wynik


def warianty_jednostki(j):
    rdzen = re.split(r"\s+w\s+zw\.", j or "")[0].strip()
    p = rdzen.lower().replace(" ", "")
    idx = {"^1": "¹", "^2": "²", "^3": "³", "^4": "⁴", "^5": "⁵", "^6": "⁶", "^7": "⁷", "^8": "⁸", "^9": "⁹"}
    war = {p}
    for k, v in idx.items():
        if k in p:
            war |= {p.replace(k, v), p.replace(k, k[1]), p.replace(k, f"({k[1]})")}
    for u, a in [("¹", "1"), ("²", "2"), ("³", "3"), ("⁴", "4"), ("⁵", "5"),
                 ("⁶", "6"), ("⁷", "7"), ("⁸", "8"), ("⁹", "9")]:
        if u in p:
            war |= {p.replace(u, a), p.replace(u, f"({a})"), p.replace(u, f"^{a}")}
    return {w for w in war if w}


def sam_artykul(j):
    """'art. 233 § 1' -> 'art.233' — słabsze zakotwiczenie, gdy paragraf nie pada wprost."""
    m = re.match(r"\s*(art\.?\s*\d+[⁰¹²³⁴⁵⁶⁷⁸⁹]*(?:\^\d)?)", (j or "").lower())
    return m.group(1).replace(" ", "") if m else None


def nazwiska(teza):
    """Wielkie litery w środku zdania, pominąwszy terminy ustawowe i początki zdań."""
    trafienia = []
    for zdanie in re.split(r"(?<=[.!?])\s+", teza or ""):
        for m in re.finditer(r"\b[A-ZŁŚŻĆŃÓĄĘ][a-ząćęłńóśżź]{2,}\b", zdanie):
            if m.start() == 0 or m.group(0) in DOZWOLONE_WIELKIE:
                continue
            trafienia.append(m.group(0))
    return sorted(set(trafienia))


def kontrole(r, tekst):
    teza = r.get("teza") or ""
    st, so = slowa(teza), slowa(tekst)
    trescowe = [w for w in st if len(w) >= 5 and w not in STOP]
    zb_o = set(so)
    pokrycie = round(sum(1 for w in trescowe if w in zb_o) / max(1, len(trescowe)), 3)
    osobowe = sorted(n for n, w in WZORCE_OSOBOWE.items() if w.search(teza))
    nz = nazwiska(teza)
    jedn = r.get("jednostka_redakcyjna") or ""
    bez_spacji = tekst.lower().replace(" ", "")
    zakotw = any(w in bez_spacji for w in warianty_jednostki(jedn))
    sa = sam_artykul(jedn)
    zakotw_art = bool(sa and sa in bez_spacji)
    akt = r.get("akt_prawny") or ""
    akt_w_tekscie = None
    for tytul, wzor in SKROTY_AKTOW.items():
        if tytul.lower() in akt.lower():
            akt_w_tekscie = bool(re.search(wzor, tekst, re.I))
            break
    if akt_w_tekscie is None and akt:
        rdzen = re.sub(r"^ustawa z dnia [^–-]+ [–-]\s*", "", akt).strip().lower()
        akt_w_tekscie = bool(rdzen) and rdzen[:28] in tekst.lower()
    zdania = [z for z in re.split(r"(?<=[.!?])\s+", teza.strip()) if len(z) > 15]
    return {
        "dlugosc": len(teza),
        "zdan": len(zdania),
        "pokrycie_leksykalne": pokrycie,
        "najdluzszy_wspolny_ciag": najdluzszy_wspolny(st, so),
        "dane_osobowe_wzorce": osobowe,
        "wielkie_litery_w_tezie": nz,
        "jednostka_zakotwiczona": zakotw,
        "jednostka_artykul_zakotwiczony": zakotw_art,
        "akt_obecny_w_orzeczeniu": akt_w_tekscie,
        "relacja_sprawy": bool(RELACJA_SPRAWY.search(teza)),
        "znakow_orzeczenia": len(tekst),
    }


def werdykt_wstepny(k, r):
    """Wstępna kwalifikacja maszynowa; werdykt ostateczny nadaje człowiek po lekturze."""
    powody = []
    if not k["jednostka_zakotwiczona"] and not k["jednostka_artykul_zakotwiczony"]:
        powody.append("jednostka redakcyjna nie występuje w orzeczeniu")
    elif not k["jednostka_zakotwiczona"]:
        powody.append("sam artykuł jest w orzeczeniu, ale nie wskazany paragraf/ustęp")
    if k["akt_obecny_w_orzeczeniu"] is False:
        powody.append("akt prawny nie pada w orzeczeniu")
    for n in k["dane_osobowe_wzorce"]:
        powody.append("dane/realia: " + n)
    if k["wielkie_litery_w_tezie"]:
        powody.append("wielka litera w środku zdania: " + ", ".join(k["wielkie_litery_w_tezie"][:3]))
    if k["relacja_sprawy"]:
        powody.append("relacja przebiegu sprawy")
    if k["najdluzszy_wspolny_ciag"] >= 8:
        powody.append(f"cytat {k['najdluzszy_wspolny_ciag']} wyrazów z orzeczenia")
    if k["pokrycie_leksykalne"] < 0.45:
        powody.append(f"niskie pokrycie leksykalne {k['pokrycie_leksykalne']}")
    if not (500 <= k["dlugosc"] <= 1100):
        powody.append(f"długość poza limitem: {k['dlugosc']}")
    if k["zdan"] < 4:
        powody.append(f"zdań o treści: {k['zdan']}")
    ciezkie = [p for p in powody if p.startswith(("jednostka redakcyjna nie", "akt prawny nie",
                                                  "dane/realia: sygnatura", "dane/realia: inicjaly",
                                                  "dane/realia: kwota", "relacja przebiegu"))]
    if ciezkie:
        return "zła", powody
    if powody:
        return "do-poprawy", powody
    return "dobra", powody


def main():
    na_warstwe = int(sys.argv[1]) if len(sys.argv) > 1 else 34
    ziarno = int(sys.argv[2]) if len(sys.argv) > 2 else ZIARNO
    pliki = sorted(p for p in glob.glob(os.path.join(WYNIKI, "tezy-*.jsonl")) if not p.endswith("-test.jsonl"))
    rekordy, licz = [], collections.Counter()
    for p in pliki:
        for w in open(p, encoding="utf-8"):
            if not w.strip():
                continue
            r = json.loads(w)
            licz["wszystkie"] += 1
            licz["status:" + str(r.get("status"))] += 1
            licz["organ:" + str(r.get("organ"))] += 1
            if r.get("status") == "gotowa" and r.get("teza"):
                rekordy.append(r)
    stan = {"plikow": len(pliki), "rekordow": licz["wszystkie"],
            "liczniki": dict(licz), "ziarno": ziarno, "na_warstwe": na_warstwe,
            "ostatni_plik": os.path.basename(pliki[-1]) if pliki else None}

    wg_organu = collections.defaultdict(list)
    for r in rekordy:
        if r.get("organ") in WARSTWY:
            wg_organu[r["organ"]].append(r)
    los = random.Random(ziarno)
    probka = []
    for org in WARSTWY:
        pula = sorted(wg_organu[org], key=lambda x: x["danaco_id"])
        n = min(na_warstwe, len(pula))
        probka += los.sample(pula, n)
        stan["populacja:" + org] = len(pula)
        stan["probka:" + org] = n

    wg_paczki = collections.defaultdict(set)
    for r in probka:
        wg_paczki[r["paczka"]].add(r["danaco_id"])
    tresci = {}
    for nr, ids in sorted(wg_paczki.items()):
        sciezka = os.path.join(PACZKI, f"paczka-{nr:04d}.jsonl.zst")
        if not os.path.exists(sciezka):
            continue
        dane = subprocess.run(["zstd", "-dc", sciezka], capture_output=True, check=True).stdout.decode("utf-8")
        for w in dane.split("\n"):
            if not w:
                continue
            o = json.loads(w)
            if o["danaco_id"] in ids:
                tresci[o["danaco_id"]] = o

    cel = os.path.join(KATALOG, "ocena-pilotazu-probka.jsonl")
    podsum = collections.Counter()
    with open(cel, "w", encoding="utf-8") as f:
        f.write(json.dumps({"_rodzaj": "metryka-proby", **stan}, ensure_ascii=False) + "\n")
        for i, r in enumerate(sorted(probka, key=lambda x: (x["organ"], x["danaco_id"])), 1):
            o = tresci.get(r["danaco_id"])
            if not o:
                podsum["brak-tresci"] += 1
                continue
            k = kontrole(r, o["tekst"])
            wst, powody = werdykt_wstepny(k, r)
            podsum[r["organ"] + ":" + wst] += 1
            f.write(json.dumps({
                "nr": i, "danaco_id": r["danaco_id"], "organ": r["organ"], "sad": o.get("sad"),
                "sygnatura": r["sygnatura"], "data_wyroku": r["data_wyroku"], "rodzaj": o.get("rodzaj"),
                "paczka": r["paczka"], "jednostka_redakcyjna": r.get("jednostka_redakcyjna"),
                "akt_prawny": r.get("akt_prawny"), "teza": r.get("teza"),
                "flagi_generatora": r.get("flagi") or [], "poprawki": r.get("poprawki") or [],
                "kontrole": k, "werdykt_automat": wst, "powody_automat": powody,
                "werdykt": None, "powod": None,
            }, ensure_ascii=False) + "\n")
    print(json.dumps({"plik": cel, "stan": stan, "wstepnie": dict(podsum)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

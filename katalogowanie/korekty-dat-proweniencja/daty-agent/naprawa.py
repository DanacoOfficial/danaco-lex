"""ETAP 2: korekty dat WSA/NSA z wadą data-rozna-od-tresci -> korekty-dat.jsonl (wykaz nietknięty)."""
import json, sys, os, re, time, datetime, collections, subprocess
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from regula_daty import rozstrzygnij, naglowek_dnia, glosy, dopuszczalna, RE_SLOWNA, _iso, _d

KAT = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus/"
TERMIN = datetime.datetime(2026, 9, 14, 18, 42, 30, tzinfo=datetime.timezone.utc)
ZAKRES = {"A", "A2", "B", "B2", "C", "C2", "D"}


def grupa(r):
    od = r["odczyty_daty"]; k = _d(r["data_wyroku"]); z = _d(od.get("zrzut")); rz = _d(od.get("rozpoznanie")); kt = _d(od.get("kotwica"))
    if z and rz and z == rz:
        return "A" if k and k < rz else "A2"
    if z and not rz: return "B"
    if z and rz: return "B2"
    if kt: return "E"
    if rz and k and k > rz: return "C" if (k - rz).days <= 60 else "C2"
    if rz and k and k < rz: return "D"
    return "X"


def wycinek(t, p, a, b):
    return re.sub(r"\s+", " ", t[max(0, p - a):p + b])


def ocen(row, t, sciezka, z_dowodem):
    bez = rozstrzygnij(row, t, sciezka)
    g = glosy(row, t, sciezka)
    kol = g["kolumna"]
    h = naglowek_dnia(t)
    if h and dopuszczalna(h, g, dolna_rozpoznanie=False):
        dec, data, powod = ("zachowaj" if h == kol else "popraw"), h.isoformat(), "naglowek-dnia"
    else:
        dec, data, powod = bez["decyzja"], bez["data"], bez["powod"]
    naruszenia = []
    if dec == "popraw" and data:
        nd = _d(data)
        if g["rok_syg"] and nd.year < g["rok_syg"]: naruszenia.append("rok-sygnatury")
        if g["cytowane_max"] and nd < g["cytowane_max"]: naruszenia.append("kolejnosc-cytowane")
        if powod != "naglowek-dnia" and g["rozpoznanie"] and nd < g["rozpoznanie"]: naruszenia.append("kolejnosc-rozpoznanie")
    wynik = {"decyzja": dec, "data_nowa": data, "sygnatura_nowa": bez["sygnatura"] if bez["sygnatura"] != row.get("sygnatura") else None,
             "powod": powod, "decyzja_bez_naglowka": bez["decyzja"], "data_bez_naglowka": bez["data"], "powod_bez_naglowka": bez["powod"],
             "naglowek_dnia": h.isoformat() if h else None, "glosy": bez["glosy"], "naruszenia": naruszenia}
    if z_dowodem:
        fr = t[:6000]
        dow = {"tytul": fr.split("\n", 1)[0][-90:]}
        m = re.search(r"po\s+rozpoznaniu", fr)
        if m: dow["rozpoznanie"] = wycinek(fr, m.start(), 0, 110)
        for x in RE_SLOWNA.finditer(fr):
            if kol and _iso(x) == kol:
                dow["kolumna_w_tresci"] = wycinek(fr, x.start(), 90, len(x.group(0))); break
        mh = re.search(r"Dnia\s+\d{1,2}\s+\S+\s+\d{4}", t)
        if mh: dow["naglowek"] = wycinek(t, mh.start(), 40, 40)
        wynik["dowod"] = dow
    return wynik


def praca(zad):
    plik, wiersze = zad
    wyniki, kontrola = [], collections.Counter()
    znalezione = set()
    p = subprocess.Popen(["zstdcat", KAT + plik], stdout=subprocess.PIPE)
    for linia in p.stdout:
        i = linia.rfind(b'"danaco_id": ')
        if i < 0: continue
        j = i + 13; k = j
        while k < len(linia) and 48 <= linia[k] <= 57: k += 1
        if k == j: continue
        did = int(linia[j:k])
        row = wiersze.get(did)
        if row is None and did % 20 != 0:
            continue
        t = json.loads(linia)
        tekst = t.get("tekst") or ""
        if row is not None:
            znalezione.add(did)
            w = ocen(row, tekst, t.get("sciezka"), True)
            w.update({"danaco_id": did, "id_pliku_tresci": t.get("id"), "plik": plik, "zrodlo_tresci": t.get("zrodlo"), "grupa": row["grupa"],
                      "data_stara": row["data_wyroku"], "sygnatura_stara": row["sygnatura"], "wada_stara": "data-rozna-od-tresci"})
            if w["decyzja"] == "popraw": w["wada_nowa"] = None
            elif w["decyzja"] == "zachowaj":
                w["wada_nowa"] = None if w["powod"] == "naglowek-dnia" else "data-niepotwierdzona-po-rozprawie"
            else: w["wada_nowa"] = "data-rozna-od-tresci"
            wyniki.append(w)
        else:
            r0 = {"data_wyroku": t.get("data_wyroku"), "sygnatura": t.get("sygnatura"), "sygnatura_norm": t.get("sygnatura_norm")}
            w = ocen(r0, tekst, t.get("sciezka"), False)
            zm = w["decyzja"] == "popraw" and w["data_nowa"] != r0["data_wyroku"]
            zm_bez = w["decyzja_bez_naglowka"] == "popraw" and w["data_bez_naglowka"] != r0["data_wyroku"]
            kontrola[("razem", t.get("zrodlo"))] += 1
            kontrola[("zmiana_z_naglowkiem", t.get("zrodlo"), w["powod"] if zm else "-")] += 1
            kontrola[("zmiana_bez_naglowka", t.get("zrodlo"), w["powod_bez_naglowka"] if zm_bez else "-")] += 1
            kontrola[("nierozstrzygniete", t.get("zrodlo"), w["decyzja_bez_naglowka"] == "nierozstrzygniete")] += 1
            if zm_bez and kontrola[("przyklad",)] < 30:
                kontrola[("przyklad",)] += 1
                kontrola[("przyklad", did, r0["data_wyroku"], w["data_bez_naglowka"], w["powod_bez_naglowka"], w["naglowek_dnia"])] += 1
    brak = [d for d in wiersze if d not in znalezione]
    return plik, wyniki, kontrola, brak


def main():
    per_plik = collections.defaultdict(dict); poza = collections.Counter()
    for l in open("rozne.jsonl"):
        r = json.loads(l)
        if r["organ"] not in ("WSA", "NSA"):
            poza[("inny-organ", r["organ"])] += 1; continue
        g = grupa(r)
        if g not in ZAKRES:
            poza[("poza-zakresem-grupa", g)] += 1; continue
        per_plik[r["plik"]][r["danaco_id"]] = {"data_wyroku": r["data_wyroku"], "sygnatura": r["sygnatura"], "sygnatura_norm": r["sygnatura_norm"],
                                                "odczyty_daty": r["odczyty_daty"], "grupa": g}
    pliki = sorted(per_plik, key=lambda p: -os.path.getsize(KAT + p) if os.path.exists(KAT + p) else 0)
    stan = {"pliki_razem": len(pliki), "pliki_gotowe": [], "rekordow_w_zakresie": sum(len(v) for v in per_plik.values()), "poza": {str(k): v for k, v in poza.items()}}
    kontrola = collections.Counter(); brak = []
    with open("korekty-dat.jsonl.czesc", "w") as out, Pool(4) as pool:
        for plik, wyniki, kon, br in pool.imap_unordered(praca, [(p, per_plik[p]) for p in pliki]):
            for w in wyniki: out.write(json.dumps(w, ensure_ascii=False) + "\n")
            out.flush()
            kontrola.update(kon); brak.extend(br)
            stan["pliki_gotowe"].append(plik)
            stan["zapisanych_korekt"] = stan.get("zapisanych_korekt", 0) + len(wyniki)
            stan["brak_w_pliku_tresci"] = len(brak)
            stan["pliki_pozostale"] = [p for p in pliki if p not in stan["pliki_gotowe"]]
            json.dump(stan, open("naprawa-stan.json", "w"), ensure_ascii=False, indent=1)
            json.dump({str(k): v for k, v in kontrola.items()}, open("kontrola-falszywych-zmian.json", "w"), ensure_ascii=False, indent=1)
            if datetime.datetime.now(datetime.timezone.utc) > TERMIN:
                pool.terminate(); stan["przerwano_terminem"] = True
                json.dump(stan, open("naprawa-stan.json", "w"), ensure_ascii=False, indent=1); break
    json.dump(brak, open("brak-w-plikach-tresci.json", "w"))
    os.replace("korekty-dat.jsonl.czesc", "korekty-dat.jsonl")
    stan["zakonczono"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    json.dump(stan, open("naprawa-stan.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

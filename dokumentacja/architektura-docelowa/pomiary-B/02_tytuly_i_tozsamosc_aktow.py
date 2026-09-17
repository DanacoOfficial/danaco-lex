"""Pomiar: czy tytuł aktu mieści się w 100 znakach reguły wektorowania i ile powiązań da się przełożyć na ELI.

Wejście: zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl, akty/akty.0001.jsonl.zst, akty/akty_aliasy.0001.jsonl.zst,
         powiazania/orzeczenie_przepisy.*.jsonl.zst (tylko pola akt_skrot i numer)
Wyjście: wyniki/02_tytuly_i_tozsamosc_aktow.json
"""
import json, os, re, subprocess, glob, statistics, time
from collections import Counter

W = "/danaco/projekty/danaco-lex/zrodla/wyciag"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wyniki")
t0 = time.time()
wynik = {}

def wiersze(p):
    return subprocess.run(["zstd", "-dcq", p], capture_output=True).stdout.splitlines()

akty = [json.loads(l) for l in open(f"{W}/akty-wykaz.jsonl", "rb")]
re_data = re.compile(r"\s+z dnia\s+\d{1,2}\s+\S+\s+\d{4}\s*r\.?", re.I)
re_przedmiot = re.compile(r"^(.*?)(\s+[-–]\s+|\s+w sprawie\s+|\s+o\s+|\s+w przedmiocie\s+)(.*)$", re.I)

def warianty(t):
    t = (t or "").strip().rstrip(".")
    bez_daty = re_data.sub("", t, count=1)
    m = re_przedmiot.match(bez_daty)
    przedmiot = (m.group(3) if m else bez_daty).strip()
    return t, bez_daty, przedmiot

def rozklad(lista):
    d = [len(x) for x in lista]
    return {"aktow": len(d), "mediana": statistics.median(d), "p90": sorted(d)[int(len(d) * 0.9)],
            "udzial_ponad_100": round(sum(x > 100 for x in d) / len(d), 4)}

for nazwa, zbior in (("wszystkie", akty), ("w_mocy", [a for a in akty if a.get("w_mocy")]),
                     ("w_mocy_ustawy_i_rozporzadzenia", [a for a in akty if a.get("w_mocy") and a.get("typ") in ("Ustawa", "Rozporządzenie")])):
    pel, bd, prz = zip(*(warianty(a["tytul"]) for a in zbior))
    wynik[f"tytul_pelny_{nazwa}"] = rozklad(pel)
    wynik[f"tytul_bez_daty_{nazwa}"] = rozklad(bd)
    wynik[f"przedmiot_{nazwa}"] = rozklad(prz)

# przekład oznaczeń aktu z powiązań na ELI
eli_z_adresu = {}
for a in akty:
    eli_z_adresu[a["adres_publikacyjny"]] = a["eli"]
    for p in a.get("pozycje_lancucha") or []:
        eli_z_adresu.setdefault(p.get("adres_publikacyjny"), a["eli"])
eli_zbior = {a["eli"] for a in akty}
for p_ in akty:
    for p in p_.get("pozycje_lancucha") or []:
        eli_zbior.add(p["eli"])
stare = {}
for l in wiersze(f"{W}/akty/akty.0001.jsonl.zst"):
    d = json.loads(l)
    stare[d["skrot"]] = d
aliasy = {}
for l in wiersze(f"{W}/akty/akty_aliasy.0001.jsonl.zst"):
    d = json.loads(l)
    aliasy[list(d.values())[0]] = d
wynik["przyklad_aliasu"] = list(aliasy.values())[:2]
re_isap = re.compile(r"^W(DU|MP)(\d{4})(\d{3})(\d{4})$")
re_eli = re.compile(r"^(DU|MP)/(\d{4})/(\d+)$")

def przeloz(s):
    if not s:
        return "brak"
    if re_eli.match(s):
        return "eli" if s in eli_zbior else "eli-spoza-rejestru"
    m = re_isap.match(s)
    if m:
        pub = "Dz.U." if m.group(1) == "DU" else "M.P."
        nr = int(m.group(3)); poz = int(m.group(4))
        adres = f"{pub} {m.group(2)} nr {nr} poz. {poz}" if nr else f"{pub} {m.group(2)} poz. {poz}"
        return "isap" if adres in eli_z_adresu else "isap-bez-dopasowania"
    if s in stare:
        pub = stare[s].get("publikator") or ""
        return "skrot-z-tabeli-aktow"
    if "-" in s and s.upper() == s:
        return "tytul-wersalikami"
    return "nierozpoznane"

formy = Counter()
powiazan_formy = Counter()
numery = Counter()
for plik in sorted(glob.glob(f"{W}/powiazania/orzeczenie_przepisy.*.jsonl.zst")):
    for l in wiersze(plik):
        d = json.loads(l)
        s = d.get("akt_skrot")
        formy[s] += 1
for s, n in formy.items():
    powiazan_formy[przeloz(s)] += n
wynik["powiazania_wg_przekladu_oznaczenia_aktu"] = dict(powiazan_formy)
wynik["oznaczen_aktu_roznych"] = len(formy)
wynik["oznaczen_wg_przekladu"] = dict(Counter(przeloz(s) for s in formy))
wynik["czas_s"] = round(time.time() - t0, 1)
json.dump(wynik, open(os.path.join(OUT, "02_tytuly_i_tozsamosc_aktow.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps(wynik, ensure_ascii=False, indent=1))

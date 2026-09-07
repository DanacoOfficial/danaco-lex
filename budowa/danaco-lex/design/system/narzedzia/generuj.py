#!/usr/bin/env python3
"""Generator wyjsc tokenow Danaco LEX.

Zrodlo: zrodlo/tokeny.json (format W3C Design Tokens).
Wyjscia (katalog wyjscie/): tokeny.css, tailwind.preset.js, tokens.ts,
figma.variables.json, paleta.ase, tablica-tokenow.html.

Zadne wyjscie nie jest edytowane recznie. Kontrola w CI porownuje sumy
kontrolne wyjsc z sumami wygenerowanymi z aktualnego zrodla.
"""
import json
import os
import re
import struct
import hashlib

KAT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZRODLO = os.path.join(KAT, "zrodlo", "tokeny.json")
WYJSCIE = os.path.join(KAT, "wyjscie")

NAGLOWEK = ("Plik wygenerowany z zrodlo/tokeny.json przez narzedzia/generuj.py. "
            "Nie edytowac recznie.")

# Przypisanie tokenu do warstwy wlasnosci (rozdzial C-01 karty kierunkowej).
WLASNE = ("stan-", "kotwica", "trafienie", "measure-", "gestosc-")
RODZINNE = ("znak-",)


def warstwa(nazwa):
    if nazwa.startswith(RODZINNE):
        return "rodzinna"
    return "wlasna" if nazwa.startswith(WLASNE) else "wspolna"


# ---------------------------------------------------------------- kolorymetria
def hex_na_rgb(v):
    v = v.strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", v)
    if m:
        h = m.group(1)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*[\d.]+\s*)?\)", v)
    if m:
        return tuple(int(m.group(i)) for i in (1, 2, 3))
    return None


def krycie(v):
    m = re.fullmatch(r"rgba\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*([\d.]+)\s*\)", v.strip())
    return float(m.group(1)) if m else 1.0


def luminancja(rgb):
    def kanal(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (kanal(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontrast(rgb1, rgb2):
    l1, l2 = luminancja(rgb1), luminancja(rgb2)
    jasniej, ciemniej = max(l1, l2), min(l1, l2)
    return (jasniej + 0.05) / (ciemniej + 0.05)


# ---------------------------------------------------------------- wczytanie
def wczytaj():
    with open(ZRODLO, encoding="utf-8") as f:
        dane = json.load(f)
    plaskie = []
    for grupa, zawartosc in dane.items():
        if grupa.startswith("$") or grupa == "meta":
            continue
        for nazwa, token in zawartosc.items():
            plaskie.append({
                "grupa": grupa,
                "nazwa": nazwa,
                "wartosc": token["$value"],
                "typ": token["$type"],
                "warstwa": warstwa(nazwa),
            })
    return dane, plaskie


# ---------------------------------------------------------------- wyjscia
PRZEDROSTEK = {
    "kolor": "color", "typografia": "font", "promien": "radius",
    "cien": "shadow", "ruch": "", "warstwa": "z", "uklad": "",
    "tryb-ciemny": "color",
}


def zmienna(t):
    p = PRZEDROSTEK[t["grupa"]]
    return "--{}{}".format(p + "-" if p else "", t["nazwa"])


def pisz_css(dane, plaskie):
    w = ["/* {} */".format(NAGLOWEK),
         "/* Danaco LEX — tokeny projektowe, wersja {} */".format(dane["meta"]["wersja"]),
         "", ":root {"]
    biezaca = None
    for t in [x for x in plaskie if x["grupa"] != "tryb-ciemny"]:
        if t["grupa"] != biezaca:
            biezaca = t["grupa"]
            w.append("\n  /* --- {} --- */".format(biezaca))
        w.append("  {}: {};".format(zmienna(t), t["wartosc"]))
    w.append("}")
    ciemne = [t for t in plaskie if t["grupa"] == "tryb-ciemny"]
    if ciemne:
        deklaracje = "\n".join("  {}: {};".format(zmienna(t), t["wartosc"]) for t in ciemne)
        w.append("""
/* Tryb ciemny — zamiana rol powierzchni, nie inwersja palety (pozycja C-09).
   Blok pierwszy obsluguje ustawienie systemowe, drugi jawny wybor uzytkownika. */
@media (prefers-color-scheme: dark) {
  :root:not([data-motyw="jasny"]) {
""" + deklaracje + """
  }
}
:root[data-motyw="ciemny"] {
""" + deklaracje + """
}""")
    w.append("""
/* Gestosc widoku — ustawienia sterowane atrybutem (pozycja C-08). */
[data-gestosc="zwarta"] {
  --gestosc-wiersz: 32px;
  --gestosc-padding-y: 8px;
  --gestosc-padding-x: 12px;
}
[data-gestosc="przestronna"] {
  --gestosc-wiersz: 48px;
  --gestosc-padding-y: 16px;
  --gestosc-padding-x: 20px;
}""")
    zapisz("tokeny.css", "\n".join(w) + "\n")


def pisz_tailwind(plaskie):
    kolory = {t["nazwa"]: "var({})".format(zmienna(t)) for t in plaskie if t["grupa"] == "kolor"}
    promienie = {t["nazwa"]: "var({})".format(zmienna(t)) for t in plaskie if t["grupa"] == "promien"}
    cienie = {t["nazwa"]: "var({})".format(zmienna(t)) for t in plaskie if t["grupa"] == "cien"}
    # Przelomy nie moga byc wlasnosciami niestandardowymi: CSS nie pozwala uzyc
    # var() w zapytaniu medialnym. Jedynym zrodlem pozostaje tokeny.json, a tutaj
    # wychodza jako `screens` Tailwinda — czyli w postaci, ktorej narzedzie uzywa
    # do zbudowania zapytan. Zgodnosc literalow w CSS pilnuje kontrola przelomow.
    przelomy = {t["nazwa"].replace("przelom-", ""): t["wartosc"]
                for t in plaskie if t["nazwa"].startswith("przelom-")}
    ekrany = {n: {"max": w} for n, w in przelomy.items()}
    tresc = ("// {}\nmodule.exports = {{\n  theme: {{\n    screens: {},\n    extend: {{\n"
             "      colors: {},\n      borderRadius: {},\n      boxShadow: {},\n"
             "    }},\n  }},\n}};\n").format(
        NAGLOWEK,
        json.dumps(ekrany, ensure_ascii=False, indent=6),
        json.dumps(kolory, ensure_ascii=False, indent=8),
        json.dumps(promienie, ensure_ascii=False, indent=8),
        json.dumps(cienie, ensure_ascii=False, indent=8))
    zapisz("tailwind.preset.js", tresc)


def stala(nazwa):
    czesci = re.split(r"[-.]", nazwa)
    return czesci[0] + "".join(c.capitalize() for c in czesci[1:])


def pisz_ts(plaskie):
    w = ["// {}".format(NAGLOWEK), "",
         "export const tokeny = {"]
    for grupa in ("kolor", "typografia", "promien", "cien", "ruch", "warstwa", "uklad"):
        w.append("  {}: {{".format(grupa))
        for t in [x for x in plaskie if x["grupa"] == grupa]:
            w.append("    {}: {},".format(stala(t["nazwa"]), json.dumps(t["wartosc"], ensure_ascii=False)))
        w.append("  },")
    w.append("} as const;")
    w.append("")
    w.append("export type NazwaKoloru = keyof typeof tokeny.kolor;")
    zapisz("tokens.ts", "\n".join(w) + "\n")


def pisz_figma(dane, plaskie):
    zmienne = []
    for t in plaskie:
        zmienne.append({
            "name": "{}/{}".format(t["grupa"], t["nazwa"]),
            "type": "COLOR" if t["typ"] == "color" else "STRING",
            "value": t["wartosc"],
            "scopes": ["ALL_SCOPES"],
            "codeSyntax": {"WEB": "var({})".format(zmienna(t))},
            "opis": "warstwa: {}".format(t["warstwa"]),
        })
    zapisz("figma.variables.json", json.dumps(
        {"uwaga": NAGLOWEK, "wersja": dane["meta"]["wersja"],
         "collection": "Danaco LEX", "variables": zmienne},
        ensure_ascii=False, indent=2) + "\n")


def pisz_ase(plaskie):
    """Paleta Adobe Swatch Exchange — barwy pelne (bez krycia), do druku."""
    wpisy = []
    for t in plaskie:
        if t["grupa"] != "kolor":
            continue
        rgb = hex_na_rgb(t["wartosc"])
        if rgb is None or krycie(t["wartosc"]) < 1.0:
            continue
        wpisy.append((t["nazwa"], rgb))
    bufor = bytearray(b"ASEF" + struct.pack(">HHI", 1, 0, len(wpisy)))
    for nazwa, (r, g, b) in wpisy:
        etykieta = nazwa.encode("utf-16-be") + b"\x00\x00"
        ciało = struct.pack(">H", len(nazwa) + 1) + etykieta
        ciało += b"RGB " + struct.pack(">fff", r / 255.0, g / 255.0, b / 255.0)
        ciało += struct.pack(">H", 0)
        bufor += struct.pack(">HI", 1, len(ciało)) + ciało
    with open(os.path.join(WYJSCIE, "paleta.ase"), "wb") as f:
        f.write(bytes(bufor))
    return len(wpisy)


# ---------------------------------------------------------------- tablica
PARY = [
    ("text-light", "brand-900"), ("brand-700", "bg-surface"),
    ("brand-700", "bg-page"), ("brand-400", "brand-900"),
    ("brand-gold", "brand-900"), ("brand-gold", "bg-surface"),
    ("brand-gold", "bg-page"), ("text-primary", "bg-page"),
    ("text-secondary", "bg-page"), ("text-muted", "bg-surface"),
    ("stan-uchylony", "bg-surface"), ("stan-przyszly", "bg-page"),
    ("znak-rama-na-jasnym", "bg-page"), ("znak-rama-na-jasnym", "bg-surface"),
    ("znak-rama-na-ciemnym", "brand-900"),
]


# Pary zlozone: tresc na tle polprzezroczystym nalozonym na podloze.
# Tu systemy ciche zawodza — plakietka wyglada tak samo na bieli i na kremie,
# a kontrast jest inny.
PARY_ZLOZONE = [
    ("kotwica", "kotwica-bg", "bg-surface"),
    ("kotwica", "kotwica-bg", "bg-page"),
    ("stan-obowiazujacy", "stan-obowiazujacy-bg", "bg-surface"),
    ("stan-obowiazujacy", "stan-obowiazujacy-bg", "bg-page"),
    ("stan-uchylony", "stan-uchylony-bg", "bg-surface"),
    ("stan-uchylony", "stan-uchylony-bg", "bg-page"),
    ("stan-przyszly", "stan-przyszly-bg", "bg-surface"),
    ("stan-przyszly", "stan-przyszly-bg", "bg-page"),
    ("stan-archiwalny", "stan-archiwalny-bg", "bg-surface"),
    ("stan-archiwalny", "stan-archiwalny-bg", "bg-page"),
]


PARY_CIEMNE = [
    ("text-primary", "bg-page"), ("text-secondary", "bg-page"),
    ("text-muted", "bg-surface"), ("brand-primary", "bg-page"),
    ("brand-gold", "bg-page"), ("stan-uchylony", "bg-page"),
    ("stan-obowiazujacy", "bg-page"), ("kotwica", "bg-surface"),
]


def pisz_tablice(dane, plaskie):
    mapa = {t["nazwa"]: t["wartosc"] for t in plaskie if t["grupa"] == "kolor"}
    ciemne = {t["nazwa"]: t["wartosc"] for t in plaskie if t["grupa"] == "tryb-ciemny"}
    wiersze = []
    for tresc, tlo in PARY:
        rgb1, rgb2 = hex_na_rgb(mapa[tresc]), hex_na_rgb(mapa[tlo])
        k = kontrast(rgb1, rgb2)
        prog = 3.0 if tresc in ("brand-gold", "znak-rama-na-jasnym",
                                "znak-rama-na-ciemnym") else 4.5
        werdykt = "spełnia" if k >= prog else "ZABRONIONE"
        wiersze.append((tresc, tlo, mapa[tresc], mapa[tlo], k, prog, werdykt))

    wiersze_c = []
    for tresc, tlo in PARY_CIEMNE:
        w1 = ciemne.get(tresc, mapa.get(tresc))
        w2 = ciemne.get(tlo, mapa.get(tlo))
        rgb1, rgb2 = hex_na_rgb(w1), hex_na_rgb(w2)
        if rgb1 is None or rgb2 is None:
            continue
        # barwa z kryciem lezy na tle tla — mieszanie przed pomiarem
        a = krycie(w1)
        if a < 1.0:
            rgb1 = tuple(round(a * c1 + (1 - a) * c2) for c1, c2 in zip(rgb1, rgb2))
        k = kontrast(rgb1, rgb2)
        prog = 3.0 if tresc in ("brand-gold", "brand-primary") else 4.5
        wiersze_c.append((tresc, tlo, w1, w2, k, prog,
                          "spełnia" if k >= prog else "ZABRONIONE"))

    wiersze_z = []
    for tresc, plakietka, podloze in PARY_ZLOZONE:
        rgb_t = hex_na_rgb(mapa[tresc])
        rgb_pl = hex_na_rgb(mapa[plakietka])
        rgb_po = hex_na_rgb(mapa[podloze])
        if None in (rgb_t, rgb_pl, rgb_po):
            continue
        a = krycie(mapa[plakietka])
        tlo = tuple(round(a * c1 + (1 - a) * c2) for c1, c2 in zip(rgb_pl, rgb_po))
        k = kontrast(rgb_t, tlo)
        wiersze_z.append((tresc, "{} na {}".format(plakietka, podloze), mapa[tresc],
                          "#{:02X}{:02X}{:02X}".format(*tlo), k, 4.5,
                          "spełnia" if k >= 4.5 else "ZABRONIONE"))

    def komorki(w):
        klasa = "ok" if w[6] == "spełnia" else "zle"
        return ("<tr><td><code>{0}</code></td><td><code>{1}</code></td>"
                "<td><span class=\"probka\" style=\"background:{3};color:{2}\">Aa</span></td>"
                "<td class=\"num\">{4:.2f} : 1</td><td class=\"num\">{5:.1f}</td>"
                "<td class=\"{7}\">{6}</td></tr>").format(*w, klasa)

    tokeny_html = "\n".join(
        "<tr><td><code>{}</code></td><td><code>{}</code></td><td>{}</td><td>{}</td></tr>".format(
            zmienna(t), t["wartosc"].replace("<", "&lt;"), t["typ"], t["warstwa"])
        for t in plaskie)

    html = """<!doctype html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tablica tokenów Danaco LEX</title>
<link rel="stylesheet" href="tokeny.css">
<style>
body{{margin:0;background:var(--color-bg-page);color:var(--color-text-primary);
  font-family:var(--font-ui);font-size:14px;line-height:1.6}}
main{{max-width:1080px;margin:0 auto;padding:48px 24px 80px}}
h1{{font-family:var(--font-display);font-weight:700;font-size:38px;margin:0 0 6px}}
h2{{font-family:var(--font-display);font-weight:700;font-size:24px;margin:40px 0 12px}}
p.meta{{font-family:var(--font-legal);font-size:12px;color:var(--color-text-muted);margin:0}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin-top:8px}}
th,td{{text-align:left;padding:8px 12px 8px 0;border-bottom:1px solid var(--color-border-subtle);vertical-align:middle}}
th{{font-size:10px;letter-spacing:.12em;text-transform:uppercase;color:var(--color-text-muted)}}
code{{font-family:var(--font-legal);font-size:11.5px}}
.num{{font-variant-numeric:tabular-nums;font-family:var(--font-legal);font-size:12px}}
.ok{{color:var(--color-success);font-weight:600}}
.zle{{color:var(--color-error);font-weight:700}}
.probka{{display:inline-block;padding:4px 12px;border-radius:6px;font-family:var(--font-display);font-weight:700}}
.przewin{{overflow-x:auto}}
</style></head><body><main>
<h1>Tablica tokenów Danaco LEX</h1>
<p class="meta">{naglowek} · wersja {wersja} · {liczba} tokenów</p>
<h2>Kontrast dopuszczonych par</h2>
<div class="przewin"><table>
<tr><th>Treść</th><th>Tło</th><th>Próbka</th><th>Kontrast</th><th>Próg</th><th>Werdykt</th></tr>
{kontrasty}
</table></div>
<h2>Kontrast na tłach półprzezroczystych</h2>
<p class="meta">Plakietka wygląda tak samo na bieli i na kremie — kontrast jest inny. Wartość tła to barwa po złożeniu.</p>
<div class="przewin"><table>
<tr><th>Treść</th><th>Tło złożone</th><th>Próbka</th><th>Kontrast</th><th>Próg</th><th>Werdykt</th></tr>
{kontrasty_zlozone}
</table></div>
<h2>Kontrast w trybie ciemnym</h2>
<div class="przewin"><table>
<tr><th>Treść</th><th>Tło</th><th>Próbka</th><th>Kontrast</th><th>Próg</th><th>Werdykt</th></tr>
{kontrasty_ciemne}
</table></div>
<h2>Wykaz tokenów</h2>
<div class="przewin"><table>
<tr><th>Zmienna CSS</th><th>Wartość</th><th>Typ</th><th>Warstwa</th></tr>
{tokeny}
</table></div>
</main></body></html>
""".format(naglowek=NAGLOWEK, wersja=dane["meta"]["wersja"], liczba=len(plaskie),
           kontrasty="\n".join(komorki(w) for w in wiersze),
           kontrasty_ciemne="\n".join(komorki(w) for w in wiersze_c),
           kontrasty_zlozone="\n".join(komorki(w) for w in wiersze_z),
           tokeny=tokeny_html)
    zapisz("tablica-tokenow.html", html)
    return wiersze + wiersze_z + wiersze_c


def zapisz(nazwa, tresc):
    with open(os.path.join(WYJSCIE, nazwa), "w", encoding="utf-8") as f:
        f.write(tresc)


def main():
    os.makedirs(WYJSCIE, exist_ok=True)
    dane, plaskie = wczytaj()
    pisz_css(dane, plaskie)
    pisz_tailwind(plaskie)
    pisz_ts(plaskie)
    pisz_figma(dane, plaskie)
    barw = pisz_ase(plaskie)
    wiersze = pisz_tablice(dane, plaskie)

    sumy = {}
    for nazwa in sorted(os.listdir(WYJSCIE)):
        if nazwa == "sumy.json":
            continue
        with open(os.path.join(WYJSCIE, nazwa), "rb") as f:
            sumy[nazwa] = hashlib.sha256(f.read()).hexdigest()
    zapisz("sumy.json", json.dumps(sumy, ensure_ascii=False, indent=2) + "\n")

    print("tokenow: {}  wyjsc: {}  barw w palecie ASE: {}".format(
        len(plaskie), len(sumy), barw))
    zabronione = [w for w in wiersze if w[6] != "spełnia"]
    for w in zabronione:
        print("  ZABRONIONE: {} na {} — {:.2f} : 1 (prog {:.1f})".format(w[0], w[1], w[4], w[5]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

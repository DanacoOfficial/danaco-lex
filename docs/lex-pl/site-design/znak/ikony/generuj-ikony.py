#!/usr/bin/env python3
"""Zestaw ikon Danaco LEX.

Siatka 24 x 24, linia 1,6, konce i laczenia zaokraglone, pole bezpieczne 1 j.
Ikony sa jednobarwne i dziedzicza barwe tekstu (currentColor) — nie zawieraja
wlasnej barwy, wiec przechodza kontrole literalow.

Wyjscia: svg/<nazwa>.svg, WYKAZ.md, arkusz.html (arkusz kontrolny).
"""
import json
import os

KAT = os.path.dirname(os.path.abspath(__file__))
SVG = os.path.join(KAT, "svg")

# (nazwa, grupa, opis, sciezki)
IKONY = [
    # --- akty i jednostki redakcyjne ---
    ("akt", "akty", "akt prawny", "M6 3h9l4 4v14H6z M15 3v4h4 M9 12h7 M9 16h5"),
    ("akt-uchylony", "akty", "akt uchylony", "M6 3h9l4 4v14H6z M15 3v4h4 M9 11l6 6 M15 11l-6 6"),
    ("akt-przyszly", "akty", "akt wchodzący w życie", "M6 3h9l4 4v14H6z M15 3v4h4 M12 11v3l2 1"),
    ("jednostka", "akty", "jednostka redakcyjna", "M4 6h16 M4 12h10 M4 18h13 M17 12h.01 M19 10a2 2 0 110 4 2 2 0 010-4"),
    ("ustep", "akty", "ustęp", "M5 5h14 M5 10h14 M5 15h9 M5 20h6"),
    ("paragraf", "akty", "paragraf", "M15 7a3 3 0 00-6 0c0 3.4 6 3 6 6.4a3 3 0 01-6 0 M15 10.6a3 3 0 00-6 0c0 3.4 6 3 6 6.4a3 3 0 01-6 0"),
    ("zalacznik", "akty", "załącznik", "M17 8.5V16a5 5 0 01-10 0V7a3.5 3.5 0 017 0v8.5a1.75 1.75 0 01-3.5 0V8.5"),
    ("dziennik", "akty", "pozycja dziennika", "M4 5h16v14H4z M4 9h16 M8 5v14"),
    # --- czas i wersje ---
    ("wersja", "czas", "wersja czasowa", "M12 4a8 8 0 108 8 M12 7v5l3 2 M20 4v4h-4"),
    ("os-wersji", "czas", "oś wersji", "M4 12h16 M8 9v6 M14 9v6 M19 9v6"),
    ("porownanie", "czas", "porównanie brzmień", "M4 5h7v14H4z M13 5h7v14h-7z M6 9h3 M15 9h3 M6 13h3 M15 13h3"),
    ("data-odniesienia", "czas", "data odniesienia", "M5 6h14v14H5z M5 10h14 M9 4v4 M15 4v4 M12 14h.01"),
    ("historia", "czas", "historia zmian", "M4 12a8 8 0 108-8 M4 8v4h4 M12 8v4l3 2"),
    ("archiwum", "czas", "wersja archiwalna", "M3 6h18v4H3z M5 10v10h14V10 M10 14h4"),
    # --- stan prawny ---
    ("obowiazuje", "stan", "obowiązujący", "M12 3l8 4v6c0 4-3.4 7-8 8-4.6-1-8-4-8-8V7z M9 12l2 2 4-4"),
    ("uchylony", "stan", "uchylony", "M12 3l8 4v6c0 4-3.4 7-8 8-4.6-1-8-4-8-8V7z M9 9l6 6 M15 9l-6 6"),
    ("wejdzie-w-zycie", "stan", "wejdzie w życie", "M12 3l8 4v6c0 4-3.4 7-8 8-4.6-1-8-4-8-8V7z M12 8v4l3 2"),
    ("zmieniony", "stan", "zmieniony", "M12 3l8 4v6c0 4-3.4 7-8 8-4.6-1-8-4-8-8V7z M9 13l3-3 3 3"),
    # --- orzecznictwo ---
    ("orzeczenie", "orzecznictwo", "orzeczenie", "M12 4v16 M5 9h14 M7 9l-2.4 5a3 3 0 004.8 0z M17 9l-2.4 5a3 3 0 004.8 0z M9 20h6"),
    ("teza", "orzecznictwo", "teza orzeczenia", "M5 5h14v11H9l-4 4z M9 9h6 M9 12h4"),
    ("sad", "orzecznictwo", "sąd", "M4 20h16 M6 20V10 M10 20V10 M14 20V10 M18 20V10 M3 10h18L12 4z"),
    ("sygnatura", "orzecznictwo", "sygnatura", "M4 5h16v14H4z M7 9h4 M7 12h10 M7 15h7 M14 9h3"),
    ("glosa", "orzecznictwo", "glosa i komentarz", "M4 5h16v10H12l-4 4v-4H4z M8 9h8 M8 12h5"),
    ("uchwala", "orzecznictwo", "uchwała", "M6 4h12v16H6z M9 9h6 M9 13h6 M9 17h3"),
    # --- wyszukiwanie ---
    ("szukaj", "wyszukiwanie", "wyszukiwanie", "M11 4.5a6.5 6.5 0 110 13 6.5 6.5 0 010-13 M15.6 15.6l4.4 4.4"),
    ("pytanie", "wyszukiwanie", "pytanie w języku naturalnym", "M4 4h16v12H11l-4.5 4v-4H4z M10 8.4a2.2 2.2 0 013.6 1.7c0 1.5-1.6 1.6-1.6 2.7 M12 14.4h.01"),
    ("kotwica", "wyszukiwanie", "kotwica źródła", "M10 13a4 4 0 006 .5l2-2a4 4 0 10-5.7-5.7L11 7 M14 11a4 4 0 00-6-.5l-2 2A4 4 0 109.7 18l1.3-1.3"),
    ("pokrycie", "wyszukiwanie", "pokrycie źródłami", "M4 15h3v4H4z M9 11h3v8H9z M14 8h3v11h-3z M19 5h1v14h-1z"),
    ("fasety", "wyszukiwanie", "fasety", "M4 6h16 M7 12h10 M10 18h4"),
    ("zakres", "wyszukiwanie", "zakres wyszukiwania", "M5 4h14v5H5z M5 12h14v8H5z M8 16h8"),
    # Kafel dziedziny prawa (D-08 makiet, "Dziedziny prawa" karty). Zestaw nie mial
    # znaku dla zbioru tematycznego, wiec ekrany rysowaly go wlasnym ksztaltem —
    # patrz kontrola-ikon.py i decyzja 29 dziennika.
    ("dziedzina", "wyszukiwanie", "dziedzina prawa", "M4 7h16v13H4z M9 7V4h6v3 M4 12h16"),
    ("trafienie", "wyszukiwanie", "trafienie w treści", "M4 7h16 M4 12h7 M13 12h7 M4 17h16 M11 10v4"),
    ("brak-podstawy", "wyszukiwanie", "brak podstawy", "M4 15h3v4H4z M9 11h3v8H9z M15 6l6 6 M21 6l-6 6"),
    # --- praca z tekstem ---
    ("cytat", "tekst", "cytowanie", "M8 7c-2 0-3 1.4-3 3.2S6.2 13 7.6 13c-.2 2-1.4 3-2.6 3.4 M17 7c-2 0-3 1.4-3 3.2s1.2 2.8 2.6 2.8c-.2 2-1.4 3-2.6 3.4"),
    ("kopiuj", "tekst", "kopiuj", "M8 8h11v11H8z M5 16V5h11"),
    ("pobierz", "tekst", "pobierz plik", "M12 4v10 M8 11l4 4 4-4 M5 19h14"),
    ("pdf", "tekst", "eksport PDF", "M6 3h9l4 4v14H6z M15 3v4h4 M9 15h1.6a1.4 1.4 0 000-2.8H9V18"),
    ("drukuj", "tekst", "drukuj", "M7 8V4h10v4 M5 8h14v7h-3v5H8v-5H5z M9 16h6"),
    ("adres-trwaly", "tekst", "adres trwały wersji", "M8 7H6a4 4 0 000 8h2 M16 7h2a4 4 0 010 8h-2 M9.5 11h5 M12 17.5v3 M10 20.5h4"),
    ("gestosc", "tekst", "gęstość widoku", "M4 6h16 M4 10h16 M4 14h16 M4 18h16"),
    ("zaznacz", "tekst", "zaznaczenie fragmentu", "M4 18l3-9 3 9 M5 15h4 M13 7h7 M13 12h7 M13 17h4"),
    # --- interfejs ---
    ("panel-kontekstu", "interfejs", "panel kontekstu", "M4 5h16v14H4z M15 5v14"),
    ("nawigacja", "interfejs", "nawigacja aktu", "M4 5h16v14H4z M9 5v14 M6 9h1.5 M6 12h1.5"),
    ("rozwin", "interfejs", "rozwinięcie", "M8 10l4 4 4-4"),
    ("zwin", "interfejs", "zwinięcie", "M8 14l4-4 4 4"),
    ("zamknij", "interfejs", "zamknięcie", "M6 6l12 12 M18 6L6 18"),
    ("klawiatura", "interfejs", "skróty klawiaturowe", "M3 7h18v10H3z M6 10h.01 M9 10h.01 M12 10h.01 M15 10h.01 M18 10h.01 M8 14h8"),
    ("zgloszenie", "interfejs", "zgłoszenie błędu", "M12 4l9 16H3z M12 10v4 M12 17h.01"),
    ("zastrzezenie", "interfejs", "granice systemu", "M12 4a8 8 0 100 16 8 8 0 000-16 M12 8v5 M12 16h.01"),
]

SZABLON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" '
           'fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
           'stroke-linejoin="round" role="img" aria-label="{opis}">\n'
           '  <title>{opis}</title>\n  <path d="{d}"/>\n</svg>\n')


def main():
    os.makedirs(SVG, exist_ok=True)
    grupy = {}
    for nazwa, grupa, opis, d in IKONY:
        with open(os.path.join(SVG, nazwa + ".svg"), "w", encoding="utf-8") as f:
            f.write(SZABLON.format(opis=opis, d=d))
        grupy.setdefault(grupa, []).append((nazwa, opis, d))

    wiersze = ["# Danaco LEX — wykaz ikon", "",
               "Siatka 24 × 24, linia 1,6, końce i łączenia zaokrąglone, pole bezpieczne 1 jednostka.",
               "Ikony dziedziczą barwę tekstu (`currentColor`) i nie zawierają własnej barwy.", "",
               "**[NIENEGOCJOWALNE]** Ikona nie zastępuje etykiety w nawigacji prawnej —",
               "występuje obok słowa, nigdy zamiast słowa.", "",
               "Razem: **{}** pozycji.".format(len(IKONY)), ""]
    karty = []
    for grupa in ("akty", "czas", "stan", "orzecznictwo", "wyszukiwanie", "tekst", "interfejs"):
        wiersze += ["## {}".format(grupa), "", "| Nazwa pliku | Znaczenie |", "|---|---|"]
        for nazwa, opis, d in grupy[grupa]:
            wiersze.append("| `svg/{}.svg` | {} |".format(nazwa, opis))
        wiersze.append("")
        karty.append('<h2>{}</h2><div class="siatka">'.format(grupa) + "".join(
            '<figure><svg viewBox="0 0 24 24" width="32" height="32" fill="none" '
            'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true"><path d="{}"/></svg>'
            '<figcaption>{}</figcaption></figure>'.format(d, nazwa)
            for nazwa, opis, d in grupy[grupa]) + "</div>")

    # sprite: jedno zrodlo dla dokumentow (<use href="#lx-ikona-...">)
    sprite = ['<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true">',
              "  <!-- Zestaw ikon Danaco LEX. Wytworzony przez generuj-ikony.py — nie",
              "       edytowac recznie. Uzycie:",
              '       <svg class="lx-ikona" style="--lx-ikona-bok:20px">'
              '<use href="#lx-ikona-akt"/></svg>',
              "       Ikony dziedzicza barwe tekstu; bok i grubosc kreski ustawiaja",
              "       wlasnosci --lx-ikona-bok i --lx-ikona-kreska. -->"]
    for nazwa, _, opis, d in IKONY:
        sprite.append('  <symbol id="lx-ikona-{}" viewBox="0 0 24 24"><title>{}</title>'
                      '<path d="{}"/></symbol>'.format(nazwa, opis, d))
    sprite.append("</svg>")
    with open(os.path.join(KAT, "sprite.svg"), "w", encoding="utf-8") as f:
        f.write("\n".join(sprite) + "\n")

    with open(os.path.join(KAT, "WYKAZ.json"), "w", encoding="utf-8") as f:
        json.dump({"siatka": 24, "kreska": 1.6, "razem": len(IKONY),
                   "pozycje": [{"nazwa": n, "grupa": g, "opis": o, "d": d}
                               for n, g, o, d in IKONY]},
                  f, ensure_ascii=False, indent=2)

    with open(os.path.join(KAT, "WYKAZ.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(wiersze))

    arkusz = """<!doctype html>
<html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Arkusz ikon Danaco LEX</title>
<link rel="stylesheet" href="../../design/system/wyjscie/tokeny.css">
<style>
body{margin:0;background:var(--color-bg-page);color:var(--color-text-primary);
  font-family:var(--font-ui);font-size:14px}
main{max-width:960px;margin:0 auto;padding:48px 24px 80px}
h1{font-family:var(--font-display);font-weight:700;font-size:40px;margin:0 0 6px}
h2{font-family:var(--font-display);font-weight:700;font-size:22px;margin:36px 0 12px;
  text-transform:capitalize}
p.meta{font-family:var(--font-legal);font-size:12px;color:var(--color-text-muted);margin:0}
.siatka{display:grid;grid-template-columns:repeat(auto-fill,minmax(112px,1fr));gap:12px}
figure{margin:0;background:var(--color-bg-surface);border:1px solid var(--color-border-subtle);
  border-radius:var(--radius-input);padding:14px 8px;display:grid;gap:8px;justify-items:center;
  color:var(--color-brand-700)}
figcaption{font-family:var(--font-legal);font-size:10px;color:var(--color-text-muted);
  text-align:center;word-break:break-word}
.ciemny{background:var(--color-bg-hero);border-radius:var(--radius-card);padding:20px;margin-top:36px}
.ciemny figure{background:transparent;border-color:var(--color-border-light);color:var(--color-brand-gold-hover)}
.ciemny figcaption{color:var(--color-text-light-muted)}
</style></head><body><main>
<h1>Arkusz ikon Danaco LEX</h1>
<p class="meta">POZYCJI · siatka 24 × 24 · linia 1,6 · currentColor</p>
KARTY
<div class="ciemny"><h2 style="color:var(--color-text-light)">Kontrola w kontrze</h2>
<div class="siatka">PROBKI</div></div>
</main></body></html>
"""
    probki = "".join(
        '<figure><svg viewBox="0 0 24 24" width="32" height="32" fill="none" stroke="currentColor" '
        'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="{}"/></svg><figcaption>{}</figcaption></figure>'.format(d, nazwa)
        for nazwa, grupa, opis, d in IKONY[:12])
    arkusz = arkusz.replace("KARTY", "\n".join(karty)).replace("PROBKI", probki)
    arkusz = arkusz.replace("POZYCJI", "{} pozycji".format(len(IKONY)))
    with open(os.path.join(KAT, "arkusz.html"), "w", encoding="utf-8") as f:
        f.write(arkusz)

    print("ikon: {}  grup: {}".format(len(IKONY), len(grupy)))
    for g, poz in grupy.items():
        print("  {:14s} {}".format(g, len(poz)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

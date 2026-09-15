#!/usr/bin/env python3
"""Generator PDF aktu prawnego wg standardu Danaco Core.

Domyka lukę: dotychczasowy generator (danaco-core/baza-lex/pdf, usługa :8796)
składa TYLKO orzeczenia; aktów prawnych nie było jak pobrać w PDF. Ten renderer
składa akt — okładka z metryką, jednostki w hierarchii redakcyjnej z bieżącym
brzmieniem, uchylone oznaczone — tą samą papeterią (kroje, barwy, układ strony),
co orzeczenia, więc dokumenty jednego serwisu wyglądają jak jeden zestaw.

Chodzi pod /usr/bin/python3 (WeasyPrint 67). Dane z `wyciag_aktu.py` (JSON).

    /usr/bin/python3 repozytorium/pdf-akt/renderuj_akt.py --wejscie akt.json --wyjscie akt.pdf
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import date

sys.path.insert(0, "/danaco/projekty/danaco-core/baza-lex/pdf")
from tokeny import KOLOR  # noqa: E402
from weasyprint import HTML  # noqa: E402

KROJE = "/danaco/projekty/danaco-core/baza-lex/pdf/kroje"
MIESIACE = ["", "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
            "lipca", "sierpnia", "września", "października", "listopada", "grudnia"]
WCIECIE = {"art": 0, "par": 0, "ust": 6, "pkt": 12, "lit": 18, "tiret": 24}
RX_ELI_W_OZNACZ = re.compile(r"\s+(?:DU|MP)/\d+/\d+\s*$")


def esc(x) -> str:
    return html.escape(str(x or ""))


def data_pl(iso: str | None) -> str:
    if not iso:
        return "—"
    try:
        d = date.fromisoformat(iso[:10])
        return f"{d.day} {MIESIACE[d.month]} {d.year} r."
    except ValueError:
        return iso


def akapity(tekst: str) -> str:
    czesci = [x.strip() for x in re.split(r"\r?\n\s*\r?\n|\r?\n", tekst or "") if x.strip()]
    return "".join(f"<p>{esc(x)}</p>" for x in czesci) or "<p></p>"


STYL = """
@font-face {{ font-family: "Cormorant Garamond"; src: url("{k}/cormorant-latin-ext.woff2") format("woff2"); font-weight: 400 700; }}
@font-face {{ font-family: "Plus Jakarta Sans"; src: url("{k}/jakarta-latin-ext.woff2") format("woff2"); font-weight: 200 800; }}
@font-face {{ font-family: "IBM Plex Mono"; src: url("{k}/plexmono-600-latin-ext.woff2") format("woff2"); font-weight: 600; }}
@page {{ size: A4; margin: 22mm 20mm 24mm 20mm;
  @top-left {{ content: "{adres}"; font-family: "IBM Plex Mono", monospace; font-size: 8pt; color: {muted}; }}
  @top-right {{ content: "Danaco LEX"; font-family: "Plus Jakarta Sans", sans-serif; font-size: 8pt; font-weight: 700; color: {gold_dark}; }}
  @bottom-left {{ content: "Danaco LEX · danaco-lex.pl · pobrano {pobrano}"; font-family: "Plus Jakarta Sans", sans-serif; font-size: 7.5pt; color: {muted}; }}
  @bottom-right {{ content: "strona " counter(page) " z " counter(pages); font-family: "IBM Plex Mono", monospace; font-size: 7.5pt; color: {muted}; }}
}}
@page :first {{ @top-left {{ content: none; }} @top-right {{ content: none; }} }}
body {{ font-family: "Plus Jakarta Sans", sans-serif; color: {text}; font-size: 10.5pt; line-height: 1.5; }}
.okladka {{ page-break-after: always; display: flex; flex-direction: column; min-height: 240mm; }}
.okladka__nad {{ font-size: 8pt; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; color: {gold_dark}; margin-bottom: 8mm; }}
.okladka__tytul {{ font-family: "Cormorant Garamond", serif; font-weight: 700; font-size: 30pt; line-height: 1.1; color: {text}; margin-bottom: 3mm; }}
.okladka__eli {{ font-family: "IBM Plex Mono", monospace; font-size: 12pt; color: {primary}; margin-bottom: 10mm; }}
.metryka {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4mm 8mm; font-size: 9.5pt; margin-bottom: 8mm; }}
.metryka dt {{ font-size: 7pt; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: {muted}; }}
.metryka dd {{ margin: 0 0 1mm; }}
.stan {{ display: inline-block; font-size: 8.5pt; font-weight: 700; padding: 1mm 3mm; border-radius: 2mm; }}
.stan--w-mocy {{ color: {stan_ob}; background: {stan_ob_bg}; }}
.stan--uchylony {{ color: {stan_uch}; background: {stan_uch_bg}; }}
.okladka__dol {{ margin-top: auto; font-size: 8pt; color: {muted}; border-top: 1px solid {border}; padding-top: 4mm; }}
.jedn {{ page-break-inside: avoid; margin: 0 0 3mm; }}
.jedn__glowa {{ font-family: "Cormorant Garamond", serif; font-weight: 700; font-size: 12.5pt; color: {text}; }}
.jedn__tytul {{ font-family: "Plus Jakarta Sans", sans-serif; font-weight: 700; font-size: 9pt; color: {secondary}; }}
.jedn p {{ margin: 1mm 0; text-align: justify; hyphens: auto; }}
.jedn--uchylony .jedn__glowa {{ color: {stan_uch}; }}
.jedn--uchylony p {{ color: {muted}; font-style: italic; }}
h2.dzial {{ font-family: "Cormorant Garamond", serif; font-size: 15pt; margin: 7mm 0 3mm; padding-bottom: 2mm; border-bottom: 1px solid {border}; color: {primary}; }}
.zastrzezenie {{ font-size: 8pt; color: {muted}; margin-top: 8mm; border-top: 1px solid {border}; padding-top: 3mm; }}
"""


def styl(adres: str, pobrano: str) -> str:
    b = KOLOR
    return STYL.format(k=KROJE, adres=esc(adres), pobrano=esc(pobrano),
                       muted=b["textMuted"], gold_dark=b["brandGoldDark"], text=b["textPrimary"],
                       primary=b["brandPrimary"], secondary=b["textSecondary"], border=b["borderSubtle"],
                       stan_ob=b["stanObowiazujacy"], stan_ob_bg=b["stanObowiazujacyBg"],
                       stan_uch=b["stanUchylony"], stan_uch_bg=b["stanUchylonyBg"])


def okladka(akt: dict, pobrano: str) -> str:
    w_mocy = akt.get("w_mocy")
    stan = ('<span class="stan stan--w-mocy">obowiązujący</span>' if w_mocy
            else '<span class="stan stan--uchylony">nieobowiązujący</span>')
    return f"""<section class="okladka">
      <p class="okladka__nad">Akt prawny · baza Danaco LEX</p>
      <h1 class="okladka__tytul">{esc(akt.get('tytul'))}</h1>
      <p class="okladka__eli">{esc(akt.get('adres_publikacyjny') or akt.get('eli'))}</p>
      <dl class="metryka">
        <div><dt>Rodzaj</dt><dd>{esc(akt.get('typ'))}</dd></div>
        <div><dt>Stan</dt><dd>{stan}</dd></div>
        <div><dt>Data aktu</dt><dd>{data_pl(akt.get('data_aktu'))}</dd></div>
        <div><dt>Wejście w życie</dt><dd>{data_pl(akt.get('wejscie_w_zycie'))}</dd></div>
        <div><dt>Skrót</dt><dd>{esc(akt.get('skrot') or '—')}</dd></div>
        <div><dt>Nazwa potoczna</dt><dd>{esc(akt.get('nazwa_potoczna') or '—')}</dd></div>
      </dl>
      <p class="okladka__dol">Dokument sporządzony z bazy Danaco LEX. Tekst pochodzi ze źródła
      publicznego wskazanego w metryce; przed powołaniem w piśmie procesowym sprawdź brzmienie
      w publikatorze. Serwis udostępnia materiał źródłowy i nie stanowi porady prawnej.</p>
    </section>"""


def jednostka(j: dict) -> str:
    wc = WCIECIE.get(j.get("poziom"), 0)
    ozn = RX_ELI_W_OZNACZ.sub("", j.get("oznaczenie") or "")
    uch = "" if not j.get("uchylony") else " jedn--uchylony"
    tytul = f' <span class="jedn__tytul">— {esc(j["tytul"])}</span>' if j.get("tytul") else ""
    tekst = j.get("tekst") or ("(uchylony)" if j.get("uchylony") else "")
    return (f'<div class="jedn{uch}" style="margin-left:{wc}mm">'
            f'<div class="jedn__glowa">{esc(j.get("oznaczenie"))}{tytul}</div>'
            f'{akapity(tekst)}</div>')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--wejscie", required=True)
    ap.add_argument("--wyjscie", required=True)
    a = ap.parse_args()
    dane = json.load(open(a.wejscie, encoding="utf-8"))
    akt, jednostki = dane["akt"], dane["jednostki"]
    dzis = date.today()
    pobrano = f"{dzis.day} {MIESIACE[dzis.month]} {dzis.year} r."
    tresc = "".join(jednostka(j) for j in jednostki)
    doc = (f'<!doctype html><html lang="pl"><head><meta charset="utf-8">'
           f'<style>{styl(akt.get("adres_publikacyjny") or akt.get("eli"), pobrano)}</style>'
           f'</head><body>{okladka(akt, pobrano)}'
           f'<h2 class="dzial">Tekst aktu — {esc(akt.get("skrot") or akt.get("eli"))}</h2>'
           f'{tresc}</body></html>')
    HTML(string=doc, base_url=KROJE).write_pdf(a.wyjscie)
    print(json.dumps({"pdf": a.wyjscie, "jednostek": len(jednostki)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

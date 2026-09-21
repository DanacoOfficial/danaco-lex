#!/usr/bin/env python3
"""Znaczniki HTML w treści orzeczeń (`orzecznictwo.orzeczenie.tresc`) zamienione na czysty tekst.

19.09.2026 w treści orzeczeń stał kod HTML, który przeszedł też do sekcji „Treść:" plików składu:
  • całe dokumenty XHTML z CELLAR (TSUE, 8 147) — nagłówek `<?xml …>`, style, akapity `<p>`;
  • strony z pdftohtml (SN, 2 042) — każdy wiersz w `<div style="position:absolute; left:…; top:…">`;
  • resztki znaczników w zwykłym tekście z Portalu MS (SA, SO, SR, WSA, NSA — ok. 27 tys.): `<tr>`, `<td>`, `<p>`.
Zamiana: dokument (treść zaczyna się od `<`) — tekst z drzewa HTML, bez head/style/script, akapit i wiersz tabeli
w osobnym wierszu, komórki rozdzielone spacją, encje rozwinięte; strona pdftohtml — fragmenty złożone w wiersze wedle
położenia (strona, top, left). Resztki w zwykłym tekście — sam znacznik usunięty (blokowy zamieniony na koniec wiersza),
tekst bez zmian. Rejestr cofnięcia `naprawy.html_w_tresci_20260919` (nr, stara treść). Numery do przebudowy plików:
`ewidencja/orzeczenia/HTML-W-TRESCI-20260919.nr.txt` (naprawa 68 `--przebuduj`).

    python-lex baza/naprawy/93_html_w_tresci_orzeczen.py [--probka N] [--wykonaj]
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import re
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location(
    "miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
ROBOCZE = miejsca.ROBOCZE
REJESTR = "naprawy.html_w_tresci_20260919"
WYKAZ = ROBOCZE / "orzeczenia" / "HTML-W-TRESCI-20260919.nr.txt"
BLOKOWE = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "article", "ul",
           "ol", "dt", "dd", "blockquote", "hr", "tbody", "thead", "caption"}
POMIJANE = {"head", "style", "script", "title"}
TOLERANCJA = 4
RX_ZNACZNIK = re.compile(r"</?(html|head|body|p|div|span|br|table|tbody|thead|tr|td|th|ul|ol|li|b|i|u|strong|em|sup|sub|"
                         r"font|a|h[1-6]|center|col|colgroup)\b[^<>]*>", re.IGNORECASE)
RX_BLOK = re.compile(r"</?(p|div|br|tr|table|tbody|thead|ul|ol|li|h[1-6])\b", re.IGNORECASE)
RX_POLOZENIE = re.compile(r"position:\s*absolute[^\"']*?left:\s*(\d+)px[^\"']*?top:\s*(\d+)px", re.IGNORECASE)
PODEJRZANE_SQL = r"tresc ~ '<(html|body|p|div|span|br|table|tr|td)[ >/]' OR tresc ~ '</(p|td|tr|span|div)>'"


class Dokument(HTMLParser):
    """Tekst z dokumentu HTML: bloki w osobnych wierszach; fragmenty pozycjonowane (pdftohtml) wedle położenia."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.czesci: list[str] = []
        self.pomijaj = 0
        self.strona = 0
        self.polozenie: list[tuple[int, int] | None] = []
        self.fragmenty: dict[tuple[int, int], list[tuple[int, str]]] = defaultdict(list)

    def handle_starttag(self, tag: str, attrs: list) -> None:
        a = dict(attrs)
        if tag in POMIJANE:
            self.pomijaj += 1
        if tag == "div" and "pg" in (a.get("class") or "").split():
            self.strona += 1
        if tag == "div":
            m = RX_POLOZENIE.search(a.get("style") or "")
            self.polozenie.append((int(m[2]), int(m[1])) if m else None)
        if tag in BLOKOWE:
            self.czesci.append("\n")
        elif tag in ("td", "th"):
            self.czesci.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in POMIJANE and self.pomijaj:
            self.pomijaj -= 1
        if tag == "div" and self.polozenie:
            self.polozenie.pop()
        if tag in BLOKOWE:
            self.czesci.append("\n")

    def handle_data(self, dane: str) -> None:
        if self.pomijaj:
            return
        miejsce = next((p for p in reversed(self.polozenie) if p), None)
        if miejsce:
            self.fragmenty[(self.strona, miejsce[0])].append((miejsce[1], dane))
        else:
            self.czesci.append(dane)

    def tekst(self) -> str:
        if self.fragmenty:
            # Fragmenty jednego wiersza bywają przesunięte o kilka pikseli (inny krój, indeks górny) — wiersz to grupa
            # fragmentów strony, których „top" różni się od pierwszego fragmentu grupy najwyżej o TOLERANCJA pikseli.
            wiersze, biezacy, strona_top = [], [], None
            for (strona, top), lista in sorted(self.fragmenty.items()):
                if strona_top and (strona != strona_top[0] or top - strona_top[1] > TOLERANCJA):
                    wiersze.append(" ".join(" ".join(d.split()) for _, d in sorted(biezacy) if d.strip()))
                    biezacy, strona_top = [], None
                if strona_top is None:
                    strona_top = (strona, top)
                biezacy += lista
            if biezacy:
                wiersze.append(" ".join(" ".join(d.split()) for _, d in sorted(biezacy) if d.strip()))
            return "\n".join(w for w in wiersze if w)
        t = "".join(self.czesci)
        t = re.sub(r"[ \t\xa0]+", " ", t)
        t = re.sub(r" *\n *", "\n", t)
        return re.sub(r"\n{3,}", "\n\n", t).strip()


def oczysc(tresc: str) -> str:
    if tresc.lstrip().startswith("<"):
        d = Dokument()
        d.feed(tresc)
        d.close()
        return d.tekst() + "\n"
    t = RX_BLOK.sub(lambda m: "\n" + m.group(0), tresc)
    t = RX_ZNACZNIK.sub(lambda m: " " if m.group(1).lower() in ("td", "th") else "", t)
    return re.sub(r"\n{3,}", "\n\n", t)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--probka", type=int, help="pokaż N zmian (po jednej z każdego rodzaju i organu)")
    w = a.parse_args()
    liczby, zmiany = Counter(), []
    with psycopg.connect(DSN) as c:
        wiersze = c.execute(f"SELECT nr, organ, tresc FROM orzecznictwo.orzeczenie WHERE {PODEJRZANE_SQL}").fetchall()
        for nr, organ, tresc in wiersze:
            nowy = oczysc(tresc)
            if nowy == tresc:
                continue
            rodzaj = "dokument" if tresc.lstrip().startswith("<") else "resztki"
            liczby[(organ, rodzaj)] += 1
            zmiany.append((nr, tresc, nowy))
        print(dict(liczby), f"razem {len(zmiany)}", flush=True)
        if w.probka:
            widziane = set()
            for nr, stary, nowy in zmiany:
                organ = next(o for n, o, _ in wiersze if n == nr) if len(widziane) < w.probka else None
                klucz = (organ, stary.lstrip().startswith("<"))
                if organ and klucz not in widziane:
                    widziane.add(klucz)
                    print(f"=== {nr} {klucz} {len(stary)} → {len(nowy)}\n{nowy[:700]}\n")
            return 0
        if not w.wykonaj:
            return 0
        c.execute(f"CREATE TABLE IF NOT EXISTS {REJESTR} (nr bigint PRIMARY KEY, stara_tresc text,"
                  " kiedy timestamptz NOT NULL DEFAULT now())")
        for i in range(0, len(zmiany), 1000):
            kawalek = zmiany[i:i + 1000]
            with c.cursor() as k:
                k.executemany(f"INSERT INTO {REJESTR} (nr, stara_tresc) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                              [(n, s) for n, s, _ in kawalek])
                k.executemany("UPDATE orzecznictwo.orzeczenie SET tresc = %s, znakow_tresci = length(%s) WHERE nr = %s",
                              [(t, t, n) for n, _, t in kawalek])
            c.commit()
    WYKAZ.write_text("".join(f"{n}\n" for n, _, _ in zmiany), encoding="utf-8")
    print(f"zapisano {len(zmiany)}; wykaz: {WYKAZ}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

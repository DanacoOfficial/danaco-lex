#!/usr/bin/env python3
"""Dociąg aktów UE, dla których negocjacja treści po sygnaturze CELEX oddaje 404.

Przyczyna 404: punkt `/resource/celex/<CELEX>` z nagłówkiem `Accept-Language: pol`
nie rozwiązuje się dla postaci skonsolidowanych, sprostowań i umów sektora 2 —
CELLAR trzyma polską postać pod własnym identyfikatorem wyrażenia i postaci
(`cellar/<uuid>.<nr>.<nr>`), a nie pod sygnaturą CELEX. Droga obejściowa:

1. Zapytanie SPARQL po `cdm:resource_legal_id_celex` zwraca postacie (manifestacje)
   wyrażenia w języku polskim wraz z typem (`html`, `xhtml`, `pdf`, `pdfa1a`,
   `print`). Typ `print` nie ma strumienia treści — zasób istnieje wyłącznie
   w papierze i nie da się go dociągnąć. Osobny przypadek: wyrażenie polskie jest
   zadeklarowane, ale nie ma pod sobą żadnej postaci — tak stoją decyzje
   koncentracyjne sektora 3 (sygnatury `3....M....`) i akty akcesyjne; treści
   po polsku CELLAR dla nich nie trzyma.
2. Treść bierzemy spod identyfikatora postaci. Postać wieloczęściowa oddaje
   300 Multiple Choice z wykazem pozycji `DOC_n` — składamy części tekstowe.

Bieg jest wznawialny: rozwiązane sygnatury i wyniki pobrania leżą w plikach TSV,
gotowy plik z treścią jest pomijany.
"""
import html as html_mod
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pobierz_akty_ue import na_tekst, sciezka  # noqa: E402

SPARQL = "http://publications.europa.eu/webapi/rdf/sparql"
CELLAR = "http://publications.europa.eu/resource/cellar/"
UA = "DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)"
SKLAD = "/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity/DzUrzUE"
WYKAZY = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eurlex-wykazy"
MAPA = os.path.join(WYKAZY, "_mapa-cellar-pol.tsv")
WYNIKI = os.path.join(WYKAZY, "_wynik-dociagu-sparql.tsv")
PACZKA = int(os.environ.get("PACZKA", "40"))
ODSTEP = float(os.environ.get("ODSTEP", "0.4"))
POZYCJA = re.compile(r'href="(http://publications\.europa\.eu/resource/cellar/[^"]+)"')
PIERWSZENSTWO = {"xhtml": 0, "html": 1, "fmx4": 2, "pdfa1a": 3, "pdfa2a": 4, "pdf": 5}


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def zadanie(adres, naglowki=None, limit=180):
    r = urllib.request.Request(adres, headers=naglowki or {"User-Agent": UA})
    with urllib.request.urlopen(r, timeout=limit) as o:
        return o.status, o.read(), o.headers.get("Content-Type", "")


def zapytaj(celexy):
    """Postacie polskie dla paczki sygnatur: {celex: [(typ, identyfikator)]}."""
    wartosci = " ".join('"%s"^^xsd:string' % c.replace('"', '') for c in celexy)
    q = (
        "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#>\n"
        "PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>\n"
        "SELECT ?celex ?manif ?t WHERE {\n"
        f" VALUES ?celex {{ {wartosci} }}\n"
        " ?work cdm:resource_legal_id_celex ?celex .\n"
        " ?expr cdm:expression_belongs_to_work ?work ;\n"
        "       cdm:expression_uses_language"
        " <http://publications.europa.eu/resource/authority/language/POL> .\n"
        " ?manif cdm:manifestation_manifests_expression ?expr ;"
        " cdm:manifestation_type ?t .\n}"
    )
    dane = urllib.parse.urlencode(
        {"query": q, "format": "application/sparql-results+json"}).encode()
    r = urllib.request.Request(SPARQL, data=dane, headers={
        "User-Agent": UA, "Accept": "application/sparql-results+json",
        "Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(r, timeout=180) as o:
        d = json.loads(o.read())
    wynik = {}
    for b in d["results"]["bindings"]:
        c = b["celex"]["value"]
        wynik.setdefault(c, []).append(
            (b["t"]["value"], b["manif"]["value"].rsplit("/", 1)[-1]))
    return wynik


def pozycje(ident):
    """Adresy pozycji DOC_n postaci. Najpierw wykaz z odpowiedzi 300, potem zliczanie."""
    adres = CELLAR + ident
    try:
        kod, cialo, _ = zadanie(adres, {"User-Agent": UA, "Accept": "text/html"})
        if kod != 300:
            return [adres]
    except urllib.error.HTTPError as e:
        if e.code != 300:
            return [f"{adres}/DOC_{n}" for n in range(1, 41)]
        cialo = e.read()
    widziane = []
    for a in POZYCJA.findall(cialo.decode("utf-8", "replace")):
        a = html_mod.unescape(a)
        if a not in widziane and a.rstrip("/") != adres.rstrip("/"):
            widziane.append(a)
    return widziane or [f"{adres}/DOC_{n}" for n in range(1, 41)]


def tresc_postaci(ident, typ):
    """Tekst spod identyfikatora postaci; postać wieloczęściowa składana z DOC_n."""
    czesci = []
    for a in pozycje(ident):
        try:
            time.sleep(ODSTEP)
            _, dane, rodzaj = zadanie(a, {"User-Agent": UA, "Accept": "*/*"})
        except urllib.error.HTTPError as e:
            if e.code == 404:
                break
            continue
        except Exception:
            continue
        czesci.append(przerob(dane, rodzaj))
    return "\n\n".join(c for c in czesci if c).strip()


def z_formexu(dane):
    """Tekst z paczki Formex: pliki XML z paczki ZIP, znaczniki zdjęte."""
    import zipfile
    czesci = []
    with zipfile.ZipFile(io.BytesIO(dane)) as z:
        for nazwa in sorted(z.namelist()):
            if nazwa.lower().endswith(".xml"):
                czesci.append(na_tekst(z.read(nazwa)))
    return "\n\n".join(c for c in czesci if c)


def przerob(dane, rodzaj):
    """Surowy strumień na tekst; obrazy pomijane, PDF i Formex przez wyciąg."""
    rodzaj = (rodzaj or "").lower()
    if rodzaj.startswith("image/"):
        return ""
    if "zip" in rodzaj:
        try:
            return z_formexu(dane)
        except Exception:
            return ""
    if "pdf" in rodzaj:
        try:
            from pdfminer.high_level import extract_text
            return extract_text(io.BytesIO(dane)).strip()
        except Exception:
            return ""
    return na_tekst(dane)


def wczytaj_zrobione(plik, kolumna=0):
    if not os.path.exists(plik):
        return set()
    return {l.split("\t")[kolumna] for l in open(plik).read().splitlines() if l.strip()}


def dopisz(plik, wiersz):
    with open(plik, "a", encoding="utf-8") as f:
        f.write(wiersz + "\n")


def main():
    wejscie = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        WYKAZY, "_bez-tresci-po-polsku.tsv")
    celexy = [l.split("\t")[0] for l in open(wejscie).read().splitlines() if l.strip()]
    zrobione = wczytaj_zrobione(WYNIKI)
    zostalo = [c for c in celexy if c not in zrobione]
    log(f"wykaz: {len(celexy)}, rozstrzygnietych wczesniej: {len(zrobione)}, "
        f"do rozstrzygniecia: {len(zostalo)}")
    znane = {}
    for l in open(MAPA).read().splitlines() if os.path.exists(MAPA) else []:
        c, t, i = l.split("\t")
        znane.setdefault(c, []).append((t, i))
    pobrane = bez_cyfrowej = bledy = 0
    for start in range(0, len(zostalo), PACZKA):
        paczka = zostalo[start:start + PACZKA]
        nowe = [c for c in paczka if c not in znane]
        if nowe:
            try:
                odp = zapytaj(nowe)
            except Exception as e:
                log(f"zapytanie SPARQL nie powiodlo sie ({e}); przerwa 60 s")
                time.sleep(60)
                continue
            for c in nowe:
                for t, i in odp.get(c, []):
                    znane.setdefault(c, []).append((t, i))
                    dopisz(MAPA, f"{c}\t{t}\t{i}")
                if c not in odp:
                    znane[c] = []
        for c in paczka:
            plik = sciezka(SKLAD, c)
            if os.path.exists(plik) and os.path.getsize(plik) > 200:
                dopisz(WYNIKI, f"{c}\tjuz")
                continue
            postacie = [(PIERWSZENSTWO[t], t, i) for t, i in znane.get(c, [])
                        if t in PIERWSZENSTWO]
            if not postacie:
                bez_cyfrowej += 1
                rodzaje = ",".join(sorted({t for t, _ in znane.get(c, [])})) or "wyrazenie-bez-postaci"
                dopisz(WYNIKI, f"{c}\tBEZ POSTACI CYFROWEJ\t{rodzaje}")
                continue
            tekst = ""
            uzyty = ""
            for _, t, i in sorted(postacie):
                try:
                    time.sleep(ODSTEP)
                    tekst = tresc_postaci(i, t)
                except Exception as e:
                    dopisz(WYNIKI + ".bledy", f"{c}\t{t}\t{i}\t{str(e)[:150]}")
                    tekst = ""
                if len(tekst) >= 200:
                    uzyty = f"{t}:{i}"
                    break
            if len(tekst) < 200:
                bledy += 1
                dopisz(WYNIKI, f"{c}\tBEZ TRESCI\t{len(tekst)}")
                continue
            os.makedirs(os.path.dirname(plik), exist_ok=True)
            tmp = f"{plik}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(tekst.replace("\x00", "") + "\n")
            os.replace(tmp, plik)
            pobrane += 1
            dopisz(WYNIKI, f"{c}\tPOBRANO\t{uzyty}\t{len(tekst)}")
        if (start // PACZKA) % 10 == 0:
            log(f"postep: {start + len(paczka)}/{len(zostalo)}; pobrano {pobrane}, "
                f"bez postaci cyfrowej {bez_cyfrowej}, bez tresci {bledy}")
    log(f"koniec: pobrano {pobrane}, bez postaci cyfrowej {bez_cyfrowej}, "
        f"bez tresci {bledy}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

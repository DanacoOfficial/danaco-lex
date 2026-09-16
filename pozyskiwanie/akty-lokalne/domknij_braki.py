#!/usr/bin/env python3
"""Domkniecie brakow prawa miejscowego: trzy drogi pobrania, potem OCR, na koncu przyczyna.

Dla kazdej pozycji rocznika, ktorej nie ma w skladzie, skrypt probuje po kolei
text.pdf, GetActPdf.ashx i GetFileXml.ashx po Oid, zapisujac kod odpowiedzi kazdej drogi.
Z pobranego PDF-a tekst bierze pdftotext; gdy warstwy tekstowej nie ma, idzie OCR
(pdftoppm -r 300 -gray, tesseract -l pol --psm 3, OMP_THREAD_LIMIT=1).
Tekst ponizej PROG znakow niebialych nie wchodzi do skladu - idzie do kwarantanny.
Wynik pozycja po pozycji laduje w dzienniki/braki-domykanie/<woj>-<rok>.tsv.

    python3 domknij_braki.py <wojewodztwo> <rok> [watki-pobierania]
"""
import fcntl, json, os, re, ssl, subprocess, sys, tempfile, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KORZEN = Path("/danaco/projekty/danaco-lex")
SKLAD = KORZEN / "zrodla/00-tekst-jednolity/DzUrzWoj"
WYKAZY = KORZEN / "zrodla/01-akty-prawne/lokalne"
KWARANTANNA = KORZEN / "zrodla/kwarantanna/2026-09-16-prawo-miejscowe-braki"
RAPORTY = KORZEN / "dzienniki/braki-domykanie"
PROG = 200
UA = "Mozilla/5.0 (X11; Linux x86_64) DanacoLEX/1.0"
SROD = {**os.environ, "OMP_THREAD_LIMIT": "1"}
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
LOCK = threading.Lock()
DOMENY = {
    "dolnoslaskie": "edzienniki.duw.pl", "kujawsko-pomorskie": "edzienniki.bydgoszcz.uw.gov.pl",
    "lubelskie": "edziennik.lublin.uw.gov.pl", "lubuskie": "dzienniki.luw.pl",
    "lodzkie": "dziennik.lodzkie.eu", "malopolskie": "edziennik.malopolska.uw.gov.pl",
    "opolskie": "duwo.opole.uw.gov.pl", "podkarpackie": "edziennik.rzeszow.uw.gov.pl",
    "podlaskie": "edziennik.bialystok.uw.gov.pl", "pomorskie": "edziennik.gdansk.uw.gov.pl",
    "slaskie": "dzienniki.slask.eu", "swietokrzyskie": "edziennik.kielce.uw.gov.pl",
    "warminsko-mazurskie": "edzienniki.olsztyn.uw.gov.pl",
    "wielkopolskie": "edziennik.poznan.uw.gov.pl",
    "zachodniopomorskie": "e-dziennik.szczecin.uw.gov.pl",
}
KODY = {"POL_WOJ_ZP": "zachodniopomorskie"}


def log(*a):
    with LOCK: print(time.strftime("%F %T"), *a, flush=True)


def norm(o):
    if isinstance(o, dict): return {(k[:1].lower() + k[1:]): norm(v) for k, v in o.items()}
    if isinstance(o, list): return [norm(x) for x in o]
    return o


def pobierz(url, proby=3):
    """Zwraca (dane, opis-kodu). Opis to 200, kod HTTP albo nazwa wyjatku."""
    for i in range(proby):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}),
                                        timeout=120, context=CTX) as r:
                return r.read(), "200"
        except Exception as e:
            kod = getattr(e, "code", None)
            if kod in (404, 406, 410): return b"", str(kod)
            if i == proby - 1: return b"", (str(kod) if kod else type(e).__name__)
            time.sleep(4 * (i + 1))
    return b"", "?"


def tekst_z_pdf(dane):
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        f.write(dane); tmp = f.name
    try:
        w = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", tmp, "-"],
                           capture_output=True, timeout=300)
        return w.stdout.decode("utf-8", "replace")
    except Exception:
        return ""
    finally:
        os.unlink(tmp)


def ocr(dane):
    with tempfile.TemporaryDirectory() as kat:
        k = Path(kat)
        (k / "a.pdf").write_bytes(dane)
        try:
            subprocess.run(["pdftoppm", "-r", "300", "-gray", "-png",
                            str(k / "a.pdf"), str(k / "s")], timeout=2400, capture_output=True)
        except Exception:
            return ""
        czesci = []
        for obraz in sorted(k.glob("s-*.png")):
            try:
                w = subprocess.run(["tesseract", str(obraz), "-", "-l", "pol", "--psm", "3"],
                                   capture_output=True, timeout=900, env=SROD)
                czesci.append(w.stdout.decode("utf-8", "replace"))
            except Exception:
                pass
        return "\n".join(czesci).strip()


def z_obrazu(dane, roz):
    """Skan oddany wprost jako PNG albo JPEG - prosto do tesseractu."""
    with tempfile.TemporaryDirectory() as kat:
        o = Path(kat) / ("a" + roz)
        o.write_bytes(dane)
        try:
            w = subprocess.run(["tesseract", str(o), "-", "-l", "pol", "--psm", "3"],
                               capture_output=True, timeout=900, env=SROD)
            return w.stdout.decode("utf-8", "replace").strip()
        except Exception:
            return ""


def z_biurowego(dane, roz):
    """DOC, DOCX, RTF - konwersja LibreOffice'em do tekstu."""
    with tempfile.TemporaryDirectory() as kat:
        k = Path(kat)
        (k / ("a" + roz)).write_bytes(dane)
        try:
            subprocess.run(["soffice", "--headless", "--convert-to", "txt:Text (encoded):UTF8",
                            "--outdir", str(k), str(k / ("a" + roz))],
                           capture_output=True, timeout=600,
                           env={**SROD, "HOME": kat})
        except Exception:
            return ""
        t = k / "a.txt"
        return t.read_text("utf-8", "replace").strip() if t.exists() else ""


def z_html(dane):
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", dane.decode("utf-8", "replace"))
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    import html as _h
    return re.sub(r"[ \t]{2,}", " ", _h.unescape(t)).strip()


# Serwis oddaje pod jedna pozycja rozne postaci pliku, nie tylko PDF: starsze roczniki
# leza jako DOC, skany jako PNG albo JPEG, czesc jako HTML. Sam podpisany XML to koperta
# podpisu, nie tresc - dla niej droga sie konczy.
def rozpoznaj(dane):
    if dane[:4] == b"%PDF": return "pdf"
    if dane[:4] == b"\xd0\xcf\x11\xe0": return "doc"
    if dane[:2] == b"PK": return "docx"
    if dane[:8] == b"\x89PNG\r\n\x1a\n": return "png"
    if dane[:3] == b"\xff\xd8\xff": return "jpg"
    if dane[:5] == b"{\\rtf": return "rtf"
    g = dane[:400].lstrip().lower()
    if g.startswith(b"<?xml") or g.startswith(b"\xef\xbb\xbf<?xml"): return "xml-koperta"
    if b"<html" in g: return "html"
    return "nieznany"


def tekst_z_pliku(dane):
    """Zwraca (tekst, postac-pliku). Skan idzie przez OCR, koperta podpisu nie niesie tresci."""
    postac = rozpoznaj(dane)
    if postac == "pdf":
        t = tekst_z_pdf(dane)
        if niebiale(t) >= PROG: return t, "pdf"
        return ocr(dane), "pdf-ocr"
    if postac in ("doc", "docx", "rtf"):
        return z_biurowego(dane, "." + postac), postac
    if postac in ("png", "jpg"):
        return z_obrazu(dane, "." + postac), postac + "-ocr"
    if postac == "html":
        return z_html(dane), "html"
    return "", postac


def niebiale(t):
    return len(re.sub(r"\s", "", t))


def oid_miesieczne(base, rok):
    """Mapa pozycja -> Oid z wykazow miesiecznych; druga droga adresowania."""
    mapa = {}
    def miesiac(m):
        d, _ = pobierz(f"{base}api/positions?year={rok}&month={m}&isList=true")
        if not d: return
        try: j = norm(json.loads(d))
        except Exception: return
        pozycje = j if isinstance(j, list) else (j.get("positions") or j.get("items") or [])
        with LOCK:
            for p in pozycje:
                if p.get("position") and p.get("oid"):
                    mapa[int(p["position"])] = p["oid"]
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(miesiac, range(1, 13)))
    return mapa


def main():
    woj, rok = sys.argv[1], int(sys.argv[2])
    watki = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    # Jeden rocznik obsluguje dokladnie jeden proces - kilkanascie procesow na tym samym
    # roczniku dlawi serwis wydawcy i dubluje prace. Blokada jest plikowa, wiec przezywa
    # ubicie procesu.
    RAPORTY.mkdir(parents=True, exist_ok=True)
    zamek = open(RAPORTY / f".{woj}-{rok}.zamek", "w")
    try:
        fcntl.flock(zamek, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        log(woj, rok, "POMINIETY: rocznik prowadzi juz inny proces")
        return 0
    base = f"https://{DOMENY[woj]}/"
    kat = SKLAD / woj / str(rok)
    kat.mkdir(parents=True, exist_ok=True)
    wykaz = json.loads((WYKAZY / woj / str(rok) / "_wykaz.json").read_text())
    items = norm(wykaz).get("items") or []
    kod = items[0]["publisher"]

    braki = []
    for it in items:
        vol, pos = it.get("volume") or 0, it["pos"]
        klucz = f"{pos:05d}" if not vol else f"{vol}-{pos:05d}"
        if not (kat / f"DzUrzWoj-{woj}_{rok}_{klucz}.txt").exists():
            braki.append((klucz, vol, pos))
    log(woj, rok, "brakuje pozycji:", len(braki))
    if not braki:
        return 0

    oidy = oid_miesieczne(base, rok)
    log(woj, rok, "oidow z wykazu miesiecznego:", len(oidy))

    licz = {"tekst": 0, "ocr": 0, "kwarantanna": 0, "bez-pliku": 0}
    raport = RAPORTY / f"{woj}-{rok}.tsv"
    raport.parent.mkdir(parents=True, exist_ok=True)
    plik = raport.open("w", encoding="utf-8")
    plik.write("klucz\tzeszyt\tpozycja\ttext_pdf\tGetActPdf\tGetFileXml\tznakow\twynik\n")

    def jedna(b):
        """Cala droga jednej pozycji: trzy proby pobrania, tekst, OCR, rozstrzygniecie."""
        klucz, vol, pos = b
        dane, k1 = pobierz(f"{base}api/eli/acts/{kod}/{rok}/{pos}/text.pdf")
        k2 = k3 = "-"
        if dane[:4] != b"%PDF":
            dane, k2 = pobierz(f"{base}GetActPdf.ashx?year={rok}&book={vol}&position={pos}")
        if dane[:4] != b"%PDF":
            if pos in oidy:
                dane, k3 = pobierz(f"{base}GetFileXml.ashx?signature=true&id={oidy[pos]}")
                # Serwis oddaje 200 z komunikatem tekstowym zamiast pliku - to nie awaria,
                # tylko oswiadczenie wydawcy, ze pliku pod ta pozycja nie ma.
                if k3 == "200" and dane[:4] != b"%PDF":
                    k3 = "200-" + rozpoznaj(dane)
                    # Komunikat tekstowy zamiast pliku to oswiadczenie wydawcy, nie awaria.
                    if k3 == "200-nieznany" and len(dane) < 300:
                        k3 = "200-" + dane[:60].decode("utf-8", "replace").strip().replace("\t", " ")
                        dane = b""
            else:
                dane, k3 = b"", "brak-oid"
        if not dane:
            wynik, n = "brak-pliku-u-wydawcy", 0
            with LOCK: licz["bez-pliku"] += 1
        else:
            t, zrodlo = tekst_z_pliku(dane)
            n = niebiale(t)
            if zrodlo == "xml-koperta":
                wynik = "tylko-koperta-podpisu-bez-pliku"
                with LOCK: licz["bez-pliku"] += 1
            elif n >= PROG:
                cel = kat / f"DzUrzWoj-{woj}_{rok}_{klucz}.txt"
                czesc = cel.with_name(cel.name + ".part")
                czesc.write_text(t + "\n", encoding="utf-8")
                os.replace(czesc, cel)
                with LOCK: licz["ocr" if "ocr" in zrodlo else "tekst"] += 1
                wynik = f"zlozony-{zrodlo}"
            else:
                kw = KWARANTANNA / woj / str(rok)
                kw.mkdir(parents=True, exist_ok=True)
                (kw / f"DzUrzWoj-{woj}_{rok}_{klucz}.txt").write_text(t + "\n", encoding="utf-8")
                with LOCK: licz["kwarantanna"] += 1
                wynik = f"ponizej-progu-{n}-znakow-{zrodlo}"
        with LOCK:
            plik.write(f"{klucz}\t{vol}\t{pos}\t{k1}\t{k2}\t{k3}\t{n}\t{wynik}\n")
            plik.flush()

    with ThreadPoolExecutor(watki) as ex:
        list(ex.map(jedna, braki))
    plik.close()
    log(woj, rok, "ZAKONCZONY", licz, "raport:", raport)
    return 0


if __name__ == "__main__":
    sys.exit(main())

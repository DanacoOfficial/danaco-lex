"""Zadanie 1 (powtorka z rozpoznaniem): dla kazdego aktu bez tekstu sprawdza
wszystkie postacie u wydawcy i rozroznia trzy przypadki: plik z trescia,
plik wypelniony zerami (wada po stronie wydawcy) oraz brak punktu (404).
"""
import concurrent.futures as cf
import json
import pathlib
import subprocess
import tempfile
import urllib.error
import urllib.request

BAZA = pathlib.Path("/danaco/projekty/danaco-lex")
WYKAZ = BAZA / "kontrola/akty-krajowe-bez-tekstu-u-wydawcy.tsv"
POBR = BAZA / "zrodla/01-akty-prawne/eli-dociag-20260917"
TEKST = BAZA / "zrodla/01-akty-prawne/eli-O-tekst"
WYNIK = BAZA / "kontrola/dociag-20260917/wynik-zadanie1.tsv"
API = "https://api.sejm.gov.pl/eli/acts"
LITERA = {"DU": "D", "MP": "M"}


def siegnij(adres, limit=900):
    zad = urllib.request.Request(adres, headers={"User-Agent": "danaco-lex/1.0"})
    try:
        with urllib.request.urlopen(zad, timeout=limit) as odp:
            return odp.status, odp.read()
    except urllib.error.HTTPError as blad:
        return blad.code, b""
    except Exception:
        return 0, b""


def tekst_z_pdf(dane):
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as plik:
        plik.write(dane)
        sciezka = plik.name
    try:
        gotowe = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", sciezka, "-"],
            capture_output=True, timeout=1800, check=False)
        return gotowe.stdout.decode("utf-8", "replace")
    except Exception:
        return ""
    finally:
        pathlib.Path(sciezka).unlink(missing_ok=True)


def tekst_z_html(dane):
    try:
        gotowe = subprocess.run(
            ["pandoc", "-f", "html", "-t", "plain", "--wrap=none"],
            input=dane, capture_output=True, timeout=300, check=False)
        return gotowe.stdout.decode("utf-8", "replace")
    except Exception:
        return ""


def gesty(tekst):
    return len("".join(tekst.split()))


def zrob(eli):
    pub, rok, poz = eli.split("/")
    cel = TEKST / pub / rok / f"{LITERA[pub]}{rok}{int(poz):04d}.txt"
    if cel.exists() and cel.stat().st_size > 0:
        return (eli, "juz-jest", "", "")

    # wykaz postaci u wydawcy
    kod, dane = siegnij(f"{API}/{eli}")
    postacie = []
    if kod == 200:
        try:
            postacie = [(t["type"], t["fileName"]) for t in json.loads(dane).get("texts", [])]
        except Exception:
            postacie = []

    proby = [f"{API}/{eli}/text/{t}/{n}" for t, n in postacie]
    proby += [f"{API}/{eli}/text.pdf", f"{API}/{eli}/text.html", f"{API}/{eli}/text"]

    slady = []
    for adres in proby:
        kod, dane = siegnij(adres)
        if kod != 200 or not dane:
            slady.append(f"{adres.rsplit('/', 1)[-1]}:{kod}")
            continue
        if dane.strip(b"\x00") == b"":
            slady.append(f"{adres.rsplit('/', 1)[-1]}:zera({len(dane)})")
            continue
        glowa = dane[:5]
        if glowa == b"%PDF-":
            tresc = tekst_z_pdf(dane)
        elif dane.lstrip()[:5].lower() in (b"<html", b"<!doc", b"<?xml"):
            tresc = tekst_z_html(dane)
        else:
            tresc = dane.decode("utf-8", "replace")
        if gesty(tresc) >= 200:
            cel.parent.mkdir(parents=True, exist_ok=True)
            cel.write_text(tresc, encoding="utf-8")
            return (eli, "pobrano", adres.rsplit("/", 1)[-1], str(gesty(tresc)))
        # plik jest, ale tekstu z niego nie ma - zachowaj do OCR
        if glowa == b"%PDF-":
            POBR.mkdir(parents=True, exist_ok=True)
            (POBR / f"{pub}_{rok}_{poz}.pdf").write_bytes(dane)
            slady.append(f"{adres.rsplit('/', 1)[-1]}:skan({len(dane)})")
        else:
            slady.append(f"{adres.rsplit('/', 1)[-1]}:krotki({gesty(tresc)})")

    if any(":skan(" in s for s in slady):
        return (eli, "tylko-skan", ";".join(slady), "")
    if any(":zera(" in s for s in slady):
        return (eli, "wadliwy-plik-wydawcy", ";".join(slady), "")
    return (eli, "brak-u-wydawcy", ";".join(slady), "")


def main():
    elis = [w.split("\t")[0] for w in WYKAZ.read_text(encoding="utf-8").splitlines()[1:] if w.strip()]
    with WYNIK.open("w", encoding="utf-8") as wy, cf.ThreadPoolExecutor(max_workers=8) as pula:
        for n, wynik in enumerate(pula.map(zrob, elis), 1):
            wy.write("\t".join(wynik) + "\n")
            wy.flush()
            if n % 20 == 0:
                print(f"{n}/{len(elis)}", flush=True)
    print("KONIEC", flush=True)


main()

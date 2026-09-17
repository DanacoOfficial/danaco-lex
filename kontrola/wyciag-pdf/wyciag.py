"""Wyciag tekstu ze zrodlowych PDF-ow i kasowanie tych, z ktorych tekst wyszedl."""
import os, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor

KORZEN = "/danaco/projekty/danaco-lex"
ZRODLA = os.path.join(KORZEN, "zrodla")
RM = "/danaco/programy/bin/rm"
TIKA = "/danaco/programy/tika/tika-app-4.0.0.jar"
JAVA = "/danaco/programy/java/bin/java"
DZIEN = os.path.join(KORZEN, "dzienniki")
KOLEJKA_OCR = os.path.join(DZIEN, "wyciag-pdf-ocr-kolejka.txt")
NIEUDANE = os.path.join(DZIEN, "wyciag-pdf-nieudane.tsv")
MIN_ZNAKOW = 20

blokada = threading.Lock()
licz = {"tekst": 0, "skasowane": 0, "tika": 0, "ocr": 0, "uszkodzone": 0, "blad": 0, "pominiete": 0}


def sciezka_txt(pdf):
    """Docelowa sciezka tekstu wedle konwencji panujacej w danym zbiorze."""
    rel = os.path.relpath(pdf, ZRODLA)
    baza = pdf[:-4] + ".txt" if pdf.lower().endswith(".pdf") else pdf + ".txt"
    if rel.startswith("06-komentarze/otwarte/pdf/"):
        reszta = rel[len("06-komentarze/otwarte/pdf/"):]
        return os.path.join(ZRODLA, "06-komentarze/otwarte/pelne-teksty", reszta[:-4] + ".txt")
    czesci = rel.split("/")
    if "etpcz-hudoc" in czesci and "pdf" in czesci:
        i = czesci.index("pdf")
        czesci[i] = "tekst"
        return os.path.join(ZRODLA, "/".join(czesci)[:-4] + ".txt")
    return baza


def zapisz(docelowy, tresc):
    os.makedirs(os.path.dirname(docelowy), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(docelowy), suffix=".czesciowy")
    with os.fdopen(fd, "w", encoding="utf-8", errors="replace") as f:
        f.write(tresc)
    os.replace(tmp, docelowy)


def dopisz(plik, linia):
    with blokada:
        with open(plik, "a", encoding="utf-8") as f:
            f.write(linia + "\n")


def notuj(klucz):
    with blokada:
        licz[klucz] += 1


def skasuj(pdf):
    subprocess.run([RM, "-f", pdf], capture_output=True, timeout=120)
    notuj("skasowane")


def tresc_pdftotext(pdf):
    w = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", pdf, "-"],
                       capture_output=True, timeout=600)
    return w.stdout.decode("utf-8", "replace")


def tresc_tika(pdf):
    w = subprocess.run([JAVA, "-jar", TIKA, "--text", pdf], capture_output=True, timeout=600)
    return w.stdout.decode("utf-8", "replace")


def uszkodzony(pdf):
    w = subprocess.run(["qpdf", "--check", pdf], capture_output=True, timeout=300)
    return b"file is damaged" in w.stdout + w.stderr


def obrob(pdf):
    docelowy = sciezka_txt(pdf)
    try:
        if os.path.exists(docelowy) and os.path.getsize(docelowy) > MIN_ZNAKOW:
            notuj("pominiete")
            skasuj(pdf)
            return
        tekst = tresc_pdftotext(pdf)
        if len(tekst.strip()) >= MIN_ZNAKOW:
            zapisz(docelowy, tekst)
            notuj("tekst")
            skasuj(pdf)
            return
        with open(pdf, "rb") as f:
            naglowek = f.read(8)
        if naglowek.startswith(b"\xd0\xcf\x11\xe0"):
            tekst = tresc_tika(pdf)
            if len(tekst.strip()) >= MIN_ZNAKOW:
                zapisz(docelowy, tekst)
                notuj("tika")
                skasuj(pdf)
                return
        if uszkodzony(pdf):
            dopisz(NIEUDANE, pdf + "\turwany-w-pobraniu")
            notuj("uszkodzone")
            return
        dopisz(KOLEJKA_OCR, pdf)
        notuj("ocr")
    except Exception as e:
        dopisz(NIEUDANE, pdf + "\tblad\t" + repr(e)[:200])
        notuj("blad")


def main():
    lista = sys.argv[1]
    with open(lista, encoding="utf-8") as f:
        pliki = [w.strip() for w in f if w.strip()]
    print("do obrobki: %d" % len(pliki), flush=True)
    with ThreadPoolExecutor(max_workers=12) as pula:
        for i, _ in enumerate(pula.map(obrob, pliki), 1):
            if i % 500 == 0:
                print("%d/%d %s" % (i, len(pliki), licz), flush=True)
    print("KONIEC PRZEBIEGU %s" % licz, flush=True)


if __name__ == "__main__":
    main()

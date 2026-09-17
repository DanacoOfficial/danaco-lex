"""OCR skanow, ktorych nie wzial ani pdftotext, ani Tika: pdftoppm -> tesseract -l pol."""
import os, shutil, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wyciag import sciezka_txt, zapisz, dopisz, MIN_ZNAKOW, KORZEN, RM

ZROBIONE = os.path.join(KORZEN, "dzienniki", "wyciag-pdf-ocr-zrobione.txt")
NIEUDANE = os.path.join(KORZEN, "dzienniki", "wyciag-pdf-nieudane.tsv")
MAX_STRON = 40
licz = {"ocr": 0, "pusty": 0, "blad": 0}
blokada = threading.Lock()


def obrob(pdf):
    docelowy = sciezka_txt(pdf)
    katalog = tempfile.mkdtemp(prefix="ocr-")
    try:
        if os.path.exists(docelowy) and os.path.getsize(docelowy) > MIN_ZNAKOW:
            dopisz(ZROBIONE, pdf)
            return
        subprocess.run(["pdftoppm", "-r", "300", "-gray", "-l", str(MAX_STRON), "-png",
                        pdf, os.path.join(katalog, "s")], capture_output=True, timeout=1800)
        strony = sorted(p for p in os.listdir(katalog) if p.endswith(".png"))
        czesci = []
        for s in strony:
            w = subprocess.run(["tesseract", os.path.join(katalog, s), "stdout", "-l", "pol"],
                               capture_output=True, timeout=900)
            czesci.append(w.stdout.decode("utf-8", "replace"))
        tekst = "\n".join(czesci)
        if len(tekst.strip()) >= MIN_ZNAKOW:
            zapisz(docelowy, tekst)
            subprocess.run([RM, "-f", pdf], capture_output=True, timeout=120)
            with blokada:
                licz["ocr"] += 1
        else:
            dopisz(NIEUDANE, pdf + "\tocr-nic-nie-odczytal")
            with blokada:
                licz["pusty"] += 1
        dopisz(ZROBIONE, pdf)
    except Exception as e:
        dopisz(NIEUDANE, pdf + "\tocr-blad\t" + repr(e)[:200])
        dopisz(ZROBIONE, pdf)
        with blokada:
            licz["blad"] += 1
    finally:
        shutil.rmtree(katalog, ignore_errors=True)


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        pliki = [w.strip() for w in f if w.strip()]
    with ThreadPoolExecutor(max_workers=4) as pula:
        for i, _ in enumerate(pula.map(obrob, pliki), 1):
            if i % 20 == 0:
                print("OCR %d/%d %s" % (i, len(pliki), licz), flush=True)
    print("OCR PRZEBIEG KONIEC %s" % licz, flush=True)


if __name__ == "__main__":
    main()

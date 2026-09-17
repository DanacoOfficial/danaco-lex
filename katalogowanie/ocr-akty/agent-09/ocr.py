#!/usr/bin/env python3
"""Pobranie skanów O i OCR paczki 09 według ZASADY.md."""
import json, os, re, subprocess, sys, time, shutil, urllib.request, statistics
from concurrent.futures import ThreadPoolExecutor

NN = "09"
P = "/danaco/projekty/danaco-lex"
ROB = f"{P}/katalogowanie/ocr-akty/agent-{NN}"
PACZKA = f"{P}/katalogowanie/ocr-akty/paczki/paczka-{NN}.jsonl"
REJ = f"{P}/zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json"
PDFDIR = f"{P}/zrodla/01-akty-prawne/eli-O-przed2002/DU"
TXTDIR = f"{P}/zrodla/01-akty-prawne/eli-O-ocr/DU"
BIN = f"{P}/.narzedzia/ocr/env/bin"
SLOWNIK = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/pl_PL"
TMP = f"{ROB}/tmp"
LOG = open(f"{ROB}/dziennik.log", "a")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, file=LOG, flush=True)


def pobierz(rok, poz, nazwa):
    cel = f"{PDFDIR}/{rok}/{nazwa}"
    if os.path.exists(cel) and open(cel, "rb").read(4) == b"%PDF":
        return cel, None
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    urls = [f"https://api.sejm.gov.pl/eli/acts/DU/{rok}/{poz}/text/O/{nazwa}",
            f"https://eli.gov.pl/api/acts/DU/{rok}/{poz}/text/O/{nazwa}"]
    powod = "brak"
    for proba in range(6):
        url = urls[0] if proba < 4 else urls[1]
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "danaco-lex-ocr/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                dane = r.read()
            if dane[:4] != b"%PDF":
                powod = f"nie-PDF ({len(dane)} B) z {url.split('/')[2]}"
                time.sleep(2 * (proba + 1)); continue
            with open(cel + ".part", "wb") as f:
                f.write(dane)
            os.replace(cel + ".part", cel)
            return cel, None
        except Exception as e:
            powod = f"{type(e).__name__}: {e}"[:150]
            time.sleep(2 * (proba + 1))
    return None, powod


def udzial(tekst):
    slowa = re.findall(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,}", tekst)
    if not slowa:
        return 0.0, 0
    r = subprocess.run(["hunspell", "-i", "utf-8", "-d", SLOWNIK, "-l"], input="\n".join(slowa),
                       capture_output=True, text=True)
    zle = len([l for l in r.stdout.splitlines() if l.strip()])
    return max(0.0, 1 - zle / len(slowa)), len(slowa)


def stron(pdf):
    r = subprocess.run([f"{BIN}/pdfinfo", pdf], capture_output=True, text=True)
    m = re.search(r"Pages:\s+(\d+)", r.stdout)
    return int(m.group(1)) if m else 0


def ocr_strona(png, psm):
    r = subprocess.run([f"{BIN}/tesseract", png, "-", "-l", "pol", "--psm", str(psm)],
                       capture_output=True, text=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
    return r.stdout


def przetworz(akt, psm):
    rok, poz, nazwa, pdf = akt["rok"], akt["pozycja"], akt["nazwa"], akt["pdf"]
    n = stron(pdf)
    txt_cel = f"{TXTDIR}/{rok}/{os.path.splitext(nazwa)[0]}.txt"
    os.makedirs(os.path.dirname(txt_cel), exist_ok=True)
    warstwa = subprocess.run([f"{BIN}/pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    u, ns = udzial(warstwa)
    if ns >= 20 and u >= 0.80:
        metoda, tekst = "warstwa-tekstowa", warstwa
    elif os.path.exists(txt_cel):
        metoda, tekst = "ocr", open(txt_cel).read()
        u, ns = udzial(tekst)
    else:
        metoda = "ocr"
        kat = f"{TMP}/{os.path.splitext(nazwa)[0]}"
        os.makedirs(kat, exist_ok=True)
        strony = []
        for s in range(1, n + 1):
            subprocess.run([f"{BIN}/pdftoppm", "-r", "300", "-gray", "-png", "-f", str(s), "-l", str(s),
                            pdf, f"{kat}/s"], check=True)
            png = [f for f in os.listdir(kat) if f.endswith(".png")][0]
            strony.append(ocr_strona(f"{kat}/{png}", psm))
            os.remove(f"{kat}/{png}")
        shutil.rmtree(kat, ignore_errors=True)
        tekst = "\f".join(strony)
        u, ns = udzial(tekst)
    with open(txt_cel + ".part", "w") as f:
        f.write(tekst)
    os.replace(txt_cel + ".part", txt_cel)
    puste = sum(1 for s in tekst.split("\f") if len(s.strip()) < 20)
    powod = f"puste_strony={puste}" if puste else ""
    return [akt["eli"], pdf, n, metoda, f"{u:.4f}", len(tekst), powod]


def main():
    etap = sys.argv[1]
    akty = [json.loads(l) for l in open(PACZKA)]
    if etap == "pobierz":
        rej = json.load(open(REJ))
        zadania, wynik = [], {}
        for a in akty:
            t = [x["fileName"] for x in rej.get(a["eli"], {}).get("texts", []) if x["type"] == "O"]
            if not t:
                wynik[a["eli"]] = {**a, "nazwa": "", "pdf": "", "blad": "brak pliku O w rejestrze"}
                continue
            zadania.append((a, t[0]))  # części wieloczęściowe to ten sam plik
        def zad(x):
            a, nazwa = x
            pdf, err = pobierz(a["rok"], a["pozycja"], nazwa)
            log("pobierz", a["eli"], pdf or err)
            return a["eli"], {**a, "nazwa": nazwa, "pdf": pdf or "", "blad": err or ""}
        with ThreadPoolExecutor(4) as ex:
            for eli, w in ex.map(zad, zadania):
                wynik[eli] = w
        json.dump([wynik[a["eli"]] for a in akty], open(f"{ROB}/pobrane.json", "w"), ensure_ascii=False, indent=0)
    elif etap == "ocr":
        psm = int(sys.argv[2]) if len(sys.argv) > 2 else 1
        lista = json.load(open(f"{ROB}/pobrane.json"))
        wiersze = {}
        def zad(a):
            if a["blad"]:
                return [a["eli"], a["pdf"], 0, "blad", "", 0, a["blad"]]
            try:
                w = przetworz(a, psm)
            except Exception as e:
                w = [a["eli"], a["pdf"], 0, "blad", "", 0, f"{type(e).__name__}: {e}"[:150]]
            log("ocr", *w)
            return w
        with ThreadPoolExecutor(2) as ex:
            for w in ex.map(zad, lista):
                wiersze[w[0]] = w
        with open(f"{ROB}/wykaz.tsv.part", "w") as f:
            f.write("eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n")
            for a in lista:
                f.write("\t".join(map(str, wiersze[a["eli"]])) + "\n")
        os.replace(f"{ROB}/wykaz.tsv.part", f"{ROB}/wykaz.tsv")


if __name__ == "__main__":
    main()

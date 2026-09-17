#!/usr/bin/env python3
"""OCR stron z strony-do-ocr.tsv w kolejności priorytetu; przyrostowo (pomija gotowe pliki), 6 procesów."""
import csv, os, re, subprocess, sys, time, tempfile
from concurrent.futures import ThreadPoolExecutor
P = "/danaco/projekty/danaco-lex"
ROB = f"{P}/katalogowanie/ocr-akty/luka-g5-strony"
OUT = f"{P}/zrodla/01-akty-prawne/eli-O-ocr-strony/DU"
BIN = f"{P}/.narzedzia/ocr/env/bin"
SLOWNIK = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/pl_PL"
ENV = {**os.environ, "OMP_THREAD_LIMIT": "1"}
LOG = open(f"{ROB}/dziennik.log", "a")
WYN = open(f"{ROB}/wyniki.tsv", "a")
if WYN.tell() == 0:
    WYN.write("eli\tplik\tstrona\tw_mocy\tpowod\tznakow\twyrazow\tudzial_slownika\tsekund\tplik_txt\n")
def log(*a): print(time.strftime("%F %T"), *a, file=LOG, flush=True)
def udzial(t):
    sl = re.findall(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,}", t)
    if not sl: return 0.0, 0
    r = subprocess.run(["hunspell", "-i", "utf-8", "-d", SLOWNIK, "-l"], input="\n".join(sl), capture_output=True, text=True)
    return max(0.0, 1 - len([l for l in r.stdout.splitlines() if l.strip()]) / len(sl)), len(sl)
def zad(r):
    cel = f"{OUT}/{r['rok']}/{r['plik']}.p{r['strona']}.txt"
    if os.path.exists(cel): return
    t0 = time.time()
    try:
        with tempfile.TemporaryDirectory(dir=f"{ROB}/tmp") as td:
            s = r["strona"]
            subprocess.run([f"{BIN}/pdftoppm", "-r", "300", "-gray", "-png", "-f", s, "-l", s, r["pdf"], f"{td}/s"], check=True, capture_output=True, env=ENV, timeout=600)
            png = [f for f in os.listdir(td) if f.endswith(".png")][0]
            t = subprocess.run([f"{BIN}/tesseract", f"{td}/{png}", "-", "-l", "pol", "--psm", "1"], capture_output=True, text=True, env=ENV, timeout=900).stdout
        os.makedirs(os.path.dirname(cel), exist_ok=True)
        open(cel + ".part", "w").write(t); os.replace(cel + ".part", cel)
        u, n = udzial(t)
        WYN.write(f"{r['eli']}\t{r['plik']}\t{s}\t{r['w_mocy']}\t{r['powod']}\t{len(re.sub(r'\\s','',t))}\t{n}\t{u:.4f}\t{time.time()-t0:.0f}\t{cel}\n"); WYN.flush()
    except Exception as e:
        log("BLAD", r["plik"], r["strona"], type(e).__name__, str(e)[:200])
os.makedirs(f"{ROB}/tmp", exist_ok=True)
wiersze = list(csv.DictReader(open(f"{ROB}/strony-do-ocr.tsv"), delimiter="\t"))
log("START", len(wiersze), "stron w wykazie")
with ThreadPoolExecutor(6) as ex:
    list(ex.map(zad, wiersze))
log("KONIEC")

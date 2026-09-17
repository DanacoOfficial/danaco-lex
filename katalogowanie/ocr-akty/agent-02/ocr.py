#!/usr/bin/env python3
"""Pobranie skanow O i OCR aktow z paczki 02."""
import json, os, re, subprocess, sys, time, shutil, tempfile, statistics
from concurrent.futures import ThreadPoolExecutor

PROJ = "/danaco/projekty/danaco-lex"
NN = "02"
WORK = f"{PROJ}/katalogowanie/ocr-akty/agent-{NN}"
PACZKA = f"{PROJ}/katalogowanie/ocr-akty/paczki/paczka-{NN}.jsonl"
REJESTR = f"{PROJ}/zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json"
PDFDIR = f"{PROJ}/zrodla/01-akty-prawne/eli-O-przed2002/DU"
TXTDIR = f"{PROJ}/zrodla/01-akty-prawne/eli-O-ocr/DU"
ENV = f"{PROJ}/.narzedzia/ocr/env/bin"
SLOW = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik"
LOG = open(f"{WORK}/dziennik.log", "a", encoding="utf-8")


def log(msg):
    LOG.write(time.strftime("%H:%M:%S ") + msg + "\n"); LOG.flush()


class Slownik:
    """Sprawdzanie wyrazu regulami SFX/PFX hunspella bez rozwijania calego slownika."""
    def __init__(self):
        enc = "iso8859-2"
        self.dic = {}
        with open(f"{SLOW}/pl_PL.dic", encoding=enc, errors="replace") as f:
            next(f)
            for line in f:
                line = line.rstrip("\n")
                w, _, fl = line.partition("/")
                self.dic.setdefault(w.lower(), set()).update(fl)
        self.sfx, self.pfx = {}, {}
        with open(f"{SLOW}/pl_PL.aff", encoding=enc, errors="replace") as f:
            for line in f:
                p = line.split()
                if len(p) >= 5 and p[0] in ("SFX", "PFX"):
                    strip = "" if p[2] == "0" else p[2]
                    add = "" if p[3] == "0" else p[3].split("/")[0]
                    rule = (p[1], strip.lower(), re.compile(p[4].lower() + "$" if p[0] == "SFX" else "^" + p[4].lower()))
                    (self.sfx if p[0] == "SFX" else self.pfx).setdefault(add.lower(), []).append(rule)
        self.cache = {}

    def _sfx(self, w):
        if "" in self.dic.get(w, {""}) and w in self.dic:
            return True
        for i in range(len(w) + 1):
            add = w[i:]
            for fl, strip, cond in self.sfx.get(add, ()):
                stem = w[:i] + strip
                if stem in self.dic and fl in self.dic[stem] and cond.search(stem):
                    return True
        return False

    def ok(self, w):
        w = w.lower()
        if w in self.cache:
            return self.cache[w]
        r = w in self.dic or self._sfx(w)
        if not r:
            for i in range(1, min(len(w), 5)):
                for fl, strip, cond in self.pfx.get(w[:i], ()):
                    rest = strip + w[i:]
                    if rest in self.dic and fl in self.dic[rest] and cond.search(rest):
                        r = True; break
                if r: break
        self.cache[w] = r
        return r

    def udzial(self, text):
        words = re.findall(r"[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,}", text)
        if not words:
            return 0.0, 0
        return sum(self.ok(x) for x in words) / len(words), len(words)


def atom_write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(data)
    os.replace(tmp, path)


def pobierz(rok, poz, nazwa):
    dest = f"{PDFDIR}/{rok}/{nazwa}"
    if os.path.exists(dest):
        return dest, None
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    urls = [f"https://api.sejm.gov.pl/eli/acts/DU/{rok}/{poz}/text/O/{nazwa}",
            f"https://eli.gov.pl/api/acts/DU/{rok}/{poz}/text/O/{nazwa}"]
    err = "brak"
    for proba in range(6):
        url = urls[0] if proba < 4 else urls[1]
        part = dest + ".part"
        r = subprocess.run(["curl", "-sS", "-L", "--max-time", "180", "-o", part, "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip() == "200" and os.path.getsize(part) > 10000:
            with open(part, "rb") as f:
                if f.read(4) == b"%PDF":
                    os.replace(part, dest); return dest, None
            err = "brak naglowka %PDF"
        else:
            err = f"http={r.stdout.strip()} rc={r.returncode} {r.stderr.strip()[:80]}"
        if os.path.exists(part): os.remove(part)
        time.sleep(2 * (proba + 1))
    return None, err


def strony(pdf):
    r = subprocess.run([f"{ENV}/pdfinfo", pdf], capture_output=True, text=True)
    m = re.search(r"Pages:\s+(\d+)", r.stdout)
    return int(m.group(1)) if m else 0


def ocr_strony(pngs, psm):
    out = []
    for p in pngs:
        r = subprocess.run([f"{ENV}/tesseract", p, "-", "-l", "pol", "--psm", str(psm)],
                           capture_output=True, text=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
        out.append(r.stdout)
    return out


def przetworz(akt, sl):
    eli, rok, nazwa = akt["eli"], akt["rok"], akt["nazwa"]
    pdf = akt.get("pdf")
    if not pdf:
        return [eli, "", 0, "blad", "", 0, akt.get("blad", "brak pdf")]
    n = strony(pdf)
    txt_path = f"{TXTDIR}/{rok}/{os.path.splitext(nazwa)[0]}.txt"
    r = subprocess.run([f"{ENV}/pdftotext", "-layout", pdf, "-"], capture_output=True, text=True)
    u, nw = sl.udzial(r.stdout)
    if nw >= 20 and u >= 0.80:
        text = r.stdout.rstrip("\f")
        atom_write(txt_path, text)
        puste = sum(1 for s in text.split("\f") if len(s.strip()) < 20)
        return [eli, pdf, n, "warstwa-tekstowa", f"{u:.3f}", len(text), f"puste_strony={puste}"]
    tmp = tempfile.mkdtemp(prefix="tmp-", dir=f"{WORK}/tmp")
    try:
        subprocess.run([f"{ENV}/pdftoppm", "-r", "300", "-gray", "-png", pdf, f"{tmp}/s"], check=True,
                       capture_output=True)
        pngs = sorted(os.path.join(tmp, x) for x in os.listdir(tmp) if x.endswith(".png"))
        t1 = ocr_strony(pngs, 1)
        probka = pngs[:3]
        t3 = ocr_strony(probka, 3)
        u1 = sl.udzial("\n".join(t1[:len(probka)]))[0]
        u3 = sl.udzial("\n".join(t3))[0]
        psm = 1
        if u3 > u1 + 0.01:
            psm = 3
            t1 = t3 + ocr_strony(pngs[len(probka):], 3)
        text = "\f".join(t1)
        atom_write(txt_path, text)
        u, _ = sl.udzial(text)
        puste = sum(1 for s in t1 if len(s.strip()) < 20)
        log(f"{eli} psm1={u1:.3f} psm3={u3:.3f} wybrano={psm}")
        return [eli, pdf, n, "ocr", f"{u:.3f}", len(text), f"psm={psm} puste_strony={puste}"]
    except Exception as e:
        return [eli, pdf, n, "blad", "", 0, f"ocr: {e}"[:200]]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    t0 = time.time()
    os.makedirs(f"{WORK}/tmp", exist_ok=True)
    rej = json.load(open(REJESTR))
    akty = []
    for line in open(PACZKA):
        a = json.loads(line)
        rec = rej.get(a["eli"])
        names = [] if not rec else list(dict.fromkeys(t["fileName"] for t in rec.get("texts", []) if t.get("type") == "O"))
        a["nazwa"] = names[0] if names else ""
        if not names:
            a["blad"] = "brak pliku O w rejestrze"
        akty.append(a)
    log(f"start: {len(akty)} aktow")

    def dl(a):
        if a["nazwa"]:
            p, err = pobierz(a["rok"], a["pozycja"], a["nazwa"])
            a["pdf"] = p
            if err: a["blad"] = f"pobieranie: {err}"
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(dl, akty))
    log(f"pobrano: {sum(1 for a in akty if a.get('pdf'))} w {time.time()-t0:.0f}s")

    sl = Slownik()
    CACHE = f"{WORK}/wyniki.jsonl"
    gotowe = {}
    if os.path.exists(CACHE):
        for l in open(CACHE):
            w = json.loads(l); gotowe[w[0]] = w
    import threading
    lock = threading.Lock()
    def job(a):
        if a["eli"] in gotowe and gotowe[a["eli"]][3] != "blad":
            return gotowe[a["eli"]]
        w = przetworz(a, sl)
        with lock, open(CACHE, "a", encoding="utf-8") as f:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")
        return w
    with ThreadPoolExecutor(2) as ex:
        wyniki = list(ex.map(job, akty))
    with open(f"{WORK}/wykaz.tsv.part", "w", encoding="utf-8") as f:
        f.write("eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n")
        for w in wyniki:
            f.write("\t".join(str(x).replace("\t", " ") for x in w) + "\n")
    os.replace(f"{WORK}/wykaz.tsv.part", f"{WORK}/wykaz.tsv")
    log(f"koniec w {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()

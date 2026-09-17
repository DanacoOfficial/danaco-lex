import json, os, re, subprocess, sys, time, shutil, statistics
from concurrent.futures import ThreadPoolExecutor

BAZA = '/danaco/projekty/danaco-lex'
ROB = f'{BAZA}/katalogowanie/ocr-akty/agent-03'
ENV = f'{BAZA}/.narzedzia/ocr/env/bin'
SLOW = '/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/'
PDFDIR = f'{BAZA}/zrodla/01-akty-prawne/eli-O-przed2002/DU'
TXTDIR = f'{BAZA}/zrodla/01-akty-prawne/eli-O-ocr/DU'
LOG = open(f'{ROB}/dziennik.log', 'a')


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, file=LOG, flush=True)


def slownik():
    sfx, pfx = {}, {}
    lines = open(SLOW + 'pl_PL.aff', encoding='iso-8859-2').read().splitlines()
    for l in lines:
        p = l.split()
        if len(p) >= 5 and p[0] in ('SFX', 'PFX'):
            strip = '' if p[2] == '0' else p[2]
            add = '' if p[3] == '0' else p[3].split('/')[0]
            (sfx if p[0] == 'SFX' else pfx).setdefault(p[1], []).append((strip, add, re.compile((p[4] + '$') if p[0] == 'SFX' else ('^' + p[4]))))
    s = set()
    with open(SLOW + 'pl_PL.dic', encoding='iso-8859-2') as f:
        next(f)
        for l in f:
            w, _, fl = l.strip().partition('/')
            w = w.lower()
            s.add(w)
            for c in fl:
                for strip, add, cond in sfx.get(c, ()):
                    if cond.search(w) and w.endswith(strip):
                        s.add(w[:len(w) - len(strip)] + add)
    return s


SL = None
WYRAZ = re.compile(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+')


def udzial(t):
    ws = [w.lower() for w in WYRAZ.findall(t) if len(w) > 1]
    if not ws:
        return 0.0, 0
    ok = sum(1 for w in ws if w in SL or (w.startswith('nie') and w[3:] in SL))
    return ok / len(ws), len(ws)


def pobierz(eli, nazwa):
    _, rok, poz = eli.split('/')
    cel = f'{PDFDIR}/{rok}/{nazwa}'
    if os.path.exists(cel):
        return cel, None
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    part = cel + '.part'
    blad = None
    for proba in range(8):
        for host in ('https://api.sejm.gov.pl/eli', 'https://eli.gov.pl/api'):
            r = subprocess.run(['curl', '-sS', '-L', '--max-time', '180', '-o', part, '-w', '%{http_code}',
                                f'{host}/acts/DU/{rok}/{poz}/text/O/{nazwa}'], capture_output=True, text=True)
            try:
                with open(part, 'rb') as f:
                    ok = f.read(4) == b'%PDF'
            except OSError:
                ok = False
            if r.returncode == 0 and r.stdout == '200' and ok:
                os.replace(part, cel)
                return cel, None
            blad = f'{host} rc={r.returncode} http={r.stdout} pdf={ok}'
        time.sleep(3 * (proba + 1))
    if os.path.exists(part):
        os.remove(part)
    return None, blad


def stron(pdf):
    out = subprocess.run([f'{ENV}/pdfinfo', pdf], capture_output=True, text=True).stdout
    m = re.search(r'Pages:\s+(\d+)', out)
    return int(m.group(1)) if m else 0


def ocr_strona(pdf, n, tmp, psm):
    base = f'{tmp}/s{n}'
    subprocess.run([f'{ENV}/pdftoppm', '-r', '300', '-gray', '-png', '-f', str(n), '-l', str(n), '-singlefile', pdf, base], check=True)
    png = base + '.png'
    t = subprocess.run([f'{ENV}/tesseract', png, '-', '-l', 'pol', '--psm', str(psm)], capture_output=True, text=True).stdout
    return t, png


def przetworz(eli, nazwa, pdf):
    rok = eli.split('/')[1]
    st = stron(pdf)
    cel = f'{TXTDIR}/{rok}/{nazwa[:-4] if nazwa.endswith(".pdf") else nazwa}.txt'
    warstwa = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    u, n = udzial(warstwa)
    if n >= 20 and u >= 0.8:
        tekst, metoda, powod = warstwa, 'warstwa-tekstowa', f'warstwa {u:.2f}'
    else:
        tmp = f'{ROB}/tmp/{nazwa}'
        os.makedirs(tmp, exist_ok=True)
        strony = []
        for i in range(1, st + 1):
            t, png = ocr_strona(pdf, i, tmp, 1)
            if i <= 3 and st >= 1:
                t3 = subprocess.run([f'{ENV}/tesseract', png, '-', '-l', 'pol', '--psm', '3'], capture_output=True, text=True).stdout
                if udzial(t3)[0] > udzial(t)[0] + 0.02:
                    log(eli, 'strona', i, 'psm3 lepszy', f'{udzial(t3)[0]:.3f}>{udzial(t)[0]:.3f}')
                    t = t3
            os.remove(png)
            strony.append(t)
        shutil.rmtree(tmp, ignore_errors=True)
        tekst = '\f'.join(strony)
        metoda = 'ocr'
        puste = sum(1 for s in strony if len(s.strip()) < 50)
        powod = f'warstwa {u:.2f}/{n} wyr.; stron bez tekstu {puste}'
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    with open(cel + '.part', 'w') as f:
        f.write(tekst)
    os.replace(cel + '.part', cel)
    uk, _ = udzial(tekst)
    return [eli, pdf, st, metoda, f'{uk:.4f}', len(tekst), powod]


def main():
    global SL
    t0 = time.time()
    nazwy = json.load(open(f'{ROB}/nazwy-O.json'))
    SL = slownik()
    log('slownik form', len(SL))
    wykaz = f'{ROB}/wykaz.tsv'
    zrobione = set()
    if os.path.exists(wykaz):
        zrobione = {l.split('\t')[0] for l in open(wykaz) if l.strip() and not l.startswith('eli\t')}
    else:
        open(wykaz, 'w').write('eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n')
    zadania = [(e, n[0] if n else None) for e, n in nazwy.items() if e not in zrobione]
    wf = open(wykaz, 'a')

    def zapisz(w):
        wf.write('\t'.join(map(str, w)) + '\n')
        wf.flush()

    def pob(a):
        e, n = a
        if not n:
            return e, n, None, 'brak nazwy O w rejestrze'
        p, b = pobierz(e, n)
        log('pobrano' if p else 'blad pobrania', e, b or '')
        return e, n, p, b

    ocr = ThreadPoolExecutor(2)
    fut = []
    with ThreadPoolExecutor(4) as dl:
        for e, n, p, b in dl.map(pob, zadania):
            if not p:
                zapisz([e, '', 0, 'blad', '', 0, b])
                continue
            fut.append((e, n, p, ocr.submit(przetworz, e, n, p)))
    for e, n, p, f in fut:
        try:
            w = f.result()
        except Exception as ex:
            w = [e, p, 0, 'blad', '', 0, f'OCR: {ex}']
        log('gotowe', *w)
        zapisz(w)
    ocr.shutdown()
    log('czas s', int(time.time() - t0))


if __name__ == '__main__':
    main()

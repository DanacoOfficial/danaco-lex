#!/usr/bin/env python3
"""Paczka 06: pobranie skanow O, warstwa tekstowa albo OCR, kontrola jakosci, wykaz.tsv."""
import json, os, re, subprocess, sys, time, shutil, tempfile, urllib.request
from concurrent.futures import ThreadPoolExecutor

LEX = '/danaco/projekty/danaco-lex'
NN = '06'
WORK = f'{LEX}/katalogowanie/ocr-akty/agent-{NN}'
PACZKA = f'{LEX}/katalogowanie/ocr-akty/paczki/paczka-{NN}.jsonl'
REJESTR = f'{LEX}/zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json'
PDFDIR = f'{LEX}/zrodla/01-akty-prawne/eli-O-przed2002/DU'
TXTDIR = f'{LEX}/zrodla/01-akty-prawne/eli-O-ocr/DU'
BIN = f'{LEX}/.narzedzia/ocr/env/bin'
DIC = '/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/pl_PL'
LOG = open(f'{WORK}/dziennik.log', 'a')
ENV = dict(os.environ, OMP_THREAD_LIMIT='1')


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, file=LOG, flush=True)


def fetch(rok, poz, name, dest):
    if os.path.exists(dest) and open(dest, 'rb').read(4) == b'%PDF':
        return 'jest'
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    urls = [f'https://api.sejm.gov.pl/eli/acts/DU/{rok}/{poz}/text/O/{name}',
            f'https://eli.gov.pl/api/acts/DU/{rok}/{poz}/text/O/{name}']
    err = ''
    for attempt in range(6):
        for u in urls:
            try:
                with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'danaco-lex'}), timeout=120) as r:
                    data = r.read()
                if data[:4] != b'%PDF':
                    err = f'nie-PDF {len(data)} B z {u}'
                    continue
                with open(dest + '.part', 'wb') as f:
                    f.write(data)
                os.replace(dest + '.part', dest)
                return 'pobrano'
            except Exception as e:
                err = f'{type(e).__name__}: {e}'
        time.sleep(3 * (attempt + 1))
    raise RuntimeError('pobranie: ' + err)


WORD = re.compile(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,}')


def dict_share(text):
    words = WORD.findall(text)
    if not words:
        return 0.0, 0
    p = subprocess.run(['hunspell', '-d', DIC, '-i', 'utf-8', '-l'], input='\n'.join(words),
                       capture_output=True, text=True)
    bad = len([l for l in p.stdout.splitlines() if l.strip()])
    return max(0.0, 1 - bad / len(words)), len(words)


def pages(pdf):
    out = subprocess.run([f'{BIN}/pdfinfo' if os.path.exists(f'{BIN}/pdfinfo') else 'pdfinfo', pdf],
                         capture_output=True, text=True).stdout
    m = re.search(r'Pages:\s+(\d+)', out)
    return int(m.group(1)) if m else 0


def ocr_page(png, psm):
    return subprocess.run([f'{BIN}/tesseract', png, '-', '-l', 'pol', '--psm', str(psm)],
                          capture_output=True, text=True, env=ENV).stdout


def process(akt, name, pdf, psm):
    n = pages(pdf)
    txt = subprocess.run([f'{BIN}/pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    share, nw = dict_share(txt)
    if nw >= 20 and share >= 0.80:
        return 'warstwa-tekstowa', txt, n
    tmp = tempfile.mkdtemp(dir=f'{WORK}/tmp')
    try:
        subprocess.run([f'{BIN}/pdftoppm', '-r', '300', '-gray', '-png', pdf, f'{tmp}/s'], check=True,
                       capture_output=True)
        pngs = sorted(os.listdir(tmp), key=lambda s: int(re.findall(r'\d+', s)[-1]))
        out = []
        for p in pngs:
            out.append(ocr_page(f'{tmp}/{p}', psm))
            os.remove(f'{tmp}/{p}')
        return 'ocr', '\f'.join(out), n or len(pngs)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    os.makedirs(f'{WORK}/tmp', exist_ok=True)
    psm = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    rej = json.load(open(REJESTR))
    akty = [json.loads(l) for l in open(PACZKA)]
    zadania, wiersze = [], {}
    seen = {}
    for a in akty:
        r = rej.get(a['eli'], {})
        names = [t['fileName'] for t in r.get('texts', []) if t.get('type') == 'O']
        if not names:
            wiersze[a['eli']] = [a['eli'], '', '', 'blad', '', '', 'brak postaci O w rejestrze']
            continue
        name = names[0]
        pdf = f"{PDFDIR}/{a['rok']}/{name}"
        zadania.append((a, name, pdf))
    log('start', len(akty), 'aktow, zadan', len(zadania))

    def dl(z):
        a, name, pdf = z
        try:
            return z, fetch(a['rok'], a['pozycja'], name, pdf), ''
        except Exception as e:
            return z, None, str(e)

    ok = []
    with ThreadPoolExecutor(4) as ex:
        for z, st, err in ex.map(dl, zadania):
            if st is None:
                wiersze[z[0]['eli']] = [z[0]['eli'], z[2], '', 'blad', '', '', err]
                log('BLAD', z[0]['eli'], err)
            else:
                ok.append(z)
    log('pobrane', len(ok))

    def run(z):
        a, name, pdf = z
        dest = f"{TXTDIR}/{a['rok']}/{os.path.splitext(name)[0]}.txt"
        try:
            if os.path.exists(dest):
                txt = open(dest).read(); mf = f"{WORK}/metody/{a['eli'].replace('/', '_')}"; metoda = open(mf).read().strip() if os.path.exists(mf) else 'ocr'
                n = pages(pdf)
            else:
                metoda, txt, n = process(a, name, pdf, psm)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest + '.part', 'w') as f:
                    f.write(txt)
                os.replace(dest + '.part', dest)
                os.makedirs(f'{WORK}/metody', exist_ok=True)
                open(f"{WORK}/metody/{a['eli'].replace('/', '_')}", 'w').write(metoda)
            share, nw = dict_share(txt)
            puste = sum(1 for s in txt.split('\f')[:max(n, 1)] if len(s.strip()) < 20)
            powod = f'stron bez tekstu: {puste}' if puste else ''
            log(a['eli'], metoda, n, f'{share:.3f}', len(txt))
            return a['eli'], [a['eli'], pdf, n, metoda, f'{share:.3f}', len(txt), powod]
        except Exception as e:
            log('BLAD', a['eli'], e)
            return a['eli'], [a['eli'], pdf, '', 'blad', '', '', f'{type(e).__name__}: {e}'[:300]]

    with ThreadPoolExecutor(2) as ex:
        for eli, w in ex.map(run, ok):
            wiersze[eli] = w
    with open(f'{WORK}/wykaz.tsv.part', 'w') as f:
        f.write('eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n')
        for a in akty:
            f.write('\t'.join(str(x) for x in wiersze[a['eli']]) + '\n')
    os.replace(f'{WORK}/wykaz.tsv.part', f'{WORK}/wykaz.tsv')
    log('koniec')


if __name__ == '__main__':
    main()

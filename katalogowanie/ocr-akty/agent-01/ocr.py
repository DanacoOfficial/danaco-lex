#!/usr/bin/env python3
"""Paczka 01: pobranie skanow O, warstwa tekstowa albo OCR, kontrola jakosci, wykaz.tsv."""
import json, os, re, subprocess, sys, time, shutil, tempfile, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor

P = '/danaco/projekty/danaco-lex'
NN = '01'
WORK = f'{P}/katalogowanie/ocr-akty/agent-{NN}'
ENV = f'{P}/.narzedzia/ocr/env/bin'
DIC = '/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/pl_PL'
PDFDIR = f'{P}/zrodla/01-akty-prawne/eli-O-przed2002/DU'
TXTDIR = f'{P}/zrodla/01-akty-prawne/eli-O-ocr/DU'
LOG = open(f'{WORK}/dziennik.log', 'a', buffering=1)
lock = threading.Lock()
os.environ['OMP_THREAD_LIMIT'] = '1'
DONE = {}
if os.path.exists(f'{WORK}/dziennik.log'):
    for l in open(f'{WORK}/dziennik.log'):
        m = re.match(r'\S+ (D\d+\.pdf) (ocr|warstwa-tekstowa) stron=(\d+) udzial=([\d.]+) znakow=(\d+)', l)
        if m:
            DONE[m.group(1)] = m.groups()


def log(msg):
    with lock:
        LOG.write(time.strftime('%H:%M:%S ') + msg + '\n')


def dict_share(text):
    words = re.findall(r'[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]{2,}', text)
    if not words:
        return 0.0, 0
    r = subprocess.run(['hunspell', '-d', DIC, '-i', 'utf-8', '-l'], input='\n'.join(words),
                       capture_output=True, text=True)
    bad = len([w for w in r.stdout.split('\n') if w])
    return 1 - bad / len(words), len(words)


def download(year, name):
    dst = f'{PDFDIR}/{year}/{name}'
    if os.path.exists(dst):
        return dst, None
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    err = None
    for attempt in range(8):
        for base in ('https://api.sejm.gov.pl/eli', 'https://eli.gov.pl/api'):
            url = f'{base}/acts/DU/{year}/{download.pos[name]}/text/O/{name}'
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'danaco-lex-ocr'})
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                if data[:4] != b'%PDF':
                    err = f'nie PDF ({len(data)} B) z {base}'
                    continue
                with open(dst + '.part', 'wb') as f:
                    f.write(data)
                os.replace(dst + '.part', dst)
                return dst, None
            except Exception as e:
                err = f'{base}: {e}'
        time.sleep(2 + attempt * 3)
    return None, err


download.pos = {}


def pages_of(pdf):
    r = subprocess.run([f'{ENV}/pdfinfo' if os.path.exists(f'{ENV}/pdfinfo') else 'pdfinfo', pdf],
                       capture_output=True, text=True)
    m = re.search(r'Pages:\s+(\d+)', r.stdout)
    return int(m.group(1)) if m else 0


def ocr_page(pdf, page, tmp, psm):
    base = f'{tmp}/p{page}'
    subprocess.run([f'{ENV}/pdftoppm', '-r', '300', '-gray', '-png', '-f', str(page), '-l', str(page),
                    '-singlefile', pdf, base], check=True, capture_output=True)
    png = base + '.png'
    txt = ocr_png(png, psm)
    os.remove(png)
    return txt


def ocr_png(png, psm):
    r = subprocess.run([f'{ENV}/tesseract', png, '-', '-l', 'pol', '--psm', str(psm)],
                       capture_output=True, text=True)
    return r.stdout


def choose_psm(pdf):
    """Porownanie --psm 1 i --psm 3 na 3 stronach; wybor wedlug udzialu slownika."""
    tmp = tempfile.mkdtemp(dir=f'{WORK}/tmp')
    res = {1: [], 3: []}
    n = pages_of(pdf)
    for page in range(1, min(3, n) + 1):
        base = f'{tmp}/p{page}'
        subprocess.run([f'{ENV}/pdftoppm', '-r', '300', '-gray', '-png', '-f', str(page), '-l', str(page),
                        '-singlefile', pdf, base], check=True, capture_output=True)
        for psm in (1, 3):
            res[psm].append(ocr_png(base + '.png', psm))
        os.remove(base + '.png')
    shutil.rmtree(tmp)
    s1 = dict_share('\n'.join(res[1]))[0]
    s3 = dict_share('\n'.join(res[3]))[0]
    return (1 if s1 >= s3 else 3), s1, s3


def process(item, psm):
    year, name, elis = item
    pdf = f'{PDFDIR}/{year}/{name}'
    out = f'{TXTDIR}/{year}/{name[:-4]}.txt'
    if name in DONE and os.path.exists(out):
        _, method, n, share, chars = DONE[name]
        text = open(out).read()
        empty = sum(1 for t in text.split('\f') if len(t.strip()) < 20)
        reason = f'puste strony: {empty}' if empty else ''
        if float(share) < 0.7:
            reason = (reason + '; ' if reason else '') + 'udzial slownika < 70%'
        return [(e, pdf, int(n), method, share, int(chars), reason) for e in elis]
    n = pages_of(pdf)
    r = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True)
    layer = r.stdout
    share, nw = dict_share(layer)
    if nw >= 20 and share >= 0.8:
        method, text = 'warstwa-tekstowa', layer.rstrip('\f')
    else:
        method = 'ocr'
        tmp = tempfile.mkdtemp(dir=f'{WORK}/tmp')
        texts = [ocr_page(pdf, p, tmp, psm) for p in range(1, n + 1)]
        shutil.rmtree(tmp)
        text = '\f'.join(texts)
        share, nw = dict_share(text)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out + '.part', 'w') as f:
        f.write(text)
    os.replace(out + '.part', out)
    empty = sum(1 for t in text.split('\f') if len(t.strip()) < 20)
    reason = f'puste strony: {empty}' if empty else ''
    if share < 0.7:
        reason = (reason + '; ' if reason else '') + 'udzial slownika < 70%'
    log(f'{name} {method} stron={n} udzial={share:.3f} znakow={len(text)}')
    return [(e, pdf, n, method, f'{share:.4f}', len(text), reason) for e in elis]


def main():
    os.makedirs(f'{WORK}/tmp', exist_ok=True)
    t0 = time.time()
    reg = json.load(open(f'{P}/zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json'))
    acts = [json.loads(l) for l in open(f'{P}/katalogowanie/ocr-akty/paczki/paczka-{NN}.jsonl')]
    rows, files = [], {}
    for a in acts:
        names = sorted({t['fileName'] for t in reg.get(a['eli'], {}).get('texts', []) if t.get('type') == 'O'})
        if not names:
            rows.append((a['eli'], '', 0, 'blad', '', 0, 'brak pliku O w rejestrze'))
            continue
        name = names[0]
        download.pos[name] = a['pozycja']
        files.setdefault((a['rok'], name), []).append(a['eli'])
    del reg
    items = [(y, n, e) for (y, n), e in files.items()]
    log(f'aktow={len(acts)} plikow={len(items)}')
    ok = []
    with ThreadPoolExecutor(4) as ex:
        for it, (path, err) in zip(items, ex.map(lambda it: download(it[0], it[1]), items)):
            if path:
                ok.append(it)
            else:
                log(f'blad pobrania {it[1]}: {err}')
                rows += [(e, '', 0, 'blad', '', 0, f'pobranie: {err}') for e in it[2]]
    log(f'pobrano={len(ok)} czas={time.time()-t0:.0f}s')
    # wybor psm na pierwszym wielostronicowym akcie bez warstwy tekstowej
    psm, note = 1, 'domyslnie psm 1'
    if os.path.exists(f'{WORK}/wybor-psm.txt'):
        note = open(f'{WORK}/wybor-psm.txt').read().strip()
        psm = int(note.split()[-1])
        ok_psm = True
    else:
        ok_psm = False
    for y, n, e in ([] if ok_psm else sorted(ok, key=lambda i: -pages_of(f'{PDFDIR}/{i[0]}/{i[1]}'))):
        pdf = f'{PDFDIR}/{y}/{n}'
        if dict_share(subprocess.run(['pdftotext', pdf, '-'], capture_output=True, text=True).stdout)[0] < 0.8:
            psm, s1, s3 = choose_psm(pdf)
            note = f'porownanie na {n} (3 strony): psm1={s1:.3f} psm3={s3:.3f} -> wybrano psm {psm}'
            break
    log(note)
    if not ok_psm:
        with open(f'{WORK}/wybor-psm.txt', 'w') as f:
            f.write(note + '\n')
    with ThreadPoolExecutor(2) as ex:
        futs = {ex.submit(process, it, psm): it for it in ok}
        for fu, it in futs.items():
            try:
                rows += fu.result()
            except Exception as exc:
                log(f'blad OCR {it[1]}: {exc}')
                rows += [(e, f'{PDFDIR}/{it[0]}/{it[1]}', 0, 'blad', '', 0, f'OCR: {exc}') for e in it[2]]
    rows.sort()
    with open(f'{WORK}/wykaz.tsv.part', 'w') as f:
        f.write('eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n')
        for r in rows:
            f.write('\t'.join(map(str, r)) + '\n')
    os.replace(f'{WORK}/wykaz.tsv.part', f'{WORK}/wykaz.tsv')
    log(f'koniec czas={time.time()-t0:.0f}s')


if __name__ == '__main__':
    main()

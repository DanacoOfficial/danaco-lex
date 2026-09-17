"""Agent 05: pobranie skanów O, warstwa tekstowa albo OCR, kontrola jakości, wykaz.tsv."""
import json, os, sys, time, subprocess, shutil, urllib.request, tempfile, statistics
from concurrent.futures import ThreadPoolExecutor
import slownik
os.environ['OMP_THREAD_LIMIT'] = '1'

P = '/danaco/projekty/danaco-lex/'
AG = P + 'katalogowanie/ocr-akty/agent-05/'
ENV = P + '.narzedzia/ocr/env/bin/'
PDFD = P + 'zrodla/01-akty-prawne/eli-O-przed2002/DU/'
TXTD = P + 'zrodla/01-akty-prawne/eli-O-ocr/DU/'
LOG = open(AG + 'dziennik.log', 'a')
def log(*a):
    print(time.strftime('%H:%M:%S'), *a, file=LOG, flush=True)

akty = [json.loads(l) for l in open(P + 'katalogowanie/ocr-akty/paczki/paczka-05.jsonl')]
rej = json.load(open(P + 'zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json'))
S = slownik.formy()

def nazwy_O(eli):
    return [t['fileName'] for t in (rej.get(eli) or {}).get('texts', []) if t.get('type') == 'O']

def pobierz(a):
    eli, rok, poz = a['eli'], a['rok'], a['pozycja']
    nz = nazwy_O(eli)
    if not nz:
        return None, 'brak pliku O w rejestrze'
    nazwa = nz[0]
    stem = nazwa[:-4] if nazwa.lower().endswith('.pdf') else nazwa
    cel = f'{PDFD}{rok}/{stem}.pdf'
    if os.path.exists(cel) and open(cel, 'rb').read(4) == b'%PDF':
        return cel, ''
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    powod = ''
    for proba in range(8):
        for baza in ('https://api.sejm.gov.pl/eli/acts', 'https://eli.gov.pl/api/acts'):
            url = f'{baza}/DU/{rok}/{poz}/text/O/{nazwa}'
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 danaco-lex'})
                with urllib.request.urlopen(req, timeout=120) as r:
                    dane = r.read()
                if dane[:4] != b'%PDF':
                    powod = f'{url}: nie PDF ({len(dane)} B)'; continue
                with open(cel + '.part', 'wb') as f: f.write(dane)
                os.replace(cel + '.part', cel)
                return cel, ''
            except Exception as e:
                powod = f'{url}: {e}'
        time.sleep(2 + proba * 3)
    return None, 'pobranie: ' + powod[:200]

def stron(pdf):
    out = subprocess.run([ENV + 'pdfinfo', pdf] if os.path.exists(ENV + 'pdfinfo') else ['pdfinfo', pdf], capture_output=True, text=True).stdout
    for l in out.splitlines():
        if l.startswith('Pages:'): return int(l.split()[1])
    return 0

def zapisz(cel, tekst):
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    with open(cel + '.part', 'w', encoding='utf-8') as f: f.write(tekst)
    os.replace(cel + '.part', cel)

PSM = {}
def ocr_strony(pdf, n, psm):
    td = tempfile.mkdtemp(dir=AG + 'tmp')
    strony = []
    try:
        for i in range(1, n + 1):
            base = f'{td}/s'
            subprocess.run([ENV + 'pdftoppm', '-r', '300', '-gray', '-png', '-f', str(i), '-l', str(i), '-singlefile', pdf, base], check=True, capture_output=True)
            t = subprocess.run([ENV + 'tesseract', base + '.png', '-', '-l', 'pol', '--psm', str(psm)], capture_output=True, text=True).stdout
            os.remove(base + '.png')
            strony.append(t)
    finally:
        shutil.rmtree(td, ignore_errors=True)
    return strony

def przetworz(a, pdf):
    rok = a['rok']; stem = os.path.basename(pdf)[:-4]
    cel = f'{TXTD}{rok}/{stem}.txt'
    n = stron(pdf)
    warstwa = subprocess.run(['pdftotext' if not os.path.exists(ENV + 'pdftotext') else ENV + 'pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    u, nw = slownik.udzial(warstwa, S)
    if nw >= 20 and u >= 0.80:
        zapisz(cel, warstwa)
        return dict(stron=n, metoda='warstwa-tekstowa', udzial=u, znakow=len(warstwa), puste=sum(1 for s in warstwa.split('\f')[:n] if len(s.strip()) < 20), powod='')
    if os.path.exists(cel):
        strony = open(cel, encoding='utf-8').read().split('\f')
        if len(strony) == n:
            u1, _ = slownik.udzial('\f'.join(strony), S)
            return dict(stron=n, metoda='ocr', udzial=u1, znakow=len('\f'.join(strony)), puste=sum(1 for x in strony if len(x.strip()) < 20), powod='psm1')
    strony = ocr_strony(pdf, n, 1)
    tekst = '\f'.join(strony)
    u1, _ = slownik.udzial(tekst, S)
    wyb = 'psm1'
    zapisz(cel, tekst)
    return dict(stron=n, metoda='ocr', udzial=u1, znakow=len(tekst), puste=sum(1 for s in strony if len(s.strip()) < 20), powod=wyb)

def main():
    t0 = time.time()
    log('start', len(akty))
    with ThreadPoolExecutor(4) as ex:
        pobrane = list(ex.map(pobierz, akty))
    log('pobieranie zakonczone', sum(1 for p, _ in pobrane if p), 'z', len(akty), f'{time.time()-t0:.0f}s')
    wyniki = {}
    widziane = {}
    def job(i):
        a = akty[i]; pdf, pw = pobrane[i]
        if not pdf:
            return i, dict(stron=0, metoda='blad', udzial='', znakow=0, puste='', powod=pw)
        try:
            r = przetworz(a, pdf); log(a['eli'], r['metoda'], f"{r['udzial']:.3f}"); return i, r
        except Exception as e:
            return i, dict(stron=0, metoda='blad', udzial='', znakow=0, puste='', powod=f'ocr: {e}'[:200])
    # akty wieloczęściowe/wspólny plik: przetwarzaj każdy PDF raz
    kolej = []
    for i, (pdf, _) in enumerate(pobrane):
        if pdf and pdf in widziane: continue
        if pdf: widziane[pdf] = i
        kolej.append(i)
    with ThreadPoolExecutor(2) as ex:
        for i, r in ex.map(job, kolej): wyniki[i] = r
    for i, (pdf, _) in enumerate(pobrane):
        if i not in wyniki: wyniki[i] = dict(wyniki[widziane[pdf]])
    with open(AG + 'wykaz.tsv.part', 'w') as f:
        f.write('eli\tplik_pdf\tstron\tmetoda\tudzial_slownika\tznakow\tpowod\n')
        for i, a in enumerate(akty):
            r = wyniki[i]; pdf = pobrane[i][0] or ''
            u = f"{r['udzial']:.4f}" if r['udzial'] != '' else ''
            powod = r['powod']
            if r.get('puste'): powod = (powod + f"; stron bez tekstu: {r['puste']}").strip('; ')
            f.write(f"{a['eli']}\t{pdf}\t{r['stron']}\t{r['metoda']}\t{u}\t{r['znakow']}\t{powod}\n")
    os.replace(AG + 'wykaz.tsv.part', AG + 'wykaz.tsv')
    log('koniec', f'{time.time()-t0:.0f}s')

if __name__ == '__main__':
    main()

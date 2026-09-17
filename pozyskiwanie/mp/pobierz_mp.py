#!/usr/bin/env python3
"""Pobieranie Monitora Polskiego (MP) z API ELI Sejmu: metadane roczne, PDF postaci O, tekst pdftotext -raw.

Kolejnosc: 2002-2026, potem lata wczesniejsze malejaco. Wznawialne: istniejace pliki pomijane,
zapis przez .part. Najwyzej 4 rownolegle zadania. Niczego istniejacego nie nadpisuje.
"""
import json, os, subprocess, sys, time
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
P = '/danaco/projekty/danaco-lex/'
PDF = P + 'zrodla/01-akty-prawne/eli-O/MP'
TXT = P + 'zrodla/01-akty-prawne/eli-O-tekst/MP'
META = P + 'zrodla/01-akty-prawne/eli-rejestr/MP'
LOG = P + 'katalogowanie/pobieranie-mp/'
BASES = ('https://api.sejm.gov.pl/eli', 'https://eli.gov.pl/api')

def curl(url, out, tmo=180):
    part = out + '.part'
    rc = subprocess.run(['curl', '-sS', '-L', '--fail', '--max-time', str(tmo), '-o', part, url], capture_output=True).returncode
    if rc == 0 and os.path.exists(part):
        return part
    if os.path.exists(part): os.remove(part)
    return None

def get_json(path):
    for i in range(8):
        for b in BASES:
            try:
                r = subprocess.run(['curl', '-sS', '-L', '--fail', '--max-time', '120', b + path], capture_output=True)
                if r.returncode == 0: return json.loads(r.stdout)
            except Exception: pass
        time.sleep(3 + 5 * i)
    return None

def tekst(pdf, rok):
    d = os.path.join(TXT, str(rok)); os.makedirs(d, exist_ok=True)
    cel = os.path.join(d, os.path.basename(pdf)[:-4] + '.txt')
    if os.path.exists(cel): return
    p = subprocess.run(['pdftotext', '-raw', '-enc', 'UTF-8', pdf, cel + '.part'], capture_output=True, timeout=600)
    if p.returncode == 0 and os.path.exists(cel + '.part'): os.replace(cel + '.part', cel)
    elif os.path.exists(cel + '.part'): os.remove(cel + '.part')

def pobierz(a):
    rok, pos = a['year'], a['pos']
    if not a.get('textPDF'): return a['ELI'], '-', 'brak_pdf'
    d = os.path.join(PDF, str(rok)); os.makedirs(d, exist_ok=True)
    names = [f'M{rok}{pos:04d}.pdf']
    for i in range(6):
        for name in names:
            out = os.path.join(d, name.replace(' ', ''))
            if os.path.exists(out):
                tekst(out, rok); return a['ELI'], name, 'jest'
            for b in BASES:
                part = curl(f'{b}/acts/MP/{rok}/{pos}/text/O/{quote(name)}', out)
                if part and os.path.getsize(part) > 1000 and open(part, 'rb').read(4) == b'%PDF':
                    os.replace(part, out); tekst(out, rok); return a['ELI'], name, 'ok'
                if part: os.remove(part)
        if i == 0:
            det = get_json(f'/acts/MP/{rok}/{pos}')
            if det:
                n2 = sorted({t['fileName'] for t in det.get('texts', []) if t.get('type') == 'O'})
                if not n2: return a['ELI'], '-', 'brak_O'
                names = n2
        time.sleep(2 + 3 * i)
    return a['ELI'], ','.join(names), 'blad'

def main():
    lata = get_json('/acts/MP')['years']
    kolej = sorted(lata, reverse=True)
    os.makedirs(META, exist_ok=True)
    for rok in kolej:
        mf = os.path.join(META, f'MP-{rok}.jsonl')
        if not os.path.exists(mf):
            j = get_json(f'/acts/MP/{rok}')
            if j is None:
                print('BLAD metadanych', rok, file=sys.stderr, flush=True); continue
            with open(mf + '.part', 'w') as f:
                for it in j['items']: f.write(json.dumps(it, ensure_ascii=False) + '\n')
            os.replace(mf + '.part', mf)
        akty = [json.loads(l) for l in open(mf)]
        akty.sort(key=lambda a: a.get('status') != 'obowiązujący')
        t0 = time.time()
        with ThreadPoolExecutor(int(os.environ.get('WATKI','12'))) as ex, open(LOG + 'pobieranie.tsv', 'a') as log:
            for r in ex.map(pobierz, akty):
                print(*r, sep='\t', file=log, flush=True)
        print(time.strftime('%F %T'), 'rok', rok, 'aktow', len(akty), f'{time.time()-t0:.0f}s', flush=True)
    print(time.strftime('%F %T'), 'KONIEC', flush=True)

main()

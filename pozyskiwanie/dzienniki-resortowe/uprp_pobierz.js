/* Dziennik Urzędowy Urzędu Patentowego RP — pobranie przez prawdziwą przeglądarkę.

   Wykaz stoi na Drupalu i powstaje dopiero po stronie klienta: surowy HTML nie
   niesie ani jednego wiersza, a filtr rocznika to dwa pola `select` bez nazwy,
   obsługiwane skryptem. Nie ma więc adresu, pod który dałoby się uderzyć
   zwykłym klientem HTTP — rocznik trzeba wybrać w przeglądarce i odczytać
   tabelę, która się po tym pojawi.

   Zapis jak w całym repozytorium: PDF jest plikiem roboczym w katalogu
   tymczasowym, w składzie zostaje wyłącznie tekst wyjęty przez `pdftotext`. */

const { chromium } = require('/danaco/programy/node/lib/node_modules/@playwright/test');
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');

const KORZEN = '/danaco/projekty/danaco-lex';
const SKLAD = path.join(KORZEN, 'zrodla/00-tekst-jednolity/DzUrzCentr/urzedu-patentowego-rp');
const WYKAZY = path.join(KORZEN, 'zrodla/01-akty-prawne/dzienniki-resortowe-wykazy/urzedu-patentowego-rp');
const CHROME = '/danaco/programy/przegladarka/linux-153.0.8010.36/chrome-linux64/chrome';
const WYKAZ = 'https://uprp.gov.pl/pl/publikacje/dziennik-urzedowy-uprp';
const PROG_ZNAKOW = 200;

const log = (...a) => console.log(new Date().toISOString().slice(0, 19), ...a);

function tekstZPdf(dane) {
  const katalog = fs.mkdtempSync(path.join(os.tmpdir(), 'uprp-'));
  const plik = path.join(katalog, 'akt.pdf');
  try {
    fs.writeFileSync(plik, dane);
    return execFileSync('pdftotext', ['-layout', plik, '-'], { maxBuffer: 1 << 28 }).toString().trim();
  } finally {
    fs.rmSync(katalog, { recursive: true, force: true });
  }
}

async function wierszeRocznika(p, rok) {
  await p.selectOption('#date', String(rok));
  await p.click('#search');
  await p.waitForTimeout(5000);
  return await p.evaluate(() => {
    const wiersze = [];
    for (const tr of document.querySelectorAll('table tbody tr')) {
      const kom = tr.querySelectorAll('td');
      const plik = tr.querySelector('a[href$=".pdf"]');
      const poz = parseInt((kom[0] || {}).textContent || '', 10);
      if (!plik || !Number.isInteger(poz)) continue;
      wiersze.push({ poz, tytul: (kom[1] || {}).textContent.trim().replace(/\s+/g, ' '), pdf: plik.href });
    }
    return wiersze;
  });
}

async function pobierzPdf(p, adres) {
  const b64 = await p.evaluate(async (u) => {
    const x = await fetch(u);
    if (!x.ok) return '';
    const buf = new Uint8Array(await x.arrayBuffer());
    let s = ''; const CH = 8192;
    for (let i = 0; i < buf.length; i += CH) s += String.fromCharCode.apply(null, buf.subarray(i, i + CH));
    return btoa(s);
  }, adres);
  return b64 ? Buffer.from(b64, 'base64') : null;
}

function zapiszWykaz(rok, wiersze) {
  fs.mkdirSync(WYKAZY, { recursive: true });
  const linie = ['eli\trok\tpoz\ttyp\tstatus\tadres_publikacyjny\togloszenie\ttytul'];
  for (const w of wiersze) {
    linie.push(`\t${rok}\t${w.poz}\t\t\tDz. Urz. UPRP z ${rok} r. poz. ${w.poz}\t\t${w.tytul.replace(/\t/g, ' ')}`);
  }
  fs.writeFileSync(path.join(WYKAZY, `${rok}.tsv`), linie.join('\n') + '\n');
}

(async () => {
  const b = await chromium.launch({ headless: true, executablePath: CHROME,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--disable-http2'] });
  const p = await (await b.newContext({ locale: 'pl-PL' })).newPage();
  await p.goto(WYKAZ, { waitUntil: 'networkidle', timeout: 90000 });

  const lata = (await p.evaluate(() => Array.from(document.querySelector('#date').options)
    .map(o => parseInt(o.value, 10)).filter(Number.isInteger))).sort((x, y) => x - y);
  log('roczniki', lata.join(','));

  let razem = 0;
  for (const rok of lata) {
    let wiersze = [];
    try { wiersze = await wierszeRocznika(p, rok); }
    catch (e) { log(rok, 'BLAD wykazu', e.message.slice(0, 90)); continue; }
    razem += wiersze.length;
    zapiszWykaz(rok, wiersze);
    const katalog = path.join(SKLAD, String(rok));
    fs.mkdirSync(katalog, { recursive: true });
    let nowe = 0, byly = 0, puste = 0, bledy = 0;
    for (const w of wiersze) {
      const cel = path.join(katalog, `DzUrzCentr-uprp_${rok}_${String(w.poz).padStart(5, '0')}.txt`);
      if (fs.existsSync(cel) && fs.statSync(cel).size > PROG_ZNAKOW) { byly++; continue; }
      try {
        const dane = await pobierzPdf(p, w.pdf);
        if (!dane) { bledy++; continue; }
        const tekst = tekstZPdf(dane);
        if (tekst.length < PROG_ZNAKOW) { puste++; continue; }
        fs.writeFileSync(cel, tekst + '\n');
        nowe++;
      } catch (e) { bledy++; }
    }
    log(`${rok} deklarowane=${wiersze.length} nowe=${nowe} byly=${byly} puste=${puste} bledy=${bledy}`);
  }
  log('RAZEM deklarowane=' + razem);
  await b.close();
})();

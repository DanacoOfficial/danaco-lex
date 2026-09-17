/* Dociag pozycji mazowieckiego z kwarantanny — poprawka wersji pierwszej.
   Serwis oddaje te PDF-y poprawnie (200, application/pdf, 1-24 MB); gubila je
   dopiero droga powrotna: caly plik szedl przez page.evaluate jako jeden ciag
   base64, co przy kilkunastu MB konczylo sie bledem liczonym jako "pusty".
   Tutaj bufor zostaje w karcie, a przez most ida kawalki po 4 MB. */
const { chromium } = require('/danaco/programy/node/lib/node_modules/@playwright/test');
const fs = require('fs'), path = require('path'), os = require('os'), { execFileSync } = require('child_process');
const CEL = '/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne-tekst/mazowieckie';
const WYKAZ = '/danaco/projekty/danaco-lex/zrodla/kwarantanna/maz-braki.txt';
const CHROME = '/danaco/programy/przegladarka/linux-153.0.8010.36/chrome-linux64/chrome';
const KART = parseInt(process.env.KART || '3', 10);
const KAWALEK = 4 * 1024 * 1024;
const log = (...a) => console.log(new Date().toISOString().replace('T', ' ').slice(0, 19), ...a);
const spij = ms => new Promise(r => setTimeout(r, ms));

const braki = fs.readFileSync(WYKAZ, 'utf8').trim().split('\n')
  .map(w => w.trim().split(/\s+/)).filter(x => x.length === 2);

/* Katalog lokalne-tekst jest kolejka przekazania — potok sprzatania wciaga z niej
   pliki do bazy i kasuje. Obecnosc pliku nie swiadczy wiec o braku roboty, a jego
   brak nie swiadczy o robocie do zrobienia. Rozstrzyga wykaz gotowych z bazy,
   odswiezany przez skrypt wznawiajacy przed kazdym uruchomieniem. */
const GOTOWE = '/danaco/projekty/danaco-lex/dzienniki/maz-kwarantanna-gotowe.txt';
const gotowe = new Set(fs.existsSync(GOTOWE)
  ? fs.readFileSync(GOTOWE, 'utf8').trim().split('\n').filter(Boolean) : []);
const maTekst = (rok, poz) => {
  if (gotowe.has(`${rok} ${poz}`)) return true;
  const kat = path.join(CEL, rok);
  return fs.existsSync(kat) && fs.readdirSync(kat).some(n => n.endsWith(`${poz}.txt`));
};

async function pobierzJeden(p, rok, poz) {
  const n = parseInt(poz, 10);
  const meta = await p.evaluate(async ({ rok, n }) => {
    const czytaj = async u => {
      const x = await fetch(u);
      if (!x.ok) return 0;
      const b = new Uint8Array(await x.arrayBuffer());
      if (b.length < 5 || String.fromCharCode(b[0], b[1], b[2], b[3]) !== '%PDF') return 0;
      window.__buf = b;
      return b.length;
    };
    return (await czytaj(`/api/eli/acts/POL_WOJ_MZ/${rok}/${n}/text.pdf`))
        || (await czytaj(`/GetActPdf.ashx?year=${rok}&book=0&position=${n}`));
  }, { rok, n });
  if (!meta) return null;
  const czesci = [];
  for (let off = 0; off < meta; off += KAWALEK) {
    czesci.push(await p.evaluate(({ off, len }) => {
      const b = window.__buf.subarray(off, off + len);
      let s = '';
      for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode.apply(null, b.subarray(i, i + 8192));
      return btoa(s);
    }, { off, len: KAWALEK }));
  }
  await p.evaluate(() => { window.__buf = null; });
  return Buffer.concat(czesci.map(c => Buffer.from(c, 'base64')));
}

(async () => {
  const br = await chromium.launch({ headless: true, executablePath: CHROME,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--disable-http2'] });
  const ctx = await br.newContext({ locale: 'pl-PL',
    userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36' });
  const robota = braki.filter(([r, p]) => !maTekst(r, p));
  log('do zrobienia', robota.length, 'z', braki.length);
  let ok = 0, puste = 0, zle = 0, i = 0;
  const karta = async () => {
    const p = await ctx.newPage();
    await p.goto('https://edziennik.mazowieckie.pl/', { waitUntil: 'domcontentloaded', timeout: 60000 });
    return p;
  };
  await Promise.all(Array.from({ length: KART }, async () => {
    let p = await karta();
    while (true) {
      const k = i++;
      if (k >= robota.length) break;
      const [rok, poz] = robota[k];
      if (maTekst(rok, poz)) { ok++; continue; }
      try {
        const buf = await pobierzJeden(p, rok, poz);
        if (!buf || !buf.length) { puste++; log('pusty', rok, poz); continue; }
        const kat = path.join(CEL, rok);
        fs.mkdirSync(kat, { recursive: true });
        const tmpPdf = path.join(os.tmpdir(), `maz-${rok}-${poz}-${process.pid}.pdf`);
        fs.writeFileSync(tmpPdf, buf);
        const tmpTxt = path.join(kat, `.${poz}.txt.tmp`);
        execFileSync('pdftotext', ['-layout', tmpPdf, tmpTxt], { timeout: 300000 });
        fs.renameSync(tmpTxt, path.join(kat, `${poz}.txt`));
        fs.unlinkSync(tmpPdf);
        ok++;
      } catch (e) {
        zle++; log('blad', rok, poz, String(e).slice(0, 120));
        try { await p.close(); } catch (_) {}
        await spij(5000);
        p = await karta();
      }
      if ((ok + puste + zle) % 20 === 0) log('ok', ok, 'puste', puste, 'blad', zle, 'z', robota.length);
      await spij(500);
    }
    try { await p.close(); } catch (_) {}
  }));
  log('KONIEC ok', ok, 'puste', puste, 'blad', zle);
  await br.close();
  process.exit(0);
})();

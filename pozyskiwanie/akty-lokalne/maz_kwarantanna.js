/* Dociag pozycji mazowieckiego, ktorych PDF przyszedl urwany i lezy w kwarantannie.
   Serwis odrzuca zwykle zadanie (403 takze spod VPS-a) i przepuszcza wylacznie
   prawdziwa przegladarke — stad Playwright z lokalnym Chrome. Dwie karty, bo
   obok pracuje glowny bieg mazowieckiego, a serwis odpowiada na przeciazenie
   blokada adresu. */
const { chromium } = require('/danaco/programy/node/lib/node_modules/@playwright/test');
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const CEL = '/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne-tekst/mazowieckie';
const WYKAZ = process.env.WYKAZ || '/danaco/projekty/danaco-lex/zrodla/kwarantanna/maz-braki.txt';
const CHROME = '/danaco/programy/przegladarka/linux-153.0.8010.36/chrome-linux64/chrome';
const KOD = 'POL_WOJ_MZ';
const log = (...a) => console.log(new Date().toISOString().replace('T', ' ').slice(0, 19), ...a);
const spij = ms => new Promise(r => setTimeout(r, ms));

const braki = fs.readFileSync(WYKAZ, 'utf8').trim().split('\n')
  .map(w => w.trim().split(/\s+/)).filter(x => x.length === 2);

(async () => {
  const br = await chromium.launch({ headless: true, executablePath: CHROME,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--disable-http2'] });
  const ctx = await br.newContext({ locale: 'pl-PL',
    userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36' });
  const p = await ctx.newPage();
  await p.goto('https://edziennik.mazowieckie.pl/', { waitUntil: 'domcontentloaded', timeout: 60000 });
  let ok = 0, puste = 0, zle = 0;
  for (const [rok, poz] of braki) {
    const numer = parseInt(poz, 10);
    const kat = path.join(CEL, rok);
    fs.mkdirSync(kat, { recursive: true });
    if (fs.readdirSync(kat).some(n => n.endsWith(`${poz}.txt`))) { ok++; continue; }
    try {
      const r = await p.evaluate(async ({ kod, rok, pos }) => {
        const czytaj = async u => {
          const x = await fetch(u); if (!x.ok) return '';
          const b = new Uint8Array(await x.arrayBuffer()); let s = '';
          for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode.apply(null, b.subarray(i, i + 8192));
          return btoa(s);
        };
        return (await czytaj(`/api/eli/acts/${kod}/${rok}/${pos}/text.pdf`))
            || (await czytaj(`/GetActPdf.ashx?year=${rok}&book=0&position=${pos}`));
      }, { kod: KOD, rok, pos: numer });
      const buf = Buffer.from(r || '', 'base64');
      if (!buf.length || buf.slice(0, 5).toString() !== '%PDF-') { puste++; continue; }
      const tmp = path.join(kat, `${poz}.pdf.tmp`);
      fs.writeFileSync(tmp, buf);
      execFileSync('pdftotext', ['-layout', tmp, path.join(kat, `${poz}.txt`)]);
      fs.unlinkSync(tmp);
      ok++;
    } catch (e) { zle++; }
    if ((ok + puste + zle) % 20 === 0) log('ok', ok, 'puste', puste, 'blad', zle, 'z', braki.length);
    await spij(700);
  }
  log('KONIEC ok', ok, 'puste', puste, 'blad', zle);
  await br.close();
})();

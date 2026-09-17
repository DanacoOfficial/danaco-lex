/* Proba dostepu do punktu API Eureki z wnetrza strony WWW (kontekst przegladarki).
   Wzorzec przeniesiony z pozyskiwanie/akty-lokalne/maz_kwarantanna.js. */
const { chromium } = require('/danaco/programy/node/lib/node_modules/@playwright/test');
const CHROME = '/danaco/programy/przegladarka/linux-153.0.8010.36/chrome-linux64/chrome';
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

(async () => {
  const br = await chromium.launch({ headless: true, executablePath: CHROME,
    args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const ctx = await br.newContext({ locale: 'pl-PL' });
  const p = await ctx.newPage();
  const zadania = [];
  p.on('request', r => { const u = r.url(); if (/api|json|search|graphql/i.test(u)) zadania.push(r.method() + ' ' + u); });
  p.on('response', async r => { const u = r.url(); if (/api|search|graphql/i.test(u)) log('ODP', r.status(), u.slice(0, 160)); });

  log('goto strony glownej');
  try {
    const g = await p.goto('https://eureka.mf.gov.pl/', { waitUntil: 'domcontentloaded', timeout: 60000 });
    log('strona glowna HTTP', g && g.status());
  } catch (e) { log('BLAD goto', e.message); }

  await p.waitForTimeout(6000);

  for (const sc of ['/api/public/v1/informacje/691620',
                    '/api/public/v1/slowniki/kategorie-informacji',
                    '/api/informacje/691620',
                    '/api/public/v1/informacje/691620/tresc']) {
    const r = await p.evaluate(async (s) => {
      const t0 = Date.now();
      try {
        const x = await fetch(s, { headers: { 'Accept': 'application/json' } });
        const txt = await x.text();
        return { ok: x.ok, status: x.status, ms: Date.now() - t0, len: txt.length,
                 ct: x.headers.get('content-type'), head: txt.slice(0, 200) };
      } catch (e) { return { blad: String(e), ms: Date.now() - t0 }; }
    }, sc);
    log('FETCH', sc, JSON.stringify(r).slice(0, 400));
  }

  log('--- zadania frontu ---');
  [...new Set(zadania)].slice(0, 60).forEach(z => log('  ', z.slice(0, 180)));
  await br.close();
})();

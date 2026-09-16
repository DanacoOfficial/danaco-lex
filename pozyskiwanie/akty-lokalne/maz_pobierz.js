/* Pobieranie mazowieckiego przez prawdziwa przegladarke - serwis odrzuca odciski TLS
   klientow spoza przegladarki (Akamai). Konwencja zapisu jak w pobierz.py. */
const { chromium } = require('/danaco/programy/node/lib/node_modules/@playwright/test');
const fs = require('fs'), path = require('path'), { execSync } = require('child_process');

const CEL = '/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne/mazowieckie';
const SKLAD = '/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity/DzUrzWoj/mazowieckie';
const KOD = 'POL_WOJ_MZ';
const CHROME = '/danaco/programy/przegladarka/linux-153.0.8010.36/chrome-linux64/chrome';
const KARTY = parseInt(process.env.KARTY || '3', 10);
const PORCJA = parseInt(process.env.PORCJA || '500', 10);
// Odstep miedzy zadaniami. Serwis dlawi po adresie, gdy tempo rosnie - lepiej
// jechac wolniej niz sciagnac na siebie ostrzejszy limit.
const ODSTEP = parseInt(process.env.ODSTEP || '0', 10);
const MIN_WOLNE_GIB = parseInt(process.env.DANACO_MIN_WOLNE_GIB || '30', 10);
const LATA = (process.argv.slice(2).length ? process.argv.slice(2) : ['2026','2025','2024','2023']).map(Number);

const log = (...a) => console.log(new Date().toISOString().replace('T',' ').slice(0,19), ...a);
const camel = o => Array.isArray(o) ? o.map(camel)
  : (o && typeof o === 'object') ? Object.fromEntries(Object.entries(o).map(([k,v]) => [k[0].toLowerCase()+k.slice(1), camel(v)]))
  : o;
const wolneGiB = () => {
  const out = execSync(`df -BG --output=avail ${CEL} | tail -1`).toString().trim();
  return parseInt(out, 10);
};

async function otworz(ctx) {
  const p = await ctx.newPage();
  for (let i = 0; i < 8; i++) {
    try { await p.goto('https://edziennik.mazowieckie.pl/', { waitUntil: 'domcontentloaded', timeout: 60000 }); return p; }
    catch (e) { log('ponowienie wejscia na serwis', i, e.message.slice(0, 60)); await p.waitForTimeout(4000); }
  }
  throw new Error('nie udalo sie wejsc na serwis');
}

async function pobierzPdf(p, rok, pos) {
  return await p.evaluate(async ({ kod, rok, pos }) => {
    const czytaj = async (u) => {
      const x = await fetch(u);
      if (!x.ok) return { s: x.status, b64: '' };
      const buf = new Uint8Array(await x.arrayBuffer());
      let s = ''; const CH = 8192;
      for (let i = 0; i < buf.length; i += CH) s += String.fromCharCode.apply(null, buf.subarray(i, i + CH));
      return { s: x.status, b64: btoa(s) };
    };
    let r = await czytaj(`/api/eli/acts/${kod}/${rok}/${pos}/text.pdf`);
    if (!r.b64) r = await czytaj(`/GetActPdf.ashx?year=${rok}&book=0&position=${pos}`);
    return r;
  }, { kod: KOD, rok, pos });
}

(async () => {
  log('START mazowieckie, karty:', KARTY, 'roczniki:', LATA.join(','), 'wolne:', wolneGiB(), 'GiB');
  let b = null, ctx = null, karty = [];
  const zamknij = async () => { if (b) { try { await b.close(); } catch (_) {} } b = null; ctx = null; karty = []; };
  const podnies = async () => {
    await zamknij();
    b = await chromium.launch({ headless: true, executablePath: CHROME,
      args: ['--no-sandbox', '--disable-dev-shm-usage', '--disable-http2'] });
    ctx = await b.newContext({ locale: 'pl-PL',
      userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36' });
    karty = [];
    for (let i = 0; i < KARTY; i++) karty.push(await otworz(ctx));
  };
  await podnies();
  fs.mkdirSync(CEL, { recursive: true });

  for (const rok of LATA) {
    const kat = path.join(CEL, String(rok));
    fs.mkdirSync(kat, { recursive: true });
    const plikWykaz = path.join(kat, '_wykaz.json');
    let d;
    if (fs.existsSync(plikWykaz)) d = JSON.parse(fs.readFileSync(plikWykaz, 'utf8'));
    else {
      let surowy = null;
      for (let i = 0; i < 5 && !surowy; i++) {
        try {
          const w = await karty[0].evaluate(async u => { const x = await fetch(u); return { s: x.status, t: await x.text() }; },
            `/api/eli/acts/${KOD}/${rok}`);
          if (w.s === 200) surowy = JSON.parse(w.t);
        } catch (e) { log(rok, 'ponowienie wykazu', i, e.message.slice(0, 60)); await karty[0].waitForTimeout(5000); }
      }
      if (!surowy) { log(rok, 'BLAD wykazu - pomijam rocznik'); continue; }
      d = camel(surowy);
      if (d.totalCount && d.totalCount > d.items.length) log(rok, 'UWAGA niepelny wykaz', d.items.length, '/', d.totalCount);
      fs.writeFileSync(plikWykaz, JSON.stringify(d));
    }
    const items = d.items;
    const nazwa = it => { const v = it.volume || 0; const n = String(it.pos).padStart(5, '0'); return v ? `${v}-${n}.pdf` : `${n}.pdf`; };
    // Akt jest zrobiony, gdy lezy PDF ALBO gdy jego tekst jest juz w skladzie.
    // Operator kasuje PDF-y po przeniesieniu tekstu, wiec sam brak PDF-u nie oznacza,
    // ze jest co pobierac - bez tego warunku bieg pobieralby wszystko od nowa.
    const katTekst = path.join(SKLAD, String(rok));
    const teksty = fs.existsSync(katTekst) ? new Set(fs.readdirSync(katTekst)) : new Set();
    const zrobiony = it => fs.existsSync(path.join(kat, nazwa(it)))
      || teksty.has(`DzUrzWoj-mazowieckie_${rok}_${nazwa(it).replace(/\.pdf$/, '')}.txt`);
    log(rok, 'tekstow juz w skladzie:', teksty.size);
    let stop = false;
    // Trzy przebiegi po roczniku. Pojedyncze bledy (ubity kartoteka renderer, zerwane
    // polaczenie) nie sa ponawiane w locie - kolejny przebieg po prostu przelicza,
    // czego brakuje, i dobiera wylacznie to.
    for (let przebieg = 1; przebieg <= 3 && !stop; przebieg++) {
    const doroboty = items.filter(it => !zrobiony(it));
    if (!doroboty.length) { log(rok, 'nic do pobrania - rocznik kompletny'); break; }
    log(rok, 'przebieg', przebieg, '- pozycji:', items.length, '- do pobrania:', doroboty.length);

    let idx = 0, ok = 0, bled = 0;
    const poczatek = Date.now();
    const robotnik = async (p, kres) => {
      while (!stop) {
        const i = idx++; if (i >= kres) return;
        if (i % 200 === 0 && wolneGiB() < MIN_WOLNE_GIB) { stop = true; log('STOP: wolne miejsce ponizej', MIN_WOLNE_GIB, 'GiB'); return; }
        const it = doroboty[i], sc = path.join(kat, nazwa(it));
        if (fs.existsSync(sc)) continue;
        try {
          const r = await pobierzPdf(p, rok, it.pos);
          const buf = Buffer.from(r.b64 || '', 'base64');
          if (buf.length && buf.slice(0, 5).toString() === '%PDF-') {
            fs.writeFileSync(sc + '.part', buf); fs.renameSync(sc + '.part', sc); ok++;
          } else { bled++; log(rok, it.pos, 'nie PDF, HTTP', r.s, 'bajtow', buf.length); }
        } catch (e) {
          bled++; log(rok, it.pos, 'BLAD', e.message.slice(0, 80));
          try { await p.goto('https://edziennik.mazowieckie.pl/', { waitUntil: 'domcontentloaded', timeout: 60000 }); } catch (_) {}
        }
        if (ODSTEP) await new Promise(r => setTimeout(r, ODSTEP));
        if ((ok + bled) % 250 === 0) log(rok, 'postep:', ok + bled, '/', doroboty.length, 'pobrano:', ok, 'bledow:', bled,
            'tempo:', Math.round((ok + bled) / ((Date.now() - poczatek) / 60000)), 'plikow/min',
            'wolne:', wolneGiB(), 'GiB');
      }
    };
    while (idx < doroboty.length && !stop) {
      const kres = Math.min(idx + PORCJA, doroboty.length);
      await Promise.all(karty.map(p => robotnik(p, kres)));
      if (idx < doroboty.length && !stop) {
        log(rok, 'odnowienie przegladarki po', idx, 'plikach');
        await podnies();
      }
    }
    log(rok, 'przebieg', przebieg, 'koniec - pobrano:', ok, 'bledow:', bled, 'wolne:', wolneGiB(), 'GiB');
    if (!bled) break;
    await podnies();
    }
    const brak = items.filter(it => !zrobiony(it)).length;
    log(rok, 'ROCZNIK-KONIEC brakuje:', brak, 'z', items.length, 'wolne:', wolneGiB(), 'GiB');
    if (stop) break;
  }
  await zamknij();
  log('BIEG-ZAKONCZONY');
})().catch(e => { log('BLAD KRYTYCZNY', e.message.slice(0, 300)); process.exit(1); });

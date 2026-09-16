/* Mazowieckie z VPS-a. Serwis przepuszcza prawdziwa przegladarke takze spod adresow
   VPS-ow, ale punkt text.pdf odpowiada stamtad 504 - dziala GetActPdf.ashx.
   Pliki ida partiami na serwer glowny i znikaja z VPS-a. */
// Playwright lezy na roznych maszynach pod inna nazwa pakietu - bierzemy pierwszy, ktory jest.
const chromium = (() => {
  const drogi = [process.env.PLAYWRIGHT, '/danaco-root/maz/node_modules/playwright',
                 '/danaco-root/maz/node_modules/@playwright/test',
                 '/danaco/programy/node/lib/node_modules/@playwright/test'].filter(Boolean);
  for (const d of drogi) { try { return require(d).chromium; } catch (_) {} }
  throw new Error('nie znaleziono playwrighta w: ' + drogi.join(', '));
})();
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');

const KOD = 'POL_WOJ_MZ', WOJ = 'mazowieckie';
const ETAP = process.env.ETAP || '/danaco-root/maz-etap';
const ZDALNY = '193.70.46.37';
const CEL_ZDALNY = `/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne/${WOJ}`;
const SKLAD_ZDALNY = `/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity/DzUrzWoj/${WOJ}`;
const CHROME = '/danaco-root/przegladarka/linux-153.0.8010.36/chrome-linux64/chrome';
const KARTY = parseInt(process.env.KARTY || '2', 10);
const ODSTEP = parseInt(process.env.ODSTEP || '500', 10);
const PARTIA = parseInt(process.env.PARTIA || '100', 10);
const MIN_WOLNE_MB = parseInt(process.env.MIN_WOLNE_MB || '1500', 10);
// Przerzut plikow jest tani, podniesienie przegladarki kosztuje ~30 s. Odnawiamy
// ja rzadziej niz przerzucamy - inaczej tempo spada kilkakrotnie.
const ODNOW = parseInt(process.env.ODNOW || '500', 10);
// Akamai odrzuca zakresy IPv6 OVH - spod tego samego VPS-a IPv4 przechodzi bez przeszkod.
// Bez wymuszenia adresu przegladarka woli IPv6 i dostaje 403.
const KRAWEDZ = process.env.KRAWEDZ || '23.1.228.169';
const LATA = process.argv.slice(2).map(Number);

const log = (...a) => console.log(new Date().toISOString().replace('T',' ').slice(0,19), ...a);
const spij = ms => new Promise(r => setTimeout(r, ms));
const camel = o => Array.isArray(o) ? o.map(camel) : (o && typeof o === 'object')
  ? Object.fromEntries(Object.entries(o).map(([k,v]) => [k[0].toLowerCase()+k.slice(1), camel(v)])) : o;
const wolneMB = () => parseInt(execFileSync('sh', ['-c', `df -BM --output=avail ${ETAP} | tail -1`]).toString().replace(/\D/g,''), 10);
const zdalnie = (c, proby = 1) => {
  for (let i = 0; i < proby; i++) {
    try { return execFileSync('ssh', ['-o','BatchMode=yes','-o','ConnectTimeout=20',
      // "; exit 0" jest konieczne: ls na nieistniejacym katalogu konczy sie kodem 2,
      // co bez tego wygladalo jak zerwane polaczenie i blokowalo caly rocznik.
      `danaco-root@${ZDALNY}`, `{ ${c} ; } 2>/dev/null; exit 0`], {maxBuffer: 1<<28}).toString(); }
    catch (e) { if (i === proby - 1) return null; execFileSync('sleep', [String(Math.min(5 * (i + 1), 30))]); }
  }
  return null;
};

let br = null, ctx = null;
async function podnies() {
  if (br) { try { await br.close(); } catch(_){} }
  br = await chromium.launch({ headless: true, executablePath: CHROME,
    args: ['--no-sandbox','--disable-dev-shm-usage','--disable-http2',
           `--host-resolver-rules=MAP edziennik.mazowieckie.pl ${KRAWEDZ}`, '--disable-ipv6'] });
  ctx = await br.newContext({ locale: 'pl-PL',
    userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36' });
  const ks = [];
  for (let i = 0; i < KARTY; i++) {
    const p = await ctx.newPage();
    for (let j = 0; j < 6; j++) {
      try { await p.goto('https://edziennik.mazowieckie.pl/', { waitUntil: 'domcontentloaded', timeout: 45000 }); break; }
      catch (e) { log('ponowienie wejscia', j, e.message.slice(0,50)); await spij(5000); }
    }
    ks.push(p);
  }
  return ks;
}

/* Nazwy uznane za zrobione: PDF na serwerze glownym albo tekst w skladzie. */
function zrobione(rok) {
  // Zerwane polaczenie nie moze udawac pustego rocznika - bez tego pobieracz
  // ruszylby caly rocznik od nowa. Przy trwalej awarii wolimy rocznik pominac.
  const s = zdalnie(`ls ${CEL_ZDALNY}/${rok}/ 2>/dev/null; ls ${SKLAD_ZDALNY}/${rok}/ 2>/dev/null`, 4);
  if (s === null) throw new Error('brak odpowiedzi serwera glownego przy sprawdzaniu, co juz zrobione');
  const przedrostek = `DzUrzWoj-${WOJ}_${rok}_`;
  const g = new Set();
  for (const n of s.split(/\s+/)) {
    if (n.endsWith('.pdf')) g.add(n);
    else if (n.startsWith(przedrostek) && n.endsWith('.txt')) g.add(n.slice(przedrostek.length, -4) + '.pdf');
  }
  return g;
}

function przerzut(rok) {
  const kat = path.join(ETAP, String(rok));
  const pliki = fs.existsSync(kat) ? fs.readdirSync(kat).filter(x => x.endsWith('.pdf')) : [];
  if (!pliki.length) return 0;
  if (zdalnie(`mkdir -p ${CEL_ZDALNY}/${rok}`, 4) === null) { log(rok, 'przerzut odlozony - serwer glowny nie odpowiada'); return 0; }
  execFileSync('rsync', ['-a','--remove-source-files','--exclude','*.part',
    `${kat}/`, `danaco-root@${ZDALNY}:${CEL_ZDALNY}/${rok}/`], { stdio: 'ignore' });
  return pliki.length;
}

(async () => {
  fs.mkdirSync(ETAP, { recursive: true });
  log('START mazowieckie z VPS, karty:', KARTY, 'odstep:', ODSTEP, 'roczniki:', LATA.join(','));
  let karty = await podnies();
  for (const rok of LATA) {
    const kat = path.join(ETAP, String(rok)); fs.mkdirSync(kat, { recursive: true });
    let d = null;
    for (let i = 0; i < 5 && !d; i++) {
      try {
        const w = await karty[0].evaluate(async u => { const x = await fetch(u); return { s: x.status, t: await x.text() }; },
          `/api/eli/acts/${KOD}/${rok}`);
        if (w.s === 200) d = camel(JSON.parse(w.t));
      } catch (e) { log(rok, 'ponowienie wykazu', e.message.slice(0,50)); await spij(5000); }
    }
    if (!d) { log(rok, 'BLAD wykazu - pomijam'); continue; }
    const nazwa = it => { const v = it.volume || 0; const n = String(it.pos).padStart(5,'0'); return v ? `${v}-${n}.pdf` : `${n}.pdf`; };
    // Serwer glowny bywa chwilowo nieosiagalny pod obciazeniem. Rocznika nie wolno
    // wtedy pominac ani pobrac od nowa - czekamy, az odpowie.
    let gotowe = null;
    for (let i = 0; i < 10 && gotowe === null; i++) {
      try { gotowe = zrobione(rok); }
      catch (e) {
        log(rok, 'serwer glowny nie odpowiada, czekam 60 s (proba', i + 1, 'z 10)');
        await spij(60000);
      }
    }
    if (gotowe === null) { log(rok, 'POMIJAM rocznik - serwer glowny niedostepny 10 minut'); continue; }
    const doroboty = d.items.filter(it => !gotowe.has(nazwa(it)));
    log(rok, 'pozycji:', d.items.length, '- zrobione:', gotowe.size, '- do pobrania:', doroboty.length);

    let idx = 0, ok = 0, bled = 0, poczatek = Date.now(), ostatnieOdnowienie = 0;
    const robotnik = async (p, kres) => {
      while (true) {
        const i = idx++; if (i >= kres) return;
        if (wolneMB() < MIN_WOLNE_MB) { log('STOP: wolne miejsce na VPS ponizej', MIN_WOLNE_MB, 'MB'); idx = 1e9; return; }
        const it = doroboty[i], n = nazwa(it), sc = path.join(kat, n);
        if (fs.existsSync(sc)) continue;
        const vol = it.volume || 0;
        try {
          const r = await p.evaluate(async ({rok, pos, vol}) => {
            const x = await fetch(`/GetActPdf.ashx?year=${rok}&book=${vol}&position=${pos}`);
            if (!x.ok) return { s: x.status, b64: '' };
            const b = new Uint8Array(await x.arrayBuffer());
            let s = ''; const CH = 8192;
            for (let k = 0; k < b.length; k += CH) s += String.fromCharCode.apply(null, b.subarray(k, k + CH));
            return { s: x.status, b64: btoa(s) };
          }, { rok, pos: it.pos, vol });
          const buf = Buffer.from(r.b64 || '', 'base64');
          if (buf.length && buf.slice(0,5).toString() === '%PDF-') {
            fs.writeFileSync(sc + '.part', buf); fs.renameSync(sc + '.part', sc); ok++;
          } else { bled++; }
        } catch (e) { bled++; log(rok, it.pos, 'BLAD', e.message.slice(0,60)); }
        if (ODSTEP) await spij(ODSTEP);
      }
    };
    while (idx < doroboty.length) {
      const kres = Math.min(idx + PARTIA, doroboty.length);
      await Promise.all(karty.map(p => robotnik(p, kres)));
      const n = przerzut(rok);
      log(rok, 'partia -> serwer glowny:', n, '| razem ok:', ok, 'bledow:', bled,
          '| tempo:', Math.round(ok / ((Date.now()-poczatek)/60000)), 'plikow/min',
          '| wolne VPS:', wolneMB(), 'MB');
      if (idx >= 1e9) break;
      if (ok + bled - ostatnieOdnowienie >= ODNOW) { ostatnieOdnowienie = ok + bled; karty = await podnies(); }
    }
    przerzut(rok);
    log(rok, 'ROCZNIK-KONIEC ok:', ok, 'bledow:', bled);
  }
  if (br) await br.close();
  log('BIEG-ZAKONCZONY');
})().catch(e => { log('BLAD KRYTYCZNY', e.message.slice(0,200)); process.exit(1); });

/* Mazowieckie: pobieranie przez przegladarke wprost do tekstu, z samoregulacja
   rownoleglosci. Rosnie o jedna karte po kazdej czystej partii, cofa sie i czeka
   po pierwszym bledzie - serwis odpowiada na przeciazenie blokada adresu IP. */
const { chromium } = require('/danaco/programy/node/lib/node_modules/@playwright/test');
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const CEL = process.env.CEL || '/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne-tekst/mazowieckie';
const ZRODLO = '/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/lokalne/mazowieckie';
const KOD = 'POL_WOJ_MZ';
const CHROME = process.env.CHROME || '/danaco/programy/przegladarka/linux-153.0.8010.36/chrome-linux64/chrome';
const START = parseInt(process.env.START || '4', 10);
const MAX = parseInt(process.env.MAX || '24', 10);
const PARTIA = parseInt(process.env.PARTIA || '120', 10);
const LATA = (process.argv.slice(2).length ? process.argv.slice(2) : ['2026']).map(Number);
const log = (...a) => console.log(new Date().toISOString().replace('T',' ').slice(0,19), ...a);
const camel = o => Array.isArray(o) ? o.map(camel) : (o && typeof o === 'object')
  ? Object.fromEntries(Object.entries(o).map(([k,v]) => [k[0].toLowerCase()+k.slice(1), camel(v)])) : o;
const spij = ms => new Promise(r => setTimeout(r, ms));

let br = null, ctx = null;
async function przegladarka() {
  if (br) { try { await br.close(); } catch(_) {} }
  br = await chromium.launch({ headless: true, executablePath: CHROME,
    args: ['--no-sandbox','--disable-dev-shm-usage','--disable-http2'] });
  ctx = await br.newContext({ locale: 'pl-PL',
    userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36' });
}
async function karta() {
  const p = await ctx.newPage();
  await p.goto('https://edziennik.mazowieckie.pl/', { waitUntil: 'domcontentloaded', timeout: 45000 });
  return p;
}
async function czekajNaSerwis() {
  for (let i = 0; i < 240; i++) {
    try { await przegladarka(); const p = await karta(); await p.close(); log('serwis odpowiada'); return true; }
    catch (e) { log('serwis milczy, czekam 5 min (proba', i+1, ')'); await spij(300000); }
  }
  return false;
}
async function pobierz(p, rok, pos, vol) {
  return await p.evaluate(async ({kod, rok, pos, vol}) => {
    const czytaj = async u => { const x = await fetch(u); if (!x.ok) return {s:x.status,b64:''};
      const b = new Uint8Array(await x.arrayBuffer()); let s=''; const CH=8192;
      for (let i=0;i<b.length;i+=CH) s += String.fromCharCode.apply(null, b.subarray(i,i+CH));
      return {s:x.status, b64: btoa(s)}; };
    let r = await czytaj(`/api/eli/acts/${kod}/${rok}/${pos}/text.pdf`);
    if (!r.b64) r = await czytaj(`/GetActPdf.ashx?year=${rok}&book=${vol}&position=${pos}`);
    return r;
  }, {kod: KOD, rok, pos, vol});
}
(async () => {
  if (!await czekajNaSerwis()) { log('BLAD: serwis niedostepny przez 20 godzin'); process.exit(1); }
  for (const rok of LATA) {
    const kat = path.join(CEL, String(rok)); fs.mkdirSync(kat, {recursive:true});
    const wyk = path.join(ZRODLO, String(rok), '_wykaz.json');
    let d;
    if (fs.existsSync(wyk)) d = JSON.parse(fs.readFileSync(wyk,'utf8'));
    else { const p = await karta();
      const w = await p.evaluate(async u => { const x = await fetch(u); return {s:x.status,t:await x.text()}; }, `/api/eli/acts/${KOD}/${rok}`);
      d = camel(JSON.parse(w.t)); fs.mkdirSync(path.dirname(wyk), {recursive:true}); fs.writeFileSync(wyk, JSON.stringify(d)); await p.close(); }
    const nazwa = it => { const v = it.volume||0, n = String(it.pos).padStart(5,'0'); return (v?`${v}-${n}`:n) + '.txt'; };
    const fp = path.join(kat, '_puste.txt');
    const puste = fs.existsSync(fp) ? new Set(fs.readFileSync(fp,'utf8').split('\n').filter(Boolean)) : new Set();
    // pozycje juz pobrane jako PDF tez przerabiamy, ale nie pobieramy ponownie
    // Pozycje juz przerobione lezace w skladzie docelowym tez pomijamy - inaczej
    // bieg pobieralby po raz drugi to, co w bazie juz jest.
    const SKLAD = path.join('/danaco/projekty/danaco-lex/zrodla/00-tekst-jednolity/DzUrzWoj/mazowieckie', String(rok));
    const wSkladzie = fs.existsSync(SKLAD) ? new Set(fs.readdirSync(SKLAD)) : new Set();
    const nazwaSkl = it => `DzUrzWoj-mazowieckie_${rok}_` + nazwa(it);
    const doroboty = d.items.filter(it => !fs.existsSync(path.join(kat, nazwa(it)))
      && !puste.has(nazwa(it)) && !wSkladzie.has(nazwaSkl(it)));
    log(rok, 'pozycji:', d.items.length, 'do pobrania:', doroboty.length);
    let i = 0, rownolegle = START, okRazem = 0, pustych = 0;
    while (i < doroboty.length) {
      const paczka = doroboty.slice(i, i + PARTIA);
      const karty = [];
      try { await przegladarka(); for (let k=0;k<rownolegle;k++) karty.push(await karta()); }
      catch (e) { log('brak wejscia na serwis - czekam'); if (!await czekajNaSerwis()) process.exit(1); rownolegle = Math.max(2, rownolegle>>1); continue; }
      let idx = 0, ok = 0, bled = 0; const t0 = Date.now();
      await Promise.all(karty.map(async p => { while (true) {
        const j = idx++; if (j >= paczka.length) return;
        const it = paczka[j];
        try {
          const r = await pobierz(p, rok, it.pos, it.volume||0);
          const buf = Buffer.from(r.b64||'', 'base64');
          if (buf.length && buf.slice(0,5).toString()==='%PDF-') {
            let txt = '';
            try { txt = execFileSync('pdftotext', ['-layout','-q','-','-'], {input: buf, maxBuffer: 1<<28}).toString().trim(); } catch(_) {}
            if (txt.length > 40) { const sc = path.join(kat, nazwa(it)); fs.writeFileSync(sc+'.part', txt); fs.renameSync(sc+'.part', sc); ok++; }
            else { fs.appendFileSync(fp, nazwa(it)+'\n'); pustych++; }
          } else bled++;
        } catch (e) { bled++; }
      }}));
      const sek = (Date.now()-t0)/1000; okRazem += ok; i += paczka.length;
      log(`partia rownoleglosc=${rownolegle} ok=${ok} bledy=${bled} tempo=${(ok/sek*60).toFixed(0)}/min postep=${i}/${doroboty.length} razem=${okRazem} puste=${pustych}`);
      if (bled === 0 && rownolegle < MAX) rownolegle++;
      else if (bled > paczka.length * 0.02) { rownolegle = Math.max(2, rownolegle - 2); log('cofam sie do', rownolegle, '- przerwa 60 s'); await spij(60000); }
    }
    log(rok, 'ROCZNIK-KONIEC pobrano:', okRazem, 'pustych:', pustych);
  }
  if (br) await br.close();
  log('BIEG-ZAKONCZONY');
})().catch(e => { log('BLAD KRYTYCZNY', e.message.slice(0,300)); process.exit(1); });

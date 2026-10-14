// Kontrola miary wiersza wobec przelomow ukladu.
//
// DESIGN-SYSTEM.md rozdz. 11 opiera przelomy na arytmetyce: szerokosc tresci to
// szerokosc okna minus kolumny boczne i wciecia, a przelom ma wypasc powyzej
// granicy, przy ktorej miara wiersza (68 znakow tekstu aktu) przestaje sie miescic.
// Ta tabela unieważnia sie po kazdej zmianie szerokosci kolumny bocznej albo
// stopnia pisma — a nic w kodzie o tym nie przypomina. Dlatego mierzymy:
// renderujemy sama warstwe komponentow, mierzymy 68 znakow w kolumnie srodkowej
// i sprawdzamy, ze przy kazdym przelomie tresc jest szersza niz miara.
//
// Uruchomienie z katalogu pakietu:
//   node narzedzia/kontrola-miary.js
const {chromium} = (() => {
  for (const p of ['playwright', 'playwright-core']) { try { return require(p); } catch (e) {} }
  return {chromium: null};
})();
const fs = require('fs');
const path = require('path');
const os = require('os');

const PAKIET = path.dirname(__dirname);
const ZAPAS_MIN = 40;      // px — minimalny odstep przelomu od granicy miary

(async () => {
  if (!chromium) { console.log('brak playwright — pomijam'); process.exit(0); }
  const zrodlo = path.join(PAKIET, 'design/system/zrodlo/tokeny.json');
  if (!fs.existsSync(zrodlo)) { console.log('brak zrodla tokenow — pomijam'); process.exit(0); }
  const dane = JSON.parse(fs.readFileSync(zrodlo, 'utf8'));
  const przelomy = Object.entries(dane.uklad || {})
    .filter(([k]) => k.startsWith('przelom-'))
    .map(([k, v]) => [k.replace('przelom-', ''), parseInt(v.$value, 10)]);

  const strona = path.join(os.tmpdir(), 'lx-miara.html');
  fs.writeFileSync(strona, `<!doctype html><html lang="pl"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600&family=Cormorant+Garamond:wght@600&family=IBM+Plex+Mono&display=swap">
<link rel="stylesheet" href="file://${path.join(PAKIET, 'design/system/wyjscie/tokeny.css')}">
<link rel="stylesheet" href="file://${path.join(PAKIET, 'design/system/komponenty/komponenty.css')}">
<style>body{margin:0}</style></head><body>
<div class="lx-trzy"><nav class="lx-naw">n</nav><main class="lx-glowna">t</main><aside class="lx-kontekst">k</aside></div>
</body></html>`);

  const b = await chromium.launch({executablePath: '/opt/pw-browsers/chromium'});
  const p = await b.newPage({viewport: {width: 1600, height: 800}});
  await p.goto('file://' + strona, {waitUntil: 'networkidle'});
  await p.waitForTimeout(900);

  const miara = await p.evaluate(() => {
    const g = document.querySelector('.lx-glowna');
    const s = document.createElement('span');
    s.style.cssText = 'position:absolute;visibility:hidden;white-space:pre';
    g.appendChild(s);
    s.textContent = '0'.repeat(62); const a = s.getBoundingClientRect().width;
    s.textContent = '0'.repeat(68); const c = s.getBoundingClientRect().width;
    s.remove();
    return {ch62: Math.round(a), ch68: Math.round(c)};
  });
  console.log(`miara wiersza: 62 znaki = ${miara.ch62} px · 68 znakow = ${miara.ch68} px`);

  let bledy = 0;
  for (const [nazwa, szer] of przelomy) {
    if (nazwa === 'telefon') continue;          // jedna kolumna, miara nie jest kryterium
    await p.setViewportSize({width: szer + 1, height: 800});
    await p.waitForTimeout(120);
    const tresc = await p.evaluate(() => {
      const g = document.querySelector('.lx-glowna'); const cs = getComputedStyle(g);
      return Math.round(g.getBoundingClientRect().width
        - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight));
    });
    const zapas = tresc - miara.ch68;
    const stan = zapas < 0 ? 'MIARA ZLAMANA' : (zapas < ZAPAS_MIN ? 'ZAPAS PONIZEJ PROGU' : 'ok');
    console.log(`  przelom ${nazwa} (${szer} px): tresc ${tresc} px · zapas ${zapas} px — ${stan}`);
    if (zapas < ZAPAS_MIN) bledy++;
  }
  if (bledy) {
    console.log(`\n  Tabela w DESIGN-SYSTEM.md rozdz. 11 przestala sie zgadzac.`);
    console.log(`  Przelicz przelomy od nowa po zmianie kolumn bocznych albo stopnia pisma.`);
  }
  await b.close();
  process.exit(bledy ? 1 : 0);
})();

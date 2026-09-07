// Audyt dostepnosci dokumentow pakietu Danaco LEX (axe-core, WCAG 2.1 AA).
// Uruchomienie: npm install axe-core --no-save && node narzedzia/audyt-dostepnosci.js
// Trzy wezly zgloszone w ksiedze marki i w tablicy tokenow to okazy barwy — patrz
// dokumentacja/AUDYT-DOSTEPNOSCI.md, punkt 3.
// playwright albo playwright-core — obojetne, ktory pakiet jest zainstalowany
const {chromium}=(()=>{for(const p of ['playwright','playwright-core']){try{return require(p);}catch(e){}}
  throw new Error('brak playwright — uruchom: npm install playwright-core --no-save');})();
const fs=require('fs');
const path=require('path');
const axe=fs.readFileSync(require.resolve('axe-core/axe.min.js'),'utf8');
// Lista stron nie jest wpisana recznie: taka lista starzeje sie po cichu i nowy
// dokument nigdy nie trafia do audytu. Bierzemy kazdy kompletny dokument HTML
// pakietu. "Kompletny" znaczy: zaczyna sie od <!doctype>. Pliki bez doctype to
// fragmenty, z ktorych sklada sie dokumenty do druku — audytuje sie wersje zlozona.
// Warianty zrodlowy i opakowany audytuje sie oba: gdyby opakowanie bylo nieaktualne,
// audyt to pokaze.
const pliki = (function zbierz(kat, wynik) {
  wynik = wynik || [];
  for (const n of fs.readdirSync(kat)) {
    if (n === 'node_modules' || n === '__pycache__') continue;
    const p = path.join(kat, n);
    if (fs.statSync(p).isDirectory()) { zbierz(p, wynik); continue; }
    if (!n.endsWith('.html')) continue;
    const glowa = fs.readFileSync(p, 'utf8').slice(0, 40).toLowerCase();
    if (!glowa.startsWith('<!doctype')) continue;
    wynik.push([path.relative(process.cwd(), p).replace(/\\/g, '/'), 'file://' + p]);
  }
  return wynik;
})(process.cwd()).sort((a, b) => a[0].localeCompare(b[0]));
// Baseline: okazy barwy w tablicy kontrastu i w tablicy tokenow POKAZUJA para
// niezgodna z AA — to jest ich tresc. Sa oznaczone aria-hidden albo klasa
// .probka i opisane w dokumentacja/AUDYT-DOSTEPNOSCI.md, punkt 3.
// Kazdy inny wezel konczy audyt kodem 1.
const OKAZ=/aria-hidden="true"|class="probka"/;
(async()=>{const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium'});
let poza=0, okazow=0;
for(const [nazwa,url] of pliki){
  const p=await b.newPage({viewport:{width:1360,height:1000}});
  // 'networkidle' bylo za krucha przeslanka: strona z osadzonymi ramkami (D-12)
  // nigdy nie wycisza sieci w zadanym czasie i audyt konczyl sie wyjatkiem zamiast
  // wynikiem. Czekamy na zbudowanie drzewa i dajemy czas na kroje.
  await p.goto(url,{waitUntil:'domcontentloaded', timeout:60000});
  await p.waitForTimeout(2500);
  try { await p.waitForLoadState('load', {timeout:15000}); } catch (e) {}
  await p.addScriptTag({content:axe});
  const w=await p.evaluate(async()=>{
    const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});
    return r.violations.map(v=>({id:v.id,impact:v.impact,
      wezly:v.nodes.map(n=>n.html)}));
  });
  let mojePoza=0, mojeOkazy=0;
  console.log('\n=== '+nazwa+' ===');
  for(const v of w){
    const okazy=v.wezly.filter(h=>OKAZ.test(h));
    const reszta=v.wezly.filter(h=>!OKAZ.test(h));
    mojeOkazy+=okazy.length; mojePoza+=reszta.length;
    if(reszta.length) reszta.forEach(h=>console.log('  NARUSZENIE ['+v.impact+'] '+v.id+'  '+h.slice(0,100)));
  }
  console.log('  poza baseline: '+mojePoza+' · okazow barwy (dopuszczone): '+mojeOkazy);
  poza+=mojePoza; okazow+=mojeOkazy;
  await p.close();
}
await b.close();
console.log('\nrazem — poza baseline: '+poza+' · okazow barwy: '+okazow);
process.exit(poza?1:0);})();

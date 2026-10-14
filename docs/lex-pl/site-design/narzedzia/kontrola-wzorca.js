// Kontrola zgodnosci z makieta odniesienia.
//
// Wzorzec (danaco-lex/design/makieta-odniesienia.html) jest wzorcem odbioru:
// „jezeli wdrozony ekran wyglada inaczej niz tutaj, to ekran jest do poprawy".
// Skrypt otwiera wzorzec i makiety wdrozeniowe, odczytuje wyliczone wlasciwosci
// odpowiadajacych sobie komponentow i zglasza roznice.
//
// Uruchomienie z katalogu pakietu:
//   node narzedzia/kontrola-wzorca.js [sciezka-do-makiety-odniesienia]
//
// Kod 1 = roznica poza dopuszczonym odstepstwem (patrz ODSTEPSTWA).

const { chromium } = require('playwright');
const path = require('path');

const WZORZEC_DOMYSLNY = path.resolve('design/makieta-odniesienia.html');
const MAKIETY = path.resolve('design/makiety/makiety-wdrozeniowe.html');

// selektor we wzorcu  ->  selektor w warstwie komponentow
const PARY = [
  ['.btn.btn-primary',      '.lx-btn.lx-btn--glowny'],
  ['.btn.btn-secondary',    '.lx-btn.lx-btn--obrys'],
  ['.btn.btn-neutral',      '.lx-btn.lx-btn--zielony'],
  ['.btn.btn-ghost',        '.lx-btn.lx-btn--cichy'],
  ['.stan',                 '.lx-stan'],
  ['.stan.uchylony',        '.lx-stan.lx-stan--uchylony'],
  ['.stan.przyszly',        '.lx-stan.lx-stan--przyszly'],
  ['.stan.archiwalny',      '.lx-stan.lx-stan--archiwalny'],
  ['a.kotwica',             '.lx-kotwica'],
  ['.jedn',                 '#ekran-d-04 .lx-jednostka'],
  ['.jedn.wskazana',        '#ekran-d-04 .lx-jednostka--wskazana'],
  ['.jedn .ozn',            '#ekran-d-04 .lx-jednostka:not(.lx-jednostka--wskazana) .lx-jednostka__oznaczenie'],
  ['.jedn .tresc',          '#ekran-d-04 .lx-jednostka:not(.lx-jednostka--wskazana) .lx-jednostka__tresc'],
  ['.zrodla li',            '#ekran-d-03 .lx-zrodla__pozycja'],
  ['.lista',                '#ekran-d-06 .lx-lista'],
  ['.przelacznik',          '#ekran-d-06 .lx-przelacznik'],
  ['.akt-naglowek',         '#ekran-d-04 .lx-akt-naglowek'],
  ['.pasek',                '#ekran-d-03 .lx-pasek'],
  ['.naw',                  '#ekran-d-03 .lx-naw'],
  ['.kontekst',             '#ekran-d-03 .lx-kontekst'],
  ['mark.traf',             '#ekran-d-04 .lx-trafienie'],
];

const WLASCIWOSCI = ['color', 'backgroundColor', 'fontFamily', 'fontSize', 'fontWeight',
                     'borderRadius', 'borderTopWidth', 'paddingTop', 'paddingLeft',
                     'lineHeight', 'textTransform', 'letterSpacing'];

// Odstepstwa swiadome, opisane w POKRYCIE-MAKIETY.md i DZIENNIK-DECYZJI.md.
const ODSTEPSTWA = {
  // Wzorzec nie ustawia kroju na przycisku, wiec element <button> dziedziczy
  // domyslny krój przegladarki (Arial) — to usterka wzorca, nie wzorzec do nasladowania.
  // Komponent ustawia krój interfejsu wprost i normalizuje interlinie.
  '.btn.btn-primary': ['fontFamily', 'lineHeight'],
  '.btn.btn-secondary': ['fontFamily', 'lineHeight'],
  '.btn.btn-neutral': ['fontFamily', 'lineHeight'],
  '.btn.btn-ghost': ['fontFamily', 'lineHeight'],
  '.stan.uchylony': ['color'],        // poglebiona barwa: 4,08 : 1 na kremie (DL-AD-01)
  '.stan.archiwalny': ['color'],      // jw.
  // Wzorzec ma w arkuszu skrocony stos krojow danych; wartosc wiazaca jest
  // w zrodle tokenow (design/tokeny.json), gdzie stos zawiera JetBrains Mono.
  '.jedn .ozn': ['fontFamily'],
  '.zrodla li': ['fontFamily'],
  'a.kotwica': ['fontFamily'],
  'mark.traf': ['color', 'fontSize', 'lineHeight'],
  // Tresc jednostki: wzorzec dziedziczy barwe i stopien z arkusza wystawowego
  // (p{color:secondary}); komponent ustawia je wprost wg DESIGN-VIEW rozdz. 9.
  '.jedn .tresc': ['color', 'fontSize', 'lineHeight'],
};

async function zbierz(strona, selektory) {
  return strona.evaluate(({ sel, wlasciwosci }) => {
    const wynik = {};
    for (const s of sel) {
      const el = document.querySelector(s);
      if (!el) { wynik[s] = null; continue; }
      const st = getComputedStyle(el);
      const o = {};
      for (const w of wlasciwosci) o[w] = st[w];
      wynik[s] = o;
    }
    return wynik;
  }, { sel: selektory, wlasciwosci: WLASCIWOSCI });
}

(async () => {
  // sciezka wzgledna podana w wierszu polecen dawala file://design/... —
  // adres bez hosta, ktory przegladarka odrzuca. Rozwijamy do bezwzglednej.
  const wzorzec = path.resolve(process.argv[2] || WZORZEC_DOMYSLNY);
  const b = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium' });

  const p1 = await b.newPage({ viewport: { width: 1280, height: 1000 } });
  // 'networkidle' zawodzi na stronie z osadzonymi ramkami (D-12) — zamiast wyniku
  // dawalo wyjatek. Czekamy na drzewo i dajemy czas na kroje.
  await p1.goto('file://' + wzorzec, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await p1.waitForTimeout(2000);
  await p1.waitForTimeout(800);
  const a = await zbierz(p1, PARY.map(x => x[0]));

  const p2 = await b.newPage({ viewport: { width: 1280, height: 1000 } });
  await p2.goto('file://' + MAKIETY, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await p2.waitForTimeout(2500);
  await p2.waitForTimeout(800);
  const c = await zbierz(p2, PARY.map(x => x[1]));

  let roznice = 0, brakujace = 0, zgodne = 0;
  for (const [selA, selB] of PARY) {
    const x = a[selA], y = c[selB];
    if (!x) { console.log(`  ? ${selA} — brak we wzorcu, pomijam`); continue; }
    if (!y) { brakujace++; console.log(`  BRAK  ${selB} (odpowiednik ${selA})`); continue; }
    const dopuszczone = ODSTEPSTWA[selA] || [];
    const zle = WLASCIWOSCI.filter(w => x[w] !== y[w] && !dopuszczone.includes(w));
    if (zle.length === 0) { zgodne++; continue; }
    roznice++;
    console.log(`  ROZNICA ${selA} -> ${selB}`);
    for (const w of zle) console.log(`      ${w}: wzorzec "${x[w]}" | pakiet "${y[w]}"`);
  }

  console.log(`\nzgodnych: ${zgodne} · z roznicami: ${roznice} · brakujacych: ${brakujace}`);
  await b.close();
  process.exit(roznice + brakujace ? 1 : 0);
})();

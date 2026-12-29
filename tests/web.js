// Draws the real web build without a browser: every screen, both languages, whole rounds with the king in view.
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, '../dist/ilmek.html'), 'utf8'), code = html.slice(html.indexOf('<script>') + 8, html.indexOf('</script>'));
async function run(lang, bad) {
  const said = new Set, any = () => new Proxy(function () {}, { get: (t, k) => k in t ? t[k] : k === Symbol.toPrimitive ? () => 0 : any(), set: (t, k, v) => (t[k] = v, true), apply: () => any() });
  const el = () => ({ style: {}, dataset: {}, firstElementChild: { style: {} }, addEventListener() {}, focus() {}, getContext: () => any(), getBoundingClientRect: () => ({ left: 0, top: 0, width: 640, height: 480 }) });
  const ids = {}, win = {}, store = JSON.stringify({ lang, muted: true }), seen = { king: 0, over: 0 }; let kept = '{}', clock = 1000;
  const document = { getElementById: k => ids[k] ||= el(), createElement: el, querySelectorAll: () => [], documentElement: {} };
  class Image { set src(u) { setImmediate(() => this.onload()) } }
  const probe = code.replace("s=s.toLocaleUpperCase(lang)", "said.add(s);s=s.toLocaleUpperCase(lang)");
  if (probe === code) throw Error('text() changed, update this test');
  new Function('document', 'window', 'localStorage', 'Image', 'navigator', 'matchMedia', 'addEventListener', 'requestAnimationFrame', 'said', 'Date', probe)(
    document, win, { getItem: () => bad ?? store, setItem(k, v) { kept = v } }, Image, { language: lang }, () => ({ matches: false }), () => {}, () => {}, said, { now: () => clock += 7919 });      // the same rounds every time
  await new Promise(r => setTimeout(r, 50));
  const G = win.__ilmek, step = n => { for (let i = 0; i < n; i++) { G.tick(); G.draw(1); G.draw(.5) } };
  step(20); if (G.mode !== 'lang') throw Error('the language menu must come first');
  if (bad === undefined) {
    const other = lang === 'tr' ? 'en' : 'tr', to = v => G.press(v === 'en' ? 'r' : 'l');
    if (G.lang !== lang) throw Error('saved language not picked: ' + G.lang);
    to(other); step(2); if (G.lang !== other) throw Error('the menu does not switch'); to(lang); said.clear(); step(2);
    G.press('a'); if (G.mode !== 'title' || JSON.parse(kept).lang !== lang) throw Error('choice not kept');
    step(2); G.press('b'); if (G.mode !== 'lang') throw Error('Esc must lead back to the menu'); step(2); G.press('a');
  }
  step(200); if (bad !== undefined) { G.start(); step(60); return }
  for (let round = 0; round < 4; round++) {
    G.start(); step(20); G.press('p'); step(2); G.press('p');
    for (let i = 0; i < 1500 && G.mode === 'play'; i++) {
      const p = G.sim.snakes[0], k = G.sim.ranking()[0];          // follow the king so it is on screen
      if (k !== p) { p.tx = k.x; p.ty = k.y; G.key.r = k.x > p.x; G.key.l = k.x < p.x; G.key.d = k.y > p.y; G.key.u = k.y < p.y; if (Math.abs(k.x - p.x) < 250 * 256 && Math.abs(k.y - p.y) < 180 * 256) seen.king++ }
      step(1);
    }
    if (G.mode === 'over') { seen.over++; step(40); G.press('b') }
  }
  const text = [...said].join('|'), want = lang === 'tr' ? ['Başla', 'Kral ', 'Mola', 'Söküldün', 'Sen'] : ['Start', 'King ', 'Paused', 'Unraveled', 'You'];
  want.push('v' + JSON.parse(fs.readFileSync(path.join(__dirname, '../shared/rules.json'), 'utf8')).version);
  for (const w of want) if (!text.includes(w)) throw Error(lang + ': never drawn: ' + w);
  if (!seen.king || !seen.over) throw Error('scenes not reached ' + JSON.stringify(seen));
  const EN = JSON.parse(fs.readFileSync(path.join(__dirname, '../shared/en.json'), 'utf8')), left = lang === 'en' ? [...said].filter(s => EN[s] && EN[s] !== s) : [];
  if (left.length) throw Error('Turkish left in English: ' + left);
  if (lang === 'en' && /Kral|Başla|Mola|Söküldü|Halka|İlmek |Boşluk|Tıkla/.test(text)) throw Error('Turkish left in English: ' + text.match(/[^|]*(Kral|Başla|Mola|Söküldü|Halka|İlmek |Boşluk|Tıkla)[^|]*/)[0]);
  console.log(`  ok   web cizimi (${lang}): kral ${seen.king} karede ekranda, ${seen.over} tur bitti`);
}
(async () => { await run('tr'); await run('en');
  const junk = ['null', '[]', '7', '{', '{"lang":"<b>","skin":-3,"best":"x"}', '{"skin":1e99,"lang":7,"best":{}}'];
  for (const b of junk) await run('en', b);
  console.log('  ok   bozuk kayit web oyununu durdurmaz (' + junk.length + ' ornek)') })().catch(e => { console.error(e); process.exit(1) });

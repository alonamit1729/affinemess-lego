// Shoot steps.html in headless Chromium (Playwright): node shoot.js <out-dir> <query> [<query> ...]
// Each query is steps.html's query string, e.g. "step=3" or "step=all&w=2400&h=1800&az=25&el=30"; the PNG is named
// after it. Serve the repo root first (python3 -m http.server 8765). If the CDN is out of reach, set THREE_DIR to a
// local copy of the three package (0.187.0) and it is served from there.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [out, ...queries] = process.argv.slice(2);
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  for (const q of queries) {
    const w = +(new URLSearchParams(q).get('w') || 1400), h = +(new URLSearchParams(q).get('h') || 1120);
    const p = await b.newPage({ viewport: { width: w, height: h } });
    if (process.env.THREE_DIR) await p.route('https://cdn.jsdelivr.net/npm/three@0.187.0/**', r => {
      const f = path.join(process.env.THREE_DIR, r.request().url().split('three@0.187.0/')[1]);
      r.fulfill({ path: f, contentType: 'text/javascript' });
    });
    p.on('pageerror', e => console.log('PAGEERR', q, e.message));
    await p.goto(`http://localhost:8765/tools/drawing-hands/steps.html?${q}`);
    await p.waitForFunction('window.DONE === true', null, { timeout: 90000 });
    const name = q.replace(/[&=]/g, '_') + '.png';
    await p.screenshot({ path: path.join(out, name) });
    await p.close();
    console.log('ok', name);
  }
  await b.close();
})();

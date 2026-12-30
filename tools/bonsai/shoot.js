// node shoot.js <out-dir> <jobs.json> : jobs = [{n, kind, o, w, h, file}], shot from steps.html in headless Chromium.
// Serve the repo root first (python3 -m http.server 8765). If the CDN is out of reach, set THREE_DIR to a local
// three@0.187.0 package.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const [out, jf] = process.argv.slice(2), jobs = JSON.parse(fs.readFileSync(jf)); fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  let p, size = '';
  for (const j of jobs) {
    const w = j.w || 1100, h = j.h || 880;
    if (size !== `${w}x${h}`) {
      if (p) await p.close(); size = `${w}x${h}`; p = await b.newPage({ viewport: { width: w, height: h } });
      if (process.env.THREE_DIR) await p.route('https://cdn.jsdelivr.net/npm/three@0.187.0/**', r => r.fulfill({ path: path.join(process.env.THREE_DIR, r.request().url().split('three@0.187.0/')[1]), contentType: 'text/javascript' }));
      p.on('pageerror', e => console.log('PAGEERR', e.message));
      await p.goto(`http://localhost:8765/tools/bonsai/steps.html?w=${w}&h=${h}`); await p.waitForFunction('window.DONE === true', null, { timeout: 60000 });
    }
    await p.evaluate(a => window.draw(a.n, a.kind, a.o), j);
    await p.screenshot({ path: path.join(out, j.file + '.png'), timeout: 120000 }); console.log(j.file);
  }
  await b.close();
})();

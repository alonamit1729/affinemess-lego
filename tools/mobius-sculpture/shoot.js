// node shoot.js <jobs.json>: jobs = [{ out: "file.png", ...options of window.shot in steps.html }, ...], drawn in headless Chromium.
// Serve the repo root first (python3 -m http.server 8765). If the CDN is out of reach, set THREE_DIR to a local three@0.187.0.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2]));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage();
  if (process.env.THREE_DIR) await p.route('https://cdn.jsdelivr.net/npm/three@0.187.0/**', r =>
    r.fulfill({ path: path.join(process.env.THREE_DIR, r.request().url().split('three@0.187.0/')[1]), contentType: 'text/javascript' }));
  p.on('pageerror', e => { console.error('PAGEERR', e.message); process.exitCode = 1; });
  await p.goto('http://localhost:8765/tools/mobius-sculpture/steps.html');
  await p.waitForFunction('window.READY === true', null, { timeout: 60000 });
  for (const j of jobs) {
    const url = await p.evaluate(o => window.shot(o), j);
    fs.mkdirSync(path.dirname(j.out), { recursive: true }); fs.writeFileSync(j.out, Buffer.from(url.split(',')[1], 'base64'));
  }
  await b.close();
})();

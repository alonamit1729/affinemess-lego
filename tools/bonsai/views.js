// node views.js : for each leaf cluster, the side from which it shows best on the tree (the front, if nearly as good) -> views.json
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage();
  if (process.env.THREE_DIR) await p.route('https://cdn.jsdelivr.net/npm/three@0.187.0/**', r => r.fulfill({ path: path.join(process.env.THREE_DIR, r.request().url().split('three@0.187.0/')[1]), contentType: 'text/javascript' }));
  await p.goto('http://localhost:8765/tools/bonsai/steps.html'); await p.waitForFunction('window.DONE === true');
  const v = await p.evaluate(() => { const out = {}, low = [];
    BONSAI.pages.forEach((g, n) => { if (g.t !== 'leaves') return; const c = [24, -30, 90, 150, 204, 270].map(az => [az, visible(n, az)]);
      const s = c.map(([az, x]) => [az, x * (az === 24 ? 1.4 : az === -30 ? 1.2 : 1), x]).sort((a, b) => b[1] - a[1])[0]; out[g.name] = s[0]; low.push(s[2]); });
    return [out, low.sort((a, b) => a - b).slice(0, 8)]; });
  fs.writeFileSync(path.join(__dirname, 'views.json'), JSON.stringify(v[0]) + '\n'); console.log(JSON.stringify(v)); await b.close();
})();

// Renders scenes.json (written by render.py) with three.js in headless Chromium.
// Usage, from a directory that has node_modules/three (npm i three@0.160.0):
//   NODE_PATH=$(npm root -g) node /path/to/render.mjs <dir with scenes.json and stl/> <output dir> [scene ...]
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const [work, outDir, ...only] = process.argv.slice(2);
const here = path.dirname(fileURLToPath(import.meta.url));
const srv = http.createServer((q, s) => {
  const p = decodeURIComponent(q.url.split('?')[0]);
  const f = p === '/viewer.html' ? path.join(here, 'viewer.html') : p.startsWith('/stl/') ? path.join(work, p) : path.join(process.cwd(), p);
  fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); return; }
    s.writeHead(200, { 'Content-Type': f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream' }); s.end(d); });
}).listen(0);
const scenes = JSON.parse(fs.readFileSync(path.join(work, 'scenes.json')));
const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const pg = await b.newPage({ viewport: { width: 1600, height: 1200 }, deviceScaleFactor: 1 });
pg.on('pageerror', e => console.log('pageerror:', e.message));
await pg.goto(`http://localhost:${srv.address().port}/viewer.html`);
await pg.waitForFunction('window.ready===true', null, { timeout: 120000 });
fs.mkdirSync(outDir, { recursive: true });
const pfile = path.join(work, 'points.json');
const points = only.length && fs.existsSync(pfile) ? JSON.parse(fs.readFileSync(pfile)) : {};
for (const sc of scenes) {
  if (only.length && !only.includes(sc.name)) continue;
  await pg.setViewportSize({ width: sc.size[0], height: sc.size[1] });
  points[sc.name] = await pg.evaluate(s => window.draw(s), sc);
  await pg.screenshot({ path: path.join(outDir, sc.name + '.png'), omitBackground: !!sc.transparent });
  console.log('wrote', sc.name);
}
fs.writeFileSync(pfile, JSON.stringify(points, null, 1));
await b.close(); srv.close();

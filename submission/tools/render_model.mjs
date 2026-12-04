// Renders preview PNGs of a GLB with three.js in headless Chromium (Playwright).
// Usage:  cd model/tools && npm i three@0.160.0 && node render.mjs ../out/hefest_printer.glb ../out/renders [view ...]
// stand_printer is the picture of the stand (../stand/img/stand_printer.png): 2x resolution, cropped to the printer.
// Needs the 'playwright' package to be resolvable (globally installed is fine).
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import http from 'http'; import fs from 'fs'; import path from 'path';
const [glb, outDir, ...only] = process.argv.slice(2);
const root = process.cwd();
const srv = http.createServer((q, r) => {
  let p = decodeURIComponent(q.url.split('?')[0]);
  let f = p === '/model.glb' ? glb : path.join(root, p);
  fs.readFile(f, (e, d) => { if (e) { r.writeHead(404); r.end(); return; }
    const t = f.endsWith('.js') ? 'text/javascript' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream';
    r.writeHead(200, { 'Content-Type': t }); r.end(d); });
}).listen(0);
const port = srv.address().port;
const views = {
  // name: [camera position, target, hidden-part regex]   (printer coords: X right, Y back, Z up)
  front_iso: [[732, -778, 814], [182, 170, 250], 'psu|cable'],
  front: [[182, -900, 330], [182, 170, 250], null],
  top: [[182, 170, 1300], [182, 177, 300], null],
  right_iso: [[1044, -454, 694], [182, 170, 250], 'psu|cable'],
  tray_underside: [[182, 178, -620], [182, 178, 60], null],
  gantry_close: [[318, -70, 585], [168, 178, 405], 'psu|cable'],
  rear_iso: [[-420, 900, 420], [182, 170, 200], null],
  // [.., .., .., { size: viewport [w, h], scale: device pixels per CSS pixel, crop: cut to what is drawn }]
  stand_printer: [[700, -700, 900], [182, 175, 215], 'psu|cable', { size: [1000, 1150], scale: 2, crop: true }],
  pres_printer_right: [[1150, -520, 760], [182, 175, 215], 'psu|cable', { size: [1100, 1150], scale: 2, crop: true }],
};
const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
for (const [name, [pos, tgt, hide, opt = {}]] of Object.entries(views)) {
  if (only.length && !only.includes(name)) continue;
  const [w, h] = opt.size || [1400, 1100];
  const pg = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: opt.scale || 1 });
  pg.on('console', m => console.log('page:', m.text()));
  pg.on('pageerror', e => console.log('pageerror:', e.message));
  await pg.goto(`http://localhost:${port}/render_viewer.html`);
  await pg.waitForFunction('window.ready===true', null, { timeout: 120000 });
  await pg.evaluate(([pos, tgt, hide, up]) => window.setView(pos, tgt, hide, up), [pos, tgt, hide, name === 'top' ? [0, 1, 0] : name === 'tray_underside' ? [-1, 0, 0] : [0, 0, 1]]);
  let clip;
  if (opt.crop) {
    const [x0, y0, x1, y1] = await pg.evaluate(() => window.drawnBox()), m = 4;
    if (x0 <= 0 || y0 <= 0 || x1 >= w || y1 >= h) console.log('warning:', name, 'touches the frame edge, move the camera back');
    clip = { x: Math.max(0, x0 - m), y: Math.max(0, y0 - m), width: Math.min(w, x1 + m) - Math.max(0, x0 - m), height: Math.min(h, y1 + m) - Math.max(0, y0 - m) };
  }
  await pg.screenshot({ path: path.join(outDir, name + '.png'), omitBackground: true, clip });
  await pg.close();
  console.log('wrote', name);
}
await b.close(); srv.close();

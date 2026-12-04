// Prints the manual to PDF with headless Chromium.
// Usage: NODE_PATH=$(npm root -g) node print_pdf.mjs manual_ru.html out.pdf
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright');
import path from 'path';
const [src, out] = process.argv.slice(2);
const b = await chromium.launch();
const pg = await b.newPage();
await pg.goto('file://' + path.resolve(src));
await pg.evaluate(() => document.fonts.ready);
await pg.pdf({ path: out, format: 'A4', printBackground: true, preferCSSPageSize: true, displayHeaderFooter: true,
  headerTemplate: '<span></span>',
  footerTemplate: '<div style="width:100%;font:8pt Inter,sans-serif;color:#7a8597;padding:0 14mm;display:flex;justify-content:space-between">' +
    '<span>Hefest · датчик прутка v2</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>' });
await b.close();

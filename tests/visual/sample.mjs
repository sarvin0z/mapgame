// Prints average colours of screen regions of a screenshot, for tuning against the references.
//   node tests/visual/sample.mjs <image> [more images]
// Each image is sampled on a 6-column x 9-row grid; rows run top to bottom.
import { chromium } from 'playwright-core';
import { readFileSync } from 'node:fs';

let browser;
for (const channel of ['msedge', 'chrome']) { try { browser = await chromium.launch({ channel, headless: true }); break; } catch { /* next */ } }
const page = await browser.newPage();
for (const file of process.argv.slice(2)) {
  const src = `data:image/${file.endsWith('.png') ? 'png' : 'jpeg'};base64,` + readFileSync(file).toString('base64');
  const rows = await page.evaluate(async src => {
    const i = new Image(); await new Promise(ok => { i.onload = ok; i.src = src; });
    const c = document.createElement('canvas'); c.width = i.width; c.height = i.height;
    const g = c.getContext('2d'); g.drawImage(i, 0, 0);
    const out = [];
    for (let r = 0; r < 9; r++) {
      const line = [];
      for (let k = 0; k < 6; k++) {
        const d = g.getImageData(Math.floor(k * i.width / 6), Math.floor(r * i.height / 9), Math.floor(i.width / 6), Math.floor(i.height / 9)).data;
        let a = 0, b = 0, e = 0;
        for (let p = 0; p < d.length; p += 4) { a += d[p]; b += d[p + 1]; e += d[p + 2]; }
        const n = d.length / 4;
        line.push([a, b, e].map(v => String(Math.round(v / n)).padStart(3)).join(' '));
      }
      out.push(line.join(' | '));
    }
    return out;
  }, src);
  console.log(file + '\n' + rows.join('\n') + '\n');
}
await browser.close();

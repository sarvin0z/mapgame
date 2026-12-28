// Fixed views of road and walk trouble spots, for before/after pictures:
//   node tests/visual/paving-views.mjs before        saves tests/visual/out/paving/before/*.jpg and sheet.jpg
// Each view looks north from the south side: [name, map x, map y, height, distance].
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const VIEWS = [
  ['start-drive-h-crossing', -409.1, -3.3, 14, 16],
  ['start-loose-end', -383, 14.6, 14, 16],
  ['start-junction', -322.8, -13.1, 22, 20],
  ['start-walk-into-road', -297.6, -48.4, 12, 14],
  ['start-curb-across-road', -475.8, -297.1, 16, 18],
  ['start-overhead', -366, -60, 130, 20],
  ['main-gap-to-curb', -328.4, 137.8, 14, 16],
  ['main-slivers', 78, -199, 32, 28],
  ['main-junction', -61.6, 803, 32, 28],
  ['core-gap', 83.1, 78.2, 22, 24],
  ['core-curb-across-road', 102.9, 76.2, 14, 16],
  ['core-loose-end', 47.3, 148.9, 12, 14],
];

const label = process.argv[2] ?? 'after';
const out = resolve(import.meta.dirname, 'out', 'paving', label);
mkdirSync(out, { recursive: true });

function shoot([, x, y, up, back]) {
  const s = window.__sim, V = s.camera.position.constructor, h = s.terrain.heightAt(x, y);
  const eye = new V(x, h + up, -(y - back)), look = new V(x, h, -y);
  s.paused = true; s.freezeFoliage = 0;
  s.camera.fov = 55; s.camera.updateProjectionMatrix();
  s.rig.lookFrom(eye, look);
  for (let i = 0; i < 8; i++) s.streamer.update(s.camera.position, Infinity);
  let sun = null;
  s.scene.traverse(o => { if (o.isDirectionalLight) sun = o; });
  const dir = sun.position.clone().sub(sun.target.position).normalize();
  sun.position.copy(look).addScaledVector(dir, 250); sun.target.position.copy(look); sun.target.updateMatrixWorld();
  for (let i = 0; i < 2; i++) { s.renderer.shadowMap.needsUpdate = true; s.renderer.render(s.scene, s.camera); }
  return s.renderer.domElement.toDataURL('image/jpeg', 0.92);
}

const server = await createServer({ server: { port: 5197, strictPort: false }, logLevel: 'error' });
await server.listen();
let browser;
for (const channel of ['msedge', 'chrome']) {
  try { browser = await chromium.launch({ channel, headless: true, args: ['--use-angle=default', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); break; } catch { /* try the next browser */ }
}
try {
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  await page.goto(server.resolvedUrls.local[0] + '?quality=medium');
  await page.waitForFunction(() => window.__sim && window.__h && !document.getElementById('loading'), null, { timeout: 240_000 });
  const shots = [];
  for (const v of VIEWS) {
    const url = await page.evaluate(shoot, v);
    writeFileSync(resolve(out, v[0] + '.jpg'), Buffer.from(url.split(',')[1], 'base64'));
    shots.push([v[0], url]);
  }
  const sheet = await browser.newPage({ viewport: { width: 1500, height: 1160 } });
  await sheet.setContent(`<body style="margin:0;display:grid;grid-template-columns:repeat(3,1fr);gap:4px;font:14px sans-serif">${shots.map(([n, u]) => `<div><img src="${u}" style="width:100%;display:block">${n}</div>`).join('')}`);
  await sheet.screenshot({ path: resolve(out, 'sheet.jpg'), type: 'jpeg', quality: 88 });
  console.log(`${shots.length} views in ${out}`);
} finally { await browser?.close(); await server.close(); }

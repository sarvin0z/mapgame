// End-to-end smoke test: `npm run test:smoke`.
//
// Plays the game the way a person does, in an installed Edge or Chrome: starts from the title
// screen, waits for the menu and
// its destination photos, starts a response, holds the accelerator, switches the headlights
// and beacons, cycles the graphics presets, and checks that the cart moved, the picture is not
// blank and nothing threw. Saves tests/visual/out/smoke-menu.png and smoke-driving.png.
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';

const OUT = resolve(import.meta.dirname, 'out');
mkdirSync(OUT, { recursive: true });

async function launch() {
  for (const channel of ['msedge', 'chrome']) {
    try { return await chromium.launch({ channel, headless: true, args: ['--use-angle=default', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); } catch { /* try the next browser */ }
  }
  throw new Error('No installed Edge or Chrome found.');
}

const problems = [];
const check = (ok, what) => { console.log(`${ok ? 'ok  ' : 'FAIL'}  ${what}`); if (!ok) problems.push(what); };

const server = await createServer({ server: { port: 5195, strictPort: false }, logLevel: 'error' });
await server.listen();
const browser = await launch();
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  // (The dev-only scene comment tool looks for a local receiver that is usually not running.)
  page.on('console', m => { if (m.type() === 'error' && !/ERR_CONNECTION_REFUSED/.test(m.text())) errors.push(m.text()); });
  await page.goto(server.resolvedUrls.local[0]);
  await page.waitForFunction(() => window.__sim && !document.getElementById('loading'), null, { timeout: 240_000 });

  // The title screen comes first: the lockup over the cart, with the camera moving. Enter starts.
  check(await page.isVisible('#title .lockup') && !(await page.isVisible('#menu')), 'the title screen shows after loading');
  const camAt = () => page.evaluate(() => window.__sim.camera.position.toArray());
  const c0 = await camAt();
  await page.waitForTimeout(2600);
  const c1 = await camAt();
  check(Math.hypot(c1[0] - c0[0], c1[1] - c0[1], c1[2] - c0[2]) > 0.05, 'the title camera moves');
  await page.screenshot({ path: resolve(OUT, 'smoke-title.png') });
  await page.keyboard.press('Enter');
  await page.waitForSelector('#menu', { state: 'visible', timeout: 5000 });
  check(!(await page.isVisible('#title')), 'Enter leaves the title for dispatch');

  // The destination list is there to pick from; nothing is chosen for the player. Choosing one
  // shows its poster, and its photo arrives (rendered by the game in the background).
  check(await page.isVisible('#dest-list button') && await page.isDisabled('#start-btn'), 'the destination list shows, with no call chosen yet');
  await page.click('#dest-list button');
  await page.waitForFunction(() => document.getElementById('brief-img').src.startsWith('data:image'), null, { timeout: 60_000 }).catch(() => {});
  const photos = await page.evaluate(() => +document.getElementById('brief-img').src.startsWith('data:image'));
  check(photos > 0, 'the destination photo on the call poster');
  await page.screenshot({ path: resolve(OUT, 'smoke-menu.png') });

  const before = await page.evaluate(() => { const t = window.__sim.cart.body.translation(); return [t.x, t.z]; });
  await page.click('#start-btn');
  // First run: a tip card holds the countdown until it is dismissed. Then 3-2-1.
  await page.click('#first-tip-ok', { timeout: 3000 }).catch(() => {});
  await page.waitForFunction(() => document.getElementById('countdown').hidden, null, { timeout: 20_000 });
  await page.keyboard.down('KeyW');
  await page.waitForTimeout(5000);
  await page.keyboard.press('KeyK'); // headlights
  await page.waitForTimeout(600);
  const headlight = await page.evaluate(() => window.__sim.cart.model.headlight.visible);
  check(headlight, 'headlights switch on');
  await page.keyboard.press('KeyG'); // next graphics preset
  await page.waitForTimeout(1500);
  await page.keyboard.press('KeyG');
  await page.waitForTimeout(1500);
  await page.keyboard.up('KeyW');
  const after = await page.evaluate(() => { const t = window.__sim.cart.body.translation(); return [t.x, t.z]; });
  const moved = Math.hypot(after[0] - before[0], after[1] - before[1]);
  check(moved > 10, `the cart drives (${moved.toFixed(0)} m in 8 s)`);
  await page.screenshot({ path: resolve(OUT, 'smoke-driving.png') });

  // The picture: not blank, and not one flat colour.
  const stats = await page.evaluate(() => {
    const s = window.__sim; s.renderer.render(s.scene, s.camera);
    const c = document.createElement('canvas'); c.width = 64; c.height = 36;
    const g = c.getContext('2d'); g.drawImage(s.renderer.domElement, 0, 0, 64, 36);
    const d = g.getImageData(0, 0, 64, 36).data;
    let min = 255, max = 0;
    for (let i = 0; i < d.length; i += 4) { const l = (d[i] + d[i + 1] + d[i + 2]) / 3; min = Math.min(min, l); max = Math.max(max, l); }
    return { min, max, chunks: s.streamer.stats };
  });
  check(stats.max - stats.min > 60, `the picture has content (brightness ${Math.round(stats.min)}-${Math.round(stats.max)})`);
  check(stats.chunks.loaded > 10, `the world is streaming (${stats.chunks.loaded} chunks loaded)`);
  check(errors.length === 0, `no errors in the page${errors.length ? ': ' + errors.slice(0, 3).join(' | ') : ''}`);
} finally {
  await browser.close();
  await server.close();
}
if (problems.length) { console.log(`\n${problems.length} problem(s).`); process.exitCode = 1; } else console.log('\nSmoke test passed.');

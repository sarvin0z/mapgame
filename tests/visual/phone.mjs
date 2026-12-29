// Phone check: `node tests/visual/phone.mjs`. Lays the touch UI out at iPhone sizes under Safari's
// bars (with the notch and home-indicator insets), reports controls that overlap or leave the screen,
// and drives with real touches: the stick must spring back and let go however the finger leaves.
// Saves tests/visual/out/phone-*.png.
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';

const OUT = resolve(import.meta.dirname, 'out');
mkdirSync(OUT, { recursive: true });
const problems = [];
const check = (ok, what) => { console.log(`${ok ? 'ok  ' : 'FAIL'}  ${what}`); if (!ok) problems.push(what); };
let browser;
for (const channel of ['msedge', 'chrome']) {
  try { browser = await chromium.launch({ channel, args: ['--use-angle=default', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); break; } catch { /* try the next browser */ }
}
if (!browser) throw new Error('No installed Edge or Chrome found.');
const server = await createServer({ server: { port: 5196, strictPort: false }, logLevel: 'error' });
await server.listen();

const SIZES = {
  iphone16: { width: 852, height: 329, l: 59, r: 59, b: 21 },
  se: { width: 667, height: 331, l: 0, r: 0, b: 0 },
  portrait: { width: 393, height: 660, l: 0, r: 0, b: 0 },
  ipad: { width: 1180, height: 746, l: 0, r: 0, b: 20 },
  ipadportrait: { width: 820, height: 1106, l: 0, r: 0, b: 20 },
};
try {
  const context = await browser.newContext({ viewport: { width: 852, height: 329 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1' });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(server.resolvedUrls.local[0]);
  await page.waitForFunction(() => window.__sim && !document.getElementById('loading'), null, { timeout: 240_000 });
  // (The browser now and then fails to capture while the GPU is busy: once more, then.)
  const shot = async n => { const o = { path: resolve(OUT, `phone-${n}.png`) }; try { await page.screenshot(o); } catch { await page.waitForTimeout(1500); await page.screenshot(o); } };
  const size = async s => {
    await page.setViewportSize({ width: s.width, height: s.height });
    // Playwright has no safe areas: set the same variables the stylesheet reads from env().
    await page.evaluate(s => { const st = document.body.style; st.setProperty('--sl', `${s.l}px`); st.setProperty('--sr', `${s.r}px`); st.setProperty('--sb', `${s.b}px`); }, s);
    await page.waitForTimeout(1200);
  };
  /** Controls that overlap each other or reach past the screen. */
  const clashes = ids => page.evaluate(ids => {
    const rects = ids.map(id => [id, document.querySelector(id)]).filter(([, e]) => e && e.checkVisibility()).map(([id, e]) => [id, e.getBoundingClientRect()]).filter(([, r]) => r.width);
    const out = [];
    for (const [id, r] of rects) if (r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1) out.push(`${id} off screen`);
    for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
      const a = rects[i][1], b = rects[j][1];
      if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) out.push(`${rects[i][0]} over ${rects[j][0]}`);
    }
    return out;
  }, ids);
  const HUD = ['#m-menu', '#m-dispatch', '#m-side', '#minimap-wrap', '#m-speed', '.joy-base', '.steer', '.pedals', '#attribution', '#first-tip'];

  await size(SIZES.iphone16);
  await shot('title');
  await page.tap('#title-start');
  await page.waitForSelector('#menu', { state: 'visible' });
  await page.waitForTimeout(1500);
  for (const [n, s] of Object.entries(SIZES)) {
    await size(s);
    await shot(`menu-${n}`);
    const c = await clashes(['.side', '.board[data-view=dispatch]', '#brief']);
    const list = await page.evaluate(() => document.querySelector('.tabpanel').clientHeight);
    check((n === 'portrait' || !c.length) && list > 120, `${n}: menu panels are apart, list ${list} px tall ${c}`);
  }
  await size(SIZES.iphone16);
  await page.tap('.nav[data-view=settings]'); await page.waitForTimeout(400); await shot('settings');
  await page.tap('.nav[data-view=controls]'); await page.waitForTimeout(400); await shot('controls');
  await page.tap('.nav[data-action=free]');
  await page.waitForTimeout(1500);
  check(await page.isVisible('#first-tip'), 'the first-drive tip shows');
  const tip = await clashes(HUD); check(!tip.length, `iphone16: tip clear of the controls ${tip}`);
  await shot('tip');
  if (await page.isVisible('#first-tip')) await page.tap('#first-tip-ok');

  const cdp = await context.newCDPSession(page);
  const touch = (type, pts) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y, id]) => ({ x, y, id })) });
  const stick = () => page.evaluate(() => { const k = document.querySelector('.joy-knob').getBoundingClientRect(), b = document.querySelector('.joy-base').getBoundingClientRect(); return { held: document.getElementById('joy').classList.contains('drag'), off: Math.hypot(k.x + k.width / 2 - b.x - b.width / 2, k.y + k.height / 2 - b.y - b.height / 2) }; });
  const speed = () => page.evaluate(() => Math.abs(window.__sim.cart.speed));
  const push = async () => { await touch('touchStart', [[110, 230, 1]]); await touch('touchMove', [[110, 170, 1]]); await page.waitForTimeout(1500); };
  const home = async what => { await page.waitForTimeout(500); const s = await stick(); check(!s.held && s.off < 2, `${what}: the stick is back in the middle`); };

  await push();
  const v = await speed(); check(v > 0.5 && (await stick()).off > 30, `holding the stick drives (${v.toFixed(1)} m/s)`);
  await shot('driving');
  await touch('touchEnd', []); await home('finger up');
  await page.waitForTimeout(6000); const v2 = await speed(); check(v2 < 0.3, `the cart stops after letting go (${v2.toFixed(2)} m/s)`);

  await push(); await touch('touchCancel', []); await home('touch cancelled');
  // The iPhone fault: no pointerup or pointercancel ever reaches the page.
  await page.evaluate(() => { window.__eat = e => e.stopImmediatePropagation(); for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) addEventListener(t, window.__eat, true); });
  await push(); await touch('touchEnd', []); await home('pointer release lost');
  await page.evaluate(() => { for (const t of ['pointerup', 'pointercancel', 'lostpointercapture']) removeEventListener(t, window.__eat, true); });
  // Lights with the other thumb must not let go of the stick.
  await push();
  const b = await page.locator('#m-side [data-id=headlights]').boundingBox();
  await touch('touchStart', [[110, 170, 1], [b.x + 20, b.y + 15, 2]]); await touch('touchMove', [[110, 170, 1]]); // (a finger left out has lifted)
  check((await stick()).held, 'a tap with the other thumb keeps the stick held');
  await page.evaluate(() => dispatchEvent(new Event('blur'))); await home('leaving the page'); await touch('touchEnd', []);
  await push(); await page.evaluate(() => document.getElementById('m-menu').click()); await page.waitForTimeout(300);
  check(!(await stick()).held, 'opening the menu lets go'); await touch('touchEnd', []);
  await page.tap('.nav[data-action=resume]').catch(() => page.tap('.nav[data-action=free]'));

  for (const [n, s] of Object.entries(SIZES)) {
    for (const mode of ['', 'left-handed', 'tap-steer']) {
      await page.evaluate(m => { document.body.classList.remove('left-handed', 'tap-steer'); if (m) document.body.classList.add(m); }, mode);
      await size(s);
      const c = await clashes(HUD); check(!c.length, `${n} ${mode}: HUD controls apart ${c}`);
      await shot(`hud-${n}${mode && '-' + mode}`);
    }
    const ar = await page.evaluate(() => { const c = document.querySelector('#app canvas').getBoundingClientRect(); return [c.width / c.height, window.__sim.camera.aspect, innerWidth / innerHeight]; });
    check(Math.abs(ar[0] - ar[2]) < 0.01 && Math.abs(ar[1] - ar[2]) < 0.01, `${n}: picture matches the screen's shape`);
  }
  // The other full-screen views, at the smallest height.
  await page.evaluate(() => document.body.classList.remove('left-handed', 'tap-steer'));
  await size(SIZES.iphone16);
  // The full map once took the graphics down at two pixels per point, which reloads the page.
  await page.evaluate(() => { window.__sameLoad = true; });
  for (const n of ['iphone16', 'portrait', 'ipad']) {
    await size(SIZES[n]);
    await page.tap('#minimap-wrap'); await page.waitForTimeout(2500); await shot(`map-${n}`);
    const open = await page.isVisible('#bigmap'), m = await clashes(['.bigmap-card', '.bigmap-keys']);
    // Zoomed in about the cart (the wheel stands in for a pinch) and at rest, the campus is still there.
    const colours = await page.evaluate(async () => {
      const c = document.getElementById('bigmap-canvas');
      for (let i = 0; i < 12; i++) { c.dispatchEvent(new WheelEvent('wheel', { deltaY: -100, clientX: innerWidth / 2, clientY: innerHeight / 2, cancelable: true })); await new Promise(requestAnimationFrame); }
      const count = () => { const t = document.createElement('canvas'); t.width = t.height = 64; const g = t.getContext('2d'); g.drawImage(c, 0, 0, 64, 64); const d = g.getImageData(0, 0, 64, 64).data, s = new Set(); for (let i = 0; i < d.length; i += 4) s.add(`${d[i] >> 4},${d[i + 1] >> 4},${d[i + 2] >> 4}`); return s.size; };
      const moving = count(); await new Promise(r => setTimeout(r, 900)); return [moving, count()];
    });
    check(Math.min(...colours) > 8, `${n}: the campus is drawn while the map moves and at rest (${colours} colours)`);
    await shot(`map-${n}-zoomed`);
    if (open) await page.evaluate(() => document.getElementById('bigmap-close').click()); // (the dev tool's bar covers it)
    await page.waitForTimeout(500);
    const kept = await page.evaluate(() => !!window.__sameLoad && !window.__sim.renderer.getContext().isContextLost());
    check(open && kept && !m.length && !(await page.isVisible('#bigmap')), `${n}: the full map opens and closes without a reload ${m}`);
  }
  await size(SIZES.iphone16);
  await page.evaluate(() => { document.getElementById('result').hidden = false; document.body.classList.add('menu-open'); }); await page.waitForTimeout(300); await shot('result');
  check(!(await clashes(['.result'])).length, 'the result card fits the screen');
  await page.evaluate(() => { document.getElementById('result').hidden = true; document.body.classList.remove('menu-open'); });
  await page.evaluate(() => document.getElementById('m-menu').click()); await page.waitForTimeout(400);
  await page.tap('.nav[data-action=photo]'); await page.waitForTimeout(1200); await shot('photo');
  const ph = await clashes(['.ph-bar', '.ph-keys']); check(!ph.length, `photo mode bars apart ${ph}`);
  check(!errors.length, `no errors ${errors}`);
} finally { await browser.close(); await server.close(); }
if (problems.length) { console.log(`\n${problems.length} problem(s)`); process.exitCode = 1; }

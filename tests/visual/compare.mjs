// Screenshot comparison against the game's approved look (remodelled campus and roads, new cart, darker grass):
// `npm run test:compare`.
//
// The same camera positions are rendered and compared with reference screenshots taken at
// commit 0628a74. Each picture is cut into a 12 x 8 grid and the average colour of each cell is
// compared (in CIE Lab, where a distance of about 2 is just visible and 10 is obvious). That
// catches what a person notices first: wrong brightness or tint, missing sky, missing objects.
// An unchanged build scores 0.0 to 0.3 on every view.
//
//   node tests/visual/compare.mjs                      compare this build with the references
//   node tests/visual/compare.mjs --only chase,sky     only views whose name contains one of these
//   node tests/visual/compare.mjs --reference <dir>    retake the references from a checkout of
//                                                      the commit to compare against (git worktree add,
//                                                      then npm ci there). Only when views change.
//
// Output: tests/visual/out/compare/report.html (reference, this build and a difference map
// side by side) and results.json. Exit code 1 when any view is over the limits below.
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';

const HERE = import.meta.dirname;
const REF = resolve(HERE, 'reference');
const OUT = resolve(HERE, 'out', 'compare');
const W = 960, H = 540;

/**
 * Limits per view. `meanDE`: average colour distance over the grid. `bad`: share of cells
 * further than 25 apart (a whole region wrong). `dL`: difference in overall lightness (0-100).
 * Tighten them as differences are fixed; never loosen them to make a view pass.
 */
const LIMIT = { meanDE: 4, bad: 0.03, dL: 2 };

const args = process.argv.slice(2);
const arg = name => { const i = args.indexOf(name); return i < 0 ? null : args[i + 1]; };
const referenceDir = arg('--reference');
const only = arg('--only')?.split(',');

async function launch() {
  for (const channel of ['msedge', 'chrome']) {
    try { return await chromium.launch({ channel, headless: true, args: ['--use-angle=default', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); } catch { /* try the next browser */ }
  }
  throw new Error('No installed Edge or Chrome found.');
}

/**
 * Runs in the game page. Picks the views from the map data. Returns [{ name, eye, look, lights, headlights }] in world metres.
 * All at golden hour: it is the only time of day the game offers.
 */
function listViews() {
  const s = window.__sim, T = (x, y) => s.terrain.heightAt(x, y);
  const t = s.cart.body.translation(), q = s.cart.body.rotation();
  // The cart's forward (+z) and right (-x seen from behind) directions on the ground.
  const fx = 2 * (q.x * q.z + q.w * q.y), fz = 1 - 2 * (q.x * q.x + q.y * q.y), fl = Math.hypot(fx, fz);
  const f = [fx / fl, fz / fl], r = [-f[1], f[0]];
  const cart = (back, side, up) => [t.x - f[0] * back + r[0] * side, t.y + up, t.z - f[1] * back + r[1] * side];
  const at = (x, y, up) => [x, T(x, y) + up, -y];
  const here = [t.x, -t.z];
  const views = [];
  const add = (name, eye, look, extra = {}) => views.push({ name, eye, look, ...extra });

  add('chase', cart(7, 0, 3), cart(-10, 0, 1));
  add('cart-front', cart(-4.5, 2.2, 1.6), cart(0, 0, 0.9));
  add('cart-side', cart(0.5, -5, 1.5), cart(0, 0, 0.9));
  add('cart-rear-low', cart(4, 1, 0.9), cart(0, 0, 0.8));
  add('cart-emergency-lights', cart(-5, 1.5, 1.4), cart(0, 0, 0.9), { lights: true });
  add('sky-toward-sun', at(here[0], here[1], 60), at(here[0] - 990, here[1] - 140, 60 + 120));
  add('sky-away-from-sun', at(here[0], here[1], 60), at(here[0] + 990, here[1] + 140, 60 + 120));
  add('sky-overhead', at(here[0], here[1], 60), at(here[0] + 1, here[1] + 1, 2000));
  add('ground-straight-down', at(here[0], here[1], 30), at(here[0] + 0.5, here[1] + 0.5, 0));
  add('overview-north', at(here[0], here[1], 120), at(here[0], here[1] + 400, 0));
  add('overview-south', at(here[0], here[1], 120), at(here[0], here[1] - 400, 0));
  add('street-level-east', at(here[0], here[1], 1.7), at(here[0] + 100, here[1], 1.7));
  add('street-level-west', at(here[0], here[1], 1.7), at(here[0] - 100, here[1], 1.7));

  const d = p => Math.hypot(p[0] - here[0], p[1] - here[1]);
  const trees = s.data.treeList.filter(p => d(p) < 220 && p[2] > 9 && p[3] > 3.5);
  const tree = trees.find(p => !s.data.treeList.some(o => o !== p && Math.hypot(o[0] - p[0], o[1] - p[1]) < 14)) ?? trees[0];
  if (tree) add('tree', at(tree[0] + tree[3] * 2.2, tree[1] - tree[3] * 2.2, tree[2] * 0.75), at(tree[0], tree[1], tree[2] * 0.68));

  const area = ring => { let a = 0; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) a += ring[j][0] * ring[i][1] - ring[i][0] * ring[j][1]; return Math.abs(a / 2); };
  const mid = ring => { let x = 0, y = 0; for (const p of ring) { x += p[0]; y += p[1]; } return [x / ring.length, y / ring.length]; };
  // The six largest named buildings, each seen from 25 m up on the side facing the start point.
  const seen = new Set();
  const big = s.data.buildings.filter(b => b.name && !seen.has(b.name) && seen.add(b.name)).sort((a, b) => area(b.outer) - area(a.outer)).slice(0, 6);
  for (const b of big) {
    const c = mid(b.outer), rad = Math.sqrt(area(b.outer)) * 0.7 + 45, dx = here[0] - c[0], dy = here[1] - c[1], l = Math.hypot(dx, dy) || 1;
    add('building-' + b.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''), at(c[0] + dx / l * rad, c[1] + dy / l * rad, 25), at(c[0], c[1], (b.h ?? 10) / 2));
  }
  for (const kind of ['water', 'parking', 'pitch', 'plaza']) {
    const a = s.data.areas.filter(a => a.kind === kind).sort((a, b) => area(b.outer) - area(a.outer))[0];
    if (!a) continue;
    const c = mid(a.outer), rad = Math.min(90, Math.sqrt(area(a.outer)) * 0.6 + 20);
    add('area-' + kind, at(c[0] - rad * 0.7, c[1] - rad * 0.7, 18), at(c[0], c[1], 0));
  }
  // Headlights on (K in the game), seen from behind and from the front.
  add('headlights-chase', cart(7, 0, 3), cart(-10, 0, 1), { headlights: true });
  add('headlights-front', cart(-9, 3, 2.2), cart(-2, 0, 0.5), { headlights: true });
  return views;
}

/** Runs in the game page: places the camera, renders, returns a JPEG data URL. */
function capture(v) {
  const s = window.__sim;
  s.cart.lightsOn = !!v.lights;
  s.cart.headlightsOn = !!v.headlights;
  s.cart.lightTime = 0.02; // a fixed point in the flash pattern
  const V = s.camera.position.constructor, eye = new V(...v.eye), look = new V(...v.look);
  s.freezeFoliage = 0;
  s.camera.fov = 62; s.camera.updateProjectionMatrix();
  s.rig.lookFrom(eye, look);
  for (let i = 0; i < 8; i++) s.streamer.update(s.camera.position, Infinity);
  let sun = null;
  s.scene.traverse(o => { if (o.isDirectionalLight) sun = o; });
  const dir = sun.position.clone().sub(sun.target.position).normalize();
  sun.position.copy(look).addScaledVector(dir, 250);
  sun.target.position.copy(look);
  sun.target.updateMatrixWorld();
  s.cart.syncVisual(0.016);
  for (let i = 0; i < 2; i++) { s.renderer.shadowMap.needsUpdate = true; s.renderer.render(s.scene, s.camera); }
  return s.renderer.domElement.toDataURL('image/jpeg', 0.92);
}

/** Runs in a blank page: compares two pictures cell by cell; returns the numbers and a difference map. */
async function diff({ a, b, cols, rows }) {
  const load = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
  const px = async src => { const i = await load(src), c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0); return g.getImageData(0, 0, c.width, c.height); };
  const A = await px(a), B = await px(b);
  if (A.width !== B.width || A.height !== B.height) return { error: `sizes differ: ${A.width}x${A.height} and ${B.width}x${B.height}` };
  const lin = u => (u /= 255) <= 0.04045 ? u / 12.92 : ((u + 0.055) / 1.055) ** 2.4;
  const lab = (r, g, bl) => {
    const R = lin(r), G = lin(g), Bv = lin(bl);
    const f = t => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
    const x = f((0.4124 * R + 0.3576 * G + 0.1805 * Bv) / 0.95047), y = f(0.2126 * R + 0.7152 * G + 0.0722 * Bv), z = f((0.0193 * R + 0.1192 * G + 0.9505 * Bv) / 1.08883);
    return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
  };
  const cell = (img, cx, cy) => {
    const x0 = Math.floor(cx * img.width / cols), x1 = Math.floor((cx + 1) * img.width / cols), y0 = Math.floor(cy * img.height / rows), y1 = Math.floor((cy + 1) * img.height / rows);
    let r = 0, g = 0, bl = 0, n = 0;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const i = (y * img.width + x) * 4; r += img.data[i]; g += img.data[i + 1]; bl += img.data[i + 2]; n++; }
    return [r / n, g / n, bl / n];
  };
  const out = document.createElement('canvas'); out.width = A.width; out.height = A.height;
  const g = out.getContext('2d');
  let sum = 0, bad = 0, la = 0, lb = 0, worst = 0;
  const mean = [[0, 0, 0], [0, 0, 0]];
  for (let cy = 0; cy < rows; cy++) for (let cx = 0; cx < cols; cx++) {
    const ca = cell(A, cx, cy), cb = cell(B, cx, cy), p = lab(...ca), q = lab(...cb);
    const de = Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
    sum += de; if (de > 25) bad++; worst = Math.max(worst, de); la += p[0]; lb += q[0];
    for (let k = 0; k < 3; k++) { mean[0][k] += ca[k]; mean[1][k] += cb[k]; }
    // Difference map: black = same, yellow = obvious, red = a different thing entirely.
    const t = Math.min(1, de / 50);
    g.fillStyle = `rgb(${Math.round(255 * Math.min(1, t * 2))},${Math.round(255 * Math.min(1, t * 2) * (1 - Math.max(0, t - 0.5) * 2))},0)`;
    g.fillRect(Math.floor(cx * A.width / cols), Math.floor(cy * A.height / rows), Math.ceil(A.width / cols), Math.ceil(A.height / rows));
  }
  const n = cols * rows;
  return { meanDE: sum / n, bad: bad / n, worst, dL: (lb - la) / n, original: mean[0].map(v => Math.round(v / n)), now: mean[1].map(v => Math.round(v / n)), map: out.toDataURL('image/png') };
}

const save = (file, dataUrl) => writeFileSync(file, Buffer.from(dataUrl.slice(dataUrl.indexOf(',') + 1), 'base64'));

const server = await createServer({ root: referenceDir ? resolve(referenceDir) : resolve(HERE, '../..'), server: { port: referenceDir ? 5198 : 5197, strictPort: false }, logLevel: 'error' });
await server.listen();
const browser = await launch();
let failed = false;
try {
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  page.on('pageerror', e => console.log('page error:', String(e)));
  await page.goto(server.resolvedUrls.local[0] + '?quality=medium&aa=1');
  await page.waitForFunction(() => window.__sim && window.__h && !document.getElementById('loading'), null, { timeout: 240_000 });

  if (referenceDir) {
    mkdirSync(REF, { recursive: true });
    const views = await page.evaluate(listViews);
    for (const v of views) { save(resolve(REF, v.name + '.jpg'), await page.evaluate(capture, v)); console.log('reference', v.name); }
    writeFileSync(resolve(REF, 'views.json'), JSON.stringify({ from: 'campus, road and parking remodel with darker grass, commit 0628a74', size: [W, H], views }, null, 1));
    console.log(`\n${views.length} reference screenshots written to tests/visual/reference/`);
  } else {
    if (!existsSync(resolve(REF, 'views.json'))) throw new Error('No reference screenshots. Run with --reference <checkout of the original>.');
    const views = JSON.parse(readFileSync(resolve(REF, 'views.json'), 'utf8')).views.filter(v => !only || only.some(o => v.name.includes(o)));
    mkdirSync(OUT, { recursive: true });
    const blank = await browser.newPage();
    const rows = [];
    for (const v of views) {
      const shot = await page.evaluate(capture, v);
      save(resolve(OUT, v.name + '.jpg'), shot);
      const ref = 'data:image/jpeg;base64,' + readFileSync(resolve(REF, v.name + '.jpg')).toString('base64');
      const r = await blank.evaluate(diff, { a: ref, b: shot, cols: 12, rows: 8 });
      if (r.error) throw new Error(`${v.name}: ${r.error}`);
      save(resolve(OUT, v.name + '.diff.png'), r.map);
      const pass = r.meanDE <= LIMIT.meanDE && r.bad <= LIMIT.bad && Math.abs(r.dL) <= LIMIT.dL;
      rows.push({ name: v.name, pass, meanDE: +r.meanDE.toFixed(1), bad: +r.bad.toFixed(2), dL: +r.dL.toFixed(1), worst: +r.worst.toFixed(0), original: r.original, now: r.now });
      console.log(`${pass ? 'PASS' : 'FAIL'}  ${v.name.padEnd(34)} colour distance ${r.meanDE.toFixed(1).padStart(5)}  cells far off ${(r.bad * 100).toFixed(0).padStart(3)}%  lightness ${(r.dL >= 0 ? '+' : '') + r.dL.toFixed(1)}  mean rgb ${r.original.join(',')} -> ${r.now.join(',')}`);
    }
    failed = rows.some(r => !r.pass);
    writeFileSync(resolve(OUT, 'results.json'), JSON.stringify({ limit: LIMIT, rows }, null, 1));
    const cell = r => `<tr class="${r.pass ? 'ok' : 'no'}"><td><b>${r.name}</b><br>${r.pass ? 'pass' : 'FAIL'}<br>colour distance ${r.meanDE}<br>cells far off ${Math.round(r.bad * 100)}%<br>lightness ${r.dL > 0 ? '+' : ''}${r.dL}</td><td><img src="../../reference/${r.name}.jpg"></td><td><img src="${r.name}.jpg"></td><td><img src="${r.name}.diff.png"></td></tr>`;
    writeFileSync(resolve(OUT, 'report.html'), `<!doctype html><meta charset="utf-8"><title>Before and after</title><style>body{font:14px system-ui;background:#16181c;color:#ddd;margin:16px}table{border-collapse:collapse;width:100%}td{padding:6px;vertical-align:top;border-top:1px solid #333}img{width:100%;display:block}td:first-child{width:170px}.no td:first-child{color:#ff8a70}.ok td:first-child{color:#8fd18f}th{text-align:left;padding:6px}</style><h1>Reference (0628a74) vs this build</h1><p>${rows.filter(r => r.pass).length} of ${rows.length} views within limits (colour distance ≤ ${LIMIT.meanDE}, cells far off ≤ ${LIMIT.bad * 100}%, lightness within ±${LIMIT.dL}). Difference map: black = same, yellow = obvious, red = different content.</p><table><tr><th></th><th>Reference</th><th>This build</th><th>Difference</th></tr>${rows.map(cell).join('')}</table>`);
    console.log(`\n${rows.filter(r => r.pass).length} of ${rows.length} views match the reference within limits. Report: tests/visual/out/compare/report.html`);
  }
} finally {
  await browser.close();
  await server.close();
}
process.exit(failed ? 1 : 0);

// Frame-cost measurement: `npm run bench` (optionally `-- --quality low --label after-x`).
//
// Add --check to fail when a view draws more than tests/visual/budget.json allows, --breakdown
// to list what the start view draws (--by-calls sorts that by draw calls).
//
// Loads the game in an installed Edge or Chrome, parks the cart at a few places and renders
// the chase-camera view at 7680 x 4320 with a blocking pixel read, so the time includes the
// GPU's work. Reports milliseconds per frame, draw calls, triangles and shader programs, and
// appends the run to tests/visual/out/bench.json so runs can be compared.
//
// Times depend on the machine: compare runs taken on the same one. Draw calls, triangles and
// programs do not, and are the numbers to hold a budget against.
import { createServer } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';

const OUT = resolve(import.meta.dirname, 'out');
const args = process.argv.slice(2);
const arg = (name, d) => { const i = args.indexOf(name); return i < 0 ? d : args[i + 1]; };
const quality = arg('--quality', 'medium');
const label = arg('--label', '');
const top = +arg('--top', '30');
// 8K by default: big enough that even a fast desktop card is limited by its pixel work, which is
// what limits an integrated GPU at 1080p. Use --size 1920x1080 to look at draw-call cost instead.
const size = arg('--size', '7680x4320').split('x').map(Number);

async function launch() {
  for (const channel of ['msedge', 'chrome']) {
    try { return await chromium.launch({ channel, headless: true, args: ['--use-angle=default', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); } catch { /* try the next browser */ }
  }
  throw new Error('No installed Edge or Chrome found.');
}

/** Runs in the game page. */
async function measureAll([W, H, byCalls]) {
  const s = window.__sim, h = window.__h, r = s.renderer, gl = r.getContext();
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const gpu = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : 'unknown';
  // Places: the start, the middle of the campus, and beside the largest building.
  const roadPts = s.data.roads.flatMap(rd => rd.pts.slice(1).map((p, i) => ({ p, dir: [p[0] - rd.pts[i][0], p[1] - rd.pts[i][1]] })))
    .filter(q => Math.hypot(q.dir[0], q.dir[1]) > 1);
  const nearest = c => roadPts.reduce((a, b) => (Math.hypot(b.p[0] - c[0], b.p[1] - c[1]) < Math.hypot(a.p[0] - c[0], a.p[1] - c[1]) ? b : a));
  const mid = [0, 0];
  for (const q of roadPts) { mid[0] += q.p[0] / roadPts.length; mid[1] += q.p[1] / roadPts.length; }
  const area = b => Math.abs(b.outer.reduce((t, p, i) => { const n = b.outer[(i + 1) % b.outer.length]; return t + p[0] * n[1] - n[0] * p[1]; }, 0));
  const big = s.data.buildings.reduce((a, b) => (area(b) > area(a) ? b : a));
  const places = { start: null, 'campus-middle': nearest(mid), 'largest-building': nearest(big.outer[0]) };

  const px = new Uint8Array(4);
  const frame = () => { r.render(s.scene, s.camera); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
  s.paused = true;
  r.setPixelRatio(1); r.setSize(W, H, false);
  s.camera.aspect = 16 / 9; s.camera.updateProjectionMatrix();
  s.freezeFoliage = 0;
  const out = {};
  let breakdown = [];
  for (const [name, q] of Object.entries(places)) {
    if (q) { const l = Math.hypot(q.dir[0], q.dir[1]); h.place(q.p, [q.dir[0] / l, q.dir[1] / l]); h.sim(1); }
    s.rig.setMode('chase');
    for (let i = 0; i < 40; i++) { s.rig.update(s.cart, 0.05, i); s.streamer.update(s.camera.position, Infinity); }
    // Let the far chunks finish streaming in, so every run measures the same loaded world.
    for (let i = 0; i < 4000; i++) {
      s.streamer.update(s.camera.position);
      (s.streamer.prepare ?? s.streamer.uploadNext).call(s.streamer, r, s.camera, s.scene);
      if (i % 10 === 9) await new Promise(res => setTimeout(res, 0));
      if (i > 40 && !s.streamer.building && !(s.streamer.preparing ?? s.streamer.uploads).length) break;
    }
    s.streamer.update(s.camera.position, 0);
    r.shadowMap.needsUpdate = true;
    out[name] = time(false);
    // The same view while the emergency beacons are mid-flash (they are on by default).
    if (name === 'start') out['start, beacons lit'] = time(true);
    if (name === 'start') breakdown = drawnBy();
  }
  /**
   * What the current view draws, by chunk level and material: each group is hidden in turn and
   * the drop in triangles and draw calls counted, so culling is accounted for.
   */
  function drawnBy() {
    const names = new Map();
    for (const [k, v] of Object.entries(s.streamer.mats)) {
      if (v && v.isMaterial) names.set(v, k);
      else if (v && typeof v === 'object' && !v.isTexture) for (const [k2, w] of Object.entries(v)) if (w && w.isMaterial) names.set(w, k + '.' + k2);
    }
    const groups = new Map();
    s.scene.traverse(o => {
      if (!(o.isMesh || o.isSprite) || !o.visible) return;
      let level = 'other';
      for (let q = o; q; q = q.parent) { const m = /^chunk \S+ (\w+)/.exec(q.name); if (m) { level = m[1]; break; } }
      const key = level + ' / ' + (names.get(o.material) ?? (o.material.name || o.material.type));
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(o);
    });
    const count = () => { r.info.reset(); frame(); return [r.info.render.calls, r.info.render.triangles]; };
    const [calls, tris] = count();
    const rows = [];
    for (const [key, list] of groups) {
      for (const o of list) o.visible = false;
      const [c, t] = count();
      for (const o of list) o.visible = true;
      if (calls - c) rows.push([key, calls - c, Math.round((tris - t) / 1000)]);
    }
    return rows.sort((x, y) => (byCalls ? y[1] - x[1] : y[2] - x[2]));
  }
  function time(beacons) {
    s.cart.lightsOn = beacons;
    s.cart.lightTime = 0.02;
    s.cart.syncVisual(0, 1);
    for (let i = 0; i < 6; i++) frame();
    // Best of five rounds of the median frame: other programs using the GPU only ever add time.
    const N = 30;
    let best = Infinity;
    for (let round = 0; round < 5; round++) {
      const times = [];
      r.info.reset();
      for (let i = 0; i < N; i++) { const t = performance.now(); frame(); times.push(performance.now() - t); }
      times.sort((a, b) => a - b);
      best = Math.min(best, times[N >> 1]);
    }
    return { ms: +best.toFixed(2), calls: Math.round(r.info.render.calls / N), ktris: Math.round(r.info.render.triangles / N / 1000) };
  }
  let lights = 0;
  s.scene.traverse(o => { if (o.isLight && o.visible) lights++; });
  return { gpu, programs: r.info.programs.length, lights, textures: r.info.memory.textures, views: out, breakdown };
}

const server = await createServer({ server: { port: 5199, strictPort: false }, logLevel: 'error' });
await server.listen();
const browser = await launch();
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await page.goto(server.resolvedUrls.local[0] + `?quality=${quality}`);
  await page.waitForFunction(() => window.__sim && window.__h && !document.getElementById('loading'), null, { timeout: 240_000 });
  const result = await page.evaluate(measureAll, [...size, args.includes("--by-calls")]);
  const { breakdown, ...summary } = result;
  const run = { label, quality, size: size.join("x"), at: new Date().toISOString(), ...summary };
  mkdirSync(OUT, { recursive: true });
  const file = resolve(OUT, 'bench.json');
  const all = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : [];
  all.push(run);
  writeFileSync(file, JSON.stringify(all, null, 1));
  console.log(`${label || '(no label)'}  quality=${quality}  ${result.gpu}`);
  console.log(`programs ${result.programs}, lights ${result.lights}, textures ${result.textures}`);
  for (const [name, v] of Object.entries(result.views)) console.log(`  ${name.padEnd(20)} ${String(v.ms).padStart(6)} ms  ${String(v.calls).padStart(4)} calls  ${String(v.ktris).padStart(5)}k tris`);
  if (args.includes('--breakdown')) {
    console.log('What the start view draws (thousands of triangles, draw calls):');
    for (const [k, calls, kt] of result.breakdown.slice(0, top)) console.log(`  ${String(kt).padStart(5)}k ${String(calls).padStart(4)}  ${k}`);
    console.log(`  total ${result.breakdown.reduce((t, r) => t + r[2], 0)}k, ${result.breakdown.reduce((t, r) => t + r[1], 0)} calls in ${result.breakdown.length} groups`);
  }
  if (args.includes('--check')) {
    const limit = JSON.parse(readFileSync(resolve(import.meta.dirname, 'budget.json'), 'utf8'))[quality];
    for (const [name, v] of Object.entries(result.views)) {
      if (v.ktris > limit.ktris || v.calls > limit.calls) { console.log(`OVER BUDGET  ${name}: ${v.ktris}k triangles (limit ${limit.ktris}k), ${v.calls} draw calls (limit ${limit.calls})`); process.exitCode = 1; }
    }
    if (!process.exitCode) console.log(`within budget (${limit.ktris}k triangles, ${limit.calls} draw calls)`);
  }
} finally {
  await browser.close();
  await server.close();
}

// Frame-drop measurement: `npm run bench:drive` (optionally `-- --quality low`).
//
// Moves the camera across the campus at 12 m/s for 25 seconds of game time, running the same
// per-frame work the game does while driving (chunk building, GPU preparation, physics streaming,
// shadow re-renders, drawing) and timing each part. A frame at 60 fps has 16.7 ms, so any
// single part that takes longer than a few milliseconds is a visible stutter.
//
// Reports the median, 95th percentile and worst frame for each part, and the slowest
// chunk-building steps by stage. Appends the run to tests/visual/out/drive.json.
import { createServer, build, preview } from 'vite';
import { chromium } from 'playwright-core';
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';

const OUT = resolve(import.meta.dirname, 'out');
const args = process.argv.slice(2);
const arg = (name, d) => { const i = args.indexOf(name); return i < 0 ? d : args[i + 1]; };
const quality = arg('--quality', 'medium');
const label = arg('--label', '');

async function launch() {
  for (const channel of ['msedge', 'chrome']) {
    try { return await chromium.launch({ channel, headless: true, args: ['--use-angle=default', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info'] }); } catch { /* try the next browser */ }
  }
  throw new Error('No installed Edge or Chrome found.');
}

/** Runs in the game page. */
async function drive([DIAG, NO_DISPOSE]) {
  if (NO_DISPOSE === 'dispose') window.__sim.streamer.dispose = b => { for (const g of Object.values(b)) g.removeFromParent(); };
  if (NO_DISPOSE === 'compile') window.__sim.renderer.compileAsync = () => Promise.resolve();
  const s = window.__sim, r = s.renderer, gl = r.getContext(), px = new Uint8Array(4);
  const V = s.camera.position.constructor;
  // Straight across the map through the start point, toward the middle of the campus and on.
  const all = s.data.roads.flatMap(rd => rd.pts);
  const mid = [all.reduce((t, p) => t + p[0], 0) / all.length, all.reduce((t, p) => t + p[1], 0) / all.length];
  const from = [s.spawn.pos.x, -s.spawn.pos.z];
  let dir = [mid[0] - from[0], mid[1] - from[1]];
  const dl = Math.hypot(dir[0], dir[1]); dir = [dir[0] / dl, dir[1] / dl];
  let sun = null;
  s.scene.traverse(o => { if (o.isDirectionalLight) sun = o; });
  const sunDir = sun.position.clone().sub(sun.target.position).normalize();
  const extent = sun.shadow.camera.right;
  s.paused = true; // the game's own frame loop stands still while this one runs
  await new Promise(res => setTimeout(res, 100));
  s.streamer.slowStep = { ms: 0, at: '' };
  s.streamer.slowByStage = {};
  const parts = { build: [], upload: [], physics: [], draw: [], frame: [] };
  let baked = new V(1e9, 0, 0), version = -1, rebakes = 0;
  const newProgs = [], firstDrawn = [];
  const prepSlow = [];
  const slow = [], seenKeys = new Set(), seenGeo = new Set();
  let freshGeo = 0;
  let lastProgs = r.info.programs.length, lastLoaded = '', lastHeap = 0;
  const FRAMES = 1500, SPEED = 12, DT = 1 / 60;
  for (let f = 0; f < FRAMES; f++) {
    const d = f * DT * SPEED;
    const p = [from[0] + dir[0] * d, from[1] + dir[1] * d];
    const y = s.terrain.heightAt(p[0], p[1]);
    const eye = new V(p[0] - dir[0] * 7, y + 3, -(p[1] - dir[1] * 7)), look = new V(p[0] + dir[0] * 10, y + 1, -(p[1] + dir[1] * 10));
    s.rig.lookFrom(eye, look);
    const t0 = performance.now();
    s.streamer.update(s.camera.position, NO_DISPOSE === 'build' ? 0 : 2);
    const t1 = performance.now();
    const front = s.streamer.preparing[0], before = front ? [...front.queue] : [];
    if (NO_DISPOSE !== 'prepare') s.streamer.prepare(r, s.camera, s.scene);
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); // so the GPU's share of preparation is counted here
    if (DIAG && performance.now() - t1 > 25) {
      const left = new Set(front ? front.queue : []);
      prepSlow.push({ frame: f, ms: Math.round(performance.now() - t1), stage: front && front.stage, drew: before.filter(m => !left.has(m)).map(m => (m.material.name || m.material.type) + (m.isInstancedMesh ? ' inst' + (m.instanceColor ? '+colour' : '') : '') + ' {' + Object.keys(m.geometry.attributes).sort().map(k => k + ':' + m.geometry.attributes[k].array.constructor.name.replace('Array', '') + (m.geometry.attributes[k].normalized ? 'n' : '')).join(',') + (m.geometry.index ? ',indexed' : '') + '}' + (m.receiveShadow ? ' rs' : '') + (m.castShadow ? ' cs' : '')) });
    }
    const t2 = performance.now();
    if (f % 15 === 0) s.physics.stream(p[0], -p[1]);
    s.physics.work();
    const t3 = performance.now();
    const focus = new V(p[0], y, -p[1]);
    let rebaked = false;
    if (version !== s.streamer.version || focus.distanceTo(baked) > extent / 3) {
      sun.position.copy(focus).addScaledVector(sunDir, 250); sun.target.position.copy(focus); sun.target.updateMatrixWorld();
      baked = focus; version = s.streamer.version; r.shadowMap.needsUpdate = true; rebakes++; rebaked = true;
    }
    // Diagnostic (outside the timed parts): what is visible for the first time this frame.
    let fresh = [];
    firstDrawn.length = 0;
    if (DIAG) {
      const shown = o => { for (let q = o; q; q = q.parent) if (!q.visible) return false; return true; };
      s.scene.traverse(o => {
        if (!o.isMesh || !shown(o)) return;
        if (!o.userData.__hook) { o.userData.__hook = true; o.onBeforeRender = () => { if (!o.userData.__drawn) { o.userData.__drawn = true; let lvl = ''; for (let q = o; q; q = q.parent) if (q.name && q.name.startsWith('chunk')) { lvl = q.name; break; } firstDrawn.push((o.material.name || o.material.type) + (o.isInstancedMesh ? ' inst x' + o.count : '') + ' [' + lvl + '] ' + Math.round((o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3)); } }; }
        const key = o.material.uuid + '|' + Object.keys(o.geometry.attributes).sort().join(',') + (o.geometry.index ? '|i' : '') + (o.isInstancedMesh ? '|inst' + (o.instanceColor ? 'c' : '') : '') + (o.receiveShadow ? '|rs' : '');
        if (!seenKeys.has(key)) { seenKeys.add(key); fresh.push((o.material.name || o.material.type) + ' ' + key.slice(37)); }
        if (!seenGeo.has(o.geometry.uuid + (o.isInstancedMesh ? o.uuid : ''))) { seenGeo.add(o.geometry.uuid + (o.isInstancedMesh ? o.uuid : '')); freshGeo++; }
      });
    }
    const t3b = performance.now();
    r.info.reset();
    r.render(s.scene, s.camera);
    const t3c = performance.now();
    gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
    const t4 = performance.now();
    const heap = performance.memory ? performance.memory.usedJSHeapSize : 0;
    if (r.info.programs.length > lastProgs) newProgs.push({ frame: f, programs: r.info.programs.slice(lastProgs).map(q => q.name + ' ' + q.cacheKey.length + ' ' + q.cacheKey.slice(0, 60).replace(/\s+/g, ' ')) });
    const progs = r.info.programs.length, loaded = s.streamer.stats.loaded + ':' + s.streamer.version;
    if (t4 - t3b > 12) slow.push({ frame: f, ms: +(t4 - t0).toFixed(0), build: +(t1 - t0).toFixed(0), upload: +(t2 - t1).toFixed(0), draw: +(t4 - t3b).toFixed(0), drawJs: +(t3c - t3b).toFixed(0), preparing: s.streamer.preparing.map(q => q.key + ':' + q.stage + ':' + q.queue.length).join(' '), firstDrawn: f > 3 ? firstDrawn.slice(0, 12) : [], firstDrawnCount: firstDrawn.length, shadow: rebaked, newPrograms: progs - lastProgs, chunkChange: loaded !== lastLoaded, heapMB: Math.round(heap / 1048576), heapChangeMB: Math.round((heap - lastHeap) / 1048576) });
    lastHeap = heap;
    lastProgs = progs; lastLoaded = loaded;
    parts.build.push(t1 - t0); parts.upload.push(t2 - t1); parts.physics.push(t3 - t2); parts.draw.push(t4 - t3b); freshGeo = 0; parts.frame.push(t4 - t0);
    // Let the browser breathe now and then (shader compiles finish between tasks).
    if (f % 30 === 29) await new Promise(res => setTimeout(res, 0));
  }
  s.paused = false;
  const stat = a => { const b = [...a].sort((x, y) => x - y); return { median: +b[b.length >> 1].toFixed(1), p95: +b[Math.floor(b.length * 0.95)].toFixed(1), worst: +b[b.length - 1].toFixed(1), over8: a.filter(v => v > 8).length, over16: a.filter(v => v > 16.7).length }; };
  return {
    metres: Math.round(FRAMES * DT * SPEED), rebakes, programs: r.info.programs.length,
    parts: Object.fromEntries(Object.entries(parts).map(([k, v]) => [k, stat(v)])),
    slow: slow.sort((a, b) => b.ms - a.ms).slice(0, 14),
    newProgs,
    prepSlow,
    slowestStep: s.streamer.slowStep, slowStages: s.streamer.slowByStage, chunks: s.streamer.stats,
  };
}

// --prod: measure the production build (what players get) rather than the dev server.
const prod = args.includes('--prod');
let server;
if (prod) {
  await build({ logLevel: 'error' });
  server = await preview({ preview: { port: 5196, strictPort: false }, logLevel: 'error' });
} else {
  server = await createServer({ server: { port: 5196, strictPort: false }, logLevel: 'error' });
  await server.listen();
}
const browser = await launch();
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  page.on('pageerror', e => console.log('page error:', String(e)));
  await page.goto(server.resolvedUrls.local[0] + `?quality=${quality}`);
  await page.waitForFunction(() => window.__sim && !document.getElementById('loading'), null, { timeout: 240_000 });
  const result = await page.evaluate(drive, [args.includes('--slow'), arg('--without', '')]);
  mkdirSync(OUT, { recursive: true });
  const file = resolve(OUT, 'drive.json');
  const runs = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : [];
  runs.push({ label, quality, at: new Date().toISOString(), ...result });
  writeFileSync(file, JSON.stringify(runs, null, 1));
  console.log(`${label || '(no label)'}  quality=${quality}  ${result.metres} m driven, ${result.rebakes} shadow re-renders, ${result.programs} shader programs`);
  console.log('  part        median     95%   worst   frames over 8 ms / over 16.7 ms');
  for (const [k, v] of Object.entries(result.parts)) console.log(`  ${k.padEnd(9)} ${String(v.median).padStart(7)} ${String(v.p95).padStart(7)} ${String(v.worst).padStart(7)}   ${v.over8} / ${v.over16}`);
  console.log(`  slowest build step: ${result.slowestStep.ms.toFixed(1)} ms (${result.slowestStep.at}); steps over 8 ms by stage: ${JSON.stringify(result.slowStages)}`);
  if (args.includes('--check')) {
    const limit = JSON.parse(readFileSync(resolve(import.meta.dirname, 'budget.json'), 'utf8')).drive;
    for (const [k, ms] of Object.entries(limit)) {
      if (result.parts[k].worst > ms) { console.log(`OVER BUDGET  ${k}: worst frame ${result.parts[k].worst} ms (limit ${ms} ms)`); process.exitCode = 1; }
    }
    if (!process.exitCode) console.log('within budget: no part of any frame over its limit');
  }
  if (args.includes('--slow')) for (const f of result.prepSlow) console.log('    slow preparation', JSON.stringify(f));
  if (args.includes('--slow')) for (const f of result.newProgs) console.log('    new programs', JSON.stringify(f));
  if (args.includes('--slow')) for (const f of result.slow) console.log('   ', JSON.stringify(f));
} finally {
  await browser.close();
  await (prod ? server.httpServer.close() : server.close());
}

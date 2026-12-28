// Road and walk fault report: `node scripts/paving-faults.ts [label]`.
//
// Loads the map with the same corrections the game makes, then lists the places where roads and
// walks look unfinished. Counts per kind and area go to the console; every fault, with its map
// position, goes to data/verification/paving-faults.json. Run it after each paving change: the
// counts should only go down. See .plans/road-and-sidewalk-remodel-spec.md.
import { readFile, writeFile } from 'node:fs/promises';
import { DRIVABLE, loadCampus, PATHS, type Pt, type Road } from '../src/world/campusData.ts';
import { distToPolyline, distToRing, lineLookup, pointInRing, polygonLookup } from '../src/world/spatial.ts';

// The game fetches its data over HTTP; here the same loader reads the files.
globalThis.fetch = (async (f: string) => new Response(await readFile(f, 'utf8'))) as typeof fetch;
const c = await loadCampus('public/data/', process.argv[2] !== 'raw');

const drive = c.roads.filter(r => DRIVABLE.has(r.cls));
// What the game draws as walk surface (crossings are drawn as painted bars only).
// With the finished paving (public/data/paving.json) those are its strips; `raw` as the first argument judges the map alone.
const walks = c.walks ? c.walks.map((w, i) => ({ ...w, id: -1 - i }) as unknown as Road) : c.roads.filter(r => PATHS.has(r.cls) && r.cls !== 'steps' && r.fw !== 'crossing' && r.fw !== 'access_aisle');
const crossings = c.roads.filter(r => PATHS.has(r.cls) && r.fw === 'crossing');
const asLine = (r: Road) => ({ pts: r.pts, hw: r.w / 2 });
const onRoad = lineLookup(drive.map(asLine));
const onWalk = lineLookup(walks.map(asLine));
const paved = c.areas.filter(a => !['grass', 'park', 'water', 'pool'].includes(a.kind) && a.outer.length > 2);
const inPaved = polygonLookup(paved.map(a => a.outer));
const onMall = lineLookup(c.roads.filter(r => r.promenade).map(asLine));
const inBuilding = polygonLookup(c.buildings.map(b => b.outer));
const length = (pts: Pt[]) => pts.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);

interface Fault { kind: string; at: Pt; size: number; way?: number; note?: string; area?: string }
const faults: Fault[] = [];

/** Points every `step` metres along a line. */
function sample(pts: Pt[], step: number): Pt[] {
  const out: Pt[] = [];
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / step));
    for (let k = i === 1 ? 0 : 1; k <= n; k++) out.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]);
  }
  return out;
}

// 1. Loose ends: a walk end that touches no other surface, so its round tip shows on the grass.
for (const r of walks) for (const p of [r.pts[0], r.pts[r.pts.length - 1]]) {
  if (onRoad(p, 0.3) || onMall(p, 0.5) || inPaved(p) || inBuilding(p)) continue;
  let walk = Infinity, road = Infinity, wall = Infinity, area = Infinity;
  for (const o of walks) if (o !== r) walk = Math.min(walk, distToPolyline(p, o.pts) - o.w / 2);
  if (walk <= 0.1) continue;
  if (c.steps.some(s => distToPolyline(p, s.pts) < 1)) continue;
  for (const b of c.buildings) wall = Math.min(wall, distToRing(p, b.outer));
  if (wall < 1.5) continue;
  for (const a of paved) area = Math.min(area, distToRing(p, a.outer));
  if (area < 0.5) continue;
  for (const o of drive) road = Math.min(road, distToPolyline(p, o.pts) - o.w / 2);
  const gap = Math.min(walk, road, wall, area), to = gap === road ? 'road' : gap === walk ? 'walk' : gap === wall ? 'building' : 'paving';
  // Pieces the game already hides (see isStub in src/world/context.ts) are counted apart.
  const hidden = !c.walks && length(r.pts) < 9 && !c.roads.some(o => o !== r && o.pts.some(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < 0.5));
  const atCrossing = crossings.some(o => distToPolyline(p, o.pts) < 0.5);
  faults.push({ kind: hidden ? 'short loose piece (hidden in game)' : atCrossing ? 'walk stops short of curb at a crossing' : gap <= 6 ? 'loose end, something within 6 m' : 'loose end, nothing near', at: p, size: gap, way: r.id, note: `${gap.toFixed(1)} m to ${to}` });
}

// 2. Crossings whose part behind the curb is left as grass.
for (const r of crossings) {
  let run: Pt[] = [];
  const flush = () => { if (run.length > 1 && length(run) >= 0.5) faults.push({ kind: 'grass gap between walk and curb', at: run[run.length >> 1], size: length(run), way: r.id }); run = []; };
  for (const p of sample(r.pts, 0.25)) if (onRoad(p) || onWalk(p) || inPaved(p) || inBuilding(p)) flush(); else run.push(p);
  flush();
}

// 3. Walks that lie on a road: the game cuts them there and rounds off both cut ends.
for (const r of walks) {
  let run: Pt[] = [];
  const flush = () => { if (run.length > 1 && length(run) >= 1) faults.push({ kind: 'walk drawn into a road', at: run[run.length >> 1], size: length(run), way: r.id }); run = []; };
  for (const p of sample(r.pts, 0.25)) if (onRoad(p, -0.6)) run.push(p); else flush();
  flush();
}

// 4. Curbs that run across a road surface.
for (const line of c.curbs) {
  let run: Pt[] = [];
  const flush = () => { if (run.length > 1 && length(run) >= 0.5) faults.push({ kind: 'curb across a road', at: run[run.length >> 1], size: length(run) }); run = []; };
  for (const p of sample(line, 0.25)) if (onRoad(p, -0.3)) run.push(p); else flush();
  flush();
}

// 5. Slivers: small patches of ground closed in by road or paving, found on a 0.5 m raster.
{
  const S = 0.5, pts = drive.flatMap(r => r.pts);
  const x0 = Math.min(...pts.map(p => p[0])) - 10, y0 = Math.min(...pts.map(p => p[1])) - 10;
  const W = Math.ceil((Math.max(...pts.map(p => p[0])) + 10 - x0) / S), H = Math.ceil((Math.max(...pts.map(p => p[1])) + 10 - y0) / S);
  const g = new Uint8Array(W * H); // 1 road, 2 other surface
  const put = (bx0: number, by0: number, bx1: number, by1: number, v: number, inside: (p: Pt) => boolean) => {
    for (let j = Math.max(0, Math.floor((by0 - y0) / S)); j <= Math.min(H - 1, Math.floor((by1 - y0) / S)); j++)
      for (let i = Math.max(0, Math.floor((bx0 - x0) / S)); i <= Math.min(W - 1, Math.floor((bx1 - x0) / S)); i++)
        if (!g[j * W + i] && inside([x0 + (i + 0.5) * S, y0 + (j + 0.5) * S])) g[j * W + i] = v;
  };
  for (const r of drive) for (let k = 1; k < r.pts.length; k++) {
    const a = r.pts[k - 1], b = r.pts[k], h = r.w / 2;
    put(Math.min(a[0], b[0]) - h, Math.min(a[1], b[1]) - h, Math.max(a[0], b[0]) + h, Math.max(a[1], b[1]) + h, 1, p => distToPolyline(p, [a, b]) <= h);
  }
  // A patch that has a mapped island, median, walk or building in it is there on purpose.
  const fill = (ring: Pt[], v: number) => put(Math.min(...ring.map(p => p[0])), Math.min(...ring.map(p => p[1])), Math.max(...ring.map(p => p[0])), Math.max(...ring.map(p => p[1])), v, p => pointInRing(p, ring));
  for (const a of paved) fill(a.outer, a.kind === 'roadfill' || a.kind === 'parking' ? 1 : 2);
  const onMedian = lineLookup(c.medians.map(m => ({ pts: m.pts, hw: m.w / 2 })));
  const seen = new Uint8Array(W * H);
  for (let s = 0; s < g.length; s++) {
    if (g[s] || seen[s]) continue;
    const cells = [s]; seen[s] = 1;
    let deliberate = false;
    for (let q = 0; q < cells.length; q++) {
      const k = cells[q], i = k % W, j = (k - i) / W, p: Pt = [x0 + (i + 0.5) * S, y0 + (j + 0.5) * S];
      if (i === 0 || j === 0 || i === W - 1 || j === H - 1) { deliberate = true; continue; }
      if (cells.length < 400 && (onMedian(p) || onWalk(p) || inBuilding(p))) deliberate = true;
      for (const n of [k - 1, k + 1, k - W, k + W]) { if (g[n] === 2) deliberate = true; if (!g[n] && !seen[n]) { seen[n] = 1; cells.push(n); } }
    }
    const size = cells.length * S * S;
    if (deliberate || size > 40 || size < 0.5) continue;
    const m = cells[cells.length >> 1], i = m % W;
    faults.push({ kind: 'grass sliver inside roads', at: [x0 + (i + 0.5) * S, y0 + ((m - i) / W + 0.5) * S], size });
  }
}

// 6. Road junctions still built from overlapping strips (three or more road arms at one point).
{
  const arms = new Map<string, { p: Pt; n: number }>();
  for (const r of drive) if (r.svc !== 'parking_aisle' && r.svc !== 'driveway') r.pts.forEach((p, i) => {
    const k = `${Math.round(p[0] * 10)},${Math.round(p[1] * 10)}`, e = arms.get(k) ?? { p, n: 0 };
    e.n += i === 0 || i === r.pts.length - 1 ? 1 : 2;
    arms.set(k, e);
  });
  for (const { p, n } of arms.values()) if (n >= 3) faults.push({ kind: 'junction without shaped corners', at: p, size: n });
}

// Working areas, in the order they are remodelled by hand.
const start = c.buildings.find(b => b.name === '11')!.outer[0];
const b = c.boundary as unknown;
const rings: Pt[][] = (Array.isArray(b) ? (typeof (b as number[][])[0]?.[0] === 'number' ? [b] : b) : []) as Pt[][];
const main = lineLookup(drive.filter(r => /Loop Road|Rutford|Roundabout|Drive H/.test(r.name ?? '')).map(r => ({ pts: r.pts, hw: r.w / 2 })));
const core = ['Eugene McDermott Library', 'Student Union', 'Founders Building', 'Cecil H. Green Hall', 'Lloyd V. Berkner Hall'].flatMap(n => c.buildings.filter(x => x.name === n).map(x => x.outer[0]));
for (const f of faults) {
  f.area = Math.hypot(f.at[0] - start[0], f.at[1] - start[1]) < 200 ? '1 start area'
    : main(f.at, 3) ? '2 main roads'
      : core.some(p => Math.hypot(f.at[0] - p[0], f.at[1] - p[1]) < 130) ? '3 campus core'
        : rings.length && !rings.some(r => pointInRing(f.at, r)) ? '5 off campus' : '4 rest of campus';
  f.at = f.at.map(v => Math.round(v * 10) / 10) as Pt;
  f.size = Math.round(f.size * 10) / 10;
}

const kinds = [...new Set(faults.map(f => f.kind))], areas = [...new Set(faults.map(f => f.area!))].sort();
const table = Object.fromEntries(kinds.map(k => [k, Object.fromEntries([...areas.map(a => [a, faults.filter(f => f.kind === k && f.area === a).length]), ['total', faults.filter(f => f.kind === k).length]])]));
console.log(`walks drawn ${walks.length}, roads ${drive.length}, crossings ${crossings.length}, boundary rings ${rings.length}`);
console.table(table);
await writeFile('data/verification/paving-faults.json', JSON.stringify({ label: process.argv[2] ?? '', counts: table, faults }, null, 1));

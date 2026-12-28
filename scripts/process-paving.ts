// Finishes the walks and curbs ahead of time: `node scripts/process-paving.ts`.
//
// Reads the map as the game corrects it (loadCampus without the finished paving) and writes
// public/data/paving.json, which the game then draws instead of working from raw map lines:
//  1. sidewalks that stray onto a road they run along are moved to just behind its curb;
//  2. loose ends are joined to a road or walk within 6 m and roughly ahead, or trimmed back
//     to the last junction when no more than 25 m would go (the reason for each is in data/verification/walk-ends.json);
//  3. crossings get pavement from the walk to the curb;
//  4. every walk is cut exactly along the road's edge, and round joins stay only where two
//     walks meet at an angle; grass left between a walk's end and a rounded corner is paved (paving-gaps.ts);
//  5. roads, bays and lots get one common outline (pavement-outline.ts): its corners are rounded, slivers
//     are paved, and curbs run along it; they drop where a walk meets the road.
// Run it after process-osm, or after changing sceneEdits.ts or data/paving-edits.json.
// See .plans/road-and-sidewalk-remodel-spec.md.
import { readFile, writeFile } from 'node:fs/promises';
import { DRIVABLE, loadCampus, PATHS, type Paving, type Pt, type Road, type WalkStrip } from '../src/world/campusData.ts';
import { isCurbed, simplify } from '../src/world/curbs.ts';
import { distToPolyline, distToRing, distToSegment, lineLookup, pointInRing, polygonLookup } from '../src/world/spatial.ts';
import { round, trace, type Shape } from './pavement-outline.ts';
import { leftoverGrass } from './paving-gaps.ts';
import { ribbonEdges } from '../src/world/geometry.ts';

globalThis.fetch = (async (f: string) => new Response(await readFile(f, 'utf8'))) as typeof fetch;
const c = await loadCampus('public/data/', false);
const raw = new Map(c.roads.map(r => [r.id, JSON.stringify(r.pts)]));

/** Hand corrections: { id, change: 'remove' | 'keep' | 'points' | 'add' | 'narrow', pts?, source, date, verified }; `add` is a walk
 *  the map lacks, `narrow` draws the way `w` wide between the two `pts`, keeping its edge on the road's side. */
interface Edit { id: number; change: 'remove' | 'keep' | 'points' | 'add' | 'narrow'; pts?: Pt[]; cls?: string; fw?: string; w?: number; source: string; date: string; verified: boolean }
const edits: Edit[] = JSON.parse(await readFile('data/paving-edits.json', 'utf8'));
const removed = new Set(edits.filter(e => e.change === 'remove').map(e => e.id)), keep = new Set(edits.filter(e => e.change === 'keep').map(e => e.id));
for (const e of edits) if (e.change === 'points') c.roads.find(r => r.id === e.id)!.pts = e.pts!;
for (const e of edits) if (e.change === 'add') c.roads.push({ id: e.id, cls: e.cls!, fw: e.fw, w: e.w!, pts: e.pts! } as Road);
/** Walk ends looked up in the photo by hand (`node scripts/aerial.ts ends <folder>`); the log below repeats what was found. */
const checks: { way: number; at: Pt; verdict: string }[] = JSON.parse(await readFile('data/verification/walk-end-checks.json', 'utf8'));

const JOIN = 6, LONG = 25, ANGLE = 30 * Math.PI / 180;
const r2 = (p: Pt): Pt => [Math.round(p[0] * 100) / 100, Math.round(p[1] * 100) / 100];
const len = (pts: Pt[]) => pts.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
const key = (p: Pt) => `${Math.round(p[0] * 20)},${Math.round(p[1] * 20)}`;
const unit = (a: Pt, b: Pt): Pt => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
const step = (p: Pt, d: Pt, t: number): Pt => [p[0] + d[0] * t, p[1] + d[1] * t];

const drive = c.roads.filter(r => DRIVABLE.has(r.cls));
const plain = (r: Road) => PATHS.has(r.cls) && r.cls !== 'steps' && r.fw !== 'access_aisle' && !r.promenade;
// The hatched aisle beside an accessible stall is paint on the lot, but mappers often start it at the walk it
// serves: the part between that walk and the pavement is sidewalk.
const walkPoints = new Set(c.roads.filter(plain).flatMap(r => r.pts.map(key)));
const aisles = new Set(c.roads.filter(r => PATHS.has(r.cls) && r.fw === 'access_aisle' && len(r.pts) < 15 && [r.pts[0], r.pts[r.pts.length - 1]].some(p => walkPoints.has(key(p)))).map(r => r.id));
const isWalk = (r: Road) => plain(r) || aisles.has(r.id);
const onRoad = lineLookup(drive.map(r => ({ pts: r.pts, hw: r.w / 2 })));
const inFill = polygonLookup(c.areas.filter(a => a.kind === 'roadfill').map(a => a.outer));
let inPatch = (_: Pt) => false;
const road = (p: Pt) => onRoad(p) || inFill(p) || inBay(p) || inPatch(p);
const paved = c.areas.filter(a => ['plaza', 'parking', 'apron', 'brick', 'pitch', 'track', 'construction', 'roadfill'].includes(a.kind) && a.outer.length > 2);
const inPaved = polygonLookup(paved.map(a => a.outer));
const inBuilding = polygonLookup(c.buildings.map(b => b.outer));
const inWater = polygonLookup(c.areas.filter(a => a.kind === 'water' || a.kind === 'pool').map(a => a.outer));
const onMedian = lineLookup(c.medians.map(m => ({ pts: m.pts, hw: m.w / 2 })));
const onBarrier = lineLookup(c.barriers.filter(b => b.kind !== 'gate').map(b => ({ pts: b.pts, hw: 0.1 })));

// ---------------------------------------------------------------- 0. parking bays beside roads

// Stretches read from the aerial (find-bays.ts) and checked by eye: a paved strip 5.5 m deep along the road.
// Walks end at its back edge and curbs open along it, as at any road.
// It reaches `UNDER` metres below the road's edge, so no ground shows between them where the road bends.
// Every bay is a whole number of stalls, three at least, with square ends and rounded back corners.
const DEPTH = 5.5, STALL = 2.75, UNDER = 0.6, FEWEST = 3;
const nudged: Record<string, Pt> = {};
const bayRings: Pt[][] = [], stalls: [number, number, number][] = [];
{
  /** `auto`: not read from the photo but assumed along a mapped parking aisle that has no mapped lot (housing and service yards). */
  interface Bay { road: number; side: 1 | -1; from: number; to: number; ok: boolean; auto?: boolean }
  const nearHousing = c.buildings.filter(b => ['apartments', 'dormitory'].includes(b.kind) || /Police|Safety and Grounds|Service Building|Facilities/.test(b.name ?? '')).map(b => b.outer.reduce((s, p) => [s[0] + p[0] / b.outer.length, s[1] + p[1] / b.outer.length] as Pt, [0, 0] as Pt));
  const inLot = polygonLookup(c.areas.filter(a => a.kind === 'parking').map(a => a.outer));
  const onPath = lineLookup(c.roads.filter(r => PATHS.has(r.cls)).map(r => ({ pts: r.pts, hw: r.w / 2 })));
  const assumed: Bay[] = c.roads.filter(r => r.svc === 'parking_aisle').flatMap(r => ([1, -1] as const).map(side => ({ road: r.id, side, from: 0, to: len(r.pts), ok: true, auto: true })));
  const list = [...(JSON.parse(await readFile('data/parking-bays.json', 'utf8')) as Bay[]).filter(b => b.ok), ...assumed].sort((a, b) => a.road - b.road || a.side - b.side || a.from - b.from);
  // Stretches less than three stalls apart are one bay: the photo shows shade or dark cars there, not grass.
  const merged: Bay[] = [];
  for (const b of list) { const m = merged[merged.length - 1]; if (m && m.road === b.road && m.side === b.side && b.from <= m.to + 3 * STALL) (m.to = Math.max(m.to, b.to), m.auto &&= b.auto); else merged.push({ ...b }); }
  const building = polygonLookup(c.buildings.map(b => b.outer)), walkLine = lineLookup(c.roads.filter(r => PATHS.has(r.cls)).map(r => ({ pts: r.pts, hw: 0.6 })));
  const taken: { p: Pt; yaw: number }[] = [];
  for (const b of merged) {
    const r = c.roads.find(o => o.id === b.road);
    if (!r) continue;
    const others = c.roads.filter(o => DRIVABLE.has(o.cls) && o !== r && o.pts.some(p => distToPolyline(p, r.pts) < 40) || (DRIVABLE.has(o.cls) && o !== r && r.pts.some(p => distToPolyline(p, o.pts) < 40)));
    /** Road centre and direction at a distance along the way. */
    const at = (d: number) => { let d0 = 0; for (let i = 1; i < r.pts.length; i++) { const a = r.pts[i - 1], e = r.pts[i], l = Math.hypot(e[0] - a[0], e[1] - a[1]); if (d <= d0 + l || i === r.pts.length - 1) { const t = Math.min(l, d - d0) / (l || 1), u = unit(a, e); return { p: [a[0] + (e[0] - a[0]) * t, a[1] + (e[1] - a[1]) * t] as Pt, n: [-u[1] * b.side, u[0] * b.side] as Pt }; } d0 += l; } throw new Error('empty way'); };
    // Clear of buildings, of the road's own bends, of roads alongside, and well clear of roads that cross.
    const free = (d: number) => {
      const { p, n } = at(d);
      return [0.8, 2.75, 5.2].every(o => {
        const q = step(p, n, r.w / 2 + o);
        if (b.auto && (inLot(q) || inWater(q) || bayRings.some(ring => pointInRing(q, ring)) || !nearHousing.some(h => Math.hypot(h[0] - q[0], h[1] - q[1]) < 80))) return false;
        if (building(q) || distToPolyline(q, r.pts) < r.w / 2 + o - 0.4) return false;
        return others.every(x => {
          const far = distToPolyline(q, x.pts) - x.w / 2;
          if (far >= 2.5) return true;
          let best = Infinity, along = 1;
          for (let i = 1; i < x.pts.length; i++) { const g = distToSegment(q, x.pts[i - 1], x.pts[i]); if (g < best) { best = g; const u = unit(x.pts[i - 1], x.pts[i]); along = Math.abs(u[0] * n[1] - u[1] * n[0]); } }
          return far >= (along > 0.85 ? 0.1 : 2.5);
        });
      });
    };
    let run: number[] = [];
    const flush = () => {
      const all = run; run = [];
      if (all.length < 4) return;
      const deep = (d: number, o: number) => { const { p, n } = at(d); return step(p, n, r.w / 2 + o); };
      let total = 0;
      const mid = all.map((d, i) => { const q = deep(d, 2.75); if (i) { const o = deep(all[i - 1], 2.75); total += Math.hypot(q[0] - o[0], q[1] - o[1]); } return { d, s: total }; });
      const count = Math.floor((total + 0.6) / STALL);
      if (count < FEWEST) return;
      /** Distance along the road for a distance along the bay's middle line, from its first stall line. */
      const start = (total - count * STALL) / 2;
      const road = (s: number) => { const v = start + s, i = mid.findIndex(m => m.s >= v); return v <= 0 ? mid[0].d + v : i < 0 ? mid[mid.length - 1].d + v - total : mid[i - 1].d + (mid[i].d - mid[i - 1].d) * (v - mid[i - 1].s) / (mid[i].s - mid[i - 1].s); };
      const from = road(-0.15), to = road(count * STALL + 0.15), ds: number[] = [from];
      for (let d = Math.ceil(from * 2) / 2; d < to; d += 0.5) if (d > from + 0.1 && d < to - 0.1) ds.push(d);
      ds.push(to);
      const front = simplify(ds.map(d => deep(d, -UNDER)), 0.05), back = simplify(ds.map(d => deep(d, DEPTH)), 0.05);
      // Back corners: a 1 m curve.
      const bend = (corner: Pt, a: Pt, b: Pt): Pt[] => { const A = step(corner, unit(corner, a), 1), B = step(corner, unit(corner, b), 1); return [0, 0.33, 0.67, 1].map(t => [A[0] * (1 - t) ** 2 + corner[0] * 2 * t * (1 - t) + B[0] * t * t, A[1] * (1 - t) ** 2 + corner[1] * 2 * t * (1 - t) + B[1] * t * t]); };
      const last = back.length - 1;
      bayRings.push([...front, ...bend(back[last], front[front.length - 1], back[last - 1]), ...back.slice(1, -1).reverse(), ...bend(back[0], back[1], front[0])]);
      for (let k = 0; k < count; k++) {
        const { p, n } = at(road((k + 0.5) * STALL)), q = step(p, n, r.w / 2 + 2.75), yaw = Math.atan2(n[1], n[0]);
        // Where a walk comes out, the stall is left free.
        if (walkLine(step(q, n, 2.4), 0.5) || walkLine(q, 0.5)) continue;
        if (taken.some(o => Math.hypot(o.p[0] - q[0], o.p[1] - q[1]) < (Math.abs(Math.sin(o.yaw - yaw)) < 0.35 ? 2.4 : 4.4) && Math.abs((o.p[0] - q[0]) * n[0] + (o.p[1] - q[1]) * n[1]) < 5.2)) continue;
        taken.push({ p: q, yaw }); stalls.push([q[0], q[1], yaw]);
      }
      // Trees, racks and other small things mapped inside the bay (positions are good to a metre or two) stand behind it.
      for (const list of [c.treeList, c.bikeRacks, c.lamps, c.benches, c.bins] as Pt[][]) for (const t of list) {
        const ring = bayRings[bayRings.length - 1];
        if (!pointInRing([t[0], t[1]], ring)) continue;
        let near = ds[0]; for (const d of ds) if (Math.hypot(deep(d, 2.75)[0] - t[0], deep(d, 2.75)[1] - t[1]) < Math.hypot(deep(near, 2.75)[0] - t[0], deep(near, 2.75)[1] - t[1])) near = d;
        nudged[`${t[0]},${t[1]}`] = r2(deep(near, DEPTH + 1.2));
      }
    };
    // An assumed bay may be crossed by a walk but not lie on one that runs along it.
    const beside = (d: number) => [2.75, 5.2].some(o => [-3, 0, 3].every(k => { const { p, n } = at(Math.max(0, d + k)); return onPath(step(p, n, r.w / 2 + o), 0.2); }));
    // A sharp bend ends the bay; the next one starts behind it.
    for (let d = b.from; d <= b.to; d += 0.5) {
      const u = at(Math.max(0, d - 1.5)).n, v = at(d + 1.5).n;
      if (free(d) && u[0] * v[0] + u[1] * v[1] > 0.9 && !(b.auto && beside(d))) run.push(d); else flush();
    }
    flush();
  }
}
const inBay = polygonLookup(bayRings);

// ---------------------------------------------------------------- 1. sidewalks off the road

let moved = 0;
{
  // A corner shared by several ways moves once, for all of them, so junctions stay joined.
  const shift = new Map<string, Pt>();
  const walks = c.roads.filter(r => isWalk(r) && r.fw !== 'crossing');
  const fixed = new Set(c.roads.filter(r => DRIVABLE.has(r.cls)).flatMap(r => r.pts.map(key)));
  for (const r of walks) r.pts.forEach((p, i) => {
    if (fixed.has(key(p)) || shift.has(key(p)) || !onRoad(p, r.w / 2 + 0.2)) return;
    const d = unit(r.pts[Math.max(0, i - 1)], r.pts[Math.min(r.pts.length - 1, i + 1)]);
    let need = 0, dir: Pt = [0, 0];
    for (const o of drive) for (let k = 1; k < o.pts.length; k++) {
      const a = o.pts[k - 1], b = o.pts[k], u = unit(a, b);
      const s = distToSegment(p, a, b), t = (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1];
      const want = o.w / 2 + 0.25 + r.w / 2;
      if (s >= want || t < 0 || t > Math.hypot(b[0] - a[0], b[1] - a[1])) continue;
      if (Math.abs(d[0] * u[0] + d[1] * u[1]) < 0.94) continue; // crosses the road rather than running along it
      const side = Math.sign((p[1] - a[1]) * u[0] - (p[0] - a[0]) * u[1]) || 1;
      if (want - s > need) { need = want - s; dir = [-u[1] * side, u[0] * side]; }
    }
    if (need > 0.05 && need < 3) { const q = step(p, dir, need); if (!onRoad(q, -0.1) && !inBuilding(q)) shift.set(key(p), q); }
  });
  for (const r of c.roads) if (PATHS.has(r.cls)) r.pts = r.pts.map(p => shift.get(key(p)) ?? p);
  for (const s of c.steps) s.pts = s.pts.map(p => shift.get(key(p)) ?? p);
  moved = shift.size;
}

// ---------------------------------------------------------------- 2. loose ends

const log: { way: number; at: Pt; action: string; verified: boolean }[] = [];
const live = () => c.roads.filter(r => isWalk(r) && !removed.has(r.id));
/** Where a way end lands: null when it touches nothing. */
function landing(r: Road, p: Pt): string | null {
  if (key(r.pts[0]) === key(r.pts[r.pts.length - 1])) return 'walk'; // a loop closes on itself
  if (onRoad(p, 0.3) || inBay(p)) return 'road';
  if (inPaved(p) || paved.some(a => distToRing(p, a.outer) < 0.5)) return 'paving';
  if (inBuilding(p) || c.buildings.some(b => distToRing(p, b.outer) < 1.5)) return 'building';
  if (c.steps.some(s => distToPolyline(p, s.pts) < 1)) return 'steps';
  if (c.roads.some(o => o !== r && !removed.has(o.id) && PATHS.has(o.cls) && distToPolyline(p, o.pts) - (o.pts.some(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < 0.3) ? 0.3 : o.w / 2) < 0.1)) return 'walk';
  return null;
}
/** Nearest road edge or walk within reach, roughly ahead of the end, with nothing in the way. */
function ahead(r: Road, p: Pt, d: Pt): { at: Pt; what: 'road' | 'walk'; far: number } | null {
  let best: { at: Pt; what: 'road' | 'walk'; far: number } | null = null;
  const others = c.roads.filter(o => o !== r && isWalk(o) && !removed.has(o.id) && distToPolyline(p, o.pts) < JOIN + o.w);
  for (const turn of [0, 0.25, -0.25, 0.5, -0.5, 0.75, -0.75, 1, -1]) {
    const a = turn * ANGLE, u: Pt = [d[0] * Math.cos(a) - d[1] * Math.sin(a), d[0] * Math.sin(a) + d[1] * Math.cos(a)];
    for (let t = 0.1; t <= JOIN + 1; t += 0.1) {
      const q = step(p, u, t);
      if (inBuilding(q) || inWater(q) || onBarrier(q)) break;
      const hit = onRoad(q) || inBay(q) ? 'road' : others.some(o => distToPolyline(q, o.pts) < 0.12) ? 'walk' : null;
      if (!hit) continue;
      // A turn costs a little, so the straightest join wins when several are about as short.
      const far = t * (1 + 0.15 * Math.abs(turn));
      if (!best || far < best.far) best = { at: q, what: hit, far };
      break;
    }
  }
  return best;
}
for (let round = 0; round < 6; round++) {
  let changed = 0;
  for (const r of live()) {
    if (keep.has(r.id)) continue;
    for (const end of [0, 1]) {
      const pts = end ? r.pts : [...r.pts].reverse(), p = pts[pts.length - 1];
      if (landing(r, p)) continue;
      // Direction over the last metre and a half, so a kink in the final point does not mislead.
      let k = pts.length - 2; while (k > 0 && Math.hypot(pts[k][0] - p[0], pts[k][1] - p[1]) < 1.5) k--;
      const hit = ahead(r, p, unit(pts[k], p));
      if (hit) {
        const next = [...pts, hit.at];
        r.pts = end ? next : next.reverse();
        log.push({ way: r.id, at: p, action: `joined to a ${hit.what} ${hit.far.toFixed(1)} m ahead`, verified: false });
        changed++;
        continue;
      }
      if (r.fw === 'crossing') continue; // a crossing may be joined up, never cut back
      // Back to the last point where another walk, road or paving meets this one.
      let j = pts.length - 2;
      while (j >= 0 && !(road(pts[j]) || inPaved(pts[j]) || c.roads.some(o => o !== r && !removed.has(o.id) && PATHS.has(o.cls) && o.pts.some(q => Math.hypot(q[0] - pts[j][0], q[1] - pts[j][1]) < 0.3)))) j--;
      // A long walk that ends in the open is a real path (a trail, or the edge of the mapped area), not a
      // drawing slip: it stays, with a square end, unless a hand correction says otherwise.
      if (len(pts.slice(Math.max(0, j))) > LONG) { keep.add(r.id); log.push({ way: r.id, at: p, action: `kept, square end (${len(pts.slice(Math.max(0, j))).toFixed(0)} m past the last junction)`, verified: false }); break; }
      if (j < 1) { removed.add(r.id); log.push({ way: r.id, at: p, action: `removed (${len(pts).toFixed(0)} m, leads nowhere)`, verified: false }); changed++; break; }
      const cut = pts.slice(0, j + 1);
      log.push({ way: r.id, at: p, action: `trimmed by ${(len(pts) - len(cut)).toFixed(1)} m to the last junction`, verified: false });
      r.pts = end ? cut : cut.reverse();
      changed++;
    }
  }
  if (!changed) break;
}

// ---------------------------------------------------------------- 2b. one outline, rounded corners

// Round joins of roads: only where ends meet at an angle or with different widths, and no wider road
// carries on through the point. Everywhere else the join is hidden, or the end is a dead end and is square.
const roadJoins: Record<string, number> = {};
{
  const ends = new Map<string, { r: Road; end: number; out: Pt }[]>(), through = new Map<string, number>();
  for (const r of drive) {
    const n = r.pts.length;
    for (const [end, p, q] of [[1, r.pts[0], r.pts[1]], [2, r.pts[n - 1], r.pts[n - 2]]] as [number, Pt, Pt][]) (ends.get(key(p)) ?? ends.set(key(p), []).get(key(p))!).push({ r, end, out: unit(p, q) });
    for (const p of r.pts.slice(1, -1)) through.set(key(p), Math.max(through.get(key(p)) ?? 0, r.w));
  }
  for (const [k, list] of ends) {
    if (list.length < 2) continue;
    const straight = (a: typeof list[0], b: typeof list[0]) => a.out[0] * b.out[0] + a.out[1] * b.out[1] < -0.97;
    // Two ends in line make a through road of the narrower one's width.
    let pass = through.get(k) ?? 0;
    for (const a of list) for (const b of list) if (a !== b && straight(a, b)) pass = Math.max(pass, Math.min(a.r.w, b.r.w));
    // One disc, as wide as the second-widest end, fills the notch between the rest.
    const byWidth = [...list].sort((a, b) => b.r.w - a.r.w), pick = byWidth[1];
    if (pass >= pick.r.w - 0.01) continue;
    roadJoins[pick.r.id] = (roadJoins[pick.r.id] ?? 0) | pick.end;
  }
}


const MAIN = /^(primary|secondary|tertiary)/;
const outline = (() => {
  const lots = c.areas.filter(a => (a.kind === 'parking' || a.kind === 'roadfill') && a.outer.length > 2);
  const shapes: Shape[] = drive.map(r => {
    const aisle = r.svc === 'parking_aisle' || r.svc === 'driveway' || r.svc === 'drive-through' || r.svc === 'alley';
    return { rank: MAIN.test(r.cls) ? 3 : aisle ? 1 : 2, curbed: isCurbed(r), line: { pts: r.pts, hw: r.w / 2, dead: [!((roadJoins[r.id] ?? 0) & 1), !((roadJoins[r.id] ?? 0) & 2)] } };
  });
  for (const a of lots) shapes.push({ rank: a.kind === 'roadfill' ? 3 : 1, curbed: a.kind === 'roadfill', ring: a.outer });
  for (const ring of bayRings) shapes.push({ rank: 0, curbed: true, ring });
  // What a corner patch must leave alone: walks beside the road, trunks, posts, medians and buildings.
  const pointsIn = (pts: Pt[]) => {
    const cells = new Map<string, Pt[]>(), key = (x: number, y: number) => `${Math.floor(x / 10)},${Math.floor(y / 10)}`;
    for (const p of pts) (cells.get(key(p[0], p[1])) ?? cells.set(key(p[0], p[1]), []).get(key(p[0], p[1]))!).push(p);
    return (ring: Pt[]) => {
      const xs = ring.map(p => p[0]), ys = ring.map(p => p[1]);
      let n = 0;
      for (let x = Math.min(...xs); ; x = Math.min(x + 10, Math.max(...xs))) {
        for (let y = Math.min(...ys); ; y = Math.min(y + 10, Math.max(...ys))) { seen.add(key(x, y)); if (y >= Math.max(...ys)) break; }
        if (x >= Math.max(...xs)) break;
      }
      for (const k of seen) for (const p of cells.get(k) ?? []) if (pointInRing(p, ring)) n++;
      seen.clear();
      return n;
    };
  }, seen = new Set<string>();
  const keepClear = pointsIn([...c.treeList.map(t => [t[0], t[1]] as Pt).map(p => nudged[`${p[0]},${p[1]}`] ?? p), ...c.lamps, ...c.flagpoles, ...c.bollards]);
  const walkAlong = pointsIn(c.roads.filter(r => isWalk(r) && r.fw !== 'crossing' && !removed.has(r.id)).flatMap(r => { const out: Pt[] = []; for (let i = 1; i < r.pts.length; i++) { const a = r.pts[i - 1], b = r.pts[i], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5)); for (let k = 0; k < n; k++) out.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]); } return out; }).filter(p => !onRoad(p) && !inBay(p)));
  const specks: Pt[][] = [], done = round(trace(shapes, specks), ring => keepClear(ring) > 0 || walkAlong(ring) > 4 || ring.some(p => inBuilding(p) || onMedian(p, 0.1)));
  done.fills.push(...specks.filter(q => !q.some(p => onMedian(p, 0.1) || inBuilding(p))));
  console.log(`specks between roads paved ${specks.length}`);
  return done;
})();
inPatch = polygonLookup(outline.fills);

// ---------------------------------------------------------------- 3 and 4. strips cut at the road

/** Moves along `u` from p to the road's edge: `inside` says which side p is on. */
function edgeAlong(p: Pt, u: Pt, reach: number, road: (p: Pt) => boolean): Pt | null {
  const inside = road(p);
  for (let t = 0.05; t <= reach; t += 0.05) if (road(step(p, u, t)) !== inside) return step(p, u, t);
  return null;
}
const strips: (WalkStrip & { r: Road })[] = [];
const ramps: { l: Pt; r: Pt; crossing: boolean }[] = [];
const walks = live().flatMap(r => {
  const e = edits.find(e => e.change === 'narrow' && e.id === r.id);
  if (!e) return [r];
  const [i, j] = e.pts!.map(q => r.pts.reduce((b, p, k) => Math.hypot(p[0] - q[0], p[1] - q[1]) < Math.hypot(r.pts[b][0] - q[0], r.pts[b][1] - q[1]) ? k : b, 0)).sort((a, b) => a - b);
  const part = r.pts.slice(i, j + 1), sides = ribbonEdges(part, r.w - e.w!);
  const gap = (l: Pt[]) => l.reduce((s, p) => s + Math.min(...drive.map(o => distToPolyline(p, o.pts) - o.w / 2)), 0);
  const pieces = [{ ...r, pts: r.pts.slice(0, i + 1) }, { ...r, w: e.w!, pts: gap(sides.left) < gap(sides.right) ? sides.left : sides.right }, { ...r, pts: r.pts.slice(j) }];
  return pieces.filter(p => p.pts.length > 1);
}), anyRoad = road;
for (const r of walks) {
  const aisle = aisles.has(r.id), road = aisle ? (p: Pt) => anyRoad(p) || inPaved(p) : anyRoad;
  const crossing = r.fw === 'crossing';
  // The walk-to-curb part of a crossing is as wide as the walk that leads to it.
  const joined = crossing ? walks.filter(o => o !== r && o.fw !== 'crossing' && [r.pts[0], r.pts[r.pts.length - 1]].some(p => o.pts.some(q => key(q) === key(p)))) : [];
  const w = crossing ? Math.min(r.w, Math.max(1.8, ...joined.map(o => o.w))) : aisle ? Math.min(r.w, 1.8) : r.w;
  let run: Pt[] = [], cutStart = false;
  const flush = (cutEnd: boolean) => {
    const pts = run; run = [];
    if (pts.length < 2 || len(pts) < 0.15) return;
    if (crossing && pts.every(p => onMedian(p, 0.3))) return;
    const s: WalkStrip & { r: Road } = { r, id: r.id, cls: r.cls, w, pts };
    const square = (p: Pt, u: Pt): [Pt, Pt] | undefined => {
      // Each side of the walk runs on to the road's edge, so the end follows the curb line.
      const n: Pt = [-u[1], u[0]], out: Pt[] = [];
      for (const k of [1, -1]) {
        const q = step(p, n, k * w / 2), fwd = road(q) ? edgeAlong(q, [-u[0], -u[1]], w * 1.2, road) : edgeAlong(q, u, w * 1.2, road);
        out.push(fwd ?? q);
      }
      return out as [Pt, Pt];
    };
    if (cutStart) { const u = unit(pts[1], pts[0]), e = square(pts[0], u)!; s.a = [e[1], e[0]]; ramps.push({ l: e[0], r: e[1], crossing }); }
    if (cutEnd) { const u = unit(pts[pts.length - 2], pts[pts.length - 1]), e = square(pts[pts.length - 1], u)!; s.b = [e[0], e[1]]; ramps.push({ l: e[0], r: e[1], crossing }); }
    strips.push(s);
  };
  // Walk the line in 0.25 m steps; where it enters or leaves a road, find the edge to 1 cm.
  let prev = r.pts[0], was = road(prev);
  if (!was) run = [prev];
  cutStart = false;
  for (let i = 1; i < r.pts.length; i++) {
    const a = r.pts[i - 1], b = r.pts[i], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.25));
    for (let k = 1; k <= n; k++) {
      const p: Pt = [a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n], now = road(p);
      if (now !== was) {
        let lo = prev, hi = p;
        for (let g = 0; g < 7; g++) { const m: Pt = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]; if (road(m) === was) lo = m; else hi = m; }
        if (now) { run.push(lo); flush(true); } else { run = [hi]; cutStart = true; }
      }
      if (!now && k === n) run.push(p);
      was = now; prev = p;
    }
  }
  // An end that stops exactly on the curb line counts as meeting the road.
  const last = r.pts[r.pts.length - 1];
  if (!was) { const at = onRoad(last, 0.3); flush(at); }
  const first = strips.find(s => s.r === r && s.pts[0] === r.pts[0]);
  if (first && !first.a && onRoad(r.pts[0], 0.3)) {
    const u = unit(first.pts[1], first.pts[0]), n: Pt = [-u[1], u[0]];
    const e = [1, -1].map(k => { const q = step(first.pts[0], n, k * w / 2); return edgeAlong(q, road(q) ? [-u[0], -u[1]] : u, w, road) ?? q; });
    first.a = [e[1], e[0]]; ramps.push({ l: e[0], r: e[1], crossing });
  }
}
// Street corners: where the ramps of two crossings meet at one corner, the ground between them is paved too,
// instead of a little triangle of grass.
const corners: Pt[][] = [];
{
  const legs = strips.filter(s => s.r.fw === 'crossing' && !!s.a !== !!s.b && len(s.pts) < 9).map(s => {
    const cut = (s.a ?? s.b)!, n = s.pts.length;
    return { r: s.r, curb: [(cut[0][0] + cut[1][0]) / 2, (cut[0][1] + cut[1][1]) / 2] as Pt, back: s.a ? s.pts[n - 1] : s.pts[0] };
  });
  legs.forEach((p, i) => legs.slice(i + 1).forEach(q => {
    if (p.r === q.r || Math.hypot(p.curb[0] - q.curb[0], p.curb[1] - q.curb[1]) > 9 || Math.hypot(p.back[0] - q.back[0], p.back[1] - q.back[1]) > 3) return;
    for (const loop of outline.edges) {
      const near = (t: Pt) => { let b = -1, bd = 0.8; loop.forEach((e, k) => { const d = Math.hypot(e.p[0] - t[0], e.p[1] - t[1]); if (d < bd) { bd = d; b = k; } }); return b; };
      const a = near(p.curb), b = near(q.curb);
      if (a < 0 || b < 0) continue;
      const n = loop.length - 1, along = (f: number, t: number) => { const out: Pt[] = []; for (let k = f; ; k = (k + 1) % n) { out.push(loop[k].p); if (k === t || out.length > 60) break; } return out; };
      const one = along(a % n, b % n), two = along(b % n, a % n), edge = len(one) < len(two) ? one : two.reverse();
      if (len(edge) > 13) continue;
      const ring = [...edge, q.back, p.back];
      if (!ring.some(t => inBuilding(t))) corners.push(simplify(ring, 0.05).map(r2));
      break;
    }
  }));
  console.log(`street corners paved ${corners.length}`);
}
// Scraps: the metre or two of a walk left between two pieces of pavement, or behind a bay, that joins nothing.
{
  const scrap = strips.filter(s => {
    if (s.r.fw === 'crossing' && onMedian(s.pts[0], 1)) return false;
    if (len(s.pts) > 2.5 || !(s.a || s.b)) return false;
    return [s.a ? null : s.pts[0], s.b ? null : s.pts[s.pts.length - 1]].every(p => !p || !(inPaved(p) || strips.some(o => o !== s && distToPolyline(p, o.pts) < o.w / 2 + 0.1) || c.steps.some(t => distToPolyline(p, t.pts) < 1) || c.buildings.some(b => distToRing(p, b.outer) < 1.5)));
  });
  for (const s of scrap) strips.splice(strips.indexOf(s), 1);
  console.log(`scraps of walk removed ${scrap.length}`);
  // Their ramps go too.
  for (let i = ramps.length - 1; i >= 0; i--) if (!strips.some(s => [s.a, s.b].some(e => e && (Math.hypot(e[0][0] - ramps[i].l[0], e[0][1] - ramps[i].l[1]) < 0.01 || Math.hypot(e[1][0] - ramps[i].l[0], e[1][1] - ramps[i].l[1]) < 0.01)))) ramps.splice(i, 1);
}
for (const s of strips) s.pts = simplify(s.pts, 0.04);
// Grass left over between a walk or median and the road's edge.
{
  const quads: Pt[][] = [];
  for (const s of strips) {
    const { left, right } = ribbonEdges(s.pts, s.w), n = s.pts.length - 1;
    const near = (p: Pt, e: [Pt, Pt]) => Math.hypot(p[0] - e[0][0], p[1] - e[0][1]) < Math.hypot(p[0] - e[1][0], p[1] - e[1][1]) ? e[0] : e[1];
    if (s.a) { left[0] = near(left[0], s.a); right[0] = near(right[0], s.a); }
    if (s.b) { left[n] = near(left[n], s.b); right[n] = near(right[n], s.b); }
    for (let i = 0; i < n; i++) quads.push([left[i], left[i + 1], right[i + 1], right[i]]);
  }
  const walk = polygonLookup([...quads, ...corners], 4), patch = polygonLookup(outline.fills, 6), other = polygonLookup([...paved, ...c.areas.filter(a => a.kind === 'water')].map(a => a.outer));
  const found = leftoverGrass(outline.edges.map(l => l.map(e => e.p)), [...strips.flatMap(s => s.pts), ...quads.map(q => q[0]), ...c.medians.flatMap(m => m.pts)],
    { road: p => onRoad(p) || inFill(p) || inBay(p) || patch(p), walk, median: polygonLookup(c.medians.flatMap(m => { const { left, right } = ribbonEdges(m.pts, m.w); return left.slice(1).map((l, i) => [left[i], l, right[i + 1], right[i]]); }), 6), solid: p => other(p) || inBuilding(p), trees: c.treeList.map(t => nudged[`${t[0]},${t[1]}`] ?? [t[0], t[1]]) });
  corners.push(...found.map(l => simplify([...l, l[0]], 0.03).slice(0, -1).map(r2)).filter(l => l.length > 2));
  console.log(`leftover grass paved ${found.length}, ${found.reduce((s, l) => s + Math.abs(l.reduce((t, p, i) => { const q = l[(i + 1) % l.length]; return t + (p[0] * q[1] - q[0] * p[1]) / 2; }, 0)), 0).toFixed(0)} m2`);
}

// Round joins: only where strips end at one point at an angle, one disc per point.
{
  const ends = new Map<string, { s: WalkStrip; at: 'j' | 'k'; out: Pt }[]>(), through = new Map<string, number>();
  for (const s of strips) {
    const n = s.pts.length;
    if (!s.a) (ends.get(key(s.pts[0])) ?? ends.set(key(s.pts[0]), []).get(key(s.pts[0]))!).push({ s, at: 'j', out: unit(s.pts[0], s.pts[1]) });
    if (!s.b) (ends.get(key(s.pts[n - 1])) ?? ends.set(key(s.pts[n - 1]), []).get(key(s.pts[n - 1]))!).push({ s, at: 'k', out: unit(s.pts[n - 1], s.pts[n - 2]) });
  }
  for (const r of walks) for (const p of r.pts.slice(1, -1)) through.set(key(p), Math.max(through.get(key(p)) ?? 0, r.w));
  for (const [k, list] of ends) {
    if (list.length < 2) continue;
    const small = Math.min(...list.map(e => e.s.w));
    if ((through.get(k) ?? 0) >= small) continue; // hidden under a walk that carries on through
    const straight = list.length === 2 && list[0].out[0] * list[1].out[0] + list[0].out[1] * list[1].out[1] < -0.985;
    if (!straight) list.reduce((a, b) => (b.s.w < a.s.w ? b : a)).s[list.reduce((a, b) => (b.s.w < a.s.w ? b : a)).at] = true;
  }
}

// ---------------------------------------------------------------- 5. curbs

// Along the outline, 0.15 m outside the pavement, which stays on the line's left. None along lots, aisles
// and driveways, across the end of a road, or where the pavement carries on as a plaza.
const inPlaza = polygonLookup(c.areas.filter(a => ['plaza', 'apron', 'brick'].includes(a.kind) && a.outer.length > 2).map(a => a.outer));
const lotRings = c.areas.filter(a => a.kind === 'parking' && a.outer.length > 2).map(a => a.outer);
const whole: Pt[][] = [];
for (const loop of outline.edges) {
  const n = loop.length, pts = loop.map((e, i): Pt => {
    const a = loop[i === 0 ? n - 2 : i - 1].p, b = loop[i === n - 1 ? 1 : i + 1].p, u = unit(a, b);
    return [e.p[0] + u[1] * 0.15, e.p[1] - u[0] * 0.15];
  });
  const on = loop.map((e, i) => e.curbed && !inPlaza(pts[i]));
  // A short stretch of road edge between two stretches of open parking lot gets none either.
  const first = on.indexOf(false), byLot = (p: Pt) => lotRings.some(l => distToRing(p, l) < 0.6);
  if (first >= 0) for (let k = 1, from = -1; k <= n - 1; k++) {
    const i = (first + k) % (n - 1);
    if (on[i]) { if (from < 0) from = k; continue; }
    if (from >= 0) {
      const idx = Array.from({ length: k - from }, (_, q) => (first + from + q) % (n - 1));
      if (len(idx.map(q => pts[q])) < 20 && byLot(loop[(first + from - 1) % (n - 1)].p) && byLot(loop[i].p)) for (const q of idx) on[q] = false;
      from = -1;
    }
  }
  if (on.every(Boolean)) { whole.push(pts); continue; }
  const s0 = on.indexOf(false);
  let run: Pt[] = [];
  for (let k = 1; k < n; k++) { const i = (s0 + k) % (n - 1); if (on[i]) run.push(pts[i]); else { if (run.length > 1) whole.push(run); run = []; } }
  if (run.length > 1) whole.push(run);
}
const cuts = new Map<string, typeof ramps>();
for (const q of ramps) for (const p of [q.l, q.r, [(q.l[0] + q.r[0]) / 2, (q.l[1] + q.r[1]) / 2] as Pt]) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
  const k = `${Math.floor(p[0] / 8) + i},${Math.floor(p[1] / 8) + j}`;
  if (!cuts.has(k)) cuts.set(k, []);
  if (!cuts.get(k)!.includes(q)) cuts.get(k)!.push(q);
}
const curbs: Pt[][] = [];
for (const line of whole) {
  let run: Pt[] = [];
  const flush = () => { if (run.length > 1 && len(run) >= 1.5) curbs.push(simplify(run, 0.05)); run = []; };
  for (let i = 1; i < line.length; i++) {
    const a = line[i - 1], b = line[i], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1));
    for (let k = i === 1 ? 0 : 1; k <= n; k++) {
      const p: Pt = [a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n];
      const drop = road(p) || (cuts.get(`${Math.floor(p[0] / 8)},${Math.floor(p[1] / 8)}`) ?? []).some(q => { const d = distToSegment(p, q.l, q.r), u = unit(q.l, q.r), t = (p[0] - q.l[0]) * u[0] + (p[1] - q.l[1]) * u[1]; return d < 0.3 || (d < 0.9 && t > 0 && t < Math.hypot(q.r[0] - q.l[0], q.r[1] - q.l[1])); });
      if (drop) flush(); else run.push(p);
    }
  }
  flush();
}

// ---------------------------------------------------------------- output

const changedWays: Record<string, Pt[]> = {};
for (const r of c.roads) if (!removed.has(r.id) && PATHS.has(r.cls) && JSON.stringify(r.pts) !== raw.get(r.id)) changedWays[r.id] = r.pts.map(r2);
const out: Paving = {
  walks: strips.map(({ r: _r, id: _id, ...s }) => ({ ...s, pts: s.pts.map(r2), a: s.a?.map(r2) as [Pt, Pt], b: s.b?.map(r2) as [Pt, Pt] })),
  bays: bayRings.map(l => l.map(r2)), corners, fills: outline.fills.map(l => simplify(l, 0.07).map(r2)), nudged, stalls: stalls.map(([x, y, a]) => [...r2([x, y]), Math.round(a * 1000) / 1000] as [number, number, number]),
  curbs: curbs.map(l => l.map(r2)), roadJoins, ways: changedWays, removed: [...removed],
};
const text = JSON.stringify(out);
await writeFile('public/data/paving.json', text);
await writeFile('data/verification/walk-ends.json', JSON.stringify(log.map(l => { const seen = checks.find(k => k.way === l.way && Math.hypot(k.at[0] - l.at[0], k.at[1] - l.at[1]) < 0.5); return { ...l, at: r2(l.at), verified: seen?.verdict === 'right', ...(seen && { photo: seen.verdict }) }; }), null, 1));
const count = (s: string) => log.filter(l => l.action.startsWith(s)).length;
console.log(`walk points moved off roads ${moved}; loose ends joined ${count('joined')}, trimmed ${count('trimmed')}, removed ${count('removed')}`);
console.log(`corners rounded and slivers paved ${outline.fills.length}, moved out of bays ${Object.keys(nudged).length}`);
console.log(`parking bays ${bayRings.length}, stalls ${stalls.length}`);
console.log(`strips ${strips.length}, joins ${strips.filter(s => s.j).length + strips.filter(s => s.k).length}, ramps ${ramps.length}, curb runs ${curbs.length}; ${(text.length / 1024).toFixed(0)} kB`);

// Finds parking bays beside campus service roads that the map leaves out: `node scripts/find-bays.ts <folder for check pictures>`.
//
// Reads the aerial photo (fetch-aerial.ts) in a strip 1 to 4.5 m beyond each road edge. Where that strip is
// paved (or covered by cars) for two stalls or more, it is written to data/parking-bays.json as a stretch of
// road: way id, side (1 left, -1 right) and distances along the way. Stretches already in the file keep their
// `ok` value, so a check by eye is not lost; process-paving.ts builds only those with ok: true.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { DRIVABLE, loadCampus, type Pt, type Road } from '../src/world/campusData.ts';
import { lineLookup, pointInRing, polygonLookup } from '../src/world/spatial.ts';
import { writePng } from './png.ts';

globalThis.fetch = (async (f: string) => new Response(await readFile(f, 'utf8'))) as typeof fetch;
const c = await loadCampus('public/data/', false);
const m = JSON.parse(readFileSync('data/raw/aerial.json', 'utf8')), rgb = readFileSync('data/raw/aerial.rgb');
const colour = (p: Pt): [number, number, number] | null => {
  const i = Math.floor((p[0] + m.shift[0] - m.x0) / m.step), j = Math.floor((m.y1 - p[1] - m.shift[1]) / m.step), k = (j * m.w + i) * 3;
  return i < 0 || j < 0 || i >= m.w || j >= m.h ? null : [rgb[k], rgb[k + 1], rgb[k + 2]];
};
/** Concrete, asphalt in the sun or a car roof: not green, and not in deep shade. */
const paved = (p: Pt) => { const v = colour(p); if (!v) return false; const [r, g, b] = v; return g - (r + b) / 2 < 8 && (r + g + b) / 3 > 105 && r - b < 38; };
/** Shade or a dark car: dark, but without the green or the warm brown of grass and leaves. */
const dark = (p: Pt) => { const v = colour(p); if (!v) return false; const [r, g, b] = v; return (r + g + b) / 3 <= 105 && g - (r + b) / 2 < 5 && r - b < 14; };
const inLot = polygonLookup(c.areas.filter(a => ['parking', 'plaza', 'apron', 'roadfill', 'pitch', 'water', 'pool'].includes(a.kind)).map(a => a.outer));
const inBuilding = polygonLookup(c.buildings.map(b => b.outer));
const drive = c.roads.filter(r => DRIVABLE.has(r.cls));

export interface Bay { road: number; side: 1 | -1; from: number; to: number; ok: boolean; note?: string }
const found: Bay[] = [];
for (const r of drive) {
  if (r.cls !== 'service' || r.svc) continue;
  if (!r.pts.some(p => c.boundary.some(b => pointInRing(p, b)))) continue;
  const other = lineLookup(drive.filter(o => o !== r).map(o => ({ pts: o.pts, hw: o.w / 2 })));
  const samples = along(r);
  for (const side of [1, -1] as const) {
    // Each half metre is sure (paved right across), possible (cars, shade) or no.
    const state = samples.map(({ p, u }) => {
      const at = (o: number): Pt => [p[0] - u[1] * side * (r.w / 2 + o), p[1] + u[0] * side * (r.w / 2 + o)];
      let n = 0, hit = 0, maybe = 0;
      for (let o = 1; o <= 4.5; o += 0.5) { const q = at(o); if (inLot(q) || inBuilding(q) || other(q, 0.3)) return 0; n++; if (paved(q)) hit++; else if (dark(q)) maybe++; }
      return hit / n >= 0.85 ? 2 : (hit + maybe) / n >= 0.7 ? 1 : 0;
    });
    // A bay grows from sure stretches of 3 m or more through possible ones; a break of up to 1.5 m (a white
    // line, a walk, a branch) does not end it.
    for (let i = 0; i < state.length;) {
      if (!state[i]) { i++; continue; }
      let j = i, gap = 0, sure = 0, best = 0, end = i;
      for (; j < state.length && gap <= 3; j++) { if (state[j]) { gap = 0; end = j; } else gap++; if (state[j] === 2) { sure++; best = Math.max(best, sure); } else sure = 0; }
      if (best >= 6 && samples[end].d - samples[i].d >= 5.2) found.push({ road: r.id, side, from: +samples[i].d.toFixed(1), to: +samples[end].d.toFixed(1), ok: false });
      i = end + 1;
    }
  }
}
function along(r: Road) {
  const out: { p: Pt; u: Pt; d: number }[] = [];
  let d0 = 0;
  for (let i = 1; i < r.pts.length; i++) {
    const a = r.pts[i - 1], b = r.pts[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1e-6;
    for (let d = Math.ceil(d0 * 2) / 2; d < d0 + l; d += 0.5) out.push({ p: [a[0] + (b[0] - a[0]) * (d - d0) / l, a[1] + (b[1] - a[1]) * (d - d0) / l], u: [(b[0] - a[0]) / l, (b[1] - a[1]) / l], d });
    d0 += l;
  }
  return out;
}
const FILE = 'data/parking-bays.json';
const old: Bay[] = existsSync(FILE) ? JSON.parse(readFileSync(FILE, 'utf8')) : [];
const same = (a: Bay, b: Bay) => a.road === b.road && a.side === b.side && a.from < b.to && b.from < a.to;
const all = [...old, ...found.filter(f => !old.some(o => same(o, f)))];
writeFileSync(FILE, '[\n' + all.map(b => ' ' + JSON.stringify(b)).join(',\n') + '\n]\n');
console.log(`${found.length} stretches found, ${all.length} in the file, ${all.filter(b => b.ok).length} checked`);

// Check sheets: the photo in 200 m squares with each stretch outlined (green when checked) and numbered by
// its place in the file. `node scripts/find-bays.ts <folder>` writes one picture per square that has any.
const DIGITS = [[7, 5, 5, 5, 7], [2, 6, 2, 2, 7], [7, 1, 7, 4, 7], [7, 1, 7, 1, 7], [5, 5, 7, 1, 1], [7, 4, 7, 1, 7], [7, 4, 7, 5, 7], [7, 1, 1, 1, 1], [7, 5, 7, 5, 7], [7, 5, 7, 1, 7]];
const S = 200, N = 1000, px = S / N;
const squares = new Map<string, { n: number; ring: Pt[]; mid: Pt; ok: boolean }[]>();
const roadOf = new Map(c.roads.map(r => [r.id, r]));
all.forEach((b, n) => {
  const r = roadOf.get(b.road)!, s = along(r).filter(q => q.d >= b.from && q.d <= b.to);
  if (!s.length) return;
  const off = (q: typeof s[number], o: number): Pt => [q.p[0] - q.u[1] * b.side * (r.w / 2 + o), q.p[1] + q.u[0] * b.side * (r.w / 2 + o)];
  const ring = [...s.map(q => off(q, 0)), ...s.map(q => off(q, 5.5)).reverse()], mid = off(s[s.length >> 1], 7.5);
  const k = `${Math.floor(mid[0] / S)},${Math.floor(mid[1] / S)}`;
  (squares.get(k) ?? squares.set(k, []).get(k)!).push({ n, ring: [...ring, ring[0]], mid, ok: b.ok });
});
for (const [k, list] of squares) {
  const [sx, sy] = k.split(',').map(Number), x0 = sx * S, y1 = (sy + 1) * S, over = new Map<number, [number, number, number]>();
  const put = (i: number, j: number, col: [number, number, number]) => { if (i >= 0 && j >= 0 && i < N && j < N) over.set(j * N + i, col); };
  const line = (pts: Pt[], col: [number, number, number]) => { for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i], n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / px); for (let t = 0; t <= n; t++) put(Math.floor((a[0] + (b[0] - a[0]) * t / (n || 1) - x0) / px), Math.floor((y1 - a[1] - (b[1] - a[1]) * t / (n || 1)) / px), col); } };
  for (const r of drive) line(r.pts, [0, 255, 255]);
  for (const b of list) {
    line(b.ring, b.ok ? [60, 255, 60] : [255, 40, 40]);
    const i0 = Math.floor((b.mid[0] - x0) / px) - 8, j0 = Math.floor((y1 - b.mid[1]) / px) - 6;
    [...String(b.n)].forEach((ch, q) => { for (let j = -1; j < 16; j++) for (let i = -1; i < 10; i++) put(i0 + q * 11 + i, j0 + j, i >= 0 && j >= 0 && i < 9 && j < 15 && DIGITS[+ch][Math.floor(j / 3)] >> (2 - Math.floor(i / 3)) & 1 ? [255, 255, 0] : [0, 0, 0]); });
  }
  writePng(`${process.argv[2]}/bays_${k.replace(',', '_')}.png`, N, N, (i, j) => over.get(j * N + i) ?? colour([x0 + (i + 0.5) * px, y1 - (j + 0.5) * px]) ?? [0, 0, 0]);
  console.log(k, list.map(b => b.n).join(' '));
}

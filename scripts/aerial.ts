// Compares the map with the aerial photo from fetch-aerial.ts:
//   node scripts/aerial.ts align                         best shift between photo and map, per area
//   node scripts/aerial.ts crop <x> <y> <size> <out.png> [plain]   photo round a map point, roads (red), walks
//                                                        (yellow), crossings (cyan) and curbs (white) drawn on it
import { readFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { DRIVABLE, loadCampus, PATHS, type Pt } from '../src/world/campusData.ts';
import { distToPolyline } from '../src/world/spatial.ts';
import { writePng } from './png.ts';

globalThis.fetch = (async (f: string) => new Response(await readFile(f, 'utf8'))) as typeof fetch;
const meta = JSON.parse(readFileSync('data/raw/aerial.json', 'utf8')), rgb = readFileSync('data/raw/aerial.rgb');
/** Shift added to a map point to find it in the photo (measured with `align`). */
const SHIFT: Pt = meta.shift ?? [0, 0];
function colour(p: Pt, s: Pt = SHIFT): [number, number, number] | null {
  const i = Math.floor((p[0] + s[0] - meta.x0) / meta.step), j = Math.floor((meta.y1 - p[1] - s[1]) / meta.step);
  if (i < 0 || j < 0 || i >= meta.w || j >= meta.h) return null;
  const k = (j * meta.w + i) * 3;
  return [rgb[k], rgb[k + 1], rgb[k + 2]];
}
const c = await loadCampus('public/data/');
const drive = c.roads.filter(r => DRIVABLE.has(r.cls));

if (process.argv[2] === 'align') {
  // Pavement is grey and bright, grass is not: the right shift makes strips along the centre
  // of roads and walks as unlike the ground just beside them as possible.
  const probes: { on: Pt; off: Pt[]; }[] = [];
  for (const r of c.roads) {
    const walk = PATHS.has(r.cls) && r.fw === 'sidewalk';
    if (!walk && !(DRIVABLE.has(r.cls) && ['service', 'residential', 'tertiary', 'unclassified'].includes(r.cls) && r.svc !== 'parking_aisle')) continue;
    for (let i = 1; i < r.pts.length; i++) {
      const a = r.pts[i - 1], b = r.pts[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (l < 4) continue;
      const n: Pt = [-(b[1] - a[1]) / l, (b[0] - a[0]) / l];
      for (let d = 2; d < l; d += 3) {
        const p: Pt = [a[0] + (b[0] - a[0]) * d / l, a[1] + (b[1] - a[1]) * d / l], o = r.w / 2 + 1.2;
        probes.push({ on: p, off: [[p[0] + n[0] * o, p[1] + n[1] * o], [p[0] - n[0] * o, p[1] - n[1] * o]] });
      }
    }
  }
  const sig = (q: Pt, s: Pt) => { const v = colour(q, s); return v ? (v[1] - (v[0] + v[2]) / 2) * 2 - (v[0] + v[1] + v[2]) / 6 : null; };
  const best = (ps: typeof probes) => {
    let top = { v: -Infinity, s: [0, 0] as Pt }, zero = 0;
    for (let dx = -5; dx <= 5; dx += 0.5) for (let dy = -5; dy <= 5; dy += 0.5) {
      let sum = 0, n = 0;
      for (const p of ps) { const o = sig(p.on, [dx, dy]); if (o === null) continue; for (const q of p.off) { const v = sig(q, [dx, dy]); if (v !== null) { sum += Math.max(-40, Math.min(40, v - o)); n++; } } }
      const v = sum / n;
      if (!dx && !dy) zero = v;
      if (v > top.v) top = { v, s: [dx, dy] };
    }
    return `shift ${top.s.join(', ')} m  score ${top.v.toFixed(2)} (unshifted ${zero.toFixed(2)})  ${ps.length} probes`;
  };
  console.log('all     ', best(probes));
  for (const [n, f] of [['north', (p: Pt) => p[1] > 500], ['middle', (p: Pt) => Math.abs(p[1]) <= 500], ['south', (p: Pt) => p[1] < -500], ['west', (p: Pt) => p[0] < -250], ['centre', (p: Pt) => Math.abs(p[0]) <= 250], ['east', (p: Pt) => p[0] > 250]] as const)
    console.log(n.padEnd(8), best(probes.filter(p => f(p.on))));
} else if (process.argv[2] === 'ends') {
  // Sheets of 6 pairs of photo squares, 30 m each (plain with shadows lifted, then marked), for every walk end that was
  // joined, trimmed or removed and lies inside the photo: the way as
  // surveyed in yellow, the piece added in cyan, other walks in white, road edges in red, a red dot at the old end.
  const all = (JSON.parse(readFileSync('data/verification/walk-ends.json', 'utf8')) as { way: number; at: Pt; action: string }[]).filter(e => !e.action.startsWith('kept') && (colour(e.at) || (console.log(`no photo: ${e.way}  ${e.at.map(v => v.toFixed(0)).join(',')}  ${e.action}`), false)));
  const surveyed = (JSON.parse(readFileSync('public/data/campus.json', 'utf8')) as typeof c).roads;
  const C = 2, R = 3, T = 330, S = 30;
  const lift = (v: [number, number, number] | null): [number, number, number] => v ? v.map(x => Math.round(255 * (x / 255) ** 0.6)) as [number, number, number] : [0, 0, 0];
  for (let sheet = 0; sheet * C * R < all.length; sheet++) {
    const part = all.slice(sheet * C * R, (sheet + 1) * C * R);
    const near = (r: { pts: Pt[] }, p: Pt) => distToPolyline(p, r.pts) < S;
    const sets = part.map(e => ({
      e, mid: e.at,
      walks: surveyed.filter(r => PATHS.has(r.cls) && near(r, e.at)), roads: drive.filter(r => near(r, e.at)),
      now: c.roads.filter(r => r.id === e.way).flatMap(r => { const i = r.pts.findIndex(p => Math.hypot(p[0] - e.at[0], p[1] - e.at[1]) < 0.05); const ends = [r.pts.slice(0, i + 1), r.pts.slice(i)], long = (l: Pt[]) => l.slice(1).reduce((s, p, k) => s + Math.hypot(p[0] - l[k][0], p[1] - l[k][1]), 0); return !e.action.startsWith('joined') || i < 0 ? [] : [long(ends[0]) < long(ends[1]) ? ends[0] : ends[1]]; }),
    }));
    writePng(`${process.argv[3]}/ends${sheet + 1}.png`, 2 * C * T, R * T, (i, j) => {
      const v = sets[Math.floor(j / T) * C + Math.floor(i / T / 2)];
      if (!v || i % T < 2 || j % T < 2) return [255, 0, 255];
      const p: Pt = [v.mid[0] + ((i % T) / T - 0.5) * S, v.mid[1] - ((j % T) / T - 0.5) * S];
      if (Math.floor(i / T) % 2 === 0) return lift(colour(p));
      if (Math.hypot(p[0] - v.mid[0], p[1] - v.mid[1]) < 0.4) return [255, 0, 0];
      for (const l of v.now) if (l.length > 1 && distToPolyline(p, l) < 0.12) return [0, 255, 255];
      for (const r of v.walks) if (distToPolyline(p, r.pts) < 0.08) return r.id === v.e.way ? [255, 230, 0] : [255, 255, 255];
      for (const r of v.roads) if (Math.abs(distToPolyline(p, r.pts) - r.w / 2) < 0.07) return [255, 60, 60];
      return lift(colour(p));
    });
    part.forEach((e, k) => console.log(`${sheet + 1}: ${Math.floor(k / C) + 1}.${k % C + 1}  ${e.way}  ${e.at.map(v => v.toFixed(0)).join(',')}  ${e.action}`));
  }
} else {
  const [x, y, size] = process.argv.slice(3, 6).map(Number), out = process.argv[6], plain = process.argv[7] === 'plain';
  const N = 1000, m = size / N, box = (pts: Pt[], pad: number) => pts.some(p => Math.abs(p[0] - x) < size / 2 + pad && Math.abs(p[1] - y) < size / 2 + pad);
  const near = (pts: Pt[]) => { const o: Pt[][] = []; for (let i = 1; i < pts.length; i++) { const a = pts[i - 1], b = pts[i]; if (box([a, b, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]], 30)) o.push([a, b]); } return o; };
  const lines: { s: Pt[]; hw: number; col: [number, number, number] }[] = [];
  if (!plain) {
    for (const r of drive) for (const s of near(r.pts)) lines.push({ s, hw: r.w / 2, col: [255, 60, 60] });
    for (const r of c.roads) if (PATHS.has(r.cls)) for (const s of near(r.pts)) lines.push({ s, hw: r.w / 2, col: r.fw === 'crossing' ? [0, 255, 255] : [255, 230, 0] });
    for (const l of c.curbs) for (const s of near(l)) lines.push({ s, hw: 0, col: [255, 255, 255] });
  }
  const px = new Map<number, [number, number, number]>(), t = Math.max(m, 0.08);
  for (const l of lines) {
    const pad = l.hw + t, xs = l.s.map(p => p[0]), ys = l.s.map(p => p[1]);
    const i0 = Math.max(0, Math.floor((Math.min(...xs) - pad - x + size / 2) / m)), i1 = Math.min(N - 1, Math.ceil((Math.max(...xs) + pad - x + size / 2) / m));
    const j0 = Math.max(0, Math.floor((y + size / 2 - Math.max(...ys) - pad) / m)), j1 = Math.min(N - 1, Math.ceil((y + size / 2 - Math.min(...ys) + pad) / m));
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++)
      if (Math.abs(distToPolyline([x - size / 2 + (i + 0.5) * m, y + size / 2 - (j + 0.5) * m], l.s) - l.hw) < t) px.set(j * N + i, l.col);
  }
  writePng(out, N, N, (i, j) => px.get(j * N + i) ?? colour([x - size / 2 + (i + 0.5) * m, y + size / 2 - (j + 0.5) * m]) ?? [0, 0, 0]);
  console.log(out);
}

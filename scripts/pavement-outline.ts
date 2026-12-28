// One outline round all pavement (roads, parking bays, lots) instead of a line per road: used by
// process-paving.ts to round the corners where pavement edges meet and to run curbs along them.
//
// The signed distance to the nearest edge is stamped on a 0.5 m grid; the zero line, traced with
// the pavement on its left, is accurate to a few centimetres on straight and curved edges alike.
import type { Pt } from '../src/world/campusData.ts';
import { distToPolyline, distToRing, pointInRing } from '../src/world/spatial.ts';

export interface Shape {
  /** Corner radius class: 3 main road, 2 other road, 1 lot or aisle, 0 parking bay. */
  rank: number;
  curbed: boolean;
  /** A line with half-width; `dead` ends are square (no round join is drawn there) and get no curb across them. */
  line?: { pts: Pt[]; hw: number; dead: [boolean, boolean] };
  ring?: Pt[];
}
export interface Edge { p: Pt; rank: number; curbed: boolean }
export interface Outline { fills: Pt[][]; edges: Edge[][] }

const S = 0.5, FAR = 9;

/** Signed distance to one shape's edge, negative inside (round ends; close enough for `specks`). */
const toShape = (p: Pt, s: Shape) => s.ring ? distToRing(p, s.ring) * (pointInRing(p, s.ring) ? -1 : 1) : distToPolyline(p, s.line!.pts) - s.line!.hw;

/** Traces the outline. `specks` receives small squares over gaps between shapes that slip through the grid. */
export function trace(shapes: Shape[], specks: Pt[][] = []): Edge[][] {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const s of shapes) for (const p of s.ring ?? s.line!.pts) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); }
  x0 -= 15; y0 -= 15;
  const W = Math.ceil((x1 + 15 - x0) / S), H = Math.ceil((y1 + 15 - y0) / S);
  const dist = new Float32Array(W * H).fill(FAR), who = new Int32Array(W * H).fill(-1), cap = new Uint8Array(W * H);
  const stamp = (bx0: number, by0: number, bx1: number, by1: number, i: number, f: (x: number, y: number) => [number, boolean]) => {
    for (let gy = Math.max(1, Math.floor((by0 - 1.6 - y0) / S)); gy <= Math.min(H - 2, Math.ceil((by1 + 1.6 - y0) / S)); gy++)
      for (let gx = Math.max(1, Math.floor((bx0 - 1.6 - x0) / S)); gx <= Math.min(W - 2, Math.ceil((bx1 + 1.6 - x0) / S)); gx++) {
        const [d, c] = f(x0 + gx * S, y0 + gy * S), k = gy * W + gx;
        if (d < dist[k]) { dist[k] = d; who[k] = i; cap[k] = c ? 1 : 0; }
      }
  };
  shapes.forEach((s, i) => {
    if (s.ring) {
      const xs = s.ring.map(p => p[0]), ys = s.ring.map(p => p[1]), ring = s.ring;
      stamp(Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys), i, (x, y) => { const d = distToRing([x, y], ring); return [pointInRing([x, y], ring) ? -d : d, false]; });
      return;
    }
    const { pts, hw, dead } = s.line!;
    for (let k = 1; k < pts.length; k++) {
      const a = pts[k - 1], b = pts[k], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (l < 1e-6) continue;
      const ux = (b[0] - a[0]) / l, uy = (b[1] - a[1]) / l, sq0 = k === 1 && dead[0], sq1 = k === pts.length - 1 && dead[1];
      stamp(Math.min(a[0], b[0]) - hw, Math.min(a[1], b[1]) - hw, Math.max(a[0], b[0]) + hw, Math.max(a[1], b[1]) + hw, i, (x, y) => {
        const t = (x - a[0]) * ux + (y - a[1]) * uy, side = Math.abs(-(x - a[0]) * uy + (y - a[1]) * ux) - hw;
        const past = t < 0 ? -t : t > l ? t - l : 0;
        if ((sq0 && t < l / 2) || (sq1 && t >= l / 2)) {
          const end = sq0 && t < l / 2 ? -t : t - l;
          return [side > 0 && end > 0 ? Math.hypot(side, end) : Math.max(side, end), end > side];
        }
        return [past ? Math.hypot(side + hw, past) - hw : side, false];
      });
    }
  });
  for (let gy = 1; gy < H - 1; gy++) for (let gx = 1; gx < W - 1; gx++) {
    const k = gy * W + gx, d = dist[k];
    if (d >= 0 || d < -0.36) continue;
    if ([-W - 1, -W, -W + 1, -1, 1, W - 1, W, W + 1].some(o => dist[k + o] >= 0 || dist[k + o] > d)) continue;
    const p: Pt = [x0 + gx * S, y0 + gy * S], near = shapes.filter(s => toShape(p, s) < 1);
    let open = false;
    for (let a = -3; a <= 3 && !open; a++) for (let b = -3; b <= 3 && !open; b++) open = near.every(s => toShape([p[0] + a * 0.12, p[1] + b * 0.12], s) > 0);
    if (open) specks.push([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => [p[0] + a * 0.7, p[1] + b * 0.7] as Pt));
  }
  // Marching squares. A crossing is named after the grid edge it lies on.
  const next = new Map<number, number>(), id = (gx: number, gy: number, vertical: number) => 2 * (gy * W + gx) + vertical;
  for (let gy = 0; gy < H - 1; gy++) for (let gx = 0; gx < W - 1; gx++) {
    const k = gy * W + gx, a = dist[k] < 0, b = dist[k + 1] < 0, c = dist[k + W + 1] < 0, d = dist[k + W] < 0;
    if (a === b && b === c && c === d) continue;
    const at = [id(gx, gy, 0), id(gx + 1, gy, 1), id(gx, gy + 1, 0), id(gx, gy, 1)], v = [a, b, c, d];
    for (let e = 0; e < 4; e++) if (v[e] && !v[(e + 1) % 4]) {
      let q = (e + 3) % 4;
      while (!(!v[q] && v[(q + 1) % 4])) q = (q + 3) % 4;
      next.set(at[e], at[q]);
    }
  }
  const point = (n: number): Edge => {
    const vertical = n % 2, k = (n - vertical) / 2, k2 = k + (vertical ? W : 1), gx = k % W, gy = (k - gx) / W;
    const t = dist[k] / (dist[k] - dist[k2]), near = Math.abs(dist[k]) < Math.abs(dist[k2]) ? k : k2, s = shapes[who[near]] ?? shapes[who[k]] ?? shapes[who[k2]];
    return { p: [x0 + (gx + (vertical ? 0 : t)) * S, y0 + (gy + (vertical ? t : 0)) * S], rank: s.rank, curbed: s.curbed && !cap[near] };
  };
  const loops: Edge[][] = [];
  while (next.size) {
    const start = next.keys().next().value as number, loop: Edge[] = [];
    for (let n: number | undefined = start; n !== undefined && next.has(n);) { loop.push(point(n)); const m: number = next.get(n)!; next.delete(n); n = m; }
    // Points closer than 0.15 m only add noise to the directions.
    const clean = loop.filter((e, i) => i === 0 || Math.hypot(e.p[0] - loop[i - 1].p[0], e.p[1] - loop[i - 1].p[1]) > 0.02);
    if (clean.length > 5) loops.push(clean);
    else if (clean.length > 2) { const xs = clean.map(e => e.p[0]), ys = clean.map(e => e.p[1]), a = Math.min(...xs) - 0.4, b = Math.min(...ys) - 0.4, c = Math.max(...xs) + 0.4, d = Math.max(...ys) + 0.4; specks.push([[a, b], [c, b], [c, d], [a, d]]); }
  }
  return loops;
}

const area = (ring: Pt[]) => ring.reduce((s, p, i) => { const q = ring[(i + 1) % ring.length]; return s + (p[0] * q[1] - q[0] * p[1]) / 2; }, 0);

/**
 * Rounds the corners where grass runs to a point between two pavement edges, and paves over slivers.
 * `blocked` says whether a patch would cover something that has to stay (a walk, a tree, a wall).
 */
export function round(loops: Edge[][], blocked: (patch: Pt[]) => boolean): Outline {
  const fills: Pt[][] = [], edges: Edge[][] = [];
  for (const loop of loops) {
    const n = loop.length, ring = loop.map(e => e.p);
    if (area(ring) < 0 && area(ring) > -7 && !blocked(ring)) { fills.push(ring); continue; }
    const at: number[] = [0];
    for (let i = 1; i <= n; i++) at.push(at[i - 1] + Math.hypot(ring[i % n][0] - ring[i - 1][0], ring[i % n][1] - ring[i - 1][1]));
    const L = at[n];
    if (L < 6) { edges.push(loop); continue; }
    const find = (s: number) => { s = ((s % L) + L) % L; let lo = 0, hi = n; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (at[m] <= s) lo = m; else hi = m; } return { i: lo, t: (s - at[lo]) / (at[lo + 1] - at[lo] || 1) }; };
    const pos = (s: number): Pt => { const { i, t } = find(s), a = ring[i], b = ring[(i + 1) % n]; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; };
    const dir = (s0: number, s1: number): Pt => { const a = pos(s0), b = pos(s1), l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
    const turn = at.slice(0, n).map(s => { const u = dir(s - 2, s - 0.4), v = dir(s + 0.4, s + 2); return Math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]); });
    // Pavement is on the left, so a right turn is a point of grass.
    const corners: number[] = [];
    for (let i = 0; i < n; i++) {
      if (turn[i] > -0.4) continue;
      let peak = true;
      for (let j = 1; j < n && peak; j++) { const k = (i + j) % n, d = (at[k] - at[i] + L) % L; if (d > 2) break; if (turn[k] < turn[i]) peak = false; }
      for (let j = 1; j < n && peak; j++) { const k = (i - j + n) % n, d = (at[i] - at[k] + L) % L; if (d > 2) break; if (turn[k] <= turn[i]) peak = false; }
      if (peak) corners.push(i);
    }
    const cuts: { from: number; to: number; curve: Edge[] }[] = [];
    corners.forEach((i, c) => {
      const s = at[i], half = Math.min(2.6, -turn[i]) / 2;
      const gap = corners.length < 2 ? L : Math.min((at[corners[(c + 1) % corners.length]] - s + L) % L, (s - at[corners[(c + corners.length - 1) % corners.length]] + L) % L);
      const before = loop[find(s - 2).i], after = loop[find(s + 2).i], lo = Math.min(before.rank, after.rank), hi = Math.max(before.rank, after.rank);
      const R = lo === 0 ? 1.5 : lo === 1 ? 2 : lo + hi === 6 ? 9 : hi === 3 ? 6 : 3;
      for (let T = Math.min(12, R * Math.tan(half), gap * 0.45); T > 0.5; T *= 0.75) {
        const A = pos(s - T), B = pos(s + T), u = dir(s - T - 0.8, s - T + 0.2), v = dir(s + T - 0.2, s + T + 0.8);
        const cr = u[0] * v[1] - u[1] * v[0], tu = ((B[0] - A[0]) * v[1] - (B[1] - A[1]) * v[0]) / cr, tv = ((B[0] - A[0]) * u[1] - (B[1] - A[1]) * u[0]) / cr;
        const X: Pt = Math.abs(cr) > 0.1 && tu > 0 && tv < 0 && tu < 2 * T && tv > -2 * T ? [A[0] + u[0] * tu, A[1] + u[1] * tu] : pos(s);
        const curbed = before.curbed || after.curbed, rank = lo, curve: Edge[] = [];
        const steps = T > 4 ? 6 : 4;
        for (let k = 0; k <= steps; k++) { const t = k / steps, a = (1 - t) ** 2, b = 2 * t * (1 - t), d = t * t; curve.push({ p: [A[0] * a + X[0] * b + B[0] * d, A[1] * a + X[1] * b + B[1] * d], rank, curbed }); }
        // The patch reaches 0.3 m under the pavement on both sides (1.2 m at the
        // corner, where a bending road's drawn surface is notched), so no seam of grass shows.
        const under: Pt[] = [];
        for (let q = s - T; q <= s + T + 1e-6; q += T / 3) { const p = pos(q), d = dir(q - 0.4, q + 0.4); const deep = Math.abs(q - s) < T / 2 ? 1.2 : 0.3; under.push([p[0] - d[1] * deep, p[1] + d[0] * deep]); }
        const patch = [...under, ...curve.map(e => e.p).reverse()];
        if (blocked(patch)) continue;
        fills.push(patch); cuts.push({ from: s - T, to: s + T, curve });
        break;
      }
    });
    if (!cuts.length) { edges.push([...loop, loop[0]]); continue; }
    const out: Edge[] = [];
    cuts.forEach((c, i) => {
      out.push(...c.curve);
      let to = cuts[(i + 1) % cuts.length].from; while (to < c.to - 1e-6) to += L;
      for (let k = find(c.to).i + 1, g = 0; g < n; k++, g++) { let sk = at[k % n]; while (sk < c.to) sk += L; if (sk >= to) break; out.push(loop[k % n]); }
    });
    out.push(out[0]);
    edges.push(out);
  }
  return { fills, edges };
}

// Leftover grass between a walk (or median) and the road's edge: the wedge where a walk's square end meets a
// rounded corner, the tip of a median, a sliver along the curb. Used by process-paving.ts, which paves them as walk.
//
// Ground near both is sampled every 0.25 m. Grass that the open lawn cannot reach through a gap wider than
// about half a metre is a leftover. Its patch follows the road's edge exactly and runs 0.5 m in under the walk.
import type { Pt } from '../src/world/campusData.ts';
import { distToSegment, pointInRing } from '../src/world/spatial.ts';

const S = 0.25, TILE = 16, REACH = 2;
/** Largest wedge, and largest sliver, that is paved (square metres); anything bigger is a lawn. */
const WEDGE = 16, SLIVER = 25;

export interface Ground { road(p: Pt): boolean; walk(p: Pt): boolean; median(p: Pt): boolean; solid(p: Pt): boolean; trees: Pt[] }

export function leftoverGrass(edges: Pt[][], near: Pt[], g: Ground): Pt[][] {
  // Tiles (4 m) in or next to one that holds a road edge, with a walk or median in or next to them too.
  const T = TILE * S, tk = (x: number, y: number) => `${x},${y}`, hasWalk = new Set<string>(), active = new Set<string>();
  for (const p of near) for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) hasWalk.add(tk(Math.floor(p[0] / T) + i, Math.floor(p[1] / T) + j));
  const segs = new Map<string, [Pt, Pt][]>();
  for (const e of edges) for (let i = 1; i < e.length; i++) {
    const a = e[i - 1], b = e[i];
    for (let x = Math.floor((Math.min(a[0], b[0]) - REACH) / 4); x <= Math.floor((Math.max(a[0], b[0]) + REACH) / 4); x++)
      for (let y = Math.floor((Math.min(a[1], b[1]) - REACH) / 4); y <= Math.floor((Math.max(a[1], b[1]) + REACH) / 4); y++) {
        (segs.get(tk(x, y)) ?? segs.set(tk(x, y), []).get(tk(x, y))!).push([a, b]);
        const t = [Math.floor(x * 4 / T), Math.floor(y * 4 / T)];
        for (let q = -1; q <= 1; q++) for (let r = -1; r <= 1; r++) if (hasWalk.has(tk(t[0] + q, t[1] + r))) active.add(tk(t[0] + q, t[1] + r));
      }
  }
  /** 0 grass, 1 road, 2 walk, 3 median, 4 other paving or building; 9 outside the sampled tiles. */
  const tiles = new Map<string, Uint8Array>();
  for (const k of active) {
    const [tx, ty] = k.split(',').map(Number), t = new Uint8Array(TILE * TILE);
    for (let j = 0; j < TILE; j++) for (let i = 0; i < TILE; i++) {
      const p: Pt = [(tx * TILE + i) * S, (ty * TILE + j) * S];
      t[j * TILE + i] = g.road(p) ? 1 : g.walk(p) ? 2 : g.median(p) ? 3 : g.solid(p) ? 4 : 0;
    }
    tiles.set(k, t);
  }
  const at = (x: number, y: number) => { const t = tiles.get(tk(Math.floor(x / TILE), Math.floor(y / TILE))); return t ? t[(((y % TILE) + TILE) % TILE) * TILE + ((x % TILE) + TILE) % TILE] : 9; };
  const id = (x: number, y: number) => (x + 40000) * 80000 + (y + 40000), un = (n: number): [number, number] => [Math.floor(n / 80000) - 40000, n % 80000 - 40000];
  const around = [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1]];
  /** Per cell: 1 core (no paving next to it), 2 open lawn, 4 and 8 already in a group. */
  const flags = new Map([...tiles.keys()].map(k => [k, new Uint8Array(TILE * TILE)]));
  const flag = (x: number, y: number, bit: number, set = false) => {
    const t = flags.get(tk(Math.floor(x / TILE), Math.floor(y / TILE)));
    if (!t) return false;
    const k = (((y % TILE) + TILE) % TILE) * TILE + ((x % TILE) + TILE) % TILE, was = (t[k] & bit) > 0;
    if (set) t[k] |= bit;
    return was;
  };
  const eachGrass = (f: (x: number, y: number) => void) => {
    for (const [k, t] of tiles) { const [tx, ty] = k.split(',').map(Number); for (let q = 0; q < t.length; q++) if (!t[q]) f(tx * TILE + q % TILE, ty * TILE + Math.floor(q / TILE)); }
  };
  eachGrass((x, y) => { if (around.every(([a, b]) => { const v = at(x + a, y + b); return v === 0 || v === 9; })) flag(x, y, 1, true); });
  /** Connected groups of the grass cells that pass `test`; `open` when the group leaves the sampled ground. */
  const groups = (test: (x: number, y: number) => boolean, bit: number) => {
    const out: { cells: number[]; open: boolean }[] = [];
    eachGrass((x0, y0) => {
      if (!test(x0, y0) || flag(x0, y0, bit, true)) return;
      const cells = [id(x0, y0)]; let open = false;
      for (let i = 0; i < cells.length; i++) {
        const [x, y] = un(cells[i]);
        for (const [a, b] of around) { const v = at(x + a, y + b); if (v === 9) open = true; else if (!v && test(x + a, y + b) && !flag(x + a, y + b, bit, true)) cells.push(id(x + a, y + b)); }
      }
      out.push({ cells, open });
    });
    return out;
  };
  for (const { cells, open } of groups((x, y) => flag(x, y, 1), 4)) if (open || cells.length * S * S > WEDGE) for (const n of cells) { const [x, y] = un(n); flag(x, y, 2, true); for (const [a, b] of around) flag(x + a, y + b, 2, true); }
  const patches: Pt[][] = [];
  const dRoad = (p: Pt) => { let d = REACH; for (const [a, b] of segs.get(tk(Math.floor(p[0] / 4), Math.floor(p[1] / 4))) ?? []) d = Math.min(d, distToSegment(p, a, b)); return g.road(p) ? -d : d; };
  for (const { cells, open } of groups((x, y) => !flag(x, y, 2), 8)) {
    if (open || cells.length < 3 || cells.length * S * S > SLIVER) continue;
    const touch = new Set<number>(), field = new Map<number, number>();
    for (const n of cells) { const [x, y] = un(n); for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) { const v = at(x + a, y + b); if (Math.max(Math.abs(a), Math.abs(b)) < 2) touch.add(v); if (v && v !== 9) field.set(id(x + a, y + b), 1); } }
    if (!touch.has(1) || !(touch.has(2) || touch.has(3))) continue;
    for (const n of cells) field.set(n, 1);
    for (const n of field.keys()) { const [x, y] = un(n), d = dRoad([x * S, y * S]); field.set(n, at(x, y) === 1 ? Math.min(d, -0.001) : Math.max(0.01, Math.min(d, 0.25))); }
    // Marching squares, with the patch on the left.
    const v = (x: number, y: number) => field.get(id(x, y)) ?? -0.05, next = new Map<string, string>(), where = new Map<string, Pt>(), seen = new Set<number>();
    const cross = (x0: number, y0: number, x1: number, y1: number) => {
      if (x1 < x0 || y1 < y0) [x0, y0, x1, y1] = [x1, y1, x0, y0];
      const a = v(x0, y0), t = a / (a - v(x1, y1)), k = `${x0},${y0},${x1 > x0 ? 0 : 1}`;
      where.set(k, [(x0 + (x1 - x0) * t) * S, (y0 + (y1 - y0) * t) * S]);
      return k;
    };
    for (const n of field.keys()) { const [x, y] = un(n); for (const [a, b] of [[0, 0], [-1, 0], [0, -1], [-1, -1]]) {
      const cx = x + a, cy = y + b; if (seen.has(id(cx, cy))) continue; seen.add(id(cx, cy));
      const c = [[cx, cy], [cx + 1, cy], [cx + 1, cy + 1], [cx, cy + 1]], s = c.map(([p, q]) => v(p, q) > 0);
      for (let e = 0; e < 4; e++) if (s[e] && !s[(e + 1) % 4]) {
        let q = (e + 3) % 4; while (!(!s[q] && s[(q + 1) % 4])) q = (q + 3) % 4;
        next.set(cross(c[e][0], c[e][1], c[(e + 1) % 4][0], c[(e + 1) % 4][1]), cross(c[q][0], c[q][1], c[(q + 1) % 4][0], c[(q + 1) % 4][1]));
      }
    } }
    while (next.size) {
      const ring: Pt[] = [];
      for (let k: string | undefined = next.keys().next().value; k !== undefined && next.has(k);) { ring.push(where.get(k)!); const m: string = next.get(k)!; next.delete(k); k = m; }
      const area = ring.reduce((s, p, i) => { const q = ring[(i + 1) % ring.length]; return s + (p[0] * q[1] - q[0] * p[1]) / 2; }, 0);
      if (area > 0.1 && !g.trees.some(t => pointInRing(t, ring))) patches.push(ring);
    }
  }
  return patches;
}

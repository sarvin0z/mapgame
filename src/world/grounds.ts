// Ground details from the reference photos: the library mall's reflecting pools (pale
// coping, dark basin wall, low bubbler jets), the saucer lamps along campus walks, the
// arm lamps along streets, and which way benches, racks and lamps face.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { Terrain } from './terrain.ts';
import type { Area, Pt } from './campusData.ts';
import { MeshBuilder, ensureCCW, resample } from './geometry.ts';
import { pointInRing } from './spatial.ts';

/** The library mall's four rows of southern magnolias, either side of the reflecting pools. */
export const onMall = (x: number, y: number) => x > 172 && x < 210 && y > -110 && y < 142;

/** Height of a pool's rim above its water. */
const RIM = 0.1;

/**
 * Water level of a built basin, or null for natural water. The ground model has no hole under a
 * pool, so the water lies just above the highest ground inside the outline; anything on
 * uneven ground (ponds, creeks) keeps its shore level.
 */
export function basinLevel(a: Area, T: Terrain): number | null {
  if (a.kind !== 'pool' && !(a.kind === 'water' && a.outer.length <= 6)) return null;
  const xs = a.outer.map(p => p[0]), ys = a.outer.map(p => p[1]);
  let lo = Infinity, hi = -Infinity;
  const take = (p: Pt) => { const h = T.heightAt(p[0], p[1]); lo = Math.min(lo, h); hi = Math.max(hi, h); };
  resample([...a.outer, a.outer[0]], 2).forEach(take);
  for (let x = Math.min(...xs); x < Math.max(...xs); x += 2) for (let y = Math.min(...ys); y < Math.max(...ys); y += 2) if (pointInRing([x, y], a.outer)) take([x, y]);
  return hi - lo > 0.35 ? null : hi + 0.03;
}

/** The ring moved outward by d (mitred, clamped at sharp corners). */
function outset(ring: Pt[], d: number): Pt[] {
  const n = ring.length;
  return ring.map((p, i) => {
    const a = ring[(i + n - 1) % n], b = ring[(i + 1) % n];
    const e = (s: Pt, t: Pt): Pt => { const l = Math.hypot(t[0] - s[0], t[1] - s[1]) || 1; return [(t[1] - s[1]) / l, -(t[0] - s[0]) / l]; };
    const n0 = e(a, p), n1 = e(p, b), k = d / Math.max(0.35, 1 + n0[0] * n1[0] + n0[1] * n1[1]);
    return [p[0] + (n0[0] + n1[0]) * k, p[1] + (n0[1] + n1[1]) * k];
  });
}

const UV = [[0, 0], [1, 0], [1, 1], [0, 1]];
const COPING = [1.25, 1.2, 1.08], BASIN = [0.06, 0.065, 0.07], JET = [1.5, 1.55, 1.6];

/** Rim round a basin; `jets` adds two staggered rows of low bubblers down the long axis. */
export function buildBasin(mb: MeshBuilder, a: Area, water: number, T: Terrain, jets: boolean) {
  const inner = ensureCCW(a.outer), outer = outset(inner, 0.42), top = water + RIM, n = inner.length;
  const at = (p: Pt, h: number) => [p[0], h, -p[1]];
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n, l = Math.hypot(inner[j][0] - inner[i][0], inner[j][1] - inner[i][1]);
    if (l < 0.05) continue;
    const nx = (inner[j][1] - inner[i][1]) / l, ny = -(inner[j][0] - inner[i][0]) / l;
    mb.quad(at(inner[i], top), at(inner[j], top), at(outer[j], top), at(outer[i], top), [0, 1, 0], [[0, 0], [l / 2, 0], [l / 2, 0.2], [0, 0.2]], COPING);
    mb.quad(at(inner[i], water - 0.05), at(inner[j], water - 0.05), at(inner[j], top), at(inner[i], top), [-nx, 0, ny], UV, BASIN);
    mb.quad(at(outer[i], T.heightAt(...outer[i]) - 0.15), at(outer[j], T.heightAt(...outer[j]) - 0.15), at(outer[j], top), at(outer[i], top), [nx, 0, -ny], UV, COPING.map(v => v * 0.85));
  }
  if (!jets || n !== 4) return;
  // Long axis from the midpoint of one short side to the other.
  const mid = (i: number): Pt => [(inner[i][0] + inner[(i + 1) % 4][0]) / 2, (inner[i][1] + inner[(i + 1) % 4][1]) / 2];
  const side = (i: number) => Math.hypot(inner[(i + 1) % 4][0] - inner[i][0], inner[(i + 1) % 4][1] - inner[i][1]);
  const s = side(0) < side(1) ? 0 : 1, p = mid(s), q = mid(s + 2), len = Math.hypot(q[0] - p[0], q[1] - p[1]);
  const u: Pt = [(q[0] - p[0]) / len, (q[1] - p[1]) / len];
  for (let d = 2, k = 0; d < len - 1; d += 2.4, k++) {
    const o = k % 2 ? 1.5 : -1.5;
    cone(mb, [p[0] + u[0] * d - u[1] * o, p[1] + u[1] * d + u[0] * o], water, 0.09, water + 0.24, 0.035, 5, JET);
  }
}

const BED_KERB = 0.45, BED_STONE = [1.05, 0.86, 0.6];

/** Half-moon planting bed on the mall's south walk: straight back edge at y0, round front of radius r centred at y1. */
export function mallBed(mb: MeshBuilder, [x, r, y0, y1]: [number, number, number, number], T: Terrain) {
  const outer: Pt[] = [[x + r, y0], [x - r, y0]];
  for (let k = 0; k <= 10; k++) { const t = Math.PI + (k / 10) * Math.PI; outer.push([x + Math.cos(t) * r, y1 + Math.sin(t) * r]); }
  const inner = outset(outer, -0.35), hs = outer.map(p => T.heightAt(p[0], p[1])), top = Math.max(...hs) + BED_KERB, n = outer.length;
  const at = (p: Pt, h: number) => [p[0], h, -p[1]], mid: Pt = [x, (y0 + y1) / 2 - r * 0.3];
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n, l = Math.hypot(outer[j][0] - outer[i][0], outer[j][1] - outer[i][1]);
    mb.quad(at(outer[i], hs[i] - 0.15), at(outer[j], hs[j] - 0.15), at(outer[j], top), at(outer[i], top), [(outer[j][1] - outer[i][1]) / l, 0, (outer[j][0] - outer[i][0]) / l], UV, BED_STONE.map(v => v * 0.8));
    mb.quad(at(inner[i], top), at(outer[i], top), at(outer[j], top), at(inner[j], top), [0, 1, 0], UV, BED_STONE);
    // Planting shares the stone's mesh, so a bed adds no draw call.
    const m = [mid[0], top + 0.55, -mid[1]], a = at(inner[i], top - 0.05), b = at(inner[j], top - 0.05), uv = (p: number[]) => [p[0] / 3, p[2] / 3];
    mb.quad(a, b, m, m, [0, 1, 0], [uv(a), uv(b), uv(m), uv(m)], [0.13, 0.2, 0.05]);
  }
}

/** Open cone or cylinder wall round a map point, from radius r0 at height y0 to r1 at y1. */
function cone(mb: MeshBuilder, c: Pt, y0: number, r0: number, y1: number, r1: number, seg: number, col: number[]) {
  const P = (r: number, k: number, y: number) => { const t = (k / seg) * Math.PI * 2; return [c[0] + Math.cos(t) * r, y, -(c[1] + Math.sin(t) * r)]; };
  const slope = r0 - r1, run = Math.hypot(slope, y1 - y0) || 1;
  for (let k = 0; k < seg; k++) {
    const t = ((k + 0.5) / seg) * Math.PI * 2, h = (y1 - y0) / run;
    const nrm = [Math.cos(t) * h, slope / run, -Math.sin(t) * h];
    if (r1 < 0.001) mb.tri(P(r0, k, y0), P(r0, k + 1, y0), P(0, 0, y1), nrm, [[0, 0], [1, 0], [0.5, 1]], col);
    else mb.quad(P(r0, k, y0), P(r0, k + 1, y0), P(r1, k + 1, y1), P(r1, k, y1), nrm, UV, col);
  }
}

/** Unit map direction from p to the nearest spot where `hit` is true, or null if none lies within `reach`. */
export function toward(p: Pt, hit: (q: Pt) => boolean, reach: number): Pt | null {
  for (let r = 0.75; r <= reach; r += 0.75) for (let k = 0; k < 16; k++) {
    const t = (k / 16) * Math.PI * 2, d: Pt = [Math.cos(t), Math.sin(t)];
    if (hit([p[0] + d[0] * r, p[1] + d[1] * r])) return d;
  }
  return null;
}

/** Rotation about +y that turns a prop's +z side to the map direction d. */
export const facing = (d: Pt) => Math.atan2(d[0], -d[1]);

// ---------------------------------------------------------------- Blender models

const parts = new Map<string, THREE.BufferGeometry>();

/** Loads the trees, lamps, benches and racks (blender/build_grounds.py). Call once before any chunk is built. */
export async function loadGrounds(url = 'models/grounds.glb') {
  const gltf = await new GLTFLoader().loadAsync(url);
  gltf.scene.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh) parts.set(m.name, m.geometry); });
}

/** A model part by name; nothing is drawn for a part that did not load. */
export function groundsPart(name: string): THREE.BufferGeometry {
  let g = parts.get(name);
  if (!g) {
    g = new THREE.BufferGeometry();
    for (const [k, n] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 3]] as const) g.setAttribute(k, new THREE.BufferAttribute(new Float32Array(9 / 3 * n), n));
    parts.set(name, g);
  }
  return g;
}

/** Copies a part into a merged mesh at map point p, turned by yaw about the vertical, in its own colours or `col`. */
export function stamp(mb: MeshBuilder, g: THREE.BufferGeometry, p: Pt, y: number, yaw: number, col?: number[]) {
  const { position: P, normal: N, uv: U, color: C } = g.attributes, cs = Math.cos(yaw), sn = Math.sin(yaw);
  for (let k = 0, n = g.index?.count ?? P.count; k < n; k++) {
    const i = g.index ? g.index.getX(k) : k;
    mb.pos.push(p[0] + P.getX(i) * cs + P.getZ(i) * sn, y + P.getY(i), -p[1] - P.getX(i) * sn + P.getZ(i) * cs);
    mb.nrm.push(N.getX(i) * cs + N.getZ(i) * sn, N.getY(i), -N.getX(i) * sn + N.getZ(i) * cs);
    mb.uv.push(U.getX(i), U.getY(i));
    if (col) mb.col.push(col[0], col[1], col[2]);
    else mb.col.push(C.getX(i), C.getY(i), C.getZ(i));
  }
}

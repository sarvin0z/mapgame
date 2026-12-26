// Site features around named buildings: UTD building-name signs on the lawn
// in front of each campus building, the Student Union's stone promenade and
// broad timber steps down to the Plinth fountain, and the raised stair and
// terrace at Comets LANding.
import * as THREE from 'three';
import type { ChunkContent } from './chunks.ts';
import type { Building, Pt } from './campusData.ts';
import { MeshBuilder, addDrapedPolygon, ensureCCW, centroid } from './geometry.ts';
import { box, railing, baseLevel } from './buildings.ts';
import { signSlot, prepareSigns } from './textures.ts';
import { LAYER, LIFT, addMesh, type CampusMaterials, type WorldContext } from './campusBuilder.ts';
import { CHUNK_SIZE } from './chunks.ts';
import { EDITS_ON, SEATING_STEPS } from './sceneEdits.ts';

const SIGNED = new Set(['university', 'dormitory', 'public', 'school', 'hospital', 'office', 'apartments', 'yes', 'construction']);

/** Buildings that may get a name sign on the lawn in front (where there is room for one). */
export function hasNameSign(b: Building) {
  if (!b.name || /^\d+$/.test(b.name) || !SIGNED.has(b.kind) || /Mail$|Laundry|Clubhouse/.test(b.name) || b.minH) return false;
  return b.style !== 'canopy' && b.style !== 'shelter' && b.style !== 'skybridge';
}

/** Draws every building-name sign and creates their material, before any chunk is built. */
export function prepareNameSigns(buildings: Building[], mats: CampusMaterials) {
  mats.signPanel = new THREE.MeshStandardMaterial({ map: prepareSigns(buildings.filter(hasNameSign).map(b => b.name!)), roughness: 0.5 });
}

export interface LandmarkGroups { base: THREE.Group; detail: THREE.Group; near: THREE.Group }

/** Solid boxes (stairs, terraces, columns) built by the landmark features, for physics. */
export interface Solid { x: number; y: number; z: number; hx: number; hy: number; hz: number; yaw: number }
let solids: Solid[] | null = null;
function solidBox(mb: MeshBuilder, c: number[], size: number[], yaw: number, col: number[]) {
  box(mb, c, size, yaw, col);
  solids?.push({ x: c[0], y: c[1], z: c[2], hx: size[0] / 2, hy: size[1] / 2, hz: size[2] / 2, yaw });
}

/** Builds the landmark features and returns their solid parts (for colliders). */
export function buildLandmarks(c: ChunkContent, ctx: WorldContext, mats: CampusMaterials, g: LandmarkGroups, all: Building[], withSigns = true): Solid[] {
  solids = [];
  const out = solids;
  if (withSigns) buildSigns(c, ctx, mats, g);
  for (const b of c.buildings) {
    if (b.name === 'Student Union') studentUnion(b, ctx, mats, g, all);
    if (b.name === 'Comets LANding' && !EDITS_ON) cometsLanding(b, ctx, mats, g);
  }
  // The Ipe seating steps, moved to the Plinth slope (sceneEdits.ts); built by the chunk they stand in.
  const S = SEATING_STEPS;
  if (EDITS_ON && Math.floor(S.top[0] / CHUNK_SIZE) === c.cx && Math.floor(S.top[1] / CHUNK_SIZE) === c.cy) plinthSteps(ctx, mats, g);
  solids = null;
  return out;
}

function edgeList(ring: Pt[]) {
  const r = ensureCCW(ring), out: { a: Pt; b: Pt; len: number; u: Pt; n: Pt; mid: Pt }[] = [];
  for (let i = 0; i < r.length; i++) {
    const a = r[i], b = r[(i + 1) % r.length], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (len < 0.5) continue;
    const u: Pt = [(b[0] - a[0]) / len, (b[1] - a[1]) / len];
    out.push({ a, b, len, u, n: [u[1], -u[0]], mid: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] });
  }
  return out;
}

/**
 * Sign on the lawn in front of the building's longest wall that faces a road
 * or walk: two posts and a double-sided green panel with the building name.
 */
function buildSigns(c: ChunkContent, ctx: WorldContext, mats: CampusMaterials, g: LandmarkGroups) {
  const T = ctx.terrain;
  const posts = new MeshBuilder(), panel = new MeshBuilder();
  let tex: THREE.Texture | null = null;
  for (const b of c.buildings) {
    if (!hasNameSign(b)) continue;
    let best: { p: Pt; u: Pt; n: Pt; score: number } | null = null;
    for (const e of edgeList(b.outer)) {
      if (e.len < 8) continue;
      for (const d of [5, 7, 3.5]) {
        const p: Pt = [e.mid[0] + e.n[0] * d, e.mid[1] + e.n[1] * d];
        if (ctx.onRoad(p, 0.8) || ctx.onPath(p, 0.6) || ctx.inBuilding(p) || ctx.inParking(p) || ctx.inPlaza(p) || ctx.inWater(p) || ctx.treeNear(p, 1.5)) continue;
        const faces = [8, 14, 22].some(k => { const q: Pt = [p[0] + e.n[0] * k, p[1] + e.n[1] * k]; return ctx.onRoad(q, 1) || ctx.onPath(q, 1); });
        const score = e.len * (faces ? 3 : 1);
        if (!best || score > best.score) best = { p, u: e.u, n: e.n, score };
        break;
      }
    }
    if (!best) continue;
    const slot = signSlot(b.name!);
    tex = slot.tex;
    const { p, u, n } = best, y = T.heightAt(p[0], p[1]);
    const yaw = Math.atan2(u[1], u[0]);
    for (const s of [-0.95, 0.95]) box(posts, [p[0] + u[0] * s, y + 0.75, -(p[1] + u[1] * s)], [0.09, 1.5, 0.09], yaw, [0.12, 0.11, 0.1]);
    box(posts, [p[0], y + 0.12, -p[1]], [2.3, 0.24, 0.35], yaw, [0.72, 0.68, 0.6]);
    // Panel faces: front toward the road (+n), back toward the building, same name both sides.
    const w = 2.0, h0 = y + 0.7, h1 = y + 1.45;
    for (const side of [1, -1]) {
      const o = 0.045 * side;
      const A: Pt = [p[0] - u[0] * w / 2 * side + n[0] * o, p[1] - u[1] * w / 2 * side + n[1] * o];
      const B: Pt = [p[0] + u[0] * w / 2 * side + n[0] * o, p[1] + u[1] * w / 2 * side + n[1] * o];
      panel.quad([A[0], h0, -A[1]], [B[0], h0, -B[1]], [B[0], h1, -B[1]], [A[0], h1, -A[1]], [n[0] * side, 0, -n[1] * side],
        [[slot.u0, slot.v0], [slot.u1, slot.v0], [slot.u1, slot.v1], [slot.u0, slot.v1]], [1, 1, 1]);
    }
    box(posts, [p[0], (h0 + h1) / 2, -p[1]], [w + 0.08, h1 - h0 + 0.08, 0.08], yaw, [0.06, 0.2, 0.13]);
  }
  addMesh(g.detail, posts, mats.metalV, { cast: true });
  if (tex) {
    if (!mats.signPanel) mats.signPanel = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.5 });
    addMesh(g.detail, panel, mats.signPanel);
  }
}

/** The brick floor of the Student Union's arcade, between the shopfront and the pillars (blender/campus_landmarks.py). */
export function suPromenade(_: Building): Pt[] {
  return [[165.1, 97.25], [171.35, 97.25], [171.35, 146.35], [165.1, 146.35]];
}

function studentUnion(b: Building, ctx: WorldContext, mats: CampusMaterials, g: LandmarkGroups, all: Building[]) {
  const T = ctx.terrain;
  const stone = new MeshBuilder();
  // Brick between strips of pale concrete, one strip at each pillar. Laid side by side, so nothing floats or overlaps.
  const [[x0, y0], , [x1, y1]] = suPromenade(b), bays = 10, half = 0.4;
  const lay = (a: number, z: number, color: number[]) =>
    addDrapedPolygon(stone, [[x0, a], [x1, a], [x1, z], [x0, z]], [], T, LIFT.path + 0.006, color, 1.6);
  for (let i = 0; i <= bays; i++) {
    const y = y0 + (y1 - y0) * i / bays, next = y0 + (y1 - y0) * (i + 1) / bays;
    lay(Math.max(y0, y - half), Math.min(y1, y + half), [0.78, 0.77, 0.74]);
    if (i < bays) lay(y + half, next - half, [0.5, 0.29, 0.22]);
  }
  addMesh(g.base, stone, mats.layers.plaza, { order: LAYER.road + 1 });

  void all; // the Union steps are built with Comets LANding, the Union's north wing
}

/**
 * The Ipe seating steps on the Plinth slope (user's scene notes 5 and 6): the same treads as
 * the Union steps, freestanding and square (as wide as they are deep), facing out over the
 * plaza toward the fountain. The landing at the top meets the ground behind; the front tread
 * sits on the levelled plaza.
 */
function plinthSteps(ctx: WorldContext, mats: CampusMaterials, g: LandmarkGroups) {
  const T = ctx.terrain, S = SEATING_STEPS;
  const u: Pt = [-S.face[1], S.face[0]]; // along the steps (width)
  const at = (across: number, out: number): Pt => [S.top[0] + u[0] * across + S.face[0] * out, S.top[1] + u[1] * across + S.face[1] * out];
  const yaw = Math.atan2(u[1], u[0]);
  const n = S.treads, L = S.width, landing = S.landing, tread = S.tread;
  const deckY = S.deck; // level with the concrete platform behind it
  const ground = S.ground;
  const rise = (deckY - ground) / (n + 1);
  const steps = new MeshBuilder();
  const c0 = at(0, landing / 2);
  solidBox(steps, [c0[0], (ground - 0.3 + deckY) / 2, -c0[1]], [L, deckY - ground + 0.3, landing], yaw, [0.52, 0.34, 0.21]);
  for (let k = 0; k < n; k++) {
    const depth = (n - k) * tread, top = ground + (k + 1) * rise;
    const c = at(0, landing + depth / 2);
    solidBox(steps, [c[0], (ground - 0.3 + top) / 2, -c[1]], [L, top - ground + 0.3, depth], yaw, k % 2 ? [0.5, 0.32, 0.2] : [0.55, 0.36, 0.22]);
  }
  addMesh(g.detail, steps, mats.timber, { cast: true });
}

/**
 * The Union steps at Comets LANding, the Union's north wing: broad Ipe-wood seating
 * steps (rebuilt in Ipe in place of concrete, UT Dallas Magazine 2018) centred on the
 * north door and climbing all the way to the second-floor deck: nine 1 m treads of
 * about 0.4 m, up to 22 m wide, with a 3 m landing along the wall at the top. Not mapped
 * in OSM; placement follows the user's site description.
 */
function cometsLanding(b: Building, ctx: WorldContext, mats: CampusMaterials, g: LandmarkGroups) {
  const T = ctx.terrain;
  // The exterior wall facing most nearly north (the side toward the Plinth plaza).
  const e = edgeList(b.outer).filter(f => f.len > 8).sort((x, y) => y.n[1] * y.len - x.n[1] * x.len)[0];
  if (!e) return;
  const base = baseLevel(b.outer, T).base;
  const deckY = base + 3.6; // second-floor entrance level
  const steps = new MeshBuilder();
  const at = (along: number, out: number): Pt => [e.a[0] + e.u[0] * along + e.n[0] * out, e.a[1] + e.u[1] * along + e.n[1] * out];
  const yaw = Math.atan2(e.u[1], e.u[0]);
  const L = Math.min(22, e.len - 1), mid = e.len / 2, n = 9, tread = 1.0, landing = 3;
  const ground = Math.min(...[0, 0.5, 1].map(t => { const q = at(mid - L / 2 + L * t, landing + n * tread + 0.5); return T.heightAt(q[0], q[1]); }));
  const rise = (deckY - ground) / (n + 1);
  // Landing against the wall at deck height, then steps down and out from it.
  const c0 = at(mid, landing / 2 + 0.05);
  solidBox(steps, [c0[0], (ground - 0.3 + deckY) / 2, -c0[1]], [L, deckY - ground + 0.3, landing], yaw, [0.52, 0.34, 0.21]);
  for (let k = 0; k < n; k++) {
    // Step k: from the landing out to (n - k) treads, top at k + 1 risers.
    const depth = (n - k) * tread, top = ground + (k + 1) * rise;
    const c = at(mid, landing + depth / 2);
    const col = k % 2 ? [0.5, 0.32, 0.2] : [0.55, 0.36, 0.22];
    solidBox(steps, [c[0], (ground - 0.3 + top) / 2, -c[1]], [L, top - ground + 0.3, depth], yaw, col);
  }
  addMesh(g.detail, steps, mats.timber, { cast: true });
  const rails = new MeshBuilder();
  railing(rails, at(mid - L / 2, 0.2), at(mid - L / 2, landing), deckY, deckY);
  railing(rails, at(mid + L / 2, 0.2), at(mid + L / 2, landing), deckY, deckY);
  addMesh(g.detail, rails, mats.metalV);
}

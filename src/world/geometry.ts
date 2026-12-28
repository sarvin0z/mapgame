// Pure geometry helpers (no WebGL) that turn 2D map features into triangle
// soups. World axes: x = east, y = up, z = -north.
import { ShapeUtils, Vector2 } from 'three';
import type { Pt } from './campusData.ts';

export function signedArea(ring: Pt[]): number {
  let a = 0;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) a += (ring[j][0] - ring[i][0]) * (ring[j][1] + ring[i][1]);
  return a / 2; // positive = counter-clockwise (east/north axes)
}

export function ensureCCW(ring: Pt[]): Pt[] { return signedArea(ring) < 0 ? [...ring].reverse() : ring; }
export function ensureCW(ring: Pt[]): Pt[] { return signedArea(ring) > 0 ? [...ring].reverse() : ring; }

export function centroid(ring: Pt[]): Pt {
  let x = 0, y = 0;
  for (const p of ring) { x += p[0]; y += p[1]; }
  return [x / ring.length, y / ring.length];
}

/** Collects triangles with positions, normals, uvs and colors. */
export class MeshBuilder {
  pos: number[] = [];
  nrm: number[] = [];
  uv: number[] = [];
  col: number[] = [];

  get vertexCount() { return this.pos.length / 3; }

  /** Push a triangle, flipping its winding if needed so its face normal agrees with `n`. */
  tri(a: number[], b: number[], c: number[], n: number[], uvs: number[][], color: number[]) {
    const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
    const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
    const fx = uy * vz - uz * vy, fy = uz * vx - ux * vz, fz = ux * vy - uy * vx;
    const flip = fx * n[0] + fy * n[1] + fz * n[2] < 0;
    const verts = flip ? [a, c, b] : [a, b, c];
    const uvv = flip ? [uvs[0], uvs[2], uvs[1]] : uvs;
    for (let i = 0; i < 3; i++) {
      this.pos.push(verts[i][0], verts[i][1], verts[i][2]);
      this.nrm.push(n[0], n[1], n[2]);
      this.uv.push(uvv[i][0], uvv[i][1]);
      this.col.push(color[0], color[1], color[2]);
    }
  }

  quad(a: number[], b: number[], c: number[], d: number[], n: number[], uvs: number[][], color: number[]) {
    this.tri(a, b, c, n, [uvs[0], uvs[1], uvs[2]], color);
    this.tri(a, c, d, n, [uvs[0], uvs[2], uvs[3]], color);
  }
}

/** Triangulates a polygon (with optional holes) into a horizontal surface at height y. */
export function addFlatPolygon(mb: MeshBuilder, outer: Pt[], holes: Pt[][], y: number, color: number[], uvScale = 1, normalY = 1) {
  const contour = ensureCCW(outer).map(p => new Vector2(p[0], p[1]));
  const hs = holes.map(h => ensureCW(h).map(p => new Vector2(p[0], p[1])));
  const tris = ShapeUtils.triangulateShape(contour, hs);
  const all = contour.concat(...hs);
  const up = [0, normalY, 0];
  for (const t of tris) {
    const v = t.map(i => [all[i].x, y, -all[i].y]);
    const uvs = t.map(i => [all[i].x / uvScale, all[i].y / uvScale]);
    mb.tri(v[0], v[1], v[2], up, uvs, color);
  }
}

/** Vertical walls around a ring, outward-facing. UVs: u = meters / bayWidth, v = meters / storey. */
export function addWalls(mb: MeshBuilder, ring: Pt[], y0: number, y1: number, color: number[], isHole: boolean, bay = 4, storey = 3.6, vOrigin = 0) {
  const r = isHole ? ensureCW(ring) : ensureCCW(ring);
  let u = 0;
  for (let i = 0; i < r.length; i++) {
    const a = r[i], b = r[(i + 1) % r.length];
    const dx = b[0] - a[0], dy = b[1] - a[1];
    const len = Math.hypot(dx, dy);
    if (len < 1e-3) continue;
    // Right-hand side of travel is outside for a CCW ring (and inside the hole for a CW hole ring).
    const n = [dy / len, 0, dx / len];
    const u0 = u / bay, u1 = (u + len) / bay;
    const v0 = (y0 - vOrigin) / storey, v1 = (y1 - vOrigin) / storey;
    mb.quad([a[0], y0, -a[1]], [b[0], y0, -b[1]], [b[0], y1, -b[1]], [a[0], y1, -a[1]], n,
      [[u0, v0], [u1, v0], [u1, v1], [u0, v1]], color);
    u += len;
  }
}

/** Flat ribbon along a polyline (roads, paths) with mitered joins. */
export function addRibbon(mb: MeshBuilder, pts: Pt[], width: number, y: number, color: number[], uvScale = 4) {
  if (pts.length < 2) return;
  const hw = width / 2;
  const left: Pt[] = [], right: Pt[] = [];
  for (let i = 0; i < pts.length; i++) {
    const prev = pts[Math.max(0, i - 1)], next = pts[Math.min(pts.length - 1, i + 1)];
    let dx = next[0] - prev[0], dy = next[1] - prev[1];
    const l = Math.hypot(dx, dy) || 1;
    dx /= l; dy /= l;
    let nx = -dy, ny = dx;
    let scale = 1;
    if (i > 0 && i < pts.length - 1) {
      // Miter length correction, clamped to avoid spikes at sharp corners.
      const ax = pts[i][0] - prev[0], ay = pts[i][1] - prev[1];
      const al = Math.hypot(ax, ay) || 1;
      const cos = (-ay / al) * nx + (ax / al) * ny;
      // Long miters at sharp bends stick out as spikes; round joins fill the gap instead.
      scale = Math.min(1.25, 1 / Math.max(0.5, cos));
    }
    nx *= hw * scale; ny *= hw * scale;
    left.push([pts[i][0] + nx, pts[i][1] + ny]);
    right.push([pts[i][0] - nx, pts[i][1] - ny]);
  }
  let dist = 0;
  const up = [0, 1, 0];
  for (let i = 0; i < pts.length - 1; i++) {
    const seg = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
    const v0 = dist / uvScale, v1 = (dist + seg) / uvScale;
    mb.quad(
      [right[i][0], y, -right[i][1]], [left[i][0], y, -left[i][1]],
      [left[i + 1][0], y, -left[i + 1][1]], [right[i + 1][0], y, -right[i + 1][1]],
      up, [[0, v0], [1, v0], [1, v1], [0, v1]], color,
    );
    dist += seg;
  }
}

/** Dashed centerline marks along a polyline. */
export function addDashes(mb: MeshBuilder, pts: Pt[], y: number, color: number[], dash = 3, gap = 6, width = 0.12) {
  let carry = 0; // distance into the current dash+gap period
  const period = dash + gap;
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1];
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (len < 1e-3) continue;
    const dx = (b[0] - a[0]) / len, dy = (b[1] - a[1]) / len;
    let s = -carry;
    while (s < len) {
      const s0 = Math.max(0, s), s1 = Math.min(len, s + dash);
      if (s1 > s0) {
        const p0: Pt = [a[0] + dx * s0, a[1] + dy * s0], p1: Pt = [a[0] + dx * s1, a[1] + dy * s1];
        addRibbon(mb, [p0, p1], width, y, color);
      }
      s += period;
    }
    carry = (carry + len) % period;
  }
}

// ---------- Terrain-draped surfaces ----------

export interface HeightSource {
  heightAt(x: number, y: number): number;
  /** Triangulation grid of the rendered ground; draped surfaces are cut along it so they lie exactly on it. */
  grid?: { x0: number; y0: number; step: number };
}

/** Resamples a polyline so no segment is longer than `maxSeg` meters. */
export function resample(pts: Pt[], maxSeg: number): Pt[] {
  const out: Pt[] = [pts[0]];
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    const n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / maxSeg));
    for (let k = 1; k <= n; k++) out.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]);
  }
  return out;
}

/** Left and right edges of a ribbon of `width` around a polyline, with clamped miters. */
export function ribbonEdges(pts: Pt[], width: number): { left: Pt[]; right: Pt[] } {
  const hw = width / 2;
  const left: Pt[] = [], right: Pt[] = [];
  for (let i = 0; i < pts.length; i++) {
    const prev = pts[Math.max(0, i - 1)], next = pts[Math.min(pts.length - 1, i + 1)];
    let dx = next[0] - prev[0], dy = next[1] - prev[1];
    const l = Math.hypot(dx, dy) || 1;
    dx /= l; dy /= l;
    let scale = 1;
    if (i > 0 && i < pts.length - 1) {
      const ax = pts[i][0] - prev[0], ay = pts[i][1] - prev[1];
      const al = Math.hypot(ax, ay) || 1;
      const cos = (-ay / al) * -dy + (ax / al) * dx;
      // Long miters at sharp bends stick out as spikes; round joins fill the gap instead.
      scale = Math.min(1.25, 1 / Math.max(0.5, cos));
    }
    const nx = -dy * hw * scale, ny = dx * hw * scale;
    left.push([pts[i][0] + nx, pts[i][1] + ny]);
    right.push([pts[i][0] - nx, pts[i][1] - ny]);
  }
  return { left, right };
}

function faceUp(a: number[], b: number[], c: number[]): number[] {
  const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
  const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
  let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
  if (ny < 0) { nx = -nx; ny = -ny; nz = -nz; }
  const l = Math.hypot(nx, ny, nz) || 1;
  return [nx / l, ny / l, nz / l];
}

/** A ribbon that follows the terrain exactly (cut along the ground's triangles). */
export function addDrapedRibbon(mb: MeshBuilder, pts: Pt[], width: number, terrain: HeightSource, lift: number, color: number[], uvScale = 4, uAcross = 1, round: 'none' | 'joins' | 'all' = 'none', ends: { a?: [Pt, Pt]; b?: [Pt, Pt]; j?: boolean; k?: boolean } = {}) {
  if (pts.length < 2) return;
  if (round !== 'none') {
    // Round caps and joins, so ways that meet at an angle or end at a junction leave no notch.
    for (let i = 0; i < pts.length; i++) {
      const end = i === 0 || i === pts.length - 1;
      if (end ? round !== 'all' && !(i ? ends.k : ends.j) : turnAngle(pts, i) < 0.35) continue;
      addDrapedDisc(mb, pts[i], width / 2, terrain, lift, color, uvScale);
    }
  }
  // Draping cuts the ribbon along the ground's triangles, so the way itself only needs a
  // vertex where it bends (long segments are split at 16 m to keep each piece's search small).
  const rp = resample(pts, 16);
  const { left, right } = ribbonEdges(rp, width);
  // Ends cut along a road's edge have their own left and right corners.
  if (ends.a) [left[0], right[0]] = ends.a;
  if (ends.b) [left[rp.length - 1], right[rp.length - 1]] = ends.b;
  let dist = 0;
  for (let i = 0; i < rp.length - 1; i++) {
    const seg = Math.hypot(rp[i + 1][0] - rp[i][0], rp[i + 1][1] - rp[i][1]);
    const v0 = dist / uvScale, v1 = (dist + seg) / uvScale;
    drapeQuad(mb, [right[i], left[i], left[i + 1], right[i + 1]], [[0, v0], [uAcross, v0], [uAcross, v1], [0, v1]], terrain, lift, color);
    dist += seg;
  }
}

/**
 * A short painted line (one straight segment): two triangles where the ground under it is flat to
 * within half the gap between markings and pavement, otherwise draped like any ribbon.
 */
export function addPaintedLine(mb: MeshBuilder, a: Pt, b: Pt, width: number, terrain: HeightSource, lift: number, color: number[], uvScale = 4) {
  const ha = terrain.heightAt(a[0], a[1]), hb = terrain.heightAt(b[0], b[1]);
  let flat = true;
  for (let t = 0.125; flat && t < 1; t += 0.125) flat = Math.abs(terrain.heightAt(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) - ha - (hb - ha) * t) < 0.005;
  // One grid cell far larger than the line, placed so that neither its edges nor its diagonal cut it.
  const whole: HeightSource = { heightAt: (x, y) => terrain.heightAt(x, y), grid: { x0: a[0] - 2500, y0: a[1] - 5000, step: 10000 } };
  addDrapedRibbon(mb, [a, b], width, flat ? whole : terrain, lift, color, uvScale);
}

/**
 * A map-space quad (a, b, c, d in order) on the ground. Cut once as a whole where it is convex,
 * which makes about half the pieces of cutting its two triangles separately.
 */
export function drapeQuad(mb: MeshBuilder, q: Pt[], uvs: number[][], terrain: HeightSource, lift: number, color: number[]) {
  const [a, b, c, d] = q;
  const cross = (o: Pt, p: Pt, r: Pt) => (p[0] - o[0]) * (r[1] - o[1]) - (p[1] - o[1]) * (r[0] - o[0]);
  const s1 = cross(a, b, c), s2 = cross(b, c, d), s3 = cross(c, d, a), s4 = cross(d, a, b);
  const convex = (s1 > 1e-9 && s2 > 1e-9 && s3 > 1e-9 && s4 > 1e-9) || (s1 < -1e-9 && s2 < -1e-9 && s3 < -1e-9 && s4 < -1e-9);
  if (!convex) {
    drapeTriangle(mb, [a, b, c], [uvs[0], uvs[1], uvs[2]], terrain, lift, color);
    drapeTriangle(mb, [a, c, d], [uvs[0], uvs[2], uvs[3]], terrain, lift, color);
    return;
  }
  // UVs: each half of the quad (either side of the diagonal a-c) keeps its own mapping; the
  // two agree along the diagonal.
  const map = (A: Pt, B: Pt, C: Pt, ua: number[], ub: number[], uc: number[]) => {
    const det = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1]);
    return (p: Pt) => {
      const l1 = ((B[1] - C[1]) * (p[0] - C[0]) + (C[0] - B[0]) * (p[1] - C[1])) / det;
      const l2 = ((C[1] - A[1]) * (p[0] - C[0]) + (A[0] - C[0]) * (p[1] - C[1])) / det;
      const l3 = 1 - l1 - l2;
      return [ua[0] * l1 + ub[0] * l2 + uc[0] * l3, ua[1] * l1 + ub[1] * l2 + uc[1] * l3];
    };
  };
  const m1 = map(a, b, c, uvs[0], uvs[1], uvs[2]), m2 = map(a, c, d, uvs[0], uvs[2], uvs[3]);
  const side = Math.sign(cross(a, c, b));
  drapeConvex(mb, q, p => (cross(a, c, p) * side >= 0 ? m1(p) : m2(p)), terrain, lift, color);
}

/** Clips a convex polygon to an axis-aligned rectangle (Sutherland–Hodgman). */
export function clipToRect(poly: Pt[], x0: number, y0: number, x1: number, y1: number): Pt[] {
  let out = poly;
  out = clipHalfPlane(out, 1, 0, -x0);
  out = clipHalfPlane(out, -1, 0, x1);
  out = clipHalfPlane(out, 0, 1, -y0);
  out = clipHalfPlane(out, 0, -1, y1);
  return out;
}

/** Keeps the part of a convex polygon where a*x + b*y + c >= 0. */
export function clipHalfPlane(poly: Pt[], a: number, b: number, c: number): Pt[] {
  const out: Pt[] = [];
  for (let i = 0; i < poly.length; i++) {
    const cur = poly[i], prev = poly[(i + poly.length - 1) % poly.length];
    const dc = a * cur[0] + b * cur[1] + c, dp = a * prev[0] + b * prev[1] + c;
    if ((dc >= 0) !== (dp >= 0)) {
      const t = dp / (dp - dc);
      out.push([prev[0] + (cur[0] - prev[0]) * t, prev[1] + (cur[1] - prev[1]) * t]);
    }
    if (dc >= 0) out.push(cur);
  }
  return out;
}

/**
 * Adds a map-space triangle on the ground: cut along the terrain's cells and
 * cell diagonals so every piece is coplanar with a ground triangle, then lifted
 * by `lift`. UVs are interpolated from the triangle's corners.
 */
export function drapeTriangle(mb: MeshBuilder, tri: Pt[], uvs: number[][], terrain: HeightSource, lift: number, color: number[]) {
  const [A, B, C] = tri;
  const det = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1]);
  if (Math.abs(det) < 1e-9) return;
  const uvAt = (p: Pt) => {
    const l1 = ((B[1] - C[1]) * (p[0] - C[0]) + (C[0] - B[0]) * (p[1] - C[1])) / det;
    const l2 = ((C[1] - A[1]) * (p[0] - C[0]) + (A[0] - C[0]) * (p[1] - C[1])) / det;
    const l3 = 1 - l1 - l2;
    return [uvs[0][0] * l1 + uvs[1][0] * l2 + uvs[2][0] * l3, uvs[0][1] * l1 + uvs[1][1] * l2 + uvs[2][1] * l3];
  };
  drapeConvex(mb, tri, uvAt, terrain, lift, color);
}

/** As drapeTriangle, for any convex map-space polygon; `uvAt` gives the UV of a point in it. */
export function drapeConvex(mb: MeshBuilder, tri: Pt[], uvAt: (p: Pt) => number[], terrain: HeightSource, lift: number, color: number[]) {
  const emit = (piece: Pt[]) => {
    if (piece.length < 3) return;
    const v = piece.map(p => [p[0], terrain.heightAt(p[0], p[1]) + lift, -p[1]]);
    const t = piece.map(uvAt);
    for (let k = 1; k < piece.length - 1; k++) {
      const n = faceUp(v[0], v[k], v[k + 1]);
      if (Math.abs(n[1]) < 1e-6) continue;
      mb.tri(v[0], v[k], v[k + 1], n, [t[0], t[k], t[k + 1]], color);
    }
  };
  const g = terrain.grid;
  if (!g) { emit(tri); return; }
  const s = g.step;
  let xa = Infinity, xb = -Infinity, ya = Infinity, yb = -Infinity;
  for (const p of tri) { xa = Math.min(xa, p[0]); xb = Math.max(xb, p[0]); ya = Math.min(ya, p[1]); yb = Math.max(yb, p[1]); }
  const i0 = Math.floor((xa - g.x0) / s), i1 = Math.floor((xb - g.x0) / s);
  const j0 = Math.floor((ya - g.y0) / s), j1 = Math.floor((yb - g.y0) / s);
  for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) {
    const cx = g.x0 + i * s, cy = g.y0 + j * s;
    const piece = clipToRect(tri, cx, cy, cx + s, cy + s);
    if (piece.length < 3) continue;
    // The cell's diagonal runs from (cx, cy) to (cx + s, cy + s): x - y = cx - cy.
    emit(clipHalfPlane(piece, 1, -1, -(cx - cy)));
    emit(clipHalfPlane(piece, -1, 1, cx - cy));
  }
}

/** A polygon (with holes) lying exactly on the terrain. */
export function addDrapedPolygon(mb: MeshBuilder, outer: Pt[], holes: Pt[][], terrain: HeightSource, lift: number, color: number[], uvScale = 1) {
  const g = terrain.grid;
  if (g && !holes.length) {
    // Cut into columns, then cells, then the cell's two ground triangles, and triangulate only what is left of each:
    // cells wholly inside cost two triangles, however the outline runs.
    const s = g.step, ring = ensureCCW(outer);
    const xs = ring.map(p => p[0]), uv = (p: Pt) => [p[0] / uvScale, p[1] / uvScale];
    const flat: HeightSource = { heightAt: (x, y) => terrain.heightAt(x, y) };
    const emit = (piece: Pt[]) => {
      const clean = piece.filter((p, i) => { const q = piece[(i + 1) % piece.length]; return Math.hypot(p[0] - q[0], p[1] - q[1]) > 1e-4; });
      if (clean.length < 3 || Math.abs(signedArea(clean)) < 1e-4) return;
      const convex = clean.every((p, i) => { const q = clean[(i + 1) % clean.length], r = clean[(i + 2) % clean.length]; return (q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0]) > -1e-6; });
      if (convex) { drapeConvex(mb, clean, uv, flat, lift, color); return; }
      for (const t of ShapeUtils.triangulateShape(clean.map(p => new Vector2(p[0], p[1])), [])) drapeConvex(mb, t.map(i => clean[i]), uv, flat, lift, color);
    };
    for (let i = Math.floor((Math.min(...xs) - g.x0) / s); i <= Math.floor((Math.max(...xs) - g.x0) / s); i++) {
      const cx = g.x0 + i * s, column = clipHalfPlane(clipHalfPlane(ring, 1, 0, -cx), -1, 0, cx + s);
      if (column.length < 3) continue;
      const ys = column.map(p => p[1]);
      for (let j = Math.floor((Math.min(...ys) - g.y0) / s); j <= Math.floor((Math.max(...ys) - g.y0) / s); j++) {
        const cy = g.y0 + j * s, cell = clipHalfPlane(clipHalfPlane(column, 0, 1, -cy), 0, -1, cy + s);
        if (cell.length < 3) continue;
        emit(clipHalfPlane(cell, 1, -1, -(cx - cy)));
        emit(clipHalfPlane(cell, -1, 1, cx - cy));
      }
    }
    return;
  }
  const contour = ensureCCW(outer).map(p => new Vector2(p[0], p[1]));
  const hs = holes.map(h => ensureCW(h).map(p => new Vector2(p[0], p[1])));
  const tris = ShapeUtils.triangulateShape(contour, hs);
  const all = contour.concat(...hs);
  for (const t of tris) {
    const tri: Pt[] = t.map(i => [all[i].x, all[i].y]);
    drapeTriangle(mb, tri, tri.map(p => [p[0] / uvScale, p[1] / uvScale]), terrain, lift, color);
  }
}

/**
 * A gutter beside a curb as one quad per stretch: `high` above the ground at the curb, sloping to `low` at its
 * outer edge, so it needs no side faces. `side` is 1 when it lies left of the curb line, -1 right.
 */
export function addGutter(mb: MeshBuilder, curb: Pt[], side: 1 | -1, from: number, width: number, high: number, low: number, terrain: HeightSource, color: number[], uv: number) {
  const pts = thin(resample(curb, 2).map(p => [p[0], p[1], terrain.heightAt(p[0], p[1])]), 0.03).map(p => [p[0], p[1]] as Pt);
  if (pts.length < 2) return;
  const near = ribbonEdges(pts, from * 2), wide = ribbonEdges(pts, (from + width) * 2);
  const a = side > 0 ? near.left : near.right, b = side > 0 ? wide.left : wide.right;
  const at = (p: Pt, lift: number) => [p[0], terrain.heightAt(p[0], p[1]) + lift, -p[1]];
  let d = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const l = Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]), v0 = d / uv, v1 = (d + l) / uv, w = width / uv;
    const A0 = at(a[i], high), A1 = at(a[i + 1], high), B0 = at(b[i], low), B1 = at(b[i + 1], low);
    if (side > 0) mb.quad(A0, B0, B1, A1, faceUp(A0, B0, B1), [[0, v0], [w, v0], [w, v1], [0, v1]], color);
    else mb.quad(B0, A0, A1, B1, faceUp(B0, A0, A1), [[w, v0], [0, v0], [0, v1], [w, v1]], color);
    d += l;
  }
}

/**
 * For a curb that comes down to the ground at an end instead of stopping dead: adds a point 0.9 m from each such
 * end and gives the share of the full height (`k`) at every point.
 */
export function taperEnds(pts: Pt[], ends: [boolean, boolean]): { pts: Pt[]; k: number[] } {
  const out = [...pts], total = pts.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
  const run = Math.min(0.9, total * 0.4), k = out.map(() => 1);
  for (const end of [0, 1]) {
    if (!ends[end]) continue;
    const step = end ? -1 : 1;
    let i = end ? out.length - 1 : 0, left = run;
    k[i] = 0.06;
    for (;;) {
      const a = out[i], b = out[i + step], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (l > left + 0.05) { out.splice(end ? i : i + 1, 0, [a[0] + (b[0] - a[0]) * left / l, a[1] + (b[1] - a[1]) * left / l]); k.splice(end ? i : i + 1, 0, 1); break; }
      left -= l; i += step;
      if (left <= 0.05 || i <= 0 || i >= out.length - 1) break;
      k[i] = 1 - 0.94 * left / run;
    }
  }
  return { pts: out, k };
}

/** Solid strip (curb, step, wall) of a given cross-section following the terrain along a polyline. */
export function addDrapedStrip(mb: MeshBuilder, pts: Pt[], width: number, height: number, terrain: HeightSource, base: number, color: number[], sides = true, topUvScale?: number, taper: [boolean, boolean] = [false, false]) {
  if (pts.length < 2) return;
  const H = (p: Pt) => terrain.heightAt(p[0], p[1]) + base;
  // Sampled every 2 m, then thinned: a point stays only where leaving it out would move the
  // strip more than 2 cm sideways or up or down. Straight curbs on even ground become long boxes.
  const fine = resample(pts, 2);
  const { pts: rp, k: rise } = taperEnds(thin(fine.map(p => [p[0], p[1], H(p)]), 0.02).map(p => [p[0], p[1]] as Pt), taper);
  const { left, right } = ribbonEdges(rp, width);
  let dist = 0;
  for (let i = 0; i < rp.length - 1; i++) {
    const seg = Math.hypot(rp[i + 1][0] - rp[i][0], rp[i + 1][1] - rp[i][1]);
    const L0 = left[i], L1 = left[i + 1], R0 = right[i], R1 = right[i + 1];
    const hl0 = H(L0), hl1 = H(L1), hr0 = H(R0), hr1 = H(R1);
    const t0 = height * rise[i], t1 = height * rise[i + 1];
    const top = [[R0[0], hr0 + t0, -R0[1]], [L0[0], hl0 + t0, -L0[1]], [L1[0], hl1 + t1, -L1[1]], [R1[0], hr1 + t1, -R1[1]]];
    // Top UVs in metres, or (with topUvScale) across 0..width/scale and along in tiles of that size.
    const k = topUvScale ?? 1;
    mb.quad(top[0], top[1], top[2], top[3], faceUp(top[0], top[1], top[2]), [[0, dist / k], [width / k, dist / k], [width / k, (dist + seg) / k], [0, (dist + seg) / k]], color);
    if (sides) {
      for (const [P0, P1, h0, h1, z0, z1] of [[L0, L1, hl0, hl1, t0, t1], [R1, R0, hr1, hr0, t1, t0]] as const) {
        const dx = P1[0] - P0[0], dy = P1[1] - P0[1], l = Math.hypot(dx, dy) || 1;
        // Outward = left of each side's traversal direction: map (-dy, dx) -> world (-dy, 0, -dx).
        mb.quad([P0[0], h0 - 0.05, -P0[1]], [P1[0], h1 - 0.05, -P1[1]], [P1[0], h1 + z1, -P1[1]], [P0[0], h0 + z0, -P0[1]],
          [-dy / l, 0, -dx / l], [[0, 0], [seg, 0], [seg, height], [0, height]], color.map(c => c * 0.85));
      }
    }
    dist += seg;
  }
}

function turnAngle(pts: Pt[], i: number) {
  const a = pts[i - 1], b = pts[i], c = pts[i + 1];
  const a1 = Math.atan2(b[1] - a[1], b[0] - a[0]), a2 = Math.atan2(c[1] - b[1], c[0] - b[0]);
  return Math.abs(Math.atan2(Math.sin(a2 - a1), Math.cos(a2 - a1)));
}

/** A disc lying on the terrain (road caps, tree pits). UVs in meters / uvScale. */
export function addDrapedDisc(mb: MeshBuilder, c: Pt, r: number, terrain: HeightSource, lift: number, color: number[], uvScale = 4, seg = r < 1.5 ? 8 : r < 4 ? 12 : 14) {
  // Cut as one polygon: each ground triangle it covers gets one piece, not one per wedge.
  const ring: Pt[] = [];
  for (let k = 0; k < seg; k++) { const a = (k / seg) * Math.PI * 2; ring.push([c[0] + Math.cos(a) * r, c[1] + Math.sin(a) * r]); }
  drapeConvex(mb, ring, p => [p[0] / uvScale, p[1] / uvScale], terrain, lift, color);
}

/** Douglas-Peucker on 3D points: drops points closer than `tol` to the line through their neighbours. */
export function thin(pts: number[][], tol: number): number[][] {
  if (pts.length < 3) return pts;
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack: [number, number][] = [[0, pts.length - 1]];
  while (stack.length) {
    const [i0, i1] = stack.pop()!;
    const a = pts[i0], b = pts[i1];
    const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], l2 = dx * dx + dy * dy + dz * dz || 1;
    let worst = -1, max = tol * tol;
    for (let i = i0 + 1; i < i1; i++) {
      const p = pts[i], t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy + (p[2] - a[2]) * dz) / l2));
      const d2 = (p[0] - a[0] - dx * t) ** 2 + (p[1] - a[1] - dy * t) ** 2 + (p[2] - a[2] - dz * t) ** 2;
      if (d2 > max) { max = d2; worst = i; }
    }
    if (worst >= 0) { keep[worst] = 1; stack.push([i0, worst], [worst, i1]); }
  }
  return pts.filter((_, i) => keep[i]);
}

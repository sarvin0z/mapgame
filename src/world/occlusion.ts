// Baked ambient occlusion as ground decals: a soft darkening of the ground
// around building walls and under cars, trees and the cart. The decals are
// multiplied onto whatever is drawn beneath them (vertex colour 1 = no change),
// which grounds objects the way screen-space AO would, at the cost of a few
// triangles instead of an extra full-screen pass.
import * as THREE from 'three';
import type { Pt } from './campusData.ts';
import type { Terrain } from './terrain.ts';
import { MeshBuilder, ensureCCW } from './geometry.ts';

/** Height above the ground surface: above road markings (see LIFT in campusBuilder). */
const LIFT = 0.07;

/** Black, with opacity 1 - (vertex colour): blends like a multiply by the vertex colour. */
export function occlusionMaterial() {
  const m = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, side: THREE.DoubleSide, depthWrite: false, fog: false, toneMapped: false });
  m.onBeforeCompile = sh => {
    sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>', 'diffuseColor = vec4(0.0, 0.0, 0.0, 1.0 - max(vColor.r, 0.0));');
  };
  return m;
}

function push(mb: MeshBuilder, p: number[], c: number) {
  mb.pos.push(p[0], p[1], p[2]);
  mb.nrm.push(0, 1, 0);
  mb.uv.push(0, 0);
  mb.col.push(c, c, c);
}

/**
 * A band along the outside of a footprint, darkest (`dark`) at the wall and
 * fading out `width` metres away. The band is one continuous strip: it turns
 * outside corners as a rounded fan and is mitred at inside corners, so it has
 * neither gaps nor doubly dark overlaps there.
 *
 * `wall` gives the share (0 to 1) of a wall standing at a point of the footprint: mapped outlines
 * follow the roof, and under a porch the band fades out instead of crossing open paving.
 */
export function wallSkirt(mb: MeshBuilder, ring: Pt[], T: Terrain, wall?: (p: Pt) => number, width = 3.5, dark = 0.6) {
  const at = (x: number, y: number): number[] => [x, T.heightAt(x, y) + LIFT, -y];
  // Walls worth a strip of their own: repeated points and slivers would leave a corner with no direction.
  const r: Pt[] = [];
  for (const p of ensureCCW(ring)) if (!r.length || Math.hypot(p[0] - r[r.length - 1][0], p[1] - r[r.length - 1][1]) >= 0.3) r.push(p);
  while (r.length > 1 && Math.hypot(r[0][0] - r[r.length - 1][0], r[0][1] - r[r.length - 1][1]) < 0.3) r.pop();
  const n = r.length;
  if (n < 3) return;
  const walls = r.map((a, i) => {
    const b = r[(i + 1) % n], dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy);
    return { a, b, dx: dx / len, dy: dy / len, len };
  });
  // Corner i joins wall i - 1 to wall i: the angle turned (left, an outside corner, is positive).
  const turn = walls.map((w, i) => {
    const v = walls[(i + n - 1) % n];
    return Math.atan2(v.dx * w.dy - v.dy * w.dx, v.dx * w.dx + v.dy * w.dy);
  });
  // How far the band's outer edge is cut back along both walls of an inside corner. Never past the
  // middle of a wall, or the strip would fold over itself.
  const cut = turn.map((t, i) => (t < 0 ? Math.min(width * Math.tan(-t / 2), walls[i].len / 2, walls[(i + n - 1) % n].len / 2) : 0));
  // How much wall stands at each cross-section: every 6 m at most, or every 2 m to find where it ends.
  const shares = walls.map(({ a, b, len }) => {
    const steps = Math.max(1, Math.ceil(len / (wall ? 2 : 6)));
    const s = Array.from({ length: steps + 1 }, (_, k) => (wall ? wall([a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps]) : 1));
    // An edge that only sets off from a wall, out to the front of a porch roof, has no wall along it.
    return s.some(v => v <= 0) && s.filter(v => v >= 1).length < 3 ? s.map(() => 0) : s;
  });
  for (let i = 0; i < n; i++) { // both edges at a corner fade to the same value there
    const v = shares[(i + n - 1) % n], w = shares[i];
    v[v.length - 1] = w[0] = Math.min(v[v.length - 1], w[0]);
  }
  for (let i = 0; i < n; i++) {
    const { a, b, dx, dy, len } = walls[i];
    // Outward normal of a CCW ring is to the right of the edge direction.
    const nx = dy * width, ny = -dx * width;
    const from = cut[i], to = len - cut[(i + 1) % n];
    const share = shares[i], steps = share.length - 1;
    for (let k = 0, next: number; k < steps; k = next) {
      next = k + 1;
      if (wall) while (next < steps && next - k < 3 && share[next] === share[k] && share[next + 1] === share[k]) next++;
      if (share[k] <= 0 && share[next] <= 0) continue;
      const c0 = 1 - (1 - dark) * share[k], c1 = 1 - (1 - dark) * share[next];
      const t0 = k / steps, t1 = next / steps, s0 = from + (to - from) * t0, s1 = from + (to - from) * t1;
      const P0 = at(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), P1 = at(a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1);
      const Q0 = at(a[0] + dx * s0 + nx, a[1] + dy * s0 + ny), Q1 = at(a[0] + dx * s1 + nx, a[1] + dy * s1 + ny);
      push(mb, P0, c0); push(mb, Q0, 1); push(mb, Q1, 1);
      push(mb, P0, c0); push(mb, Q1, 1); push(mb, P1, c1);
    }
    if (turn[i] < 0.01 || share[0] <= 0) continue;
    // The fan from the previous wall's normal round to this one's.
    const C = at(a[0], a[1]), segs = Math.ceil(turn[i] / (Math.PI / 4) - 0.01), a1 = Math.atan2(ny, nx), a0 = a1 - turn[i];
    const rim = (k: number) => { const g = a0 + (a1 - a0) * k / segs; return at(a[0] + Math.cos(g) * width, a[1] + Math.sin(g) * width); };
    for (let k = 0; k < segs; k++) { push(mb, C, 1 - (1 - dark) * share[0]); push(mb, rim(k), 1); push(mb, rim(k + 1), 1); }
  }
}

/**
 * A soft elliptical shadow centred at map point (x, y): uniformly `dark` over
 * half-extents hx (local x, see `yaw`, a rotation about +y as used for
 * instances) and hy (local z), fading to nothing `fade` metres beyond.
 */
export function blob(mb: MeshBuilder, x: number, y: number, hx: number, hy: number, yaw: number, T: Terrain, dark = 0.5, seg = 12, fade = 1) {
  // Instance yaw rotates local +z (map -north) about +y; local x/z axes in map coordinates:
  const c = Math.cos(yaw), s = Math.sin(yaw);
  const at = (lx: number, lz: number): number[] => {
    const wx = x + lx * c + lz * s, wz = -y - lx * s + lz * c;
    return [wx, T.heightAt(wx, -wz) + LIFT, wz];
  };
  const C = at(0, 0);
  for (let k = 0; k < seg; k++) {
    const a0 = (k / seg) * Math.PI * 2, a1 = ((k + 1) / seg) * Math.PI * 2;
    const i0 = at(Math.cos(a0) * hx, Math.sin(a0) * hy), i1 = at(Math.cos(a1) * hx, Math.sin(a1) * hy);
    const o0 = at(Math.cos(a0) * (hx + fade), Math.sin(a0) * (hy + fade)), o1 = at(Math.cos(a1) * (hx + fade), Math.sin(a1) * (hy + fade));
    push(mb, C, dark); push(mb, i1, dark); push(mb, i0, dark);
    push(mb, i0, dark); push(mb, i1, dark); push(mb, o1, 1);
    push(mb, i0, dark); push(mb, o1, 1); push(mb, o0, 1);
  }
}

/**
 * `blob` for parked cars, which are drawn by the hundred: a rectangle of four triangles meeting in
 * the middle. The middle's value is below 0 (the shader stops at 0), chosen so that the shade
 * is `dark` at the car's sides and gone `fade` metres beyond them.
 */
export function boxShadow(mb: MeshBuilder, x: number, y: number, hx: number, hz: number, yaw: number, T: Terrain, dark: number, fade: number) {
  const c = Math.cos(yaw), s = Math.sin(yaw), X = hx + fade, Z = hz + fade;
  const at = (lx: number, lz: number): number[] => {
    const wx = x + lx * c + lz * s, wz = -y - lx * s + lz * c;
    return [wx, T.heightAt(wx, -wz) + LIFT, wz];
  };
  const mid = at(0, 0), o = [at(-X, -Z), at(-X, Z), at(X, Z), at(X, -Z)], deep = 1 - (1 - dark) * X / fade;
  for (let k = 0; k < 4; k++) { push(mb, mid, deep); push(mb, o[k], 1); push(mb, o[(k + 1) % 4], 1); }
}

/** A flat contact-shadow blob in local coordinates (x right, z forward) at y = 0, for a moving object such as the cart. */
export function blobGeometry(hx: number, hz: number, dark = 0.45) {
  const mb = new MeshBuilder();
  blob(mb, 0, 0, hx, hz, 0, { heightAt: () => -LIFT } as unknown as Terrain, dark, 20, 0.7);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(mb.pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(mb.nrm, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(mb.col, 3));
  return g;
}

/** Shared night switch (0 by day, 1 at night) for lamp pools and lit windows. */
export const nightUniform = { value: 0 };

/**
 * Warm light pools under street lamps at night: additive, brightest under the
 * head and fading out. Geometry comes from `blob` with dark = 0 (centre 0,
 * rim 1), so the brightness is 1 - vertex colour.
 */
export function lampPoolMaterial() {
  const m = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, side: THREE.DoubleSide, depthWrite: false, fog: false, toneMapped: true, blending: THREE.AdditiveBlending });
  m.onBeforeCompile = sh => {
    sh.uniforms.uNight = nightUniform;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uNight;')
      .replace('#include <color_fragment>', 'float pool = 1.0 - vColor.r; diffuseColor = vec4(vec3(1.0, 0.72, 0.42) * pool * pool * 0.2 * uNight, 1.0);');
  };
  return m;
}

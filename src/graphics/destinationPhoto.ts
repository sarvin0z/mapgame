// Photos of destinations for the dispatch cards, rendered from the game itself.
import * as THREE from 'three';
import type { CampusData, Pt } from '../world/campusData.ts';
import type { Terrain } from '../world/terrain.ts';
import type { WorldStreamer } from '../world/worldStreamer.ts';
import { pointInRing as inRing } from '../world/spatial.ts';

export interface PhotoDeps {
  data: CampusData;
  terrain: Terrain;
  streamer: WorldStreamer;
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  /** Centres the sun's shadow area on a point. */
  follow(p: THREE.Vector3): void;
  /** True while a photo may be taken (the menu is up). */
  idle(): boolean;
  /** Called after each photo: the shadow map now shows the photo's surroundings. */
  done(): void;
}

/**
 * Where to photograph `ring` (whose middle is `c`) from: a road or walk point (or, failing a
 * good one, open ground) 25-70 m from the outline, clear of walls and tree crowns, with the
 * fewest buildings, canopies and trees between it and the subject. Lots are seen from above.
 */
function viewpoint(data: CampusData, ring: Pt[], c: Pt, lot: boolean): Pt {
  const edge = (p: Pt, r: Pt[]) => { let m = Infinity; for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length], dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy || 1; const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)); m = Math.min(m, Math.hypot(a[0] + dx * t - p[0], a[1] + dy * t - p[1])); } return m; };
  const reach = Math.max(...ring.map(p => Math.hypot(p[0] - c[0], p[1] - c[1]))) + 90;
  const around = data.buildings.filter(b => !b.minH && b.outer !== ring && b.outer.some(p => Math.hypot(p[0] - c[0], p[1] - c[1]) < reach + 60));
  const trees = (data.treeList ?? data.trees.map(p => [p[0], p[1], 8, 3, 1])).filter(t => Math.hypot(t[0] - c[0], t[1] - c[1]) < reach);
  const candidates: [Pt, number][] = [];
  for (const r of data.roads) for (let i = 1; i < r.pts.length; i++) {
    const a = r.pts[i - 1], b = r.pts[i], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 8));
    for (let k = 0; k <= n; k++) candidates.push([[a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n], 0]);
  }
  for (let k = 0; k < 32; k++) for (let d = 25; d < reach; d += 10) {
    const q = k / 32 * Math.PI * 2;
    candidates.push([[c[0] + Math.cos(q) * d, c[1] + Math.sin(q) * d], 1.5]);
  }
  let best: { p: Pt; score: number } | null = null;
  for (const [p, off] of candidates) {
    if (Math.hypot(p[0] - c[0], p[1] - c[1]) > reach) continue;
    const dist = edge(p, ring);
    if (dist < (lot ? 15 : 25) || dist > 70 || inRing(p, ring)) continue;
    let score = -off - Math.abs(dist - 42) * 0.05;
    for (const b of around) {
      const roof = b.style === 'canopy';
      if (inRing(p, b.outer)) score -= 100;
      else if (!roof) score -= Math.max(0, 12 - edge(p, b.outer)) * 0.6;
    }
    const dx = c[0] - p[0], dy = c[1] - p[1], l2 = dx * dx + dy * dy || 1;
    // Sight lines to the middle and to either side of it: a building across one hides part of the subject.
    for (const side of [-0.2, 0, 0.2]) for (let t = 0.05; t < 0.95; t += 0.05) {
      const q: Pt = [p[0] + (dx - dy * side) * t, p[1] + (dy + dx * side) * t];
      if (inRing(q, ring)) break;
      const hit = around.find(b => inRing(q, b.outer));
      if (hit) score -= hit.style === 'canopy' ? 0.4 : side ? 0.5 : 1;
    }
    for (const [x, y, , r] of trees) {
      const gap = Math.hypot(x - p[0], y - p[1]) - r;
      if (gap < 4) score -= lot ? 2 : 20;
      const t = ((x - p[0]) * dx + (y - p[1]) * dy) / l2;
      if (t <= 0 || t >= 1 || inRing([x, y], ring)) continue;
      const off = Math.hypot(p[0] + dx * t - x, p[1] + dy * t - y);
      // A crown close to the camera fills far more of the picture than one by the subject.
      if (off < r + 3 * (1 - t)) score -= (lot ? 0.2 : 2) * (1.4 - t);
    }
    if (!best || score > best.score) best = { p, score };
  }
  return best?.p ?? [c[0] + 50, c[1] - 50];
}

/** Size of a photo: about twice the widest card, so it stays sharp on high-density screens. */
const WIDTH = 960, HEIGHT = 540;
/** Rendered this many times larger each way, then scaled down: smooth edges even without MSAA. */
const SUPERSAMPLE = 2;

/**
 * Returns a function that takes a photo of a destination for the dispatch cards, rendered from the game: from
 * `viewpoint`, looking at it. Drawn straight to the canvas, scaled down and read back as JPEG
 * before the browser paints, so the screen never shows it.
 */
export function destinationPhotos(o: PhotoDeps) {
  const { data, terrain, streamer, renderer, scene } = o;
  const shotCanvas = document.createElement('canvas');
  shotCanvas.width = WIDTH; shotCanvas.height = HEIGHT;
  const shotCam = new THREE.PerspectiveCamera(50, 16 / 9, 0.5, 3000);
  return async function destinationPhoto(d: { outlines: Pt[][]; kind: string }): Promise<string | null> {
    // Only while the menu is up. Each photo resizes the canvas, re-renders the shadows and draws
    // another part of the campus: about 150 ms, which while driving was a dropped-frame stutter
    // for every card still waiting for its picture.
    while (!o.idle()) await new Promise(r => setTimeout(r, 250));
    await new Promise(r => requestAnimationFrame(r));
    const ring = d.outlines[0];
    const c: Pt = [ring.reduce((t, p) => t + p[0], 0) / ring.length, ring.reduce((t, p) => t + p[1], 0) / ring.length];
    const lot = d.kind === 'lot';
    const eye = viewpoint(data, ring, c, lot);
    const gy = terrain.heightAt(c[0], c[1]);
    shotCam.position.set(eye[0], terrain.heightAt(eye[0], eye[1]) + (lot ? 14 : 4), -eye[1]);
    shotCam.lookAt(c[0], gy + (lot ? 0 : 6), -c[1]);
    shotCam.updateMatrixWorld();
    const subject = new THREE.Vector3(c[0], gy, -c[1]);
    // The surroundings are usually not loaded (the cart is elsewhere): build them for the picture.
    // Building waits too while the menu is down.
    const frame = async () => { do await new Promise(r => requestAnimationFrame(r)); while (!o.idle()); };
    await streamer.snapshot(shotCam.position, subject, frame, () => {
      o.follow(subject);
      const size = renderer.getSize(new THREE.Vector2()), pr = renderer.getPixelRatio();
      renderer.setPixelRatio(1); renderer.setSize(WIDTH * SUPERSAMPLE, HEIGHT * SUPERSAMPLE, false);
      renderer.shadowMap.needsUpdate = true;
      renderer.render(scene, shotCam);
      const g = shotCanvas.getContext('2d')!;
      g.imageSmoothingQuality = 'high';
      g.drawImage(renderer.domElement, 0, 0, WIDTH, HEIGHT);
      renderer.setPixelRatio(pr); renderer.setSize(size.x, size.y, false);
      // The shadow map now holds the photo's surroundings: bake the player's again.
      o.done();
    });
    return shotCanvas.toDataURL('image/jpeg', 0.9);
  };
}

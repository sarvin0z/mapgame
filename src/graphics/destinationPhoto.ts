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
  /** The game's camera (the streamer is pointed back at it afterwards). */
  camera: THREE.Camera;
  /** Centres the sun's shadow area on a point. */
  follow(p: THREE.Vector3): void;
  /** True while a photo may be taken (the menu is up). */
  idle(): boolean;
  /** Called after each photo: the shadow map now shows the photo's surroundings. */
  done(): void;
}

/**
 * Returns a function that takes a photo of a destination for the dispatch cards, rendered from the game: from the
 * road or walk point 25-70 m from its outline with the fewest other buildings in the
 * way, looking at it. Drawn straight to the canvas at 384x216 and read back as JPEG
 * before the browser paints, so the screen never shows it.
 */
export function destinationPhotos(o: PhotoDeps) {
  const { data, terrain, streamer, renderer, scene, camera } = o;
  const shotCanvas = document.createElement('canvas');
  shotCanvas.width = 384; shotCanvas.height = 216;
  const shotCam = new THREE.PerspectiveCamera(50, 16 / 9, 0.5, 3000);
  const solid = data.buildings.filter(b => b.style !== 'canopy' && !b.minH);
  return async function destinationPhoto(d: { outlines: Pt[][]; kind: string }): Promise<string | null> {
    // Only while the menu is up. Each photo resizes the canvas, re-renders the shadows and draws
    // another part of the campus: about 150 ms, which while driving was a dropped-frame stutter
    // for every card still waiting for its picture.
    while (!o.idle()) await new Promise(r => setTimeout(r, 250));
    await new Promise(r => requestAnimationFrame(r));
    const ring = d.outlines[0];
    const c: Pt = [ring.reduce((t, p) => t + p[0], 0) / ring.length, ring.reduce((t, p) => t + p[1], 0) / ring.length];
    const near = (p: Pt) => { let m = Infinity; for (let i = 0; i < ring.length; i++) { const a = ring[i], b = ring[(i + 1) % ring.length], dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy || 1; const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2)); m = Math.min(m, Math.hypot(a[0] + dx * t - p[0], a[1] + dy * t - p[1])); } return m; };
    const lot = d.kind === 'lot';
    let best: { p: Pt; score: number } | null = null;
    for (const r of data.roads) for (const p of r.pts) {
      const dist = near(p);
      if (dist < (lot ? 15 : 25) || dist > 70) continue;
      const nearby = solid.filter(b => Math.hypot(b.outer[0][0] - p[0], b.outer[0][1] - p[1]) < 200);
      if (nearby.some(b => inRing(p, b.outer))) continue;
      let blocked = 0;
      for (let t = 0.1; t < 0.9; t += 0.1) { const q: Pt = [p[0] + (c[0] - p[0]) * t, p[1] + (c[1] - p[1]) * t]; if (!inRing(q, ring) && nearby.some(b => b.outer !== ring && inRing(q, b.outer))) blocked++; }
      const score = -blocked * 3 - Math.abs(dist - 42) * 0.05;
      if (!best || score > best.score) best = { p, score };
    }
    const eye = best?.p ?? [c[0] + 50, c[1] - 50];
    const gy = terrain.heightAt(c[0], c[1]);
    shotCam.position.set(eye[0], terrain.heightAt(eye[0], eye[1]) + (lot ? 14 : 4), -eye[1]);
    shotCam.lookAt(c[0], gy + (lot ? 0 : 6), -c[1]);
    shotCam.updateMatrixWorld();
    streamer.update(shotCam.position, 0);
    o.follow(new THREE.Vector3(c[0], gy, -c[1]));
    const size = renderer.getSize(new THREE.Vector2()), pr = renderer.getPixelRatio();
    renderer.setPixelRatio(1); renderer.setSize(384, 216, false);
    renderer.shadowMap.needsUpdate = true;
    renderer.render(scene, shotCam);
    shotCanvas.getContext('2d')!.drawImage(renderer.domElement, 0, 0, 384, 216);
    renderer.setPixelRatio(pr); renderer.setSize(size.x, size.y, false);
    streamer.update(camera.position, 0);
    // The shadow map now holds the photo's surroundings: bake the player's again.
    o.done();
    return shotCanvas.toDataURL('image/jpeg', 0.86);
  };
}

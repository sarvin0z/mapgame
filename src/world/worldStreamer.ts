// Streams campus chunks in and out of the scene around a focus point.
// Chunk meshes are built on demand (budgeted per frame), prepared for the GPU a little at a
// time (shader programs compiled in the background, vertex data uploaded in slices) and only
// then shown; they are disposed when far away, so GPU memory holds only the neighbourhood
// of the camera.
import * as THREE from 'three';
import { showThinParts } from './buildingModels.ts';
import type { ChunkContent } from './chunks.ts';
import { CHUNK_SIZE } from './chunks.ts';
import { buildProbe, buildChunk, buildChunkSteps, lodReach, type BuiltChunk, type CampusMaterials, type WorldContext } from './campusBuilder.ts';

export interface StreamSettings {
  viewDistance: number;
  detailDistance: number;
  nearDistance: number;
  /** Detailed tree crowns within this distance; light crowns beyond. */
  treeFullDistance?: number;
  /** Full parked-car models within this distance; box stand-ins beyond. */
  carFullDistance?: number;
}

/** A built chunk that is not in the scene yet (see WorldStreamer.prepare). */
interface Preparing {
  key: string;
  b: BuiltChunk;
  far: boolean;
  /** Holds the chunk's groups while they are outside the scene. */
  holder: THREE.Group;
  stage: 'compile' | 'compiling' | 'upload';
  /** Meshes whose vertex data is not on the GPU yet. */
  queue: THREE.Mesh[];
}

/** Photos (see `snapshot`): full detail this close to the camera or subject, the far level out to the reach. */
const SNAPSHOT_FULL = 120;
const SNAPSHOT_REACH = 450;

/** Vertex data sent to the GPU per frame while a chunk is being prepared. */
const UPLOAD_BYTES_PER_FRAME = 400_000;

export class WorldStreamer {
  readonly root = new THREE.Group();
  private built = new Map<string, BuiltChunk>();
  /** Chunk being built across frames. */
  private building: { key: string; far: boolean; it: Generator<void, BuiltChunk, void> } | null = null;
  /** Built chunks waiting for their shader programs and vertex data, oldest first. */
  private preparing: Preparing[] = [];
  /** Milliseconds per frame spent building chunks while streaming. */
  buildBudgetMs = 4;
  /** Last focus point (map metres). */
  private lastFocus: [number, number] = [0, 0];
  /** Longest single build step seen (diagnostics: a step longer than a frame is a hitch). */
  slowStep = { ms: 0, at: '' };
  slowByStage: Record<string, number> = {};
  /** `pending`: chunks still to build for the last focus; `preparing`: built, not yet shown. */
  stats = { loaded: 0, visible: 0, detailVisible: 0, nearVisible: 0, preparing: 0, pending: 0 };
  /**
   * A chunk appearing or changing within this distance (m) of the focus changes the baked sun
   * shadows; set to the shadow area's half-width plus a chunk. Further ones never trigger a re-bake.
   */
  shadowReach = 280;

  constructor(private chunks: Map<string, ChunkContent>, private mats: CampusMaterials, private ctx: WorldContext, public settings: StreamSettings) {
    this.root.name = 'campus';
  }

  /** Chunks built at the far level (buildings and coarse ground only). */
  private far = new Map<string, boolean>();
  /** Bumped whenever chunk content near the focus changes (for re-baking the sun shadows). */
  version = 0;

  /** Chunks within `reach` m of map point (x, y) that are not yet shown in full detail. */
  missing(x: number, y: number, reach: number) {
    let n = 0;
    for (const [key, c] of this.chunks)
      if (Math.hypot(c.center[0] - x, c.center[1] - y) - CHUNK_SIZE * 0.7 < reach && this.far.get(key) !== false) n++;
    return n;
  }

  update(focus: THREE.Vector3, buildBudget = 2) {
    const fx = focus.x, fy = -focus.z;
    this.lastFocus = [fx, fy];
    const unload = this.settings.viewDistance + CHUNK_SIZE * 1.5;
    // Full detail within the detail range (plus a margin to build ahead), far level beyond,
    // and back to far once well past it (hysteresis keeps chunks from flapping).
    const fullR = this.settings.detailDistance + 60, downR = this.settings.detailDistance + 260;
    lodReach.trees.value = this.settings.treeFullDistance ?? 90;
    lodReach.cars.value = this.settings.carFullDistance ?? lodReach.trees.value * 0.75;
    const pending: [number, string, ChunkContent, boolean][] = [];
    // A chunk already built at the wanted level and waiting to be shown is not built again.
    const underway = (key: string, far: boolean) => this.preparing.some(p => p.key === key && p.far === far) || (this.building?.key === key && this.building.far === far);
    let visible = 0, detailVisible = 0, nearVisible = 0;
    for (const [key, c] of this.chunks) {
      const d = Math.hypot(c.center[0] - fx, c.center[1] - fy) - CHUNK_SIZE * 0.7;
      const b = this.built.get(key);
      if (b) {
        if (d > unload) { this.dispose(b); this.built.delete(key); this.far.delete(key); continue; }
        const isFar = this.far.get(key)!;
        if (isFar && d < fullR) { if (!underway(key, false)) pending.push([d, key, c, false]); }
        else if (!isFar && d > downR) { if (!underway(key, true)) pending.push([d + 1e5, key, c, true]); }
        this.show(b, isFar, d, fx, fy);
        if (d < this.settings.viewDistance) visible++;
        if (b.detail.visible) detailVisible++;
        if (b.near.visible) nearVisible++;
      } else if (d < this.settings.viewDistance) {
        const far = d >= fullR;
        if (!underway(key, far)) pending.push([d, key, c, far]);
      }
    }
    pending.sort((a, b) => a[0] - b[0]);
    const toBuild = pending.length + (this.building ? 1 : 0);
    if (buildBudget === Infinity) {
      // At startup (and for screenshots) the full-detail chunks around the focus are built
      // and shown at once; the far ones (horizon) stream in over the next frames.
      for (const [, key, c, far] of pending) if (!far) this.install(key, buildChunk(c, this.mats, this.ctx, false), false);
    } else if (buildBudget > 0) {
      // Time-sliced: continue the chunk in progress, then start the most urgent pending one.
      const t0 = performance.now();
      while (performance.now() - t0 < this.buildBudgetMs * 0.5) {
        if (!this.building) {
          const next = pending.shift();
          if (!next) break;
          this.building = { key: next[1], far: next[3], it: buildChunkSteps(next[2], this.mats, this.ctx, next[3]) };
        }
        const ts = performance.now();
        const r = this.building.it.next();
        const step = performance.now() - ts;
        if (step > this.slowStep.ms) this.slowStep = { ms: step, at: this.building.key + (this.building.far ? ' far ' : ' full ') + buildProbe.stage };
        if (step > 8) this.slowByStage[buildProbe.stage] = Math.max(this.slowByStage[buildProbe.stage] ?? 0, Math.round(step));
        if (r.done) { this.enqueue(this.building.key, r.value, this.building.far); this.building = null; }
      }
    }
    this.stats = { loaded: this.built.size, visible, detailVisible, nearVisible, preparing: this.preparing.length, pending: toBuild };
  }

  /** Queues a built chunk for GPU preparation; it enters the scene when that is done. */
  private enqueue(key: string, b: BuiltChunk, far: boolean) {
    // A newer build of the same chunk replaces one still waiting.
    const stale = this.preparing.findIndex(p => p.key === key);
    if (stale >= 0) { this.dispose(this.preparing[stale].b); this.preparing.splice(stale, 1); }
    const holder = new THREE.Group();
    holder.add(...Object.values(b));
    holder.updateMatrixWorld(true);
    // While it waits, every mesh is hidden; `prepare` shows a few at a time to draw them once.
    const queue: THREE.Mesh[] = [];
    holder.traverse(o => { if ((o as THREE.Mesh).isMesh) { o.visible = false; queue.push(o as THREE.Mesh); } });
    this.preparing.push({ key, b, far, holder, stage: 'compile', queue });
  }

  /** Puts a built chunk in the scene, replacing any earlier build of it. */
  private install(key: string, b: BuiltChunk, far: boolean) {
    const old = this.built.get(key);
    if (old) this.dispose(old);
    // Hidden until the next visibility pass decides which levels to show.
    for (const g of Object.values(b)) { g.visible = false; g.traverse((o: THREE.Object3D) => { if ((o as THREE.Mesh).isMesh) o.visible = true; }); }
    this.built.set(key, b);
    this.far.set(key, far);
    this.root.add(...Object.values(b));
    // Chunk content never moves: compute its world matrices once and skip it in the
    // per-frame matrix update (thousands of static objects).
    for (const g of Object.values(b)) {
      g.updateMatrixWorld(true);
      g.traverse((o: THREE.Object3D) => { o.matrixAutoUpdate = false; o.matrixWorldAutoUpdate = false; });
    }
    const c = this.chunks.get(key)!;
    if (Math.hypot(c.center[0] - this.lastFocus[0], c.center[1] - this.lastFocus[1]) < this.shadowReach) this.version++;
  }

  /**
   * One frame's worth of GPU preparation for the oldest waiting chunk; call once per frame,
   * before the frame is drawn. A chunk shown the moment it was built used to stall the frame:
   * every shader program it needed for the first time was compiled on the spot, all its vertex
   * data went to the GPU at once, and the graphics driver built its own variant of a shader the
   * first time a material met a new mesh layout (40-290 ms each). Here the chunk's programs are
   * compiled in the background first (`compileAsync`), then its meshes are drawn once, a slice
   * per frame, into a single pixel with the real materials and lights, and only then does it
   * enter the scene, with nothing left to do on its first visible frame.
   */
  prepare(renderer: THREE.WebGLRenderer, camera: THREE.Camera, scene: THREE.Scene) {
    const p = this.preparing[0];
    if (!p) return;
    if (p.stage === 'compile') {
      p.stage = 'compiling';
      const done = () => { if (p.stage === 'compiling') p.stage = 'upload'; };
      renderer.compileAsync(p.holder, camera, scene).then(done, done);
      return;
    }
    if (p.stage === 'compiling') return;
    const slice: THREE.Mesh[] = [];
    let bytes = 0;
    while (p.queue.length && bytes < UPLOAD_BYTES_PER_FRAME) {
      const m = p.queue.pop()!;
      slice.push(m);
      bytes += vertexBytes(m);
    }
    for (const g of Object.values(p.b)) g.visible = true;
    scene.add(p.holder);
    drawOnce(renderer, camera, scene, p.holder, slice);
    scene.remove(p.holder);
    if (!p.queue.length) {
      this.preparing.shift();
      p.holder.clear();
      this.install(p.key, p.b, p.far);
    }
  }

  /**
   * Draws everything that is loaded once, every level of detail included, so that nothing in
   * the starting area is drawn for the first time while driving. For the loading screen.
   */
  warmDraw(renderer: THREE.WebGLRenderer, camera: THREE.Camera, scene: THREE.Scene) {
    const groups: [THREE.Object3D, boolean][] = [];
    const meshes: THREE.Mesh[] = [];
    for (const b of this.built.values()) for (const g of Object.values(b)) {
      groups.push([g, g.visible]);
      g.visible = true;
      g.traverse((o: THREE.Object3D) => { if ((o as THREE.Mesh).isMesh) { meshes.push(o as THREE.Mesh); o.visible = false; } });
    }
    drawOnce(renderer, camera, scene, this.root, meshes, true);
    for (const m of meshes) m.visible = true;
    for (const [g, v] of groups) g.visible = v;
  }

  /**
   * Draws objects that are not in the scene (the building model templates) once, into one
   * pixel, so their textures, vertex data and shader variants are ready before play.
   */
  warmObjects(renderer: THREE.WebGLRenderer, camera: THREE.Camera, scene: THREE.Scene, objects: THREE.Object3D[]) {
    const holder = new THREE.Group();
    const meshes: THREE.Mesh[] = [];
    for (const o of objects) { holder.add(o); o.traverse((q: THREE.Object3D) => { if ((q as THREE.Mesh).isMesh) meshes.push(q as THREE.Mesh); }); }
    scene.add(holder);
    drawOnce(renderer, camera, scene, holder, meshes, true);
    for (const m of meshes) m.visible = true;
    scene.remove(holder);
    holder.clear();
  }

  /**
   * Draws the campus around `center` as seen from `eye`, wherever the focus is: for photos of
   * places the player is nowhere near. Chunks missing there (or loaded only at the far level)
   * are built for this one picture, a few per frame (`pause` waits for the next frame); then,
   * with no frame in between, they are shown, `draw` renders, and they are freed again. The
   * loaded chunks stay: moving the focus there instead would throw them away.
   */
  async snapshot(eye: THREE.Vector3, center: THREE.Vector3, pause: () => Promise<unknown>, draw: () => void) {
    const from = (key: string, p: THREE.Vector3) => { const c = this.chunks.get(key)!.center; return Math.hypot(c[0] - p.x, c[1] + p.z) - CHUNK_SIZE * 0.7; };
    const near = (key: string) => Math.min(from(key, eye), from(key, center));
    const temps = new Map<string, { b: BuiltChunk; far: boolean }>();
    let t0 = performance.now();
    for (const [key, c] of this.chunks) {
      const d = near(key);
      if (d >= SNAPSHOT_REACH) continue;
      const far = d >= SNAPSHOT_FULL;
      if (this.built.has(key) && (far || !this.far.get(key))) continue;
      const it = buildChunkSteps(c, this.mats, this.ctx, far);
      let r = it.next();
      for (; !r.done; r = it.next()) if (performance.now() - t0 > this.buildBudgetMs * 3) { await pause(); t0 = performance.now(); }
      temps.set(key, { b: r.value, far });
    }
    lodReach.trees.value = this.settings.treeFullDistance ?? 90;
    lodReach.cars.value = this.settings.carFullDistance ?? lodReach.trees.value * 0.75;
    for (const [key, b] of this.built) {
      if (temps.has(key)) for (const g of Object.values(b)) g.visible = false;
      else this.show(b, this.far.get(key)!, near(key), eye.x, -eye.z);
    }
    for (const [key, t] of temps) {
      this.root.add(...Object.values(t.b));
      this.show(t.b, t.far, near(key), eye.x, -eye.z);
    }
    try { draw(); } finally {
      for (const t of temps.values()) this.dispose(t.b);
      // The loaded chunks' levels of detail for the real focus again (builds nothing).
      this.update(new THREE.Vector3(this.lastFocus[0], 0, -this.lastFocus[1]), 0);
    }
  }

  /** Shows a chunk's levels of detail for a viewer at map point (fx, fy), `d` metres from it. */
  private show(b: BuiltChunk, isFar: boolean, d: number, fx: number, fy: number) {
    const v = d < this.settings.viewDistance;
    b.base.visible = v;
    showThinParts(b.base, fx, fy);
    b.detail.visible = v && d < this.settings.detailDistance;
    b.near.visible = v && d < this.settings.nearDistance;
    b.mid.visible = b.detail.visible && !b.near.visible;
    b.coarse.visible = v && !b.near.visible;
    // A far-level chunk inside the detail range (awaiting its rebuild) keeps its tree blobs.
    b.farOnly.visible = v && (!b.detail.visible || isFar);
    b.trees.visible = b.detail.visible;
    if (b.trees.visible) for (const m of b.trees.children) {
      // Detailed cell meshes are drawn while any of their trees or cars could be within the
      // switch distance; the shader then picks, per instance, which version shows.
      const cell = m.userData.cell as [number, number] | undefined;
      m.visible = !cell || Math.hypot(cell[0] - fx, cell[1] - fy) < lodReach[m.userData.reach as 'trees' | 'cars'].value + (m.userData.radius as number);
    }
  }

  /** Builds everything within view distance immediately (used at startup). */
  warm(focus: THREE.Vector3) { this.update(focus, Infinity); this.update(focus, 0); }

  private dispose(b: BuiltChunk) {
    for (const g of Object.values(b)) {
      g.traverse((o: THREE.Object3D) => {
        // Instanced prop geometries are shared between chunks; only free per-chunk ones.
        if (o instanceof THREE.InstancedMesh) o.dispose();
        // Building models share geometry with their loaded template; never dispose those.
        else if (o instanceof THREE.Mesh && !o.userData.shared) o.geometry.dispose();
      });
      g.removeFromParent();
    }
  }
}

function vertexBytes(m: THREE.Mesh): number {
  const g = m.geometry;
  let bytes = (g.index?.array as Uint32Array | null | undefined)?.byteLength ?? 0;
  for (const a of Object.values(g.attributes)) bytes += ((a as THREE.BufferAttribute).array as Float32Array | null)?.byteLength ?? 0;
  const im = m as THREE.InstancedMesh;
  if (im.isInstancedMesh) bytes += (im.instanceMatrix.array as Float32Array).byteLength;
  return bytes;
}

/**
 * Draws `meshes` (under `root`, which is in `scene`) once into one pixel of the canvas, with
 * the scene's lights and nothing else of the scene. That makes three.js upload their vertex
 * data and makes the driver finish the shaders for them. The meshes are left hidden.
 * `shadows`: also draw them into the sun's shadow map.
 */
function drawOnce(renderer: THREE.WebGLRenderer, camera: THREE.Camera, scene: THREE.Scene, root: THREE.Object3D, meshes: THREE.Mesh[], shadows = false) {
  const others = scene.children.filter(o => o !== root && o.visible && !(o as THREE.Light).isLight);
  for (const o of others) o.visible = false;
  const culled: THREE.Mesh[] = [];
  for (const m of meshes) { m.visible = true; if (m.frustumCulled) { m.frustumCulled = false; culled.push(m); } }
  const sm = renderer.shadowMap, needs = sm.needsUpdate, auto = sm.autoUpdate;
  sm.autoUpdate = false;
  sm.needsUpdate = shadows;
  renderer.setScissor(0, 0, 1, 1);
  renderer.setScissorTest(true);
  renderer.render(scene, camera);
  renderer.setScissorTest(false);
  sm.needsUpdate = needs || shadows;
  sm.autoUpdate = auto;
  for (const m of meshes) m.visible = false;
  for (const m of culled) m.frustumCulled = true;
  for (const o of others) o.visible = true;
}

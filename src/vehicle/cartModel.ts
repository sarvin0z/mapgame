// Campus EMS cart. Geometry comes from public/models/uemr_cart.glb, built
// by blender/build_cart.py from photos of the cart (The Retrograde, 2026-08-21,
// and the user's 2026 front, rear and side photos). This module paints the
// livery (front cowl, rear fenders, windshield banner) as textures, gives the
// seats a quilted vinyl texture, clones the wheel onto the four hubs, merges
// the ~100 meshes into a few draw calls and creates the lights.
// Local frame: +z forward, +x left (driver side), +y up, ground at y = 0.
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { blobGeometry, occlusionMaterial } from '../world/occlusion.ts';
import { LAYER } from '../world/campusBuilder.ts';
import type { GolfCartConfig } from './config.ts';

export interface CartModel {
  root: THREE.Group;
  contactShadow: THREE.Mesh;
  wheels: THREE.Group[]; // FL, FR, RL, RR; each holds a 'spin' child
  /** Every emergency LED head, drawn as one mesh plus one glow mesh. */
  leds: LedHeads;
  headlightMat: THREE.MeshStandardMaterial;
  brakeMat: THREE.MeshStandardMaterial;
  /** Light cast by the front dual-color heads; its color follows the flash phase. */
  /** Red/blue wash the beacons throw on the ground ahead of and behind the cart (see below). */
  frontGlow: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  rearGlow: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>;
  headlight: THREE.SpotLight;
  steeringWheel?: THREE.Object3D;
  steeringRest?: THREE.Quaternion;
  /** Driver eye point in cart-local coordinates. */
  driverEye: THREE.Vector3;
}

const GREEN = '#0f7a3e', ORANGE = '#e8702a', SEAL_BLUE = '#1d4fa3';

function canvasTexture(w: number, h: number, draw: (g: CanvasRenderingContext2D) => void, transparent = false) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  if (!transparent) { g.fillStyle = '#f1f2ef'; g.fillRect(0, 0, w, h); }
  draw(g);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.flipY = false; // glTF UVs have their origin at the top left
  return t;
}

/**
 * UEMR seal: green ring with lettering, orange inner ring, Star of Life, "CAMPUS EMS" banner.
 */
function drawSeal(g: CanvasRenderingContext2D, cx: number, cy: number, R: number) {
  g.fillStyle = GREEN;
  g.beginPath(); g.arc(cx, cy, R, 0, Math.PI * 2); g.fill();
  g.fillStyle = '#f7f4ea'; g.beginPath(); g.arc(cx, cy, R * 0.74, 0, Math.PI * 2); g.fill();
  g.strokeStyle = ORANGE; g.lineWidth = R * 0.07; g.beginPath(); g.arc(cx, cy, R * 0.78, 0, Math.PI * 2); g.stroke();
  // The banner lies across the foot of the ring, with a pale edge.
  g.fillStyle = GREEN; g.strokeStyle = '#f7f4ea'; g.lineWidth = R * 0.025; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(cx - R * 1.25, cy + R * 0.55); g.lineTo(cx + R * 1.25, cy + R * 0.55); g.lineTo(cx + R * 1.05, cy + R * 1.15); g.lineTo(cx - R * 1.05, cy + R * 1.15); g.closePath(); g.fill(); g.stroke();
  const arcText = (text: string, start: number, end: number, flip: boolean) => {
    g.save();
    g.fillStyle = '#ffffff';
    g.font = `bold ${Math.round(R * 0.125)}px Arial, sans-serif`;
    g.textAlign = 'center'; g.textBaseline = 'middle';
    for (let i = 0; i < text.length; i++) {
      const a = start + (end - start) * (i + 0.5) / text.length;
      g.save();
      g.translate(cx + Math.cos(a) * R * 0.88, cy + Math.sin(a) * R * 0.88);
      g.rotate(a + (flip ? -Math.PI / 2 : Math.PI / 2));
      g.fillText(text[i], 0, 0);
      g.restore();
    }
    g.restore();
  };
  arcText('UNIVERSITY EMERGENCY MEDICAL RESPONSE', Math.PI * 0.86, Math.PI * 2.14, false);
  g.fillStyle = '#ffffff';
  g.font = `bold ${Math.round(R * 0.26)}px Arial, sans-serif`;
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillText('CAMPUS EMS', cx, cy + R * 0.86);
  g.save();
  g.translate(cx, cy - R * 0.05);
  g.fillStyle = SEAL_BLUE;
  const s = R / 100;
  for (let i = 0; i < 3; i++) { g.save(); g.rotate(i * Math.PI / 3); g.fillRect(-12 * s, -44 * s, 24 * s, 88 * s); g.restore(); }
  g.fillStyle = '#ffffff';
  g.fillRect(-2.5 * s, -36 * s, 5 * s, 72 * s);
  g.lineWidth = 3 * s; g.strokeStyle = '#ffffff';
  g.beginPath();
  for (let t = 0; t <= 1; t += 0.05) { const y = -28 * s + t * 56 * s, x = Math.sin(t * Math.PI * 3) * 8 * s; t ? g.lineTo(x, y) : g.moveTo(x, y); }
  g.stroke();
  g.restore();
}

/**
 * Front-cowl livery in the cowl's front-projected UVs: u = (x + 0.6) / 1.2,
 * v = (y - 0.55) / 0.5, 1 px = 1 mm, seen from the front (image left = cart's right).
 */
export function frontLivery() {
  const W = 1200, H = 500;
  const X = (x: number) => (x + 0.6) * 1000, Y = (y: number) => H - (y - 0.55) * 1000;
  return canvasTexture(W, H, g => {
    // Stripes rising from the headlight pods, leaning outward: orange inboard, green outboard.
    const band = (s: number, x0: number, x1: number, w: number, color: string) => {
      g.fillStyle = color;
      g.beginPath();
      g.moveTo(X(s * x0), Y(0.78)); g.lineTo(X(s * (x0 + w)), Y(0.78));
      g.lineTo(X(s * (x1 + w)), Y(1.02)); g.lineTo(X(s * x1), Y(1.02));
      g.closePath(); g.fill();
    };
    for (const s of [-1, 1]) {
      band(s, 0.165, 0.215, 0.026, ORANGE);
      band(s, 0.205, 0.262, 0.048, GREEN);
    }
    drawSeal(g, X(0), Y(0.885), 82);
    g.fillStyle = GREEN;
    g.textAlign = 'center';
    g.font = 'bold 26px Georgia, serif';
    g.fillText('EMERGENCY', X(0), Y(0.74));
  });
}

/** Rear-fender livery: u runs front to back along each side (0.86 m), v = (y - 0.58) / 0.22. */
export function rearLivery() {
  const W = 860, H = 220;
  const U = (u: number) => u * W, Y = (y: number) => H - (y - 0.58) * 1000;
  return canvasTexture(W, H, g => {
    g.fillStyle = GREEN; g.fillRect(U(0.04), Y(0.69), U(0.7), 9);
    g.fillStyle = ORANGE; g.fillRect(U(0.04), Y(0.675), U(0.7), 24);
    g.fillStyle = '#16301f';
    g.textAlign = 'center';
    g.font = 'bold 22px Georgia, serif';
    g.fillText('EMERGENCY', U(0.33), Y(0.75));
    drawSeal(g, U(0.8), Y(0.745), 30);
  });
}

/** Windshield banner, white letters on clear glass, readable from the front. */
export function windshieldBanner() {
  return canvasTexture(1000, 70, g => {
    g.fillStyle = 'rgba(255,255,255,0.92)';
    g.font = 'bold 46px Georgia, serif';
    g.textBaseline = 'middle';
    g.textAlign = 'center'; g.fillText('DIAL 911', 500, 38);
  }, true);
}

/** Diamond-quilted black vinyl with stitch lines; tiles every 0.12 m. */
function vinylTexture() {
  const t = canvasTexture(128, 128, g => {
    g.fillStyle = '#2a2b2e'; g.fillRect(0, 0, 128, 128);
    const grd = g.createRadialGradient(64, 64, 4, 64, 64, 70);
    grd.addColorStop(0, 'rgba(255,255,255,0.10)'); grd.addColorStop(1, 'rgba(0,0,0,0.25)');
    g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
    g.strokeStyle = 'rgba(0,0,0,0.6)'; g.lineWidth = 3;
    g.beginPath(); g.moveTo(0, 64); g.lineTo(64, 0); g.lineTo(128, 64); g.lineTo(64, 128); g.closePath(); g.stroke();
    g.strokeStyle = 'rgba(160,160,160,0.25)'; g.lineWidth = 1; g.setLineDash([3, 3]);
    g.beginPath(); g.moveTo(4, 64); g.lineTo(64, 4); g.lineTo(124, 64); g.lineTo(64, 124); g.closePath(); g.stroke();
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

/** Box-projected UVs (meters / tile) for meshes exported without UVs. */
function boxUV(geo: THREE.BufferGeometry, tile: number) {
  const pos = geo.attributes.position, nrm = geo.attributes.normal;
  const uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    const ax = Math.abs(nrm.getX(i)), ay = Math.abs(nrm.getY(i)), az = Math.abs(nrm.getZ(i));
    const [u, v] = ax >= ay && ax >= az ? [pos.getZ(i), pos.getY(i)] : ay >= az ? [pos.getX(i), pos.getZ(i)] : [pos.getX(i), pos.getY(i)];
    uv[i * 2] = u / tile; uv[i * 2 + 1] = v / tile;
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}

/** One mesh from `list`, in `root`'s frame, with `uvOf` (when given) moving each mesh's UVs. */
function combine(root: THREE.Object3D, list: THREE.Mesh[], mat: THREE.Material, uvOf?: (m: THREE.Mesh, u: number, v: number) => [number, number]) {
  root.updateMatrixWorld(true);
  const inv = root.matrixWorld.clone().invert();
  const merged = mergeGeometries(list.map(m => {
    const g = m.geometry.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld));
    for (const k of Object.keys(g.attributes)) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k);
    if (!g.attributes.uv) g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
    const uv = g.attributes.uv;
    if (uvOf) for (let i = 0; i < uv.count; i++) uv.setXY(i, ...uvOf(m, uv.getX(i), uv.getY(i)));
    return g;
  }));
  if (!merged) throw new Error('cart parts could not be merged');
  const out = new THREE.Mesh(merged, mat);
  out.castShadow = list.some(m => m.castShadow);
  out.receiveShadow = list.some(m => m.receiveShadow);
  for (const m of list) m.removeFromParent();
  root.add(out);
  return out;
}

const meshesUnder = (root: THREE.Object3D) => {
  const out: THREE.Mesh[] = [];
  root.traverse(o => { if ((o as THREE.Mesh).isMesh) out.push(o as THREE.Mesh); });
  return out;
};
const matName = (m: THREE.Mesh) => (m.material as THREE.Material).name;

/** The parts with one plain colour each. They share a material that looks its colour up in a table. */
const PLAIN = ['AED', 'Frame', 'Battery', 'Black_Plastic', 'Panel', 'Fabric', 'Steel', 'Amber', 'Rim', 'Rim_Machined', 'Tire'];

function plainMaterial(mats: Map<string, THREE.MeshStandardMaterial>) {
  const n = 16, color = new Uint8Array(n * 4).fill(255), surface = new Uint8Array(n * 4).fill(255);
  PLAIN.forEach((name, i) => {
    const m = mats.get(name);
    if (!m) return;
    const c = m.color.clone().add(m.emissive).convertLinearToSRGB();
    color.set([c.r, c.g, c.b].map(v => Math.round(Math.min(1, v) * 255)), i * 4);
    surface.set([255, Math.round(m.roughness * 255), Math.round(m.metalness * 255)], i * 4); // as glTF: green rough, blue metal
  });
  const table = (px: Uint8Array) => { const t = new THREE.DataTexture(px, n, 1); t.needsUpdate = true; return t; };
  const map = table(color), rm = table(surface);
  map.colorSpace = THREE.SRGBColorSpace;
  const mat = new THREE.MeshStandardMaterial({ name: 'Cart_Plain', map, roughnessMap: rm, metalnessMap: rm, roughness: 1, metalness: 1, side: THREE.DoubleSide });
  return {
    mat,
    uvOf: (m: THREE.Mesh): [number, number] => {
      const i = PLAIN.indexOf(matName(m));
      if (i < 0) throw new Error(`cart part with material ${matName(m)} has no plain colour`);
      return [(i + 0.5) / n, 0.5];
    },
  };
}

/** Front and rear livery on one sheet, so every white panel is one draw call. */
function paintSheet() {
  const front = frontLivery(), rear = rearLivery();
  const a = front.image as HTMLCanvasElement, b = rear.image as HTMLCanvasElement, W = a.width, top = a.height + 16, H = top + b.height + 16;
  const map = canvasTexture(W, H, g => { g.drawImage(a, 0, 0); g.drawImage(b, 0, top); });
  const uvOf = (m: THREE.Mesh, u: number, v: number): [number, number] => {
    const cu = Math.min(1, Math.max(0, u)), cv = Math.min(1, Math.max(0, v));
    return matName(m) === 'Cowl' ? [cu, cv * a.height / H] : matName(m) === 'RearBody' ? [cu * b.width / W, (top + cv * b.height) / H] : [0.95, (top + 100) / H];
  };
  return { map, uvOf };
}

/**
 * The emergency LED heads: driver's side (x > 0, the cart frame's left) red, passenger side
 * blue, as on US emergency vehicles. Every lens is in one mesh whose UVs point at the head's
 * texel in a small table of light levels, and every glow is a camera-facing quad in a second
 * mesh, so flashing them writes a few numbers and costs two draw calls, not two per head.
 */
export class LedHeads {
  readonly heads: { at: THREE.Vector3; red: boolean; zone: 'front' | 'side' | 'rear' }[];
  private now: number[];
  private levels = new Float32Array(32 * 4);
  private table = new THREE.DataTexture(this.levels, 32, 1, THREE.RGBAFormat, THREE.FloatType);
  private sizes: THREE.BufferAttribute;
  private glow: THREE.Mesh;

  constructor(root: THREE.Object3D, meshes: THREE.Mesh[], glowTex: THREE.Texture) {
    root.updateMatrixWorld(true);
    const inv = root.matrixWorld.clone().invert(), c = new THREE.Color(), n = meshes.length;
    this.heads = meshes.map(m => {
      m.geometry.computeBoundingBox();
      const at = m.geometry.boundingBox!.getCenter(new THREE.Vector3()).applyMatrix4(m.matrixWorld).applyMatrix4(inv);
      return { at, red: at.x > 0, zone: matName(m) === 'LED_Side' ? 'side' : at.z > 0 ? 'front' : 'rear' };
    });
    this.now = this.heads.map(() => 0);
    const dark = new Uint8Array(32 * 4);
    this.heads.forEach((h, i) => dark.set(h.red ? [0x3a, 6, 6, 255] : [6, 0x0a, 0x3a, 255], i * 4));
    const map = new THREE.DataTexture(dark, 32, 1);
    map.colorSpace = THREE.SRGBColorSpace;
    map.needsUpdate = this.table.needsUpdate = true;
    combine(root, meshes, new THREE.MeshStandardMaterial({ name: 'Cart_LEDs', map, emissive: 0xffffff, emissiveMap: this.table, roughness: 0.2, metalness: 0, side: THREE.DoubleSide, toneMapped: false }),
      m => [(meshes.indexOf(m) + 0.5) / 32, 0.5]);

    const pos: number[] = [], col: number[] = [], uv: number[] = [], index: number[] = [];
    this.heads.forEach((h, i) => {
      c.set(h.red ? 0xff2a1a : 0x2a50ff);
      for (let k = 0; k < 4; k++) { pos.push(h.at.x, h.at.y, h.at.z); col.push(c.r, c.g, c.b); uv.push(k & 1, k >> 1); }
      index.push(i * 4, i * 4 + 1, i * 4 + 3, i * 4, i * 4 + 3, i * 4 + 2);
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    this.sizes = new THREE.BufferAttribute(new Float32Array(n * 4), 1).setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('glowSize', this.sizes);
    g.setIndex(index);
    const mat = new THREE.MeshBasicMaterial({ map: glowTex, vertexColors: true, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, toneMapped: false });
    mat.onBeforeCompile = sh => {
      sh.vertexShader = 'attribute float glowSize;\n' + sh.vertexShader.replace('#include <project_vertex>',
        'vec4 mvPosition = modelViewMatrix * vec4(transformed, 1.0);\nmvPosition.xy += (uv - 0.5) * glowSize;\ngl_Position = projectionMatrix * mvPosition;');
    };
    mat.customProgramCacheKey = () => 'led-glow';
    this.glow = new THREE.Mesh(g, mat);
    this.glow.visible = false;
    root.add(this.glow);
  }

  /** Lights each head at `level(head)` (0 = dark). Nothing goes to the GPU unless a head changed. */
  set(level: (h: LedHeads['heads'][number]) => number) {
    let changed = false, any = false;
    this.heads.forEach((h, i) => {
      const v = level(h);
      if (v > 0) any = true;
      if (v === this.now[i]) return;
      this.now[i] = v; changed = true;
      const c = h.red ? RED : BLUE;
      this.levels.set([c.r * v, c.g * v, c.b * v, 1], i * 4);
      const size = v <= 0 ? 0 : h.zone === 'side' ? 0.35 : 0.9;
      for (let k = 0; k < 4; k++) this.sizes.setX(i * 4 + k, size);
    });
    if (changed) this.table.needsUpdate = this.sizes.needsUpdate = true;
    this.glow.visible = any;
  }
}
const RED = new THREE.Color(0xff1a10), BLUE = new THREE.Color(0x1a3cff);

export async function loadCartModel(c: GolfCartConfig, url = 'models/uemr_cart.glb'): Promise<CartModel> {
  void c;
  const gltf = await new GLTFLoader().loadAsync(url);
  const scene = gltf.scene;
  const root = new THREE.Group();
  root.name = 'uemr-cart';
  const mats = new Map<string, THREE.MeshStandardMaterial>();
  let wheelTemplate: THREE.Object3D | undefined;
  let steeringWheel: THREE.Object3D | undefined;
  const vinyl = vinylTexture();
  scene.traverse(o => {
    if (o.name === 'Wheel') wheelTemplate = o;
    if (o.name === 'SteeringWheel') steeringWheel = o;
    const mesh = o as THREE.Mesh;
    if (!mesh.isMesh) return;
    const m = mesh.material as THREE.MeshStandardMaterial;
    mats.set(m.name, m);
    const see = m.name === 'Glass' || m.name === 'WindshieldDecal';
    mesh.castShadow = !see;
    mesh.receiveShadow = !see;
    if (m.name === 'Seat_Vinyl') { boxUV(mesh.geometry, 0.12); m.map = vinyl; m.color.set(0xffffff); }
  });
  if (!wheelTemplate) throw new Error('cart model has no Wheel node');
  wheelTemplate.removeFromParent();
  root.add(scene);

  const get = (n: string) => {
    const m = mats.get(n);
    if (!m) throw new Error(`cart model is missing material ${n}`);
    return m;
  };
  const paint = (n: string, t: THREE.Texture) => { const m = get(n); m.map = t; m.color.set(0xffffff); m.needsUpdate = true; };
  const sheet = paintSheet();
  paint('Cowl', sheet.map);
  const banner = get('WindshieldDecal');
  banner.map = windshieldBanner(); banner.color.set(0xffffff); banner.transparent = true; banner.alphaTest = 0.3; banner.depthWrite = false; banner.side = THREE.FrontSide; // printed on the outside; from the seat it was mirrored
  // Clear polycarbonate: faint tint, sharp reflections, no depth so the cabin stays visible.
  const glass = get('Glass');
  glass.transparent = true; glass.opacity = 0.07; glass.roughness = 0.02; glass.depthWrite = false; glass.side = THREE.FrontSide; glass.envMapIntensity = 0.6; // inside face reflected the sky as a haze

  const headlightMat = get('Headlight'), brakeMat = get('Brake');

  const wheels: THREE.Group[] = [];
  for (let i = 0; i < 4; i++) {
    const g = new THREE.Group();
    const spin = new THREE.Group();
    spin.name = 'spin';
    const w = wheelTemplate.clone();
    w.position.set(0, 0, 0);
    // The template's rim faces +x (left); mirror the right-hand wheels so rims face out.
    if (i % 2 === 1) w.rotation.y = Math.PI;
    spin.add(w);
    g.add(spin);
    root.add(g);
    wheels.push(g);
  }
  wheels.forEach(g => g.traverse(o => { if ((o as THREE.Mesh).isMesh) o.castShadow = true; }));
  // Draw calls: the GLB has ~100 meshes. The parts that never move against each other are
  // merged by the kind of surface they need; wheels and steering wheel stay apart to turn.
  const plain = plainMaterial(mats);
  if (steeringWheel) {
    // A pivot in its place: the node may itself be the mesh that merging replaces.
    const pivot = new THREE.Group();
    pivot.position.copy(steeringWheel.position); pivot.quaternion.copy(steeringWheel.quaternion); pivot.scale.copy(steeringWheel.scale);
    steeringWheel.parent!.add(pivot);
    const parts = meshesUnder(steeringWheel), vinyl = parts.filter(m => matName(m) === 'Seat_Vinyl');
    combine(pivot, vinyl, get('Seat_Vinyl'));
    combine(pivot, parts.filter(m => !vinyl.includes(m)), plain.mat, plain.uvOf);
    steeringWheel.removeFromParent();
    steeringWheel = pivot;
  }
  for (const g of wheels) combine(g.getObjectByName('spin')!, meshesUnder(g), plain.mat, plain.uvOf);
  const fixed = meshesUnder(scene).filter(m => m.parent !== steeringWheel);
  const named = (...names: string[]) => fixed.filter(m => names.includes(matName(m)));
  combine(scene, named(...PLAIN), plain.mat, plain.uvOf);
  combine(scene, named('Cowl', 'RearBody', 'Body_White'), get('Cowl'), sheet.uvOf);
  for (const name of ['Seat_Vinyl', 'Headlight', 'Brake']) combine(scene, named(name), get(name));
  const glowTex = glowTexture();
  const leds = new LedHeads(root, fixed.filter(m => matName(m).startsWith('LED_')), glowTex);

  // The beacons' light on the ground is a flat additive glow, not a scene light. Every light
  // in a three.js scene adds a loop to the shader of every lit surface on screen, so two point
  // lights on the cart were paid for by the whole picture. Height follows the contact shadow.
  const groundGlow = (z: number, size: number) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size).rotateX(-Math.PI / 2),
      new THREE.MeshBasicMaterial({ map: glowTex, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, fog: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 }));
    m.position.z = z;
    m.renderOrder = 11;
    m.visible = false;
    root.add(m);
    return m;
  };
  const frontGlow = groundGlow(1.4, 9), rearGlow = groundGlow(-2.0, 7.5);
  // Low beam: wide enough to show parked cars and curbs either side of the lane, reaching about 60 m.
  // A real light, but only in the scene while switched on (golfCart.ts), for the same reason.
  const headlight = new THREE.SpotLight(0xfff4dd, 150, 70, 0.75, 0.45, 1.2);
  headlight.visible = false;
  headlight.position.set(0, 0.72, 1.3);
  headlight.target.position.set(0, 0, 14);
  root.add(headlight, headlight.target);
  // Soft contact shadow under the cart; its height is set from the wheels each frame.
  const contactShadow = new THREE.Mesh(blobGeometry(0.62, 1.3, 0.3), occlusionMaterial());
  contactShadow.renderOrder = 10;
  root.add(contactShadow);

  // The cart hides a good part of the road behind it: draw it first (see LAYER.tall).
  root.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh && m.renderOrder === 0 && !(m.material as THREE.Material).transparent) m.renderOrder = LAYER.tall; });

  return {
    root, contactShadow, leds, wheels, headlightMat, brakeMat, frontGlow, rearGlow, headlight,
    steeringWheel, steeringRest: steeringWheel?.quaternion.clone(),
    driverEye: new THREE.Vector3(0.27, 1.5, -0.04),
  };
}

/** Soft round glow for LED sprites. */
function glowTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)');
  r.addColorStop(0.25, 'rgba(255,255,255,0.55)');
  r.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
}

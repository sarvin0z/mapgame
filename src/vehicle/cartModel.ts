// Campus EMS cart. Geometry, colours and lettering come from public/models/uemr_cart.glb,
// which blender/optimize_cart.py makes from the detailed Blender cart. The file is already
// merged: one mesh each for the body, a wheel, the steering wheel, the lettering, the glass,
// the lamps and the light bars. This module puts the wheel on the four hubs and creates the lights.
// Local frame: +z forward, +x left (driver side), +y up, ground at y = 0.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { blobGeometry, occlusionMaterial } from '../world/occlusion.ts';
import { LAYER } from '../world/campusBuilder.ts';

export interface CartModel {
  root: THREE.Group;
  contactShadow: THREE.Mesh;
  wheels: THREE.Group[]; // FL, FR, RL, RR; each holds a 'spin' child
  /** Where each wheel sits on the model: across and along the cart, and its radius. */
  hubs: { x: number; z: number }[];
  wheelRadius: number;
  /** All the light bars, one mesh and one glow mesh (see LightBars). */
  bars: LightBars;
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

const LENS = { red: 0x3a0606, blue: 0x060a3a, white: 0x9a9a94, amber: 0x3a1804 };
/** Lit lenses. They are drawn without tone mapping, so these stay well under full in the other channels: overdriven, blue turned cyan. */
const LIT = { red: 0xff1a10, blue: 0x2038ff, white: 0xfff6e8, amber: 0xff6a08 };
const GLOW = { red: 0xff2a1a, blue: 0x2a50ff, white: 0xb8b4a8, amber: 0xff7a18 };
/** Size of the light table: one texel per light bar. optimize_cart.py writes the lenses' UVs for it. */
const CELLS = 32;

const GREEN = '#0f7a3e', ORANGE = '#e8702a', SEAL_BLUE = '#1d4fa3';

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
 * The lettering sheet: the file's AED sign, with the seal and words drawn into the places
 * optimize_cart.py left clear for them (it prints them as PLACE lines, in canvas pixels).
 */
function decalSheet(file: THREE.Texture) {
  const c = document.createElement('canvas');
  c.width = c.height = 1024;
  const g = c.getContext('2d')!;
  g.drawImage(file.image as CanvasImageSource, 0, 0);
  drawSeal(g, 304, 702, 236);
  g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = '#005a44';
  g.font = 'bold 112px Georgia, serif';
  g.fillText('EMERGENCY', 367, 104, 710);
  g.fillStyle = '#ffffff';
  g.font = 'bold 72px Georgia, serif';
  g.fillText('DIAL 911', 512, 370);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.flipY = false; // glTF UVs have their origin at the top left
  t.anisotropy = 8;
  return t;
}

/**
 * The emergency light bars. Every lens is in one mesh whose UVs point at the bar's texel in a
 * small table of light levels, and every glow is a camera-facing quad in a second mesh, so
 * flashing them means writing a few numbers and costs two draw calls, not two per bar.
 */
export class LightBars {
  readonly bars: { at: THREE.Vector3; color: keyof typeof LIT; left: boolean; zone: 'front' | 'side' | 'rear' }[];
  readonly glow: THREE.Mesh;
  private levels = new Float32Array(CELLS * 4);
  private table = new THREE.DataTexture(this.levels, CELLS, 1, THREE.RGBAFormat, THREE.FloatType);
  private now: number[];
  private sizes: THREE.BufferAttribute;

  constructor(lenses: THREE.Mesh, glowTex: THREE.Texture) {
    const list = JSON.parse(lenses.userData.bars as string) as { at: [number, number, number]; color: keyof typeof LIT }[];
    this.bars = list.map(b => ({
      at: new THREE.Vector3(...b.at), color: b.color, left: b.at[0] > 0,
      zone: b.color === 'amber' ? 'side' : b.color === 'red' ? 'rear' : 'front',
    }));
    this.now = this.bars.map(() => 0);
    const n = this.bars.length, c = new THREE.Color();
    const lens = new Uint8Array(CELLS * 4);
    this.bars.forEach((b, i) => { c.set(LENS[b.color]).convertLinearToSRGB(); lens.set([c.r * 255, c.g * 255, c.b * 255, 255], i * 4); });
    const lensMap = new THREE.DataTexture(lens, CELLS, 1);
    lensMap.colorSpace = THREE.SRGBColorSpace;
    // Texels start black (alpha is unused): dark until the first update.
    lensMap.needsUpdate = this.table.needsUpdate = true;
    const m = lenses.material as THREE.MeshStandardMaterial;
    m.color.set(0xffffff); m.map = lensMap;
    m.emissive.set(0xffffff); m.emissiveMap = this.table; m.emissiveIntensity = 1;
    m.toneMapped = false;

    const pos = new Float32Array(n * 12), col = new Float32Array(n * 12), uv = new Float32Array(n * 8), dir = new Float32Array(n * 12), index: number[] = [];
    this.bars.forEach((b, i) => {
      c.set(GLOW[b.color]);
      for (let k = 0; k < 4; k++) {
        pos.set([b.at.x, b.at.y, b.at.z], (i * 4 + k) * 3);
        col.set([c.r, c.g, c.b], (i * 4 + k) * 3);
        uv.set([k & 1, k >> 1], (i * 4 + k) * 2);
        dir.set(Math.abs(b.at.z) > 0.6 && b.zone !== 'side' ? [0, 0, Math.sign(b.at.z)] : [Math.sign(b.at.x), 0, 0], (i * 4 + k) * 3);
      }
      index.push(i * 4, i * 4 + 1, i * 4 + 3, i * 4, i * 4 + 3, i * 4 + 2);
    });
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.setAttribute('facing', new THREE.BufferAttribute(dir, 3));
    this.sizes = new THREE.BufferAttribute(new Float32Array(n * 4), 1).setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('glowSize', this.sizes);
    g.setIndex(index);
    const gm = new THREE.MeshBasicMaterial({ map: glowTex, vertexColors: true, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, toneMapped: false });
    // A bar shines the way it faces, so its glow shrinks away as the view moves behind it. The quad
    // is brought a little toward the camera, or the edge of the roof would cut it in half.
    gm.onBeforeCompile = sh => {
      sh.vertexShader = 'attribute float glowSize;\nattribute vec3 facing;\n' + sh.vertexShader.replace('#include <project_vertex>', `
        vec4 mvPosition = modelViewMatrix * vec4(transformed, 1.0);
        float away = length(mvPosition.xyz);
        float toward = dot(normalize((modelViewMatrix * vec4(facing, 0.0)).xyz), -mvPosition.xyz / away);
        mvPosition.xyz *= 1.0 - min(0.3, away * 0.5) / away;
        mvPosition.xy += (uv - 0.5) * glowSize * smoothstep(-0.25, 0.35, toward);
        gl_Position = projectionMatrix * mvPosition;`);
    };
    gm.customProgramCacheKey = () => 'light-bar-glow';
    this.glow = new THREE.Mesh(g, gm);
    this.glow.visible = false;
  }

  /** Lights each bar at `level(bar)` (0 = dark); nothing is sent to the GPU unless a bar changed. */
  set(level: (b: LightBars['bars'][number]) => number) {
    let changed = false, any = false;
    const c = new THREE.Color();
    this.bars.forEach((b, i) => {
      const v = level(b);
      any ||= v > 0;
      if (v === this.now[i]) return;
      this.now[i] = v; changed = true;
      c.set(LIT[b.color]);
      this.levels.set([c.r * v, c.g * v, c.b * v, 1], i * 4);
      const size = v > 0 ? { side: 0.35, front: 0.75, rear: 0.5 }[b.zone] : 0;
      for (let k = 0; k < 4; k++) this.sizes.setX(i * 4 + k, size);
    });
    if (changed) { this.table.needsUpdate = true; this.sizes.needsUpdate = true; }
    this.glow.visible = any;
  }
}

export async function loadCartModel(url = 'models/uemr_cart.glb'): Promise<CartModel> {
  const draco = new DRACOLoader().setDecoderPath('draco/').setWorkerLimit(1);
  const gltf = await new GLTFLoader().setDRACOLoader(draco).loadAsync(url);
  draco.dispose();
  const scene = gltf.scene;
  const root = new THREE.Group();
  root.name = 'uemr-cart';
  const part = (name: string) => {
    const o = scene.getObjectByName(name) as THREE.Mesh | undefined;
    if (!o?.isMesh) throw new Error(`cart model has no ${name} mesh`);
    return o;
  };
  const mat = (name: string) => part(name).material as THREE.MeshStandardMaterial;
  scene.traverse(o => { o.castShadow = o.receiveShadow = (o as THREE.Mesh).isMesh && o.name !== 'Glass' && o.name !== 'Decals'; });
  const wheel = part('Wheel');
  wheel.removeFromParent();
  root.add(scene);

  // Lettering lies on the paint: drawn after it, pulled slightly toward the camera.
  const decals = mat('Decals');
  decals.transparent = true; decals.depthWrite = false; decals.side = THREE.FrontSide;
  decals.polygonOffset = true; decals.polygonOffsetFactor = -1; decals.polygonOffsetUnits = -2;
  if (!decals.map) throw new Error('cart model has no lettering sheet');
  decals.map = decalSheet(decals.map);
  // Clear polycarbonate: faint tint, sharp reflections, no depth so the cabin stays visible.
  const glass = mat('Glass');
  glass.transparent = true; glass.opacity = 0.07; glass.roughness = 0.02; glass.depthWrite = false; glass.side = THREE.FrontSide; glass.envMapIntensity = 0.6; // inside face reflected the sky as a haze
  const headlightMat = mat('Headlight'), brakeMat = mat('Brake');
  headlightMat.emissive.set(0xfff4dd); brakeMat.emissive.set(0xff0a04);
  brakeMat.toneMapped = false; // tone mapping washed the lit lamps out to peach
  const steeringWheel = part('SteeringWheel');

  // The wheel in the file is the rear left one (rim facing +x).
  const { x: hubX, y: wheelRadius, z: hubZ } = wheel.position;
  const hubs = [[1, 1], [-1, 1], [1, -1], [-1, -1]].map(([sx, sz]) => ({ x: sx * Math.abs(hubX), z: sz * Math.abs(hubZ) }));
  const wheels = hubs.map((_, i) => {
    const g = new THREE.Group(), spin = new THREE.Group(), w = wheel.clone();
    spin.name = 'spin';
    w.position.set(0, 0, 0);
    // Turn the right-hand wheels round so their rims face out.
    if (i % 2 === 1) w.rotation.y = Math.PI;
    spin.add(w);
    g.add(spin);
    root.add(g);
    return g;
  });

  const glowTex = glowTexture();
  const bars = new LightBars(part('LEDs'), glowTex);
  root.add(bars.glow);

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
    root, contactShadow, wheels, hubs, wheelRadius, bars, headlightMat, brakeMat, frontGlow, rearGlow, headlight,
    steeringWheel, steeringRest: steeringWheel.quaternion.clone(),
    driverEye: new THREE.Vector3(0.27, 1.4, -0.04),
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

// Builds renderable Three.js groups per map chunk, seated on the 3DEP terrain.
// Groups, from always-on to closest-only:
//   base     buildings and ground surfaces (roads, lots, lawns, water)
//   coarse   4 m terrain, shown when `near` is hidden
//   farOnly  low-poly tree blobs, shown when `detail` is hidden
//   detail   trees, lamps, curbs, markings, fences, stairs, bumps
//   near     2 m terrain and small street furniture
import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { ChunkContent } from './chunks.ts';
import { CHUNK_SIZE, chunkOf } from './chunks.ts';
import { DRIVABLE, MALL_BEDS, PATHS, type Building, type Pt, type Road, type Tree } from './campusData.ts';
import { type HeightSource, MeshBuilder, addFlatPolygon, addWalls, addDrapedRibbon, addDrapedPolygon, addDrapedStrip, addGutter, addDrapedDisc, resample, ribbonEdges, ensureCCW, signedArea } from './geometry.ts';
import { bumpSolid, stairBlocks, maxInset, insetRing } from './features.ts';
import { simplify } from './curbs.ts';
import type { Terrain } from './terrain.ts';
import * as tex from './textures.ts';
import { photoTexture, leafSprays } from './photos.ts';
import { buildExtras, type CarTemplate } from './extras.ts';
import { buildBuilding, railing, beam, baseLevel, numberPlaque, type BuildingKit } from './buildings.ts';
import { hasModel, slugOf } from './buildingModels.ts';
import { buildLandmarks } from './landmarks.ts';
import { pointInRing, distToRing } from './spatial.ts';
import { basinLevel, buildBasin, toward, facing, groundsPart, stamp, onMall, mallBed } from './grounds.ts';
import { occlusionMaterial, lampPoolMaterial, nightUniform, wallSkirt, blob as aoBlob } from './occlusion.ts';

/**
 * Draw order of the depth-less ground layers (later = on top). `tall` comes before all of them:
 * ground hidden behind a wall, tree or car then fails the depth test instead of being shaded
 * and painted over (about a sixth of the frame's GPU time). See `tallFirst`.
 */
export const LAYER = { tall: -21, terrain: -20, grass: -9, pitch: -8, parking: -7, plaza: -6, water: -6, path: -5, road: -4, marking: -3 };
/** Brightness of all grass (lawns, terrain, planters, sports fields): lower is darker. */
export const GRASS_SHADE = 0.6;
export const LIFT = { grass: 0.02, pitch: 0.025, parking: 0.03, plaza: 0.035, water: 0.03, path: 0.04, road: 0.045, marking: 0.055 };

export interface WorldContext {
  terrain: Terrain;
  /** True if a map point lies on a surface parking lot. */
  inParking(p: Pt): boolean;
  /** True if a map point lies on the pavement of a drivable road (within `margin` of its edge). */
  onRoad(p: Pt, margin?: number): boolean;
  /** True if p is within r of a junction or end of a drivable road. */
  junctionNear(p: Pt, r: number): boolean;
  inPlaza(p: Pt): boolean;
  /** Where unmapped surface lots may be inferred along parking aisles (housing and service yards). */
  lotAllowed(p: Pt): boolean;
  /** Reconstructed building models by slug (see buildingModels.ts). */
  models?: Map<string, THREE.Object3D>;
  /** Where the walls of a building's model stand, if that is known. */
  modelWalls?: (b: Building) => Pt[][] | undefined;
  /** True for a short dead-end walkway stub (OSM artefacts that lead nowhere). */
  isStub(r: { id: number; pts: Pt[]; cls: string }): boolean;
  /** Every building (for features that relate one building to another). */
  buildings: Building[];
  /** Same for walks, paths and cycleways. */
  onPath(p: Pt, margin?: number): boolean;
  inBuilding(p: Pt): boolean;
  inWater(p: Pt): boolean;
  /** True if a tree trunk stands within r of p. */
  treeNear(p: Pt, r: number): boolean;
  /** Parked-car templates (sedan, SUV, pickup); none until loaded. */
  cars?: CarTemplate[];
}

export function hash(s: string) { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return (h >>> 0) / 4294967295; }
const lin = (c: number[]) => c.map(v => Math.pow(v, 2.2));

function toGeometry(mb: MeshBuilder): THREE.BufferGeometry | null {
  if (!mb.vertexCount) return null;
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(mb.pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(mb.nrm, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(mb.uv, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(mb.col, 3));
  g.computeBoundingSphere();
  g.computeBoundingBox();
  return g;
}

/**
 * Material for matte surfaces (ground, bark, leaves, concrete, roofs): diffuse light only.
 * The physically based material also works out a mirror-like highlight and a sky reflection for
 * every pixel, which on a rough surface is a few percent of the result and a large part of the
 * cost. It is kept for what is actually glossy: glass, water, car paint, metal, window walls.
 * Both kinds take the same sun, sky light, shadows and fog.
 */
function matte(o: THREE.MeshLambertMaterialParameters) {
  const m = new THREE.MeshLambertMaterial(o);
  m.onBeforeCompile = sheen;
  return m;
}

/**
 * The part of that highlight worth keeping: with the sun 8 degrees up, rough ground seen
 * toward the sun shines several times brighter than its diffuse colour, and everything picks
 * up a little sky at glancing angles. Worked out from values the shader already has (no extra
 * texture lookups): the sun's light reaching the pixel after shadows is recovered from the
 * diffuse result, and the sky term reuses the ambient sky sample.
 */
const sheen = (sh: THREE.WebGLProgramParametersWithUniforms) => {
  sh.fragmentShader = sh.fragmentShader
    .replace('#include <common>', `#include <common>
// Highlight of a rough surface (GGX with roughness 0.9) for light arriving from L with irradiance E.
vec3 roughHighlight(vec3 E, vec3 L, vec3 N, vec3 V, float NV) {
  vec3 H = normalize(L + V);
  float NH = saturate(dot(N, H));
  float D = NH * NH * (0.656 - 1.0) + 1.0;
  D = 0.656 / (PI * D * D);
  float F = 0.04 + 0.96 * pow(1.0 - saturate(dot(V, H)), 5.0);
  return E * (F * D * 0.3 / (saturate(dot(N, L)) + NV + 0.05));
}`)
    .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
  {
    vec3 sV = normalize(vViewPosition);
    float sNV = saturate(dot(normal, sV));
    vec3 sSpec = iblIrradiance * RECIPROCAL_PI * (0.02 + 0.06 * pow(1.0 - sNV, 5.0));
    // All direct light reaching the pixel after shadows, recovered from the diffuse result.
    vec3 sE = reflectedLight.directDiffuse / max(diffuseColor.rgb * RECIPROCAL_PI, vec3(0.004));
#if NUM_SPOT_LIGHTS > 0
    // The cart's headlight, when it is on: its share comes from its own direction.
    IncidentLight sSpot;
    getSpotLightInfo(spotLights[0], -vViewPosition, sSpot);
    vec3 sSpotE = sSpot.color * saturate(dot(normal, sSpot.direction));
    sSpec += roughHighlight(sSpotE, sSpot.direction, normal, sV, sNV) * 2.0;
    sE = max(sE - sSpotE, vec3(0.0));
#endif
#if NUM_DIR_LIGHTS > 0
    sSpec += roughHighlight(sE, directionalLights[0].direction, normal, sV, sNV);
#endif
    reflectedLight.directDiffuse += sSpec;
  }`);
};

/** Seconds, advanced by the main loop; drives the foliage sway. */
export const foliageTime = { value: 0 };

/**
 * Leaf shading: a gentle wind sway (phase per tree, amplitude growing with
 * height), light wrapping round the crown, and sunlight glowing through the
 * leaves when the camera looks toward the sun.
 */
function foliage(mat: THREE.MeshLambertMaterial) {
  const base = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    base.call(mat, sh, r);
    sh.uniforms.uTime = foliageTime;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uTime;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
#ifdef USE_INSTANCING
  float ph = dot(instanceMatrix[3].xz, vec2(0.37, 0.71));
#else
  float ph = 0.0;
#endif
  float sway = (sin(uTime * 1.3 + ph) * 0.6 + sin(uTime * 2.9 + ph * 1.7 + position.x * 4.0) * 0.4) * 0.018 * max(0.0, position.y - 0.3);
  transformed.x += sway; transformed.z += sway * 0.6;`);
    // Leaf cards carry the crown's own outward normals. The renderer turns a normal round on
    // faces seen from behind, which lit half the cards from the wrong side (a patchwork of
    // bright and black cards), so the crown normal is restored.
    sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal = normalize(vNormal);').replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
#if NUM_DIR_LIGHTS > 0
  {
    vec3 L = directionalLights[0].direction;
    float back = pow(saturate(dot(normalize(vViewPosition), L)), 3.0);
    float wrap = saturate(dot(normal, L) * 0.5 + 0.5);
    reflectedLight.indirectDiffuse += diffuseColor.rgb * directionalLights[0].color * (0.1 * back + 0.05 * wrap);
  }
#endif`);
  };
  return mat;
}

/**
 * Lit windows at night: the facade textures mark glass as nearly smooth (ORM
 * green channel ~0.07), so glass pixels in about 40 % of window bays (chosen per bay and
 * storey cell) glow a warm interior colour while nightUniform is on.
 */
function litWindows(mat: THREE.MeshStandardMaterial) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uNight = nightUniform;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uNight;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
#ifdef USE_MAP
  if (uNight > 0.0) {
    float glass = 1.0 - smoothstep(0.12, 0.3, roughnessFactor);
    float cell = fract(sin(dot(floor(vMapUv), vec2(12.9898, 78.233))) * 43758.5453);
    vec3 tint = mix(vec3(1.0, 0.72, 0.42), vec3(0.85, 0.9, 1.0), step(0.85, cell));
    totalEmissiveRadiance += glass * step(0.6, cell) * uNight * tint * 1.6;
  }
#endif`);
  };
  return mat;
}

function macroVariation(mat: THREE.Material, amount: number, tint: [number, number, number]) {
  const base = mat.onBeforeCompile;
  mat.onBeforeCompile = (sh, r) => {
    base.call(mat, sh, r);
    sh.uniforms.uTint = { value: new THREE.Vector3(...tint) };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWPos;')
      .replace('#include <worldpos_vertex>', '#include <worldpos_vertex>\nvWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vWPos;
uniform vec3 uTint;
float vhash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(vhash(i), vhash(i + vec2(1, 0)), f.x), mix(vhash(i + vec2(0, 1)), vhash(i + vec2(1, 1)), f.x), f.y); }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
#ifdef USE_MAP
  vec3 macro = texture2D(map, vMapUv * 0.137).rgb;
  diffuseColor.rgb *= mix(vec3(1.0), macro / max(vec3(0.05), vec3(dot(macro, vec3(0.333)))), 0.35);
#endif
  float n = vnoise(vWPos.xz * 0.025) * 0.6 + vnoise(vWPos.xz * 0.11) * 0.4;
  diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * uTint, smoothstep(0.35, 0.75, n) * ${amount.toFixed(2)});`);
  };
}

export class CampusMaterials {
  terrain: THREE.MeshLambertMaterial;
  /** Ground layers: all matte except `water`. */
  layers: Record<string, THREE.MeshLambertMaterial | THREE.MeshStandardMaterial> = {};
  facades: Record<string, THREE.MeshStandardMaterial> = {};
  styles = tex.facadeStyles();
  roof: THREE.MeshLambertMaterial;
  shingle: THREE.MeshLambertMaterial;
  // Live oak and cedar elm bark is a dull grey-brown, darker than the photo tile.
  bark = matte({ map: photoTexture('bark', 1, 3) ?? tex.barkTexture(), color: 0x828c88 });
  /** Tree crowns: the detailed version (near) and the light one (far); see lodFade. */
  private leafMap = leafSprays() ?? tex.leafTexture();
  leaves = lodFade(foliage(matte({ map: this.leafMap, alphaTest: 0.4, alphaToCoverage: true, side: THREE.DoubleSide, vertexColors: true })), lodReach.trees, LOD_FADE.trees, true);
  leavesFar = lodFade(foliage(matte({ map: this.leafMap, alphaTest: 0.4, alphaToCoverage: true, side: THREE.DoubleSide, vertexColors: true })), lodReach.trees, LOD_FADE.trees, false);
  blob = matte({ color: 0xffffff });
  metal = new THREE.MeshStandardMaterial({ color: 0x2f3236, roughness: 0.45, metalness: 0.7 });
  galvanized = new THREE.MeshStandardMaterial({ color: 0x9aa0a6, roughness: 0.4, metalness: 0.8 });
  lampHead = matte({ color: 0x222222, emissive: 0xfff2d0, emissiveIntensity: 0.15 });
  concrete = matte({ map: tex.concreteTexture(), color: 0xd8d4cc });
  curb = matte({ map: tex.concreteTexture(), color: 0xd9d6cf, vertexColors: true });
  bump = matte({ vertexColors: true });
  stairs = matte({ map: tex.concreteTexture(), color: 0xd0ccc4 });
  fence: THREE.MeshStandardMaterial;
  wall = matte({ map: tex.pavingTexture(), color: 0xd8cbb6, vertexColors: true });
  /** The lawn's grass on raised planters and banks that belong to building models. */
  turf: THREE.MeshLambertMaterial;
  hedge = matte({ map: tex.hedgeTexture(), color: 0xb0b89a, vertexColors: true });
  hvac = new THREE.MeshStandardMaterial({ color: 0xb4b8bb, roughness: 0.5, metalness: 0.5 });
  // Retroreflective sheeting: a touch of self-light so the red face stays vivid in shade and dusk.
  stopSign = ((t: THREE.Texture) => new THREE.MeshStandardMaterial({ map: t, roughness: 0.45, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 0.22 }))(tex.signTexture('stop'));
  numbers = new THREE.MeshStandardMaterial({ map: tex.numberAtlas(), roughness: 0.45, metalness: 0.3 });
  yieldSign = new THREE.MeshStandardMaterial({ map: tex.signTexture('yield'), roughness: 0.5, transparent: true, alphaTest: 0.5 });
  signalHead = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.4, emissive: 0x000000 });
  whiteV = new THREE.MeshStandardMaterial({ color: 0xffffff, vertexColors: true, roughness: 0.45, metalness: 0.15 });
  concreteV = matte({ map: tex.concreteTexture(), vertexColors: true });
  curtainGlass = new THREE.MeshStandardMaterial({ color: 0x2a3d4c, roughness: 0.05, metalness: 0.7, envMapIntensity: 3, vertexColors: true });
  metalV = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.4, metalness: 0.6 });
  timber = matte({ map: tex.timberTexture(), vertexColors: true });
  stoneV = matte({ map: tex.pavingTexture(), vertexColors: true });
  signPanel: THREE.MeshStandardMaterial | null = null;
  /** Parked cars: the full model (near) and the box stand-in (far); see lodFade. */
  carBody = lodFade(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.3, metalness: 0.45 }), lodReach.cars, LOD_FADE.cars, true);
  carBodyFar = lodFade(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.3, metalness: 0.45 }), lodReach.cars, LOD_FADE.cars, false);
  rock = matte({ color: 0x5b4a3c, flatShading: true });
  doorFrame = new THREE.MeshStandardMaterial({ color: 0x3a3631, roughness: 0.4, metalness: 0.6 });
  doorGlass = new THREE.MeshStandardMaterial({ color: 0x1e2a33, roughness: 0.05, metalness: 0.6, envMapIntensity: 4 });
  doorSteel = new THREE.MeshStandardMaterial({ roughness: 0.5, metalness: 0.3, vertexColors: true });
  /** Ground ambient-occlusion decals (see occlusion.ts). */
  occlusion = occlusionMaterial();
  /** Night light pools under street lamps. */
  lampPool = lampPoolMaterial();
  canopyWhite = new THREE.MeshStandardMaterial({ color: 0xeeeeea, roughness: 0.5, metalness: 0.2 });
  /**
   * Plinth shade canopy: a grid of beams every 3 m both ways plus shade fins
   * every 0.6 m along `louverAxis`, about 55 % shade, cut out in the fragment
   * shader around `louverCenter` (world x, z). `louverDepth` cuts the same
   * pattern in the shadow pass, so the canopy casts a gridded shadow.
   */
  louverCenter = new THREE.Vector2();
  louverAxis = new THREE.Vector2(1, 0);
  private louverCut = (sh: THREE.WebGLProgramParametersWithUniforms) => {
    sh.uniforms.uCenter = { value: this.louverCenter };
    sh.uniforms.uAxis = { value: this.louverAxis };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWPos;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWPos;\nuniform vec2 uCenter;\nuniform vec2 uAxis;')
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
  vec2 dd = vWPos.xz - uCenter;
  float ga = dot(dd, uAxis), gb = dot(dd, vec2(-uAxis.y, uAxis.x));
  bool beam = fract(ga / 3.0) < 0.1 || fract(gb / 3.0) < 0.1;
  bool fin = fract(ga / 0.6) < 0.45;
  if (!beam && !fin) discard;`);
  };
  louver = (() => {
    const m = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, color: 0xf2f2ee, roughness: 0.45, metalness: 0.3 });
    m.onBeforeCompile = this.louverCut;
    return m;
  })();
  louverDepth = (() => {
    const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide });
    m.onBeforeCompile = this.louverCut;
    return m;
  })();
  net = matte({ map: tex.netTexture(), alphaTest: 0.35, side: THREE.DoubleSide, vertexColors: true });
  windscreen = matte({ color: 0x14301f, side: THREE.DoubleSide });
  fountainWater = new THREE.MeshPhongMaterial({ color: 0x1c3238, emissive: 0x0d161c, specular: 0x51606c, shininess: 90 });
  /** Leaf sprays of the vines on the Plinth's posts. */
  vine = matte({ map: this.leafMap, alphaTest: 0.4, side: THREE.DoubleSide, vertexColors: true });
  mist = new THREE.ShaderMaterial({
    uniforms: { uTime: { value: 0 } },
    transparent: true, depthWrite: false,
    vertexShader: `attribute vec3 seed; uniform float uTime; varying float vA;
      void main() {
        float t = fract(uTime * 0.14 + seed.x);
        float r = 0.6 + t * 4.2 * (0.6 + seed.z * 0.6);
        vec3 p = vec3(cos(seed.y) * r, 0.25 + t * 1.8 + sin(t * 3.1416) * 0.9, sin(seed.y) * r);
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = (120.0 + t * 260.0) / max(0.5, -mv.z);
        vA = (1.0 - t) * smoothstep(0.0, 0.12, t) * 0.32;
      }`,
    fragmentShader: `varying float vA;
      void main() { float d = length(gl_PointCoord - 0.5); gl_FragColor = vec4(1.0, 1.0, 1.0, smoothstep(0.5, 0.0, d) * vA); }`,
  });

  constructor() {
    // Photo lawn tile is 3 m; lawn UVs run 6 m per unit.
    const grass = photoTexture('lawn', 2) ?? tex.grassTexture();
    // Tinted toward a watered, lush green (the texture alone reads as late-summer dry turf).
    const lawn = grass instanceof THREE.CanvasTexture ? new THREE.Color(0.8, 0.98, 0.66) : new THREE.Color(0.8, 0.8, 0.66);
    lawn.multiplyScalar(GRASS_SHADE);
    this.terrain = matte({ map: grass, color: lawn });
    this.turf = matte({ map: grass, color: lawn, vertexColors: true });
    macroVariation(this.terrain, 0.55, [1.25, 1.08, 0.78]);
    this.roof = matte({ map: tex.roofTexture(), vertexColors: true });
    this.shingle = matte({ map: tex.shingleTexture(), vertexColors: true });
    const chain = tex.chainLinkTexture();
    this.fence = new THREE.MeshStandardMaterial({ map: chain, alphaTest: 0.4, side: THREE.DoubleSide, roughness: 0.5, metalness: 0.6 });
    for (const [k, s] of Object.entries(this.styles)) {
      this.facades[k] = litWindows(new THREE.MeshStandardMaterial({ map: s.map, roughnessMap: s.orm, metalnessMap: s.orm, roughness: 1, metalness: 1, vertexColors: true, envMapIntensity: 3 }));
    }
    // Fin screen: see-through between the fins.
    Object.assign(this.facades.garageFins, { alphaTest: 0.5, side: THREE.DoubleSide });
    // Photo asphalt is a 4 m tile: lots run 6 m per UV unit, roads 8 m; photo sidewalk is one 1.5 m panel per path UV unit.
    const asphaltLot = photoTexture('asphalt', 1.5), asphaltRoad = photoTexture('asphalt', 2), pavers = photoTexture('pavers');
    const asphalt = tex.asphaltTexture(), concrete = tex.concreteTexture(), paving = tex.pavingTexture(), dirt = tex.dirtTexture();
    const flat = (o: THREE.MeshLambertMaterialParameters) => matte({ depthWrite: false, vertexColors: true, ...o });
    this.layers = {
      grass: flat({ map: grass, color: lawn }),
      pitch: flat({ map: grass, color: lawn }),
      dirt: flat({ map: dirt }),
      parking: flat({ map: asphaltLot ?? asphalt, ...(asphaltLot ? { color: 0xb4b4b4 } : {}) }),
      plaza: flat({ map: paving }),
      // Ripples: a scrolling normal map (see waterTime); deep tint from the vertex colour.
      water: new THREE.MeshStandardMaterial({ vertexColors: true, color: 0xffffff, roughness: 0.04, metalness: 0.0, envMapIntensity: 5, normalMap: tex.waterNormals(), normalScale: new THREE.Vector2(0.22, 0.22) }),
      path: flat({ map: pavers ?? concrete }),
      road: flat({ map: asphaltRoad ?? asphalt, ...(asphaltRoad ? { color: 0xb4b4b4 } : {}) }),
      promenade: flat({ map: tex.promenadeTexture() }),
      pitchSurface: flat({}),
      marking: flat({}),
    };
    macroVariation(this.layers.grass, 0.5, [1.25, 1.08, 0.78]);
    macroVariation(this.layers.road, 0.35, [0.82, 0.82, 0.84]);

    macroVariation(this.layers.parking, 0.35, [0.85, 0.85, 0.86]);
    macroVariation(this.layers.path, 0.3, [0.9, 0.88, 0.84]);
  }
}

const AREA_STYLE: Record<string, { layer: keyof typeof LAYER; mat: string; color: number[]; uv: number }> = {
  grass: { layer: 'grass', mat: 'grass', color: [1.0, 1.0, 1.0], uv: 6 },
  park: { layer: 'grass', mat: 'grass', color: [0.97, 1.02, 0.95], uv: 6 },
  wood: { layer: 'grass', mat: 'grass', color: [0.72, 0.8, 0.62], uv: 6 },
  scrub: { layer: 'grass', mat: 'grass', color: [1.05, 0.98, 0.8], uv: 6 },
  pitch: { layer: 'pitch', mat: 'pitch', color: [0.78, 1.12, 0.72], uv: 5 },
  track: { layer: 'pitch', mat: 'dirt', color: [1.25, 0.62, 0.5], uv: 4 },
  construction: { layer: 'pitch', mat: 'dirt', color: [1.0, 0.95, 0.85], uv: 4 },
  parking: { layer: 'parking', mat: 'parking', color: [1, 1, 1], uv: 6 },
  // Asphalt where a divided road splits (sceneEdits.roadFlares).
  roadfill: { layer: 'road', mat: 'road', color: [1, 1, 1], uv: 8 },
  // Street corners between two ramps (process-paving.ts).
  walkfill: { layer: 'path', mat: 'path', color: [1, 1, 1], uv: 1.5 },
  plaza: { layer: 'plaza', mat: 'plaza', color: [1, 1, 1], uv: 3 },
  // Red brick, laid as part of the plaza surface so it adds no draw call.
  brick: { layer: 'plaza', mat: 'plaza', color: [0.5, 0.29, 0.22], uv: 1.6 },
  // Plain concrete aprons, in the same surface as the walks they join.
  apron: { layer: 'path', mat: 'path', color: [1, 1, 1], uv: 1.5 },
  water: { layer: 'water', mat: 'water', color: [0.035, 0.07, 0.085], uv: 4 },
  pool: { layer: 'water', mat: 'water', color: [0.25, 0.62, 0.75], uv: 10 },
};
const PATH_COLOR: Record<string, number[]> = { default: [1, 1, 1], cycleway: [0.97, 0.93, 0.9], path: [1.0, 0.95, 0.86], pedestrian: [1.02, 1.0, 0.97] };
/** Exposed pebble paving, as at Hoblitzelle, Green Hall and Berkner: a warm tan against the plain grey walks. */
const AGGREGATE = [0.98, 0.8, 0.58];
/** The original campus core, where walks are pebble paving (reference photos of the three buildings). */
const CORE_HALLS = ['Karl Hoblitzelle Hall', 'Cecil H. Green Hall', 'Lloyd V. Berkner Hall', 'Founders Building'];
/**
 * Service yard walls: colours of the wall, its base course and its cap, and the texture's scale (0 = smooth). The
 * colours undo the wall material's tan, so they are bluer and brighter than they look.
 */
interface YardStyle { wall: number[]; base: number[]; cap: number[]; uv: number }
const YARD: Record<'stone' | 'brick', YardStyle> = {
  stone: { wall: [1.3, 1.75, 2.6], base: [0.95, 1.3, 1.95], cap: [1.5, 2.05, 3.1], uv: 0.4 },
  brick: { wall: [1.25, 1.25, 1.35], base: [1.3, 1.75, 2.6], cap: [1.5, 2.05, 3.1], uv: 1 },
};
/** Blue enough that the low sun leaves the gates a cool gray instead of brown. */
const YARD_GATE = [0.11, 0.42, 1.15], YARD_GATE_RIB = [0.17, 0.62, 1.7];
const YELLOW = lin([0.93, 0.74, 0.16]), WHITE = lin([0.95, 0.95, 0.93]);

// ---------- Shared instanced geometry ----------
type TreeKind = 'spreading' | 'round' | 'columnar' | 'cone';
let shared: {
  trees: Record<TreeKind, { trunk: THREE.BufferGeometry; leaves: THREE.BufferGeometry; lite: THREE.BufferGeometry }>;
  blob: THREE.BufferGeometry; bench: THREE.BufferGeometry;
  bollard: THREE.BufferGeometry; flagpole: THREE.BufferGeometry; bikeRack: THREE.BufferGeometry; bin: THREE.BufferGeometry; hvac: THREE.BufferGeometry;
  signPost: THREE.BufferGeometry; stopFace: THREE.BufferGeometry; yieldFace: THREE.BufferGeometry;
} | null = null;

/** A double-sided sign panel at height y with planar UVs over its bounds. */
function signFace(g: THREE.BufferGeometry, y: number) {
  const back = g.clone().rotateY(Math.PI).translate(0, 0, -0.012);
  const pos = back.attributes.position, uv = back.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, 0.02, 0.02); // plain grey back (corner of the texture)
  void pos;
  return mergeGeometries([g, back])!.translate(0, y, 0);
}

function getShared() {
  if (shared) return shared;
  const m = (gs: THREE.BufferGeometry[]) => mergeGeometries(gs.map(g => g.index ? g.toNonIndexed() : g))!;
  shared = {
    trees: Object.fromEntries((['spreading', 'round', 'columnar', 'cone'] as const).map(k => [k, { trunk: groundsPart(k + '_Trunk'), leaves: groundsPart(k + '_Leaves'), lite: groundsPart(k + '_Lite') }])) as Record<TreeKind, { trunk: THREE.BufferGeometry; leaves: THREE.BufferGeometry; lite: THREE.BufferGeometry }>,
    blob: new THREE.IcosahedronGeometry(1, 1).scale(1, 0.4, 1).translate(0, 0.62, 0),
    bench: groundsPart('Bench'),
    bollard: m([new THREE.CylinderGeometry(0.11, 0.12, 0.95, 8, 1, true).translate(0, 0.47, 0), new THREE.SphereGeometry(0.11, 8, 3, 0, Math.PI * 2, 0, Math.PI / 2).translate(0, 0.95, 0)]),
    flagpole: new THREE.CylinderGeometry(0.04, 0.09, 12, 8).translate(0, 6, 0),
    bikeRack: groundsPart('BikeRack'),
    bin: new THREE.CylinderGeometry(0.28, 0.25, 0.9, 10).translate(0, 0.45, 0),
    hvac: new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0),
    // 2.1 m to the bottom of a 0.75 m (30 in) sign; the face looks along +z toward the driver.
    // Square post centred behind the panel. Panels start at the right angle (thetaStart) rather than
    // being rotated afterwards, so their UVs line up with the drawn sign. Stop: 30 in (0.76 m across
    // flats), bottom edge 7 ft up; yield: 36 in triangle.
    // Stop signs are drawn a size up (36 in, the larger MUTCD size) on a stouter post so they
    // read from the driver's seat at speed.
    signPost: new THREE.BoxGeometry(0.07, 2.85, 0.07).translate(0, 1.425, -0.05),
    stopFace: signFace(new THREE.CircleGeometry(0.915 / 2 / Math.cos(Math.PI / 8), 8, Math.PI / 8), 2.55),
    yieldFace: signFace(new THREE.CircleGeometry(0.53, 3, -Math.PI / 2), 2.45),
  };
  return shared;
}

/**
 * Distance (m) at which trees and parked cars change between their detailed and light
 * versions, set by the streamer from the quality preset. Each one changes on its own distance
 * from the camera and cross-fades over `LOD_FADE` metres (see `lodFade`).
 */
export const lodReach = { trees: { value: 70 }, cars: { value: 42 } };
export const LOD_FADE = { trees: 14, cars: 6 };

/**
 * Makes an instanced material draw each instance only on one side of a switch distance:
 * `near` = the detailed version, drawn closer than `reach`; otherwise the light version, drawn
 * beyond it. Over the last `width` metres before `reach` the two are mixed through a fine
 * screen-door pattern (every pixel shows exactly one of them), so the change is a short
 * dissolve at each car or tree's own distance instead of a whole group swapping at once.
 * Instances on the wrong side are collapsed in the vertex shader and cost no pixels.
 */
function lodFade<T extends THREE.Material>(mat: T, reach: { value: number }, width: number, near: boolean): T {
  const base = mat.onBeforeCompile, baseKey = mat.customProgramCacheKey.call(mat);
  mat.onBeforeCompile = (sh, r) => {
    base.call(mat, sh, r);
    sh.uniforms.uLodReach = reach;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float uLodReach;\nvarying float vLodFade;')
      .replace('#include <fog_vertex>', `#include <fog_vertex>
#ifdef USE_INSTANCING
  {
    vec3 lodAt = (modelMatrix * vec4(instanceMatrix[3].xyz, 1.0)).xyz;
    // 0 where only the detailed version shows, 1 where only the light one does.
    vLodFade = clamp((distance(lodAt.xz, cameraPosition.xz) - (uLodReach - ${width.toFixed(1)})) / ${width.toFixed(1)}, 0.0, 1.0);
    if (${near ? 'vLodFade >= 1.0' : 'vLodFade <= 0.0'}) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  }
#else
  vLodFade = ${near ? '0.0' : '1.0'};
#endif`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying float vLodFade;')
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
  {
    float lodDither = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    if (${near ? 'vLodFade > lodDither' : 'vLodFade <= lodDither'}) discard;
  }`);
  };
  mat.customProgramCacheKey = () => baseKey + '|lod' + (near ? 'n' : 'f') + width;
  return mat;
}

export function instanced(geo: THREE.BufferGeometry, mat: THREE.Material, n: number, set: (i: number, m: THREE.Matrix4) => void, shadows: boolean) {
  const mesh = new THREE.InstancedMesh(geo, mat, n);
  const m = new THREE.Matrix4();
  for (let i = 0; i < n; i++) { set(i, m); mesh.setMatrixAt(i, m); }
  mesh.instanceMatrix.needsUpdate = true;
  mesh.castShadow = shadows;
  mesh.computeBoundingSphere();
  return mesh;
}

/** Objects on this layer are drawn only into the sun's shadow map (see Environment). */
export const SHADOW_ONLY_LAYER = 1;
/** Which build stage is running (diagnostics for frame hitches). */
export const buildProbe = { stage: '' };

export interface BuiltChunk {
  base: THREE.Group;
  /** Shown with `detail` but not with `near`: mid-distance stand-ins (light tree crowns). */
  mid: THREE.Group;
  coarse: THREE.Group;
  farOnly: THREE.Group;
  detail: THREE.Group;
  near: THREE.Group;
  /**
   * Tree crowns and parked cars. The detailed version is one mesh per 80 m cell (userData.cell
   * [x, y], radius, and reach 'trees' | 'cars'), shown by the streamer while any of it is within
   * the switch distance; the light version is one mesh per chunk. See `lodFade`.
   */
  trees: THREE.Group;
}

const tq = new THREE.Quaternion(), ts = new THREE.Vector3(), tp = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);

export function addMesh(group: THREE.Group, mb: MeshBuilder, mat: THREE.Material, opts: { cast?: boolean; receive?: boolean; order?: number } = {}) {
  const g = toGeometry(mb);
  if (!g) return;
  // Static chunk geometry is never read back on the CPU in the shipped game (physics uses
  // the map data), so production builds free each array once it is on the GPU, roughly
  // halving the memory a loaded campus takes. Dev builds keep them for picking tools.
  if (import.meta.env.PROD) {
    g.computeBoundingSphere();
    g.computeBoundingBox();
    for (const a of Object.values(g.attributes)) (a as THREE.BufferAttribute).onUpload(function (this: { array: unknown }) { this.array = null; });
    g.index?.onUpload(function (this: { array: unknown }) { this.array = null; });
  }
  const mesh = new THREE.Mesh(g, mat);
  mesh.castShadow = opts.cast ?? false;
  mesh.receiveShadow = opts.receive ?? true;
  if (opts.order !== undefined) mesh.renderOrder = opts.order;
  group.add(mesh);
}

/** Builds a chunk in one go (tests, warm start). */
export function buildChunk(c: ChunkContent, mats: CampusMaterials, ctx: WorldContext, far = false): BuiltChunk {
  const it = buildChunkSteps(c, mats, ctx, far);
  for (let r = it.next(); ; r = it.next()) if (r.done) return r.value;
}

/**
 * Builds a chunk as a sequence of steps; each `yield` is a point where the
 * streamer may pause and continue on a later frame, so building never stalls
 * a frame for long.
 */
export function* buildChunkSteps(c: ChunkContent, mats: CampusMaterials, ctx: WorldContext, far = false): Generator<void, BuiltChunk, void> {
  // `far`: a chunk beyond the detail range gets only what reads from there (coarse ground,
  // water, buildings, tree blobs), a fraction of the memory and build time of a full one.
  // The streamer rebuilds it in full as the camera approaches.
  const groups = { base: new THREE.Group(), coarse: new THREE.Group(), farOnly: new THREE.Group(), detail: new THREE.Group(), near: new THREE.Group(), mid: new THREE.Group(), trees: new THREE.Group() };
  for (const [k, g] of Object.entries(groups)) g.name = `chunk ${c.cx},${c.cy} ${k}`;
  const { base, coarse, farOnly, detail, near, mid } = groups;
  const T = ctx.terrain;
  const x0 = c.cx * CHUNK_SIZE, y0 = c.cy * CHUNK_SIZE;
  const rnd = (seed: number) => hash(`${c.cx},${c.cy},${seed}`);

  // --- Terrain ---
  buildProbe.stage = 'terrain';
  // Near: the ground grid itself. Beyond the near range: every second sample (8 m).
  for (const [group, lod] of (far ? [[coarse, 2]] : [[near, 1], [coarse, 2]]) as [THREE.Group, number][]) {
    const mesh = new THREE.Mesh(T.buildMesh(x0, y0, x0 + CHUNK_SIZE, y0 + CHUNK_SIZE, lod), mats.terrain);
    mesh.receiveShadow = true;
    mesh.renderOrder = LAYER.terrain;
    // The coarse mesh cuts corners the draped roads and walks follow; sinking it keeps
    // it from poking through them at distance.
    if (lod > 1) mesh.position.y = -0.35;
    group.add(mesh);
  }

  yield;
  // --- Ground surfaces ---
  buildProbe.stage = 'ground';
  // Ground layers are draped twice: cut along the terrain grid for the near range,
  // and along an 8 m grid beyond it (true heights, so far markings and decals still sit
  // on them; the coarse terrain there is sunk 0.35 m below), at about a quarter of the
  // triangles. Far walks stop at the detail range, where they are under a pixel wide.
  const coarseGround = { heightAt: (x: number, y: number) => T.heightAt(x, y), grid: { x0, y0, step: 8 } };
  const core = ctx.buildings.filter(b => CORE_HALLS.includes(b.name ?? ''));
  const nearCore = (pts: Pt[]) => { const p = pts[Math.floor(pts.length / 2)]; return core.some(b => distToRing(p, b.outer) < 22); };
  const islands = new MeshBuilder(), rims = new MeshBuilder();
  const passes: [typeof coarseGround, boolean][] = far ? [[coarseGround, false]] : [[T, true], [coarseGround, false]];
  for (const [src, isNear] of passes) {
    const layers = new Map<string, { mb: MeshBuilder; order: number }>();
    const lb = (mat: string, order: number) => {
      if (!layers.has(mat)) layers.set(mat, { mb: new MeshBuilder(), order });
      return layers.get(mat)!.mb;
    };
    for (const a of c.areas) {
      if (a.outer.length < 3) continue;
      if (a.kind === 'island') { if (isNear) addDrapedPolygon(islands, a.outer, [], T, 0.15, [0.95, 0.95, 0.95], 2); continue; }
      // Bays along roads are part of the road's surface: same material and mesh, so no draw call of their own.
      if (a.bay) { addDrapedPolygon(lb('road', LAYER.road), a.outer, [], src, LIFT.road, [1, 1, 1], 8); continue; }
      // Rounded corners and paved slivers under a few metres across do not show beyond the near range.
      if (!isNear && (a.kind === 'roadfill' || a.kind === 'walkfill') && Math.abs(signedArea(a.outer)) < 12) continue;
      const st = AREA_STYLE[a.kind];
      // Lawns and parks look the same as the terrain's own grass; drawing them again only adds overdraw.
      if (!st || a.kind === 'grass' || a.kind === 'park') continue;
      if (st.layer === 'water') {
        // Water lies level (the banks rise above it), at the lower fifth of the shore heights.
        if (!isNear && !far) continue;
        const basin = basinLevel(a, T);
        if (basin !== null) {
          addFlatPolygon(lb('water', LAYER.water), a.outer, [], basin, AREA_STYLE.water.color, 2);
          if (isNear) buildBasin(rims, a, basin, T, a.name === 'Reflection Pools');
          continue;
        }
        const hs = resample([...a.outer, a.outer[0]], 2).map(p => T.heightAt(p[0], p[1])).sort((x, y) => x - y);
        addFlatPolygon(lb('water', LAYER.water), a.outer, [], hs[Math.floor(hs.length * 0.2)] - 0.05, st.color, st.uv);
        continue;
      }
      addDrapedPolygon(lb(st.mat, LAYER[st.layer]), a.outer, [], src, LIFT[st.layer as keyof typeof LIFT] ?? 0.03, st.color, st.uv);
      yield;
    }
    if (isNear) for (const w of c.waterways) addDrapedRibbon(lb('water', LAYER.water), w.pts, w.w, src, LIFT.water, AREA_STYLE.water.color, 6);
    let nr = 0;
    for (const r of c.roads) {
      if (++nr % 5 === 0) yield;
      // Round caps and joins make ways that meet at junctions and bends read as one surface.
      if (r.promenade) addDrapedRibbon(lb('promenade', LAYER.path), r.pts, r.w, src, LIFT.path + 0.002, [1, 1, 1], 4.8, r.w / 4.8, 'all');
      else if (DRIVABLE.has(r.cls)) {
        // Curves are mapped every metre or so: a point stays only where the road's line needs it.
        addDrapedRibbon(lb('road', LAYER.road), simplify(r.pts, isNear ? 0.03 : 0.12), r.w, src, LIFT.road, r.cls === 'construction' ? [1.2, 1.1, 1.0] : [1, 1, 1], 8, r.w / 8,
          r.joins === undefined ? 'all' : 'joins', { j: !!((r.joins ?? 0) & 1), k: !!((r.joins ?? 0) & 2) });
      }
      else if (!c.walks && PATHS.has(r.cls) && r.cls !== 'steps' && r.fw !== 'crossing' && r.fw !== 'access_aisle' && !ctx.isStub(r)) {
        // Walks are drawn only off the roadway: where a mapped sidewalk strays onto the pavement
        // (road widths are estimates), the road surface wins.
        const pieces = trimNear(r.pts, q => ctx.onRoad(q, -0.6));
        for (const piece of pieces) addDrapedRibbon(lb('path', LAYER.path), piece, r.w, src, LIFT.path, nearCore(piece) ? AGGREGATE : PATH_COLOR[r.cls] ?? PATH_COLOR.default, 1.5, r.w / 1.5, 'all');
      }
    }
    let nw = 0;
    for (const w of c.walks ?? []) {
      if (++nw % 8 === 0) yield;
      addDrapedRibbon(lb('path', LAYER.path), isNear ? w.pts : simplify(w.pts, 0.12), w.w, src, LIFT.path, nearCore(w.pts) ? AGGREGATE : PATH_COLOR[w.cls] ?? PATH_COLOR.default, 1.5, w.w / 1.5, 'joins', w);
    }
    for (const [k, { mb, order }] of layers) { addMesh(k === 'water' && (isNear || far) ? base : isNear ? near : k === 'path' || k === 'promenade' ? mid : coarse, mb, mats.layers[k], { order }); yield; }
    yield;
  }
  addMesh(detail, islands, mats.curb);
  for (const b of MALL_BEDS) if (chunkOf([b[0], b[3]]).join() === `${c.cx},${c.cy}`) mallBed(rims, b, T);
  addMesh(detail, rims, mats.curb);

  yield;
  // --- Buildings ---
  buildProbe.stage = 'buildings';
  const walls = new Map<string, MeshBuilder>();
  const kit: BuildingKit = {
    walls: (style: string) => { if (!walls.has(style)) walls.set(style, new MeshBuilder()); return walls.get(style)!; },
    roofs: new MeshBuilder(), shingles: new MeshBuilder(), numbers: new MeshBuilder(), white: new MeshBuilder(), concrete: new MeshBuilder(), glass: new MeshBuilder(),
    metal: new MeshBuilder(), rail: new MeshBuilder(), timber: new MeshBuilder(), stone: new MeshBuilder(), hvac: [],
    roadAhead: (p, n) => {
      for (let d = 2; d <= 60; d += 2) if (ctx.onRoad([p[0] + n[0] * d, p[1] + n[1] * d])) return d;
      return Infinity;
    },
  };
  const turf = new MeshBuilder();
  let nb = 0;
  const ao = new MeshBuilder();
  for (const b of c.buildings) {
    // (not link bridges, the Crow Museum or the new Student Union: they are clear of the ground along their outline)
    if (b.style !== 'canopy' && b.style !== 'skybridge' && b.id !== 'w1128100173' && b.id !== 'w1482479187') {
      const walls = ctx.modelWalls?.(b);
      wallSkirt(ao, b.outer, T, walls && (p => 1 - THREE.MathUtils.smoothstep(Math.min(...walls.map(r => distToRing(p, r))), 1, 3)));
    }
    const access = b.name && ctx.models?.get(slugOf(b.modelName ?? b.name) + '_access');
    if (access) {
      const ring = b.outer;
      const center = ring.reduce(([x, y], p) => [x + p[0] / ring.length, y + p[1] / ring.length], [0, 0]);
      const model = access.clone();
      model.position.set(center[0], baseLevel(ring, T).base, -center[1]);
      base.add(model);
    }
    if (hasModel(ctx.models, b)) {
      // Reconstructed model: centroid of the footprint, seated at the ground-floor level.
      const m = ctx.models!.get(slugOf(b.modelName ?? b.name!))!.clone();
      const ring = b.outer, cx = ring.reduce((a, p) => a + p[0], 0) / ring.length, cy = ring.reduce((a, p) => a + p[1], 0) / ring.length;
      const lv = baseLevel(ring, T);
      m.position.set(cx, lv.base, -cy);
      base.add(m);
      // Building-number plaques: six values each (map point, outward direction, height, size).
      const signs: number[] = m.children[0]?.userData.numberSigns ?? [];
      for (let i = 0; i < signs.length; i += 6) {
        const [x, y, nx, ny, h, size] = signs.slice(i, i + 6);
        numberPlaque(kit.numbers, { a: [x, y], u: [-ny, nx], n: [nx, ny] }, 0, lv.base + h, Number(b.name), size);
      }
      // Planted banks and planters: four corners each (map point, height), drawn with the lawn's grass.
      const green: number[] = m.children[0]?.userData.turf ?? [];
      for (let i = 0; i < green.length; i += 12) {
        const q = [0, 3, 6, 9].map(k => [green[i + k], lv.base + green[i + k + 2], -green[i + k + 1]]);
        const s = q[2].map((v, k) => v - q[0][k]), t = q[3].map((v, k) => v - q[1][k]);
        const n = [s[1] * t[2] - s[2] * t[1], s[2] * t[0] - s[0] * t[2], s[0] * t[1] - s[1] * t[0]], len = Math.hypot(...n) || 1;
        const up = Math.abs(n[1]) > len * 0.5, east = Math.abs(n[0]) > Math.abs(n[2]);
        turf.quad(q[0], q[1], q[2], q[3], n.map(v => v / len), q.map(p => up ? [p[0] / 6, -p[2] / 6] : [p[east ? 2 : 0] / 6, p[1] / 6]), [1, 1, 1]);
      }
      if (m.children[0]?.userData.ownBase) continue; // walls reach below the ground, floors are modelled
      // Foundation from the lowest ground to the ground floor, so no model ever floats on a slope.
      // (left open under any canopy drawn over the footprint: an arcade the cart drives through).
      const over = ctx.buildings.filter(cp => cp.style === 'canopy' && cp.outer.some(p => pointInRing(p, ring)));
      const fr = ensureCCW(insetRing(ring, 0.06) ?? ring);
      for (let i = 0; i < fr.length; i++) {
        const seg = resample([fr[i], fr[(i + 1) % fr.length]], 2);
        for (let k = 0; k < seg.length - 1; k++) {
          const m: Pt = [(seg[k][0] + seg[k + 1][0]) / 2, (seg[k][1] + seg[k + 1][1]) / 2];
          if (over.some(cp => pointInRing(m, cp.outer))) continue;
          addWalls(kit.concrete, [seg[k], seg[k + 1]], lv.lo - 0.6, lv.base + 0.15, [0.84, 0.82, 0.78], false, 2, 1);
        }
      }
      // Floor slab at the ground-floor level across the footprint: where a model's ground floor
      // is open (an arcade, a recessed entrance, glass), it stands on paving, not on the lawn.
      addFlatPolygon(kit.concrete, fr, b.holes ?? [], lv.base + 0.02, [0.8, 0.79, 0.76]);
      continue;
    }
    buildBuilding(b, T, mats.styles, kit);
    if (++nb % 2 === 0) yield;
  }
  for (const [style, mb] of walls) addMesh(base, mb, mats.facades[style] ?? mats.facades.precast, { cast: true });
  addMesh(base, turf, mats.turf);
  addMesh(base, kit.roofs, mats.roof, { cast: true });
  addMesh(base, kit.shingles, mats.shingle, { cast: true });
  addMesh(base, kit.white, mats.whiteV, { cast: true });
  // Foundations and floor slabs: within the detail range only (they are centimetres tall from
  // further away, and were a draw call for every chunk to the horizon).
  if (!far) addMesh(detail, kit.concrete, mats.concreteV, { cast: true });
  addMesh(base, kit.glass, mats.curtainGlass);
  addMesh(base, kit.metal, mats.metalV, { cast: true });
  addMesh(detail, kit.rail, mats.metalV);
  addMesh(base, kit.timber, mats.timber, { cast: true });
  addMesh(detail, kit.numbers, mats.numbers);
  addMesh(base, kit.stone, mats.stoneV, { cast: true });
  const hvac = kit.hvac;
  const S = getShared();
  if (hvac.length) detail.add(instanced(S.hvac, mats.hvac, hvac.length, (i, m) => {
    const [x, y, z, sx, yaw] = hvac[i];
    m.compose(tp.set(x, y, z), tq.setFromAxisAngle(UP, yaw), ts.set(sx, 1.4, sx * 0.7));
  }, false));
  if (far) {
    // Far trees: one low-poly blob per tree, one draw call per chunk.
    if (c.trees.length) {
      const col = new THREE.Color();
      const blob = instanced(S.blob, mats.blob, c.trees.length, (i, m) => {
        const [x, y, h, r] = c.trees[i];
        m.compose(tp.set(x, T.heightAt(x, y) - 0.05, -y), tq.setFromAxisAngle(UP, hash(`${x},${y}`) * 6.28), ts.set(r, h, r));
      }, false);
      c.trees.forEach((t, i) => { const v = hash(`${t[0]}c${t[1]}`); blob.setColorAt(i, (v < 0.78 ? col.setHSL(0.22 + v * 0.05, 0.42, 0.33 + v * 0.06) : v < 0.93 ? col.setHSL(0.13 + (v - 0.78), 0.45, 0.36) : col.setHSL(0.07, 0.3, 0.3)).multiplyScalar(0.55)); });
      farOnly.add(blob);
    }
    for (const g of Object.values(groups)) { tallFirst(g, mats); yield* batchByMaterial(g); }
    return groups;
  }

  yield;
  // --- Markings ---
  buildProbe.stage = 'markings';
  const marks = new Map<string, MeshBuilder>([['y', new MeshBuilder()], ['w', new MeshBuilder()]]);
  // Lane lines stop short of intersections, as painted lines do.
  const clear = (pts: Pt[], r: number) => trimNear(pts, q => ctx.junctionNear(q, r));
  const avoid: Pt[] = [...c.crossings.map(cr => cr.pts[Math.floor(cr.pts.length / 2)]), ...c.stops.map(st => st.p)];
  const paved = (p: Pt) => ctx.onRoad(p, -0.35);
  const owns = (p: Pt) => Math.floor(p[0] / CHUNK_SIZE) === c.cx && Math.floor(p[1] / CHUNK_SIZE) === c.cy;
  for (const r of c.roads) {
    if (!DRIVABLE.has(r.cls) || r.cls === 'construction') continue;
    const major = ['secondary', 'tertiary', 'unclassified', 'secondary_link', 'tertiary_link'].includes(r.cls);
    const jr = r.w / 2 + 2.5;
    if (!r.oneway && major && r.w >= 6.5 && !r.noLines) {
      for (const piece of clear(simplify(r.pts, 0.02), jr)) for (const off of [-0.12, 0.12]) addDrapedRibbon(marks.get('y')!, offsetLine(piece, off), 0.1, T, LIFT.marking, YELLOW, 4);
    }
    const lanes = r.lanes ?? 0;
    if (r.oneway && lanes >= 2 && r.cls !== 'service') for (const piece of clear(r.pts, jr)) for (let k = 1; k < lanes; k++) dashes(marks.get('w')!, offsetLine(piece, -r.w / 2 + r.w * k / lanes), T, WHITE);
    // Two-way roads with two or more lanes one way (a turn lane beside a through lane): dashed
    // white lines between that direction's lanes, as painted. Forward lanes are right of the
    // centre line, backward lanes left of it.
    if (!r.oneway && major && r.w >= 6.5 && !r.noLines) {
      const f = r.lanesF ?? 0, bk = r.lanesB ?? 0;
      for (const piece of clear(r.pts, jr)) {
        for (let k = 1; k < f; k++) dashes(marks.get('w')!, offsetLine(piece, -r.w / 2 + (r.w / 2) * k / f), T, WHITE);
        for (let k = 1; k < bk; k++) dashes(marks.get('w')!, offsetLine(piece, r.w / 2 - (r.w / 2) * k / bk), T, WHITE);
      }
    }
    // Lane-use arrows from turn:lanes, placed along the whole way (not the chunk piece).
    const full = r.full ?? r.pts;
    if (r.turnF) laneArrows(marks.get('w')!, full, r.w, r.turnF, r.oneway ? r.lanes ?? 1 : r.lanesF ?? 1, r.oneway ? 0 : r.lanesB ?? 1, T, avoid, owns, paved);
    if (r.turnB) laneArrows(marks.get('w')!, [...full].reverse(), r.w, r.turnB, r.lanesB ?? 1, r.lanesF ?? 1, T, avoid, owns, paved);
  }
  for (const cr of c.crossings) {
    // Continental crosswalk: 0.6 m bars parallel to the traffic on the road being crossed, 1.2 m
    // apart across it, each as long as the crosswalk is wide. The bars cover the mapped crossing
    // and continue to the curb at both ends (mapped ways often stop short of it), skipping any
    // median, so a crosswalk is never painted half way.
    const mid = cr.pts[Math.floor(cr.pts.length / 2)];
    const t = roadTangentNear(c.roads, mid);
    if (!t || !ctx.onRoad(mid, -0.3)) continue;
    const n: Pt = [-t[1], t[0]];
    // Mapped extent of the crossing across the road, then out to the curb at each end.
    const along = cr.pts.map(p => (p[0] - mid[0]) * n[0] + (p[1] - mid[1]) * n[1]);
    let lo = Math.min(0, ...along), hi = Math.max(0, ...along);
    const on = (d: number) => ctx.onRoad([mid[0] + n[0] * d, mid[1] + n[1] * d], -0.3);
    while (!on(lo) && lo < hi) lo += 0.3;
    while (!on(hi) && hi > lo) hi -= 0.3;
    while (lo > -30 && on(lo - 0.3)) lo -= 0.3;
    while (hi < 30 && on(hi + 0.3)) hi += 0.3;
    const span = hi - lo;
    if (span < 2.5) continue;
    const k = Math.max(1, Math.floor((span - 0.6) / 1.2) + 1), start = lo + (span - (k - 1) * 1.2) / 2;
    for (let i = 0; i < k; i++) {
      const q: Pt = [mid[0] + n[0] * (start + i * 1.2), mid[1] + n[1] * (start + i * 1.2)];
      const a: Pt = [q[0] - t[0] * cr.w / 2, q[1] - t[1] * cr.w / 2], b: Pt = [q[0] + t[0] * cr.w / 2, q[1] + t[1] * cr.w / 2];
      if (!ctx.onRoad(a, -0.2) || !ctx.onRoad(b, -0.2)) continue;
      addDrapedRibbon(marks.get('w')!, [a, b], 0.6, T, LIFT.marking, WHITE, 4);
    }
  }
  for (const s of c.stops) {
    // Stop bars only on streets (lot-internal stop points get none), across the approach lanes:
    // the whole width of a one-way road, the right half of a two-way one.
    if (ctx.inParking(s.p)) continue;
    const [dx, dy] = s.dir, nx = -dy, ny = dx;
    const oneway = nearestRoad(c.roads, s.p)?.oneway;
    const side = s.fwd >= 0 ? -1 : 1; // right of travel
    const from = oneway ? -(s.w / 2 - 0.3) : 0.2;
    const a: Pt = [s.p[0] + nx * from * side, s.p[1] + ny * from * side], b: Pt = [s.p[0] + nx * (s.w / 2 - 0.3) * side, s.p[1] + ny * (s.w / 2 - 0.3) * side];
    addDrapedRibbon(marks.get('w')!, [a, b], 0.45, T, LIFT.marking, WHITE, 4);
  }
  // Stop and yield signs on the right of the approaching lane, facing the driver.
  const signs: THREE.Matrix4[] = [], yields: THREE.Matrix4[] = [];
  const placedSigns: Pt[] = [];
  for (const s of c.stops) {
    const sgn = s.fwd >= 0 ? 1 : -1;
    const tx = s.dir[0] * sgn, ty = s.dir[1] * sgn; // travel direction
    const rx = ty, ry = -tx; // right of travel
    // Lot-internal stop points (parking aisles) are not signed; elsewhere the sign goes on the first
    // spot beyond the kerb that is not road, lot, building or walk, and duplicates are dropped.
    if (ctx.inParking(s.p)) continue;
    let p: Pt | null = null;
    for (const off of [0.9, 1.5, 2.2]) {
      const q: Pt = [s.p[0] + rx * (s.w / 2 + off) - tx * 0.6, s.p[1] + ry * (s.w / 2 + off) - ty * 0.6];
      if (ctx.onRoad(q, 0.15) || ctx.inParking(q) || ctx.inBuilding(q) || ctx.inWater(q)) continue;
      if (ctx.onPath(q, -0.3) && off < 2.2) continue;
      p = q;
      break;
    }
    if (!p || placedSigns.some(o => Math.hypot(o[0] - p![0], o[1] - p![1]) < 4)) continue;
    placedSigns.push(p);
    const m = new THREE.Matrix4().compose(new THREE.Vector3(p[0], T.heightAt(p[0], p[1]), -p[1]), new THREE.Quaternion().setFromAxisAngle(UP, Math.atan2(-tx, ty)), new THREE.Vector3(1, 1, 1));
    (s.kind === 'give_way' ? yields : signs).push(m);
  }
  const Sg = getShared();
  // Sign posts join the chunk's merged metalwork; only the faces are drawn separately.
  const signPosts = new MeshBuilder(), at = new THREE.Vector3(), turn = new THREE.Quaternion(), unitScale = new THREE.Vector3();
  for (const m of [...signs, ...yields]) {
    m.decompose(at, turn, unitScale);
    stamp(signPosts, Sg.signPost, [at.x, -at.z], at.y, 2 * Math.atan2(turn.y, turn.w), [0.32, 0.35, 0.38]);
  }
  addMesh(detail, signPosts, mats.metalV, { cast: true });
  if (signs.length) for (const [geo, mat] of [[Sg.stopFace, mats.stopSign]] as const) detail.add(instanced(geo, mat, signs.length, (i, m) => m.copy(signs[i]), true));
  if (yields.length) for (const [geo, mat] of [[Sg.yieldFace, mats.yieldSign]] as const) detail.add(instanced(geo, mat, yields.length, (i, m) => m.copy(yields[i]), true));
  // Traffic signals: a mast arm over each approach from its right corner.
  for (const sig of c.signals) for (const ap of sig.approaches) {
    const [tx, ty] = ap.dir, rx = ty, ry = -tx;
    const base: Pt = [sig.p[0] - tx * (ap.w / 2 + 4) + rx * (ap.w / 2 + 1.2), sig.p[1] - ty * (ap.w / 2 + 4) + ry * (ap.w / 2 + 1.2)];
    if (ctx.onRoad(base, -0.3) || ctx.inBuilding(base)) continue;
    signalPole(detail, base, [tx, ty], ap.w, T, mats);
  }
  for (const mb of marks.values()) addMesh(detail, mb, mats.layers.marking, { order: LAYER.marking });

  yield;
  // --- Curbs, bumps, stairs, barriers ---
  buildProbe.stage = 'curbs';
  const curb = new MeshBuilder();
  // Curb and gutter: a 15 cm concrete curb with a 0.45 m concrete gutter pan on the road side.
  const gutter = new MeshBuilder();
  // Raised medians between split carriageways: 18 cm curbed islands, grass-topped when wide.
  const medGrass = new MeshBuilder();
  for (const m of c.medians) {
    addDrapedStrip(curb, m.pts, m.w, 0.18, T, 0, [0.8, 0.79, 0.76]);
    if (m.w > 2) addDrapedRibbon(medGrass, m.pts, m.w - 0.5, T, 0.185, [0.95, 1.05, 0.9], 6, 1);
  }
  addMesh(base, medGrass, mats.layers.grass, { order: LAYER.marking + 2 });
  let nCurb = 0;
  for (const { pts: line, down } of c.curbs) {
    if (++nCurb % 6 === 0) yield;
    addDrapedStrip(curb, line, 0.16, 0.15, T, 0, [0.78, 0.77, 0.74], true, undefined, down);
    if (line.length < 2) continue;
    const m = Math.floor(line.length / 2), a = line[Math.max(0, m - 1)], b = line[Math.min(line.length - 1, m)];
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l;
    const mid: Pt = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    // Finished curbs run with the pavement on their left; for the raw map it has to be looked up.
    const side = c.walks ? 1 : ctx.onRoad([mid[0] + nx * 0.6, mid[1] + ny * 0.6]) ? 1 : ctx.onRoad([mid[0] - nx * 0.6, mid[1] - ny * 0.6]) ? -1 : 0;
    // One sloping quad per stretch, just proud of the asphalt, rather than a band cut along every ground
    // triangle (which made the gutters a third of the near ground's triangles).
    if (side) addGutter(gutter, line, side, 0.08, 0.45, LIFT.road + 0.045, LIFT.road + 0.015, T, [0.62, 0.61, 0.58], 1.5);
  }
  addMesh(detail, curb, mats.curb);
  // A 0.45 m band: near range only (beyond it the band is a pixel or two wide).
  addMesh(near, gutter, mats.layers.path, { order: LAYER.marking - 1 });

  const bumps = new MeshBuilder();
  for (const b of c.bumps) {
    const { left, right, base: h0 } = bumpSolid(b, T);
    const stripes = 6;
    for (let i = 0; i < left.length - 1; i++) {
      for (let k = 0; k < stripes; k++) {
        const t0 = k / stripes, t1 = (k + 1) / stripes;
        const lerp = (a: number[], bb: number[], t: number) => a.map((v, j) => v + (bb[j] - v) * t);
        const A = lerp(left[i], right[i], t0), B = lerp(left[i], right[i], t1), C = lerp(left[i + 1], right[i + 1], t1), D = lerp(left[i + 1], right[i + 1], t0);
        const col = k % 2 ? YELLOW : lin([0.12, 0.12, 0.12]);
        bumps.quad(A, B, C, D, [0, 1, 0], [[0, 0], [1, 0], [1, 1], [0, 1]], col);
      }
    }
    for (const row of [left, right]) {
      const p0 = row[0], p1 = row[row.length - 1];
      bumps.quad(p0, p1, [p1[0], h0 - 0.05, p1[2]], [p0[0], h0 - 0.05, p0[2]], [0, 1, 0], [[0, 0], [1, 0], [1, 1], [0, 1]], lin([0.15, 0.15, 0.15]));
    }
  }
  addMesh(detail, bumps, mats.bump);

  yield;
  const stairs = new MeshBuilder(), rails = new MeshBuilder();
  const stepWalks = new MeshBuilder();
  for (const s of c.steps) {
    const blocks = stairBlocks(s, T);
    if (!blocks.length) { addDrapedRibbon(stepWalks, s.pts, s.w, T, LIFT.path, PATH_COLOR.default, 1.5, s.w / 1.5); continue; }
    for (const blk of blocks) boxInto(stairs, blk.center, blk.size, blk.yaw, [1, 1, 1]);
    // Handrails on both sides: posts stand on the outer edge of each tread and the rail
    // follows the nosing line 0.9 m above it, sloping with the flight (no floating rails).
    if (s.handrail || blocks.length >= 4) {
      for (const side of [-1, 1]) {
        const pts: [Pt, number][] = blocks.map(blk => {
          const cs = Math.cos(blk.yaw), sn = Math.sin(blk.yaw);
          const off = side * (blk.size[2] / 2 - 0.12);
          const px = blk.center[0] - sn * off, py = -blk.center[2] + cs * off;
          return [[px, py] as Pt, blk.center[1] + blk.size[1] / 2];
        });
        // Order from the low end to the high end.
        pts.sort((x, y) => x[1] - y[1]);
        for (let i = 0; i < pts.length - 1; i++) railing(rails, pts[i][0], pts[i + 1][0], pts[i][1], pts[i + 1][1], 0.9, [0.55, 0.57, 0.6]);
      }
    }
  }
  addMesh(detail, stairs, mats.stairs, { cast: true });
  addMesh(base, stepWalks, mats.layers.path, { order: LAYER.path });
  addMesh(detail, rails, mats.metalV);

  yield;
  const fence = new MeshBuilder(), fencePosts = new MeshBuilder(), wallB = new MeshBuilder(), hedge = new MeshBuilder();
  const piers: Pt[] = [];
  let nBar = 0;
  for (const b of c.barriers) {
    if (++nBar % 6 === 0) yield;
    if (b.kind === 'fence') {
      const h = b.h ?? 1.8;
      const rp = resample(b.pts, 3);
      let u = 0;
      for (let i = 0; i < rp.length - 1; i++) {
        const a = rp[i], e = rp[i + 1], len = Math.hypot(e[0] - a[0], e[1] - a[1]);
        if (len < 0.05) continue;
        const ha = T.heightAt(a[0], a[1]), he = T.heightAt(e[0], e[1]);
        const n = [-(e[1] - a[1]) / len, 0, -(e[0] - a[0]) / len];
        fence.quad([a[0], ha, -a[1]], [e[0], he, -e[1]], [e[0], he + h, -e[1]], [a[0], ha + h, -a[1]], n, [[u / 0.5, 0], [(u + len) / 0.5, 0], [(u + len) / 0.5, h / 0.5], [u / 0.5, h / 0.5]], [1, 1, 1]);
        boxInto(fencePosts, [a[0], ha + h / 2, -a[1]], [0.06, h + 0.05, 0.06], 0, [1, 1, 1]);
        railSegment(fencePosts, [a[0], ha + h, -a[1]], [e[0], he + h, -e[1]]);
        u += len;
      }
      const last = rp[rp.length - 1];
      boxInto(fencePosts, [last[0], T.heightAt(last[0], last[1]) + h / 2, -last[1]], [0.06, h + 0.05, 0.06], 0, [1, 1, 1]);
    } else if (b.kind === 'hedge') {
      const h = b.h ?? 1.2, { left, right } = ribbonEdges(b.pts, 1.0), n = b.pts.length - 1;
      addDrapedStrip(hedge, b.pts, 1.0, h, T, 0, [1, 1, 1]);
      // Closed ends: the strip itself has only a top and two sides.
      for (const [p, q, from, to] of [[left[0], right[0], b.pts[1], b.pts[0]], [right[n], left[n], b.pts[n - 1], b.pts[n]]]) {
        const l = Math.hypot(to[0] - from[0], to[1] - from[1]) || 1, hp = T.heightAt(p[0], p[1]), hq = T.heightAt(q[0], q[1]);
        hedge.quad([q[0], hq - 0.05, -q[1]], [p[0], hp - 0.05, -p[1]], [p[0], hp + h, -p[1]], [q[0], hq + h, -q[1]], [(to[0] - from[0]) / l, 0, -(to[1] - from[1]) / l], [[0, 0], [1, 0], [1, h], [0, h]], [0.85, 0.85, 0.85]);
      }
    }
    // Service yards and their gates go in the same mesh as the low walls.
    else if (b.yard) yardWall(wallB, b.pts, b.h!, T, YARD[b.yard], piers);
    else if (b.kind === 'gate') yardGate(wallB, b.pts[0], b.pts[b.pts.length - 1], b.h!, T);
    // Garden and retaining walls: low stone seat walls (OSM rarely maps their height).
    else addDrapedStrip(wallB, b.pts, b.kind === 'retaining_wall' ? 0.35 : 0.3, Math.min(b.h ?? 0.6, 0.9), T, 0, lin([0.8, 0.74, 0.64]));
  }
  addMesh(detail, fence, mats.fence);
  addMesh(detail, fencePosts, mats.galvanized);
  addMesh(detail, wallB, mats.wall, { cast: true });
  addMesh(detail, hedge, mats.hedge, { cast: true });

  yield;
  // --- Trees ---
  buildProbe.stage = 'trees';
  if (c.trees.length) {
    const byKind: Record<TreeKind, Tree[]> = { spreading: [], round: [], columnar: [], cone: [] };
    for (const t of c.trees) byKind[treeKind(t)].push(t);
    const col = new THREE.Color();
    const crown = (t: Tree) => {
      const v = hash(`${t[0]}c${t[1]}`);
      if (onMall(t[0], t[1])) return col.setHSL(0.27 + v * 0.03, 0.36, 0.27 + v * 0.04);
      // Mostly evergreen live oak, with some bronze and rust red oaks and elms (winter).
      if (v < 0.84) return col.setHSL(0.22 + v * 0.05, 0.36, 0.34 + v * 0.06);
      if (v < 0.94) return col.setHSL(0.11 + (v - 0.84) * 0.4, 0.38, 0.36);
      return col.setHSL(0.06, 0.36, 0.32);
    };
    const placeTree = (list: Tree[]) => (i: number, m: THREE.Matrix4) => {
      const [x, y, h, r] = list[i];
      if (onMall(x, y)) { // crowns meet along the row but leave the walks between rows open
        m.compose(tp.set(x, T.heightAt(x, y) - 0.05, -y), tq.setFromAxisAngle(UP, hash(`${x},${y}`) < 0.5 ? 0 : Math.PI), ts.set(r, h, 3.9));
        return;
      }
      m.compose(tp.set(x, T.heightAt(x, y) - 0.05, -y), tq.setFromAxisAngle(UP, hash(`${x},${y}`) * 6.28), ts.set(r, h, r));
    };
    for (const kind of Object.keys(byKind) as TreeKind[]) {
      const list = byKind[kind];
      if (!list.length) continue;
      detail.add(instanced(S.trees[kind].trunk, mats.bark, list.length, placeTree(list), true));
      // The shadow pass always uses the light crown, on a layer only the sun's shadow camera renders.
      const sh = instanced(S.trees[kind].lite, mats.leaves, list.length, placeTree(list), true);
      list.forEach((t, i) => sh.setColorAt(i, crown(t)));
      sh.layers.set(SHADOW_ONLY_LAYER);
      detail.add(sh);
      // Visible crowns per 80 m cell: full crowns only close to the camera, light ones beyond.
      const cells = new Map<string, Tree[]>();
      for (const t of list) { const k = Math.floor(t[0] / 80) + ',' + Math.floor(t[1] / 80); if (!cells.has(k)) cells.set(k, []); cells.get(k)!.push(t); }
      // Detailed crowns are one mesh per cell, so only cells with a tree in range are drawn;
      // the light crowns of the whole chunk are one mesh. Which of the two each tree shows is
      // decided per tree in the shader (lodFade).
      for (const cl of cells.values()) {
        const cx = cl.reduce((s, t) => s + t[0], 0) / cl.length, cy = cl.reduce((s, t) => s + t[1], 0) / cl.length;
        const leaves = instanced(S.trees[kind].leaves, mats.leaves, cl.length, placeTree(cl), false);
        cl.forEach((t, i) => leaves.setColorAt(i, crown(t)));
        leaves.userData.cell = [cx, cy];
        leaves.userData.radius = Math.max(...cl.map(t => Math.hypot(t[0] - cx, t[1] - cy)));
        leaves.userData.reach = 'trees';
        leaves.visible = false;
        groups.trees.add(leaves);
      }
      const lite = instanced(S.trees[kind].lite, mats.leavesFar, list.length, placeTree(list), false);
      list.forEach((t, i) => lite.setColorAt(i, crown(t)));
      groups.trees.add(lite);
    }
    // Far away every tree is the same low-poly blob: one draw call per chunk.
    const blob = instanced(S.blob, mats.blob, c.trees.length, placeTree(c.trees), false);
    c.trees.forEach((t, i) => blob.setColorAt(i, crown(t).multiplyScalar(0.55)));
    farOnly.add(blob);
    // Trees standing in paving get a mulched tree pit, as on the real plazas and lots.
    const pits = new MeshBuilder();
    for (const t of c.trees) {
      const p: Pt = [t[0], t[1]];
      if (ctx.onPath(p, 0) || ctx.inPlaza(p) || ctx.inParking(p) || onMall(p[0], p[1])) addDrapedDisc(pits, p, 1.3, T, LIFT.marking + 0.003, lin([0.36, 0.27, 0.19]), 2, 12);
    }
    addMesh(detail, pits, mats.layers.dirt, { order: LAYER.marking + 1 });
    for (const t of c.trees) aoBlob(ao, t[0], t[1], t[3] * 0.3, t[3] * 0.3, 0, T, 0.45, 14, t[3] * 0.8);
  }
  // One occlusion mesh per chunk: wall skirts and tree shadows.
  addMesh(detail, ao, mats.occlusion, { receive: false, order: LAYER.marking + 2 });

  yield;
  // --- Street furniture ---
  buildProbe.stage = 'furniture';
  const yawOf = (p: Pt, k: number) => rnd(k + Math.round(p[0] * 7 + p[1] * 13)) * 6.28;
  // Benches and racks front the walk they stand beside (which way they face is not mapped).
  const paving = (q: Pt) => ctx.onPath(q, 0) || ctx.inPlaza(q);
  const put = (pts: Pt[], geo: THREE.BufferGeometry, mat: THREE.Material, group: THREE.Group, cast: boolean, salt: number) => {
    if (!pts.length) return;
    group.add(instanced(geo, mat, pts.length, (i, m) => m.compose(tp.set(pts[i][0], T.heightAt(pts[i][0], pts[i][1]), -pts[i][1]), tq.setFromAxisAngle(UP, yawOf(pts[i], salt)), ts.set(1, 1, 1)), cast));
  };
  // Lamps: arm lamps reach over the street they stand beside (or into the lot they light);
  // everywhere else the campus walk lamp with its saucer top. Merged, so they add no draw calls.
  const lampPoles = new MeshBuilder(), lampHeads = new MeshBuilder();
  const pools = new MeshBuilder(); // light pools under the heads (shown at night)
  let nLamp = 0;
  for (const p of c.lamps) {
    if (++nLamp % 12 === 0) yield;
    const y = T.heightAt(p[0], p[1]);
    const street = ctx.inParking(p) ? ([Math.sin(yawOf(p, 11)), -Math.cos(yawOf(p, 11))] as Pt) : toward(p, q => ctx.onRoad(q, 0) || ctx.inParking(q), 4.5);
    if (street) {
      stamp(lampPoles, groundsPart('StreetLamp_Pole'), p, y, facing(street));
      stamp(lampHeads, groundsPart('StreetLamp_Head'), p, y, facing(street));
      aoBlob(pools, p[0] + street[0] * 1.15, p[1] + street[1] * 1.15, 0.01, 0.01, 0, T, 0, 16, 7);
    } else {
      stamp(lampPoles, groundsPart('WalkLamp_Pole'), p, y, 0);
      stamp(lampHeads, groundsPart('WalkLamp_Head'), p, y, 0);
      aoBlob(pools, p[0], p[1], 0.01, 0.01, 0, T, 0, 16, 5);
    }
  }
  addMesh(detail, lampPoles, mats.metalV, { cast: true });
  addMesh(detail, lampHeads, mats.lampHead);
  yield;
  addMesh(detail, pools, mats.lampPool, { receive: false, order: LAYER.marking + 3 });
  put(c.flagpoles, S.flagpole, mats.galvanized, detail, true, 3);
  // Small furniture is one merged mesh per chunk (it was a draw call per kind).
  const small = new MeshBuilder();
  const place = (pts: Pt[], geo: THREE.BufferGeometry, col: number[], salt: number, front = false) => {
    for (const p of pts) {
      const d = front && toward(p, paving, 6);
      stamp(small, geo, p, T.heightAt(p[0], p[1]), d ? facing(d) : yawOf(p, salt), col);
    }
  };
  place(c.benches, S.bench, [0.012, 0.07, 0.042], 21, true); // dark green steel slats
  yield;
  place(c.bollards, S.bollard, [0.042, 0.045, 0.05], 5);
  place(c.bikeRacks, S.bikeRack, [0.85, 0.82, 0.72], 7, true); // cream
  place(c.bins, S.bin, [0.028, 0.032, 0.037], 9);
  addMesh(near, small, mats.metalV);

  yield;
  buildProbe.stage = 'extras';
  yield* buildExtras(c, ctx, mats, { base, detail, near, cells: groups.trees });
  buildProbe.stage = 'landmarks';
  buildLandmarks(c, ctx, mats, { base, detail, near }, ctx.buildings);
  buildProbe.stage = 'batch';
  for (const g of Object.values(groups)) { tallFirst(g, mats); yield* batchByMaterial(g); }
  return groups;
}

/**
 * Puts walls, roofs, trees and cars ahead of the ground in the draw order. Low things (curbs,
 * steps, slabs, bumps) stay after it: the ground layers lie a few centimetres above the
 * terrain and would cover their feet.
 */
function tallFirst(g: THREE.Group, mats: CampusMaterials) {
  const tall = new Set<THREE.Material>([
    ...Object.values(mats.facades), mats.roof, mats.shingle, mats.whiteV, mats.stoneV, mats.timber, mats.turf,
    mats.bark, mats.leaves, mats.leavesFar, mats.blob, mats.carBody, mats.carBodyFar,
  ]);
  g.traverse(o => { const m = o as THREE.Mesh; if (m.isMesh && m.renderOrder === 0 && tall.has(m.material as THREE.Material)) m.renderOrder = LAYER.tall; });
}

/**
 * Draw-call batching: merges the plain meshes under `g` that share a material (and
 * draw order, shadow flags and vertex layout) into one mesh, in g's frame. A chunk's
 * building models arrive as ~10 meshes per building and the ground, walls and props as
 * one mesh per layer per builder pass; after this each material draws once per group.
 * Instanced meshes (trees, cars, props) and per-cell LOD meshes are left as they are.
 */
export function* batchByMaterial(g: THREE.Group): Generator<void, void, void> {
  g.updateMatrixWorld(true);
  const inv = g.matrixWorld.clone().invert();
  const buckets = new Map<string, THREE.Mesh[]>();
  g.traverse(o => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || (m as THREE.InstancedMesh).isInstancedMesh || Array.isArray(m.material) || m.userData.cell || !m.visible) return;
    const geo = m.geometry;
    if (geo.morphAttributes && Object.keys(geo.morphAttributes).length) return;
    if (!geo.attributes.position || (geo.attributes.position as THREE.BufferAttribute).array === null) return;
    const layout = Object.entries(geo.attributes).map(([k, a]) => k + a.itemSize + (a.normalized ? 'n' : '')).sort().join(',');
    const key = [m.material.uuid, m.renderOrder, m.castShadow, m.receiveShadow, m.layers.mask, layout, !!geo.index].join('|');
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key)!.push(m);
  });
  const parts: THREE.Mesh[][] = [];
  for (const list of buckets.values()) {
    // Village models go into smaller meshes, split by place and not by list order, so that each
    // covers one part of the chunk: it leaves the view, and drops its thin parts, sooner.
    const thinned = list.some(m => m.userData.thin !== undefined), limit = thinned ? 12000 : 24000;
    if (thinned) {
      const at = (m: THREE.Mesh, k: 12 | 14) => m.matrixWorld.elements[k];
      const spread = (k: 12 | 14) => Math.max(...list.map(m => at(m, k))) - Math.min(...list.map(m => at(m, k)));
      const axis = spread(12) > spread(14) ? 12 : 14;
      list.sort((a, b) => at(a, axis) - at(b, axis));
    }
    let cur: THREE.Mesh[] = [], verts = 0;
    for (const m of list) {
      const n = m.geometry.attributes.position.count;
      if (cur.length && verts + n > limit) { parts.push(cur); cur = []; verts = 0; }
      cur.push(m); verts += n;
    }
    if (cur.length) parts.push(cur);
  }
  for (const list of parts) {
    if (list.length < 2) continue;
    // Copying the parts and joining them are separate steps, with a pause every few parts.
    const geos: THREE.BufferGeometry[] = [];
    let copied = 0;
    for (const m of list) {
      geos.push(m.geometry.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld)));
      copied += m.geometry.attributes.position.count;
      if (copied > 8000) { copied = 0; yield; }
    }
    yield;
    const merged = mergeGeometries(geos);
    for (const x of geos) x.dispose();
    if (!merged) continue;
    // Keep the models' thin parts together at the end of the joined index too.
    let thin: number[] | undefined;
    if (merged.index && list.some(m => m.userData.thin !== undefined)) {
      const from = merged.index.array, parts: number[][] = [[], [], []];
      let at = 0;
      for (const m of list) {
        const n = m.geometry.index!.count, [a, b] = m.userData.thin ?? [n, n];
        for (let i = 0; i < n; i++) parts[i < a ? 0 : i < b ? 1 : 2].push(from[at + i]);
        at += n;
      }
      merged.setIndex(parts.flat());
      thin = [parts[0].length, parts[0].length + parts[1].length];
    }
    merged.computeBoundingSphere();
    merged.computeBoundingBox();
    if (import.meta.env.PROD) {
      for (const a of Object.values(merged.attributes)) (a as THREE.BufferAttribute).onUpload(function (this: { array: unknown }) { this.array = null; });
    }
    const first = list[0];
    const out = new THREE.Mesh(merged, first.material);
    out.name = (first.material as THREE.Material).name || first.name;
    out.castShadow = first.castShadow;
    out.receiveShadow = first.receiveShadow;
    out.renderOrder = first.renderOrder;
    out.layers.mask = first.layers.mask;
    if (thin !== undefined) out.userData.thin = thin;
    for (const m of list) {
      m.removeFromParent();
      // Chunk-built geometry is owned here; model geometry is shared with its template.
      if (!m.userData.shared) m.geometry.dispose();
    }
    g.add(out);
    yield;
  }
  // Model groups left empty after merging.
  const empties: THREE.Object3D[] = [];
  g.traverse(o => { if (o !== g && !(o as THREE.Mesh).isMesh && o.children.length === 0) empties.push(o); });
  for (const o of empties) o.removeFromParent();
}

function treeKind(t: Tree): TreeKind {
  // The young trees at the mall's south end share the magnolias' model: another kind there costs draw calls.
  if (onMall(t[0], t[1]) || (t[1] < -110 && t[1] > -128 && t[0] > 160 && t[0] < 220)) return 'cone';
  const ratio = t[3] / Math.max(1, t[2]);
  return ratio < 0.2 ? 'columnar' : ratio > 0.55 ? 'spreading' : 'round';
}

function offsetLine(pts: Pt[], off: number): Pt[] {
  if (Math.abs(off) < 1e-3) return pts;
  const { left, right } = ribbonEdges(pts, Math.abs(off) * 2);
  return off > 0 ? left : right;
}

/** The drivable road whose centreline passes nearest to p. */
function nearestRoad(roads: Road[], p: Pt): Road | undefined {
  let best: Road | undefined, bd = Infinity;
  for (const r of roads) {
    if (!DRIVABLE.has(r.cls)) continue;
    for (let i = 0; i < r.pts.length - 1; i++) {
      const a = r.pts[i], b = r.pts[i + 1], dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy || 1;
      const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2));
      const d = Math.hypot(a[0] + dx * t - p[0], a[1] + dy * t - p[1]);
      if (d < bd) { bd = d; best = r; }
    }
  }
  return best;
}

function dashes(mb: MeshBuilder, pts: Pt[], T: Terrain, color: number[]) {
  const rp = resample(pts, 1);
  let d = 0;
  for (let i = 1; i < rp.length; i++) {
    if (d % 12 < 3) addDrapedRibbon(mb, [rp[i - 1], rp[i]], 0.12, T, LIFT.marking, color, 4);
    d += Math.hypot(rp[i][0] - rp[i - 1][0], rp[i][1] - rp[i - 1][1]);
  }
}

export function boxInto(mb: MeshBuilder, c: number[], size: number[], yaw: number, color: number[], uv = 1) {
  const [hx, hy, hz] = size.map(v => v / 2);
  const cs = Math.cos(yaw), sn = Math.sin(yaw);
  // Map-space yaw (counter-clockwise from east) -> world: x' = x cos - y sin (east), north' = x sin + y cos.
  const P = (x: number, y: number, z: number) => [c[0] + x * cs - z * sn, c[1] + y, c[2] - (x * sn + z * cs)];
  const N = (x: number, z: number) => [x * cs - z * sn, 0, -(x * sn + z * cs)];
  const f = [
    [P(-hx, hy, -hz), P(hx, hy, -hz), P(hx, hy, hz), P(-hx, hy, hz), [0, 1, 0]],
    [P(hx, -hy, -hz), P(hx, hy, -hz), P(hx, hy, hz), P(hx, -hy, hz), N(1, 0)],
    [P(-hx, -hy, -hz), P(-hx, hy, -hz), P(-hx, hy, hz), P(-hx, -hy, hz), N(-1, 0)],
    [P(-hx, -hy, hz), P(hx, -hy, hz), P(hx, hy, hz), P(-hx, hy, hz), N(0, 1)],
    [P(-hx, -hy, -hz), P(hx, -hy, -hz), P(hx, hy, -hz), P(-hx, hy, -hz), N(0, -1)],
  ];
  for (const [a, b, cc, d, n] of f) mb.quad(a, b, cc, d, n, [[0, 0], [size[0] * uv, 0], [size[0] * uv, size[1] * uv], [0, size[1] * uv]], color);
}

/** Half-section of a yard wall or pier of half-width `w`: [half-width, height, colour of the face up to the next point]. */
function yardSection(w: number, h: number, s: YardStyle): [number, number, number[]][] {
  return [[w + 0.06, -0.3, s.base], [w + 0.06, 0.45, s.cap], [w, 0.51, s.wall], [w, h, s.cap], [w + 0.07, h, s.cap], [w + 0.07, h + 0.12, s.cap], [0, h + 0.17, s.cap]];
}

/** One face of a section between two plan edges, given the plan points of its lower and upper edge. */
function yardFace(mb: MeshBuilder, lo: [Pt, Pt], hi: [Pt, Pt], z: number[], u: [number, number], v: [number, number], color: number[], uv: number) {
  const q = [[lo[0][0], z[0], -lo[0][1]], [lo[1][0], z[1], -lo[1][1]], [hi[1][0], z[2], -hi[1][1]], [hi[0][0], z[3], -hi[0][1]]];
  const s = q[2].map((c, k) => c - q[0][k]), t = q[3].map((c, k) => c - q[1][k]);
  const n = [s[1] * t[2] - s[2] * t[1], s[2] * t[0] - s[0] * t[2], s[0] * t[1] - s[1] * t[0]], len = Math.hypot(...n) || 1;
  const at = (x: number, y: number) => uv ? [x * uv, y * uv] : [0.06, 0.06]; // smooth: one plain spot of the texture
  mb.quad(q[0], q[1], q[2], q[3], n.map(c => c / len), [at(u[0], v[0]), at(u[1], v[0]), at(u[1], v[1]), at(u[0], v[1])], color);
}

/** A service yard's wall: base course, wall and sloped cap, with capped piers at its ends, at its corners and every 6 m or so. */
function yardWall(mb: MeshBuilder, pts: Pt[], h: number, T: HeightSource, style: YardStyle, piers: Pt[]) {
  const line: Pt[] = [], turn: [Pt, number][] = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.round(len / 6)), yaw = Math.atan2(b[1] - a[1], b[0] - a[0]);
    for (let k = 0; k < n; k++) {
      const p: Pt = [a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n];
      line.push(p); turn.push([p, yaw]);
    }
    if (i === pts.length - 2) { line.push(b); turn.push([b, yaw]); }
  }
  const ground = line.map(p => T.heightAt(p[0], p[1])), section = yardSection(0.15, h, style);
  const sides = section.map(([w]) => ribbonEdges(line, w * 2));
  let u = 0;
  for (let i = 0; i < line.length - 1; i++) {
    const len = Math.hypot(line[i + 1][0] - line[i][0], line[i + 1][1] - line[i][1]);
    for (let k = 0; k < section.length - 1; k++) {
      const z0 = section[k][1], z1 = section[k + 1][1], lo = sides[k], hi = sides[k + 1];
      const v: [number, number] = [z0, z0 === z1 ? z0 + 0.07 : z1];
      yardFace(mb, [lo.right[i], lo.right[i + 1]], [hi.right[i], hi.right[i + 1]], [ground[i] + z0, ground[i + 1] + z0, ground[i + 1] + z1, ground[i] + z1], [u, u + len], v, section[k][2], style.uv);
      yardFace(mb, [lo.left[i + 1], lo.left[i]], [hi.left[i + 1], hi.left[i]], [ground[i + 1] + z0, ground[i] + z0, ground[i] + z1, ground[i + 1] + z1], [u + len, u], v, section[k][2], style.uv);
    }
    u += len;
  }
  const post = yardSection(0.25, h + 0.12, style);
  turn.forEach(([p, yaw], i) => {
    if (piers.some(o => Math.hypot(o[0] - p[0], o[1] - p[1]) < 1.2)) return;
    piers.push(p);
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const corner = (w: number, k: number): Pt => { const x = [-w, w, w, -w][k % 4], y = [-w, -w, w, w][k % 4]; return [p[0] + x * c - y * s, p[1] + x * s + y * c]; };
    for (let k = 0; k < post.length - 1; k++) for (let e = 0; e < 4; e++) {
      const [w0, z0, color] = post[k], [w1, z1] = post[k + 1], g = ground[i];
      yardFace(mb, [corner(w0, e), corner(w0, e + 1)], [corner(w1, e), corner(w1, e + 1)], [g + z0, g + z0, g + z1, g + z1], [0, 2 * w0], [z0, z1], color, style.uv);
    }
  });
}

/** Metal gate across an opening in a yard's wall: sheet, frame and upright ribs. */
function yardGate(mb: MeshBuilder, a: Pt, b: Pt, h: number, T: HeightSource) {
  const yaw = Math.atan2(b[1] - a[1], b[0] - a[0]), c = Math.cos(yaw), s = Math.sin(yaw), span = Math.hypot(b[0] - a[0], b[1] - a[1]);
  // One leaf for a walk-in gate, two for a wide one. They run the full width, into the piers, so ends without a pier close too.
  const narrow = span < 2, leaf = narrow ? span : span / 2;
  const foot = Math.max(T.heightAt(a[0], a[1]), T.heightAt(b[0], b[1])) + 0.08, top = h - 0.3;
  const box = (x: number, y: number, size: number[], color: number[]) =>
    boxInto(mb, [(a[0] + b[0]) / 2 + c * x, foot + y, -((a[1] + b[1]) / 2 + s * x)], size, yaw, color, 0);
  for (const side of narrow ? [0] : [-1, 1]) {
    const mid = side * leaf / 2, w = leaf - 0.04;
    box(mid, top / 2, [w, top, 0.04], YARD_GATE);
    for (const y of [0.05, top / 2, top - 0.05]) box(mid, y, [w, 0.1, 0.12], YARD_GATE_RIB);
    const ribs = Math.max(2, Math.round(w / 0.45));
    for (let i = 0; i <= ribs; i++) box(mid + (i / ribs - 0.5) * (w - 0.08), top / 2, [i % ribs ? 0.04 : 0.08, top, i % ribs ? 0.09 : 0.13], YARD_GATE_RIB);
  }
}

/** 5 cm bar between two world points (rails, fence tops, crossbars); slopes with them. */
export function railSegment(mb: MeshBuilder, a: number[], b: number[]) {
  beam(mb, [a[0], -a[2]], [b[0], -b[2]], a[1] - 0.025, b[1] - 0.025, 0.05, 0.05, [1, 1, 1]);
}

function nearestStepTop(blocks: ReturnType<typeof stairBlocks>, p: Pt) {
  let best = 0, bd = Infinity;
  for (const b of blocks) {
    const d = Math.hypot(b.center[0] - p[0], -b.center[2] - p[1]);
    if (d < bd) { bd = d; best = b.center[1] + b.size[1] / 2; }
  }
  return best;
}

/** Splits a polyline into the pieces that stay clear of `blocked` points (sampled every metre). */
export function trimNear(pts: Pt[], blocked: (p: Pt) => boolean): Pt[][] {
  const rp = resample(pts, 1);
  const out: Pt[][] = [];
  let cur: Pt[] = [];
  // The metre samples are only for testing; each piece keeps just the points where it bends.
  const flush = () => { if (cur.length >= 2) out.push(simplify(cur, 0.01)); cur = []; };
  for (const p of rp) {
    if (blocked(p)) flush(); else cur.push(p);
  }
  flush();
  return out;
}

/**
 * Lane-use arrow outline in lane coordinates (x along travel, y to the left),
 * about 3 m long with a 0.26 m shaft, after the MUTCD pavement-marking arrows.
 * `turn` -1 = left, 1 = right (mirrored), 0 = through.
 */
function arrowOutline(turn: number): Pt[] {
  const hw = 0.13;
  if (turn === 0) return [[-2.4, -hw], [0.2, -hw], [0.2, -0.42], [1.0, 0], [0.2, 0.42], [0.2, hw], [-2.4, hw]];
  // Shaft forward, then a quarter turn of radius 0.9 m to the side, then the head.
  const R = 0.9, pts: Pt[] = [[-2.4, -hw], [-0.6, -hw]];
  for (let k = 1; k <= 6; k++) { const a = (k / 6) * Math.PI / 2; pts.push([-0.6 + (R + hw) * Math.sin(a), R - (R + hw) * Math.cos(a)]); }
  pts.push([0.3 + 0.42, R], [0.3, R + 0.8], [0.3 - 0.42, R]);
  for (let k = 6; k >= 0; k--) { const a = (k / 6) * Math.PI / 2; pts.push([-0.6 + (R - hw) * Math.sin(a), R - (R - hw) * Math.cos(a)]); }
  pts.push([-2.4, hw]);
  return turn < 0 ? pts : pts.map(([x, y]) => [x, -y] as Pt).reverse();
}

/**
 * Lane-use arrows from an OSM turn:lanes value ("left|through;right"), one
 * set per lane, lanes listed left to right. Placed 12 m before the end of the
 * way in the direction of travel, moved back where a crosswalk or stop line
 * is within 4 m. Measured on the whole way (`pts`); only the chunk that
 * `owns` the arrow point draws it. `oppLanes` > 0 means a two-way road (this direction's lanes
 * are right of the centreline).
 */
function laneArrows(mb: MeshBuilder, pts: Pt[], w: number, turns: string, lanes: number, oppLanes: number, T: Terrain, avoid: Pt[], owns: (p: Pt) => boolean, paved: (p: Pt) => boolean) {
  const spec = turns.split('|');
  const n = Math.max(lanes, spec.length);
  if (pts.length < 2 || n < 1) return;
  // The centre line is drawn on the geometric centre, so on a two-way road this direction's
  // lanes share the right half of the width.
  const lw = oppLanes ? w / 2 / n : w / n;
  let len = 0;
  for (let i = 1; i < pts.length; i++) len += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  const at = (d: number) => {
    let acc = 0;
    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1], b = pts[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (acc + l >= d) { const t = (d - acc) / l; return { p: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t] as Pt, u: [(b[0] - a[0]) / l, (b[1] - a[1]) / l] as Pt }; }
      acc += l;
    }
    return null;
  };
  let r: ReturnType<typeof at> = null;
  for (let back = 12; back <= 24; back += 4) {
    if (len < back + 6) return;
    const q = at(len - back);
    if (q && !avoid.some(a => Math.hypot(a[0] - q.p[0], a[1] - q.p[1]) < 4 + w / 2)) { r = q; break; }
  }
  if (!r || !owns(r.p)) return;
  const { p, u } = r, left: Pt = [-u[1], u[0]];
  spec.forEach((s, i) => {
    // Lane centre, measured to the left of the way's centreline.
    const off = oppLanes ? -lw * (i + 0.5) : w / 2 - lw * (i + 0.5);
    const kinds = new Set(s.split(';').map(k => k.trim()).filter(Boolean).map(k => (/left/.test(k) ? -1 : /right/.test(k) ? 1 : 0)));
    if (s.trim() === '' || s.trim() === 'none') return;
    // A lane's arrows share one shaft (a through-and-right lane is one combined symbol, as
    // painted), and the whole symbol is centred in the lane: a turn arrow's head reaches 1.7 m
    // to one side of the shaft. Narrowed if the lane is too tight, 0.3 m clear of its lines.
    const shapes = [...kinds].map(arrowOutline), ys = shapes.flat().map(q => q[1]);
    const yMid = (Math.min(...ys) + Math.max(...ys)) / 2, span = Math.max(...ys) - Math.min(...ys);
    const k = Math.min(1, Math.max(0.4, (lw - 0.6) / span));
    for (const shape of shapes) {
      const poly = shape.map(([x, y]): Pt => { const yy = (y - yMid) * k + off; return [p[0] + u[0] * x + left[0] * yy, p[1] + u[1] * x + left[1] * yy]; });
      // Only where the whole arrow lies on the pavement (estimated widths can put a lane over the curb).
      if (!poly.every(paved)) continue;
      addDrapedPolygon(mb, poly, [], T, LIFT.marking + 0.002, WHITE, 4);
    }
  });
}

/** Galvanized mast-arm signal: pole on the corner, arm over the approach, one head per lane. */
function signalPole(group: THREE.Group, base: Pt, dir: Pt, w: number, T: Terrain, mats: CampusMaterials) {
  const mb = new MeshBuilder(), heads = new MeshBuilder();
  const y = T.heightAt(base[0], base[1]);
  const left: Pt = [-dir[1], dir[0]];
  boxInto(mb, [base[0], y + 3.4, -base[1]], [0.26, 6.8, 0.26], 0, [1, 1, 1]);
  const armLen = Math.min(12, w * 0.75 + 1.5);
  const end: Pt = [base[0] + left[0] * armLen, base[1] + left[1] * armLen];
  railSegment(mb, [base[0], y + 6.4, -base[1]], [end[0], y + 6.1, -end[1]]);
  const yaw = Math.atan2(dir[1], dir[0]);
  for (const f of [0.45, 0.85]) {
    const hp: Pt = [base[0] + left[0] * armLen * f, base[1] + left[1] * armLen * f];
    boxInto(heads, [hp[0], y + 5.6, -hp[1]], [0.36, 1.1, 0.36], yaw, [0.05, 0.05, 0.04]);
    // Lenses face oncoming traffic (against dir): red, amber, green, with green lit.
    for (const [k, col] of [[0, [0.25, 0.02, 0.02]], [1, [0.3, 0.2, 0.02]], [2, [0.1, 1.6, 0.4]]] as const) {
      const lp: Pt = [hp[0] - dir[0] * 0.19, hp[1] - dir[1] * 0.19];
      boxInto(heads, [lp[0], y + 5.95 - k * 0.34, -lp[1]], [0.04, 0.24, 0.24], yaw, col as unknown as number[]);
    }
  }
  addMesh(group, mb, mats.galvanized, { cast: true });
  addMesh(group, heads, mats.signalHead);
}

/** Unit direction of the drivable road nearest to p (within 12 m), or null. */
function roadTangentNear(roads: Road[], p: Pt): Pt | null {
  let best: Pt | null = null, bd = 12;
  for (const r of roads) {
    if (!DRIVABLE.has(r.cls)) continue;
    for (let i = 1; i < r.pts.length; i++) {
      const a = r.pts[i - 1], b = r.pts[i], dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy;
      if (!l2) continue;
      const u = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2));
      const d = Math.hypot(a[0] + dx * u - p[0], a[1] + dy * u - p[1]);
      if (d < bd) { bd = d; const l = Math.sqrt(l2); best = [dx / l, dy / l]; }
    }
  }
  return best;
}

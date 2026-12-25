import type { LatLon } from '../geo/projection.ts';
import { applySceneEdits, PLINTH_HEIGHT_SCALE, roadFlares, trimCurbs } from './sceneEdits.ts';

export type Pt = [number, number]; // [east, north] meters

export interface Building {
  /** The OSM name a reconstructed model was built under, when the shown name was corrected. */
  modelName?: string;
  id: string;
  name?: string;
  kind: string;
  h: number;
  minH?: number;
  hEst?: boolean;
  levels?: number;
  style: string;
  outer: Pt[];
  holes?: Pt[][];
  /** Bus shelters seen in a photo: the direction of the open side. They get the green campus frame. */
  open?: Pt;
}

export interface Road {
  id: number;
  name?: string;
  cls: string;
  svc?: string;
  fw?: string;
  w: number;
  lanes?: number;
  oneway?: boolean;
  /** Paving other than asphalt (concrete roads show panel joints). */
  surface?: string;
  /** Mapped lane_markings=no. */
  noLines?: boolean;
  /** Rutford Avenue's pedestrian promenade (striped paving). */
  promenade?: boolean;
  /** turn:lanes values (forward / backward) when they include a left-turn lane. */
  turnF?: string;
  turnB?: string;
  lanesF?: number;
  lanesB?: number;
  pts: Pt[];
  /** The whole way, on the per-chunk pieces made by `partition` (for features placed along the way). */
  full?: Pt[];
}

export interface Area { kind: string; outer: Pt[]; sport?: string; name?: string }
export interface Barrier { kind: string; pts: Pt[]; h?: number }
export interface Steps { id: number; pts: Pt[]; w: number; n?: number; handrail?: boolean; /** Always built as steps, however gentle the grade (a user's scene edit). */ force?: boolean }
/** Traffic calming on a road node: `dir` is the road direction, `w` its width. */
export interface Bump { p: Pt; kind: string; dir: Pt; w: number; len?: number }
export interface Crossing { pts: Pt[]; w: number }
/** `fwd`: 1 applies to traffic along `dir`, -1 against it, 0 unknown. */
export interface StopLine { p: Pt; dir: Pt; w: number; kind: string; fwd: number }
export interface Waterway { kind: string; pts: Pt[]; w: number }
/** [x, y, height m, crown radius m, fromOsm 0/1] */
export type Tree = [number, number, number, number, number];

export interface CampusData {
  meta: {
    origin: LatLon;
    source: string;
    attribution: string;
    osmTimestamp?: string;
    uncertain: Record<string, number>;
  };
  boundary: Pt[][];
  buildings: Building[];
  roads: Road[];
  areas: Area[];
  barriers: Barrier[];
  steps: Steps[];
  /** Curb lines (0.15 m outside the road edge) on curbed streets. */
  curbs: Pt[][];
  /** Raised medians between split one-way carriageways: centreline and width. */
  medians: { pts: Pt[]; w: number }[];
  bumps: Bump[];
  crossings: Crossing[];
  stops: StopLine[];
  waterways: Waterway[];
  /** OSM-mapped trees only; `treeList` holds the merged canopy-model list. */
  trees: Pt[];
  treeList: Tree[];
  lamps: Pt[];
  benches: Pt[];
  bollards: Pt[];
  kerbs: Pt[];
  flagpoles: Pt[];
  bikeRacks: Pt[];
  bins: Pt[];
  fountains: Pt[];
  /** [x, y, entrance kind, door type] */
  entrances: [number, number, string, string][];
  /** Signalised intersections: node and the direction (toward the node) and width of each approach. */
  signals: { p: Pt; approaches: { dir: Pt; w: number }[] }[];
}

/**
 * South end of the library mall, not in the map data: an arc of eight small trees and four half-moon
 * raised beds. Positions are measured on the 2018 laser scan (public domain) and the owner
 * confirmed them against a 2023 photo. Trees: x, y, height, crown radius, count. Beds: x, radius, y of the straight back edge, y of the round front's centre.
 */
const MALL_ARC: Tree[] = [[165.8, -123.5], [171.7, -120.3], [178.7, -117], [185.8, -116.7], [193.3, -116.8], [200.2, -117.3], [207.9, -120.3], [214.3, -124]]
  .map(([x, y], i) => [x, y, 7 + (i % 3) * 0.4, 2.6, 1] as Tree);
export const MALL_BEDS: [number, number, number, number][] = [[174.2, 3.2, -105.8, -110], [184.2, 3.4, -105.8, -110], [194.7, 3.5, -105.8, -110], [205.6, 3.7, -105.8, -110]];

export async function loadCampus(base = 'data/'): Promise<CampusData> {
  const get = async (f: string) => {
    const res = await fetch(base + f);
    if (!res.ok) throw new Error(`Failed to load ${f}: ${res.status}`);
    return res.json();
  };
  const [campus, trees] = await Promise.all([get('campus.json'), get('trees.json')]);
  campus.treeList = [...trees.trees, ...MALL_ARC];
  campus.bumps = dedupeBumps(campus.bumps).filter(b => !REMOVED_BUMPS.some(q => Math.hypot(q[0] - b.p[0], q[1] - b.p[1]) < 4));
  campus.medians = openMedians(campus.medians, campus.roads);
  hugRoundabout(campus.roads);
  applySceneEdits(campus);
  // The south Student Services flight is modeled from this mapped run, including
  // the upper landing. Drawing the generic step strip as well puts treads under it.
  campus.steps = campus.steps.filter((step: Steps) => step.id !== 1210248131);
  // Divided roads keep their full width where they split (campus-wide fix; see sceneEdits.ts).
  const flares = roadFlares(campus.roads);
  campus.areas.push(...flares);
  campus.curbs = trimCurbs(campus.curbs, flares);
  campus.buildings = campus.buildings.filter((b: Building) => !MODELLED_ROOFS.has(String(b.id)));
  for (const b of campus.buildings) {
    Object.assign(b, BUILDING_OVERRIDES[b.name ?? ''] ?? {});
    if (b.name === 'The Plinth') b.h = 7.62 / PLINTH_HEIGHT_SCALE - 1.5;
    if (b.style === 'villageStone' && b.name && /^\d+$/.test(b.name)) {
      b.modelName = 'University Village ' + b.name;
    }
    const fixed = NAME_FIXES[b.name ?? ''];
    if (fixed) { b.modelName = b.name; b.name = fixed; }
  }
  return campus;
}

/**
 * Traffic-calming devices mapped in OSM that are not there on site (user's site
 * knowledge, 2026-11-01): the raised table on Drive H at the University Village
 * exit. Logged in docs/ISSUES.md.
 */
/**
 * Corrections from the user's site knowledge (2026-11-01) where OSM's height,
 * level count or our inferred style is wrong. Logged in docs/ISSUES.md.
 */
const BUILDING_OVERRIDES: Record<string, Partial<Building>> = {
  // Two storeys with the orange accent panels of the 2016 renovation.
  'Callier Center Richardson': { levels: 2, h: 8.6, style: 'callier' },
  // OSM uses the district name for the museum's separate, mapped footprint.
  'Edith and Peter O’Donnell Jr. Athenaeum': { modelName: 'Crow Museum of Asian Art', h: 17.4, levels: 2 },
  // Finished (2026): the Athenaeum's Performance Hall and Music Building beside the museum.
  'Performance Hall and Music Building': { style: 'stoneHall', kind: 'university', h: 16.3, levels: 2 },
  'Naveen Jindal School of Management': { style: 'jsom', h: 19.2 },
  // Opened 2026, so not in the laser scan: height measured from a photo.
  'Charles and Nancy Davidson Building': { h: 15.9 },
  // Two storeys (owner's photo, December 2026), taller than the Union it adjoins.
  'Comets LANding': { style: 'cometsGlass', levels: 2, h: 10 },
  // Main roof heights measured in the 2018 USGS laser scan.
  'Cecil H. Green Hall': { levels: 3, h: 13.1 },
  'Lloyd V. Berkner Hall': { h: 9 },
  'Eugene McDermott Library': { h: 13.4 },
  'Founders Building': { h: 11.9 },
  'Administration Building': { h: 10.9 },
  'Karl Hoblitzelle Hall': { h: 6.7 },
  'University Theatre': { h: 7.2 },
  'Edith O\'Donnell Arts & Technology Building': { h: 18.4 },
  'Natural Science and Engineering Research Lab': { h: 21 },
  'Student Union': { h: 9.9 },
  'Student Union Food Court': { h: 5.4 },
  'Activity Center': { h: 11 },
  'Sirius Hall': { h: 17.2 },
  'Helix Hall': { h: 17.2 },
  'Vega Hall': { h: 17.2 },
  'Capella Hall': { h: 17.2 },
  'Andromeda Hall': { h: 20.8 },
  'Dining Hall West': { h: 5.9 },
  'Canyon Creek Heights North (CH7)': { h: 13.7 },
  'Canyon Creek Heights South (CH6)': { h: 14.6 },
  'Police Building': { h: 4.3 },
  'Parking Structure 4': { h: 13.9 },
};

/**
 * Mapped roofs that are part of a detailed building model (covered courts, overhangs, a
 * link bridge). Drawing the generic canopy as well would put a second roof under them.
 */
const MODELLED_ROOFS = new Set([
  'w1213224258', 'w1213224260', 'w1213224284', 'r16437912', // Karl Hoblitzelle Hall
  'w1211157846', 'w1211157847', 'w1211157848', // University Theatre
  'w1213168132', 'w1315284713', 'w1315284714', // Edith O'Donnell Arts & Technology
  'w1210807902', 'w1245155728', // Student Union
  'w1426802513', // Andromeda Hall entrance canopy
  'w1315284709', // Bioengineering and Sciences Building entrance canopy
  'w1210951670', 'w1247577288', // Callier Center Richardson Addition
]);

/**
 * The sidewalk round the central roundabout runs right along its curb on site
 * (user's site knowledge, 2026-11-01); in OSM it sits several metres out. Walk
 * vertices in that band (the ring and the ends of the walks joining it) are
 * moved radially to 0.3 m outside the curb. Crossings keep their position.
 */
function hugRoundabout(roads: Road[]) {
  const ring = roads.filter(r => r.name === 'Roundabout' && DRIVABLE.has(r.cls));
  const pts = ring.flatMap(r => r.pts);
  if (pts.length < 8) return;
  const c: Pt = [pts.reduce((s, p) => s + p[0], 0) / pts.length, pts.reduce((s, p) => s + p[1], 0) / pts.length];
  const R = pts.reduce((s, p) => s + Math.hypot(p[0] - c[0], p[1] - c[1]), 0) / pts.length;
  const edge = R + Math.max(...ring.map(r => r.w)) / 2;
  for (const r of roads) {
    if (!PATHS.has(r.cls) || r.fw === 'crossing') continue;
    const target = edge + 0.3 + r.w / 2;
    r.pts = r.pts.map(p => {
      const d = Math.hypot(p[0] - c[0], p[1] - c[1]);
      if (d < target || d > edge + 12) return p;
      return [c[0] + (p[0] - c[0]) * target / d, c[1] + (p[1] - c[1]) * target / d];
    });
  }
}

/** Names corrected to the university's own spelling (OSM has a typo and an older name). */
const NAME_FIXES: Record<string, string> = {
  'Reasearch Operations Center West': 'Research Operations Center West',
  'Bioengineering Science Building': 'Bioengineering and Sciences Building',
};

const REMOVED_BUMPS: Pt[] = [[-332.39, -108.16], [-326.22, -109.26]];

/**
 * Medians are inferred from the gap between paired one-way carriageways (see
 * scripts/process-osm.ts), so they ran unbroken through junctions and left
 * stubs inside intersections. Open them wherever another drivable road comes
 * within its half-width + 4 m at a crossing angle (over 35 degrees to the
 * median), so turns across them are possible, and drop leftover pieces
 * shorter than 10 m.
 */
export function openMedians(medians: { pts: Pt[]; w: number }[], roads: Road[]): { pts: Pt[]; w: number }[] {
  const drive = roads.filter(r => DRIVABLE.has(r.cls));
  // Road segments bucketed on a 25 m grid (each in every cell its padded box touches), so a
  // median point is tested only against the segments near it, not every road on campus
  // (that took about 3.5 s at load).
  const G = 25, grid = new Map<string, [Road, number][]>();
  for (const r of drive) for (let j = 0; j < r.pts.length - 1; j++) {
    const e = r.pts[j], f = r.pts[j + 1], pad = r.w / 2 + 4;
    for (let gx = Math.floor((Math.min(e[0], f[0]) - pad) / G); gx <= Math.floor((Math.max(e[0], f[0]) + pad) / G); gx++)
      for (let gy = Math.floor((Math.min(e[1], f[1]) - pad) / G); gy <= Math.floor((Math.max(e[1], f[1]) + pad) / G); gy++) {
        const k = gx + ',' + gy;
        if (!grid.has(k)) grid.set(k, []);
        grid.get(k)!.push([r, j]);
      }
  }
  const out: { pts: Pt[]; w: number }[] = [];
  for (const m of medians) {
    const blocked = m.pts.map((p, i) => {
      const a = m.pts[Math.max(0, i - 1)], b = m.pts[Math.min(m.pts.length - 1, i + 1)];
      const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l];
      for (const [r, j] of grid.get(Math.floor(p[0] / G) + ',' + Math.floor(p[1] / G)) ?? []) {
        const e = r.pts[j], f = r.pts[j + 1], lf = Math.hypot(f[0] - e[0], f[1] - e[1]) || 1;
        const v = [(f[0] - e[0]) / lf, (f[1] - e[1]) / lf];
        if (Math.abs(u[0] * v[0] + u[1] * v[1]) > Math.cos(35 * Math.PI / 180)) continue;
        const t = Math.max(0, Math.min(lf, (p[0] - e[0]) * v[0] + (p[1] - e[1]) * v[1]));
        if (Math.hypot(e[0] + v[0] * t - p[0], e[1] + v[1] * t - p[1]) < r.w / 2 + 4) return true;
      }
      return false;
    });
    let run: Pt[] = [];
    const flush = () => {
      let len = 0;
      for (let i = 1; i < run.length; i++) len += Math.hypot(run[i][0] - run[i - 1][0], run[i][1] - run[i - 1][1]);
      if (run.length >= 2 && len >= 10) out.push({ pts: run, w: m.w });
      run = [];
    };
    m.pts.forEach((p, i) => { if (blocked[i]) flush(); else run.push(p); });
    flush();
  }
  return out;
}

const BUMP_RANK: Record<string, number> = { table: 3, hump: 2, bump: 1, mini_bumps: 0 };
/**
 * One device per spot: where OSM maps two traffic-calming nodes within 8 m on
 * the same road (a bump node beside a mini-bumps node, two halves of one
 * raised crossing), keep the larger device only, so they never overlap.
 */
export function dedupeBumps(bumps: Bump[]): Bump[] {
  const out: Bump[] = [];
  for (const b of [...bumps].sort((x, y) => (BUMP_RANK[y.kind] ?? 1) - (BUMP_RANK[x.kind] ?? 1))) {
    if (!out.some(o => Math.hypot(o.p[0] - b.p[0], o.p[1] - b.p[1]) < 8)) out.push(b);
  }
  return out;
}

export const DRIVABLE = new Set([
  'primary', 'secondary', 'secondary_link', 'tertiary', 'tertiary_link', 'unclassified',
  'residential', 'service', 'living_street', 'construction',
]);
export const PATHS = new Set(['footway', 'cycleway', 'path', 'pedestrian', 'steps', 'track']);

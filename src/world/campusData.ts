import type { LatLon } from '../geo/projection.ts';
import { applySceneEdits, EDITS_ON, PLINTH_HEIGHT_SCALE, roadFlares, SAFETY_LOT, trimCurbs } from './sceneEdits.ts';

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
  /** Round join needed at the start (1), end (2) or both (3), from the finished paving; undefined: round both. */
  joins?: number;
  /** The whole way, on the per-chunk pieces made by `partition` (for features placed along the way). */
  full?: Pt[];
}

/** `bay`: a parking bay along a road, drawn as part of the road; its stalls are listed in `CampusData.stalls`. */
export interface Area { kind: string; outer: Pt[]; sport?: string; name?: string; bay?: boolean }
/** `yard`: a full-height wall round a service yard (sceneEdits.ts); kind 'gate' is the metal gate in one. */
export interface Barrier { kind: string; pts: Pt[]; h?: number; yard?: 'stone' | 'brick' }
export interface Steps { id: number; pts: Pt[]; w: number; n?: number; handrail?: boolean; /** Always built as steps, however gentle the grade (a user's scene edit). */ force?: boolean }
/** Traffic calming on a road node: `dir` is the road direction, `w` its width. */
export interface Bump { p: Pt; kind: string; dir: Pt; w: number; len?: number }
export interface Crossing { pts: Pt[]; w: number }
/** `fwd`: 1 applies to traffic along `dir`, -1 against it, 0 unknown. */
export interface StopLine { p: Pt; dir: Pt; w: number; kind: string; fwd: number }
export interface Waterway { kind: string; pts: Pt[]; w: number }
/** [x, y, height m, crown radius m, fromOsm 0/1] */
export type Tree = [number, number, number, number, number];

/**
 * A finished piece of walk. `a` and `b` are the left and right corners of its start and end
 * where it is cut along a road's edge; `j` and `k` ask for a round join at its start or end.
 */
export interface WalkStrip { id?: number; cls: string; w: number; pts: Pt[]; a?: [Pt, Pt]; b?: [Pt, Pt]; j?: boolean; k?: boolean }
/** Finished walks and curbs, made ahead of time by scripts/process-paving.ts. */
export interface Paving {
  walks: WalkStrip[];
  curbs: Pt[][];
  /** Parking bays beside roads, from the aerial, and their stalls: centre and the direction into the stall. */
  bays: Pt[][];
  /** Rounded corners between pavement edges, and slivers of ground paved over. */
  fills: Pt[][];
  /** Pavement between two ramps at a street corner. */
  corners: Pt[][];
  /** Trees and street furniture mapped inside a bay: "x,y" to where they stand instead. */
  nudged: Record<string, Pt>;
  stalls: [number, number, number][];
  /** Roads that need a round join: 1 at the start, 2 at the end, 3 at both. */
  roadJoins: Record<string, number>;
  /** New points of map ways that were corrected, and ways that were dropped. */
  ways: Record<string, Pt[]>;
  removed: number[];
}

export interface CampusData {
  /** Absent with ?noedits: walks are then drawn from the map lines as surveyed. */
  walks?: WalkStrip[];
  stalls?: [number, number, number][];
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
/** The trees between Founders and Founders North, not in the map data either: from two photos the owner confirmed on
 * 2026-12-26. The photos show five or so; more than three slows the walk past them. */
const FOUNDERS_GARDEN: Tree[] = [[70, 238.2], [84, 237.6], [96, 236.2]]
  .map(([x, y], i) => [x, y, 9.5 + (i % 3) * 0.5, 3, 1] as Tree);
export const MALL_BEDS: [number, number, number, number][] = [[174.2, 3.2, -105.8, -110], [184.2, 3.4, -105.8, -110], [194.7, 3.5, -105.8, -110], [205.6, 3.7, -105.8, -110]];

export async function loadCampus(base = 'data/', finished = EDITS_ON): Promise<CampusData> {
  const get = async (f: string) => {
    const res = await fetch(base + f);
    if (!res.ok) throw new Error(`Failed to load ${f}: ${res.status}`);
    return res.json();
  };
  const [campus, trees, paving] = await Promise.all([get('campus.json'), get('trees.json'), finished ? get('paving.json') as Promise<Paving> : null]);
  campus.treeList = [...trees.trees, ...MALL_ARC, ...FOUNDERS_GARDEN];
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
  campus.curbs = trimCurbs(campus.curbs, [...flares, { outer: SAFETY_LOT }]);
  if (paving) {
    const gone = new Set(paving.removed);
    campus.roads = campus.roads.filter((r: Road) => !gone.has(r.id));
    for (const r of campus.roads) r.pts = paving.ways[r.id] ?? r.pts;
    for (const r of campus.roads) if (DRIVABLE.has(r.cls)) r.joins = paving.roadJoins[r.id] ?? 0;
    campus.walks = paving.walks;
    campus.stalls = paving.stalls;
    campus.areas.push(...paving.bays.map(outer => ({ kind: 'parking', outer, bay: true })), ...paving.fills.map(outer => ({ kind: 'roadfill', outer })),
      ...paving.corners.map(outer => ({ kind: 'walkfill', outer })));
    for (const list of [campus.treeList, campus.bikeRacks, campus.lamps, campus.benches, campus.bins] as Pt[][])
      for (const t of list) { const to = paving.nudged[`${t[0]},${t[1]}`]; if (to) [t[0], t[1]] = to; }
    campus.curbs = trimCurbs(paving.curbs, [...flares, { outer: SAFETY_LOT }]);
  }
  campus.buildings = campus.buildings.filter((b: Building) => !MODELLED_ROOFS.has(String(b.id)));
  for (const b of campus.buildings) {
    Object.assign(b, BUILDING_OVERRIDES[b.name ?? ''] ?? {});
    if (MODELLED_HEIGHTS[b.id]) b.h = MODELLED_HEIGHTS[b.id];
    const bridge = SCANNED_BRIDGES[b.id];
    if (bridge) Object.assign(b, { h: bridge, minH: bridge - 3.9 });
    if (SCANNED_CANOPIES[b.id]) b.h = SCANNED_CANOPIES[b.id];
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
  // An open shelter like the other eight mail shelters, not a solid building.
  'Phase 8A Mail': { kind: 'roof', style: 'canopy', h: 4.3, levels: 1 },
  // Two storeys with the orange accent panels of the 2016 renovation.
  'Callier Center Richardson': { levels: 2, h: 8.6, style: 'callier' },
  // OSM uses the district name for the museum's separate, mapped footprint.
  'Edith and Peter O’Donnell Jr. Athenaeum': { modelName: 'Crow Museum of Asian Art', h: 14.1, levels: 2 },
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

/** Main roof heights of the buildings remodelled last, by map id: laser scan, or photos where it is older. */
const MODELLED_HEIGHTS: Record<string, number> = {
  w470345844: 14.15, w258039241: 16.4, w308346223: 7.7, w377544518: 9, w308347757: 16.8, w543947231: 16.5, w543947232: 15.45,
  w1482479187: 17.6, w221345161: 8.3, w514361757: 6.4, w470346400: 8.7, w470345852: 9, w548184240: 9, w280324664: 6.1,
  w543947240: 3.8, w543947241: 3.8, w543181775: 5.4, w308345594: 4.9, w308345595: 4.6, w543181777: 7.8, w543192296: 5.8,
  w543192297: 6.4, w1212454581: 6.5, w598197597: 5.1, w1125916123: 5.2, w280324659: 4.25, w598197598: 3.95, w221317000: 3.95,
  w280324649: 4.7, w404975709: 10, w543192327: 8.8, w370238372: 9.8, w598197599: 15.3, r7764983: 14.2, w598197578: 14.2,
  w598197587: 14.2, w598197581: 14.2, w598197591: 14.2, w827800362: 7.4, w827800364: 7.4, w827800363: 14.2, r13195804: 14.2,
  w982098406: 14.2,
};

/**
 * Link bridges and canopies the map gives no height for: height of the top above the lowest ground under
 * them, measured in the 2018 USGS laser scan. Bridges are one storey (3.9 m) deep.
 */
const SCANNED_BRIDGES: Record<string, number> = {
  w470345846: 8.7, w470345849: 8, w470345850: 8.3, w470345851: 9.2, w546843087: 9.1, w546843088: 9.6,
  w546843091: 13.4, w546843092: 12.4, w1209796624: 14.7, w1210248129: 7,
};
const SCANNED_CANOPIES: Record<string, number> = {
  w1210878802: 9, w1210878809: 4.7, w1210878810: 8.5, w1216376521: 3.8, w1216376525: 3.1, w1216376526: 3.3,
  w1245072068: 5.7, w1245072070: 9.8, w1356596148: 4.2, w1427234081: 9.9, w1456805646: 5.9,
  w1456843089: 5.6, w1456843093: 4.9, w1456843097: 5,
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
  'w1216376480', 'w1216376481', // Student Services Building Addition
  'w1210888344', 'w1210888345', // Davidson-Gundy Alumni Center
  'w470345846', // Founders North's bridge to Founders
  'w470345851', // Berkner Hall's bridge to Engineering and Computer Science North
  'w1283203937', // University Village Phase 4 Clubhouse entrance porch
  'w547127998', // canopy between Modular Labs 1 and 2
  'w1283520946', // University Village Phase 2 Clubhouse covered walk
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
  // Not a separate Success Center: the new Student Union, between Green Hall and McDermott (owner, 2026-12-26).
  'Student Union / Student Success Center': 'New Student Union',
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

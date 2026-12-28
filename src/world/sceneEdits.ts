// Scene edits from the user's 3D-Agentation notes (2026-11-22). Every one-off change to
// the mapped world lives here, so it can be reviewed in one place and switched off with
// `?noedits` to compare against the map as surveyed. General fixes that apply campus-wide
// (road flares at carriageway splits, lane arrows, foundations, floors under models) are
// in the builders themselves; the edits here are the site-specific ones the user asked for.
import type { CampusData, Pt, Road } from './campusData.ts';
import { DRIVABLE } from './campusData.ts';
import { pointInRing as inRing } from './spatial.ts';

/** False with ?noedits in the page URL. */
export const EDITS_ON = typeof location === 'undefined' || !new URLSearchParams(location.search).has('noedits');

// ---------------------------------------------------------------- terrain

/**
 * Terrain edits, applied to the height grid when it loads (so roads, buildings, physics
 * and the cart all follow).
 *  - level: inside the polygon, heights become `h`, blending back to the surveyed ground
 *    over `edge` metres outside it.
 *  - raise: within radius `r` of `c`, the ground is lifted toward a plane fitted to the
 *    ring at `r` by `amount` (0..1), with a smooth falloff, so a dip gets shallower without
 *    any kink or bump in the surface around it.
 */
export type TerrainEdit =
  | { kind: 'level'; poly: Pt[]; h: number; edge: number }
  | { kind: 'raise'; c: Pt; r: number; amount: number };

export const TERRAIN_EDITS: TerrainEdit[] = [
  // Note 6: the slope between the two Plinth stair flights, levelled to the plaza for the Ipe steps.
  { kind: 'level', poly: [[159.5, 148.5], [172.5, 148.5], [172.5, 165.4], [159.5, 165.4]], h: -4.2, edge: 2.5 },
  // Student Union arcade: one flat floor, level with the mall (UNION_FLOOR in blender/campus_landmarks.py).
  { kind: 'level', poly: [[163, 95], [173, 95], [173, 149], [163, 149]], h: -4.1, edge: 2.5 },
  // Note 11 (the swale across the road east of the Science Learning Center) needs no edit any more: it was the
  // creek 35 m to the north, put there by stretched elevation data (fixed in process-rasters.ts, 2026-12-25).
];

// ---------------------------------------------------------------- features

/** Note 7: The Plinth canopy stands 1.75 times as high above the plaza. */
export const PLINTH_HEIGHT_SCALE = 1.75;

/**
 * Note 5/6: the Ipe seating steps, moved from Comets LANding's north wall to the slope
 * between the two Plinth stair flights, facing out over the plaza toward the fountain.
 * A square footprint (width = depth): a 3 m landing at the top, nine 1 m treads down.
 * `top` is the middle of the landing's back edge, `face` the direction the steps face
 * (down and out), `ground` the plaza level at the front, `deck` the Student Union's platform at the top.
 */
export const SEATING_STEPS = { top: [157.0, 155.8] as Pt, face: [1, 0] as Pt, width: 12, landing: 3, treads: 9, tread: 1.0, ground: -4.2, deck: -0.5 };

/** True when map point p lies on the seating steps' footprint (grown by `margin`). */
export function onSeatingSteps(p: Pt, margin = 0) {
  if (!EDITS_ON) return false;
  const S = SEATING_STEPS, u: Pt = [-S.face[1], S.face[0]];
  const dx = p[0] - S.top[0], dy = p[1] - S.top[1];
  const out = dx * S.face[0] + dy * S.face[1], across = dx * u[0] + dy * u[1];
  return out > -margin && out < S.landing + S.treads * S.tread + margin && Math.abs(across) < S.width / 2 + margin;
}

/**
 * Height of the raised floors people walk on at map point p, or the ground where there is none: the platform in
 * front of the Student Union's Starbucks and Comets LANding, and Founders North's terrace. Both are part of the
 * buildings' models (blender/campus_landmarks.py, campus_core.py).
 */
export function walkHeight(p: Pt, ground: number) {
  const [x, y] = p;
  if (y > 230.2 && y < 243.7 && x > 64 && x < 117.5 && (y > 240.8 || x > 99.2)) return Math.max(ground, 0.14);
  if (x < 101 || x > 157 || y > 165.2 || y < (x < 143.4 ? 158.7 : 146.4)) return ground;
  const t = Math.min(1, (x - 101) / 10); // meets the lawn at its west end
  return Math.max(ground, ground * (1 - t) + SEATING_STEPS.deck * t);
}

/** The lot behind Safety and Grounds (the owner's photo 72): asphalt up to the wall, with no kerb across it. */
export const SAFETY_LOT: Pt[] = [[341.6, 564], [311.5, 585.5], [317.2, 593.4], [347.3, 572]];

/**
 * Walled service yards south of Lot T, by the Housing Storage Warehouse (both stone), and beside the Physics Building
 * (brick, round the radio tower) and Physics Annex (concrete). OSM has their walls and locked metal gates but no height or surface; the owner asked for full-height yards on concrete (2026-12-27).
 * The 3 m and the concrete are guesses. Gate positions are OSM's unless noted (ways 1212443093 to 1212443120, 1210264089 and 1210878778).
 */
const YARD_HEIGHT = 3;
const YARD_GATES: Pt[][] = [
  [[-292.27, 675.05], [-292.32, 672.02]], [[-280.51, 673.45], [-277.06, 676.66]], [[-299.02, 582.91], [-295.73, 585.97]],
  [[-256.83, 576.03], [-256.9, 573.11]], [[-228.61, 575.85], [-226.02, 575.81]], [[-230.96, 586.63], [-228.02, 583.52]],
  [[-33.87, 410.81], [-33.86, 405.43]], [[36.76, 385.2], [28.83, 387.91]],
  [[-87.44, 706.2], [-87.41, 710.6]],
  // Not in OSM: the pens' walk-in entrances and the open end of the curved wall, closed at the owner's request.
  [[-282.09, 672.05], [-281.01, 673.03]], [[-295.2, 586.43], [-294.26, 587.32]], [[-226.95, 582.14], [-227.7, 583.12]], [[-304.98, 582.32], [-299.02, 582.91]],
];
const YARD_FLOORS: Pt[][] = [
  [[-87.49, 699.22], [-75.81, 699.13], [-75.27, 717.3], [-87.35, 717.58]],
  [[-304.98, 582.32], [-305.01, 576.49], [-303.39, 571.63], [-300.15, 568.58], [-295.84, 567.24], [-290.01, 567.04], [-289.85, 573.24], [-292.92, 576.41], [-299.02, 582.91]],
  [[-313.72, 685.44], [-314.02, 672.33], [-292.32, 672.02], [-292.12, 684.97]],
  [[-283.29, 683.09], [-286.82, 679.74], [-282.01, 675.03], [-283.81, 673.26], [-282.39, 671.77], [-280.51, 673.45], [-277.06, 676.66]],
  [[-299.02, 582.91], [-292.92, 576.41], [-289.44, 579.65], [-294.42, 584.68], [-292.64, 586.28], [-293.86, 587.63], [-295.73, 585.97]],
  [[-292.64, 586.28], [-294.42, 584.68], [-289.44, 579.65], [-292.92, 576.41], [-289.85, 573.24], [-290.01, 567.04], [-257.08, 566.42], [-256.59, 585.57]],
  [[-242.46, 576.05], [-242.86, 564.67], [-224.3, 564.38], [-224.12, 575.78]],
  [[-230.97, 586.63], [-237.35, 580.55], [-234.26, 577.36], [-229.26, 581.99], [-227.95, 580.63], [-226.66, 581.83], [-228.02, 583.52]],
  [[-9.21, 415.69], [-11.94, 416.28], [-14.84, 420.53], [-26.08, 424.6], [-28.34, 425.38], [-30.2, 425], [-31.87, 423.9], [-32.98, 422.59], [-33.5, 421.41],
    [-33.87, 410.81], [-33.86, 405.43], [-26.46, 405.47], [-26.43, 401.36], [4.84, 401.48], [5.04, 410.66]],
  [[28.83, 387.91], [36.76, 385.2], [43.68, 382.63], [47.77, 394.08], [32.95, 399.29]],
];
/** The yard east of Lot T is a closed ring in OSM (6.1 m high, no gate or material); its gate toward the lot is a guess. */
const LOT_T_YARD: Pt[] = [[-87.44, 706.2], [-87.49, 699.22], [-75.81, 699.13], [-75.27, 717.3], [-87.35, 717.58], [-87.41, 710.6]];
const inYards = ([x, y]: Pt) => x > -315 && x < -223 && ((y > 564 && y < 588) || (y > 671 && y < 686));

/**
 * Two brick bin enclosures in University Village that OSM lacks; walks lead to them. Outlines traced from the USDA
 * NAIP aerial (November 2024). The height (from the length of their shadows) and the gates are guesses.
 * Each has a gap beside the gate or at the corner where the walk arrives.
 * The first stands 2.4 m further from the street than in the aerial, clear of our 3 m sidewalk (owner, 2026-12-28).
 */
const BIN_YARDS: { wall: Pt[]; gate: [Pt, Pt]; floor: Pt[] }[] = [
  { wall: [[-305.5, -41.4], [-310.9, -45.2], [-313.2, -41.5], [-306.4, -36.4]], gate: [[-306.4, -36.4], [-304.1, -40.2]], floor: [[-304.1, -40.2], [-303.9, -42.7], [-305.7, -43.2], [-305.5, -41.4], [-310.9, -45.2], [-313.2, -41.5], [-306.4, -36.4]] },
  { wall: [[-351.3, -38.4], [-343.8, -42.1], [-347, -47], [-350.8, -44.9]], gate: [[-351.3, -38.4], [-353.4, -42.4]], floor: [[-351.3, -38.4], [-343.8, -42.1], [-347, -47], [-354, -43.3]] },
];

/** Applies the site edits to freshly loaded campus data (no-op with ?noedits). */
export function applySceneEdits(campus: CampusData) {
  if (!EDITS_ON) return;
  const near = (pts: Pt[], p: Pt, r: number) => pts.some(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < r);
  // Note 6: the pair of gray stair flights beside the Plinth slope (the Ipe steps replace them).
  campus.steps = campus.steps.filter(s => s.id !== 546844546 && s.id !== 1209670609);
  // The stairs from Comets LANding to the mall are part of the Student Union's model (owner's photos 24-29).
  campus.steps = campus.steps.filter(s => s.id !== 1456807925);
  // So are the steps on both sides of Founders North's bridge, and the Physics Annex's stair.
  campus.steps = campus.steps.filter(s => ![1209670613, 1211157854, 1209968657].includes(s.id as number));
  // And the walled stairs up to Founders' south-east door (owner's photos 20-23), and the long wooden benches
  // north of Engineering and Computer Science North (photos 35 and 36).
  campus.steps = campus.steps.filter(s => s.id !== 1210248139);
  // Erik Jonsson's courtyard: its stone flights, landing and planter are part of the model (web photo confirmed
  // 2026-12-26). The three mapped flights go; brick paving in front of them, one shade tree in the planter.
  campus.steps = campus.steps.filter(s => !near([s.pts[0]], [153.04, 319.79], 0.1) && !near([s.pts[0]], [141.69, 318.88], 0.1) && !near([s.pts[0]], [124.94, 313.93], 0.1));
  campus.areas.push({ kind: 'plaza', outer: [[129, 310.9], [150.2, 310.9], [150.2, 323.6], [129, 323.6]] },
    { kind: 'brick', outer: [[150.2, 309.6], [161.9, 309.6], [161.9, 323.6], [150.2, 323.6]] });
  campus.treeList.push([138.5, 313.5, 13.5, 5.5, 1]);
  // The lot behind Safety and Grounds is asphalt (owner's photo 72); its stall lines are in the building's model.
  campus.areas.push({ kind: 'roadfill', outer: SAFETY_LOT });
  for (const b of campus.barriers) {
    const brick = near([b.pts[0]], [-9.21, 415.69], 0.1), annex = near([b.pts[0]], [28.83, 387.91], 0.1), lotT = near([b.pts[0]], [-87.35, 717.58], 0.1);
    if (b.kind !== 'wall' || !(brick || annex || lotT || inYards(b.pts[0]))) continue;
    if (lotT) b.pts = LOT_T_YARD;
    b.yard = brick ? 'brick' : 'stone'; b.h = YARD_HEIGHT;
    if (near([b.pts[0]], [-277.06, 676.66], 0.1)) b.pts.shift(); // the shed closes this side itself
  }
  for (const pts of YARD_GATES) campus.barriers.push({ kind: 'gate', pts, h: YARD_HEIGHT });
  for (const { wall, gate, floor } of BIN_YARDS) {
    campus.barriers.push({ kind: 'wall', pts: wall, h: 2.6, yard: 'brick' }, { kind: 'gate', pts: gate, h: 2.6 });
    campus.areas.push({ kind: 'apron', outer: floor });
  }
  for (const outer of YARD_FLOORS) campus.areas.push({ kind: 'apron', outer });
  campus.areas.push({ kind: 'apron', outer: [[154.2, 176.6], [158.2, 176.6], [156.9, 179.2], [156.9, 180.1], [154.2, 180.1]] });
  // Paving right up to the foot of the Union's stone stairs, between its wall and the wooden seating.
  campus.areas.push({ kind: 'apron', outer: [[164, 146.2], [170.5, 146.2], [170.5, 150], [164, 150]] });
  campus.benches = campus.benches.filter(p => !near([[9, 155.6], [13.3, 163.6]], p, 1));
  campus.areas.push({ kind: 'apron', outer: [[120.4, 169.5], [126.4, 169.5], [126.4, 171.2], [120.4, 171.2]] });
  // Note 8: the construction fence east of the Plinth (one mapped fence around the site).
  campus.barriers = campus.barriers.filter(b => !(b.kind === 'fence' && segNear(b.pts, [189.495, 184.101], 1.0)));
  // The Performance Hall is finished (owner, 2026-12-25): the fence round its building site is gone.
  campus.barriers = campus.barriers.filter(b => !(b.kind === 'fence' && segNear(b.pts, [290, -260.23], 1.0)));
  // Its concrete forecourt (same photo) meets the mapped walk between the two Athenaeum buildings.
  campus.areas.push({ kind: 'plaza', outer: [[251.5, -258.9], [252.2, -271], [286, -271], [286, -286], [331.1, -286], [331.4, -258.2]] });
  // The museum stands on legs over its forecourt: paving carries on under it (web photo 60, owner 2026-12-26).
  campus.areas.push({ kind: 'plaza', outer: [[243.5, -189], [326, -186.6], [326, -254.5], [250, -249.8], [244, -232]] });
  // Berkner Hall's south side (owner's photos 34, 38 to 40): paving up to the south-west doors, wider steps and a
  // paved landing under the glass bridge, and shade trees behind the planter curb (three: more slows the walk).
  // Drawn as wide walks, so that it gets the pebble paving of the walks around it.
  campus.roads.push({ ...campus.roads.find(r => r.id === 1210248196)!, id: -1210248196, w: 19.6, pts: [[-51.79, 174.83], [-50.25, 177.5], [-50.25, 189.3]] });
  for (const r of campus.roads) if (r.id === 1210248194) r.w = 8.4;
  for (const s of campus.steps) if (s.id === 1211110393) { s.w = 6.4; s.force = true; s.pts[0] = [7.9, 177.5]; }
  for (const [x, y] of [[-30.5, 183.4], [-18.5, 183.4], [-6.5, 183.4]]) campus.treeList.push([x, y, 9.5, 3.4, 1]);
  // Clipped hedges in front of Village Building 12's east balconies (owner's photos 4 and 5), backed right up to the wall (owner's pins, 2026-12-27).
  const hedges: Pt[][] = [[[-365.93, -103.71], [-365.02, -100.75]], [[-363.96, -97.3], [-363.0, -94.15]], [[-370.45, -116.13], [-371.36, -119.09]], [[-372.41, -122.54], [-373.38, -125.69]]];
  for (const pts of hedges) campus.barriers.push({ kind: 'hedge', pts, h: 1.05 });
  // Paving under and just outside the new Student Union's arcade (photo of August 2026, owner 2026-12-26).
  campus.areas.push({ kind: 'plaza', outer: [[310.8, 189], [310.8, 178.2], [367.6, 177.8], [328.6, 262], [325.5, 260.5], [318, 258], [349.5, 189]] });
  // Note 9: the walk west from the junction by the Science Learning Center becomes one long
  // stair (it climbs to the existing flight): the walk stops at the junction, the flight
  // starts there. Further west, toward the benches, nothing changes.
  const walk = campus.roads.find(r => r.id === 1128097837);
  if (walk) walk.pts = walk.pts.filter(p => p[0] >= 29.5);
  const flight = campus.steps.find(s => s.id === 1128097836);
  // Risers come from the level change (about 15 cm each); built even though the grade is gentle.
  if (flight && near(flight.pts, [26, 242], 0.5)) { flight.pts = [[29.9, 242.0], flight.pts[flight.pts.length - 1]]; flight.n = undefined; flight.force = true; }
  // Sirius Hall: its terrace and wide stairs are part of the model (blender/campus_halls.py), so the
  // mapped 3 m flight goes. Concrete round the drum and at the foot of the stairs, as in the photos.
  campus.steps = campus.steps.filter(s => s.id !== 1098677331);
  campus.areas.push({ kind: 'apron', outer: [[-104.6, 442], [-104.6, 437.6], [-88, 437.6], [-88, 460.2], [-100, 455]] },
    { kind: 'apron', outer: [[-75.6, 437.4], [-68.6, 437.4], [-68.6, 446.6], [-75.6, 446.6]] });
  // Capella Hall (web photo 3): stairs, terrace and ramp are part of the model, so the mapped 3 m flight
  // goes. Concrete round the drum, at the foot of the stairs and ramp, and under the bus shelter.
  campus.steps = campus.steps.filter(s => s.id !== 544935440);
  campus.areas.push({ kind: 'apron', outer: [[-100, 640], [-92.4, 631], [-88.4, 628.5], [-88.4, 656.4], [-111.7, 656.4], [-111.7, 648.5]] },
    { kind: 'apron', outer: [[-74.4, 650.2], [-71, 650.2], [-71, 653.4], [-74.4, 653.4]] },
    { kind: 'apron', outer: [[-72.6, 661.3], [-71, 661.3], [-71, 664], [-72.6, 664]] },
    { kind: 'apron', outer: [[-71, 670.6], [-66.9, 670.6], [-66.9, 675.2], [-71, 675.2]] });
  // ECS West courtyard (owner-confirmed photo): pavers running in under the glass link, and concrete
  // walks round two planting beds. The strips left along the walls stay planted.
  const block = (kind: string, x0: number, y0: number, x1: number, y1: number) =>
    campus.areas.push({ kind, outer: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]] });
  block('plaza', -147, 19.5, -113.1, 31.5);
  for (const y of [31.5, 41]) block('apron', -147, y, -113.1, y + 4);
  for (const [x0, x1] of [[-147, -144.5], [-131.5, -128.5], [-115.6, -113.1]]) block('apron', x0, 35.5, x1, 41);
  campus.lamps.push([-137, 32.4], [-122, 32.4]);
  // Sciences Building: the paving runs from the open entrance corner through to the quad and along the
  // storefront under the metal canopy, and there is a paved pad under the timber shade canopy.
  block('apron', -42.1, 332.3, -23.5, 340.5);
  block('apron', -28.7, 286.8, -23.5, 332.5);
  campus.areas.push({ kind: 'apron', outer: [[10.4, 287.6], [23.6, 298.6], [17.6, 302.4], [7.6, 293.4]] });
  const shelter = campus.buildings.find(b => b.id === 'w980790393');
  if (shelter) shelter.open = [1, 0]; // toward Rutford Avenue
  void near;
}

function segNear(pts: Pt[], p: Pt, r: number) {
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i], dx = b[0] - a[0], dy = b[1] - a[1], l2 = dx * dx + dy * dy || 1;
    const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2));
    if (Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy) < r) return true;
  }
  return false;
}

// ---------------------------------------------------------------- road flares (campus-wide)

/**
 * Where a wide road splits into a pair of one-way carriageways (a divided road beginning),
 * the mapped ways meet at one point: the wide road ends in a round cap and the two narrow
 * ones leave overlapping, so the street pinches to one lane's width before the median opens.
 * A painted road keeps its full width through the split. This adds an asphalt flare from the
 * wide road's full width out to the two carriageways' outer edges, as far as they need to
 * diverge to span that width. Returned as road-surface areas.
 */
export function roadFlares(roads: Road[]): { kind: string; outer: Pt[] }[] {
  const key = (p: Pt) => `${Math.round(p[0] * 10)},${Math.round(p[1] * 10)}`;
  const ends = new Map<string, { r: Road; atStart: boolean }[]>();
  for (const r of roads) {
    if (!DRIVABLE.has(r.cls) || r.pts.length < 2) continue;
    for (const atStart of [true, false]) {
      const k = key(atStart ? r.pts[0] : r.pts[r.pts.length - 1]);
      if (!ends.has(k)) ends.set(k, []);
      ends.get(k)!.push({ r, atStart });
    }
  }
  const out: { kind: string; outer: Pt[] }[] = [];
  for (const list of ends.values()) {
    if (list.length !== 3) continue;
    const wide = list.filter(e => !e.r.oneway), pair = list.filter(e => e.r.oneway);
    if (wide.length !== 1 || pair.length !== 2) continue;
    const A = wide[0], wA = A.r.w, wB = Math.max(pair[0].r.w, pair[1].r.w);
    if (wA < wB * 1.6) continue;
    const node = A.atStart ? A.r.pts[0] : A.r.pts[A.r.pts.length - 1];
    // Path along each carriageway away from the node.
    const away = (e: { r: Road; atStart: boolean }) => (e.atStart ? e.r.pts : [...e.r.pts].reverse());
    const intoA = away(A);
    const dA = unit([intoA[1][0] - node[0], intoA[1][1] - node[1]]);
    const c: Pt = [-dA[0], -dA[1]]; // the direction the divided road continues
    const left: Pt = [-c[1], c[0]];
    const [p1, p2] = pair.map(away);
    // Which branch is on the left of the continuing direction (measured 6 m out).
    const side = (pts: Pt[]) => { const q = along(pts, 6); return (q[0] - node[0]) * left[0] + (q[1] - node[1]) * left[1]; };
    const [L, R] = side(p1) >= side(p2) ? [p1, p2] : [p2, p1];
    // Flare length: until the outer edges span the wide road's width, at least 4 m (a taper, not
    // a kink) and at most 30 m.
    let len = 30;
    for (let d = 2; d <= 30; d += 1) {
        const a = along(L, d), b = along(R, d);
        if (Math.hypot(a[0] - b[0], a[1] - b[1]) + wB >= wA) { len = Math.max(4, d); break; }
    }
    if (Math.min(polyLen(L), polyLen(R)) < len + 1) continue;
    const edge = (pts: Pt[], sgn: number) => {
      const o: Pt[] = [];
      for (let d = 0; d <= len + 1e-6; d += Math.max(1, len / 8)) {
        const q = along(pts, d), t = tangent(pts, d), n: Pt = [-t[1] * sgn, t[0] * sgn];
        // Outer side of each carriageway: away from the other one.
        o.push([q[0] + n[0] * wB / 2, q[1] + n[1] * wB / 2]);
      }
      return o;
    };
    // Outward normal sign per branch: the left branch's outer edge is to the left of c.
    const sgnFor = (pts: Pt[], want: number) => { const t = tangent(pts, 3), n: Pt = [-t[1], t[0]]; return Math.sign(n[0] * left[0] + n[1] * left[1]) === want ? 1 : -1; };
    const eL = edge(L, sgnFor(L, 1)), eR = edge(R, sgnFor(R, -1));
    const aL: Pt = [node[0] + left[0] * wA / 2, node[1] + left[1] * wA / 2], aR: Pt = [node[0] - left[0] * wA / 2, node[1] - left[1] * wA / 2];
    // The convex hull of the road end and both outer edges: straight kerb lines widening from
    // one road to the pair, with no notch where the mapped ways meet.
    out.push({ kind: 'roadfill', outer: hull([aR, aL, ...eR, ...eL]) });
  }
  return out;
}

/** Curb lines with the parts inside the flares removed (those kerbs are now mid-road). */
export function trimCurbs(curbs: Pt[][], flares: { outer: Pt[] }[]): Pt[][] {
  if (!flares.length) return curbs;
  const inside = (p: Pt) => flares.some(f => inRing(p, f.outer));
  const out: Pt[][] = [];
  for (const line of curbs) {
    let run: Pt[] = [];
    for (let i = 0; i < line.length; i++) {
      // Resample each segment at 0.5 m so a run can end close to the flare edge.
      const a = line[i], b = line[i + 1] ?? a, n = i < line.length - 1 ? Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.5)) : 1;
      for (let k = 0; k < n; k++) {
        const p: Pt = i < line.length - 1 ? [a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n] : a;
        if (inside(p)) { if (run.length > 1) out.push(run); run = []; } else run.push(p);
      }
    }
    if (run.length > 1) out.push(run);
  }
  return out;
}

/** Convex hull (monotone chain), counter-clockwise. */
function hull(ps: Pt[]): Pt[] {
  const p = [...ps].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o: Pt, a: Pt, b: Pt) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo: Pt[] = [], up: Pt[] = [];
  for (const q of p) { while (lo.length >= 2 && cross(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (const q of p.reverse()) { while (up.length >= 2 && cross(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}

const unit = (v: Pt): Pt => { const l = Math.hypot(v[0], v[1]) || 1; return [v[0] / l, v[1] / l]; };
function polyLen(pts: Pt[]) { let l = 0; for (let i = 1; i < pts.length; i++) l += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); return l; }
function along(pts: Pt[], d: number): Pt {
  let acc = 0;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (acc + l >= d) { const t = (d - acc) / (l || 1); return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }
    acc += l;
  }
  return pts[pts.length - 1];
}
function tangent(pts: Pt[], d: number): Pt {
  const a = along(pts, Math.max(0, d - 0.5)), b = along(pts, d + 0.5);
  return unit([b[0] - a[0], b[1] - a[1]]);
}

// What the chunk builder needs to know about the whole campus: lookups for "is this point on a
// road, in a lot, in a building", the loaded models, and the deployment points.
import * as THREE from 'three';
import { DRIVABLE, type CampusData, type Pt } from './campusData.ts';
import type { ChunkContent } from './chunks.ts';
import type { WorldContext } from './campusBuilder.ts';
import type { Terrain } from './terrain.ts';
import { centroid } from './geometry.ts';
import { suPromenade } from './landmarks.ts';
import { onMall } from './grounds.ts';
import { pointInRing, lineLookup, polygonLookup, pointLookup } from './spatial.ts';

/**
 * Spawn on the drivable road nearest to a named building, facing along the road.
 * The default is University Village Phase 1 Building 11, home of the UEMR
 * apartment (The Retrograde, 2026-08-21).
 */
export function findSpawn(data: CampusData, terrain: Terrain, landmark: string) {
  const b = data.buildings.find(b => b.name === landmark || `University Village Building ${b.name}` === landmark);
  const target = b ? centroid(b.outer) : [0, 0];
  let best = { d: Infinity, p: [0, 0], h: 0 };
  for (const r of data.roads) {
    if (!DRIVABLE.has(r.cls) || r.cls === 'secondary' || r.cls === 'construction' || r.svc === 'driveway') continue;
    for (let i = 0; i < r.pts.length - 1; i++) {
      const [a, e] = [r.pts[i], r.pts[i + 1]];
      const mid = [(a[0] + e[0]) / 2, (a[1] + e[1]) / 2];
      const d = Math.hypot(mid[0] - target[0], mid[1] - target[1]);
      if (d < best.d && Math.hypot(e[0] - a[0], e[1] - a[1]) > 8) best = { d, p: mid, h: Math.atan2(e[0] - a[0], -(e[1] - a[1])) };
    }
  }
  // Face the way out: toward the end of this way that is nearest a through road
  // (so a deploying cart heads for the street, not deeper into the lot).
  const MAIN = new Set(['secondary', 'tertiary', 'unclassified', 'residential']);
  const mains = data.roads.filter(r => MAIN.has(r.cls));
  const toMain = (p: number[]) => { let d = Infinity; for (const r of mains) for (const q of r.pts) d = Math.min(d, Math.hypot(q[0] - p[0], q[1] - p[1])); return d; };
  const way = data.roads.find(r => r.pts.some((q, i) => i < r.pts.length - 1 && Math.hypot((q[0] + r.pts[i + 1][0]) / 2 - best.p[0], (q[1] + r.pts[i + 1][1]) / 2 - best.p[1]) < 1e-6));
  if (way && toMain(way.pts[0]) < toMain(way.pts[way.pts.length - 1])) best.h += Math.PI;
  // h is the heading as a rotation about +y applied to the cart's +z forward axis.
  return { pos: new THREE.Vector3(best.p[0], terrain.heightAt(best.p[0], best.p[1]), -best.p[1]), heading: best.h };
}

/** The campus-wide lookups shared by every chunk build. */
export function buildWorldContext(data: CampusData, terrain: Terrain, models: WorldContext['models'], cars: WorldContext['cars']): WorldContext {
  const ctx0 = { inBuilding: polygonLookup(data.buildings.filter(b => b.style !== 'canopy').map(b => b.outer)) };
  return {
    buildings: data.buildings,
    models,
    lotAllowed: (() => {
      const near = pointLookup(data.buildings.filter(b => ['apartments', 'dormitory'].includes(b.kind) || /Police|Safety and Grounds|Service Building|Facilities/.test(b.name ?? '')).map(b => centroid(b.outer)), 80);
      return (p: Pt) => near(p, 80);
    })(),
    inPlaza: polygonLookup(data.areas.filter(a => a.kind === 'plaza').map(a => a.outer)),
    terrain,
    inParking: polygonLookup(data.areas.filter(a => a.kind === 'parking').map(a => a.outer)),
    onRoad: lineLookup(data.roads.filter(r => DRIVABLE.has(r.cls)).map(r => ({ pts: r.pts, hw: r.w / 2 }))),
    onPath: lineLookup(data.roads.filter(r => !DRIVABLE.has(r.cls)).map(r => ({ pts: r.pts, hw: r.w / 2 }))),
    inBuilding: polygonLookup(data.buildings.filter(b => b.style !== 'canopy').map(b => b.outer)),
    inWater: polygonLookup(data.areas.filter(a => a.kind === 'water' || a.kind === 'pool').map(a => a.outer)),
    treeNear: pointLookup(data.treeList.map(t => [t[0], t[1]] as Pt)),
    cars,
    isStub: (() => {
      // Short walk pieces with a free end (no other way meets it) lead nowhere: OSM artefacts.
      const key = (q: Pt) => Math.round(q[0] * 2) + ',' + Math.round(q[1] * 2);
      const deg = new Map<string, number>();
      for (const r of data.roads) for (const q of r.pts) deg.set(key(q), (deg.get(key(q)) ?? 0) + 1);
      const stubs = new Set<number>();
      for (const r of data.roads) {
        if (DRIVABLE.has(r.cls)) continue;
        let len = 0;
        for (let i = 1; i < r.pts.length; i++) len += Math.hypot(r.pts[i][0] - r.pts[i - 1][0], r.pts[i][1] - r.pts[i - 1][1]);
        const freeEnds = [r.pts[0], r.pts[r.pts.length - 1]].filter(q => (deg.get(key(q)) ?? 0) <= 1).length;
        if (len < 9 && freeEnds >= 1 && !ctx0.inBuilding(r.pts[0]) && !ctx0.inBuilding(r.pts[r.pts.length - 1])) stubs.add(r.id);
      }
      return (r: { id: number }) => stubs.has(r.id);
    })(),
    junctionNear: (() => {
      // Ways are split at junctions in OSM, so every way end is a junction (or a dead end).
      const ends: Pt[] = [];
      for (const r of data.roads) if (DRIVABLE.has(r.cls) && r.svc !== 'parking_aisle') ends.push(r.pts[0], r.pts[r.pts.length - 1]);
      return pointLookup(ends, 20);
    })(),
  };
}

/**
 * Site cleanup the map data needs, applied to every chunk before anything is built: lamps mapped
 * in a carriageway, bike racks far from any pavement, and stunted canopy peaks.
 */
export function cleanChunks(chunks: Map<string, ChunkContent>, data: CampusData, ctx: WorldContext) {
  // No trees in the Student Union's arcade, nor in the row beside it: that close to the mall path, their leaves cost up to a third more per frame.
  const suBuilding = data.buildings.find(b => b.name === 'Student Union');
  const promenade = suBuilding ? suPromenade(suBuilding).map(([x, y]): Pt => [x > 170 ? x + 5.8 : x, y]) : null;
  for (const c of chunks.values()) {
    if (promenade) c.trees = c.trees.filter(t => !pointInRing([t[0], t[1]], promenade));
    // Lamps mapped on a parking structure's deck would stand inside it at ground level.
    c.lamps = c.lamps.filter(p => !ctx.onRoad(p, -0.4) && !ctx.junctionNear(p, 7) && !ctx.inBuilding(p));
    c.bikeRacks = c.bikeRacks.filter(p => (ctx.onPath(p, 2.5) || ctx.inPlaza(p)) && !ctx.onRoad(p, 0.5));
    c.trees = c.trees.map(t => [t[0], t[1], Math.max(6, t[2]), Math.max(2.4, t[3], t[2] * 0.3), t[4]] as typeof t);
    // The mall's magnolias are matched rows grown together (photo, 2023; 8.9 m tall in the 2018 scan).
    c.trees = c.trees.map(t => (onMall(t[0], t[1]) ? [t[0], t[1], 9.5 + Math.abs(Math.sin(t[0] * 7 + t[1] * 3)) * 1.1, 2.75, t[4]] as typeof t : t));
  }
}

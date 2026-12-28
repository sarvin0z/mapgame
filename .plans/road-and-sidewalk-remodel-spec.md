# Road and sidewalk remodel spec

Agreed with the project owner on 2026-12-27. Goal: roads and walks look finished and match the real campus. No walk stops abruptly or ends in a rounded tip, junctions have proper corners, and the game runs no slower than today.

## Decisions

| Topic | Decision |
|---|---|
| Approach | Campus-wide rules first, then remodel area by area from evidence. |
| Priorities | Sidewalk ends at roads, road junctions, and walks at buildings and plazas. Parking lot entrances were not chosen as a priority: fix them when a rule or an area reaches them. |
| Sources to trace | Public-domain aerial photos (USGS/USDA) and the 2018 USGS laser scan. Never trace, scrape or extract Google imagery. |
| When sources disagree | The owner's word and photos, then the newest dated image, then OpenStreetMap, then the 2018 scan. Target date: winter 2026-27. |
| Loose walk end, no evidence | Join it to a road or walk a few metres away and in line with it. Otherwise trim it back to the last junction. Log each guess as unverified. |
| Junction corners | Standard curve sizes by road type. The aerial overrides them where it is clear. |
| Road widths | May be corrected from the aerial, as may road positions. Lanes, markings, signs, parked cars and curbs move to match. |
| Curb ramps | The walk runs to the curb and the curb drops flush. The coloured warning pad is drawn close up only. No sloped sides. |
| Facing walks, no mapped crossing | Ramps on both sides. Paint bars only where the map, an aerial or a photo shows them. |
| Buildings and plazas | Walks meet doors or landings squarely, overlaps become one surface, and paving changes only at a junction or straight joint. Pebble paving stays where photos show it. |
| Driving | Real curbs are continuous and still climbable. Every ramp and crossing is wide and smooth enough for the cart. Collision matches what is drawn. |
| Speed | Triangles and draw calls stay at or below today's in every measured view. |
| Reach | Rules cover the whole map. Hand remodelling covers campus and the streets bordering it. |
| Review | Matching before and after views per area, beside the aerial, with a list of anything unverified. Commit after the owner approves. |

## What causes the mess

Found by reading the code and counting ends in `public/data/campus.json`; not yet checked place by place in the game.

1. **Rounded ends.** `buildChunkSteps` in `src/world/campusBuilder.ts` draws each road and walk as its own strip with a round cap at both ends (`addDrapedRibbon(..., 'all')`). An end that does not land on another surface shows as a rounded tongue.
2. **Walks cut at roads.** `trimNear` cuts a walk where it lies more than 0.6 m inside a road. It tests points 1 m apart, so the cut is uneven, and each cut end gets a round cap.
3. **Gaps before the curb.** Mapped crossings (`footway=crossing`) are not drawn as pavement, only as painted bars on the road. Where a crossing begins behind the curb, the part between the walk and the road stays grass.
4. **Loose ends in the map.** Of 4,760 walk ends, about 250 touch no road, walk, building or paved area. About 200 of those are within 6 m of a road or walk. `isStub` in `src/world/context.ts` hides only loose pieces under 9 m.
5. **Estimated widths.** 2,951 of the 3,402 roads and walks have a width guessed from their type, so some mapped sidewalks fall on the road and get cut up.
6. **No junction shapes.** Roads overlap at junctions, so corners have no curve, curbs stop short (`computeCurbs` leaves out runs under 3 m), and split roads leave grass slivers (`docs/ISSUES.md` 153).

## Design

### One paving step, run ahead of time

Add `scripts/process-paving.ts`, which turns road and walk lines into finished outlines and writes `public/data/paving.json`. Doing this offline keeps loading fast on phones. Any polygon library it needs is a development dependency and does not ship.

In order, it should:

1. Load the map and apply the corrections the game makes at load (`hugRoundabout`, `openMedians`, `applySceneEdits`, `roadFlares`). Share that code so the two cannot drift apart.
2. Apply the hand corrections described below.
3. Repair loose ends: join, trim or keep, and record the reason for each.
4. Merge roads into continuous surfaces and round the junction corners.
5. Merge walks of the same paving, extend them to the curb or door, and cut them exactly at the road edge.
6. Derive curbs from the finished road outline, dropped at ramps and open at lots and driveways.
7. Write the surfaces, curbs, ramps and a fault report.

The road and walk centre lines stay in `campus.json`, corrected the same way, because routes, walkers, the minimap, lane markings and the spawn point use them. Junction points must stay exactly shared, or routes break.

### Hand corrections

Keep them in one data file, `data/paving-edits.json`. Each entry has the way's map id, the change (move, join, trim, remove, add, width, corner size or paving type), the source and its date, and whether it is verified. `?noedits` should still show the map as surveyed.

### Drawing and collision

- `campusBuilder.ts` draws the finished surfaces, split by chunk, with no round caps. Chunk edges must show no seam.
- Keep the two levels of ground detail (near and beyond), and the current photo textures and colours. Sidewalk joints must still run along and across the walk.
- `physicsWorld.ts` builds curb collision from the same curb lines.
- Lookups such as `onRoad` and `onPath` use the new outlines, so signs, lamps, trees and crosswalk bars land correctly.

### Starting corner sizes

Curb radius, to be tuned against the first aerial: 9 m where two main roads meet, 6 m main road to residential or service road, 3 m between service roads and driveways. Shrink a curve that would reach a building or another junction.

"A few metres" for joining a loose end starts at 6 m, within about 30 degrees of the walk's direction, and never through a building, water or a wall.

## Phases

**0. Evidence and baseline.** Find the newest public-domain aerial covering campus, and record its date, resolution and licence. State file size and ask before downloading. Line it up with the map using building corners. Record triangles, draw calls and before views. Write the fault report so progress can be counted.

**1. Campus-wide rules.** In this order, each reviewed on its own:
   - a. Walk ends: square cuts, joins, trims, ramps and flush curbs.
   - b. Junctions: merged surfaces, curved corners, continuous curbs, no grass slivers.
   - c. Buildings and plazas: walks to doors, merged overlaps, clean paving seams.

**2. Start area by hand.** University Village Building 11, Drive H and the routes toward campus.

**3. Main roads.** Loop Road, Rutford Avenue and the central roundabout.

**4. Campus core.** Library mall, Student Union, Plinth and the walks between the main halls.

**5. The rest.** Remaining housing, outer lots and bordering streets, most faults first.

For each area: compare the game with the aerial and photos, list the differences, correct them, take before and after views, list what is unverified, and wait for approval. Ask the owner for a photo only where the aerial cannot settle something that matters.

## Done means

- The fault report shows no walk end that touches nothing, except real dead ends confirmed by evidence.
- No round cap is visible at any walk or road end.
- Every walk that meets a curbed road has a flush ramp, and curbs are otherwise unbroken except at real openings.
- No walk is drawn on a road, and no grass sliver shows inside a junction.
- Every destination is still reachable, and no route gets worse because of a removed walk.
- The cart crosses every type of ramp without a jolt.
- Triangles and draw calls are at or below the phase 0 baseline in every measured view.

Per batch, keep testing light: the triangle and draw-call count, one speed run at a phone setting, and the smoke test. Run the full checks only before merging to `main`. Judge frame rate in a visible 1920 x 1080 window.

## Phase 0 results (2026-12-27, commit e5eb2f2)

Baseline from `npm run bench -- --size 1280x720 --quality <preset>`. No measured view may go above these.

| Preset | View | Draw calls | Triangles (thousands) |
|---|---|---:|---:|
| medium | start | 385 | 597 |
| medium | start, beacons lit | 388 | 597 |
| medium | campus middle | 370 | 563 |
| medium | largest building | 403 | 530 |
| low | start | 256 | 401 |
| low | start, beacons lit | 259 | 401 |
| low | campus middle | 241 | 367 |
| low | largest building | 243 | 347 |
| performance | start | 184 | 289 |
| performance | start, beacons lit | 187 | 289 |
| performance | campus middle | 171 | 260 |
| performance | largest building | 182 | 276 |

Faults, from `node scripts/paving-faults.ts` (positions in `data/verification/paving-faults.json`). One place can count under more than one kind.

| Fault | Start area | Main roads | Core | Rest of campus | Off campus | Total |
|---|---:|---:|---:|---:|---:|---:|
| Walk stops short of the curb at a crossing | 14 | 47 | 6 | 135 | 124 | 326 |
| Loose end, something within 6 m | 4 | 2 | 4 | 52 | 52 | 114 |
| Loose end, nothing near | 1 | 0 | 0 | 7 | 14 | 22 |
| Grass gap between walk and curb | 21 | 46 | 9 | 81 | 131 | 288 |
| Walk drawn into a road (many are proper joins, but the cut end is rounded) | 73 | 13 | 21 | 201 | 69 | 377 |
| Curb across a road | 10 | 22 | 1 | 73 | 228 | 334 |
| Grass sliver inside roads | 1 | 2 | 1 | 9 | 17 | 30 |
| Junction without shaped corners | 31 | 54 | 9 | 187 | 365 | 646 |

Before views: `node tests/visual/paving-views.mjs before` (12 fixed views, git-ignored output).

Aerial: USDA NAIP, flown 6 and 9 November 2024, 0.6 m per pixel. Two source files of about 0.5 GB each, `m_3209603_nw_14_060_20241106` and `m_3209602_ne_14_060_20241109`; only the campus window is needed. USGS describes NAIP as public domain. The campus window was downloaded from Microsoft Planetary Computer's copy (`scripts/fetch-aerial.ts`) and lined up with the map: shift 0.75 m east, 0 m north.

## Phase 1a results (2026-12-27, waiting for the owner's approval)

Finished walks, ramps, curbs and roadside parking bays are worked out offline by `scripts/process-paving.ts` into `public/data/paving.json` (861 kB before compression), which the game loads. Hand corrections go in `data/paving-edits.json`. `?noedits` shows the raw map.

| Fault (campus and surroundings) | Before | After |
|---|---:|---:|
| Walk stops short of the curb at a crossing | 326 | 4 |
| Loose end | 154 | 49 |
| Grass gap between walk and curb | 288 | 6 |
| Walk drawn into a road | 377 | 0 |
| Curb across a road | 334 | 0 |
| Grass sliver inside roads (phase 1b) | 30 | 30 |
| Junction without shaped corners (phase 1b) | 646 | 646 |

- Parking bays: 117 stretches, 1,512 stalls, almost all in University Village, chosen by eye from detected candidates (`scripts/find-bays.ts`, `data/parking-bays.json`). Only `ok: true` entries are built.
- Parked cars fill 40 % of stalls instead of 60 % (owner's request), and the car model went from about 2,060 to 810 triangles.
- Two brick bin enclosures added beside Rutford Avenue; position from the aerial, height and gates guessed.
- Triangles are at or below the baseline in every measured view. Draw calls are level or lower, except 2 more in the middle of campus on Low and High.
- Unverified: every joined, trimmed or removed end in `data/verification/walk-ends.json`.
- Curbs, corners and bays now come from one outline round all pavement (scripts/pavement-outline.ts): corners rounded, curb ends sloped to the ground, bays a whole number of stalls (three at least).
- Walk ends checked against the 2024 aerial (2026-12-27, data/verification/walk-end-checks.json): of 89, 13 right, 24 wrong and corrected, 2 wrong and waiting (a pool deck, a rail platform), 24 hidden by trees, shade or building work, 26 off campus outside the photo.
- Parked cars: a third of stalls instead of 40 %, since the bays gained stalls.
- No warning pads: the owner had the brick-red pads at the ramps removed everywhere (2026-12-27). This replaces the coloured pads planned above.
- Open: village roads and bays are concrete in the aerial but drawn as asphalt; some bike racks now stand in a bay; two walks end where pool decks are missing (phase 1c).

## Risks

- **Aerial detail.** Public aerials may be too coarse for ramps and tree cover hides walks. Those places follow the rules and are logged as unverified.
- **Side effects of new widths.** Moving a road edge shifts markings, parked cars, signs, bumps and scene edits placed by hand. Check the Safety lot, Plinth, Student Union arcade and Founders walks after each rule.
- **Large flat shapes on uneven ground.** Merged outlines must still follow the terrain grid without grass poking through.
- **Download size.** `paving.json` adds to the download. `campus.json` can drop its `curbs` list in return. Report the net change in phase 0.
- **Triangle budget.** Removed caps and overlaps should pay for corners and pads, but that is unproven until phase 1a is measured. If it does not, drop the pads first.

## Not included

Lighting, new textures, buildings, stairs, and Google imagery of any kind.

The working tree had uncommitted changes to the parked-car distance in `src/main.ts` and `src/world/campusBuilder.ts` when this was written. Settle those before taking the baseline.

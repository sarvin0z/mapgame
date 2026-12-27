# Campus remodel spec

Agreed with the project owner on 2026-12-23. Goal: the campus in the game looks like the real UT Dallas campus, with better shapes and textures, and runs no slower than it does today.

## Decisions

| Topic | Decision |
|---|---|
| Textures | Photos the owner takes on campus may ship as textures in the public game. Straighten them, crop to a repeating patch, and remove people, licence plates and reflections of people. The 95 photos in `data/refs/` are other people's work: compare against them by eye, never ship or trace them. |
| Google imagery | Unchanged rule: never scrape, trace or extract from Google 3D Tiles, Earth or Street View. |
| Performance | Every measured view stays at or below the baseline below. Extra detail is paid for with distance versions and savings elsewhere. |
| Signs | As in real life, including UTD logos on buildings and signs. The menus and title screen are not part of this work. |
| Lighting | Do not change it. Golden hour tints everything pink-orange, so correct material colours inside the textures. |
| Scope | Buildings, trees and planting, paving and plazas, street furniture, water and landscape edges. |
| Repeated housing | Model each real University Village and Northside building type once, accurately, and reuse it. |
| Date shown | Winter 2026-27, including active construction. The owner's new photos win over older sources. |
| Order | Start with buildings the existing photos show well. Add the owner's photos as they arrive. |
| Sides with no photo | Continue the known side's window pattern and materials. Log the side as unverified. |
| Driving | The real shape wins. Collisions follow the model. Every destination must stay reachable. |
| Download | Building models and textures may grow from 7.1 MB to about 15 MB. Video memory stays at or below today's. |
| Delivery | One branch, `campus-remodel`, committed in batches with a before/after sheet for each. Nothing reaches `main` or the live site until the owner merges it. |
| Priority | Recognisable from the road: silhouette, window rhythm, depth, entrances. Fine detail only where the cart stops. |

## Performance baseline

Commit 9371b22, Intel UHD Graphics, headless Edge, 1280 x 720. Triangles and draw calls do not depend on the machine; times do.

| Preset | View | ms | Draw calls | Triangles (thousands) |
|---|---|---:|---:|---:|
| medium | start | 29.6 | 458 | 729 |
| medium | start, beacons lit | 25.2 | 467 | 729 |
| medium | campus middle | 24.5 | 408 | 705 |
| medium | largest building | 23.3 | 473 | 684 |
| low | start | 21.4 | 328 | 531 |
| low | start, beacons lit | 21.8 | 337 | 531 |
| low | campus middle | 21.5 | 278 | 507 |
| low | largest building | 24.5 | 307 | 481 |
| performance | start | 19.4 | 242 | 346 |
| performance | start, beacons lit | 20.0 | 251 | 346 |
| performance | campus middle | 18.9 | 193 | 325 |
| performance | largest building | 22.5 | 245 | 395 |

149 / 147 / 145 shader programs and 164 textures. Scripted drive, medium: median frame 28.9 ms, 95% 42 ms.

**Already failing before this work:** the scripted drive's worst texture upload was 181 ms against a limit of 60 ms.

## Laser scan

The owner approved using the 2018 USGS 3DEP scan (public domain). It gives roof heights and plan edges; photos give openings and finishes. Its ground level matches the game terrain to 1 cm. Method: `scripts/lidar/README.md`.

Main roof heights above the ground floor, scan against the game before the remodel, in metres:

| Building | Scan | Game | | Building | Scan | Game |
|---|---:|---:|---|---|---:|---:|
| Berkner | 9 | 18.3 | | Vega, Sirius, Capella | 17 | 21.3 |
| Founders | 12 | 16.8 | | Andromeda | 20.7 | 18.9 |
| Green Hall | 13.1 | 13.7 | | Dining Hall West | 6 | 11.3 |
| ECS South | 15 | 7.6 | | Northside 1 and 2 | 14 | 18.9 |
| ECS North | 14 | 7.6 | | Student Services | 16 to 20 | 22.9 |
| Sciences | 20.5 to 26 | 15.4 | | Waterview Science and Technology | 10 | 6.1 |

## Progress

**Batch 1, done 2026-12-23.** Green Hall, Berkner, Library, Founders. Triangles for the four: 38,802 before, 14,821 after. Every measured view is at or below its baseline for triangles and draw calls.

Unverified sides: Founders north, south and west (modelled after Berkner, no photo); Library east, south and west; Berkner north, east and west; Green Hall north, east and south.

**Batch 2, done 2026-12-24.** Administration, Hoblitzelle Hall, University Theatre, ATEC, NSERL, Student Union, Student Union food court, Activity Center. Triangles for the eight: 49,572 before, 25,857 after. The six tan, metal and glass buildings share one new texture sheet (`landmarks`); Hoblitzelle and the Theatre use the batch 1 sheet. Twelve mapped roofs that the generic canopy code used to draw over these buildings are now part of the models (`MODELLED_ROOFS` in `src/world/campusData.ts`).

The Plinth is unchanged: its height and steps were set by the owner in earlier scene notes.

Unverified sides: Administration north, east and west; Hoblitzelle north and south, and whether its west side matches the photographed one; Theatre north, south and west; ATEC north, east and the studio block; NSERL north and west; Student Union south block and west side; the whole outside of the food court; Activity Center south and west.

**Batch 3, done 2026-12-24.** Sirius, Helix, Vega, Capella, Andromeda, Dining Hall West, Canyon Creek CH6 and CH7, Police Building and Parking Structure 4. Triangles for the nine modelled buildings: 139,636 before, about 28,000 after. The four University Commons halls are one design turned to face four ways, fitted to each mapped outline and to the laser scan. Windows on the long residential wings are painted into the wall texture at real size. Parking Structure 4 is still drawn in code: the wave of fins is now one strip instead of about 740 boxes, and the three glass stair towers stand where the scan shows them.

Unverified sides: courtyard and wing-end sides of all four Commons halls (only the Sirius and Helix fronts are photographed; Vega and Capella are assumed to match); Andromeda south and west; Dining Hall West north and west; CH7 except its south-east side; CH6 south and west; Police Building north, south and west, and which side its photographed entrance is on; Parking Structure 4 west and north, and the colours of its south-west tower.

**Batch 4, done 2026-12-24.** Ground and planting. Every measured view is at or below its baseline for triangles, draw calls and shader programs.

- The library mall's five reflecting pools were mapped but lay under the grass. They now have water, pale coping and bubbler jets (`src/world/grounds.ts`), between four rows of conical magnolias.
- Four tree shapes, two lamps, the bench and the bike rack are modelled in `blender/build_grounds.py`. Walk lamps have the saucer top from the photos; street lamps reach over their road. Benches and racks face the walk beside them.
- Leaves are about half their former size, and crowns are no longer lit from the wrong side.
- Rutford Avenue has 2.4 m bands. Walks near Berkner, Founders, Green Hall and Hoblitzelle are tan pebble paving.

Not done: pond edges, pond fountains and creek banks (they wait for the ground fix below), new seat walls and building steps, stones on the pool floors, planting beds. Unverified: which walks outside the photographed ones are pebble paving, and which way each bench faces.

**Hall roofs, done 2026-12-24.** Sirius, Helix, Vega and Capella have their open roof decks, two on each wing, with low walls and rooftop units. Positions and heights come from the laser scan (`DECKS` in `blender/campus_halls.py`); a 2009 aerial photo the owner approved shows how they look. Unverified: the shape of the units, and small roof equipment the scan does not resolve.

**Library mall planting, done 2026-12-24.** From a 2023 aerial photo the owner confirmed: the magnolias are fuller and meet along each row, and the south end has eight young trees in an arc and four half-moon raised beds with stone kerbs (`MALL_ARC` and `MALL_BEDS` in `src/world/campusData.ts`, placed from the laser scan). Draw calls match the version before at phone size on Low and Performance, and triangles are the same or lower. Not done: the tan paving, seat walls and pool fixtures at the south end. The young trees share the magnolias' model to save draw calls, so their crowns hang lower than in the photo.

**Dining Hall West, done 2026-12-24.** From a pond photo the owner confirmed and the laser scan: a 6.3 m main roof, a 4.6 m strip along the north-east glass, the two rooftop screens in their scanned places, and a four-bar deck rail. Waiting for the ground fix below: the pond under the deck (the game's ground covers most of it with grass), the deck's true edge, which the scan shows up to 2.9 m beyond the roof on the pond side, its concrete wall, and the fountain.

**Parking Structure 4 refined, 2026-12-24.** From a 2016 photo the owner confirmed as current: tower glass dark at the top and foot with pale panels between, uneven column widths, dark joints and thin white fins down one face; a thicker wave that sweeps down from each tower and ripples about every 19 m. Same triangles and draw calls. Unverified: the photo shows one corner, so the wave on the other sides and the panel pattern on the other towers repeat it.

**Naveen Jindal School of Management rebuilt, 2026-12-24.** From a 2013 photo the owner confirmed as current, with every block and roof height from the 2018 laser scan: the round white hall with slatted upper windows and stepped ring, the four-storey limestone wing with green glass, top ribbon windows and white sunshade, rooftop plant rooms, courtyard and lower blocks. New file `blender/campus_schools.py`; `massing` there skips walls buried inside a neighbouring block. Triangles 27,190 before, about 8,800 after; one draw call and one texture fewer. Estimated: position of the stone name wall. Unverified: every side except the south-west corner; the 2014 addition on the east repeats the wing's windows until its photos are confirmed.

**Jindal School addition, 2026-12-24.** From a photo of the north-east corner the owner confirmed as current: smooth stone bands with rough stone between, narrow windows, tall stair window, corner glass, two-storey bays along the east side, and a glass upper floor on round columns that is open below as the way into the courtyard. The south end and east side were then corrected from a second confirmed photo: window spacing, bay sizes, south stair window with doors at its foot, side-door canopy and rainwater pipes. Whole building now about 9,800 triangles (27,190 before the remodel). The cart drives under the glass floor and through the courtyard. Unverified: the addition's west side and the last 15 m of its east side's upper windows.

**Charles and Nancy Davidson Building (web photo 10).** It had no model before, only a plain box. The
August 2026 photo of the south-west corner was solved for camera position, with the stone base placed on
the mapped outline; that gives an upper floor 5.5 m proud on the south and 2.5 m on the west, a base 7.6 m
high and a roof at 14.1 m. Built: metal upper floor with paired windows and fins, stone base with wide
windows and slits, slatted west corner, dark glass entrance, canopy, roof terrace with pergola, glass link
to the Jindal School (a cart fits under it). About 3,100 triangles, no added draw calls or textures. The
owner said "I think so" when asked if it was this building. Unverified: north and east sides, courtyard,
north-east block, the link's width and depth, and how the finished building differs from the photo.

**Bioengineering and Sciences Building (web photo 12).** Rebuilt from the scan's roof blocks, with openings
measured from photo 12 (south-east corner) and the owner's photo 04 (south-west corner); both cameras were
solved from scan corners to about 0.3 m. White ruled stone frames, blue laboratory glazing with sunshade
grids, louvred windows, entrance portal and canopy, low front wing, thin projecting roof. Two finishes went
into empty slots of the `canyon_creek` sheet, still 1024 px. About 3,800 triangles (was 11,154), 4 to 6 fewer
draw calls in views of it. The canopy OSM maps separately is no longer drawn twice. Unverified: courtyard,
north ends, west side; the west balconies are drawn as shelves in front of glass, not as real recesses.

**Bioengineering and Sciences Building, north side (web photo 13).** Camera solved from the scan to about
0.4 m. Added the tall stone end wall, the glass north wall with three upright blades, the open stone frame
and the steel stair beside it (landings every 2.5 m up to the roof, as the scan shows), upright blades on
the courtyard glass, and one low window in the north-west block. The stair is solid to the cart up to 5 m.
4,137 triangles in all; draw calls unchanged. Unverified: west side, courtyard ends, the grey steel frame
at the far right of the photo (not modelled).

**Parking Structure 3 (web photos 14, 14b, 14c).** Upper floors from photo 14, with the camera solved from the
scan; ground floor from the 2025 Visitor Center and 2020 Taco Bell photos, because the owner says the
coloured dots are gone. White ribbed frame, stair glass, orange wall, cable-screened decks painted as one tile per
bay (`cableScreen` in `facade_atlas.py`), curved shop front, corner stair tower. 1,992 triangles (was 4,934).
The ground floor is an open parking hall, reached from the south and east. Unverified: south and east
sides, the south stair tower, which doors belong to Taco Bell. Not modelled: the Taco Bell bell logo, the
roof ramp. The old Visitor Center drum (`data/refs/40_Visitor_Center.jpg`) is the Activity Center, not PS3.

**Jindal School detail pass, 2026-12-25.** The owner noticed it was plainer than the first buildings and set
speed first. From the same confirmed photos: stone piers with one deep bay between each pair, white panels
between floors, window posts and sills, separate top windows between white piers, a bracketed sunshade,
proud stone bands, caps on the east bays and rainwater heads. 14,034 triangles (9,814 before, 27,190 in the
original game; cap 15,000), no added draw calls or textures, collision unchanged. Every measured view stays at or
below the original game. The west, north and courtyard sides repeat the photographed bays and are unverified.

## Ground stretch, fixed 2026-12-25

The elevation server widened the requested area to keep its pixels square, and `scripts/process-rasters.ts` assumed the area that was asked for, so heights were up to about 87 m out of place at the north and south edges. The owner asked for the fix. The script now uses the area the server really covered; the map edge, trees and zero level (211.3 m) are unchanged.

- Median height error against the laser scan on roads: 0.247 m before, 0.038 m after. Roads with a dip or hump over 0.8 m in 30 m: 64 before, 10 after.
- All models were rebuilt on the new ground. `lift` and `raise` in a building's `atlasModel` (see `Model.level`) keep floors and roofs at their scanned heights where the building's seat moved: Dining Hall West, Administration, Hoblitzelle, Canyon Creek, Police, NSERL, Andromeda.
- The owner's note 11 (dip across the road by the Science Learning Center) was this fault: the creek belongs 35 m further north. Its terrain edit is gone.
- Unverified: floor levels of the three lifted buildings are judged from the mapped doors and the scan's roofs, not from photos.

## University Village Phase 2, modelled 2026-12-25

One design (`blender/campus_village.py`) on buildings 15, 16, 19, 20, 21 and 23. Roof and outline are the average of the six in the laser scan (they agree to about 10 cm); openings and finishes come from web photo 15 of building 19. Buildings stand on the map outline, so the mapped footpaths meet the four stairs.

- 3,860 triangles each, one mesh, shared `university_village` sheet (1024 px). To pay for the extra batch, stringers, planter walls and eaves of the older-style village buildings joined batches that were already drawn.
- `numberSigns` in a model draws the building-number plaques, larger than life so a driver can read them.
- Unverified: the end walls, and that the far long side matches the photographed one (the scan shows the same roof there).
- Buildings 14, 17, 18, 22 and the Phase 2 clubhouse have different roofs in the scan and no photo yet. Phases 1, 3, 4 and 8 also still need photos.

## University Village buildings 24, 25, 27, 29, 30 and 31, modelled 2026-12-25

A three-storey middle with paired gables between two-storey wings (`village_wings` in `blender/campus_village.py`). Web photo 16 was confirmed by the owner, who was not sure of the phase; the scan has this two/three-storey shape only on these six buildings. They come in two sizes: 25, 27, 30 ("stepped") and 24, 29, 31 ("straight").

- About 2,050 triangles each on the shared `university_village` sheet; every measured nearby view draws fewer triangles than with the old models.
- Unverified: both kinds of stair, the end walls and the outer corners, which the photo does not show.
- Buildings 26 and 28 beside them are a plain two-storey type in the scan and still need a photo.

## Callier Center Richardson Addition, modelled 2026-12-25

`blender/campus_callier.py`. The scan shows a 10.5 m block, a low north wing whose roof falls to the east, and a drive-through canopy as tall as the block. The north side and canopy follow web photo 17 (confirmed by the owner); the south entrance follows references 01 and 45.

- 2,721 triangles, from about 11,600 in ten materials plus a separate stair model, which is gone. It shares the `landmarks` sheet, whose palette tile now holds up to 16 finishes. The campus uses 143 textures, from 150.
- The two mapped roofs over the entrances are part of the model. The cart can drive under the canopy.
- Unverified: the east side south of the canopy, the courtyard sides, the north end, and the material of the walled yard on the south-east (its walls are in the scan).

## Performance Hall and Music Building, modelled 2026-12-25

`blender/campus_athenaeum.py`. Newer than the laser scan, so heights come from the camera position solved from web photo 18 (confirmed by the owner) against the mapped outline: raised wing 12.7 m, west part about 11 m, hall about 16 m. It was 19.5 m tall before. Expect errors of about a metre.

- 1,382 triangles, from 15,674. It uses the shared `landmarks` sheet in place of its own.
- `sceneEdits.ts` removes the mapped construction fence and adds the paved forecourt seen in the photo; its edges are judged.
- Unverified: south and west sides, the east side beyond its first window box, the south pair of legs, the position and roof shape of the tall hall, where the paving ends.

## Comets LANding (esports center), modelled 2026-12-25

`blender/campus_esports.py`. Newer than the laser scan. Web photo 19, identified by the owner, shows two storeys, so the earlier three-storey, 15.5 m version is replaced: roof at 10 m, from a solved camera position with people for scale (expect about a metre of error).

- 1,773 triangles, from 4,747, on the shared `landmarks` sheet.
- The Student Union's old low wing at x 96-106 is removed: it was in the 2018 scan, and the photo shows the patio and lawn there.
- Unverified: the south and east walls, the west wall south of the patio, the depth of the door frame. The door positions and the name on the north glass come from the earlier model.

## Sirius Hall front terrace, modelled 2026-12-25

`sirius_terrace` in `blender/campus_halls.py`, from web photos 2 and 21 (the sign reads Residence Hall South; the owner confirmed a residence hall) and the approved 2009 aerial photo. The terrace, 8 m stairs, side walls, rails, tables and pots are in the model. The mapped 3 m stairs are removed in `sceneEdits.ts`, and `apron` is a new plain-concrete ground kind.

- 298 more triangles in the hall; every phone-size view draws no more than before.
- The stair position is from the map, and the drop from the ground scan. Unverified: exact terrace edges, the number of steps, and the number and place of the tables.
- The two middle stair rails, the pots and the tables have no collision.

## Capella Hall front, modelled 2026-12-25

`capella_front` in `blender/campus_halls.py`, from web photo 3 (camera position fitted to the hall's mapped corners). Terrace behind a plain wall, 3 m stairs, walled ramp with rails, three tables. The mapped stairs (`544935440`) and the porch steps are removed; concrete `apron` ground is added. The Rutford Avenue bus shelter is green with an arched roof and opens to the street (`open` on a shelter in `sceneEdits.ts`); the other shelters keep the old look.

- 360 more triangles in the hall; seven phone-size views stay within about 1,000 triangles of before, with fewer or equal draw calls at low and performance quality and at most one more at medium.
- The three small trees between the stairs and the ramp are left out: they cost about 3,000 triangles and 2 to 4 draw calls in most views.
- The stairs stand about 3 m further out than in the photo, because the ground data slopes where the real wall is sheer.
- The top of the ramp is open to the west so a cart can turn. Unverified: that opening, the south end of the terrace wall, the number of steps and tables. The tables have no collision.
- The photo's green and black signs carry the hall's old name (Residence Hall North), so they are not modelled.

## Engineering and Computer Science West, modelled 2026-12-25

`blender/campus_engineering.py`, from web photos 22, 24 and 27 (confirmed by the owner) and the laser scan: floors at 7.6, 12.9 and 17.8 m, roof 23 m, glass stair towers 24.9 m, plant rooms to 28.6 m. Upper walls follow the scan; ground-floor walls follow the map.

- 4,341 triangles, from 27,330. Seven phone-size views draw about 24,000 fewer triangles each, with the same draw calls.
- New shared texture sheet `engineering` (2048), meant for ECS South and North as well. It replaces this building's own 1024 colour, normal and surface maps, so it takes about a third more video memory until those two move onto it.
- The passage under the glass link is open for its full 26 m; it was a 6 m gap. A simulated phone drove from Rutford Avenue to the far side of the courtyard.
- The courtyard is paved, with two planting beds and two lamps (`sceneEdits.ts`). Its benches and shrubs are left out.
- Unverified: the whole west side and the shed there, the west courtyard wall, the north and south entrances, the exact window widths in the courtyard, and the layout of the paving and beds.
- Simplified: the perforated screens are solid, and the framed box's north side is an open grid. A row of low objects west of the building in the scan (x -188) is not modelled because it is unclear what it is.

## Engineering and Computer Science South, modelled 2026-12-25

`ecs_south` in `blender/campus_engineering.py`, from photo 69, web photo 29 (confirmed by the owner), the map and the laser scan: main block about 15.7 m, low pavilion and curved hall about 7 to 8 m.

- 3,568 triangles, from 9,078; the model file is 41 KB, from 130 KB. The old model was three storeys over the whole outline, including the low part.
- Uses the shared `engineering` sheet, so its own three textures are gone. Fourteen phone-size views around ECS South and West draw 2,000 to 7,000 fewer triangles each, with the same or fewer draw calls.
- ECS West's glass is lighter, at the owner's request: pale blue-grey. It now uses the same cheaper window shading as every other building (the exception in `buildingModels.ts` is gone).
- `test:perf`: triangles and draw calls are within budget. The driving check went over its limit in one of eight runs (loading and physics worst frames); the previous version did in two of seven. The spikes fall on a different step each time, in both versions.
- Unverified: the whole north side, the west end, the ground-floor windows, the metal hoods over the side and east doors, and the exact place and size of the sign wall.
- Left out: the brick planter wall, the shrubs and the bus shelter in photo 69.

## How the models are made

- Blender 5.2, headless, from scripts in `blender/`, so every model can be rebuilt. `reconstruction/observations.json` holds what the photos show; `specs.json` is generated from it.
- Follow the installed `blender-director` and `references/reference-image-match.md` workflow: describe the photo, match its camera, then silhouette, depth, materials, and compare up to three times.
- Model depth that is visible from the road (deep frames, overhangs, recessed ground floors, stairs, columns). Leave mullions and joints to textures.
- At most two materials per building, sharing texture sheets between buildings of the same family.
- Write collision from the same parts as the visible model.

## Batches

1. **Known concrete core:** Green Hall, Berkner, McDermott Library, Founders.
2. **Known landmarks:** ATEC, NSERL, Student Union and Plinth, Administration, Hoblitzelle and Theatre, Activity Center.
3. **Known halls and service buildings:** Sirius, Helix, Vega, Capella, Andromeda, Canyon Creek, Dining Hall West, Police, Parking Structure 4.
4. **Ground:** paving, seat walls, steps, mall pools, pond edges, street furniture, trees.
5. **Needs the owner's photos:** the lists below.

## Definition of done, per batch

- A side-by-side from the photo's own angle, reviewed for silhouette, floor count, window rhythm, depth and colour.
- `npm test`, `npm run build`, `npm run test:perf` and `npm run test:smoke` give no new failures, and no view exceeds the baseline.
- `npm run test:compare` differs only in views that contain changed objects; those reference pictures are retaken.
- Collision checks in `blender/` pass, and no destination becomes unreachable.

### Sciences Building (2026-12-25)

Modelled in `blender/campus_sciences.py` from the owner's photos 43-45 and 49-51 and web photos 30 and 31 (confirmed by the owner). Heights come from the 2018 scan. 3,531 triangles, was 13,790; seven phone-size views each draw 11,000 fewer triangles with the same draw calls. New shared texture family `sciences`, also meant for the Science Learning Center.

- The north-west corner is open on columns and a cart can drive through it to the quad. The ceiling is a dark grid with strip lights (owner, 2026-12-25), not the wood in photo 31.
- Unverified: the north side (seen only at an angle), the small rooftop rooms, the exact place of the timber canopy.
- Not modelled: the ramp, rail and sign wall beside the low hall, and the quad's planting beds.
- `area-plaza` in `test:compare` shows this building, so its reference picture was retaken.
- Open: `drive.mjs --check` went over its worst-frame limits for both the old and the new version on the day; the comparison was stopped early. Rerun it on a quiet machine.

## Science Learning Center, modelled 2026-12-25

`science_learning_center` in `blender/campus_sciences.py`, from photo 29, the owner's photos 41 to 44, web photo 30 and the laser scan (roof 16.7 m, stair tower 21.4 m, rooftop screens 20.5 m above zero level).

- 1,124 triangles in 2 batches, from about 15,400 in 12. Shares the `sciences` sheet.
- The tile wrap is painted by a new `spectra` pattern: panels of blue with bright bars. The bars are random, not copied.
- Unverified: the west side, the north side of the east block, and the depth of the glass lobby. Left out: the seat wall and shrubs at the tiled corner.

## Remaining buildings, modelled 2026-12-25

43 buildings in three modules: `blender/campus_core.py` (academic core), `blender/campus_service.py` (research, service, recreation, alumni) and `blender/campus_northside.py` (Northside, one form for all ten blocks). All reuse existing texture sheets; none adds a texture. The Crow Museum kept its shape and lost the hidden ends of its wall fins.

- Heights are the 2018 scan's where it covers the building (`MODELLED_HEIGHTS`, `SCANNED_BRIDGES` and `SCANNED_CANOPIES` in `src/world/campusData.ts`).
- Owner, 2026-12-25: Northside is irrelevant. Keep the present design and spend no more time on it.

Guesses to check on site:

- ECS North: north, east and west sides (only the south is in a photo). Jonsson: all facades (scan shape only).
- Founders North: which walls are ribbed. Founders West Annex and Energy Plant: finishes.
- Student Services: which sides have sunshades. Its Addition: west, north and east sides.
- Student Center: south, west and north sides, and every height (newer than the scan).
- Research and Operations Center: three sides. ROC West: height (6.4 m from a photo) and the stripe pattern.
- Waterview Science and Technology: the west third. Synergy Park North 2: copied from Synergy Park North.
- Physics Building: everything but the round north lobby. Classroom Building and North Office Building: everything but the outline and height.
- Activity Center and Bookstore: west and south sides. Rec Center West: all but the north. Alumni Center: north side.
- Service yard sheds: door positions, and the heights of any not in the scan.
- Northside: which section has which colour; heights of 6 and 10 to 14.

## Photo list

How to shoot: overcast or open shade, midday, phone level, 1x lens (not wide). For each building: every side straight on, each corner at 45 degrees, the main entrance, and one slow walk-around video. For scale, include a door in each view or put a sheet of letter paper on the wall. Avoid people and number plates.

### Trip 1: materials and the biggest gaps

**Material close-ups** (straight on, about 2 m of wall filling the frame, no shadow, letter paper in one corner):
Berkner rough concrete; Green Hall and Library concrete; Founders panels; Sciences limestone; NSERL tiles, violet and blue; Andromeda brick; University Village stone and siding; Canyon Creek brick; the checkered Rutford walkway; the Hoblitzelle pebble paving; the Green Hall plaza brick; typical sidewalk; Union timber steps; live-oak bark.

**Buildings with no usable outside photo:**
1. JSOM and the Davidson Building: all sides, atrium entrance, sunshades
2. ECS North, and ECS South entrance
3. Jonsson Academic Center
4. Student Union: the Plinth side, timber steps, the corridor; Comets LANding
5. Student Success Center and any current construction
6. Bioengineering: south and west sides
7. Callier Center Richardson: orange screens and red stair

### Trip 2: housing, garages, south campus

8. University Village: one of each different building type (front, back, end, breezeway) and a photo of each phase map
9. Residence halls: the back and one wing of Sirius, Helix, Vega and Capella; Andromeda from the road
10. Canyon Creek Heights: street sides
11. Parking Structures 1, 3 and 4: corners, entrances, one interior level
    - Parking Structure 1, **no photo found 2026-12-26**: each corner, the car entrance, the stair tower. Scan: deck 12.6 m up, four rows of solar panels at 16.5 m, sloping middle ramp.
    - Original Callier Center (811 Synergy Park Blvd), **no usable photo found**: the round green-domed corner at the north-west, the street side, the entrance. Scan: walls 5 m, round corner 7 m, dome top 10.4 m; the game shows two storeys, which is wrong.
    - North Office Building, **no usable photo found** (2026-12-26): long south side with the windows, the west end facing the walk, the entrance. One storey, built 1966 (2018 master plan appendix).
    - Service Building (2860 Facilities Circle), **no usable photo found**: the front with the office door, the side with the loading doors. Holds mail, receiving and surplus offices.
    - University Surplus, **no usable photo found**: the parking-lot side with the big doors, one end.
    - Facilities Management shop, **no usable photo found**: the side with the big doors, one end; is it really dark brown?
12. Synergy Park North 2, Waterview Academic Center, Energy Plant, Classroom Building, Founders West Annex, Service Building
13. Police and Safety and Grounds: the back lot

### Trip 3: ground, planting and gaps

14. The library mall: pools, tree rows, seat walls, from both ends
15. The Plinth and its fountain, including underneath the canopy
16. One each: lamp post, bench, bike rack, blue phone, bollard, bin, building sign, street sign
17. Trees: one whole tree and one leaf close-up of each common kind
18. The pond by Dining Hall West: banks and edges
19. Anything marked unverified by then

Put photos in `data/refs/site/<building>/`. That folder is ignored by Git, so originals are never published.

## 2026-12-26: lettering, Student Union, village buildings 2, 5, 10 and 11

**Lettering.** The owner wants no lettering fixed straight to a building; this replaces the earlier "signs as in life" decision. `LETTERING` in `blender/atlas_buildings.py` is off. Signs, screens and banners keep theirs (`sign=True` in `Forms.letters`): the engineering complex sign, the Jindal name wall, the Facilities Management sign wall, the ESPORTS screen and the O'Donnell banner. Lawn name signs and village building numbers stay.

**Student Union.** `union_arcade` and `union_platform` in `blender/campus_landmarks.py`: the covered arcade on the mall side (owner's photo 18), the platform outside the Starbucks and Comets LANding, its railed walk, and stairs on both sides. The arcade floor is level at -4.1 m (`TERRAIN_EDITS` in `sceneEdits.ts`; keep `UNION_FLOOR` in step with it). Unverified: arcade door positions, table counts, the roof's south tip and stair riser counts.

**Glass and the four quick rebuilds.** Student Services Building and its addition, Davidson-Gundy Alumni Center, Recreation Center West and Synergy Park North have dark glass like the Activity Center. Unverified: the sides without photos.

**Village 2, 5, 10 and 11.** `square_wing` and `square_stairs` in `blender/campus_village.py`, from the owner's photos 1 and 2 of Building 11's north side. Both bays beside the stair have a wide window, and a door in the side of the wing next to the balcony (owner). Unverified: the south side of 11 and all of 2, 5 and 10 (their outlines match 11 to 93-97 %). Hedges are left out.

**Photo locations.** The owner is filling in the Google Doc "Photo locations to confirm". Confirmed so far: photos 20 to 23 are the stairs beside Founders at (155, 180) to (155, 194); photos 35 and 36 are the tower and bent skybridge the owner marked in a screenshot. Neither is modelled yet.

## Physics, Founders North, North Lab, Physics Annex (2026-12-26)

Photos 54 (owner's), 73, 83, 75 and 76, confirmed by the owner. Heights are from the 2018 laser scan.

- **Founders North**: smooth concrete with ribbon windows. The garden side has the raised walk with its white rail, a
  stair behind the short wall by the first door, a second level, steps to the raised floor under the bridge, and the
  wall that closes off the garden. The map has steps on both sides of the bridge, which agrees with the raised floor.
- **Bridge to Founders**: part of the Founders North model. Solid concrete with one strip of green glass, open below.
- **Founders**: the ribs in the photos belong to its garden side; an earlier version had them on Founders North.
- **Trees**: three in the garden. The photos show about five, but five slowed the walk past them.
- **Physics**: buff brick with pale courses, round lobby, taller block behind it.
- **North Lab**: cream ribbed metal; doors, windows and coolers of the west end and south side from photo 75.
- **Physics Annex**: plain beige, grey doors, stair with rust-red rails on the north side.

Not in any photo: Physics away from the lobby; Founders North's west, north and east sides; North Lab's east part and
north side; the Annex's other three sides; the exact number of steps in each stair at Founders North.

## Photo locations answered by the owner (2026-12-26)

From the owner's Google Doc "Photo locations to confirm". A reference for later batches: use each answer when its area
comes up, and do not change them all at once. Photo numbers are the owner's own photos.

| Photos | Where | Notes |
| --- | --- | --- |
| 1, 2 | Village Building 11 | done |
| 3 | Parking lot between Village Buildings 11 and 12, under the big tree | the real unit has two carts: show one parked and leave the other cart space empty |
| 4, 5 | The side of Village Building 12 | the doc's picture is the gable end with three levels of balconies |
| 6, 8, 9 | The intersection at Parking Structure 4 with crosswalks on all four arms | marked by a picture in the doc |
| 7, 10, 11, 12 | Parking Structure 4 (guess, left blank) | which corner the glass stair tower is on is still open |
| 13 | Probably a crosswalk by the village, marked by a picture | the owner is not sure either |
| 14, 15 | Parking Structure 4, from the lot | |
| 16 | Modular Lab 2 | |
| 17 | Library mall by the old Student Union | The Plinth's awning does not reach this far, and low ledges cap the strips of grass. The tables and chairs were a club event: leave them out |
| 30 | Founders Building beside a ramp (guess, left blank) | |
| 34, 37 | Berkner Hall entrance under the glass bridge | another angle added in the doc |
| 38 | Walk along the south side of Berkner Hall | |
| 39, 40 | A Berkner Hall entrance | "pretty sure" |
| 46 | Energy plant, the wall facing Rutford Avenue | curved shells above a plain wall |
| 47 | Village Building 67 | stone gable facing the lot |
| 48 | Mail shelter next to Building 67 | all mail shelters look the same (owner) |
| 54 | Physics Building main entrance | done |
| 57 | Probably beside Sirius Hall | all halls have something like it; Helix does for certain |
| 61, 62 | Bus shelter on Rutford Avenue by Capella Hall | low priority: only if it looks better with fewer triangles |
| 63, 64, 65 | Natural Science and Engineering Research Lab, from the intersection | |
| 66 | The same lab's corner facing that intersection | green screen, red stairs; metal panels on the corner |
| 68 | Bioengineering and Sciences Building (guess, left blank) | |
| 70 | Between Founders and Berkner, the Science Learning Center behind | the carts need not be added |

## Founders stairs, ECS North tower and the Berkner bridge (2026-12-26)

From the owner's photos 20-23 and 34-37. Also in this change, at the owner's request: speckled stone on the Founders
stairs and the Union's gray stairs, lighter wood on the Union's seating steps, lawn grass on the raised planters and
the Union's bank (`m.turf` in the models, drawn by `campusBuilder.ts`), and paving at the foot of the Union's stone stairs.

The bridge is built as part of Berkner Hall, not ECS North: as part of ECS North it stretched that model's drawing
group into views from across campus (about 10,000 extra triangles by the Founders pavilion).

Not verified by a photo or measurement: riser counts of the Founders stairs beyond what photo 22 shows; the height of
the door at the top; the underside of the bridge (estimated from the photos); the west stair tower (copies the east
one); the positions of the two long wooden benches.

## University Village mail shelters (2026-12-26)

One design (`mail_shelter` in `campus_village.py`) for all nine, from the owner's photo 48 (Phase 9, beside Building 67).
The owner says they all look alike. Roof sizes and heights are from the scan, which shows a pyramid roof on Phases 2
and 3 and gables on the rest. They share the village texture sheet: one mailbox tile and one white finish were added.

Not verified: which end is open, except Phase 9 (the others face the nearest street or walk); the backs and the sides
with the door; the Phase 8 roof, which trees mostly hide in the scan (its mapped outline is wider than the shelter
drawn); how the porch looks under the two pyramid roofs.

## ECS North, hall wall facing Berkner (2026-12-26)

From row 48 of `data/refs/web-candidates/QUEUE.md` (identified by the owner; compared by eye) and the owner's photos 35
and 36: concrete panels in five rows and a window strip that steps down every second pair of bays. No banner. The glass is
dark, not teal as in the photo: the owner wants dark windows like Berkner and Hoblitzelle on everything from now on.

Estimated: 13 bays of 2.9 m and rows of 1.47 m. Not verified: the hall's west wall (repeats the north wall's pattern);
the planting beds, small evergreens and long concrete bench in the photo are not built, because their places are unknown.

The other session's photos have nothing for Founders West Annex or the Classroom Building. Row 79 shows Green Hall, not
Erik Jonsson (camera above the Plinth looking east, library on the right).

Also at the owner's request: dark glass on the rest of ECS North and on the Founders glass pavilion.

ECS North's walls have Berkner's weathered concrete in ECS North's tan (`tan_cast`), at the owner's request, instead of the
panel joints in the photo. To make room on the `engineering` sheet, `pane` now shares a square with `ribbon` (`within`).

## Off-limits (owner, 2026-12-26)

Do not touch: Research and Operations Center, Research and Operations Center West, Waterview Science and Technology
Center (also, from before: Northside, Waterview Academic Center, the Plinth).
Next batch after Erik Jonsson, Founders West Annex and the Classroom Building: Modular Labs 1 and 2, Safety and Grounds,
Energy Plant. Show the photos to the owner first.

## Erik Jonsson, Founders West Annex, Classroom Building (2026-12-26)

Erik Jonsson's courtyard follows one web photo (`wm-jonsson.jpg`, compared by eye; owner confirmed it still looks like
that, red jack included). Stairs, landing and planter are in the model, so three mapped flights are dropped in
`sceneEdits.ts`, which also adds the brick and the tree. Every door now stands on the ground outside it; before, the
doors on the uphill south and west sides were buried.

Unverified:
- Erik Jonsson: all sides except the courtyard repeat its windows; step counts; planter and jack positions; the storey
  split (one tall upper row on the east block); entrance floor heights.
- Founders West Annex: no photo. Plan and 8.5 m parapet from map and scan; window and rib pattern guessed.
- Classroom Building: no photo. Plan and height from map and scan; wall colour and windows guessed.

## Modular Labs 1 and 2, Safety and Grounds, Energy Plant (2026-12-26)

Sources: owner photo 16 and web photo 82 (labs), web photo 77 (Safety and Grounds), owner photo 46 and a 2008 web photo
(Energy Plant). Owner confirmed Safety and Grounds, and that Modular Lab 1 has Modular Lab 2's style.
The canopy between the labs is modelled in two levels from the scan and replaces the generic one (`w547127998`).

Unverified: labs' north walls (repeat the south), window count, Modular Lab 1's own steps and ramp, both canopy ends;
Safety and Grounds away from its front, window sizes; Energy Plant's other three walls and the equipment on its deck.

Testing from here on (owner): triangle count, one phone-setting speed run and the smoke test per batch, plus a drive
where stairs or ramps changed. Full checks once, before a push to main.
Open: views near the labs and the plant draw about 1 to 2.5 % more triangles than live, only partly from the models.

## Crow Museum, Facilities Management, Satellite Utility Plant, Housing Storage Warehouse (2026-12-26)

Sources, all confirmed by the owner on 2026-12-26: web photos 59, 60 and 87 (museum), `data/refs/15_…`, `84_…`, `96_…`.
Crow Museum rebuilt (`crow_museum` in `blender/campus_athenaeum.py`, the Performance Hall's texture sheet): the old model
had the fold on the east side, a sagging roof and walls about 4 m too tall. Height now 14.1 m (block) and 12.9 m (wing),
measured against people in photo 60. It stands on the real ground with paving under it, no longer on a raised slab.
No lettering on either the museum or Facilities Management.

Unverified: museum's ground floor, doors, middle of the east wall, west side south of its opening, leaf-mark positions,
number of legs, heights (about 0.5 m); Facilities Management away from its west entrance, length of the metal wall;
Satellite Utility Plant's north and west sides; warehouse's other three sides and its height (newer than the scan).

Museum follow-up (owner, 2026-12-26): its glass is the old model's slate blue (`304856`), an exception to the dark-windows rule.
The tile `slate` shares the cell of `window` on the landmarks sheet, so no texture is added. Roof: flat in web photo 59, no sag;
the block's south-east wall curves in to the wing and leaves an open notch with low glass (depth and glass height estimated).
(Dashed lines noted between Erik Jonsson's glass panels were seen by a camera inside the building; outside there are none.)

## 2026-12-26: Activity Center Bookstore and the new Student Union

**Name.** Map id w1482479187 is the new Student Union, between Green Hall and McDermott. There is no separate Student Success Center building (owner). In the game it is "New Student Union".
**Bookstore** (`activity_bookstore`): architect's photos of about 2011, confirmed by the owner; heights from the scan. Dark panels, stone corners, dark glass, white sunshades. 1,131 to 2,673 triangles.
**New Student Union** (`student_center`): photo of August 2026 and web photo 64. Arcade on two sides, round columns, striped metal bands, paving. 1,540 to 2,799 triangles.
A trimmed pair (1,985 and 2,129 triangles) was tried; the owner asked not to trim for now.
Unverified: Bookstore north wall, window sizes, east window of the south block, canopy (drawn solid, really louvred); new Union west and north sides, all heights, column spacing, stairs under the arcade and the planted forecourt (not built).

## Photos 71 to 83: Plinth, Union stairs, SSB walk, Safety and Grounds lot, Sciences courtyard, tower (2026-12-27)

Places confirmed by the owner: 72 Safety and Grounds, 79 in front of Parking Structure 3, 81 Sciences courtyard, 83 under
the Student Services walkway, 74/76/77/82 the Plinth (details allowed; canopy and fountain keep their shape). Placed by us:
71 Andromeda Hall, 73 the Bookstore's round tower, 78/80 Sciences Building. 82 and 83 are for comparison only.

- Plinth (`buildPlinth`, `buildPool`, `vine` in `src/world/extras.ts`; layout and collision share `plinthPlaza`): gray granite
  steps, dark water, dark column, L-shaped timber decks, vines on every third post, banners, paving under the whole canopy.
- Union (`union_platform`): a second concrete flight north of the timber steps and the tall wall with the date display (77).
- Student Services: stone ledge under the glass, concrete walk, five tables with fixed chairs.
- Safety and Grounds: window, two doors, three open bays, bollards, pipe, stalls, light mast. The kerb across the lot is cut.
- Bookstore tower: white columns down to the ground and stone blocks. Sciences: raised bed beside the timber canopy. Later the same day the owner had its grasses and two trees removed: it now holds plain lawn.
- TAGER Tower, the lattice mast behind the Physics Building: place from the map, 50 m from the 2018 scan (the map says 89 m).
- Andromeda Hall, Parking Structure 3 and the Sciences walls already agreed with their photos; not changed.

Unverified: deck size and place, which posts have vines or banners, wall height and length at the stairs, table count, door and
bay spacing at Safety and Grounds, the bed's outline, tower width, bracing and aerials.

Measured against the previous commit, both versions in turn, 1920 x 1080 full screen, phone preset: 40.5 to 40.2 fps, draw calls
level except +1 in the Sciences courtyard (its two leafy trees, owner's choice) and +1 east of Parking Structure 3 (the tower),
-1 at the SSB walk; triangles +0 to +4.3 % (most at the Plinth); models 6,182 to 6,207 KB.

## Walled service yards (2026-12-27)

The low brick outlines on the lawns were OSM walls with no mapped height, drawn as 0.6 m seat walls. They are now closed yards
(`YARD_*` in `src/world/sceneEdits.ts`, `yardWall` and `yardGate` in `src/world/campusBuilder.ts`).

- Places: south of Lot T, south of the Housing Storage Warehouse, beside the Physics Building (round the radio tower) and the Physics Annex.
- Finish chosen by the owner from a render: pale stone blocks; tan brick with stone base and cap at Physics; cool blue-gray ribbed metal gates.
- From OSM: wall lines, gate positions, material (stone, brick; concrete at the Annex, drawn as the stone).
- Guesses: 3 m height, concrete floors, base course, caps, pier spacing, gate design. No photo of any of them.
- Gates added where OSM has an opening (owner's request): the three pens' walk-in entrances and the end of the curved wall.
- The yard east of Lot T at (-81, 708): OSM gives 6.1 m and no gate or material. Built at 3 m in stone (owner's choice), gate toward the lot is a guess.

## Lab corner, Village Building 12 and Berkner's south side (2026-12-27)

From the owner's photos 4, 5, 34, 38 to 40 and 63 to 66 (locations answered in the owner's Google Doc) and photo 89.

- **Natural Science and Engineering Research Lab**: curved screen of thin dark metal ribs (`ribs`, sharing a square with `navy`), red stairs, dark lift tower and roof flues at the
  north-west corner; plain panels between four thin window strips on the north side. Triangles 3,222 before, 3,162 after.
- **Building 12**: the stairs climb from the east side, the balconies open to the stair passage, hedges in front. The other
  buildings of its type (3, 7, 8, 9) are unchanged. 1,976 before, 2,392 after.
- **Berkner Hall**: smooth band over all four corner entrances and round the stair cores, three door leaves, metal rooftop
  rooms; on the south side a paved forecourt, planter curb, black stone wall, bins, three trees, and wider steps under the
  bridge. 1,624 before, 1,766 after.

Not verified: the lab's west side (repeats the north), the screen's exact curve and heights (drawn solid, really see-through),
flue positions, daylight color of the screen; that Building 12's photos show its east side; the lengths and places of
Berkner's planter, black wall and trees (the photo shows more trees; three keep the speed); its other three corner entrances.

# UTD EMS Cart Simulator

A browser-based 3D recreation of the University of Texas at Dallas campus, built from OpenStreetMap data, USGS 3DEP elevation and a 1 m canopy height model, in which you drive the University Emergency Medical Response (UEMR) golf cart. You start at University Village Phase 1, Building 11.

Stack: TypeScript, Three.js (rendering), Rapier 3D (physics), Vite (build), CesiumJS (geographic evaluation viewer).

**Play in the browser:** https://sarvin0z.github.io/mapgame/ (rebuilt from `main` by `.github/workflows/pages.yml` on every push).

## Run locally

```bash
npm install
npm run dev
```

Open http://localhost:5173. Press **F1** in the game to see the controls.

| Page | Purpose |
|---|---|
| `index.html` | The driving prototype |
| `viewer.html` | Phase 1 geographic viewer: OSM or Google Photorealistic 3D Tiles, with the project's footprints overlaid |

URL options for the game:

- `?quality=performance|low|medium` picks a detail level (Low, Medium and High in Settings) and fixes the resolution, for measurements. Without it the game picks a level by graphics chip and tunes the resolution once a second to hold 60 fps, then the distance of detailed models. What it settles on is kept for the next visit. If a start crashes the tab, the next one runs a level lower.
- `?aa=0` turns multisample anti-aliasing off, for measurements. It is always on otherwise.
- `?spawn=<building name>` (for example `?spawn=Eugene%20McDermott%20Library`; the default is `11`, University Village Building 11).

## Build and deploy

```bash
npm run build
```

`dist/` is a static site with relative paths, so it can be served from any static host or sub-path.

## Tests

```bash
npm test
```

The unit tests cover the projection's accuracy against WGS84 geodesics, the OSM tag rules, campus landmark placement, geometry winding, chunking, steering geometry, the powertrain model and the graphics presets. Vehicle behaviour in Rapier (acceleration, braking, turning, wall impacts) was checked in the browser; see `docs/ISSUES.md`.

Four more checks run the real game in an installed Edge or Chrome (headless). They need the machine's GPU and take a minute or two each:

| Command | What it checks |
|---|---|
| `npm run test:compare` | 26 fixed views against reference screenshots in `tests/visual/reference/`. Fails when a view's colours drift. Report: `tests/visual/out/compare/report.html`. Run it after any change to materials, lighting or geometry. |
| `npm run test:perf` | Triangles and draw calls per preset, and the worst frame of a scripted 300 m drive, against `tests/visual/budget.json`. |
| `npm run test:smoke` | Plays the game: menu photos, start a response, drive, headlights, preset switching, no errors. |
| `npm run bench` / `npm run bench:drive` | The measurements behind `test:perf`, printed. `bench -- --breakdown` lists what a view draws; `bench:drive -- --slow` lists the slowest frames. |

Frame times from these depend on the machine; triangle and draw-call counts do not.

## Map data pipeline

```bash
npm run fetch-osm        # Overpass API -> data/raw/utd-osm.json (git-ignored)
npm run fetch-rasters    # USGS 3DEP DEM + Meta/WRI canopy heights -> data/raw/ (git-ignored)
npm run process-osm      # -> public/data/campus.json (+ curbs) and data/verification/uncertain-features.json
npm run process-rasters  # -> public/data/terrain.bin/.json and trees.json; previews in data/preview/
npm run build-cart       # Blender 5.2, headless -> public/models/uemr_cart.glb
```

Map data © OpenStreetMap contributors (ODbL). Elevation, and roof heights and plans of the remodelled buildings: USGS 3DEP (public domain). Canopy heights © Meta and World Resources Institute (CC BY 4.0). These credits are shown in the game under Settings, Credits, and must stay there.

During `npm run dev`, the page can POST a PNG to `/__capture?name=x` and it is saved to `data/preview/x.png`. Automated visual checks use this when the browser window is not on screen.

## Layout

```
src/geo/        projection (WGS84 local tangent plane) and OSM tag rules
src/world/      campus data, terrain, chunking, mesh builders, curbs, smoothing, streaming,
                shared 2D helpers (spatial.ts), campus-wide lookups and spawn points (context.ts)
src/physics/    Rapier world and streamed colliders
src/vehicle/    cart config, powertrain, Rapier vehicle, procedural model
src/camera/     chase / driver / free cameras
src/graphics/   environment, quality presets, adaptive quality, destination photos
src/ui/         title screen, HUD, minimap and full map, photo mode, dispatch, settings,
                performance monitor, loading screen
tests/          unit tests; tests/visual/ holds the browser checks above
src/viewer/     Cesium feasibility viewer
blender/        optimize_cart.py: makes the game's cart from the detailed Blender cart
docs/           roadmap, issue tracker, geographic feasibility report, and
                ARCHITECTURE_AUDIT.md (how the game is put together, what was slow, what was done)
```

Coordinates: x is east, z is −north and y is up, all in meters from the origin at 32.9858° N, 96.7503° W.

## Vehicle parameters

All of the cart's parameters are in `src/vehicle/config.ts` (`DEFAULT_CART`). They are estimates for the lifted 2+2 UEMR cart with two crew and gear: 720 kg, center of mass 0.74 m (top-heavy, static stability about 0.69 g), 0–15 mph in about 3 s, 19 mph governed. Replace them with measured values when available.

# Architecture and performance audit

Audited at commit `e4bac98` on 2026-11-27. Target: 60–120 fps at 1080p on an AMD integrated GPU (Radeon 840M class). Reported today: about 40 fps at 1080p with heavy frame drops.

## Status: what has been done since this audit

The audit below is as written. This section records what was then changed, measured the same way (dev build, RTX 3090, default spawn, the whole campus streamed in). Nothing has been measured on the target laptop yet.

| | Before | After |
|---|---|---|
| Triangles per frame, Medium | 1,387,000 | 723,000 |
| Draw calls per frame, Medium | 535 | 454 |
| Triangles / draw calls, Low | 1,024,000 / 371 | 528,000 / 325 |
| Triangles / draw calls, Performance (new preset) | none | 344,000 / 239 |
| Frame time at 8K (pixel-bound), Medium | 12.2 ms | 8.9 ms |
| Lights evaluated per pixel | hemisphere, sun, 2 point, 1 spot | hemisphere, sun (the headlight only while it is on) |
| Worst frame part in a 300 m scripted drive | 186 ms (upload), 161 ms (draw), 23 ms (physics), 16 ms (build) | 5 ms, 15 ms, 6 ms, 13 ms |
| Frames over 16.7 ms in that drive (1,500 frames) | 45 | 7 |

Step 1 (quick wins): done, except that `macroVariation` stayed in the ground shaders (removing it measured as a small gain and changes the look) and the Performance preset keeps the filtered shadows.

Step 2 (ground and trees):

- The ground is now a 4 m grid for drawing, physics and props alike (`GROUND_STEP` in `terrain.ts`), instead of 2 m. Roads, lots and walks are still separate layers cut along it, so they got about three times fewer triangles too. The single-surface ground shader was not built: the coarser grid got most of the triangle saving with no change to the look, but road pixels are still shaded twice.
- Kerbs and gutters only bend where the kerb line or the ground does (242,000 triangles near the start became about 15,000). Ribbons are cut once per quad, round joins as one polygon.
- Distant parked-car and tree-crown stand-ins are one mesh per chunk instead of one per 80 m cell.
- Trees were left as they are (full crowns near, a third of the cards to the detail range, blobs beyond): 17,000 triangles and 12 draw calls at the start. Crossed billboards for the middle distance were not built.
- The budget of 300,000 triangles and 150 draw calls is not met. What is left is mostly one draw call per material per far chunk. The fix is to build far chunks as larger tiles (2 x 2), which needs the streamer to swap a tile for four chunks as the player approaches.

Step 3 (frame drops): the scripted drive (`npm run bench:drive`) showed that building chunks in JavaScript was the smallest of the four causes, so the builder was not moved to a worker or baked offline. What was fixed instead:

- Building-name signs shared one 2048 x 4096 canvas texture that was re-sent to the GPU whole whenever a chunk with a new name was built (about 150 ms each). All names are drawn once at load.
- New chunks are prepared before they are shown: shader programs compile in the background, then meshes are drawn once into a single pixel, a slice per frame (`WorldStreamer.prepare`).
- Building models and every world material are drawn once behind the loading screen, so their textures and shaders are ready and none is compiled for the first time while driving.
- Physics colliders for chunks that are not next to the cart are created a slice per frame.
- Destination photos for the menu are only rendered while the menu is up (each one stalled a frame for about 150 ms when the player had already driven off).
- The baked shadows are re-rendered only when a chunk inside the shadow area changes, not for any chunk within 420 m.
- Still on the main thread: the builder itself (worst step 12 ms on this desktop, perhaps 30 ms on the laptop) and the double build (far level, then full).

Step 4 (structure):

- Done: the duplicated 2D helpers are one module (`world/spatial.ts`); the loading meter, world context and spawn points, and destination photos moved out of `main.ts` (738 lines to about 590); performance and picture checks (`npm run test:perf`, `test:compare`, `test:smoke`); the README matches the code.
- Not done: `main.ts` is still one function that owns the frame loop; the `onBeforeCompile` shader patches are still patches (one more was added for the matte materials' highlight).

## Verdict

The framework is not the problem. Three.js and Rapier can hit the target with this art style. The game is slow for three reasons, in this order:

1. **Every pixel is shaded with a film-grade material.** Nearly all surfaces use Three.js's physically based material with image-based lighting, a filtered shadow lookup, two point lights, a spot light and extra procedural noise. The look is low-poly, but the per-pixel work is that of a photoreal scene, at native resolution with 4× multisampling.
2. **The scene is not low-poly.** A typical view submits 1.3–1.4 million triangles in about 450–540 draw calls. Half of those triangles are flat ground overlays.
3. **The world is generated in the browser, on the main thread, while you drive.** Chunk meshes are built from map data in JavaScript between frames. Single build steps take up to 28 ms on a desktop CPU, which is where the frame drops come from.

A rewrite in another engine would carry all three problems with it. I recommend keeping the stack and changing the content pipeline and the materials. Details are in [Recommendations](#recommendations).

## How this was measured

- Read all of `src/` that touches rendering, streaming, physics and the frame loop.
- Ran the dev build in a browser on an RTX 3090 desktop and instrumented the renderer and streamer.
- Used the project's own iGPU benchmark in `reconstruction/render-performance.md` for Radeon 840M timings.

Counts (draw calls, triangles, materials, lights, chunk build times relative to each other) do not depend on the GPU and are reliable. **I did not run the game on the target laptop**, so every statement about what dominates on the iGPU is inferred from those counts, not timed there. Step 0 of the plan below closes that gap.

## What the code is today

The README is out of date. This is the current structure.

| Area | Files | What it does |
|---|---|---|
| Entry and frame loop | `src/main.ts` (738 lines, one function) | Loads everything, wires every subsystem, owns the `requestAnimationFrame` loop |
| Map data | `public/data/campus.json` (2.0 MB), `terrain.bin` (2.2 MB), `trees.json` | OpenStreetMap features and a 2 m height grid, produced offline by `scripts/` |
| Chunking | `world/chunks.ts`, `world/worldStreamer.ts` | 200 m chunks; builds, shows, hides and disposes them by distance |
| World generation | `world/campusBuilder.ts` (1221 lines), `buildings.ts`, `extras.ts`, `landmarks.ts`, `geometry.ts` | Turns map data into meshes **at runtime**: terrain, draped roads and paths, markings, curbs, procedural buildings, trees, props |
| Building models | `world/buildingModels.ts`, `public/models/buildings/*.glb` (70 files, 7 MB) | Blender-built models with shared texture atlases; already use a cheap material |
| Materials | `CampusMaterials` in `campusBuilder.ts`, `textures.ts`, `pbrTextures.ts`, `graphics/reflections.ts` | About 60 materials, most patched with `onBeforeCompile` shader edits |
| Lighting and sky | `graphics/environment.ts` | Sky shader, sun with one baked 2048² shadow map, hemisphere light, sky reflection probe, fog |
| Quality | `graphics/quality.ts` | Two presets (`low`, `medium`) and an automatic switcher |
| Physics | `physics/physicsWorld.ts`, `vehicle/*` | Rapier at 120 Hz, terrain heightfield, colliders streamed per chunk |
| Gameplay, UI, audio | `gameplay/*`, `ui/*`, `audio/*` | Route challenge, pedestrians, HTML HUD with a canvas minimap, synthesised audio |

Per frame: read input, step physics (fixed 120 Hz), update cart and camera, update the streamer (which may build part of a chunk), upload one pending chunk group to the GPU, re-render the shadow map if needed, render, then update gameplay, HUD and audio.

Docs that no longer match the code:

- README lists `?quality=high`; only `low` and `medium` exist.
- `HANDOFF.md` says the shadow map updates every frame; it is now baked and re-rendered on demand.
- An `EffectComposer` with a bloom pass is built at startup, but bloom is off in both presets, so it never runs.

## Measurements

Medium preset, dev build, RTX 3090, view near the default spawn.

| What | Value |
|---|---|
| Draw calls per frame (main pass) | 448–542 |
| Triangles per frame (main pass) | 1.31–1.39 million |
| …of which ground overlays (roads, lots, paths, plazas) | 681,000 triangles, 101 calls |
| Shadow map re-render | +112 calls, +180,000 triangles in that frame |
| Materials in the scene | 210 |
| Shader programs compiled | 59 at start, 78 after a short drive |
| Lights evaluated per pixel | hemisphere, sun (shadowed), 2 point, 1 spot |
| Multisampling | 4× |
| Depth complexity (surfaces stacked per pixel, no depth test) | 6.0 average; 62% of pixels have 5 or more |
| CPU time to submit a frame | 2.9–3.5 ms on a desktop CPU |
| Physics | 1.0 ms per frame, 3,500 colliders |
| Chunks loaded after a 220 m drive | 100 (96 visible) |
| GPU geometries alive | 1,474 |
| JS heap | 771 MB (dev build, which keeps vertex arrays) |
| JS bundle | 5.25 MB (1.93 MB gzipped), one file |

Streaming, over a 25 s simulated drive of 220 m:

| What | Value |
|---|---|
| Longest single chunk-build step | 28 ms (stage `curbs`) |
| Other steps over 8 ms | `batch` 14 ms, `ground` 11 ms |
| Streamer time per frame | median 0.2 ms, 95th percentile 4.8 ms, max 14.6 ms |
| GPU upload of one chunk group | max 20.5 ms |
| Shadow re-renders | 5 (one every 43 m) |

The project's own iGPU benchmark gives 10–17 ms render time per frame at the **low** preset in a 1280×800 window, with shadows cached and streaming and physics excluded. Low renders at 0.8× scale, so that is about 0.66 megapixels. Native 1080p is 2.07 megapixels, about three times as many.

## Findings

### 1. Per-pixel cost is far too high for the art style (largest cost on the iGPU, inferred)

- **Physically based materials everywhere.** Ground, roads, trees, props and procedural buildings all use `MeshStandardMaterial`. Each pixel pays for a specular lighting model, two lookups into the sky reflection probe, a filtered shadow lookup, fog and filmic tone mapping. Almost all of these surfaces are matte, where none of that is visible.
- **Lights that cost every pixel.** The cart's two point lights and its headlight spot are always in the scene. Three.js compiles a lighting loop for them into every lit material, so the whole screen pays for the cart's beacons.
- **Extra shader work on the biggest surfaces.** `macroVariation` adds a second texture sample and eight hash-noise evaluations per pixel to terrain, grass, roads, lots and paths, which together cover most of the screen.
- **The ground is drawn in stacked layers.** Terrain is drawn first with the full material, then roads, lots and paths are drawn on top with depth writing off, then markings and shadow decals. A road pixel is fully shaded two to three times.
- **Tree crowns are stacks of alpha-tested cards.** A full crown is 180–380 overlapping double-sided cards; a tree filling part of the screen shades the same pixels many times.
- **The building models already show the fix.** `buildingModels.ts` swaps atlas facades to `MeshLambertMaterial`, and `render-performance.md` records that this took the mall view from 27.1 ms to 16.7 ms on the iGPU. The rest of the scene never got the same treatment.

### 2. Resolution and quality policy

- **Medium renders above the window size.** `pixelRatioCap: 1.25` means a 1080p laptop at the usual 125% display scaling renders at full native 1080p; low renders at 0.8×.
- **4× multisampling is always on** (`antialias: true`), which on an integrated GPU raises memory bandwidth for every pixel, and tree leaves use alpha-to-coverage on top.
- **Only two presets, and both keep 2048² filtered shadows.** There is no setting that removes the expensive parts.
- **The automatic switcher can oscillate.** It steps down after 3 s below 45 fps and back up after 20 s above 58 fps. Each switch resizes the canvas and forces a shadow re-render, which is itself a visible hitch.
- **Unused post-processing buffers.** The composer allocates full-resolution half-float multisampled targets and a bloom mip chain that are never rendered. On an iGPU that memory comes out of system RAM.

### 3. Too much geometry

- **Near terrain is a 2 m grid:** 20,000 triangles per chunk, for ground that is mostly flat.
- **Ground overlays are cut along that same 2 m grid** so they sit on the terrain. That is why roads and lots are 681,000 triangles.
- **View distance is 1,000 m on medium**, so nearly the whole campus is loaded and drawn (96 of 100 chunks visible).
- **Draw calls are per chunk, per material, per level of detail.** 450–540 calls costs about 3 ms of CPU on a desktop. A low-power laptop CPU is typically two to three times slower per thread, so submission alone may take most of an 8.3 ms (120 fps) frame.

### 4. Frame drops: world generation on the main thread

- **Chunks are built in JavaScript during play.** `buildChunkSteps` is a generator the streamer runs for about 2 ms per frame, but it can only pause at `yield` points, and several stages do not yield often enough. One step took 28 ms on a desktop CPU; expect 60 ms or more on the laptop, which is several dropped frames.
- **Chunks are built twice.** A chunk is first built at the "far" level and then rebuilt from scratch at full detail as you approach.
- **Uploads stall the GPU.** `uploadNext` pushes one chunk group per frame; the worst case measured was 20.5 ms.
- **The shadow map is re-rendered in one frame** every 43 m of travel and whenever a nearby chunk changes: 112 extra draw calls and 180,000 triangles in that frame.
- **New shader programs compile during play** (59 at start, 78 after a short drive). Each first use can stall a frame.

### 5. Smaller per-frame costs

- The minimap redraws every frame by drawing the whole pre-rendered campus image, rotated, onto a 2D canvas. On an iGPU the 2D canvas competes with the game for the same GPU.
- The HUD writes text and attributes to the DOM every frame even when values have not changed.
- Physics is fine: 1 ms per frame.

### 6. Maintainability

- `main.ts` is one 738-line function that owns loading, wiring, the frame loop, collision feedback and screenshot rendering.
- `campusBuilder.ts` mixes material definitions, shader patches, shared geometry and the whole chunk builder in 1,221 lines.
- Shader changes are string replacements inside Three.js's built-in shaders (`onBeforeCompile`), some chained on top of each other. These break silently when Three.js is upgraded and produce many program variants.
- Point-in-polygon and distance-to-polyline are re-implemented in at least six files.
- Tests cover geometry, projection and vehicle maths. Nothing guards performance, so regressions are only found by eye.

## Recommendations

### Keep Three.js and Rapier; do not port

- The costs above come from content and materials, not from the renderer. Unity, Godot or Unreal web exports add a large WebAssembly runtime and are generally weaker on integrated GPUs in a browser.
- The map pipeline, physics, vehicle model, gameplay, UI and audio are sound and represent most of the work. They can stay as they are.
- What should be rewritten is the rendering side: materials, ground, trees, and where chunk geometry gets built.

### Step 0: measure on the laptop (an hour)

Run the production build on the target machine with the performance overlay open (press P or F3) and try, one at a time: `?quality=low`, a half-size browser window, and shadows off. If frame rate scales with window size, the GPU's pixel work is the limit (finding 1 and 2). If it does not, the CPU is (finding 3 and 4). This decides the order of the steps below.

### Step 1: quick wins, no restructuring (a day or two)

1. Replace `MeshStandardMaterial` with `MeshLambertMaterial` for everything matte: terrain, ground layers, bark, leaves, concrete, curbs, roofs, procedural facades. Keep the physically based material only for water, car paint and the few glossy glass panes.
2. Take the cart's point and spot lights out of the scene lighting. Show the beacons with emissive materials and an additive glow on the ground; keep a real headlight only at night.
3. Remove `macroVariation` from the shaders and bake that variation into the ground textures.
4. Cap render scale at 1.0, turn multisampling off on integrated GPUs (or use a cheap post-process anti-aliasing pass), and add a real "performance" preset: 1024² shadows with a single-tap filter, 500 m view distance, 0.75 render scale.
5. Delete the unused composer and bloom pass.
6. Make the quality switcher one-way within a session (step down only), so it cannot oscillate.
7. Redraw the minimap at 10–15 Hz and only write HUD values when they change.

Expected result: a large cut in GPU time per frame. I would expect this alone to move the laptop from 40 fps toward 60, but that is an estimate until step 0 is done.

### Step 2: fix the ground and trees (about a week)

1. **One ground surface.** Stop drawing roads, lots and paths as separate overlay meshes. Rasterise them offline into a per-chunk surface-type texture (or vertex colours) and draw the terrain once with a small custom shader that picks asphalt, paving or grass from it. This removes about half the scene's triangles and the stacked shading.
2. **Simplify the terrain mesh.** Keep the 2 m height data for physics, but render a decimated mesh (flat areas need few triangles), or an 8 m grid with a normal map.
3. **Cheaper trees.** Near trees with far fewer, larger cards; mid-distance trees as two or three crossed billboards; far trees as the existing blobs.
4. Target budget for the iGPU: under 300,000 triangles and under 150 draw calls per frame.

### Step 3: move world generation out of the frame loop (one to two weeks)

Preferred: **bake chunks offline.** The repo already has Node scripts that process the map data and Blender scripts that export models. Add a build step that runs the chunk builder in Node and writes each chunk as a compressed binary mesh file (GLB with meshopt, or raw buffers). At runtime the game only downloads, decodes in a worker, and uploads. This removes the build hitches, the double build, most of `campusBuilder.ts` from the shipped bundle, and most of the JS heap.

Alternative, less work: keep runtime generation but run it in a Web Worker and transfer finished vertex buffers to the main thread. The builder mostly depends on map data and the height grid, so it can move without Three.js scene objects.

Either way:

- Upload buffers in small slices per frame instead of one chunk group at a time.
- Compile every shader program behind the loading screen (with far fewer materials after step 1, this is a short list).
- Spread the shadow re-render: bake a larger area less often, or skip it entirely on the performance preset and rely on the existing ground decals.

### Step 4: structure, while the above is in progress

- Split `main.ts` into loading, a `Game` object that owns the frame loop, and separate systems for quality, collision feedback and screenshots.
- Replace the `onBeforeCompile` patches with three or four small hand-written shaders (ground, foliage, facade, glass). Fewer variants, and upgrades stop being risky.
- Put the shared 2D geometry helpers in one module.
- Add a performance test that loads fixed camera views and fails when draw calls or triangles exceed the budget. The dev harness (`window.__h.profile`) already does most of this.
- Update the README from the table in this document.

### What to expect

60 fps at native 1080p on the Radeon 840M is a realistic target after steps 1 and 2. 120 fps at native 1080p is a stretch for that GPU with real-time shadows; plan on reaching it with the performance preset at reduced render scale. Step 3 is what removes the frame drops, independent of average frame rate.

## Not checked

- No timing on the target laptop (see step 0).
- Night mode, the phone layout and the `viewer.html` page.
- Production-build memory use; the 771 MB heap figure is from the dev build, which deliberately keeps vertex arrays.
- Blender scripts and the offline data scripts, beyond confirming what they produce.

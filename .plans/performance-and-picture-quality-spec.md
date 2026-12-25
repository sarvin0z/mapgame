# Performance and Picture Quality: Spec

Date: 2026-12-24
Status: Draft from interview, ready for review
Reference: [Abyssal Garden](https://github.com/Noniv/abyssal-garden) (MIT licence; keep its copyright notice if code is copied)

Items marked **[default]** were not decided in the interview. They are proposals to confirm or change.

---

## 1. Problem

Reported by the owner:

1. Edges are heavily jagged (stair-stepped shape edges).
2. The game always feels a bit slow.
3. Loading is long.
4. Steering feels laggy.

## 2. Decisions

| Topic | Decision |
|---|---|
| Weakest device | Mid-range phone, roughly a 3-4 year old iPhone or Galaxy A5x |
| Frame rate | 60 fps, including phones. Lower the resolution as the phone heats up |
| What gives first | Sharpness to about half the pixels, then draw distance, then sharpness again |
| Edges | Anti-aliasing is always on. Resolution drops to pay for it |
| Steering | Chase camera follows turns about twice as fast. Cart physics unchanged |
| Loading | Shorter, but everything is still prepared before play |
| Settings | Auto by default, plus a Low / Medium / High detail level |
| Textures | Generate asphalt, lawn and pavers in code. Keep smaller photos for brick, bark and leaves |
| Visual extras | Richer sunset haze and fine surface detail |
| Download | Under 9 MB gzipped for the full build |
| Order | Edges, speed and camera first |

### Not in scope

- A WebGPU renderer. Stay on Three.js and WebGL. Measured cost here is mostly pixels, which a new API does not remove.
- Light shafts and bloom.
- Rebuilding buildings from code. The Blender models stay.
- Changes to cart handling or Route Challenge scoring.

## 3. Measurements

Taken 2026-12-24 on the development laptop (Intel UHD Graphics), headless Edge, with uncommitted `campus-remodel` changes present. Phone figures use an emulated phone screen on this laptop's GPU. **No real phone was measured.**

### Frame time, Low preset, start view

| Canvas | No anti-aliasing | 4x MSAA |
|---|---|---|
| 64x36 | 8.3 ms | 10.0 ms |
| 640x360 | 9.1-10.5 ms | 12.6-13.1 ms |
| 854x480 | 13.0 ms | 17.5 ms |
| 1280x720 | 19.3 ms | 23.3 ms |
| 1920x1080 | 28.5-32.7 ms | 37.8-39.1 ms |

- About 8 ms does not depend on resolution. The rest is roughly 10-12 ms per million pixels.
- 60 fps allows 16.7 ms: about 0.7 million pixels without MSAA and a little over 0.4 million with it. **Smooth edges at 60 fps on this laptop therefore need the fixed cost to fall too (section 4.3).**
- Removing normal maps or the sky at 1080p changed little (within run-to-run variation).
- At a fixed 1080p, Performance (343k triangles) was not measurably faster than Low (508k). Fewer triangles alone will not fix the frame rate here.

### Other

| Item | Today |
|---|---|
| Phone canvas on Low | 717x331 for a 2532x1170 screen |
| Load time, dev server | 17 s laptop size, 21 s phone size; 6-13 s of it compiling and warming graphics |
| Shader programs | about 145 |
| Texture memory | about 400 MB (estimate from allocation calls) |
| Build | 21.9 MB raw, 12.9 MB gzipped |

## 4. Step 1: edges, speed, camera

### 4.1 Anti-aliasing always on

Cause: `src/main.ts` turns `antialias` off for every GPU that `isIntegratedGpu` matches, which includes phones. The presets also draw at or below one canvas pixel per CSS pixel.

- Request `antialias: true` on all devices. Keep `?aa=0` for testing.
- This also makes `alphaToCoverage` on leaves effective.
- Compare against one post-process alternative (FXAA or SMAA) on the laptop and a real phone. Use the cheaper one only if railings, poles and roof lines look as smooth **while moving**.

### 4.2 Automatic resolution

Replaces the one-way preset stepping in `AdaptiveQuality` (`src/graphics/quality.ts`). Model: `frame()` in the visualizer's `source/src/main.js`.

- Track a **pixel budget**, not a pixel ratio, so all screens behave alike.
- Re-evaluate about once a second. Skip the first moments after a change, menus, hidden tabs and chunk-heavy frames.
- **With GPU timing** (`EXT_disjoint_timer_query_webgl2`): aim for 11.7 ms and leave 9.8-13.6 ms alone, as the visualizer does.
- **Without it:** require two slow periods before lowering. When steady at the display rate, try 17% more pixels occasionally, and double the wait after each failed try, up to 60 s. This prevents the swinging that led to today's down-only rule.
- **Do not lower pixels when CPU time is the bottleneck.** Use the existing `frameMs` figure.
- Keep today's exception for displays capped at 30 Hz.
- Order when slow: pixels to half of maximum, then distance scale 1.0 to 0.4, then pixels to the floor. Reverse when fast.
- The distance scale affects trees, cars, near and detail distances. Change `viewDistance` rarely and with hysteresis, because it rebuilds chunks.
- Never change shadow size or extent automatically.
- **Resize immediately before `renderer.render` in the same frame.** Today `applyQuality` resizes after drawing, which is the likely cause of the black frame noted in the code.
- Interface text is HTML and stays sharp at any resolution.

| Limit **[default]** | Phone | Computer |
|---|---|---|
| Start | 0.6 MP | 0.9 MP |
| Floor | 0.25 MP | 0.5 MP |
| Ceiling | the lower of native and 2 MP | the lower of native and 2560x1440 |

### 4.3 Lower the fixed cost

Goal: 8 ms down to 5 ms on the laptop. Draw calls are the first suspect; profile before building.

- Merge far chunks into 2x2 tiles. `docs/ARCHITECTURE_AUDIT.md` names one draw call per material per far chunk as the main remainder.
- Merge materials that differ only by colour, using vertex colours. This also shortens loading.
- Targets, from `tests/visual/budget.json`: 300k triangles and 150 draw calls on integrated GPUs.

### 4.4 Camera and steering

- In `src/camera/cameraRig.ts`, raise the yaw follow rate from 4 to 8 (about 250 ms to 125 ms). Position follow stays at 10.
- Leave `steerRateRadS`, the touch dead zone and the stick curve alone.
- Reduced motion keeps the slower rate **[default]**.

### 4.5 Settings and memory

- Settings shows **Detail: Auto / Low / Medium / High**. Detail controls scenery and texture size; automatic resolution runs at every level.
- Save the detail level, pixel budget and distance scale in `localStorage`, and start there next time.
- Set a "loading" flag before the world is built and clear it after 15 s of play, or when the page is left normally. If it is still set at the next start, begin one level lower.
- On `webglcontextlost`, reload one level lower. On Low, show a message instead of looping.

### 4.6 Status (2026-12-24)

Built: 4.1, 4.2, 4.4 and 4.5. 4.3 was measured and replaced (see "Fixed cost" below). Not tested on a real phone.

- **Physics:** Rapier rescanned every collider after each step for soft bodies the game does not have, about 4 ms a frame on the laptop. Skipped in `physicsWorld.ts`; a scripted run gave identical positions.
- **Smoothing method:** a separate multisampled buffer cost the same as the canvas's own, so the canvas's own is used. FXAA was not validly measured.
- **Trees** keep their detailed crowns to at least 50 m at every setting, because the dotted cross-fade shows closer than that.
- **Auto drops one detail level for the visit** when resolution and distance are both used up and frames are still late.
- **Fixed cost (4.3):** merging far chunks into 400 m tiles was prototyped and dropped. It removed 5-19 of 191-237 draw calls and 0.2-0.4 ms of processor time, with no GPU gain, because larger pieces draw more scenery outside the view. Built instead: walls, roofs, trees, cars and the cart are drawn before the ground (`LAYER.tall`), so hidden ground is not shaded. GPU time at the start view fell from 16.4 to 12.4 ms.
- **Real full screen (2026-12-25):** headless runs flatter the frame rate. In a real 1920x1080 Chrome window on the laptop's display, two runs each, same 638 m route: original 39 and 42 fps (1.17M pixels, no smoothing); now 49 and 52 fps (about 0.5M pixels, smooth edges) on the Intel chip; now 54 and 54 fps (1.3-1.5M pixels, higher detail) on the laptop's NVIDIA MX230. **Judge speed in a real full-screen window from now on.**
- **60 fps is not met on the Intel chip.** At the 500k pixel floor its GPU still takes 12-14 ms a frame and scripts take about 12 ms (21 ms in the slowest 5%), so there is no room for more pixels. Both have to fall.
- **Windows laptops with two graphics chips:** Chrome used the Intel one although the game asks for `high-performance`. The player has to choose the other in Windows' graphics settings.
- **Detail names:** Low, Medium and High in Settings are `performance`, `low` and `medium` in code and in `?quality=`.

## 5. Step 2: loading and download

| Change | Gzipped saving (measured) |
|---|---|
| Rapier as a separate `.wasm`, not base64 in the script (`rapier3d` in place of `rapier3d-compat`) | 0.43 MB |
| Terrain stored at the 4 m spacing in use, delta-encoded | 0.89 MB |
| Asphalt, lawn and pavers generated in code | 1.53 MB |
| Brick, bark and leaf photos re-encoded at WebP quality 75, same size | 0.52 MB |
| Three largest building atlases re-encoded at quality 75, same size | 0.89 MB |
| Drop the second copy of the Draco decoder from the build | 0.32 MB |
| **Expected total** | **about 8.3 MB, from 12.9 MB** |

- The Draco saving shrinks the build, not what a visitor downloads; the game fetches only one copy.
- Re-encode from the originals, not from the current WebP files, where originals exist. Check atlases side by side for blocking.
- Terrain edits in `sceneEdits.ts` are applied to the 2 m grid. Bake them in **before** resampling, and assert that heights match the current game.
- Host is GitHub Pages. Check whether it compresses `.bin` and `.glb`; if not, pre-compress and unpack with `DecompressionStream`.

Load time:

- Cut shader programs from about 145 to 60 or fewer. This is the main lever on the 6-13 s stage.
- Draw generated textures on the GPU in one pass each, as the visualizer does, instead of pixel loops on the CPU.
- Use 512 px roughness and normal maps on Low and Medium. Goal: under 200 MB of textures on phones.
- Keep the full warm-up before the title screen. No new freezes are acceptable.

## 6. Step 3: picture quality

Start only once step 1 meets its targets.

- **Sunset haze:** replace the flat fog colour with one that warms toward the sun and thickens near the ground. Add it in the shared fog shader so every material gets it. It must match the sky at the horizon.
- **Fine surface detail:** one tileable 512 px code-made texture (slope, height, mottling) shared by asphalt, concrete, pavers and grass. Fade it out by about 40 m to avoid shimmer. Off on Low.
- Each effect may cost at most 1 ms at 720p on the laptop. Otherwise it is High only.

## 7. Done when

| Check | Target |
|---|---|
| Real mid-range phone, 10 minutes of driving | 60 fps typical; 95% of frames under 20 ms |
| Development laptop, 60 s drive | 60 fps typical with smooth edges |
| Edges | No visible stair-steps on roofs, poles or railings in a moving capture |
| Resolution changes | No black frame, no visible pumping |
| Load to title, laptop, production build | Half of the measured baseline |
| Gzipped build | Under 9 MB, checked in the deploy workflow |
| Worst frame while streaming | No worse than `budget.json` today |
| Route Challenge | Same physics results for the same recorded inputs |

Run `npm test`, `npm run test:perf` and `npm run test:compare` for every step.

## 8. Risks

- **Smooth edges and 60 fps may conflict on this laptop** until 4.3 lands. Expect a softer picture in between.
- **iPhones may not provide GPU timing**, so the fallback path needs its own test on a real iPhone.
- **Generated lawn and asphalt may look worse than the photos.** Compare in game and keep a small photo if so.
- **Merging materials touches the current campus remodel.** Commit or merge that work first.

## 9. Open questions

1. Which real phone will be used for testing?
2. Can the original, uncompressed photos and atlases still be regenerated?

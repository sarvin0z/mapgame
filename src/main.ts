import * as THREE from 'three';
import { boostAll, boostTree, boostReflections } from './graphics/reflections.ts';
import { loadCampus } from './world/campusData.ts';
import { partition, ensureChunks } from './world/chunks.ts';
import { CampusMaterials, foliageTime } from './world/campusBuilder.ts';
import { Terrain } from './world/terrain.ts';
import { loadCartModel } from './vehicle/cartModel.ts';
import { loadCars } from './world/cars.ts';
import { loadBuildingModels, loadBuildingSolids, groundWalls, slugOf } from './world/buildingModels.ts';
import { loadPhotos } from './world/photos.ts';
import { loadGrounds } from './world/grounds.ts';
import { parkedCars, plinthSteel } from './world/extras.ts';
import { buildLandmarks, prepareNameSigns } from './world/landmarks.ts';
import { buildWorldContext, cleanChunks, findSpawn } from './world/context.ts';
import { destinationPhotos } from './graphics/destinationPhoto.ts';
import { loader, loading, setLoading } from './ui/loader.ts';
import { TravelScreen } from './ui/travelScreen.ts';
import { distToPolyline as distToLine } from './world/spatial.ts';
import { WorldStreamer } from './world/worldStreamer.ts';
import type { Pt } from './world/campusData.ts';
import { initRapier, PhysicsWorld } from './physics/physicsWorld.ts';
import { GolfCart } from './vehicle/golfCart.ts';
import { DEFAULT_CART } from './vehicle/config.ts';
import { Input } from './input.ts';
import { CameraRig, type CameraMode } from './camera/cameraRig.ts';
import { Environment, type TimeOfDay } from './graphics/environment.ts';
import { nightUniform } from './world/occlusion.ts';
import { PRESETS, ORDER, LEVEL_LABELS, isIntegratedGpu, gpuName, type QualityName } from './graphics/quality.ts';
import { AutoResolution, GpuTimer, pixelRatioFor, resolutionLimits } from './graphics/autoResolution.ts';
import { chosenLevel, lastLoadCrashed, markLoading, recall, remember, stepDown } from './graphics/remembered.ts';
import { Hud } from './ui/hud.ts';
import { Menus } from './ui/menus.ts';
import { TitleScreen } from './ui/titleScreen.ts';
import { FullMap } from './ui/fullMap.ts';
import { PhotoMode } from './ui/photoMode.ts';
import { RouteChallenge } from './gameplay/routeChallenge.ts';
import { Pedestrians } from './gameplay/pedestrians.ts';
import { Siren, Horn } from './audio/siren.ts';
import { CartAudio } from './audio/cartAudio.ts';
import { cue } from './audio/sfx.ts';
import { unlockAudio, duckVehicle, muteVehicle, volumes, setVolumes } from './audio/mixer.ts';
import { TouchControls, bindSoundSettings } from './ui/touchControls.ts';
import { unproject } from './geo/projection.ts';

async function main() {
  loader.set(2, 50, 'Loading campus map data…');
  // Each download that lands moves the bar (seven files and modules, about half the load).
  let got = 0;
  const track = <T,>(p: Promise<T>) => p.then(v => { got++; loader.set(4 + got * 6.5, 50); return v; });
  const T_LOAD = { start: performance.now(), fetched: 0 };
  let bakedVersion = -1;
  /** Called once the game is running: clears the mark of a start in progress a little later. */
  let loadSurvived = () => {};
  /** True while the dev comment tool (3D-Agentation-Editor) is in marking mode. */
  let marking = false;
  const params = new URLSearchParams(location.search);
  const [data, terrain, R, cartModel, cars, models] = await Promise.all([track(loadCampus()), track(Terrain.load()), track(initRapier()), track(loadCartModel()), track(loadCars().catch(() => [])), track((() => { const photos = Promise.all([loadPhotos(), loadGrounds().catch(e => console.warn('grounds models missing', e))]); return loadBuildingModels(undefined, photos); })())]);
  const solids = await track(loadBuildingSolids());
  T_LOAD.fetched = performance.now();
  loader.set(52, 66, 'Building campus…');
  await loader.paint();
  const chunks = partition(data);
  const tm = terrain.meta;
  ensureChunks(chunks, tm.x0, tm.y0, tm.x0 + (tm.nx - 1) * tm.step, tm.y0 + (tm.ny - 1) * tm.step);
  const ctx = buildWorldContext(data, terrain, models, cars);
  ctx.modelWalls = b => {
    const slug = b.name && slugOf(b.modelName ?? b.name);
    const walls = slug && models.has(slug) && solids[slug] ? groundWalls(solids[slug]) : [];
    return walls.length ? walls : undefined;
  };
  cleanChunks(chunks, data, ctx);

  // Reversed-Z depth (float depth, near plane at 1) removes the z-fighting ("flicker") between
  // nearly coplanar facade layers at a distance. Without EXT_clip_control, fall back to log depth.
  // Multisampling (smooth edges) is always on: the automatic resolution pays for it. It is fixed
  // when the context is created; ?aa=0 turns it off for measurements.
  const integrated = isIntegratedGpu(gpuName());
  const phone = /Android|iPhone|iPad|iPod/.test(navigator.userAgent) || (matchMedia('(pointer: coarse)').matches && !matchMedia('(any-pointer: fine)').matches);
  const antialias = params.get('aa') !== '0';
  let renderer = new THREE.WebGLRenderer({ antialias, powerPreference: 'high-performance', reversedDepthBuffer: true });
  if (!renderer.capabilities.reversedDepthBuffer) {
    renderer.dispose();
    renderer = new THREE.WebGLRenderer({ antialias, powerPreference: 'high-performance', logarithmicDepthBuffer: true });
  }
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.info.autoReset = false; // reset once per frame in the frame loop
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.95;
  document.getElementById('app')!.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(65, innerWidth / innerHeight, 0.15, 6000);
  const mats = new CampusMaterials();
  const env = new Environment(scene, renderer, mats, terrain);
  prepareNameSigns(data.buildings, mats);
  // Sky reflections on glass, glossy facades, paint and water (see reflections.ts).
  boostReflections(mats.carBody, 3);
  boostReflections(mats.carBodyFar, 3);
  boostReflections(mats.layers.water, 0.7); // dark ponds and pools, not a mirror of the bright horizon
  boostAll(mats);
  // Not the cart: its clear polycarbonate windshield, boosted, flashed white across the open cabin as the cart moved.
  for (const m of models.values()) boostTree(m);

  // Detail level: from the URL (which also fixes the resolution, for measurements), else chosen
  // in Settings, else what this device ended up on last time, else by its graphics chip. A start
  // that took the tab down is tried again one level lower.
  const store: Storage | null = (() => { try { return localStorage; } catch { return null; } })();
  const fixed = params.has('quality');
  const deviceLevel: QualityName = integrated || phone ? 'low' : 'medium';
  const startLevel = () => (store && (chosenLevel(store) ?? recall(store).level)) ?? deviceLevel;
  if (store && !fixed && lastLoadCrashed(store)) stepDown(store, startLevel());
  /** What Auto uses on this device: lower than `deviceLevel` once that has crashed. */
  const autoLevel: QualityName = (store && recall(store).level) ?? deviceLevel;
  let quality: QualityName = fixed ? params.get('quality') as QualityName : startLevel();
  if (!ORDER.includes(quality)) quality = 'medium';
  // Pixels, and the distance of detailed models, tuned once a second for 60 fps.
  const remembered = store && !fixed ? recall(store) : {};
  const limits = () => resolutionLimits(innerWidth, innerHeight, devicePixelRatio, phone);
  const auto = new AutoResolution(remembered.pixels ?? (phone ? 600_000 : integrated ? 900_000 : innerWidth * innerHeight), remembered.detail ?? 1, limits());
  auto.enabled = !fixed;
  const gpuTimer = new GpuTimer(renderer.getContext() as WebGL2RenderingContext);
  /** Sizes the canvas for the automatic resolution. That clears it, so only ever just before drawing. */
  const applyResolution = () => {
    const pr = fixed ? Math.min(devicePixelRatio, 1) : pixelRatioFor(auto.pixels, innerWidth, innerHeight, devicePixelRatio);
    if (Math.abs(renderer.getPixelRatio() - pr) > 0.005) renderer.setPixelRatio(pr);
  };
  applyResolution();
  if (store && !fixed) {
    // Marked until the game has run for a while. Leaving, or switching away (when a phone may
    // close the tab to free memory), is not a crash.
    let surviving = true;
    markLoading(store, true);
    addEventListener('pagehide', () => markLoading(store, false));
    document.addEventListener('visibilitychange', () => { if (surviving) markLoading(store, !document.hidden); });
    loadSurvived = () => setTimeout(() => { surviving = false; markLoading(store, false); }, 15_000);
  }
  // The graphics driver gave up (usually out of memory): start again one level lower.
  renderer.domElement.addEventListener('webglcontextlost', () => {
    const reload = () => location.reload();
    // Phones also take the graphics away from pages in the background: nothing is wrong then.
    if (document.hidden) { document.addEventListener('visibilitychange', reload, { once: true }); return; }
    if (store && !fixed && stepDown(store, quality)) { markLoading(store, false); reload(); return; }
    const note = document.createElement('p');
    note.id = 'graphics-lost';
    note.textContent = 'The graphics stopped working. Reload the page to try again.';
    document.body.appendChild(note);
  });

  const streamer = new WorldStreamer(chunks, mats, ctx, { viewDistance: PRESETS[quality].viewDistance, detailDistance: PRESETS[quality].detailDistance, nearDistance: PRESETS[quality].nearDistance, treeFullDistance: PRESETS[quality].treeFullDistance, carFullDistance: PRESETS[quality].carFullDistance });
  scene.add(streamer.root);

  const physics = new PhysicsWorld(R, chunks, terrain);
  physics.modelSolids = b => (b.name && models.has(slugOf(b.modelName ?? b.name)) ? solids[slugOf(b.modelName ?? b.name)] : undefined);
  physics.accessSolids = b => {
    const slug = b.name && slugOf(b.modelName ?? b.name) + '_access';
    return slug && models.has(slug) ? solids[slug] : undefined;
  };
  // Parked cars are solid: a box per car, lower body plus cabin height.
  physics.extraBoxes = c => [
    ...parkedCars(c, ctx).map(pc => ({
      x: pc.x, y: terrain.heightAt(pc.x, pc.y) + pc.height / 2 + 0.05, z: -pc.y,
      hx: pc.width / 2, hy: pc.height / 2, hz: pc.length / 2, yaw: pc.heading,
    })),
    // Landmark stairs and terraces (geometry discarded; only their solids are kept).
    ...(c.buildings.some(b => b.name === 'Student Union' || b.name === 'Comets LANding')
      ? buildLandmarks(c, ctx, mats, { base: new THREE.Group(), detail: new THREE.Group(), near: new THREE.Group() }, data.buildings, false).map(sb => ({ ...sb, yaw: sb.yaw }))
      : []),
  ];
  // Deployment points: the UEMR apartment (UV Building 11) or Safety and Grounds.
  const starts = { uv11: findSpawn(data, terrain, params.get('spawn') ?? '11'), sg: findSpawn(data, terrain, 'Safety and Grounds') };
  const spawn = { ...starts.uv11 };
  const cart = new GolfCart(R, physics.world, DEFAULT_CART, cartModel, spawn.pos, spawn.heading, (x, z) => terrain.heightAt(x, -z));
  scene.add(cart.model.root);
  physics.stream(spawn.pos.x, spawn.pos.z);

  const input = new Input(renderer.domElement);
  const rig = new CameraRig(camera, input, (x, z) => terrain.heightAt(x, -z));
  // Chase-camera occlusion against the physics colliders (buildings, walls, parked cars), not the cart.
  const camRay = new R.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: 1 });
  rig.obstruct = (a, b) => {
    const d = b.clone().sub(a), len = d.length();
    if (len < 0.01) return null;
    d.divideScalar(len);
    camRay.origin = { x: a.x, y: a.y, z: a.z }; camRay.dir = { x: d.x, y: d.y, z: d.z };
    const hit = physics.world.castRay(camRay, len, true, undefined, undefined, undefined, cart.body);
    return hit ? hit.timeOfImpact : null;
  };
  const hud = new Hud(data);
  const cameraSelect = document.getElementById('camera-select') as HTMLSelectElement;
  const siren = new Siren();
  const horn = new Horn();
  const cartAudio = new CartAudio();
  unlockAudio();

  // Route Challenge (gameplay layer): network-following runs from the UEMR apartment.
  const startPt: Pt = [spawn.pos.x, -spawn.pos.z];
  const onNetwork = (p: Pt) => ctx.onRoad(p, 1.0) || ctx.onPath(p, 1.0) || ctx.inParking(p) || ctx.inPlaza(p);
  // Traffic controls scored in runs: signed stop points (not those inside lots) and mapped bumps.
  const rc = new RouteChallenge(data, startPt, onNetwork, data.stops.filter(s => !ctx.inParking(s.p)), data.bumps);
  const peds = new Pedestrians(data, terrain);
  scene.add(peds.group);
  // Moving actors stay out of the baked sun-shadow map (their contact shadows ground them).
  const noCast = (root: THREE.Object3D) => root.traverse(o => { o.castShadow = false; });
  noCast(cart.model.root);
  noCast(peds.group);
  peds.group.addEventListener('childadded', e => noCast((e as unknown as { child: THREE.Object3D }).child));
  const beacon = makeBeacon();
  scene.add(beacon);
  let menuOpen = true;
  /** Set by measurement scripts (through __sim.paused): the frame loop and background jobs stand still. */
  let paused = false;
  let shownResult = false;
  /** Destination the beacon and map overlay were last set up for (changes at each stop of a gauntlet). */
  let legDest: typeof rc.dest = null;
  /** Collision detection: the cart's horizontal velocity last frame and a cooldown. */
  const lastVel = new THREE.Vector3(), lastPos = new THREE.Vector3();
  let bumpCooldown = 0;
  let settingsRestored = false;
  const travel = new TravelScreen();
  /**
   * Moves the cart with `place`. Where the campus around (x, z) is not built yet, a loading
   * screen covers the move and stays until it is.
   */
  function jump(label: string, x: number, z: number, place: () => void) {
    const reach = Math.min(streamer.settings.detailDistance, 250);
    travel.go(label, () => streamer.missing(x, -z, reach) + (physics.busy ? 1 : 0), place);
    if (travel.active) muteVehicle(true);
  }
  /** The chosen deploy point. */
  const deploy = () => starts[menus.startKey as keyof typeof starts] ?? starts.uv11;
  /** The room a teleported cart needs: itself, and a few metres ahead to drive off into. */
  const cartRoom = new R.Cuboid(0.9, 0.55, 3);
  /** The clear spot nearest a destination's reference point: nothing solid where the cart goes. */
  function clearPose(d: (typeof rc.destinations)[number]) {
    const poses = rc.arrivalPoses(d).map(({ p, dir }) => ({ pos: new THREE.Vector3(p[0], terrain.heightAt(p[0], p[1]), -p[1]), heading: Math.atan2(dir[0], -dir[1]) }));
    // Colliders around the destination, and a step so that queries see the new ones.
    physics.stream(d.target[0], -d.target[1]);
    while (physics.busy) physics.work(Infinity);
    physics.step();
    const free = poses.find(({ pos, heading }) => !physics.world.intersectionWithShape(
      { x: pos.x + Math.sin(heading) * 1.5, y: pos.y + 1, z: pos.z + Math.cos(heading) * 1.5 },
      { x: 0, y: Math.sin(heading / 2), z: 0, w: Math.cos(heading / 2) },
      cartRoom, undefined, undefined, undefined, cart.body));
    return free ?? poses[0] ?? starts.uv11;
  }
  const menus = new Menus(rc, {
    free: () => {
      rc.cancel(); hud.overlay = {}; beacon.visible = false; peds.stop();
      const sp = deploy();
      jump('Returning to the deploy point', sp.pos.x, sp.pos.z, () => {
        spawn.pos = sp.pos; spawn.heading = sp.heading;
        cart.reset(spawn.pos, spawn.heading);
        physics.stream(spawn.pos.x, spawn.pos.z);
      });
    },
    start: (dest?: string | string[], stops = 1) => {
      const sp = deploy();
      jump('Returning to the deploy point', sp.pos.x, sp.pos.z, () => {
        spawn.pos = sp.pos; spawn.heading = sp.heading;
        rc.startPoint = [sp.pos.x, -sp.pos.z];
        cart.reset(spawn.pos, spawn.heading);
        physics.stream(spawn.pos.x, spawn.pos.z);
        rig.setMode(cameraSelect.value === 'cockpit' ? 'cockpit' : 'chase');
        if (!rc.start(dest, { route: menus.assisted, beam: menus.showBeam }, stops)) { hud.toast('No route found to that destination'); return; }
        shownResult = false;
        legDest = null;
        peds.start(rc.startPoint);
        const si = rc.stopIndex;
        hud.toast(si.of > 1 ? `Gauntlet: ${si.of} stops · first ${rc.dest!.name}` : `Respond to ${rc.dest!.name}`);
      });
    },
    teleport: name => {
      const d = rc.destinations.find(x => x.name === name);
      if (!d) return;
      rc.cancel(); hud.overlay = {}; beacon.visible = false; peds.stop();
      // `spawn` stays the deploy point, so Backspace takes the cart back there.
      jump(`Teleporting to ${name}`, d.target[0], -d.target[1], () => {
        const { pos, heading } = clearPose(d);
        cart.reset(pos, heading);
        rig.setMode(cameraSelect.value === 'cockpit' ? 'cockpit' : 'chase');
        hud.toast(`At ${name}`);
      });
    },
    quality: q => {
      if (settingsRestored || !fixed) applyQuality(q === 'auto' ? autoLevel : q as QualityName);
    },
    menuOpen: open => {
      menuOpen = open; muteVehicle(open);
      if (!open && rc.phase === 'finished') { rc.cancel(); hud.overlay = {}; beacon.visible = false; }
    },
    time: t => applyTime(t as TimeOfDay),
    photo: () => { cameraSelect.value = 'free'; cameraSelect.dispatchEvent(new Event('change', { bubbles: true })); },
    // Read from the form: this runs while Menus is still being constructed.
    deployPoint: () => { const sp = starts[(document.getElementById('start-select') as HTMLSelectElement).value as keyof typeof starts] ?? starts.uv11; return [sp.pos.x, -sp.pos.z]; },
    thumb: d => destinationPhoto(d),
    cue,
  });
  // Phones and tablets: drive stick, dispatch pill, Pause and Accessibility.
  const touch = new TouchControls(input, { pause: () => { if (!menus.isOpen && !fullMap.open) menus.open(); } });
  touch.onPrefs = p => { rig.reducedMotion = p.reduce; };
  rig.reducedMotion = touch.prefs.reduce;
  // Settings > Sound, and the HUD sound button (mute toggle) kept in step with it.
  const syncMute = bindSoundSettings(() => volumes, v => setVolumes(v));
  touch.onButton = id => {
    if (id === 'sound') { setVolumes({ muted: !volumes.muted }); syncMute(volumes.muted); return; }
    hud.onChip(id);
  };
  // A soft tick on every menu and HUD button press (switches get a higher one).
  addEventListener('pointerdown', e => {
    const el = (e.target as HTMLElement).closest?.('button, label.switch, select');
    if (el && !el.closest('#touch')) cue(el.matches('label.switch') ? 'toggle' : 'tap');
  }, { capture: true });
  /** Speed bumps and kerbs: a sharp rise in vertical speed; a short cooldown per bump. */
  let lastVy = 0, bumpFeel = 0;
  /** Where and when the last collision was counted, and the route re-plan timer. */
  const lastHit = new THREE.Vector3(Infinity, 0, 0);
  let lastHitT = -Infinity, replanT = 0;

  // The title screen holds the camera until the player starts; dispatch opens from it.
  const title = new TitleScreen({
    camera, groundAt: (x, z) => terrain.heightAt(x, -z), obstruct: (a, b) => rig.obstruct!(a, b), cue,
    done: view => { titleDoneAt = performance.now(); if (view === 'settings') menus.showSettings(); else menus.open(); },
  });
  let titleDoneAt = Infinity;
  // The full map (M, or a click on the minimap) stops the game as dispatch does.
  const fullMap = new FullMap(data, rc.destinations, {
    pose: () => { const p = cart.position(new THREE.Vector3()), f = cart.forward(new THREE.Vector3()); return { x: p.x, y: -p.z, heading: -Math.atan2(f.x, -f.z) }; },
    overlay: () => hud.overlay,
    allowed: () => !title.active && !menus.isOpen && !marking,
    toggled: open => { menuOpen = open; muteVehicle(open); document.body.classList.toggle('menu-open', open); },
    pick: name => menus.showCall(name),
  });
  // Photo mode: the free camera, with its figures and prompts on screen.
  const photo = new PhotoMode(rig, {
    altitude: () => camera.position.y - terrain.heightAt(camera.position.x, -camera.position.z),
    shoot: () => { renderer.render(scene, camera); return new Promise(done => renderer.domElement.toBlob(done, 'image/png')); },
    exit: () => { cameraSelect.value = 'chase'; cameraSelect.dispatchEvent(new Event('change', { bubbles: true })); },
    covered: () => title.active || menus.isOpen || fullMap.open,
  });
  /** Photos wait until the world around the cart has streamed in (or 10 s), so the first is not of bare ground. */
  const worldSettled = () => streamer.stats.pending + streamer.stats.preparing === 0 || performance.now() - titleDoneAt > 10000;

  // Photos wait for the title to finish: each one stalls a frame, which shows in a moving shot.
  const destinationPhoto = destinationPhotos({
    data, terrain, streamer, renderer, scene,
    camera, follow: p => { env.follow(p); env.sun.target.updateMatrixWorld(); },
    idle: () => menuOpen && !title.active && !fullMap.open && !paused && worldSettled(),
    done: () => { bakedVersion = -1; },
  });

  // Time of day: sky and light (Environment), street lamps, lit windows and headlights.
  const glass: THREE.MeshStandardMaterial[] = [];
  for (const m of models.values()) m.traverse(o => { const mat = (o as THREE.Mesh).material as THREE.MeshStandardMaterial; if (mat?.name?.startsWith('Glass') && !glass.includes(mat)) glass.push(mat); });
  function applyTime(t: TimeOfDay) {
    env.setTime(t, renderer);
    const night = env.night;
    nightUniform.value = night;
    mats.lampHead.emissiveIntensity = night ? 7 : 0.15;
    mats.lampPool.visible = night > 0;
    for (const g of glass) { g.emissive.setRGB(1, 0.8, 0.55); g.emissiveIntensity = night ? 0.05 : 0; }
    cart.headlightsOn = night > 0;
    menus.setTime(t);
  }
  // One time of day, golden hour, so the sun shadows can be baked (see the frame loop).
  applyTime('golden');

  /** The level's distances for detailed models, shortened by the automatic tuning. The view distance stays. */
  function applyDetail() {
    const p = PRESETS[quality], s = streamer.settings;
    s.detailDistance = p.detailDistance * auto.detail;
    s.nearDistance = p.nearDistance * auto.detail;
    // Crowns change over in a dotted blend, which is plain to see any closer than this.
    s.treeFullDistance = Math.min(p.treeFullDistance, Math.max(50, p.treeFullDistance * auto.detail));
    // So do parked cars, and a car is only a few thousand triangles: never closer than 28 m.
    s.carFullDistance = Math.max(Math.min(p.carFullDistance, 28), p.carFullDistance * auto.detail);
  }

  function applyQuality(name: QualityName) {
    const p = PRESETS[name];
    const shadowsChanged = renderer.shadowMap.enabled !== p.shadows;
    quality = name;
    renderer.shadowMap.enabled = p.shadows;
    env.sun.castShadow = p.shadows;
    if (p.shadows && env.sun.shadow.mapSize.x !== p.shadowMapSize) {
      env.sun.shadow.mapSize.set(p.shadowMapSize, p.shadowMapSize);
      env.sun.shadow.map?.dispose();
      env.sun.shadow.map = null;
    }
    streamer.settings.viewDistance = p.viewDistance;
    applyDetail();
    env.setShadowExtent(p.shadowExtent);
    streamer.shadowReach = p.shadowExtent + 150;
    bakedVersion = -1;
    camera.far = p.viewDistance + 3000;
    camera.updateProjectionMatrix();
    env.setViewDistance(p.viewDistance);
    // Recompiling every shader drew black frames until each program was rebuilt; it is
    // only needed when shadows are switched on or off.
    if (shadowsChanged) scene.traverse(o => { if ((o as THREE.Mesh).material) ((o as THREE.Mesh).material as THREE.Material).needsUpdate = true; });
  }
  applyQuality(quality);

  hud.onChip = id => input.onAction(id as 'lights' | 'siren' | 'horn' | 'headlights' | 'location' | 'camera');
  // The camera is a setting (and C while driving); the two stay in step.
  cameraSelect.addEventListener('change', () => rig.setMode(cameraSelect.value as CameraMode));
  input.onAction = a => {
    if (title.active || travel.active) return;
    switch (a) {
      case 'camera': rig.cycle(); cameraSelect.value = rig.mode; cameraSelect.dispatchEvent(new Event('change', { bubbles: true })); break;
      case 'lights': cart.lightsOn = !cart.lightsOn; cartAudio.click(true); break;
      case 'headlights': cart.headlightsOn = !cart.headlightsOn; cartAudio.click(); break;
      case 'siren': siren.toggle(); break;
      case 'horn': horn.toggle(); break;
      case 'location': hud.toggleLocation(); break;
      case 'recover': cart.recover(); break;
      case 'reset': {
        if ((rc.phase === 'running' || rc.phase === 'countdown') && rc.dest) {
          menus.restart([...rc.legs.map(l => l.name), rc.dest.name, ...rc.queue.map(d => d.name)]);
        } else jump('Returning to the deploy point', spawn.pos.x, spawn.pos.z, () => { cart.reset(spawn.pos, spawn.heading); physics.stream(spawn.pos.x, spawn.pos.z); });
        break;
      }
      case 'help': menus.showControls(); break;
      case 'perf': hud.togglePerf(); break;
      case 'map': fullMap.toggle(); break;
      case 'quality': {
        // Through the setting, so that Settings shows it and it is kept.
        const select = document.getElementById('quality-select') as HTMLSelectElement;
        select.value = ORDER[(ORDER.indexOf(quality) + 1) % ORDER.length];
        select.dispatchEvent(new Event('change', { bubbles: true }));
        hud.toast(`Detail: ${LEVEL_LABELS[quality]}`);
        break;
      }
    }
  };

  let sized = `${innerWidth}x${innerHeight}`;
  const fitView = () => {
    const now = `${innerWidth}x${innerHeight}`;
    if (now === sized) return;
    sized = now;
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
    auto.setLimits(limits());
    applyResolution();
  };
  addEventListener('resize', fitView);
  // Safari on a phone can report the old size while it turns or slides its bars away, which left the
  // picture stretched: look again once it has settled.
  if (touch.enabled) for (const ev of ['resize', 'orientationchange'] as const) addEventListener(ev, () => { for (const ms of [150, 500, 1000]) setTimeout(fitView, ms); });

  loader.set(68, 86, 'Streaming nearby chunks…');
  await loader.paint();
  const tWarm = performance.now();
  streamer.warm(spawn.pos);
  const tCompile = performance.now();
  // No black frames at start: compile every shader the scene uses (asynchronously, off the
  // main thread where the driver allows), bake the shadows and draw two frames behind the
  // loading screen, then reveal. Uncompiled programs were drawing nothing on first use.
  loader.set(88, 97, 'Preparing graphics…');
  await loader.paint();
  // The world materials' textures go to the GPU now, behind the loading screen, not when
  // their first surface drives into view.
  {
    const seen = new Set<THREE.Texture>();
    const send = (m: THREE.Material | THREE.Material[] | undefined) => {
      for (const one of Array.isArray(m) ? m : m ? [m] : []) for (const v of Object.values(one)) {
        const t = v as THREE.Texture;
        if (t?.isTexture && t.image && !seen.has(t)) { seen.add(t); renderer.initTexture(t); }
      }
    };
    for (const v of Object.values(mats)) {
      if (v instanceof THREE.Material) send(v);
      else if (v && typeof v === 'object' && !(v instanceof THREE.Texture)) for (const w of Object.values(v)) if (w instanceof THREE.Material) send(w);
    }
  }
  cart.syncVisual(0);
  rig.update(cart, 0.016, 0);
  env.follow(cart.position(new THREE.Vector3()));
  // The first frames compile what the opening view needs; everything else in view range
  // compiles in the background (parallel compile) while the menu is up.
  streamer.warmDraw(renderer, camera, scene);
  // Every world material once, whether or not anything near the start uses it, so that no
  // shader is compiled for the first time while driving (a material first met in a far chunk
  // was an occasional 300 ms stall).
  {
    const tri = new THREE.BufferGeometry();
    tri.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 1, 0, 0, 0, 1, 0], 3));
    tri.setAttribute('normal', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1, 0, 0, 1], 3));
    tri.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 1, 0, 0, 1], 2));
    tri.setAttribute('color', new THREE.Float32BufferAttribute([1, 1, 1, 1, 1, 1, 1, 1, 1], 3));
    const all = new THREE.Group();
    const add = (m: THREE.Material) => {
      for (const receive of [true, false]) { const mesh = new THREE.Mesh(tri, m); mesh.receiveShadow = receive; all.add(mesh); }
      const inst = new THREE.InstancedMesh(tri, m, 1);
      inst.setColorAt(0, new THREE.Color(1, 1, 1));
      all.add(inst);
    };
    for (const v of Object.values(mats)) {
      if (v instanceof THREE.ShaderMaterial) continue;
      if (v instanceof THREE.Material) add(v);
      else if (v && typeof v === 'object' && !(v instanceof THREE.Texture)) for (const w of Object.values(v)) if (w instanceof THREE.Material) add(w);
    }
    add(plinthSteel);
    streamer.warmObjects(renderer, camera, scene, [all]);
    tri.dispose();
  }
  // The building models too (about 70, sharing a few dozen textures): each one's first draw
  // otherwise costs 40-200 ms as its textures upload and the driver builds shader variants for
  // its vertex layout. They are never unloaded once seen, so this only moves that cost here.
  streamer.warmObjects(renderer, camera, scene, [...models.values()]);
  renderer.shadowMap.needsUpdate = true;
  for (let i = 0; i < 2; i++) {
    renderer.render(scene, camera);
    await new Promise(r => requestAnimationFrame(r));
  }
  void renderer.compileAsync(scene, camera).catch(() => {});
  // The headlight is only in the scene while it is on, and a light joining the scene means new
  // shader programs. Build those now, behind the menu, so the first press of K does not stall.
  cart.model.headlight.visible = true;
  void renderer.compileAsync(scene, camera).catch(() => {});
  cart.model.headlight.visible = cart.headlightsOn;
  console.info(`[load] fetch ${Math.round(T_LOAD.fetched - T_LOAD.start)} ms, setup ${Math.round(tWarm - T_LOAD.fetched)} ms, warm ${Math.round(tCompile - tWarm)} ms, compile ${Math.round(performance.now() - tCompile)} ms`);
  menus.restoreSettings();
  settingsRestored = true;
  // Photo mode is somewhere to visit, not a view to start in: the title screen needs the camera.
  if (cameraSelect.value === 'free') cameraSelect.value = 'chase';
  rig.setMode(cameraSelect.value as CameraMode);
  setLoading('Ready');
  await loader.finish();
  loading.classList.add('done');
  setTimeout(() => loading.remove(), 420);
  title.show(cart.model.root);
  loadSurvived();

  const FIXED = physics.world.timestep;
  let acc = 0;
  let last = performance.now();
  let fpsFrames = 0, fpsTime = 0, fps = 60, frameMs = 0, physMs = 0, renderMs = 0;
  let physTimer = 0;
  let shadowFrame = 0;
  const bakedAt = new THREE.Vector3(Infinity, 0, 0);
  const camPos = new THREE.Vector3();
  const tmp = new THREE.Vector3();
  const tmp2 = new THREE.Vector3();

  // Exposed for automated browser checks and debugging.
  // `freezeFoliage` (seconds) holds the wind sway still for frame-difference flicker checks.
  const sim = { auto, cart, physics, streamer, rig, renderer, scene, camera, data, terrain, spawn, freezeFoliage: null as number | null, get paused() { return paused; }, set paused(v: boolean) { paused = v; } };
  (window as any).__sim = sim;
  if (import.meta.env.DEV) {
    const { installHarness } = await import('./debug/harness.ts');
    // 3D-Agentation-Editor (dev only): Shift+M, click anything in the 3D scene and type a
    // comment; notes go to .scenemark/ through its receiver (see docs). Driving pauses while marking.
    const { attachSceneMark } = await import('./dev/scenemark.js');
    attachSceneMark({
      renderer, scene, camera,
      render: () => renderer.render(scene, camera),
      ignore: o => o.layers.mask === 2,
      onModeChange: active => { marking = active; },
    });
    installHarness({
      data, cart, physics, streamer, rig, terrain, renderer, scene, camera, sun: env.sun, sunDir: env.sunDir,
    });
  }

  function frame(now: number) {
    requestAnimationFrame(frame);
    // Measurement scripts (tests/visual) run the frame's parts themselves.
    if (sim.paused) { last = now; return; }
    const sinceLast = now - last, dt = Math.min(0.1, sinceLast / 1000);
    last = now;
    const t0 = performance.now();

    const driving = !marking && !travel.active && rig.mode !== 'free' && !menuOpen && rc.phase !== 'countdown' && rc.phase !== 'finished';
    const k = input.keys;
    // The controller: driving, or (behind a menu, the map, the title or photo mode) moving through the screen.
    input.pollPad(dt, menuOpen || title.active || photo.active);
    const pad = input.pad;
    // Keyboard, tap pads and the touch stick (analog: partial pedal and steering) combine.
    const st = input.analog;
    const fwd = driving ? Math.max(input.axis([], ['KeyW', 'ArrowUp']), Math.max(0, st.y), pad.go) : 0;
    const back = driving ? Math.max(input.axis([], ['KeyS', 'ArrowDown']), Math.max(0, -st.y), pad.stop) : 0;
    const steer = driving ? THREE.MathUtils.clamp(input.axis(['KeyD', 'ArrowRight'], ['KeyA', 'ArrowLeft']) - st.x - pad.steer, -1, 1) : (k.has('ArrowLeft') ? 1 : 0) - (k.has('ArrowRight') ? 1 : 0);
    const di = cart.mapKeys(fwd, back, steer, k.has('Space') || pad.brake || (!driving && rig.mode !== 'free'));

    acc += dt;
    let steps = 0;
    const tp = performance.now();
    while (acc >= FIXED && steps < 10) {
      cart.snapshot();
      cart.update(di, FIXED);
      physics.step();
      acc -= FIXED;
      steps++;
    }
    physMs = performance.now() - tp;

    physTimer -= dt;
    const cp = cart.position(tmp);
    if (physTimer <= 0) { physics.stream(cp.x, cp.z); physTimer = 0.25; }

    foliageTime.value = sim.freezeFoliage ?? now / 1000;
    mats.layers.water.normalMap?.offset.set(foliageTime.value * 0.012, foliageTime.value * 0.008);
    cart.syncVisual(dt, Math.min(1, acc / FIXED));
    // Scripted views (free camera) keep the camera even while the title is up.
    if (title.active && rig.mode !== 'free') { input.consumeMouse(); title.update(dt, cart.model.root); }
    else rig.update(cart, dt, now / 1000);
    camPos.copy(camera.position);
    // Behind the loading screen no frame has to be smooth: build and upload far more of each.
    streamer.buildBudgetMs = travel.active ? 40 : 4;
    streamer.update(camPos);
    for (let i = travel.active ? 6 : 1; i > 0; i--) streamer.prepare(renderer, camera, scene);
    physics.work(travel.active ? 20 : undefined);
    if (travel.update()) muteVehicle(menuOpen);
    // Baked sun shadows: the cart and pedestrians cast none (they have contact shadows),
    // so the map only changes when the area around the player does. It is re-rendered
    // when the player has moved a third of its width from where it was baked, or the
    // chunks around changed, instead of every frame.
    const focus = rig.mode === 'free' ? camPos : cp;
    renderer.shadowMap.autoUpdate = false;
    if (bakedVersion !== streamer.version || focus.distanceTo(bakedAt) > PRESETS[quality].shadowExtent / 3) {
      env.follow(focus);
      bakedAt.copy(focus);
      bakedVersion = streamer.version;
      renderer.shadowMap.needsUpdate = true;
      shadowFrame++;
    }

    renderer.info.reset();
    applyResolution();
    const tr = performance.now();
    gpuTimer.begin();
    renderer.render(scene, camera);
    gpuTimer.end();
    renderMs = performance.now() - tr;

    const f = cart.forward(new THREE.Vector3());
    const ll = unproject(cp.x, -cp.z);
    // Route Challenge update, beacon animation, result screen.
    {
      const fw = cart.forward(tmp2);
      // The call's clock and the pedestrians stand still behind a menu and in photo mode.
      if (!menuOpen && !travel.active && !photo.active && !(rc.phase === 'countdown' && menus.tipOpen)) {
        rc.update(dt, [cp.x, -cp.z], cart.speed, [fw.x, -fw.z]);
        const hits = peds.update(dt, [cp.x, -cp.z], [fw.x, -fw.z], Math.abs(cart.speed), horn.on || siren.on);
        for (let k = 0; k < hits; k++) rc.pedestrianHit();
        // A person struck: the camera jolts, a thud and an alarm.
        if (hits) {
          rig.kick(0.55); cartAudio.thump(0.8); cue('person');
          if (touch.enabled && navigator.userActivation?.hasBeenActive) navigator.vibrate?.([60, 40, 90]);
        }
      }
      if (rc.phase === 'finished' || rc.phase === 'idle') peds.stop();
    }
    // Each stop of a run: beacon (only when chosen as an assist) and the map overlay.
    if (rc.dest && rc.dest !== legDest && rc.phase !== 'idle') {
      legDest = rc.dest;
      const t = rc.dest.target;
      beacon.position.set(t[0], terrain.heightAt(t[0], t[1]), -t[1]);
      hud.overlay = { target: menus.showTarget ? t : undefined, route: rc.assist.route ? rc.optimal!.pts : undefined, trail: rc.trail };
      replanT = 0;
    }
    // Off the shown route by more than 18 m for a second: plan a fresh one from here (display only;
    // the score keeps the original best route), as a satnav does.
    replanT -= dt;
    if (rc.phase === 'running' && rc.assist.route && rc.dest && hud.overlay.route && replanT <= 0) {
      replanT = 1;
      const here: Pt = [cp.x, -cp.z];
      if (distToLine(here, hud.overlay.route) > 18) {
        const r = rc.routeTo(here, rc.dest);
        if (r) hud.overlay.route = r.pts;
        replanT = 3; // planning can take up to ~0.1 s on a long route: not more often than this

      }
    }
    // Collisions: a sudden loss of speed far beyond hard braking (over 1.6 g) means the cart hit something.
    {
      const lv = cart.body.linvel();
      const v = tmp2.set(lv.x, 0, lv.z);
      const dv = v.distanceTo(lastVel);
      bumpCooldown -= dt;
      const jumped = cp.distanceTo(lastPos) > 3; // reset or recovery, not a crash
      lastPos.copy(cp);
      if (!jumped && dt > 0 && dv / dt > 16 && lastVel.length() > 2 && v.length() < lastVel.length() - 1.2 && bumpCooldown <= 0) {
        // A cart wedged against one wall or car bumps it again and again: that is one collision.
        // Count another only once the cart has got 4 m clear of the last one, or after 6 s.
        if (rc.phase === 'running' && (cp.distanceTo(lastHit) > 4 || now - lastHitT > 6000)) rc.collision();
        lastHit.copy(cp); lastHitT = now;
        bumpCooldown = 1.5;
        // Impact feedback scaled by the speed lost: camera shake, a thump, a short buzz on phones.
        const hit = Math.min(1, (lastVel.length() - v.length()) / 6);
        rig.kick(0.4 + hit * 0.5);
        cartAudio.thump(0.5 + hit * 0.5);
        cue('crash');
        if (touch.enabled && navigator.userActivation?.hasBeenActive) navigator.vibrate?.(30 + Math.round(hit * 40));
      }
      lastVel.copy(v);
      // Speed bumps and kerbs: a small kick and thump, scaled by how hard the wheels hit.
      bumpFeel -= dt;
      const dvy = lv.y - lastVy;
      lastVy = lv.y;
      if (!jumped && dvy > 1.1 && bumpFeel <= 0 && v.length() > 1) {
        const s = Math.min(1, (dvy - 1.1) / 2.5);
        rig.kick(0.1 + s * 0.2);
        cartAudio.thump(0.18 + s * 0.35);
        bumpFeel = 0.3;
      }
      // Motor whirr follows road speed and pedal; ducks under the siren and horn.
      cartAudio.update(menuOpen ? 0 : cart.speed, driving ? di.throttle : 0, onNetwork([cp.x, -cp.z]) ? 0 : 1, driving ? di.brake : 0);
      duckVehicle(siren.on || horn.on);
    }
    menus.update([cp.x, -cp.z]);
    photo.update();

    if (rc.phase !== 'idle') hud.overlay.trail = rc.trail;
    beacon.rotation.y += dt * 0.8;
    beacon.visible = (rc.phase === 'running' || rc.phase === 'countdown') && rc.assist.beam;
    (beacon.children[0] as THREE.Mesh).scale.y = 1 + Math.sin(now / 300) * 0.04;
    if (rc.phase === 'finished' && !shownResult && rc.result) {
      shownResult = true;
      beacon.visible = false;
      menus.showResult(rc.result, { image: hud.mapImage, bounds: hud.bounds, scale: hud.MAP_SCALE }, rc.optimal!.pts, rc.trail);
    }

    touch.update(dt, { mph: Math.abs(cart.speed) * 2.23694, gear: cart.gear, lights: cart.lightsOn, siren: siren.on, horn: horn.on, headlights: cart.headlightsOn, muted: volumes.muted });
    hud.update({
      speedMS: cart.speed, gear: cart.gear, x: cp.x, z: cp.z, heading: -Math.atan2(f.x, -f.z),
      lights: cart.lightsOn, siren: siren.on, horn: horn.on, headlights: cart.headlightsOn, camera: rig.mode, lat: ll.lat, lon: ll.lon,
    }, travel.active ? 0 : dt); // a toast waits for the loading screen to lift

    frameMs = performance.now() - t0;
    // Tuned only while driving: on the menu the horizon is still streaming in.
    gpuTimer.collect(ms => auto.addGpu(ms));
    if (menuOpen || title.active || travel.active) auto.restart();
    else if (auto.frame(sinceLast, frameMs)) {
      applyDetail();
      if (store) remember(store, { level: recall(store).level, pixels: Math.round(auto.pixels), detail: +auto.detail.toFixed(2) });
    }
    // Resolution and detail were not enough: on Auto, one level lower for this visit.
    if (auto.exhausted) {
      const i = ORDER.indexOf(quality);
      if (i > 0 && (document.getElementById('quality-select') as HTMLSelectElement).value === 'auto') applyQuality(ORDER[i - 1]);
      auto.levelChanged();
    }
    fpsFrames++; fpsTime += dt;
    if (fpsTime >= 0.5) {
      fps = fpsFrames / fpsTime;
      fpsFrames = 0; fpsTime = 0;
      if (hud.perfVisible) {
        const info = renderer.info;
        const mem = (performance as any).memory;
        hud.setPerf([
          ['FPS', fps.toFixed(0)],
          ['Frame (CPU)', `${frameMs.toFixed(1)} ms`],
          ['Physics', `${physMs.toFixed(2)} ms`],
          ['Render submit', `${renderMs.toFixed(1)} ms`],
          ['Draw calls', String(info.render.calls)],
          ['Triangles', (info.render.triangles / 1000).toFixed(0) + 'k'],
          ['Geometries', String(info.memory.geometries)],
          ['Textures', String(info.memory.textures)],
          ['Chunks loaded/vis/detail', `${streamer.stats.loaded}/${streamer.stats.visible}/${streamer.stats.detailVisible}`],
          ['Physics chunks/colliders', `${physics.stats.chunks}/${physics.stats.colliders}`],
          ['Detail', `${LEVEL_LABELS[quality]} x ${auto.detail.toFixed(2)}`],
          ['Resolution', `${renderer.domElement.width} x ${renderer.domElement.height}${auto.enabled ? ' (auto)' : ''}`],
          ...(mem ? [['JS heap', `${(mem.usedJSHeapSize / 1048576).toFixed(0)} MB`] as [string, string]] : []),
        ]);
      }
    }
  }
  requestAnimationFrame(frame);
}

/** Destination marker: a tall translucent light column with a ground ring. */
function makeBeacon() {
  const g = new THREE.Group();
  const col = new THREE.Mesh(new THREE.CylinderGeometry(1.4, 1.4, 60, 24, 1, true).translate(0, 30, 0),
    new THREE.MeshBasicMaterial({ color: 0xff6a1a, transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide, toneMapped: false }));
  const ring = new THREE.Mesh(new THREE.RingGeometry(3.2, 4, 48).rotateX(-Math.PI / 2).translate(0, 0.15, 0),
    new THREE.MeshBasicMaterial({ color: 0xffa040, transparent: true, opacity: 0.85, depthWrite: false, toneMapped: false }));
  g.add(col, ring);
  g.visible = false;
  return g;
}

main().catch(e => {
  console.error(e);
  setLoading('Failed to start: ' + (e as Error).message);
});

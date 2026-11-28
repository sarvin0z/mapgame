// The title screen: the cart parked on campus under a slow camera that cuts between a few
// shots, the UEMR lockup at the bottom left and the prompts to start or open settings.
// Shown once, after loading; dispatch follows.
import * as THREE from 'three';

/**
 * One camera move around the cart. Angles are degrees round the cart from its nose (positive
 * toward its left side); distances and heights are metres from the cart's origin on the ground.
 * Each pair is the value at the start and the end of the shot.
 */
interface Shot { az: [number, number]; dist: [number, number]; h: [number, number]; look: number; fov: number; secs: number }

const SHOTS: Shot[] = [
  { az: [34, 20], dist: [5.8, 4.9], h: [0.45, 0.6], look: 0.8, fov: 30, secs: 9 },     // low on the front quarter, pushing in
  { az: [-96, -72], dist: [7.4, 6.8], h: [0.85, 0.7], look: 0.9, fov: 28, secs: 8 },   // along the side, drifting toward the nose
  { az: [158, 140], dist: [6.0, 5.4], h: [0.55, 1.6], look: 0.95, fov: 34, secs: 8 },  // rear quarter, rising
  { az: [-26, -50], dist: [10, 12.5], h: [3.2, 4.8], look: 0.9, fov: 38, secs: 10 },   // wide, the campus behind
  { az: [12, -8], dist: [4.3, 3.9], h: [1.2, 1.1], look: 0.95, fov: 32, secs: 7 },     // close on the cowl and seal
];
/** Seconds each shot takes to come up from black and to go back down. */
const CUT = 0.7;
/** Milliseconds the screen takes to go black when leaving, before dispatch appears. */
const LEAVE_MS = 300;

export interface TitleHooks {
  camera: THREE.PerspectiveCamera;
  /** Terrain height under a world point; the camera stays above it. */
  groundAt(x: number, z: number): number;
  /** Distance at which something solid blocks the line from `from` to `to`, or null when clear. */
  obstruct?(from: THREE.Vector3, to: THREE.Vector3): number | null;
  /** Called once the screen is black: show dispatch, or its settings page. */
  done(view: 'dispatch' | 'settings'): void;
  cue?(kind: 'go'): void;
}

const lerp = (p: [number, number], k: number) => p[0] + (p[1] - p[0]) * k;

export class TitleScreen {
  /** True from `show` until dispatch takes over; the frame loop hands the camera to `update` meanwhile. */
  active = false;
  private el = document.getElementById('title')!;
  private fade = document.getElementById('title-fade')!;
  private shots = SHOTS;
  private i = 0;
  private t = 0;
  private leaving = false;
  private shownFade = -1;
  private pos = new THREE.Vector3();
  private aim = new THREE.Vector3();
  private side = new THREE.Vector3();
  private fwd = new THREE.Vector3();

  constructor(private o: TitleHooks) {
    document.getElementById('title-settings')!.addEventListener('click', e => { e.stopPropagation(); this.leave('settings'); });
    // The whole screen starts the game, as "press any button" does.
    this.el.addEventListener('click', () => this.leave('dispatch'));
    addEventListener('keydown', e => {
      if (!this.active || e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.code === 'Enter' || e.code === 'NumpadEnter' || e.code === 'Space') { e.preventDefault(); this.leave('dispatch'); }
      else if (e.code === 'KeyS') this.leave('settings');
    });
  }

  /** No camera moves or cuts: one held shot. */
  private get still() { return document.body.classList.contains('reduce-motion') || matchMedia('(prefers-reduced-motion: reduce)').matches; }

  /** Shows the title over the cart at `root`. Shots with a wall or parked car in the way are left out. */
  show(root: THREE.Object3D) {
    const pivot = new THREE.Vector3(root.position.x, root.position.y + 1.2, root.position.z), at = new THREE.Vector3();
    const clear = (s: Shot) => [0, 0.5, 1].every(k => { this.place(s, k, root, at); return this.o.obstruct?.(pivot, at) == null; });
    const ok = SHOTS.filter(clear);
    this.shots = ok.length ? ok : [SHOTS[0]];
    this.i = 0; this.t = 0; this.leaving = false; this.active = true;
    this.fade.hidden = false;
    this.fade.style.transition = 'none';
    this.el.hidden = false;
    this.el.classList.remove('leaving');
    this.el.classList.add('enter');
    document.body.classList.add('menu-open', 'title-open');
  }

  /** Camera position for a shot at `k` (0 to 1) through it. */
  private place(s: Shot, k: number, root: THREE.Object3D, out: THREE.Vector3) {
    const f = this.fwd.set(0, 0, 1).applyQuaternion(root.quaternion);
    const a = Math.atan2(f.x, f.z) + THREE.MathUtils.degToRad(lerp(s.az, k)), d = lerp(s.dist, k);
    out.set(root.position.x + Math.sin(a) * d, root.position.y + lerp(s.h, k), root.position.z + Math.cos(a) * d);
    out.y = Math.max(out.y, this.o.groundAt(out.x, out.z) + 0.3);
    return out;
  }

  /** Per frame while `active`: moves the camera and fades between shots. */
  update(dt: number, root: THREE.Object3D) {
    const still = this.still, cam = this.o.camera;
    if (still) { this.i = 0; this.t = Math.min(this.t + dt, CUT); }
    else {
      this.t += dt;
      if (this.t >= this.shots[this.i].secs && this.shots.length > 1) { this.i = (this.i + 1) % this.shots.length; this.t = 0; }
    }
    const s = this.shots[this.i];
    const k = still ? 0.5 : Math.min(1, this.t / s.secs);
    const pos = this.place(s, k, root, this.pos);
    cam.position.copy(pos);
    if (cam.fov !== s.fov) { cam.fov = s.fov; cam.updateProjectionMatrix(); }
    // The lockup sits at the bottom left, so on a wide screen the cart is framed right of centre:
    // the camera aims at a point to the cart's left as seen from where it stands.
    const aim = this.aim.set(root.position.x, root.position.y + s.look, root.position.z);
    const dist = pos.distanceTo(aim);
    const shift = (cam.aspect > 1.3 ? 0.3 : 0) * dist * Math.tan(THREE.MathUtils.degToRad(s.fov / 2)) * cam.aspect;
    this.side.subVectors(aim, pos).cross(cam.up).normalize();
    cam.lookAt(aim.addScaledVector(this.side, -shift));
    if (this.leaving) return; // the fade is running on its own transition
    const single = still || this.shots.length === 1;
    const black = Math.max(0, 1 - this.t / CUT, single ? 0 : (this.t - (s.secs - CUT)) / CUT);
    const shown = Math.round(Math.min(1, black) * 100) / 100;
    if (shown !== this.shownFade) { this.shownFade = shown; this.fade.style.opacity = String(shown); }
  }

  private leave(view: 'dispatch' | 'settings') {
    if (!this.active || this.leaving) return;
    this.leaving = true;
    this.o.cue?.('go');
    this.el.classList.add('leaving');
    this.fade.style.transition = `opacity ${LEAVE_MS}ms ease-in`;
    this.fade.style.opacity = '1';
    setTimeout(() => {
      // Black: the camera goes back to the game's, dispatch comes up, and the picture returns.
      this.active = false;
      this.el.hidden = true;
      this.el.classList.remove('enter', 'leaving');
      document.body.classList.remove('title-open');
      this.o.done(view);
      requestAnimationFrame(() => requestAnimationFrame(() => {
        this.fade.style.transition = 'opacity 450ms ease-out';
        this.fade.style.opacity = '0';
        setTimeout(() => { this.fade.hidden = true; this.shownFade = -1; }, 500);
      }));
    }, LEAVE_MS);
  }
}

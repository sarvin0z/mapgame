// Photo mode: what the free camera looks like on screen. The driving HUD steps away for a
// reticle, a strip of camera figures (altitude, zoom, pitch, yaw, roll) and the prompts.
// The camera itself is CameraRig's free mode; this only shows it and handles its keys.
import type { CameraRig } from '../camera/cameraRig.ts';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

export interface PhotoHooks {
  /** Height of the camera above the ground under it, in metres. */
  altitude(): number;
  /** Renders the current view and returns it as a PNG. */
  shoot(): Promise<Blob | null>;
  /** Leaves photo mode for the driving camera. */
  exit(): void;
  /** True when something else (dispatch, the map, the title) has the screen. */
  covered(): boolean;
}

export class PhotoMode {
  private el = $('photo');
  private out = { alt: $('ph-alt'), zoom: $('ph-zoom'), pitch: $('ph-pitch'), yaw: $('ph-yaw'), roll: $('ph-roll') };
  private shown = { alt: '', zoom: '', pitch: '', yaw: '', roll: '' };
  private count = 0;

  get active() { return this.rig.mode === 'free'; }

  constructor(private rig: CameraRig, private hooks: PhotoHooks) {
    $('ph-shoot').addEventListener('click', () => void this.take());
    $('ph-exit').addEventListener('click', () => hooks.exit());
    $('ph-reset').addEventListener('click', () => rig.resetLens());
    $('ph-hide').addEventListener('click', () => this.el.classList.toggle('bare'));
    // Before the menus' key handling: in photo mode Esc leaves it (it does not open dispatch).
    addEventListener('keydown', e => {
      if (!this.active || hooks.covered() || e.repeat) return;
      if (e.code === 'Escape') hooks.exit();
      else if (e.code === 'Enter' || e.code === 'NumpadEnter') void this.take();
      else if (e.code === 'KeyV') this.el.classList.toggle('bare');
      else if (e.code === 'KeyF') rig.resetLens();
      else return;
      e.preventDefault();
      e.stopImmediatePropagation();
    }, { capture: true });
  }

  /** Saves the view as a PNG (the prompts and figures are not part of the picture). */
  private async take() {
    const blob = await this.hooks.shoot();
    if (!blob) return;
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `cart-photo-${String(++this.count).padStart(2, '0')}.png`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    this.el.classList.remove('flash'); void this.el.offsetWidth; this.el.classList.add('flash');
  }

  /** Per frame: shows or hides the overlay with the camera mode and refreshes the figures. */
  update() {
    const on = this.active && !this.hooks.covered();
    if (on === this.el.hidden) {
      this.el.hidden = !on;
      document.body.classList.toggle('photo-open', on);
      if (on) this.el.classList.remove('bare');
    }
    if (!on) return;
    const deg = (r: number) => (r * 180 / Math.PI);
    const l = this.rig.lens;
    const set = (k: keyof typeof this.shown, v: string) => { if (this.shown[k] !== v) this.out[k].textContent = this.shown[k] = v; };
    set('alt', `${this.hooks.altitude().toFixed(1)} m`);
    set('zoom', `${l.zoom.toFixed(1)}x`);
    set('pitch', `${deg(l.pitch).toFixed(1)}°`);
    set('yaw', `${(((-deg(l.yaw)) % 360 + 360) % 360).toFixed(1)}°`);
    set('roll', `${deg(l.roll).toFixed(1)}°`);
  }
}

// Keyboard, mouse and controller state. Discrete actions are delivered via `onAction`.
export type Action = 'camera' | 'lights' | 'headlights' | 'siren' | 'horn' | 'location' | 'reset' | 'recover' | 'perf' | 'quality' | 'help' | 'map';

const ACTIONS: Record<string, Action> = {
  KeyC: 'camera', KeyL: 'lights', KeyK: 'headlights', KeyH: 'siren', KeyB: 'horn', KeyI: 'location', KeyR: 'recover',
  Backspace: 'reset', KeyP: 'perf', F3: 'perf', KeyG: 'quality', F1: 'help', Slash: 'help', KeyM: 'map',
};

/** True while the user is typing into a field: game keys must not fire then. */
export function typingIn(t: EventTarget | null) {
  const el = t as HTMLElement | null;
  if (!el || !el.tagName) return false;
  return el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) && !(el as HTMLInputElement).type?.match(/^(checkbox|radio|range|button)$/);
}

export class Input {
  keys = new Set<string>();
  dragging = false;
  private mdx = 0;
  private mdy = 0;
  private wheel = 0;
  /** Active touch/pen pointers on the canvas, for two-finger pinch zoom. */
  private touches = new Map<number, { x: number; y: number }>();
  private pinch = 0;
  onAction: (a: Action) => void = () => {};

  constructor(el: HTMLElement) {
    addEventListener('keydown', e => {
      // Typing in the destination search (or any field) is text, not driving.
      if (typingIn(e.target)) return;
      if (e.repeat) return;
      this.keys.add(e.code);
      const a = ACTIONS[e.code];
      if (a) { this.onAction(a); e.preventDefault(); }
      if (e.code.startsWith('Arrow') || e.code === 'Space') e.preventDefault();
    });
    // Capture phase: a focused element that stops its key events (the dev comment tool's bar) must
    // not hide a release, or the key stays held and the cart drives on by itself, even after a reset.
    addEventListener('keyup', e => this.keys.delete(e.code), true);
    addEventListener('blur', () => this.keys.clear());
    el.addEventListener('pointerdown', e => {
      try { el.setPointerCapture(e.pointerId); } catch { /* pointer already gone */ }
      if (e.pointerType !== 'mouse') {
        this.touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (this.touches.size === 2) { this.pinch = this.spread(); this.dragging = false; return; }
        if (this.touches.size > 2) return;
      }
      this.dragging = true;
    });
    const up = (e: PointerEvent) => {
      this.touches.delete(e.pointerId);
      if (this.touches.size < 2) this.pinch = 0;
      this.dragging = this.touches.size === 1;
      if (e.pointerType === 'mouse' || !this.touches.size) this.dragging = false;
      try { el.releasePointerCapture(e.pointerId); } catch { /* already released */ }
    };
    el.addEventListener('pointerup', up);
    el.addEventListener('pointercancel', up);
    el.addEventListener('pointermove', e => {
      const t = this.touches.get(e.pointerId);
      if (t) {
        const dx = e.clientX - t.x, dy = e.clientY - t.y;
        t.x = e.clientX; t.y = e.clientY;
        // Two fingers: pinch in or out moves the chase camera closer or farther (as the mouse wheel).
        if (this.touches.size === 2) {
          const s = this.spread();
          if (this.pinch > 0) this.wheel += (this.pinch - s) * 4;
          this.pinch = s;
          return;
        }
        if (this.touches.size === 1 && this.dragging) { this.mdx += dx; this.mdy += dy; }
        return;
      }
      if (this.dragging) { this.mdx += e.movementX; this.mdy += e.movementY; }
    });
    el.addEventListener('wheel', e => { this.wheel += e.deltaY; e.preventDefault(); }, { passive: false });
    el.addEventListener('contextmenu', e => e.preventDefault());
  }

  private spread() {
    const [a, b] = [...this.touches.values()];
    return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
  }

  /** Analog drive from the touch joystick: x steer (-1 left .. 1 right), y pedal (1 go .. -1 brake). */
  analog = { x: 0, y: 0 };

  axis(neg: string[], pos: string[]) {
    return (pos.some(k => this.keys.has(k)) ? 1 : 0) - (neg.some(k => this.keys.has(k)) ? 1 : 0);
  }

  /** Analog drive from a controller: steer (-1 left .. 1 right), the two triggers (0..1) and the park brake. */
  pad = { steer: 0, go: 0, stop: 0, brake: false };
  private padDown = new Set<number>();
  private navHeld = '';
  private navNext = 0;

  /**
   * Reads the first standard controller (Xbox layout), once a frame. While driving: the right
   * trigger accelerates, the left brakes and reverses, the left stick steers, the right stick
   * turns the camera, and the buttons are the cart's switches. With `ui` set (a menu, the map
   * or the title is up) the left stick or D-pad, A and B act as the arrow keys, Enter and Esc,
   * so every screen that works from the keyboard works from the controller.
   */
  pollPad(dt: number, ui: boolean) {
    const p = (navigator.getGamepads?.() ?? []).find(g => g && g.mapping === 'standard' && g.connected);
    this.pad.steer = this.pad.go = this.pad.stop = 0; this.pad.brake = false;
    if (!p) { this.padDown.clear(); return; }
    const dead = (v: number) => (Math.abs(v) < 0.16 ? 0 : (v - Math.sign(v) * 0.16) / 0.84);
    const val = (i: number) => p.buttons[i]?.value ?? 0, held = (i: number) => !!p.buttons[i]?.pressed;
    const pressed: number[] = [];
    for (let i = 0; i < p.buttons.length; i++) {
      if (held(i)) { if (!this.padDown.has(i)) { this.padDown.add(i); pressed.push(i); } } else this.padDown.delete(i);
    }
    const key = (code: string) => {
      const at = (document.activeElement as HTMLElement | null) ?? document.body;
      const e = new KeyboardEvent('keydown', { code, key: code, bubbles: true, cancelable: true });
      // A on a button presses it, unless the screen had its own use for Enter there.
      if (at.dispatchEvent(e) && code === 'Enter' && at.tagName === 'BUTTON') at.click();
      // Release it at once: the keydown also lands in `keys`, and an unreleased ArrowDown
      // (D-pad down or the stick in a menu) kept the cart reversing after the menu closed.
      (document.activeElement ?? document.body).dispatchEvent(new KeyboardEvent('keyup', { code, key: code, bubbles: true, cancelable: true }));
      this.keys.delete(code);
    };
    if (ui) {
      const x = dead(p.axes[0] ?? 0), y = dead(p.axes[1] ?? 0);
      const dir = held(12) || y < -0.5 ? 'ArrowUp' : held(13) || y > 0.5 ? 'ArrowDown' : held(14) || x < -0.5 ? 'ArrowLeft' : held(15) || x > 0.5 ? 'ArrowRight' : '';
      // A held direction repeats: after a pause, then steadily.
      this.navNext -= dt;
      if (dir !== this.navHeld) { this.navHeld = dir; this.navNext = 0.38; if (dir) key(dir); }
      else if (dir && this.navNext <= 0) { this.navNext = 0.11; key(dir); }
      for (const b of pressed) {
        if (b === 0) key('Enter');
        else if (b === 1 || b === 9) key('Escape');
        else if (b === 8) this.onAction('map');
      }
      return;
    }
    this.navHeld = '';
    this.pad.steer = dead(p.axes[0] ?? 0);
    this.pad.go = val(7); this.pad.stop = val(6); this.pad.brake = held(0);
    this.mdx += dead(p.axes[2] ?? 0) * 620 * dt; this.mdy += dead(p.axes[3] ?? 0) * 420 * dt;
    const map: Record<number, Action> = { 1: 'lights', 3: 'siren', 2: 'horn', 5: 'headlights', 4: 'camera', 8: 'map', 12: 'recover', 13: 'reset' };
    for (const b of pressed) { if (b === 9) key('Escape'); else if (map[b]) this.onAction(map[b]); }
  }

  consumeMouse() {
    const r = { dx: this.mdx, dy: this.mdy, wheel: this.wheel };
    this.mdx = this.mdy = this.wheel = 0;
    return r;
  }
}

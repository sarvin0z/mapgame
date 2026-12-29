// The full campus map (M, or a click on the minimap): north up, the whole campus to start with,
// wheel or pinch to zoom, drag to pan. It shows the cart, the call in progress with its route and
// trail, and every destination; choosing one and pressing Enter opens its call in dispatch.
// The game stands still while it is open, as it does behind dispatch.
import type { CampusData, Pt } from '../world/campusData.ts';
import type { Destination } from '../gameplay/routeChallenge.ts';
import { pointInRing } from '../world/spatial.ts';
import { paintCampus, type MapOverlay } from './hud.ts';

export interface FullMapHooks {
  /** Where the cart is: map position and the minimap's heading (radians, the map turned so forward is up). */
  pose(): { x: number; y: number; heading: number };
  overlay(): MapOverlay;
  /** May the map open now (not on the title screen or behind dispatch)? */
  allowed(): boolean;
  /** The map opened or closed. */
  toggled(open: boolean): void;
  /** Enter on a destination: open its call in dispatch. */
  pick(name: string): void;
}

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

export class FullMap {
  private el = $('bigmap');
  private canvas = $<HTMLCanvasElement>('bigmap-canvas');
  private g = this.canvas.getContext('2d')!;
  /**
   * On a phone or tablet the campus is painted by the processor (`willReadFrequently` asks for that)
   * into a canvas off screen, and the graphics chip only copies the finished picture. Its thousands of
   * small shapes at two pixels per point overloaded the chip, which took the 3D view down with it and
   * reloaded the game. TouchControls sets the class before this runs.
   */
  private touch = document.body.classList.contains('touch-ui');
  private sharp: CanvasRenderingContext2D | null = this.touch ? document.createElement('canvas').getContext('2d', { willReadFrequently: true }) : null;
  /** View: world point at the centre of the screen, and CSS pixels per metre. */
  private cx = 0;
  private cy = 0;
  private k = 1;
  private fit = 1;
  private box: { x0: number; y0: number; x1: number; y1: number };
  private chosen: Destination | null = null;
  private hover: Destination | null = null;
  private queued = false;
  private pointers = new Map<number, { x: number; y: number }>();
  private moved = 0;
  private pinch = 0;
  /** The whole campus drawn once (pixels per metre in `baseScale`): what is shown while the view is moving. */
  private base: HTMLCanvasElement | ImageBitmap | null = null;
  private baseScale = 1;
  private settle = 0;

  get open() { return !this.el.hidden; }

  constructor(private data: CampusData, private dests: Destination[], private hooks: FullMapHooks) {
    const pts = data.buildings.flatMap(b => b.outer).concat(data.roads.flatMap(r => r.pts));
    this.box = { x0: Math.min(...pts.map(p => p[0])), y0: Math.min(...pts.map(p => p[1])), x1: Math.max(...pts.map(p => p[0])), y1: Math.max(...pts.map(p => p[1])) };
    $('minimap-wrap').addEventListener('click', () => this.show());
    $('bigmap-close').addEventListener('click', () => this.hide());
    $('bigmap-go').addEventListener('click', () => this.go());
    addEventListener('resize', () => { if (this.open) { this.size(); this.draw(); } });
    // Before the menus' own key handling: while the map is up, Esc and M close it and Enter dispatches.
    addEventListener('keydown', e => {
      if (!this.open) return;
      if (e.code === 'Escape' || e.code === 'KeyM') this.hide();
      else if (e.code === 'Enter' || e.code === 'NumpadEnter') this.go();
      else if (e.code === 'Equal' || e.code === 'NumpadAdd') this.zoom(1.3, innerWidth / 2, innerHeight / 2);
      else if (e.code === 'Minus' || e.code === 'NumpadSubtract') this.zoom(1 / 1.3, innerWidth / 2, innerHeight / 2);
      else if (e.code.startsWith('Arrow')) {
        const step = 90 / this.k;
        this.cx += e.code === 'ArrowRight' ? step : e.code === 'ArrowLeft' ? -step : 0;
        this.cy += e.code === 'ArrowUp' ? step : e.code === 'ArrowDown' ? -step : 0;
        this.clamp(); this.queue();
      }
      e.preventDefault();
      e.stopImmediatePropagation();
    }, { capture: true });
    const c = this.canvas;
    c.addEventListener('wheel', e => { e.preventDefault(); this.zoom(Math.exp(-e.deltaY * 0.0015), e.clientX, e.clientY); }, { passive: false });
    c.addEventListener('pointerdown', e => { c.setPointerCapture(e.pointerId); this.pointers.set(e.pointerId, { x: e.clientX, y: e.clientY }); this.moved = 0; this.pinch = 0; });
    c.addEventListener('pointermove', e => {
      const p = this.pointers.get(e.pointerId);
      if (!p) { this.setHover(this.at(e.clientX, e.clientY)); return; }
      const dx = e.clientX - p.x, dy = e.clientY - p.y;
      p.x = e.clientX; p.y = e.clientY;
      if (this.pointers.size === 2) {
        // Two fingers: the change in their distance apart zooms about the point between them.
        const [a, b] = [...this.pointers.values()], d = Math.hypot(a.x - b.x, a.y - b.y);
        if (this.pinch) this.zoom(d / this.pinch, (a.x + b.x) / 2, (a.y + b.y) / 2);
        this.pinch = d;
        this.moved = 99;
        return;
      }
      this.moved += Math.abs(dx) + Math.abs(dy);
      this.cx -= dx / this.k; this.cy += dy / this.k;
      this.clamp(); this.queue();
    });
    const up = (e: PointerEvent) => {
      if (!this.pointers.delete(e.pointerId)) return;
      this.pinch = 0;
      // A press that did not drag chooses the destination under it (or clears the choice).
      if (this.moved < 6 && e.type === 'pointerup') { this.chosen = this.at(e.clientX, e.clientY); this.info(); this.queue(); }
    };
    c.addEventListener('pointerup', up);
    c.addEventListener('pointercancel', up);
  }

  toggle() { if (this.open) this.hide(); else this.show(); }

  show() {
    if (this.open || !this.hooks.allowed()) return;
    this.el.hidden = false;
    this.size();
    // The whole campus, with room for the prompts along the bottom.
    const w = this.box.x1 - this.box.x0, h = this.box.y1 - this.box.y0;
    this.fit = Math.min(innerWidth / (w + 120), (innerHeight - 90) / (h + 120));
    this.k = this.fit;
    this.cx = (this.box.x0 + this.box.x1) / 2; this.cy = (this.box.y0 + this.box.y1) / 2 - 30 / this.k;
    const t = this.hooks.overlay().target;
    this.chosen = t ? this.dests.find(d => d.target[0] === t[0] && d.target[1] === t[1]) ?? null : null;
    this.hover = null;
    this.info();
    this.hooks.toggled(true);
    this.draw();
    // The moving picture is made now, while the map is still, not on the first drag.
    setTimeout(() => { if (this.open) this.picture(); }, 60);
  }

  hide() {
    if (!this.open) return;
    this.el.hidden = true;
    this.pointers.clear();
    this.hooks.toggled(false);
  }

  private go() { const d = this.chosen ?? this.hover; if (!d) return; this.hide(); this.hooks.pick(d.name); }

  private size() {
    const pr = Math.min(devicePixelRatio || 1, 2);
    this.canvas.width = Math.round(innerWidth * pr); this.canvas.height = Math.round(innerHeight * pr);
  }

  private clamp() {
    this.k = Math.max(this.fit * 0.8, Math.min(4, this.k));
    this.cx = Math.max(this.box.x0, Math.min(this.box.x1, this.cx));
    this.cy = Math.max(this.box.y0, Math.min(this.box.y1, this.cy));
  }

  /** Zooms by `f`, keeping the map point under screen point (sx, sy) where it is. */
  private zoom(f: number, sx: number, sy: number) {
    const wx = this.cx + (sx - innerWidth / 2) / this.k, wy = this.cy - (sy - innerHeight / 2) / this.k;
    this.k *= f;
    this.clamp();
    this.cx = wx - (sx - innerWidth / 2) / this.k; this.cy = wy + (sy - innerHeight / 2) / this.k;
    this.clamp();
    this.queue();
  }

  private screen(p: Pt): [number, number] { return [innerWidth / 2 + (p[0] - this.cx) * this.k, innerHeight / 2 - (p[1] - this.cy) * this.k]; }

  /** The destination at a screen point: inside its outline, or within a fingertip of its marker. */
  private at(sx: number, sy: number): Destination | null {
    const w: Pt = [this.cx + (sx - innerWidth / 2) / this.k, this.cy - (sy - innerHeight / 2) / this.k];
    let best: Destination | null = null, bd = 16 / this.k;
    for (const d of this.dests) {
      if (d.outlines.some(o => pointInRing(w, o))) return d;
      const dist = Math.hypot(d.target[0] - w[0], d.target[1] - w[1]);
      if (dist < bd) { bd = dist; best = d; }
    }
    return best;
  }

  private setHover(d: Destination | null) {
    if (d === this.hover) return;
    this.hover = d;
    this.canvas.style.cursor = d ? 'pointer' : 'grab';
    this.queue();
  }

  /** The chosen destination in the corner card, and whether Enter has anything to do. */
  private info() {
    const d = this.chosen;
    $('bigmap-name').textContent = d ? d.name : 'Campus map';
    $('bigmap-sub').textContent = d ? (d.kind === 'lot' ? 'Parking lot' : 'Building') + (this.touch ? ' · Open call takes you to it' : ' · Enter opens its call') : 'Choose a destination to open its call';
    $<HTMLButtonElement>('bigmap-go').disabled = !d;
  }

  /**
   * Redraws for a view that is changing: the next frame shows the ready-made picture of the
   * campus moved and scaled (one image, whatever the zoom), and once the view has been still
   * for a moment the campus is drawn again sharp for where it has come to rest.
   */
  private queue() {
    clearTimeout(this.settle);
    this.settle = window.setTimeout(() => { if (this.open) this.draw(); }, 160);
    if (this.queued) return;
    this.queued = true;
    requestAnimationFrame(() => { this.queued = false; if (this.open) this.draw(true); });
  }

  private picture() {
    if (this.base) return this.base;
    const pad = 400, w = this.box.x1 - this.box.x0 + pad * 2, h = this.box.y1 - this.box.y0 + pad * 2;
    this.baseScale = Math.min(2, (this.touch ? 2048 : 4096) / Math.max(w, h));
    const c = this.base = document.createElement('canvas');
    c.width = Math.ceil(w * this.baseScale); c.height = Math.ceil(h * this.baseScale);
    const g = c.getContext('2d', { willReadFrequently: this.touch })!, k = this.baseScale;
    g.fillStyle = '#31493a'; g.fillRect(0, 0, c.width, c.height);
    g.setTransform(k, 0, 0, -k, -(this.box.x0 - pad) * k, (this.box.y1 + pad) * k);
    paintCampus(g, this.data, k, 'full');
    // As a bitmap it stays on the graphics chip, so a drag does not send it there every frame.
    if (this.touch) createImageBitmap(c).then(b => { this.base = b; c.width = c.height = 0; }, () => { /* the canvas itself serves */ });
    return c;
  }

  private draw(moving = false) {
    const g = this.g, pr = this.canvas.width / innerWidth, k = this.k;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.fillStyle = '#31493a';
    g.fillRect(0, 0, this.canvas.width, this.canvas.height);
    // World metres (x east, y north) to canvas pixels.
    g.setTransform(k * pr, 0, 0, -k * pr, (innerWidth / 2 - this.cx * k) * pr, (innerHeight / 2 + this.cy * k) * pr);
    if (moving) {
      const pad = 400, img = this.picture();
      // The picture has north at the top; the world transform has y pointing north, so it is turned back over.
      g.save(); g.scale(1, -1);
      g.drawImage(img, this.box.x0 - pad, -(this.box.y1 + pad), img.width / this.baseScale, img.height / this.baseScale);
      g.restore();
    } else {
      // Sharp, and only what is on screen.
      const s = this.sharp, to = s ?? g;
      if (s) {
        s.canvas.width = this.canvas.width; s.canvas.height = this.canvas.height; // (also clears it)
        s.setTransform(g.getTransform());
      }
      paintCampus(to, this.data, k, 'full', { x: this.cx, y: this.cy, r: Math.hypot(innerWidth, innerHeight) / 2 / k });
      if (s) { g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(s.canvas, 0, 0); g.restore(); }
    }
    const o = this.hooks.overlay();
    const line = (pts: Pt[], color: string, px: number) => {
      g.strokeStyle = color; g.lineWidth = px / k; g.lineCap = g.lineJoin = 'round';
      g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.stroke();
    };
    if (o.route?.length) { line(o.route, 'rgba(10, 30, 20, 0.55)', 9); line(o.route, '#4ee6a4', 5); }
    if (o.trail?.length) line(o.trail, '#ff8a1f', 3.5);
    for (const d of [this.hover, this.chosen]) if (d) for (const ring of d.outlines) {
      g.beginPath(); ring.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath();
      g.fillStyle = d === this.chosen ? 'rgba(255, 138, 31, 0.55)' : 'rgba(255, 255, 255, 0.3)'; g.fill();
      g.strokeStyle = d === this.chosen ? '#ff8a1f' : '#fff'; g.lineWidth = 2.5 / k; g.stroke();
    }
    // Markers and labels are drawn in screen pixels so they keep their size at any zoom.
    g.setTransform(pr, 0, 0, pr, 0, 0);
    const near = k > this.fit * 2.2;
    g.textAlign = 'center'; g.textBaseline = 'middle';
    for (const d of this.dests) {
      const [x, y] = this.screen(d.target);
      if (x < -40 || y < -40 || x > innerWidth + 40 || y > innerHeight + 40) continue;
      const on = d === this.chosen || d === this.hover;
      g.beginPath(); g.arc(x, y, on ? 7 : 4.5, 0, Math.PI * 2);
      g.fillStyle = d.kind === 'lot' ? '#3d6fd6' : '#5b46d8'; g.fill();
      g.lineWidth = 1.5; g.strokeStyle = 'rgba(255, 255, 255, 0.9)'; g.stroke();
      if (d.kind === 'lot' && near) { g.fillStyle = '#fff'; g.font = '700 8px Barlow, system-ui'; g.fillText('P', x, y + 0.5); }
    }
    // A label that would cover one already drawn is left out (it shows when pointed at).
    const taken: [number, number, number, number][] = [];
    const label = (d: Destination, strong: boolean) => {
      const [x, y] = this.screen(d.target);
      g.font = `${strong ? 700 : 600} ${strong ? 15 : 12}px Barlow, system-ui`;
      const w = g.measureText(d.name).width + (strong ? 18 : 10), h = strong ? 26 : 18;
      const box: [number, number, number, number] = [x - w / 2, y - h - 12, x + w / 2, y - 12];
      if (!strong && taken.some(t => box[0] < t[2] + 4 && box[2] > t[0] - 4 && box[1] < t[3] + 3 && box[3] > t[1] - 3)) return;
      taken.push(box);
      g.fillStyle = strong ? 'rgba(0, 0, 0, 0.88)' : 'rgba(12, 22, 16, 0.62)';
      g.fillRect(x - w / 2, y - h - 12, w, h);
      g.fillStyle = '#fff'; g.fillText(d.name, x, y - h / 2 - 11.5);
    };
    if (this.chosen) label(this.chosen, true);
    if (this.hover && this.hover !== this.chosen) label(this.hover, true);
    if (near) for (const d of this.dests) if (d !== this.chosen && d !== this.hover) label(d, false);
    if (o.target) {
      const [x, y] = this.screen(o.target);
      g.beginPath(); g.arc(x, y, 10, 0, Math.PI * 2); g.fillStyle = '#ff3b30'; g.fill(); g.lineWidth = 3; g.strokeStyle = '#fff'; g.stroke();
    }
    // The cart: a white arrow pointing the way it faces.
    const pose = this.hooks.pose(), [px, py] = this.screen([pose.x, pose.y]);
    g.save();
    g.translate(px, py); g.rotate(-pose.heading);
    g.beginPath(); g.moveTo(0, -17); g.lineTo(12, 13); g.lineTo(0, 6); g.lineTo(-12, 13); g.closePath();
    g.fillStyle = '#fff'; g.strokeStyle = 'rgba(0, 0, 0, 0.75)'; g.lineWidth = 2.5; g.lineJoin = 'round'; g.stroke(); g.fill();
    g.restore();
  }
}

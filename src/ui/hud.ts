// HUD: speedometer, status buttons, minimap (with route and target) and the location under it,
// performance monitor and help.
import type { CampusData, Pt } from '../world/campusData.ts';
import { DRIVABLE, PATHS } from '../world/campusData.ts';
import { centroid } from '../world/geometry.ts';
import { pointInRing, distToRing } from '../world/spatial.ts';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

export interface MapOverlay { target?: Pt; route?: Pt[]; trail?: Pt[] }

export class Hud {
  private speedEl = $('speed-value');
  private arc = document.getElementById('speed-arc') as unknown as SVGPathElement;
  private needle = document.getElementById('speed-needle') as unknown as SVGLineElement;
  private gears = [...document.querySelectorAll<HTMLElement>('#gear-strip span')];
  private statusEl = $('status');
  private locName = $('loc-name');
  private locSub = $('loc-sub');
  private perfEl = $('perf');
  private helpEl = $('help');
  private mapCanvas = $<HTMLCanvasElement>('minimap');
  private mapWrap = $('minimap-wrap');
  private toastEl = $('toast');
  private toastTimer = 0;
  readonly mapImage: HTMLCanvasElement;
  readonly bounds: { minX: number; maxY: number };
  readonly MAP_SCALE = 0.6; // px per meter in the pre-rendered map
  private named: { name: string; ring: Pt[]; c: Pt; r: number }[];
  /** Called when a status button is clicked (lights, siren, horn, headlights). */
  onChip: (id: string) => void = () => {};
  private nearTimer = 0;
  private lastStatus = '';
  // Last values written to the page: the DOM is only touched when one changes.
  private shown = { mph: '', arc: '', needle: '', gear: '', compass: '', target: '' };
  overlay: MapOverlay = {};

  constructor(private data: CampusData) {
    this.named = data.buildings.filter(b => b.name).map(b => {
      const c = centroid(b.outer);
      const r = Math.max(...b.outer.map(p => Math.hypot(p[0] - c[0], p[1] - c[1])));
      return { name: /^\d+$/.test(b.name!) ? `University Village Building ${b.name}` : b.name!, ring: b.outer, c, r };
    }).filter(n => !/Mail$/.test(n.name));
    this.statusEl.addEventListener('click', e => { const id = (e.target as HTMLElement).closest<HTMLElement>('[data-id]')?.dataset.id; if (id) this.onChip(id); });
    const pts = data.buildings.flatMap(b => b.outer).concat(data.roads.flatMap(r => r.pts));
    const minX = Math.min(...pts.map(p => p[0])) - 50, maxX = Math.max(...pts.map(p => p[0])) + 50;
    const minY = Math.min(...pts.map(p => p[1])) - 50, maxY = Math.max(...pts.map(p => p[1])) + 50;
    this.bounds = { minX, maxY };
    this.mapImage = this.renderMap(Math.ceil((maxX - minX) * this.MAP_SCALE), Math.ceil((maxY - minY) * this.MAP_SCALE));
    this.buildTicks();
    this.buildCompass();
    addEventListener('resize', () => { this.compassWidth = 0; this.mapPx = 0; });
  }

  /** Compass strip: a tick every 5 degrees, bearings every 15 and cardinal letters, laid out over -360..720 so it wraps. */
  private static readonly PX_PER_DEG = 4;
  private compassStrip = $('compass-strip');
  private compassTarget = $('compass-target');
  /** Width of the compass window, read once and again after a resize (reading it every frame forces a layout). */
  private compassWidth = 0;
  private buildCompass() {
    const names: Record<number, string> = { 0: 'N', 45: 'NE', 90: 'E', 135: 'SE', 180: 'S', 225: 'SW', 270: 'W', 315: 'NW' };
    let html = '';
    for (let d = -360; d <= 720; d += 5) {
      const n = ((d % 360) + 360) % 360;
      const label = names[n] ?? (n % 15 === 0 ? String(n) : '');
      const cls = names[n] ? 'mj card' : n % 15 === 0 ? 'mj' : '';
      html += `<span class="${cls}" style="left:${d * Hud.PX_PER_DEG}px"><b>${label}</b></span>`;
    }
    this.compassStrip.innerHTML = html;
  }

  /** The dial runs from lower left, over the top, to lower right: degrees clockwise from east. */
  private static readonly DIAL = { from: 135, sweep: 235, max: 25 };
  /** Speedometer ticks every mph from 0 to 25 along the dial, labels every 5. */
  private buildTicks() {
    const g = document.getElementById('ticks')!;
    const ns = 'http://www.w3.org/2000/svg';
    for (let mph = 0; mph <= 25; mph += 1) {
      const a = (Hud.DIAL.from + (mph / Hud.DIAL.max) * Hud.DIAL.sweep) * Math.PI / 180;
      const major = mph % 5 === 0;
      const r0 = major ? 84 : 90, r1 = 97;
      const l = document.createElementNS(ns, 'line');
      l.setAttribute('x1', String(120 + Math.cos(a) * r0)); l.setAttribute('y1', String(120 + Math.sin(a) * r0));
      l.setAttribute('x2', String(120 + Math.cos(a) * r1)); l.setAttribute('y2', String(120 + Math.sin(a) * r1));
      if (major) l.setAttribute('class', 'major');
      g.appendChild(l);
      if (major) {
        const t = document.createElementNS(ns, 'text');
        t.setAttribute('x', String(120 + Math.cos(a) * 69)); t.setAttribute('y', String(120 + Math.sin(a) * 69));
        t.textContent = String(mph);
        g.appendChild(t);
      }
    }
  }

  private renderMap(w: number, h: number) {
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    const g = c.getContext('2d')!;
    const s = this.MAP_SCALE;
    g.fillStyle = MAP_COLORS.mini.ground; g.fillRect(0, 0, w, h);
    // World metres (x east, y north) to image pixels.
    g.setTransform(s, 0, 0, -s, -this.bounds.minX * s, this.bounds.maxY * s);
    paintCampus(g, this.data, s, 'mini');
    return c;
  }

  update(o: { speedMS: number; gear: string; x: number; z: number; heading: number; lights: boolean; siren: boolean; horn: boolean; headlights: boolean; camera: string; lat: number; lon: number }, dt: number) {
    const mph = Math.abs(o.speedMS) * 2.23694;
    const sh = this.shown;
    const mphText = mph.toFixed(0), arc = `${(Math.min(1, mph / 25) * 100).toFixed(1)} 100`;
    if (mphText !== sh.mph) this.speedEl.textContent = sh.mph = mphText;
    if (arc !== sh.arc) this.arc.setAttribute('stroke-dasharray', sh.arc = arc);
    const needle = `rotate(${(Hud.DIAL.from + Math.min(1, mph / Hud.DIAL.max) * Hud.DIAL.sweep).toFixed(1)} 120 120)`;
    if (needle !== sh.needle) this.needle.setAttribute('transform', sh.needle = needle);
    if (o.gear !== sh.gear) { sh.gear = o.gear; for (const s of this.gears) s.classList.toggle('on', s.dataset.g === o.gear); }
    const st = `${o.lights}${o.siren}${o.horn}${o.headlights}`;
    if (st !== this.lastStatus) {
      this.lastStatus = st;
      // Icon buttons; the state is carried by colour and aria-pressed, the name by the label.
      const chip = (id: string, label: string, on: boolean, key: string) =>
        `<button data-id="${id}" class="${on ? 'on' : ''}" aria-pressed="${on}" aria-label="${label} (${key})" title="${label} · ${key}"><svg><use href="#i-${id}" /></svg></button>`;
      this.statusEl.innerHTML = [
        chip('lights', 'Emergency lights', o.lights, 'L'), chip('siren', 'Siren', o.siren, 'H'), chip('horn', 'Horn', o.horn, 'B'),
        chip('headlights', 'Headlights', o.headlights, 'K'),
      ].join('');
    }
    // Compass: bearing of travel (clockwise from north), and the destination's bearing when shown.
    const bearing = ((-o.heading * 180 / Math.PI) % 360 + 360) % 360;
    const strip = `translateX(${(-bearing * Hud.PX_PER_DEG).toFixed(1)}px)`;
    if (strip !== sh.compass) this.compassStrip.style.transform = sh.compass = strip;
    const t = this.overlay.target;
    if (t) {
      const tb = Math.atan2(t[0] - o.x, t[1] + o.z) * 180 / Math.PI;
      const diff = ((tb - bearing + 540) % 360) - 180;
      if (!this.compassWidth) this.compassWidth = this.compassStrip.parentElement!.clientWidth;
      const half = this.compassWidth / 2 / Hud.PX_PER_DEG - 4;
      const left = `calc(50% + ${(Math.max(-half, Math.min(half, diff)) * Hud.PX_PER_DEG).toFixed(1)}px)`;
      if (left !== sh.target) { this.compassTarget.hidden = false; this.compassTarget.style.left = sh.target = left; }
    } else if (sh.target) { sh.target = ''; this.compassTarget.hidden = true; }
    this.nearTimer -= dt;
    if (this.nearTimer <= 0) {
      this.nearTimer = 0.4;
      const p: Pt = [o.x, -o.z];
      // Distance to each building's walls (0 inside), not to an approximate circle.
      let best = '', bd = Infinity;
      for (const n of this.named) {
        if (Math.hypot(n.c[0] - p[0], n.c[1] - p[1]) - n.r > bd) continue;
        const d = polyDist(p, n.ring);
        if (d < bd) { bd = d; best = n.name; }
      }
      this.locName.textContent = best;
      this.locSub.textContent = `${bd === 0 ? 'Inside' : bd < 25 ? 'Beside' : `${Math.round(bd)} m from`} · ${o.lat.toFixed(5)}°, ${o.lon.toFixed(5)}°`;
    }
    if (this.toastTimer > 0) { this.toastTimer -= dt; if (this.toastTimer <= 0) this.toastEl.hidden = true; }
    // Every frame, so the map turns and slides as smoothly as the picture (only what is on
    // the disc is drawn, a few dozen shapes).
    this.drawMinimap(o.x, -o.z, o.heading);
  }

  toast(msg: string, secs = 2.5) { this.toastEl.textContent = msg; this.toastEl.hidden = false; this.toastTimer = secs; }

  /** Minimap scale: CSS pixels per metre on the 240-unit disc (about 130 m from the cart to the rim). */
  private static readonly MINI_SCALE = 0.9;
  /** How far down the disc its flat top is cut, as a fraction of its height (matches the style sheet). */
  private static readonly MINI_CUT = 0.12;
  /** Pixel size of the minimap canvas: its size on screen times the display's pixel ratio. */
  private mapPx = 0;

  /**
   * The minimap is drawn from the map data itself every time, at the screen's own resolution
   * (not a stretched picture of the campus), turned so the cart's heading is up. Only what lies
   * within the disc is drawn.
   */
  private drawMinimap(x: number, y: number, heading: number) {
    if (this.mapWrap.hidden) return;
    const c = this.mapCanvas, g = c.getContext('2d')!;
    if (!this.mapPx) {
      this.mapPx = Math.max(160, Math.round((c.clientWidth || 240) * Math.min(devicePixelRatio || 1, 2.5)));
      c.width = c.height = this.mapPx;
    }
    // Markers are laid out on a 240-unit disc; `u` scales that to the canvas.
    const W = 240, H = 240, u = this.mapPx / W, k = Hud.MINI_SCALE * u;
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.fillStyle = MAP_COLORS.mini.ground;
    g.fillRect(0, 0, this.mapPx, this.mapPx);
    // World metres to canvas pixels: the cart at the centre, its heading up.
    g.translate(this.mapPx / 2, this.mapPx / 2);
    g.rotate(heading);
    g.scale(k, -k);
    g.translate(-x, -y);
    paintCampus(g, this.data, k, 'mini', { x, y, r: W / 2 / Hud.MINI_SCALE + 8 });
    const line = (pts: Pt[], color: string, w: number) => {
      g.strokeStyle = color; g.lineWidth = w * u / k; g.lineCap = g.lineJoin = 'round';
      g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.stroke();
    };
    if (this.overlay.route?.length) line(this.overlay.route, 'rgba(78,230,164,0.95)', 5);
    if (this.overlay.trail?.length) line(this.overlay.trail, 'rgba(255,138,31,0.9)', 3);
    g.setTransform(u, 0, 0, u, 0, 0);
    // Target: on the map, or pinned to the rim in its direction.
    if (this.overlay.target) {
      const dx = (this.overlay.target[0] - x) * Hud.MINI_SCALE, dy = -(this.overlay.target[1] - y) * Hud.MINI_SCALE;
      const rx = dx * Math.cos(heading) - dy * Math.sin(heading), ry = dx * Math.sin(heading) + dy * Math.cos(heading);
      const d = Math.hypot(rx, ry), R = W / 2 - 14, f = d > R ? R / d : 1;
      g.fillStyle = '#ff3b30'; g.strokeStyle = '#fff'; g.lineWidth = 2;
      g.beginPath(); g.arc(W / 2 + rx * f, H / 2 + ry * f, 7, 0, Math.PI * 2); g.fill(); g.stroke();
    }
    // The cart: an orange arrowhead with a white heart, always pointing up.
    g.lineJoin = 'round';
    g.fillStyle = '#ff8a1f'; g.strokeStyle = 'rgba(0,0,0,0.6)'; g.lineWidth = 2;
    g.beginPath(); g.moveTo(W / 2, H / 2 - 13); g.lineTo(W / 2 + 10, H / 2 + 11); g.lineTo(W / 2, H / 2 + 5); g.lineTo(W / 2 - 10, H / 2 + 11); g.closePath(); g.stroke(); g.fill();
    g.fillStyle = '#fff';
    g.beginPath(); g.moveTo(W / 2, H / 2 - 5); g.lineTo(W / 2 + 4.5, H / 2 + 6); g.lineTo(W / 2, H / 2 + 3); g.lineTo(W / 2 - 4.5, H / 2 + 6); g.closePath(); g.fill();
    // North, on the rim: a white N on a black tab. The top of the disc is cut flat (see the
    // style sheet); there the tab slides along just under the cut.
    const nx = W / 2 + Math.sin(heading) * (W / 2 - 17), ny = H / 2 - Math.cos(heading) * (W / 2 - 17);
    g.save(); g.translate(nx, Math.max(ny, H * Hud.MINI_CUT + 13));
    g.fillStyle = '#000'; g.fillRect(-10, -9, 20, 18);
    g.fillStyle = '#fff'; g.font = 'italic 700 14px Barlow, system-ui'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('N', 0, 1);
    g.restore();
  }

  togglePerf() { this.perfEl.hidden = !this.perfEl.hidden; }
  toggleHelp() { this.helpEl.hidden = !this.helpEl.hidden; }
  get perfVisible() { return !this.perfEl.hidden; }
  setPerf(lines: [string, string][]) { this.perfEl.innerHTML = lines.map(([k, v]) => `<div><span>${k}</span><b>${v}</b></div>`).join(''); }
}

/** Map colours: the minimap is near-black with pale roads; the full map is green ground with light buildings. */
const MAP_COLORS = {
  mini: { ground: '#0e1011', grass: '#141716', parking: '#1b1e1f', plaza: '#232627', water: '#12303f', road: '#c4c8cc', path: '#63686c', building: '#34383a', named: '#454a4c' },
  full: { ground: '#31493a', grass: '#3d5b45', parking: '#4d5a55', plaza: '#6d7268', water: '#2b5d7c', road: '#e8eae6', path: '#a9b3a4', building: '#b9b6a8', named: '#f1eee4' },
};

/** Bounding boxes of the map's outlines and lines, worked out once each (for drawing only what is in view). */
const boxes = new WeakMap<Pt[], [number, number, number, number]>();
function boxOf(pts: Pt[]) {
  let b = boxes.get(pts);
  if (!b) {
    b = [Infinity, Infinity, -Infinity, -Infinity];
    for (const p of pts) { if (p[0] < b[0]) b[0] = p[0]; if (p[1] < b[1]) b[1] = p[1]; if (p[0] > b[2]) b[2] = p[0]; if (p[1] > b[3]) b[3] = p[1]; }
    boxes.set(pts, b);
  }
  return b;
}

/**
 * Draws the campus (areas, walks, roads, buildings) into a canvas whose transform already maps
 * world metres (x east, y north) to pixels at `scale` pixels per metre. With `view`, only what
 * comes within `r` metres of (x, y) is drawn.
 */
export function paintCampus(g: CanvasRenderingContext2D, data: CampusData, scale: number, theme: keyof typeof MAP_COLORS, view?: { x: number; y: number; r: number }) {
  const col = MAP_COLORS[theme];
  const seen = (pts: Pt[], pad = 0) => {
    if (!view) return true;
    const b = boxOf(pts), r = view.r + pad;
    return b[0] < view.x + r && b[2] > view.x - r && b[1] < view.y + r && b[3] > view.y - r;
  };
  const poly = (ring: Pt[]) => { g.beginPath(); ring.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.closePath(); };
  for (const a of data.areas) {
    if (!seen(a.outer)) continue;
    g.fillStyle = a.kind === 'water' || a.kind === 'pool' ? col.water : a.kind === 'parking' ? col.parking : a.kind === 'plaza' ? col.plaza : col.grass;
    poly(a.outer); g.fill();
  }
  g.lineCap = g.lineJoin = 'round';
  // Walks under roads; roads drawn a little wider than life so they read as the network.
  for (const pass of [0, 1]) for (const r of data.roads) {
    const drive = DRIVABLE.has(r.cls);
    if (!drive && !PATHS.has(r.cls)) continue;
    if ((pass === 1) !== drive || !seen(r.pts, r.w)) continue;
    g.strokeStyle = drive ? col.road : col.path;
    g.lineWidth = Math.max(drive ? 2.6 / scale : 1.1 / scale, r.w * (drive ? 1.25 : 0.8));
    g.beginPath(); r.pts.forEach((p, i) => (i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]))); g.stroke();
  }
  for (const b of data.buildings) {
    if (!seen(b.outer)) continue;
    g.fillStyle = b.name && !/^\d+$/.test(b.name) ? col.named : col.building; poly(b.outer); g.fill();
  }
}

/** Distance to a building's walls: 0 inside it. */
function polyDist(p: Pt, r: Pt[]) {
  return pointInRing(p, r) ? 0 : distToRing(p, r);
}

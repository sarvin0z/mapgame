// Dispatch (main and pause menu), the call card in play, and the run result.
// Runs are presented as dispatch calls to a destination: its name and code, the drive
// distance along the campus network and an estimated drive time. A run ends on arrival.
// Talks to the game through callbacks; holds no game state.
import type { Destination, RouteChallenge, RunResult } from '../gameplay/routeChallenge.ts';
import { BUILDING_CODES } from '../gameplay/routeChallenge.ts';
import type { Pt } from '../world/campusData.ts';
import { ControlsPane } from './controlsPane.ts';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

export interface MenuHooks {
  free(): void;
  /** One destination, an ordered list of stops, or random (`stops` random stops). */
  start(dest?: string | string[], stops?: number): void;
  /** Free roam, with the cart moved to the named destination. */
  teleport(dest: string): void;
  quality(q: string): void;
  time(t: string): void;
  menuOpen(open: boolean): void;
  /** Map position the cart deploys from (for call distances). */
  deployPoint(): Pt;
  /** Leave the cart for photo mode (the free camera). */
  photo(): void;
  /** Feedback sound for a menu or run event. */
  cue?(kind: 'count' | 'go' | 'good' | 'bad' | 'stop' | 'done' | 'tap' | 'toggle' | 'crash' | 'person'): void;
  /** A photo of the destination rendered from the game, as an image URL. */
  thumb?(d: Destination): Promise<string | null>;
}

interface Call { dest: Destination; dist: number | null }

const REFERENCE_SPEED = 7; // m/s, the pace the Route Challenge rewards
const rnd = () => { const a = new Uint32Array(1); crypto.getRandomValues(a); return a[0] / 2 ** 32; };

/**
 * Short location code: the official building code where there is one ("Activity Center" -> "AB"),
 * else "Lot M East" -> "M EAST", "University Village Building 11" -> "UV11", "Comets LANding" -> "CL".
 */
export function locationCode(name: string) {
  if (BUILDING_CODES[name]) return BUILDING_CODES[name];
  const uv = name.match(/^University Village Building (\d+)/);
  if (uv) return 'UV' + uv[1];
  if (/^Lot /.test(name)) return name.slice(4).toUpperCase();
  const words = name.replace(/[^A-Za-z0-9 ]/g, ' ').split(/\s+/).filter(w => w && !/^(and|of|the|for|at|jr)$/i.test(w));
  return words.map(w => (/^\d+$/.test(w) ? w : w[0].toUpperCase())).join('').slice(0, 5);
}

function difficulty(m: number | null) { return m === null ? '—' : m < 500 ? 'Beginner' : m < 1100 ? 'Intermediate' : 'Advanced'; }
function miles(m: number) { return (m / 1609.34).toFixed(m < 1609 ? 2 : 1) + ' mi'; }
function mmss(s: number) { const t = Math.round(s), m = Math.floor(t / 60), r = t - m * 60; return `${m}:${String(r).padStart(2, '0')}`; }
/** m:ss.d, rounded once so 69.96 s reads 1:10.0 (not 1:010.0). */
export function fmt(t: number) { const d = Math.round(t * 10), m = Math.floor(d / 600), s = (d - m * 600) / 10; return `${m}:${s.toFixed(1).padStart(4, '0')}`; }
/** Restarts a CSS animation class on an element. */
function replay(el: Element, cls: string) { el.classList.remove(cls); void (el as HTMLElement).offsetWidth; el.classList.add(cls); }

export class Menus {
  private menu = $('menu');
  private controls = new ControlsPane();
  private result = $('result');
  private list = $('dest-list');
  private search = $<HTMLInputElement>('dest-search');
  private assist = $<HTMLInputElement>('assist');
  private card = $('callcard');
  private cd = $('countdown');
  private calls: Call[] = [];
  private selected: Call | null = null;
  private thumbs = new Map<string, string>();
  private thumbQueue: Promise<unknown> = Promise.resolve();
  lastDest: string | string[] | undefined;
  lastStops = 1;
  private picking = false;
  private stops: string[] = [];
  private shownDest = '';
  private shownEvent = '';
  private shownCount = '';
  started = false;

  constructor(private rc: RouteChallenge, private hooks: MenuHooks) {
    const act = (a: string) => {
      if (a === 'free') { this.close(); hooks.free(); }
      if (a === 'photo') { this.close(); hooks.photo(); }
      if (a === 'start' && this.selected) this.startCall(this.selected);
      if (a === 'reroll') this.newCalls();
      if (a === 'teleport' && this.selected) { this.close(); hooks.teleport(this.selected.dest.name); }
      // Random destination (Any location tab): a fresh call somewhere not trivially close, selected
      // in the brief panel and scrolled into view in the list.
      if (a === 'random-dest') {
        const from = this.hooks.deployPoint();
        const pool = this.rc.destinations.filter(d => this.rc.distanceTo(d, from) > 150);
        const d = pool[Math.floor(rnd() * pool.length)];
        if (d) {
          const c = this.makeCall(d);
          this.select(c);
          this.search.value = '';
          this.renderList();
          const li = [...this.list.querySelectorAll<HTMLElement>('[data-name]')].find(el => el.dataset.name === d.name);
          li?.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
        }
      }
      if (a === 'retry') { this.close(); hooks.start(this.lastDest ?? rc.result?.legs.map(l => l.name), this.lastStops); }
      if (a === 'next') { this.newCalls(); this.startCall(this.calls[0]); }
      if (a === 'dispatch') { this.result.hidden = true; this.open(); }
      if (a === 'multi-random') {
        const n = Math.max(2, Math.min(10, Number($<HTMLInputElement>('multi-count').value) || 3));
        this.close(); this.lastDest = undefined; this.lastStops = n; hooks.start(undefined, n);
      }
      if (a === 'multi-choose') { this.picking = true; this.stops = []; this.search.value = ''; this.renderStops(); this.tab('locations'); this.search.focus(); }
      if (a === 'multi-cancel') { this.picking = false; this.stops = []; this.renderStops(); }
      if (a === 'multi-start' && this.stops.length) {
        const s = this.stops.slice();
        this.picking = false; this.stops = []; this.renderStops();
        this.close(); this.lastDest = s; this.lastStops = s.length; hooks.start(s);
      }
      if (a === 'resume') this.close();
    };
    document.addEventListener('click', e => {
      const b = (e.target as HTMLElement).closest<HTMLElement>('[data-action],[data-view],[data-tab]');
      if (!b || !(this.menu.contains(b) || this.result.contains(b))) return;
      if (b.dataset.action) act(b.dataset.action);
      else if (b.dataset.view && b.classList.contains('nav')) this.view(b.dataset.view);
      else if (b.dataset.tab && b.getAttribute('role') === 'tab') this.tab(b.dataset.tab);
    });
    this.search.addEventListener('input', () => this.renderList());
    $('dest-clear').addEventListener('click', () => { this.search.value = ''; this.renderList(); this.search.focus(); });
    $<HTMLSelectElement>('quality-select').addEventListener('change', e => hooks.quality((e.target as HTMLSelectElement).value));
    $<HTMLSelectElement>('time-select').addEventListener('change', e => hooks.time((e.target as HTMLSelectElement).value));
    $<HTMLSelectElement>('start-select').addEventListener('change', () => { this.updateDeploy(); this.newCalls(); });
    addEventListener('keydown', e => {
      const at = document.activeElement as HTMLElement | null;
      const screen = !this.result.hidden ? this.result : !this.menu.hidden ? this.menu : null;
      // The arrow keys (and so a controller's stick and D-pad) move round the screen.
      if (screen && e.code.startsWith('Arrow') && this.arrow(screen, at, e.code)) { e.preventDefault(); return; }
      if (e.code === 'Enter' && screen === this.menu) {
        if (at instanceof HTMLInputElement) { if (at.type === 'checkbox') { at.click(); e.preventDefault(); } return; }
        // Enter on a destination, or with nothing else in focus, starts the call.
        const row = at?.closest<HTMLElement>('#dest-list button');
        if (row && !this.picking) {
          const d = this.rc.destinations.find(x => x.name === row.dataset.name);
          if (d) { this.startCall(this.selected?.dest === d ? this.selected : this.makeCall(d)); e.preventDefault(); }
          return;
        }
        if (this.selected && !at?.closest('button, a, select') && !$('brief').hidden) { this.startCall(this.selected); return; }
      }
      if (e.code !== 'Escape' || !this.started) return;
      if (!this.result.hidden) { this.result.hidden = true; this.open(); return; }
      if (this.menu.hidden) this.open(); else this.close();
    });
    this.updateDeploy();
    this.newCalls();
    this.renderList();
  }

  /**
   * One arrow press on a menu or the result: up and down move the focus, left and right change a
   * list or slider in focus and otherwise move too. False when the key belongs to a text field.
   */
  private arrow(screen: HTMLElement, at: HTMLElement | null, code: string) {
    const side = code === 'ArrowLeft' || code === 'ArrowRight', d = code === 'ArrowDown' || code === 'ArrowRight' ? 1 : -1;
    if (side && at instanceof HTMLInputElement && (at.type === 'text' || at.type === '' || at.id === 'dest-search')) return false;
    if (side && (at instanceof HTMLSelectElement || at instanceof HTMLInputElement && (at.type === 'range' || at.type === 'number'))) {
      if (at instanceof HTMLSelectElement) at.selectedIndex = (at.selectedIndex + d + at.options.length) % at.options.length;
      else if (d > 0) at.stepUp(at.type === 'range' ? 5 : 1); else at.stepDown(at.type === 'range' ? 5 : 1);
      at.dispatchEvent(new Event('input', { bubbles: true }));
      at.dispatchEvent(new Event('change', { bubbles: true }));
      return true;
    }
    const all = [...screen.querySelectorAll<HTMLElement>('button, input, select, .ctl')]
      .filter(el => el.getClientRects().length && !(el as HTMLButtonElement).disabled);
    const i = at ? all.indexOf(at) : -1;
    all[i < 0 ? 0 : Math.max(0, Math.min(all.length - 1, i + d))]?.focus();
    return true;
  }

  /** Restarts a run over the given stops from the deploy point (Backspace during a call). */
  restart(stops: string[]) { this.close(); this.lastDest = stops; this.lastStops = stops.length; this.hooks.start(stops.length === 1 ? stops[0] : stops, stops.length); }
  /** True while the first-drive controls card is up (the countdown waits for it). */
  get tipOpen() { return !$('first-tip').hidden; }

  /**
   * Settings and dispatch choices kept between visits: deploy point, graphics, the route and
   * beam aids, and the destination marker. Applied once the game has started.
   */
  restoreSettings() {
    const ids = ['start-select', 'quality-select', 'camera-select', 'assist', 'show-beam', 'show-target'];
    let saved: Record<string, string | boolean> = {};
    try { saved = JSON.parse(localStorage.getItem('utd-ems-settings') ?? '{}'); } catch { /* storage unavailable */ }
    for (const id of ids) {
      const el = $<HTMLInputElement>(id);
      if (id in saved) { if (el.type === 'checkbox') el.checked = !!saved[id]; else if ([...(el as unknown as HTMLSelectElement).options].some(o => o.value === saved[id])) el.value = String(saved[id]); }
      el.addEventListener('change', () => {
        saved[id] = el.type === 'checkbox' ? el.checked : el.value;
        try { localStorage.setItem('utd-ems-settings', JSON.stringify(saved)); } catch { /* storage unavailable */ }
      });
    }
    this.updateDeploy();
    this.hooks.quality($<HTMLSelectElement>('quality-select').value);
    if ('start-select' in saved) { this.newCalls(); this.renderList(); }
  }

  get assisted() { return this.assist.checked; }
  get showTarget() { return $<HTMLInputElement>('show-target').checked; }
  get showBeam() { return $<HTMLInputElement>('show-beam').checked; }
  /** Shows the given time of day in the selector (e.g. one set from the URL). */
  setTime(t: string) { $<HTMLSelectElement>('time-select').value = t; }
  get startKey() { return $<HTMLSelectElement>('start-select').value; }
  get isOpen() { return !this.menu.hidden || !this.result.hidden; }

  open() {
    this.menu.hidden = false;
    $('resume-btn').hidden = !this.started;
    // Assists are fixed for a run once it starts; while paused, changes apply to the next call.
    const active = this.rc.phase === 'running' || this.rc.phase === 'countdown';
    $('assist-note').hidden = !active;
    replay(this.menu, 'enter');
    document.body.classList.add('menu-open');
    this.hooks.menuOpen(true);
    // The selected destination's row, in view in the list.
    requestAnimationFrame(() => this.list.querySelector<HTMLElement>('button.on')?.scrollIntoView({ block: 'nearest' }));
  }
  /** Opens dispatch on the settings page (from the title screen). */
  showSettings() { if (this.menu.hidden) this.open(); this.view('settings'); }
  /** Opens dispatch with a call to the named destination chosen (picked on the full map). */
  showCall(name: string) {
    this.open();
    this.view('dispatch');
    this.picking = false; this.stops = []; this.renderStops();
    this.search.value = '';
    this.tab('locations');
    const d = this.rc.destinations.find(x => x.name === name);
    if (d) { this.select(this.makeCall(d)); this.renderList(); }
    requestAnimationFrame(() => this.list.querySelector<HTMLElement>('button.on')?.scrollIntoView({ block: 'nearest' }));
  }
  /** Opens dispatch on the controls page (F1). */
  showControls() { if (this.menu.hidden) this.open(); this.view('controls'); }
  close() { this.showFirstDriveTip(); this.view('dispatch'); this.menu.hidden = true; this.result.hidden = true; this.started = true; document.body.classList.remove('menu-open'); this.hooks.menuOpen(false); }

  private view(v: string) {
    for (const n of this.menu.querySelectorAll<HTMLElement>('.nav[data-view]')) n.classList.toggle('on', n.dataset.view === v);
    for (const el of this.menu.querySelectorAll<HTMLElement>('.view')) el.hidden = el.dataset.view !== v;
    if (v === 'controls') this.controls.show();
  }

  private tab(t: string) {
    for (const b of this.menu.querySelectorAll<HTMLElement>('[role="tab"]')) { b.classList.toggle('on', b.dataset.tab === t); b.setAttribute('aria-selected', String(b.dataset.tab === t)); }
    for (const p of this.menu.querySelectorAll<HTMLElement>('.tabpanel')) p.hidden = p.dataset.tab !== t;
    $('reroll').hidden = t !== 'locations';
    if (t === 'locations') this.renderList();
    this.syncBriefMode();
  }

  private updateDeploy() { $('deploy-label').textContent = this.startKey === 'sg' ? 'Safety and Grounds' : 'the apartment'; }

  private makeCall(dest: Destination): Call {
    const r = this.rc.routeTo(this.hooks.deployPoint(), dest);
    return { dest, dist: r ? r.length : null };
  }

  /** Six open calls: random destinations, uniformly drawn, none trivially close to the deploy point. */
  private newCalls() {
    const from = this.hooks.deployPoint();
    const pool = this.rc.destinations.filter(d => this.rc.distanceTo(d, from) > 150);
    const order = pool.map(d => ({ d, k: rnd() })).sort((a, b) => a.k - b.k).map(x => x.d);
    this.calls = order.slice(0, 6).map(d => this.makeCall(d));
    this.select(this.calls[0] ?? null);
  }

  /** Thumbnails render one at a time (each is a full frame of the campus). */
  private loadThumb(d: Destination, img: HTMLImageElement) {
    // Which destination this picture is for now: the brief's one <img> is reused, and a photo
    // that arrives after another destination was chosen must not land in it.
    img.dataset.dest = d.name;
    const hit = this.thumbs.get(d.name);
    if (hit) { img.src = hit; img.classList.remove('loading'); return; }
    img.removeAttribute('src');
    img.classList.add('loading');
    if (!this.hooks.thumb) return;
    this.thumbQueue = this.thumbQueue.then(async () => {
      const url = this.thumbs.get(d.name) ?? await this.hooks.thumb!(d);
      if (!url) return;
      this.thumbs.set(d.name, url);
      for (const el of document.querySelectorAll<HTMLImageElement>(`img[data-dest="${CSS.escape(d.name)}"]`)) { el.src = url; el.classList.remove('loading'); }
    }).catch(e => console.warn(`No photo of ${d.name}`, e)); // one failure must not stop the rest
  }

  private select(c: Call | null) {
    this.selected = c;
    const brief = $('brief');
    $<HTMLButtonElement>('start-btn').disabled = !c;
    $<HTMLButtonElement>('teleport-btn').disabled = !c;
    if (!c) return;
    $('brief-name').textContent = c.dest.name;
    $('brief-kind').textContent = c.dest.kind === 'lot' ? 'Parking lot' : 'Building';
    $('brief-dist').textContent = c.dist ? miles(c.dist) : '—';
    $('brief-time').textContent = c.dist ? '~' + mmss(c.dist / REFERENCE_SPEED) : '—';
    $('brief-diff').textContent = difficulty(c.dist);
    $('brief-code').textContent = locationCode(c.dest.name);
    const where = c.dest.kind === 'lot' ? `into ${c.dest.name}` : `to ${c.dest.name}, within 6 m of any wall`;
    $('brief-obj').innerHTML = [`Drive ${where}`, 'Keep to roads, walks and lots', 'Slow to 8 mph at stop signs and over speed bumps', 'Warn pedestrians with the horn or siren'].map(t => `<li>${t}</li>`).join('');
    this.loadThumb(c.dest, $<HTMLImageElement>('brief-img'));
    replay(brief, 'swap');
  }

  /** First-drive tip: the controls, once, until dismissed or after 12 s. */
  private tipShown = false;
  showFirstDriveTip() {
    let seen = false;
    try { seen = localStorage.getItem('utd-ems-tip') === '1'; } catch { /* storage unavailable */ }
    if (seen || this.tipShown) return;
    this.tipShown = true;
    const tip = $('first-tip');
    tip.hidden = false;
    const done = () => { tip.hidden = true; try { localStorage.setItem('utd-ems-tip', '1'); } catch { /* storage unavailable */ } };
    $('first-tip-ok').addEventListener('click', done, { once: true });
    setTimeout(done, 12000);
  }

  private startCall(c: Call) {
    this.lastDest = c.dest.name; this.lastStops = 1;
    this.close();
    this.hooks.start(c.dest.name);
  }

  private renderList() {
    const q = this.search.value.trim().toLowerCase();
    this.list.innerHTML = '';
    const hits = this.rc.destinations.filter(d => !q || d.name.toLowerCase().includes(q) || locationCode(d.name).toLowerCase() === q
      || (d.aliases ?? []).some(a => a.toLowerCase().includes(q)));
    $('dest-empty').hidden = hits.length > 0;
    $('dest-empty-q').textContent = this.search.value.trim();
    for (const d of hits) {
      const b = document.createElement('button');
      b.innerHTML = (d.kind === 'lot' ? '<i>P</i>' : '') + `<span>${d.name}</span><small>${locationCode(d.name)}</small>`;
      b.dataset.name = d.name;
      if (this.selected?.dest.name === d.name) b.classList.add('on');
      b.addEventListener('click', () => {
        for (const el of this.list.children) el.classList.toggle('on', el === b);
        if (this.picking) {
          if (this.stops[this.stops.length - 1] !== d.name && this.stops.length < 10) this.stops.push(d.name);
          this.renderStops();
          b.classList.add('on');
          return;
        }
        // A chosen location becomes a call in the brief, started from there.
        const c = this.makeCall(d);
        this.selected = c;
        this.select(c);
      });
      this.list.appendChild(b);
    }
  }

  /** The multi-call list being built; click a stop to remove it. */
  private renderStops() {
    const list = $('multi-list');
    list.innerHTML = '';
    this.stops.forEach((n, i) => {
      const chip = document.createElement('button');
      chip.textContent = `${i + 1}. ${n} ✕`;
      chip.setAttribute('aria-label', `Remove stop ${i + 1}, ${n}`);
      chip.addEventListener('click', () => { this.stops.splice(i, 1); this.renderStops(); });
      list.appendChild(chip);
    });
    if (this.stops.length) {
      const go = document.createElement('button');
      go.className = 'primary';
      go.dataset.action = 'multi-start';
      go.style.marginTop = '0';
      go.innerHTML = `<svg><use href="#i-play" /></svg>Start ${this.stops.length} call${this.stops.length === 1 ? '' : 's'}`;
      list.appendChild(go);
    }
    // The stop bar above the destination list: what has been picked, and Start / Cancel.
    const bar = $('pick-bar');
    bar.hidden = !this.picking;
    $('pick-count').textContent = this.stops.length ? `${this.stops.length} stop${this.stops.length === 1 ? '' : 's'}: ${this.stops.map(locationCode).join(' → ')}` : 'Tap destinations in the order to visit them';
    const go = $<HTMLButtonElement>('pick-start');
    go.disabled = this.stops.length < 1;
    go.lastElementChild!.textContent = `Start ${this.stops.length || ''} call${this.stops.length === 1 ? '' : 's'}`.replace('  ', ' ');
    this.syncBriefMode();
  }

  /** The brief panel follows the tab: a call's brief, or the multi-call summary (no single-call Start). */
  private syncBriefMode() {
    const multi = !$('dispatch-tabs').querySelector('[data-tab="gauntlet"].on') ? this.picking : true;
    $('brief').classList.toggle('multi', multi);
    $('brief-multi-stops').textContent = this.stops.length ? this.stops.map((n, i) => `${i + 1}. ${n}`).join('\n') : 'No stops picked yet.';
  }

  /** Per-frame call card, countdown and unit state. */
  update(pos: Pt) {
    const rc = this.rc;
    const active = rc.phase === 'running' || rc.phase === 'countdown';
    $('unit-state').textContent = active ? 'Responding' : 'Available';
    $('unit-dot').classList.toggle('busy', active);
    this.card.hidden = rc.phase === 'idle' || rc.phase === 'finished' || !rc.dest;
    if (rc.phase === 'idle') $('event').hidden = true;
    if (rc.phase !== 'running') $('obj-warn').hidden = true;
    this.cd.hidden = rc.phase !== 'countdown';
    if (rc.phase === 'idle' || !rc.dest) { this.shownDest = ''; return; }
    if (rc.phase === 'countdown') {
      const n = String(Math.ceil(rc.countdown));
      if (n !== this.shownCount) { this.shownCount = n; this.cd.textContent = n; replay(this.cd, 'tick'); this.hooks.cue?.('count'); }
    } else { if (this.shownCount) this.hooks.cue?.('go'); this.shownCount = ''; }
    if (rc.dest.name !== this.shownDest) {
      // A new stop: the card changes in place, flipping like a dispatch board.
      this.shownDest = rc.dest.name;
      $('cc-name').textContent = rc.dest.name;
      $('obj-target').textContent = locationCode(rc.dest.name);
      replay(this.card, 'flip');
    }
    const si = rc.stopIndex;
    $('obj-label').textContent = (si.of > 1 ? `Stop ${si.n} of ${si.of}` : 'Responding') + (rc.assisted ? ' · assisted' : '');
    $('obj-time').textContent = fmt(rc.time);
    const left = rc.distanceLeft(pos);
    $('obj-dist').textContent = left > 400 ? miles(left) : Math.round(left) + ' m';
    $('obj-driven').textContent = rc.driven > 400 ? miles(rc.driven) : Math.round(rc.driven) + ' m';
    const ev = $('event');
    const show = !!rc.event && rc.phase === 'running' && rc.time - rc.event.t < 2.2;
    ev.hidden = !show;
    if (show && rc.event!.text + rc.event!.t !== this.shownEvent) {
      this.shownEvent = rc.event!.text + rc.event!.t;
      ev.textContent = rc.event!.text;
      ev.className = rc.event!.good ? 'good' : 'bad';
      replay(ev, 'flip');
      this.hooks.cue?.(/reached/.test(rc.event!.text) ? 'stop' : rc.event!.good ? 'good' : 'bad');
    }
    // Off road: the same banner, up for as long as the cart is off; a scored event takes its place.
    const warn = $('obj-warn'), off = rc.phase === 'running' && rc.offNetwork > 0 && rc.lastOff && !show;
    if (off && warn.hidden) replay(warn, 'flip');
    warn.hidden = !off;
  }

  showResult(r: RunResult, map: { image: HTMLCanvasElement; bounds: { minX: number; maxY: number }; scale: number }, route: Pt[], trail: Pt[]) {
    this.result.hidden = false;
    this.hooks.cue?.('done');
    document.body.classList.add('menu-open');
    this.hooks.menuOpen(true);
    const multi = r.legs.length > 1;
    $('res-dest').textContent = multi ? `Multi-call · ${r.legs.length} stops` : r.destination;
    $('res-grade').textContent = r.grade;
    $('res-score').textContent = String(r.score);
    $('res-best').textContent = r.best && r.best > r.score ? `Best ${r.best}` : r.best ? 'New best' : 'First run';
    const ring = $('res-ring');
    ring.setAttribute('stroke-dasharray', '0 100');
    requestAnimationFrame(() => requestAnimationFrame(() => ring.setAttribute('stroke-dasharray', `${(r.score / 10).toFixed(1)} 100`)));
    const pct = (v: number) => Math.round(v * 100) + '%';
    const rows: [string, string][] = [
      ['Response time', fmt(r.time)], ['Distance driven', miles(r.driven)], ['Best route', miles(r.optimal)], ['Route efficiency', pct(r.efficiency)],
      ['On roads and walks', pct(r.onNetwork)], ['Stop signs', r.stops.total ? `${r.stops.obeyed} of ${r.stops.total}` : 'None passed'],
      ['Speed bumps', r.bumps.total ? `${r.bumps.slow} of ${r.bumps.total}` : 'None passed'],
      ...(multi ? r.legs.map((l, i) => [`Stop ${i + 1} · ${locationCode(l.name)}`, fmt(l.time)] as [string, string]) : []),
    ];
    $('res-grid').innerHTML = rows.map(([k, v]) => `<div><small>${k}</small><b>${v}</b></div>`).join('');
    const target = r.optimal / REFERENCE_SPEED;
    const checks: [boolean, string][] = [
      [r.time <= target * 1.15, r.time <= target * 1.15 ? `Arrived within the target time (${mmss(target)})` : `Arrived ${mmss(r.time - target)} after the ${mmss(target)} target`],
      [r.onNetwork >= 0.95, r.onNetwork >= 0.95 ? 'Stayed on roads, walks and lots' : `${Math.round((1 - r.onNetwork) * 100)}% of the drive off roads and walks`],
      [r.stops.obeyed === r.stops.total, !r.stops.total ? 'No stop signs on the way' : r.stops.obeyed === r.stops.total ? 'Slowed for every stop sign' : `Too fast at ${r.stops.total - r.stops.obeyed} of ${r.stops.total} stop signs`],
      [r.bumps.slow === r.bumps.total, !r.bumps.total ? 'No speed bumps on the way' : r.bumps.slow === r.bumps.total ? 'Eased over every speed bump' : `Too fast over ${r.bumps.total - r.bumps.slow} of ${r.bumps.total} speed bumps`],
      [r.hits === 0, r.hits ? `${r.hits} pedestrian contact${r.hits === 1 ? '' : 's'}` : 'No pedestrian contact'],
      [r.collisions === 0, r.collisions ? `${r.collisions} collision${r.collisions === 1 ? '' : 's'}` : 'No collisions'],
    ];
    $('res-checks').innerHTML = checks.map(([ok, t]) => `<li class="${ok ? '' : 'miss'}"><svg><use href="#${ok ? 'i-check' : 'i-miss'}" /></svg>${t}</li>`).join('');
    replay(this.result.querySelector('.result')!, 'enter');
    requestAnimationFrame(() => this.result.querySelector<HTMLElement>('[data-action="next"]')?.focus({ preventScroll: true }));
    // Map: both routes framed together over the minimap image.
    const c = $<HTMLCanvasElement>('res-map'), g = c.getContext('2d')!;
    const all = route.concat(trail);
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const p of all) { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); }
    const grow = (a: number, b: number, min: number) => { const m = (a + b) / 2, h = Math.max(b - a, min) / 2; return [m - h, m + h]; };
    [x0, x1] = grow(x0, x1, 300); [y0, y1] = grow(y0, y1, 120);
    const pad = 30, sc = Math.min((c.width - 2 * pad) / Math.max(1, x1 - x0), (c.height - 2 * pad) / Math.max(1, y1 - y0));
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    const P = (p: Pt) => [c.width / 2 + (p[0] - cx) * sc, c.height / 2 - (p[1] - cy) * sc] as const;
    g.clearRect(0, 0, c.width, c.height);
    const k = sc / map.scale;
    g.save();
    g.globalAlpha = 0.8;
    g.setTransform(k, 0, 0, k, c.width / 2 - ((cx - map.bounds.minX) * map.scale) * k, c.height / 2 - ((map.bounds.maxY - cy) * map.scale) * k);
    g.drawImage(map.image, 0, 0);
    g.restore();
    const line = (pts: Pt[], color: string, w: number) => { g.strokeStyle = color; g.lineWidth = w; g.lineJoin = g.lineCap = 'round'; g.beginPath(); pts.forEach((p, i) => (i ? g.lineTo(...P(p)) : g.moveTo(...P(p)))); g.stroke(); };
    line(route, '#3fb27f', 5);
    line(trail, '#e87500', 3);
  }
}

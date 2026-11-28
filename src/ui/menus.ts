// The menu (main and pause): one list of items down the left, the chosen item's rows in the
// middle (destinations, multi-call, controls, a group of settings) and its poster or description
// on the right. Also the call card in play, and the run result.
// Runs are presented as dispatch calls: a call type with a one-line dispatch note
// (flavor only; gameplay is the Route Challenge), a destination with its code,
// the drive distance along the campus network and an estimated drive time.
// Talks to the game through callbacks; holds no game state.
import type { Destination, RouteChallenge, RunResult } from '../gameplay/routeChallenge.ts';
import type { Pt } from '../world/campusData.ts';
import { SettingsMenu } from './settingsMenu.ts';
import { ControlsPane } from './controlsPane.ts';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

export interface MenuHooks {
  free(): void;
  /** One destination, an ordered list of stops, or random (`stops` random stops). */
  start(dest?: string | string[], stops?: number): void;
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

interface CallType { name: string; icon: string; lines: string[]; lots?: boolean; buildings?: boolean }
/** Call types and dispatch notes (flavor for route runs; no patient care is simulated). */
const CALL_TYPES: CallType[] = [
  { name: 'Medical Assist', icon: 'i-cross', buildings: true, lines: ['Student reports dizziness and near-fainting.', 'Caller feeling faint after skipping meals; conscious and talking.', 'Staff member with chest discomfort, alert, sitting down.'] },
  { name: 'Fall Injury', icon: 'i-fall', lines: ['Reported fall with possible ankle injury.', 'Student tripped on the stairs; wrist pain, no head strike reported.'] },
  { name: 'Difficulty Breathing', icon: 'i-lungs', buildings: true, lines: ['Student with a history of asthma, short of breath; inhaler not helping.'] },
  { name: 'Allergic Reaction', icon: 'i-allergy', buildings: true, lines: ['Hives and itching after lunch; caller says no trouble breathing.'] },
  { name: 'Event Standby', icon: 'i-people', buildings: true, lines: ['Medical coverage requested for a well-attended student event.'] },
  { name: 'Vehicle Incident', icon: 'i-car', lots: true, lines: ['Minor collision in the lot with a possible injury.', 'Pedestrian bumped by a slow-moving car; reports hip pain.'] },
];

interface Call { type: CallType; dest: Destination; line: string; dist: number | null }

const REFERENCE_SPEED = 7; // m/s, the pace the Route Challenge rewards
const rnd = () => { const a = new Uint32Array(1); crypto.getRandomValues(a); return a[0] / 2 ** 32; };
const pick = <T,>(a: T[]) => a[Math.floor(rnd() * a.length)];

/** Short location code: "Lot M East" -> "M EAST", "University Village Building 11" -> "UV11", "Andromeda Hall" -> "AH". */
export function locationCode(name: string) {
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
  private result = $('result');
  private list = $('dest-list');
  private search = $<HTMLInputElement>('dest-search');
  private assist = $<HTMLInputElement>('assist');
  private card = $('callcard');
  private arrive = $('arrive');
  private cd = $('countdown');
  private calls: Call[] = [];
  private selected: Call | null = null;
  /** The call being driven, and per-stop calls of a multi-call run. */
  private current: Call | null = null;
  private stopCalls = new Map<string, Call>();
  private thumbs = new Map<string, string>();
  private thumbQueue: Promise<unknown> = Promise.resolve();
  lastDest: string | string[] | undefined;
  lastStops = 1;
  private picking = false;
  private stops: string[] = [];
  private shownDest = '';
  private shownEvent = '';
  private shownCount = '';
  /** Progress through the current stop: the farthest the cart has been from it, and the figure shown. */
  private legTotal = 0;
  private settings = new SettingsMenu();
  private controls = new ControlsPane();
  /** The pane showing: 'respond', 'multi', 'controls' or 'set:<category>'. */
  private shownPane = 'respond';
  private thumbTimer = 0;
  private syncAids: (() => void)[] = [];
  private shownPct = '';
  started = false;

  constructor(private rc: RouteChallenge, private hooks: MenuHooks) {
    const act = (a: string) => {
      if (a === 'free') { this.close(); hooks.free(); }
      if (a === 'photo') { this.close(); hooks.photo(); }
      if (a === 'start' && this.selected) this.startCall(this.selected);
      if (a === 'reroll') this.newCalls();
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
        this.current = null; this.stopCalls.clear();
        this.close(); this.lastDest = undefined; this.lastStops = n; hooks.start(undefined, n);
      }
      if (a === 'multi-choose') { this.picking = true; this.stops = []; this.search.value = ''; this.renderStops(); this.pane('respond'); this.search.focus(); }
      if (a === 'multi-cancel') { this.picking = false; this.stops = []; this.renderStops(); }
      if (a === 'multi-start' && this.stops.length) {
        const s = this.stops.slice();
        this.current = null; this.stopCalls.clear(); this.picking = false; this.stops = []; this.renderStops();
        this.close(); this.lastDest = s; this.lastStops = s.length; hooks.start(s);
      }
      if (a === 'resume') this.close();
    };
    document.addEventListener('click', e => {
      const b = (e.target as HTMLElement).closest<HTMLElement>('[data-action],[data-pane]');
      if (!b || !(this.menu.contains(b) || this.result.contains(b))) return;
      if (b.dataset.action) act(b.dataset.action);
      else if (b.tagName === 'BUTTON') this.pane(b.dataset.pane!);
    });
    // Moving through the list with the keyboard shows each item's pane as it gets the focus.
    $('mn-cats').addEventListener('focusin', e => { const p = (e.target as HTMLElement).dataset?.pane; if (p && p !== this.shownPane) this.pane(p); });
    // The driving aids on the poster: each button is the face of its (unseen) checkbox.
    for (const b of this.menu.querySelectorAll<HTMLElement>('.poster-aid')) {
      const box = $<HTMLInputElement>(b.dataset.aid!);
      const show = () => { b.setAttribute('aria-pressed', String(box.checked)); b.lastElementChild!.textContent = box.checked ? 'On' : 'Off'; };
      b.addEventListener('click', () => { box.checked = !box.checked; box.dispatchEvent(new Event('change', { bubbles: true })); });
      box.addEventListener('change', show);
      this.syncAids.push(show);
    }
    // Number of calls: the arrows (or left and right) step it between 2 and 10.
    const count = $<HTMLInputElement>('multi-count');
    const stepCount = (d: number) => { count.value = String(Math.max(2, Math.min(10, (Number(count.value) || 3) + d))); $('multi-count-val').textContent = count.value; };
    $('multi-count-row').addEventListener('click', e => stepCount(Number((e.target as HTMLElement).closest<HTMLElement>('[data-dir]')?.dataset.dir ?? 1)));
    $('multi-count-row').addEventListener('keydown', e => { if (e.code === 'ArrowLeft' || e.code === 'ArrowRight') { stepCount(e.code === 'ArrowRight' ? 1 : -1); e.preventDefault(); e.stopPropagation(); } });
    this.search.addEventListener('input', () => this.renderList());
    $('dest-clear').addEventListener('click', () => { this.search.value = ''; this.renderList(); this.search.focus(); });
    $<HTMLSelectElement>('quality-select').addEventListener('change', e => hooks.quality((e.target as HTMLSelectElement).value));
    $<HTMLSelectElement>('time-select').addEventListener('change', e => hooks.time((e.target as HTMLSelectElement).value));
    $<HTMLSelectElement>('start-select').addEventListener('change', () => { this.updateDeploy(); this.newCalls(); });
    addEventListener('keydown', e => {
      const at = document.activeElement as HTMLElement | null;
      if (!this.result.hidden && (e.code === 'ArrowDown' || e.code === 'ArrowUp')) {
        // The result: up and down move through what to do next.
        const acts = [...$('res-acts').querySelectorAll<HTMLElement>('button')], i = acts.indexOf(at!);
        acts[Math.max(0, Math.min(acts.length - 1, i + (e.code === 'ArrowDown' ? 1 : -1)))]?.focus();
        e.preventDefault();
        return;
      }
      const typing = !!at?.closest('input, select, textarea');
      if (!this.menu.hidden) {
        const side = [...$('mn-cats').querySelectorAll<HTMLElement>('button:not([hidden])')];
        const rows = [...this.menu.querySelectorAll<HTMLElement>('.pane:not([hidden]) :is(#dest-list button, .set-row[tabindex], button.set-row)')];
        const inSide = !!at && side.includes(at), inRows = !!at && rows.includes(at);
        if (e.code === 'ArrowDown' || e.code === 'ArrowUp') {
          // Up and down move through the list on the left, or through the rows of the pane.
          const d = e.code === 'ArrowDown' ? 1 : -1;
          const list = inRows || typing ? rows : side;
          const i = typing ? (d > 0 ? -1 : 0) : inRows || inSide ? list.indexOf(at!) : list.findIndex(b => b.classList.contains('on')) - d;
          list[Math.max(0, Math.min(list.length - 1, i + d))]?.focus();
          e.preventDefault();
          return;
        }
        // Right goes from the list into the rows; left comes back (where left is not a row's own key).
        if (e.code === 'ArrowRight' && inSide) { (rows.find(r => r.classList.contains('on')) ?? rows[0])?.focus(); e.preventDefault(); return; }
        if (e.code === 'ArrowLeft' && inRows) { side.find(b => b.classList.contains('on'))?.focus(); e.preventDefault(); return; }
        if (e.code === 'Enter' && !this.picking && this.shownPane === 'respond') {
          // Enter on a destination, or with nothing else in focus, starts the chosen call.
          const row = at?.closest<HTMLElement>('#dest-list button');
          if (row) { const d = this.rc.destinations.find(x => x.name === row.dataset.name); if (d) { this.startCall(this.selected?.dest === d ? this.selected : this.makeCall(d)); e.preventDefault(); } return; }
          if (this.selected && !at?.closest('button, a, input')) { this.startCall(this.selected); return; }
        }
      }
      if (e.code !== 'Escape' || !this.started) return;
      if (!this.result.hidden) { this.result.hidden = true; this.open(); return; }
      if (this.menu.hidden) this.open(); else this.close();
    });
    this.updateDeploy();
    this.newCalls();
    this.renderList();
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
    $('mn-esc').hidden = !this.started;
    for (const f of this.syncAids) f();
    replay(this.menu, 'enter');
    document.body.classList.add('menu-open');
    this.hooks.menuOpen(true);
    // The selected destination's row, in view in the list.
    requestAnimationFrame(() => this.list.querySelector<HTMLElement>('button.on')?.scrollIntoView({ block: 'nearest' }));
  }
  /** Opens the menu with a call to the named destination chosen (picked on the full map). */
  showCall(name: string) {
    const d = this.rc.destinations.find(x => x.name === name);
    if (d) this.select(this.makeCall(d));
    this.open();
    this.pane('respond');
  }
  /** Opens the menu on the controls (F1). */
  showControls() { if (this.menu.hidden) this.open(); this.pane('controls'); }
  /** Opens the menu on the first group of settings (from the title screen). */
  showSettings() { if (this.menu.hidden) this.open(); this.pane('set:0'); }
  close() { this.showFirstDriveTip(); this.pane('respond'); this.menu.hidden = true; this.result.hidden = true; this.started = true; document.body.classList.remove('menu-open'); this.hooks.menuOpen(false); }

  /** Shows a pane: its item in the list, its rows, and the poster (calls) or the description (the rest). */
  private pane(p: string) {
    this.shownPane = p;
    const kind = p.startsWith('set:') ? 'set' : p;
    for (const b of $('mn-cats').querySelectorAll<HTMLElement>('[data-pane]')) b.classList.toggle('on', b.dataset.pane === p);
    for (const el of this.menu.querySelectorAll<HTMLElement>('.pane')) el.hidden = el.dataset.pane !== kind;
    const calls = kind === 'respond' || kind === 'multi';
    $('brief').hidden = !calls;
    $('mn-desc').hidden = calls;
    if (kind === 'set') { this.settings.show(Number(p.slice(4))); this.settings.refresh(); }
    $('pad-art').hidden = kind !== 'controls';
    if (kind === 'controls') this.controls.show();
    if (kind === 'respond') this.renderList();
    this.syncBriefMode();
  }

  private updateDeploy() { $('deploy-label').textContent = this.startKey === 'sg' ? 'Safety and Grounds' : 'the UEMR apartment'; }

  /** A call to `dest`: a type that suits it (vehicle incidents in lots, the rest at buildings). */
  private makeCall(dest: Destination): Call {
    const types = CALL_TYPES.filter(t => (dest.kind === 'lot' ? t.lots || !t.buildings : !t.lots));
    const type = pick(types);
    const from = this.hooks.deployPoint();
    const r = this.rc.routeTo(from, dest);
    return { type, dest, line: pick(type.lines), dist: r ? r.length : null };
  }

  /** Six open calls: random destinations, uniformly drawn, none trivially close to the deploy point. */
  private newCalls() {
    const from = this.hooks.deployPoint();
    const pool = this.rc.destinations.filter(d => this.rc.distanceTo(d, from) > 150);
    const order = pool.map(d => ({ d, k: rnd() })).sort((a, b) => a.k - b.k).map(x => x.d);
    this.calls = order.slice(0, 6).map(d => this.makeCall(d));
    // Nothing is chosen for the player: the list is there to pick from.
    this.select(null);
  }

  /** Thumbnails render one at a time (each is a full frame of the campus). */
  private loadThumb(d: Destination, img: HTMLImageElement) {
    const hit = this.thumbs.get(d.name);
    if (hit) { img.src = hit; return; }
    img.classList.add('loading');
    if (!this.hooks.thumb) return;
    img.dataset.dest = d.name;
    this.thumbQueue = this.thumbQueue.then(async () => {
      // Skipped when the player has moved on to another destination since this was asked for.
      if (img.dataset.dest !== d.name) return;
      const url = this.thumbs.get(d.name) ?? await this.hooks.thumb!(d);
      if (!url) return;
      this.thumbs.set(d.name, url);
      if (img.dataset.dest === d.name) { img.src = url; img.classList.remove('loading'); }
    });
  }

  private select(c: Call | null) {
    this.selected = c;
    const brief = $('brief');
    brief.classList.toggle('empty', !c);
    $<HTMLButtonElement>('start-btn').disabled = !c;
    for (const el of this.list.children) el.classList.toggle('on', (el as HTMLElement).dataset.name === c?.dest.name);
    if (!c) return;
    $('brief-type').textContent = c.type.name;
    $('poster-name').textContent = c.dest.name;
    let best = 0;
    try { best = Number(localStorage.getItem('utd-ems-best:' + c.dest.name)) || 0; } catch { /* storage unavailable */ }
    $('brief-best').textContent = best ? String(best) : '—';
    $('brief-text').textContent = c.line;
    $('brief-dist').textContent = c.dist ? miles(c.dist) : '—';
    $('brief-time').textContent = c.dist ? '~' + mmss(c.dist / REFERENCE_SPEED) : '—';
    $('brief-diff').textContent = difficulty(c.dist);
    const alias = c.dest.aliases?.[0];
    $('brief-code').textContent = alias && /^[A-Z0-9]+$/.test(alias) ? alias : locationCode(c.dest.name);
    // The photo: at once when there is one, otherwise after a moment on this destination
    // (moving down the list does not queue a photo for every row passed).
    const img = $<HTMLImageElement>('brief-img'), hit = this.thumbs.get(c.dest.name);
    img.dataset.dest = c.dest.name;
    clearTimeout(this.thumbTimer);
    if (hit) { img.src = hit; img.classList.remove('loading'); }
    else { img.classList.add('loading'); this.thumbTimer = window.setTimeout(() => { if (this.selected === c) this.loadThumb(c.dest, img); }, 220); }
    replay(brief, 'swap');
    this.syncBriefMode();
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
    this.current = c;
    this.stopCalls.clear();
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
      const code = d.aliases?.[0] && /^[A-Z0-9]+$/.test(d.aliases[0]) ? d.aliases[0] : locationCode(d.name);
      b.innerHTML = (d.kind === 'lot' ? '<i>P</i>' : '') + `<span>${d.name}</span><small>${code}</small>`;
      b.dataset.name = d.name;
      if (this.selected?.dest.name === d.name) b.classList.add('on');
      // Choosing a destination (a click, or moving onto it with the keyboard) makes it the call on the poster.
      const choose = () => { if (!this.picking && this.selected?.dest !== d) this.select(this.makeCall(d)); };
      b.addEventListener('focus', choose);
      b.addEventListener('dblclick', () => { if (!this.picking && this.selected) this.startCall(this.selected); });
      b.addEventListener('click', () => {
        if (this.picking) {
          if (this.stops[this.stops.length - 1] !== d.name && this.stops.length < 10) this.stops.push(d.name);
          this.renderStops();
          return;
        }
        choose();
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
    // Same codes as the destination list: the official abbreviation where there is one.
    const code = (n: string) => { const a = this.rc.destinations.find(d => d.name === n)?.aliases?.[0]; return a && /^[A-Z0-9]+$/.test(a) ? a : locationCode(n); };
    $('pick-count').textContent = this.stops.length ? `${this.stops.length} stop${this.stops.length === 1 ? '' : 's'}: ${this.stops.map(code).join(' → ')}` : 'Tap destinations in the order to visit them';
    const go = $<HTMLButtonElement>('pick-start');
    go.disabled = this.stops.length < 1;
    go.lastElementChild!.textContent = `Start ${this.stops.length || ''} call${this.stops.length === 1 ? '' : 's'}`.replace('  ', ' ');
    this.syncBriefMode();
  }

  /** The poster follows the pane: a call, or the multi-call summary while one is being put together. */
  private syncBriefMode() {
    $('brief').classList.toggle('multi', this.shownPane === 'multi' || this.picking);
    $('brief-multi-stops').textContent = this.stops.length ? this.stops.map((n, i) => `${i + 1}. ${n}`).join('\n') : 'No stops picked yet.';
  }

  /** The call for the stop being driven (a multi-call run gets a call per stop). */
  private callFor(d: Destination): Call {
    if (this.current && this.current.dest.name === d.name) return this.current;
    let c = this.stopCalls.get(d.name);
    if (!c) { c = this.makeCall(d); this.stopCalls.set(d.name, c); }
    return c;
  }

  /** Per-frame call card, countdown and unit state. */
  update(pos: Pt) {
    const rc = this.rc;
    const active = rc.phase === 'running' || rc.phase === 'countdown';
    this.card.hidden = rc.phase === 'idle' || rc.phase === 'finished' || !rc.dest;
    if (this.arrive.hidden !== this.card.hidden) this.arrive.hidden = this.card.hidden;
    if (rc.phase === 'idle') { $('event').hidden = true; $('obj-warn').hidden = true; }
    this.cd.hidden = rc.phase !== 'countdown';
    if (rc.phase === 'idle' || !rc.dest) { this.shownDest = ''; return; }
    if (rc.phase === 'countdown') {
      const n = String(Math.ceil(rc.countdown));
      if (n !== this.shownCount) { this.shownCount = n; this.cd.textContent = n; replay(this.cd, 'tick'); this.hooks.cue?.('count'); }
    } else { if (this.shownCount) this.hooks.cue?.('go'); this.shownCount = ''; }
    if (rc.dest.name !== this.shownDest) {
      // A new stop: the card changes in place, flipping like a dispatch board.
      this.shownDest = rc.dest.name;
      this.legTotal = 0;
      const c = this.callFor(rc.dest);
      $('cc-type').textContent = c.type.name;
      $('cc-icon').setAttribute('href', '#' + c.type.icon);
      $('obj-target').textContent = `${rc.dest.name} · ${locationCode(rc.dest.name)}`;
      replay(this.card, 'flip');
    }
    const si = rc.stopIndex;
    $('obj-label').textContent = (si.of > 1 ? `Stop ${si.n} of ${si.of}` : 'Responding') + (rc.assisted ? ' · assisted' : '');
    $('obj-time').textContent = fmt(rc.time);
    const left = rc.distanceLeft(pos);
    this.legTotal = Math.max(this.legTotal, left);
    const pct = String(Math.round(Math.max(0, 1 - left / (this.legTotal || 1)) * 100));
    if (pct !== this.shownPct) $('obj-pct').textContent = this.shownPct = pct;
    $('obj-dist').textContent = left > 400 ? miles(left) : Math.round(left) + ' m';
    $('obj-driven').textContent = rc.driven > 400 ? miles(rc.driven) : Math.round(rc.driven) + ' m';
    $('obj-warn').hidden = !(rc.phase === 'running' && rc.offNetwork > 0 && rc.lastOff);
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
  }

  showResult(r: RunResult, map: { image: HTMLCanvasElement; bounds: { minX: number; maxY: number }; scale: number }, route: Pt[], trail: Pt[]) {
    this.result.hidden = false;
    this.hooks.cue?.('done');
    document.body.classList.add('menu-open');
    this.hooks.menuOpen(true);
    const multi = r.legs.length > 1;
    const typeName = multi ? 'Multi-call' : this.current?.type.name ?? 'Response';
    $('res-dest').textContent = `${typeName} · ${multi ? `${r.legs.length} stops` : r.destination}`;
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
    $('res-grid').innerHTML = rows.map(([k, v]) => `<div class="set-row info"><span class="set-label">${k}</span><b class="set-val">${v}</b></div>`).join('');
    const target = r.optimal / REFERENCE_SPEED;
    const checks: [boolean, string][] = [
      [r.time <= target * 1.15, r.time <= target * 1.15 ? `Arrived within the target time (${mmss(target)})` : `Arrived ${mmss(r.time - target)} after the ${mmss(target)} target`],
      [r.onNetwork >= 0.95, r.onNetwork >= 0.95 ? 'Stayed on roads, walks and lots' : `${Math.round((1 - r.onNetwork) * 100)}% of the drive off roads and walks`],
      [r.stops.obeyed === r.stops.total, !r.stops.total ? 'No stop signs on the way' : r.stops.obeyed === r.stops.total ? 'Slowed for every stop sign' : `Too fast at ${r.stops.total - r.stops.obeyed} of ${r.stops.total} stop signs`],
      [r.bumps.slow === r.bumps.total, !r.bumps.total ? 'No speed bumps on the way' : r.bumps.slow === r.bumps.total ? 'Eased over every speed bump' : `Too fast over ${r.bumps.total - r.bumps.slow} of ${r.bumps.total} speed bumps`],
      [r.hits === 0, r.hits ? `${r.hits} pedestrian contact${r.hits === 1 ? '' : 's'}` : 'No pedestrian contact'],
      [r.collisions === 0, r.collisions ? `${r.collisions} collision${r.collisions === 1 ? '' : 's'}` : 'No collisions'],
    ];
    $('res-checks').innerHTML = checks.map(([ok, t]) => `<div class="set-row info${ok ? '' : ' miss'}"><svg><use href="#${ok ? 'i-check' : 'i-miss'}" /></svg><span class="set-label">${t}</span></div>`).join('');
    requestAnimationFrame(() => this.result.querySelector<HTMLElement>('[data-action="next"]')?.focus({ preventScroll: true }));
    replay(this.result.querySelector('.result')!, 'enter');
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

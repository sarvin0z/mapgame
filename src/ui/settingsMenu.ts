// The settings panes of the menu: each category's options as rows (label, then the value between
// two arrows), with a description of the option in focus on the right. The menu's own list
// shows the categories (see menus.ts).
//
// The rows are a face for the form controls in `.settings` (kept in the page, not shown): each
// row reads its control and changes it, firing the same `input` and `change` events a person
// would, so everything already listening to those controls (saved settings, sound, graphics,
// touch preferences) works unchanged.

interface Option { id: string; label: string; desc: string; /** Only offered on touch screens. */ touch?: boolean }
interface Category { name: string; desc: string; options: Option[]; /** Rows that only state something: a label and its text (HTML). */ info?: [string, string][] }

const CATEGORIES: Category[] = [
  { name: 'Game', desc: 'Where the cart deploys from, the camera, and what the map shows. The best route and the destination beam are chosen with the call. A call scores route efficiency (40%), pace (30%), staying on roads and walks (15%) and traffic (15%: 8 mph or under at stop signs and over speed bumps); each pedestrian contact costs 50 points and each collision 100.', options: [
    { id: 'start-select', label: 'Deploy from', desc: 'Where every call and free roam starts: the UEMR apartment at University Village Building 11, or Safety and Grounds.' },
    { id: 'camera-select', label: 'Camera', desc: 'Chase follows behind the cart and can be turned with the mouse. Driver\'s seat looks out from the cart. Photo mode leaves the cart: fly with W A S D and the mouse, zoom, roll and save a picture; the clock of the call stops meanwhile. C switches between them while driving.' },
    { id: 'show-target', label: 'Destination marker', desc: 'Shows the destination on the minimap and the compass. It does not cost any score.' },
  ] },
  { name: 'Video', desc: 'Picture quality against frame rate.', options: [
    { id: 'quality-select', label: 'Graphics', desc: 'Auto starts on Medium (Low on an integrated GPU) and steps down if the frame rate stays low. Performance draws the least: half the view distance and a smaller shadow map.' },
  ] },
  { name: 'Audio', desc: 'Volume of each kind of sound.', options: [
    { id: 'vol-master', label: 'Master', desc: 'Overall volume of everything.' },
    { id: 'vol-siren', label: 'Siren and horn', desc: 'Volume of the siren and the horn.' },
    { id: 'vol-cart', label: 'Cart motor', desc: 'Volume of the motor, tyres and bumps.' },
    { id: 'vol-sfx', label: 'Effects', desc: 'Volume of the countdown, call results and menu clicks.' },
    { id: 'vol-mute', label: 'Mute all sound', desc: 'Silences the game without changing the volumes above.' },
  ] },
  { name: 'Accessibility', desc: 'Motion and touch-control preferences.', options: [
    { id: 'a11y-reduce', label: 'Reduced motion', desc: 'No camera shake on impacts, no widening of the view at speed, and plain fades in the menus and on the title screen.' },
    { id: 'a11y-tap', label: 'Tap steering', desc: 'Buttons for steering and the pedals instead of the drive stick.', touch: true },
    { id: 'a11y-left', label: 'Left-handed', desc: 'Puts the drive stick on the right.', touch: true },
  ] },
  { name: 'Credits', desc: 'Who made the game, and where the campus data comes from. The map data is open data, used under its licences.', options: [], info: [
    ['Created by', 'Sarvinoz Hasanova'],
    ['Map data', '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a> (ODbL)'],
    ['Elevation', 'USGS 3DEP'],
    ['Tree canopy height', '© Meta &amp; WRI (CC BY 4.0)'],
  ] },
];
/** Rows the middle column always shows, so short categories keep the shape of the screen. */
const MIN_ROWS = 9;

type Control = HTMLInputElement | HTMLSelectElement;
const control = (id: string) => document.getElementById(id) as Control;

function valueOf(el: Control) {
  if (el instanceof HTMLSelectElement) return el.selectedOptions[0]?.textContent ?? '';
  if (el.type === 'checkbox') return el.checked ? 'On' : 'Off';
  return `${el.value}%`;
}

/** Steps a control one place: the next or previous choice, on or off, or 5 points of volume. */
function step(el: Control, dir: number) {
  if (el instanceof HTMLSelectElement) el.selectedIndex = (el.selectedIndex + dir + el.options.length) % el.options.length;
  else if (el.type === 'checkbox') el.checked = !el.checked;
  else el.value = String(Math.max(Number(el.min), Math.min(Number(el.max), Math.round(Number(el.value) / 5) * 5 + dir * 5)));
  el.dispatchEvent(new Event('input', { bubbles: true }));
  el.dispatchEvent(new Event('change', { bubbles: true }));
}

export class SettingsMenu {
  private rows = document.getElementById('set-rows')!;
  private desc = document.getElementById('set-desc')!;
  private current = 0;

  constructor() {
    // The categories join the menu's list; the menu shows a category when its item is chosen.
    document.getElementById('set-cats')!.innerHTML = CATEGORIES.map((c, i) => `<button data-pane="set:${i}">${c.name}</button>`).join('');
    this.rows.addEventListener('click', e => {
      const row = (e.target as HTMLElement).closest<HTMLElement>('.set-row[data-id]');
      if (!row) return;
      const arrow = (e.target as HTMLElement).closest<HTMLElement>('[data-dir]');
      // An arrow steps that way; anywhere else on the row steps forward.
      step(control(row.dataset.id!), arrow ? Number(arrow.dataset.dir) : 1);
      row.focus();
    });
    const describe = (e: Event) => {
      const row = (e.target as HTMLElement).closest<HTMLElement>('.set-row[data-id]');
      this.desc.textContent = row ? row.dataset.desc! : CATEGORIES[this.current].desc;
    };
    this.rows.addEventListener('focusin', describe);
    this.rows.addEventListener('pointerover', describe);
    // Left and right change the value of the row in focus (the menu moves between rows).
    this.rows.addEventListener('keydown', e => {
      const row = (document.activeElement as HTMLElement | null)?.closest<HTMLElement>('.set-row[data-id]');
      if (!row) return;
      if (e.code === 'ArrowLeft' || e.code === 'ArrowRight') step(control(row.dataset.id!), e.code === 'ArrowRight' ? 1 : -1);
      else if (e.code === 'Enter' || e.code === 'Space') step(control(row.dataset.id!), 1);
      else return;
      e.preventDefault();
      e.stopPropagation();
    });
    // Any change to a control, from here or anywhere else, shows in its row.
    document.addEventListener('change', e => { if ((e.target as HTMLElement).closest?.('.settings')) this.refresh(); });
    document.addEventListener('input', e => { if ((e.target as HTMLElement).closest?.('.settings')) this.refresh(); });
    this.show(0);
  }

  /** Shows a category's options. */
  show(i: number) {
    this.current = i;
    const c = CATEGORIES[i];
    const arrow = (dir: number) => `<button class="set-arrow${dir < 0 ? ' back' : ''}" data-dir="${dir}" tabindex="-1" aria-label="${dir < 0 ? 'Previous' : 'Next'}"><svg><use href="#i-play" /></svg></button>`;
    this.rows.innerHTML = c.options.map(o =>
      `<div class="set-row${o.touch ? ' touch-row' : ''}" tabindex="0" role="group" aria-label="${o.label}" data-id="${o.id}" data-desc="${o.desc.replace(/"/g, '&quot;')}">`
      + `<span class="set-label">${o.label}</span>${arrow(-1)}<b class="set-val" aria-live="polite"></b>${arrow(1)}</div>`).join('')
      + (c.info ?? []).map(([k, v]) => `<div class="set-row info"><span class="set-label">${k}</span><b class="set-val">${v}</b></div>`).join('')
      + '<div class="set-row empty"></div>'.repeat(Math.max(0, MIN_ROWS - c.options.length - (c.info?.length ?? 0)));
    this.desc.textContent = c.desc;
    this.refresh();
  }

  /** Writes each row's value from its control (after a change, and whenever the screen opens). */
  refresh() {
    for (const row of this.rows.querySelectorAll<HTMLElement>('.set-row[data-id]')) {
      const v = valueOf(control(row.dataset.id!)), out = row.querySelector('.set-val')!;
      if (out.textContent !== v) out.textContent = v;
    }
  }
}

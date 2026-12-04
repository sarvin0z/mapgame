// The Controls page of the menu: one action per row with its keys and its controller button,
// under a picture of the keyboard; a picture of the controller sits beside it. Pointing at a
// row (or moving onto it) lights its keys and its button in both pictures.

/** One thing the player can do: its keys (KeyboardEvent codes) and controller control (an id in the picture). */
interface Control { label: string; keys: string[]; pad?: string; desc: string }

const GROUPS: { name: string; items: Control[] }[] = [
  { name: 'Driving', items: [
    { label: 'Accelerate', keys: ['KeyW', 'ArrowUp'], pad: 'RT', desc: 'Drives forward. While the cart is rolling backward it brakes first.' },
    { label: 'Brake and reverse', keys: ['KeyS', 'ArrowDown'], pad: 'LT', desc: 'Brakes; once the cart has stopped, keep holding to reverse.' },
    { label: 'Steer left', keys: ['KeyA', 'ArrowLeft'], pad: 'LS', desc: 'Steers left. On a controller the left stick steers both ways, as far as you push it.' },
    { label: 'Steer right', keys: ['KeyD', 'ArrowRight'], pad: 'LS', desc: 'Steers right. On a controller the left stick steers both ways, as far as you push it.' },
    { label: 'Park brake', keys: ['Space'], pad: 'A', desc: 'Holds the cart still while held.' },
  ] },
  { name: 'Lights and sound', items: [
    { label: 'Emergency lights', keys: ['KeyL'], pad: 'B', desc: 'Switches the red and blue lights on or off.' },
    { label: 'Siren', keys: ['KeyH'], pad: 'Y', desc: 'Switches the siren on or off. It clears pedestrians from your path.' },
    { label: 'Horn', keys: ['KeyB'], pad: 'X', desc: 'Switches the horn on or off. It clears pedestrians from your path.' },
    { label: 'Headlights', keys: ['KeyK'], pad: 'RB', desc: 'Switches the headlights on or off.' },
  ] },
  { name: 'Camera and map', items: [
    { label: 'Change camera', keys: ['KeyC'], pad: 'LB', desc: 'Steps through the chase camera, the driver\'s seat and photo mode.' },
    { label: 'Look around', keys: [], pad: 'RS', desc: 'Drag with the mouse, or move the right stick, to turn the chase camera or look round from the seat. The mouse wheel moves the chase camera in and out.' },
    { label: 'Location card', keys: ['KeyI'], desc: 'Shows or hides the card with the nearest building and your coordinates.' },
    { label: 'Campus map', keys: ['KeyM'], pad: 'VIEW', desc: 'Opens the full map. Choose a destination there to open its call.' },
  ] },
  { name: 'Recovery', items: [
    { label: 'Flip the cart upright', keys: ['KeyR'], pad: 'DU', desc: 'Sets the cart back on its wheels where it is.' },
    { label: 'Restart the call', keys: ['Backspace'], pad: 'DD', desc: 'Starts the call again from the deploy point with the clock at zero. In free roam it returns the cart to the deploy point.' },
  ] },
  { name: 'Game', items: [
    { label: 'Menu', keys: ['Escape'], pad: 'MENU', desc: 'Opens this menu and stops the game; again to resume. In the menu a controller moves with the left stick or the D-pad, A chooses and B goes back.' },
    { label: 'Controls', keys: ['F1'], desc: 'Opens this page.' },
    { label: 'Performance figures', keys: ['KeyP'], desc: 'Shows frame rate, draw calls and triangles.' },
    { label: 'Graphics quality', keys: ['KeyG'], desc: 'Steps to the next graphics preset.' },
  ] },
];
const INTRO = 'Point at an action to see where it is on the keyboard and on an Xbox controller. Any controller the browser sees as a standard gamepad works the same way.';

/** The keyboard picture: rows of [code, label, width in key units]. A blank code is a gap. */
type Key = [code: string, label: string, width?: number];
const KEYBOARD: Key[][] = [
  [['Escape', 'Esc'], ['', '', 1], ['F1', 'F1'], ['F2', 'F2'], ['F3', 'F3'], ['F4', 'F4'], ['', '', 0.5], ['F5', 'F5'], ['F6', 'F6'], ['F7', 'F7'], ['F8', 'F8'], ['', '', 0.5], ['F9', 'F9'], ['F10', 'F10'], ['F11', 'F11'], ['F12', 'F12'], ['', '', 3.5]],
  [['Backquote', '`'], ['Digit1', '1'], ['Digit2', '2'], ['Digit3', '3'], ['Digit4', '4'], ['Digit5', '5'], ['Digit6', '6'], ['Digit7', '7'], ['Digit8', '8'], ['Digit9', '9'], ['Digit0', '0'], ['Minus', '-'], ['Equal', '='], ['Backspace', '⌫', 2], ['', '', 3.5]],
  [['Tab', 'Tab', 1.5], ['KeyQ', 'Q'], ['KeyW', 'W'], ['KeyE', 'E'], ['KeyR', 'R'], ['KeyT', 'T'], ['KeyY', 'Y'], ['KeyU', 'U'], ['KeyI', 'I'], ['KeyO', 'O'], ['KeyP', 'P'], ['BracketLeft', '['], ['BracketRight', ']'], ['Backslash', '\\', 1.5], ['', '', 3.5]],
  [['CapsLock', 'Caps', 1.75], ['KeyA', 'A'], ['KeyS', 'S'], ['KeyD', 'D'], ['KeyF', 'F'], ['KeyG', 'G'], ['KeyH', 'H'], ['KeyJ', 'J'], ['KeyK', 'K'], ['KeyL', 'L'], ['Semicolon', ';'], ['Quote', '\''], ['Enter', 'Enter', 2.25], ['', '', 3.5]],
  [['ShiftLeft', 'Shift', 2.25], ['KeyZ', 'Z'], ['KeyX', 'X'], ['KeyC', 'C'], ['KeyV', 'V'], ['KeyB', 'B'], ['KeyN', 'N'], ['KeyM', 'M'], ['Comma', ','], ['Period', '.'], ['Slash', '/'], ['ShiftRight', 'Shift', 2.75], ['', '', 1.25], ['ArrowUp', '↑'], ['', '', 1.25]],
  [['ControlLeft', 'Ctrl', 1.5], ['MetaLeft', '', 1.25], ['AltLeft', 'Alt', 1.25], ['Space', 'Space', 6], ['AltRight', 'Alt', 1.25], ['MetaRight', '', 1.25], ['ControlRight', 'Ctrl', 2.5], ['', '', 0.25], ['ArrowLeft', '←'], ['ArrowDown', '↓'], ['ArrowRight', '→'], ['', '', 0.25]],
];
const KEY_NAMES: Record<string, string> = { ArrowUp: '↑', ArrowDown: '↓', ArrowLeft: '←', ArrowRight: '→', Backspace: '⌫', Escape: 'Esc', Space: 'Space' };
const keyName = (code: string) => KEY_NAMES[code] ?? code.replace(/^Key/, '');
const PAD_NAMES: Record<string, string> = { RT: 'RT', LT: 'LT', RB: 'RB', LB: 'LB', LS: 'Left stick', RS: 'Right stick', A: 'A', B: 'B', X: 'X', Y: 'Y', DU: 'D-pad up', DD: 'D-pad down', VIEW: 'View', MENU: 'Menu' };

/** An Xbox-style controller, each control a shape with `data-pad`. */
const PAD_SVG = `<svg viewBox="0 0 300 200" role="img" aria-label="Xbox controller">
  <rect data-pad="LT" x="60" y="12" width="40" height="22" rx="7" /><rect data-pad="RT" x="200" y="12" width="40" height="22" rx="7" />
  <rect data-pad="LB" x="46" y="36" width="68" height="13" rx="6.5" /><rect data-pad="RB" x="186" y="36" width="68" height="13" rx="6.5" />
  <path class="body" d="M62 50 Q150 34 238 50 Q284 62 292 150 Q296 192 266 186 Q246 181 224 142 L76 142 Q54 181 34 186 Q4 192 8 150 Q16 62 62 50 Z" />
  <circle data-pad="LS" cx="86" cy="84" r="17" /><circle class="cap" cx="86" cy="84" r="9" />
  <circle data-pad="RS" cx="188" cy="116" r="17" /><circle class="cap" cx="188" cy="116" r="9" />
  <rect data-pad="DU" x="112" y="100" width="13" height="13" rx="2" /><rect data-pad="DD" x="112" y="126" width="13" height="13" rx="2" />
  <rect class="dim" x="99" y="113" width="13" height="13" rx="2" /><rect class="dim" x="125" y="113" width="13" height="13" rx="2" /><rect class="dim" x="112" y="113" width="13" height="13" />
  <circle data-pad="VIEW" cx="134" cy="84" r="6" /><circle data-pad="MENU" cx="166" cy="84" r="6" /><circle class="dim" cx="150" cy="62" r="9" />
  <circle data-pad="Y" cx="224" cy="64" r="10" /><circle data-pad="A" cx="224" cy="102" r="10" /><circle data-pad="X" cx="205" cy="83" r="10" /><circle data-pad="B" cx="243" cy="83" r="10" />
  <g class="lbl"><text x="224" y="64">Y</text><text x="224" y="102">A</text><text x="205" y="83">X</text><text x="243" y="83">B</text><text x="80" y="23">LT</text><text x="220" y="23">RT</text><text x="80" y="43">LB</text><text x="220" y="43">RB</text></g>
</svg>`;

export class ControlsPane {
  private rows = document.getElementById('ctl-rows')!;
  private kb = document.getElementById('kb-art')!;
  private pad = document.getElementById('pad-art')!;
  private desc = document.getElementById('set-desc')!;

  constructor() {
    const used = new Set(GROUPS.flatMap(g => g.items.flatMap(i => i.keys)));
    this.kb.innerHTML = KEYBOARD.map(row => `<div class="kb-row">${row.map(([code, label, w = 1]) =>
      code ? `<i data-key="${code}" class="${used.has(code) ? 'used' : ''}" style="flex-grow:${w}">${label}</i>` : `<s style="flex-grow:${w}"></s>`).join('')}</div>`).join('');
    this.pad.innerHTML = PAD_SVG;
    const keys = (c: Control) => c.keys.length ? c.keys.map(k => `<kbd>${keyName(k)}</kbd>`).join('<em>or</em>') : '<em>Mouse</em>';
    this.rows.innerHTML = '<div class="ctl-head"><span></span><b>Keyboard</b><b>Controller</b></div>' + GROUPS.map(g =>
      `<h3 class="ctl-group">${g.name}</h3>` + g.items.map(c =>
        `<div class="set-row ctl" tabindex="0" data-keys="${c.keys.join(' ')}" data-pad="${c.pad ?? ''}" data-desc="${c.desc.replace(/"/g, '&quot;')}">`
        + `<span class="set-label">${c.label}</span><span class="ctl-keys">${keys(c)}</span><span class="ctl-pad">${c.pad ? `<b>${PAD_NAMES[c.pad]}</b>` : '<em>—</em>'}</span></div>`).join('')).join('');
    const point = (e: Event) => this.light((e.target as HTMLElement).closest<HTMLElement>('.ctl'));
    this.rows.addEventListener('pointerover', point);
    this.rows.addEventListener('focusin', point);
    this.rows.addEventListener('pointerleave', () => this.light(this.rows.querySelector<HTMLElement>('.ctl:focus')));
  }

  /** Lights the keys and the controller button of a row (none: everything back to rest). */
  private light(row: HTMLElement | null) {
    const keys = new Set(row?.dataset.keys?.split(' ').filter(Boolean)), pad = row?.dataset.pad;
    for (const k of this.kb.querySelectorAll<HTMLElement>('[data-key]')) k.classList.toggle('lit', keys.has(k.dataset.key!));
    for (const p of this.pad.querySelectorAll<SVGElement>('[data-pad]')) p.classList.toggle('lit', !!pad && p.dataset.pad === pad);
    this.desc.textContent = row ? row.dataset.desc! : INTRO;
  }

  /** Called when the pane is shown. */
  show() { this.light(null); }
}

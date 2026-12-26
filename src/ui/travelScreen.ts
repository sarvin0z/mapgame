// The loading screen for a jump across campus: up while the world around the new place is
// built, so the cart never arrives on bare ground.
const $ = (id: string) => document.getElementById(id)!;
/** Give up waiting after this long (ms): the rest then streams in as it does while driving. */
const TIMEOUT = 20_000;

export class TravelScreen {
  private el = $('travel');
  private bar = $('travel-bar');
  private remaining: (() => number) | null = null;
  private total = 1;
  private since = 0;
  private settled = 0;

  constructor() {
    // Keys pressed behind the screen must not open menus or move things (releases still count).
    addEventListener('keydown', e => { if (this.active) { e.preventDefault(); e.stopImmediatePropagation(); } }, { capture: true });
  }

  /** True from `go` until everything is built. */
  get active() { return this.remaining !== null; }

  /**
   * Runs `place` (which moves the player). When `remaining` (pieces still to build there) is
   * not zero, the screen goes up first and stays until it is.
   */
  go(label: string, remaining: () => number, place: () => void) {
    const n = remaining();
    if (!n) { place(); return; }
    this.remaining = remaining;
    this.total = n;
    this.since = Infinity; // nothing is measured until `place` has run
    this.settled = 0;
    $('travel-msg').textContent = label + '…';
    this.progress(0);
    this.el.classList.remove('done');
    this.el.hidden = false;
    // Two frames, so the screen is painted before work that holds up the page.
    let ran = false;
    const run = () => { if (ran) return; ran = true; place(); this.since = performance.now(); };
    requestAnimationFrame(() => requestAnimationFrame(run));
    setTimeout(run, 100);
  }

  /** Once a frame. True on the frame the screen lifts. */
  update() {
    if (!this.remaining || this.since === Infinity) return false;
    const n = this.remaining();
    this.progress(1 - n / Math.max(this.total, n));
    // A few finished frames, so the camera has come round and the shadows are baked.
    this.settled = n ? 0 : this.settled + 1;
    if (this.settled < 4 && performance.now() - this.since < TIMEOUT) return false;
    this.remaining = null;
    this.el.classList.add('done');
    setTimeout(() => { if (!this.active) this.el.hidden = true; }, 420);
    return true;
  }

  private progress(v: number) {
    (this.bar.firstElementChild as HTMLElement).style.transform = `scaleX(${v.toFixed(3)})`;
    this.bar.setAttribute('aria-valuenow', String(Math.round(v * 100)));
  }
}

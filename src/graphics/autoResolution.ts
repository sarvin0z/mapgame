// Automatic resolution: once a second, sets how many pixels the game draws (and, second, how far
// away detailed trees, cars and props are drawn) so that it holds 60 fps on whatever it runs on.
// The method follows Abyssal Garden by Noniv (MIT, github.com/Noniv/abyssal-garden).

export interface ResolutionLimits {
  /** Fewest and most pixels (canvas width x height) to draw. */
  floor: number;
  ceiling: number;
}

/** Frame time (ms) of a 60 Hz display, with room for timer jitter. */
const SLOW_MS = 17.6;
/** GPU time per frame (ms) to aim for, and the range that is left alone. */
const GPU_AIM = 11.7, GPU_HIGH = 13.6, GPU_LOW = 9.8;
/** Script time per frame (ms) above which the processor, not the pixels, is what is slow. */
const CPU_SLOW = 13;
/** Share of late frames above which a period counts as slow. */
const LATE_SHARE = 0.12;
const DETAIL_MIN = 0.4;
const PERIOD_MS = 1000, SETTLE_MS = 300;
const MAX_WAIT = 60;

const median = (a: number[]) => { const b = [...a].sort((x, y) => x - y); return b[b.length >> 1] ?? 0; };
const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

export class AutoResolution {
  enabled = true;
  /** Still slow with nothing left to give up here, for several seconds: time for a lower detail level. */
  get exhausted() { return this.spent >= 4; }
  private spent = 0;
  private frames: number[] = [];
  private cpu: number[] = [];
  private gpu: number[] = [];
  private elapsed = -SETTLE_MS;
  private slowPeriods = 0;
  private steadyPeriods = 0;
  /** Steady periods to wait before trying more pixels; doubles after every slow spell. */
  private wait = 3;
  /** What held 60 fps before the last try for more, to go back to if that was too much. */
  private good: { pixels: number; detail: number } | null = null;
  /** Pixels before a test of whether a steady 30 fps is the display's own limit. */
  private probe: number | null = null;
  private cappedFor = 0;
  private capWait = MAX_WAIT;

  /** `detail` (0.4 to 1) scales the distances at which detailed models are shown. */
  constructor(public pixels: number, public detail: number, public limits: ResolutionLimits) { this.setLimits(limits); }

  /** For a new window size. */
  setLimits(l: ResolutionLimits) {
    const ceiling = Math.max(1, l.ceiling);
    this.limits = { ceiling, floor: Math.min(l.floor, ceiling) };
    this.pixels = clamp(this.pixels, this.limits.floor, ceiling);
    this.detail = clamp(this.detail, DETAIL_MIN, 1);
    this.restart();
  }

  /** After a change of detail level: whether that is enough is judged afresh. */
  levelChanged() { this.spent = 0; this.restart(); }

  /** Forgets the current period: after a menu, a hidden tab or a change of size. */
  restart() { this.frames = []; this.cpu = []; this.gpu = []; this.elapsed = -SETTLE_MS; }

  /** A GPU timing (ms), which arrives a few frames late. */
  addGpu(ms: number) { if (this.elapsed > 0 && ms > 0 && ms < 1000) this.gpu.push(ms); }

  /**
   * One drawn frame: the time since the last one and the script time spent in it (ms).
   * Returns true when `pixels` or `detail` changed.
   */
  frame(ms: number, cpuMs: number): boolean {
    if (!this.enabled) return false;
    if (ms > 1000) { this.restart(); return false; }
    this.elapsed += ms;
    if (this.elapsed <= 0) return false;
    this.frames.push(ms); this.cpu.push(cpuMs);
    if (this.elapsed < PERIOD_MS) return false;
    // Medians: a single long frame (a chunk arriving, a shadow re-render) says nothing about pixels.
    const a = median(this.frames), c = median(this.cpu), g = this.gpu.length > 4 ? median(this.gpu) : 0;
    const before = this.pixels, detailBefore = this.detail;
    // Many late frames are slow too, even when more than half are on time.
    const late = this.frames.filter(f => f > a * 1.5 && f > 25).length / this.frames.length;
    this.decide(a, c, g, a > SLOW_MS || late > LATE_SHARE);
    this.restart();
    return before !== this.pixels || detailBefore !== this.detail;
  }

  private decide(a: number, c: number, g: number, slow: boolean) {
    const nothingLeft = this.detail <= DETAIL_MIN && (c > CPU_SLOW || this.pixels <= this.limits.floor);
    this.spent = slow && nothingLeft ? this.spent + 1 : 0;
    // The processor is what is slow: fewer pixels would not help, fewer objects do.
    if (slow && c > CPU_SLOW && g <= GPU_HIGH) {
      this.good = null;
      this.steadyPeriods = 0;
      if (++this.slowPeriods > 1) { this.slowPeriods = 0; this.detail = Math.max(DETAIL_MIN, this.detail * 0.85); }
      return;
    }
    if (g > GPU_HIGH) { this.scale(GPU_AIM / g); return; }
    if (g && !slow) { if (g < GPU_LOW) this.scale(GPU_AIM / g); return; }
    // From here there is no GPU timing, or it claims all is well while frames are late.

    // The last try for more was too much: back to what worked, and wait longer before the next.
    if (this.good) {
      const was = this.good;
      this.good = null;
      if (slow) { this.pixels = clamp(was.pixels, this.limits.floor, this.limits.ceiling); this.detail = was.detail; this.wait = Math.min(this.wait * 2, MAX_WAIT); this.steadyPeriods = this.slowPeriods = 0; return; }
    }

    // A steady 30 fps is either a display or battery saver capped at 30 Hz, or a graphics chip
    // that just misses 60. Halving the pixels once tells them apart.
    const thirty = Math.abs(a - 33.3) < 1.7;
    if (this.probe !== null) {
      const was = this.probe;
      this.probe = null;
      if (thirty) { this.pixels = was; this.cappedFor = this.capWait; this.capWait *= 2; return; }
      this.capWait = MAX_WAIT;
    }
    if (thirty && this.cappedFor > 0) { this.cappedFor--; return; }
    if (thirty && this.pixels > this.limits.floor) {
      if (++this.slowPeriods > 1) { this.slowPeriods = 0; this.probe = this.pixels; this.pixels = Math.max(this.limits.floor, this.pixels / 2); }
      return;
    }
    if (slow) {
      this.steadyPeriods = 0;
      if (++this.slowPeriods > 1) { this.slowPeriods = 0; this.wait = Math.min(this.wait * 2, MAX_WAIT); this.scale(Math.min(0.88, 15 / a)); }
      return;
    }
    // On time. Without GPU timing there is no telling how much room is left, so try now and then.
    this.slowPeriods = 0;
    if (++this.steadyPeriods > this.wait) { this.steadyPeriods = 0; this.good = { pixels: this.pixels, detail: this.detail }; this.scale(1.17); }
  }

  /**
   * Changes the load by `k`. Too slow: pixels down to half of the most, then detail, then the
   * remaining pixels. Room to spare: back up the same way.
   */
  private scale(k: number) {
    k = clamp(k, 0.5, 1.7);
    const { floor, ceiling } = this.limits, mid = Math.max(ceiling / 2, floor);
    if (k < 1 ? this.pixels > mid || this.detail <= DETAIL_MIN : this.pixels < mid || this.detail >= 1) {
      const end = k < 1 ? (this.detail > DETAIL_MIN ? mid : floor) : (this.detail < 1 ? mid : ceiling);
      this.pixels = k < 1 ? Math.max(end, this.pixels * k) : Math.min(end, this.pixels * k);
    } else this.detail = clamp(this.detail * Math.sqrt(k), DETAIL_MIN, 1);
  }
}

/** The pixel range for a window of `w` x `h` CSS pixels. Never more than the screen itself has. */
export function resolutionLimits(w: number, h: number, dpr: number, phone: boolean): ResolutionLimits {
  return { floor: phone ? 250_000 : 500_000, ceiling: Math.min(w * h * dpr * dpr, phone ? 2_000_000 : 2560 * 1440) };
}

/** The renderer pixel ratio that draws `pixels` in a window of `w` x `h` CSS pixels. */
export function pixelRatioFor(pixels: number, w: number, h: number, dpr: number) {
  return Math.min(dpr, Math.sqrt(pixels / Math.max(1, w * h)));
}

/** Measures GPU time per frame where the browser allows it (Chrome and Edge; not Safari). */
export class GpuTimer {
  private ext: { TIME_ELAPSED_EXT: number; GPU_DISJOINT_EXT: number } | null;
  private free: WebGLQuery[] = [];
  private busy: WebGLQuery[] = [];
  private open: WebGLQuery | null = null;

  constructor(private gl: WebGL2RenderingContext) {
    this.ext = gl.getExtension('EXT_disjoint_timer_query_webgl2');
    if (this.ext) for (let i = 0; i < 6; i++) this.free.push(gl.createQuery()!);
  }

  begin() {
    this.open = this.ext ? this.free.pop() ?? null : null;
    if (this.open) this.gl.beginQuery(this.ext!.TIME_ELAPSED_EXT, this.open);
  }

  end() {
    if (!this.open) return;
    this.gl.endQuery(this.ext!.TIME_ELAPSED_EXT);
    this.busy.push(this.open);
    this.open = null;
  }

  /** Hands over every finished timing (ms). */
  collect(each: (ms: number) => void) {
    const { gl, ext } = this;
    if (!ext || !this.busy.length) return;
    const broken = gl.getParameter(ext.GPU_DISJOINT_EXT);
    while (this.busy.length && gl.getQueryParameter(this.busy[0], gl.QUERY_RESULT_AVAILABLE)) {
      const q = this.busy.shift()!;
      if (!broken) each(gl.getQueryParameter(q, gl.QUERY_RESULT) / 1e6);
      this.free.push(q);
    }
  }
}

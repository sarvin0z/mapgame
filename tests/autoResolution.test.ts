import { describe, it, expect } from 'vitest';
import { AutoResolution, pixelRatioFor, resolutionLimits } from '../src/graphics/autoResolution.ts';
import { chosenLevel, lastLoadCrashed, markLoading, recall, remember, stepDown } from '../src/graphics/remembered.ts';

const LIMITS = { floor: 250_000, ceiling: 2_000_000 };

/** A simulated device: GPU time is `fixed` ms plus `perMp` ms per million pixels. */
function play(a: AutoResolution, secs: number, o: { fixed: number; perMp: number; cpu?: number; timed?: boolean; refresh?: number }) {
  const refresh = o.refresh ?? 1000 / 60, seen: number[] = [];
  for (let t = 0; t < secs * 1000;) {
    const gpu = o.fixed + o.perMp * a.pixels / 1e6, cpu = o.cpu ?? 4;
    const ms = Math.max(1, Math.ceil(Math.max(gpu, cpu) / refresh - 1e-6)) * refresh;
    if (o.timed) a.addGpu(gpu);
    if (a.frame(ms, cpu)) seen.push(a.pixels);
    t += ms;
  }
  return seen;
}

describe('automatic resolution', () => {
  for (const timed of [true, false]) {
    const how = timed ? 'with GPU timing' : 'without GPU timing';
    it(`lowers a slow device until it holds 60 fps, ${how}`, () => {
      const a = new AutoResolution(2e6, 1, LIMITS);
      play(a, 40, { fixed: 4, perMp: 12, timed });
      expect(4 + 12 * a.pixels / 1e6).toBeLessThan(16.7);
      expect(a.pixels).toBeGreaterThan(500_000);
    });
    it(`raises a fast device to the most pixels, ${how}`, () => {
      const a = new AutoResolution(4e5, 0.5, LIMITS);
      play(a, 180, { fixed: 1, perMp: 2, timed });
      expect(a.pixels).toBe(LIMITS.ceiling);
      expect(a.detail).toBe(1);
    });
  }

  it('settles: no changes once GPU time is in range', () => {
    const a = new AutoResolution(2e6, 1, LIMITS);
    play(a, 30, { fixed: 4, perMp: 12, timed: true });
    expect(play(a, 300, { fixed: 4, perMp: 12, timed: true })).toEqual([]);
  });

  it('tries for more pixels ever more rarely when that keeps failing', () => {
    const a = new AutoResolution(9e5, 1, LIMITS);
    play(a, 200, { fixed: 4, perMp: 12 });
    expect(play(a, 180, { fixed: 4, perMp: 12 }).length).toBeLessThanOrEqual(8);
  });

  it('gives up sharpness to half, then detail, then the rest', () => {
    const a = new AutoResolution(2e6, 1, LIMITS);
    const half = LIMITS.ceiling / 2;
    let sawDetailDrop = false;
    for (let i = 0; i < 60; i++) {
      play(a, 1.4, { fixed: 40, perMp: 12, timed: true });
      if (a.detail < 1) sawDetailDrop = true;
      if (a.pixels > half) expect(a.detail).toBe(1);
      if (a.pixels < half) expect(a.detail).toBe(0.4);
    }
    expect(sawDetailDrop).toBe(true);
    expect(a.pixels).toBe(LIMITS.floor);
  });

  it('keeps the pixels when the processor is what is slow', () => {
    const a = new AutoResolution(1e6, 1, LIMITS);
    play(a, 30, { fixed: 2, perMp: 2, cpu: 25 });
    expect(a.pixels).toBe(1e6);
    expect(a.detail).toBeLessThan(1);
  });

  it('asks for a lower level only when it has nothing left to give up', () => {
    const a = new AutoResolution(1e6, 1, LIMITS);
    play(a, 4, { fixed: 2, perMp: 2, cpu: 25 });
    expect(a.exhausted).toBe(false);
    play(a, 40, { fixed: 2, perMp: 2, cpu: 25 });
    expect(a.exhausted).toBe(true);
    a.levelChanged();
    expect(a.exhausted).toBe(false);
    play(a, 60, { fixed: 2, perMp: 2 });
    expect(a.exhausted).toBe(false);
  });

  it('gives the pixels back when the display itself is capped at 30 Hz', () => {
    const a = new AutoResolution(1e6, 1, LIMITS);
    const seen = play(a, 40, { fixed: 1, perMp: 2, refresh: 1000 / 30 });
    expect(a.pixels).toBe(1e6);
    expect(seen.length).toBeLessThanOrEqual(2);
  });

  it('ignores single long frames and stops', () => {
    const a = new AutoResolution(1e6, 1, LIMITS);
    a.frame(5000, 4);
    for (let i = 0; i < 120; i++) expect(a.frame(i % 30 ? 16.7 : 120, 4)).toBe(false);
  });

  it('counts a frame in five being late as slow', () => {
    const a = new AutoResolution(1.5e6, 1, LIMITS);
    for (let i = 0; i < 400; i++) a.frame(i % 5 ? 16.7 : 33.3, 4);
    expect(a.pixels).toBeLessThan(1.5e6);
  });

  it('draws the asked number of pixels, never more than the screen has', () => {
    const pr = pixelRatioFor(600_000, 844, 390, 3);
    expect(844 * pr * 390 * pr).toBeCloseTo(600_000, 0);
    expect(pixelRatioFor(9e9, 844, 390, 3)).toBe(3);
    const small = resolutionLimits(400, 300, 1, false);
    expect(new AutoResolution(9e5, 1, small).pixels).toBe(120_000);
  });
});

describe('remembered graphics', () => {
  const memory = () => { const m = new Map<string, string>(); return { getItem: (k: string) => m.get(k) ?? null, setItem: (k: string, v: string) => { m.set(k, v); }, removeItem: (k: string) => { m.delete(k); } }; };

  it('comes back, and survives damaged data', () => {
    const s = memory();
    remember(s, { pixels: 700_000, detail: 0.8 });
    expect(recall(s)).toEqual({ level: undefined, pixels: 700_000, detail: 0.8 });
    s.setItem('utd-ems-graphics', '{"pixels":"x","level":"ultra"');
    expect(recall(s)).toEqual({ level: undefined, pixels: undefined, detail: undefined });
  });

  it('steps an automatic or a chosen level down after a crash, and stops at the lowest', () => {
    const s = memory();
    markLoading(s, true);
    expect(lastLoadCrashed(s)).toBe(true);
    markLoading(s, false);
    expect(lastLoadCrashed(s)).toBe(false);
    expect(stepDown(s, 'low')).toBe(true);
    expect(recall(s).level).toBe('performance');
    expect(chosenLevel(s)).toBeUndefined();
    s.setItem('utd-ems-settings', '{"quality-select":"medium","assist":true}');
    stepDown(s, 'medium');
    expect(chosenLevel(s)).toBe('low');
    expect(JSON.parse(s.getItem('utd-ems-settings')!).assist).toBe(true);
    expect(stepDown(s, 'performance')).toBe(false);
  });
});

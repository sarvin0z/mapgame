import { describe, it, expect } from 'vitest';
import { PRESETS, ORDER, AdaptiveQuality, isIntegratedGpu } from '../src/graphics/quality.ts';

describe('graphics presets', () => {
  it('never renders above the window resolution', () => {
    for (const name of ORDER) expect(PRESETS[name].pixelRatioCap).toBeLessThanOrEqual(1);
  });

  it('get cheaper down the order', () => {
    for (let i = 1; i < ORDER.length; i++) {
      const lo = PRESETS[ORDER[i - 1]], hi = PRESETS[ORDER[i]];
      expect(lo.pixelRatioCap).toBeLessThanOrEqual(hi.pixelRatioCap);
      expect(lo.viewDistance).toBeLessThanOrEqual(hi.viewDistance);
      expect(lo.shadowMapSize).toBeLessThanOrEqual(hi.shadowMapSize);
      expect(lo.treeFullDistance).toBeLessThanOrEqual(hi.treeFullDistance);
      expect(lo.carFullDistance).toBeLessThanOrEqual(hi.carFullDistance);
    }
  });

  it('has a performance preset that draws a quarter of the shadow map and half the distance', () => {
    expect(ORDER[0]).toBe('performance');
    expect(PRESETS.performance.shadowMapSize).toBe(1024);
    expect(PRESETS.performance.viewDistance).toBeLessThanOrEqual(PRESETS.medium.viewDistance / 2);
  });
});

describe('automatic quality', () => {
  const run = (q: AdaptiveQuality, fps: number, secs: number) => {
    const changes: string[] = [];
    for (let t = 0; t < secs; t += 0.5) { const c = q.sample(fps, 0.5, 20); if (c) changes.push(c); }
    return changes;
  };

  it('steps down when the frame rate stays low', () => {
    const q = new AdaptiveQuality('medium');
    expect(run(q, 35, 12)[0]).toBe('low');
  });

  it('never steps back up, however long the frame rate stays high', () => {
    const q = new AdaptiveQuality('medium');
    run(q, 35, 12);
    const after = q.current;
    expect(run(q, 144, 600)).toEqual([]);
    expect(q.current).toBe(after);
  });

  it('stops at the lowest preset', () => {
    const q = new AdaptiveQuality('medium');
    run(q, 20, 120);
    expect(q.current).toBe('performance');
  });

  it('does not treat a 30 Hz display cap as a slow game', () => {
    const q = new AdaptiveQuality('medium');
    const changes: string[] = [];
    for (let t = 0; t < 60; t += 0.5) { const c = q.sample(30, 0.5, 4); if (c) changes.push(c); }
    expect(changes).toEqual([]);
  });
});

describe('integrated GPU detection', () => {
  it.each([
    'ANGLE (AMD, AMD Radeon(TM) 840M Graphics (0x00001114) Direct3D11 vs_5_0 ps_5_0, D3D11)',
    'ANGLE (AMD, AMD Radeon(TM) Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)',
    'ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x000046A6) Direct3D11 vs_5_0 ps_5_0, D3D11)',
    'ANGLE (Intel, Intel(R) UHD Graphics 620 Direct3D11 vs_5_0 ps_5_0, D3D11)',
    'Mali-G78',
    'Adreno (TM) 740',
  ])('integrated: %s', name => expect(isIntegratedGpu(name)).toBe(true));

  it.each([
    'ANGLE (NVIDIA, NVIDIA GeForce RTX 3090 (0x00002204) Direct3D11 vs_5_0 ps_5_0, D3D11)',
    'ANGLE (AMD, AMD Radeon RX 7800 XT Direct3D11 vs_5_0 ps_5_0, D3D11)',
    'ANGLE (Intel, Intel(R) Arc(TM) A770 Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)',
    'ANGLE (Apple, ANGLE Metal Renderer: Apple M2 Pro, Unspecified Version)',
    '',
  ])('not integrated: %s', name => expect(isIntegratedGpu(name)).toBe(false));
});

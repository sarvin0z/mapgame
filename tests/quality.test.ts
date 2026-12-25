import { describe, it, expect } from 'vitest';
import { PRESETS, ORDER, isIntegratedGpu } from '../src/graphics/quality.ts';

describe('graphics presets', () => {
  it('get cheaper down the order', () => {
    for (let i = 1; i < ORDER.length; i++) {
      const lo = PRESETS[ORDER[i - 1]], hi = PRESETS[ORDER[i]];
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

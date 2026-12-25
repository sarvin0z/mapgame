// Detail levels: how much scenery is drawn. How many pixels are drawn is separate, and automatic
// at every level (see autoResolution.ts).
export type QualityName = 'performance' | 'low' | 'medium';

export interface QualityPreset {
  name: QualityName;
  shadows: boolean;
  shadowMapSize: number;
  viewDistance: number;
  detailDistance: number;
  nearDistance: number;
  /** Half-width (m) of the baked sun-shadow area around the player. */
  shadowExtent: number;
  /** Trees show their detailed crowns within this distance (m), light crowns beyond. */
  treeFullDistance: number;
  /** Parked cars show the full model within this distance (m), a box stand-in beyond. */
  carFullDistance: number;
}

export const PRESETS: Record<QualityName, QualityPreset> = {
  // A quarter of the shadow map and half the view distance (about a third of the campus, not all of it).
  performance: { name: 'performance', shadows: true, shadowMapSize: 1024, shadowExtent: 80, viewDistance: 500, detailDistance: 180, nearDistance: 90, treeFullDistance: 50, carFullDistance: 38 },
  low: { name: 'low', shadows: true, shadowMapSize: 2048, shadowExtent: 110, viewDistance: 700, detailDistance: 240, nearDistance: 120, treeFullDistance: 80, carFullDistance: 60 },
  medium: { name: 'medium', shadows: true, shadowMapSize: 2048, shadowExtent: 130, viewDistance: 1000, detailDistance: 340, nearDistance: 180, treeFullDistance: 130, carFullDistance: 100 },
};
export const ORDER: QualityName[] = ['performance', 'low', 'medium'];
/** What the player sees in Settings for each level. */
export const LEVEL_LABELS: Record<QualityName, string> = { performance: 'Low', low: 'Medium', medium: 'High' };

/** The graphics card's name as the browser reports it ('' when it will not say). */
export function gpuName(): string {
  const gl = document.createElement('canvas').getContext('webgl2');
  if (!gl) return '';
  const ext = gl.getExtension('WEBGL_debug_renderer_info');
  const name = String(gl.getParameter(ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER) ?? '');
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  return name;
}

/** True for graphics built into the processor or a phone chip, which share system memory. */
export function isIntegratedGpu(name: string): boolean {
  if (/NVIDIA|GeForce|Quadro|Radeon (RX|Pro)|\bArc\b|Apple M\d/i.test(name)) return false;
  return /Intel|Radeon|Vega|Mali|Adreno|PowerVR|Apple GPU|SwiftShader|llvmpipe/i.test(name);
}

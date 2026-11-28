// Graphics presets and an adaptive controller that steps quality down when
// the frame rate stays low.
export type QualityName = 'performance' | 'low' | 'medium';

export interface QualityPreset {
  name: QualityName;
  pixelRatioCap: number;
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
  // For integrated GPUs: three quarters of the window's resolution, a quarter of the shadow
  // map, and half the view distance (so about a third of the campus is drawn, not all of it).
  performance: { name: 'performance', pixelRatioCap: 0.75, shadows: true, shadowMapSize: 1024, shadowExtent: 80, viewDistance: 500, detailDistance: 180, nearDistance: 90, treeFullDistance: 50, carFullDistance: 38 },
  low: { name: 'low', pixelRatioCap: 0.85, shadows: true, shadowMapSize: 2048, shadowExtent: 110, viewDistance: 700, detailDistance: 240, nearDistance: 120, treeFullDistance: 80, carFullDistance: 60 },
  // Never above the window's own resolution: on a 125% scaled laptop screen, more than that is
  // the panel's full pixel count, which is the most expensive thing a weak GPU can be asked for.
  medium: { name: 'medium', pixelRatioCap: 1, shadows: true, shadowMapSize: 2048, shadowExtent: 130, viewDistance: 1000, detailDistance: 340, nearDistance: 180, treeFullDistance: 130, carFullDistance: 100 },
};
export const ORDER: QualityName[] = ['performance', 'low', 'medium'];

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

export class AdaptiveQuality {
  enabled = true;
  private lowFor = 0;
  private cooldown = 3;

  constructor(public current: QualityName, private targetFps = 60) {}

  /** Returns a new preset name when a change is warranted. */
  sample(fps: number, dt: number, cpuMs = 0): QualityName | null {
    if (!this.enabled) return null;
    this.cooldown -= dt;
    if (this.cooldown > 0) return null;
    const i = ORDER.indexOf(this.current);
    // A display or power mode that caps the browser at 30 Hz (iPhone Low Power Mode, battery
    // saver, some monitors) shows a steady ~30 fps with little work per frame. That is the
    // screen's limit, not the game struggling, so it must not count as slow.
    const capped = Math.abs(fps - 30) < 1.5 && cpuMs > 0 && cpuMs < 12;
    if (capped) { this.lowFor = 0; return null; }
    if (fps < this.targetFps * 0.75) this.lowFor += dt; else this.lowFor = 0;
    // Down only. Stepping back up made the game swing between two presets, and every switch
    // resizes the canvas and re-renders the shadows, which is itself a visible hitch. The
    // player can still pick a higher preset in Settings.
    if (this.lowFor <= 3 || i <= 0) return null;
    this.current = ORDER[i - 1];
    this.lowFor = 0; this.cooldown = 6;
    return this.current;
  }
}

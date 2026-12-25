// Photo textures (public/textures/*.webp, generated for this project and made
// seamless): brick, sidewalk concrete, asphalt, lawn, bark and a leaf cluster.
// They are loaded once before the world is built; the procedural canvas
// textures remain the fallback when a file is missing.
import * as THREE from 'three';

export type PhotoName = 'brick_tan' | 'brick_red' | 'pavers' | 'asphalt' | 'lawn' | 'bark' | 'leaves';
const NAMES: PhotoName[] = ['brick_tan', 'brick_red', 'pavers', 'asphalt', 'lawn', 'bark', 'leaves'];

export const photos = new Map<PhotoName, HTMLImageElement>();

export async function loadPhotos(base = 'textures/') {
  await Promise.all(NAMES.map(n => new Promise<void>(resolve => {
    const img = new Image();
    img.onload = () => { photos.set(n, img); resolve(); };
    img.onerror = () => { console.warn('photo texture missing', n); resolve(); };
    img.src = base + n + '.webp';
  })));
}

/** A repeating sRGB texture of a loaded photo with `repeat` tiles per UV unit, or null if it did not load. */
export function photoTexture(name: PhotoName, repeatU = 1, repeatV = repeatU): THREE.Texture | null {
  const img = photos.get(name);
  if (!img) return null;
  const t = new THREE.Texture(img);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repeatU, repeatV);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.needsUpdate = true;
  return t;
}

/**
 * Leaf card for tree crowns: the leaf photo at about a third size, laid down in ragged
 * overlapping sprays with sky showing between them. Live oak and cedar elm leaves are about 5 cm long; the photo alone, stretched over a
 * 1.5 m card, shows leaves the size of a hand.
 */
export function leafSprays(): THREE.Texture | null {
  const img = photos.get('leaves');
  if (!img) return null;
  const n = 1024, c = document.createElement('canvas');
  c.width = c.height = n;
  const g = c.getContext('2d')!;
  for (const [x, y, turn, size] of [[0.5, 0.2, 0.4, 0.36], [0.8, 0.36, 1.9, 0.34], [0.72, 0.74, 3.1, 0.36], [0.36, 0.82, 4.4, 0.32], [0.18, 0.56, 5.3, 0.34], [0.24, 0.26, 2.6, 0.3], [0.5, 0.5, 0.9, 0.38], [0.6, 0.62, 2.2, 0.3]]) {
    g.save(); g.translate(x * n, y * n); g.rotate(turn); g.drawImage(img, -size * n / 2, -size * n / 2, size * n, size * n); g.restore();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

/**
 * Fills a facade canvas (one bay by one storey) with a brick photo. One photo
 * tile is 8 courses, about 0.55 m of modular brick; the tile count is rounded
 * so the bay repeats seamlessly. Returns false if the photo is not loaded.
 */
export function drawBrick(g: CanvasRenderingContext2D, w: number, h: number, name: PhotoName, bay: number, storey: number, filter = 'none') {
  const img = photos.get(name);
  if (!img) return false;
  const nx = Math.max(1, Math.round(bay / 0.55)), ny = Math.max(1, Math.round(storey / 0.55));
  g.save();
  g.filter = filter;
  for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) g.drawImage(img, i * w / nx, j * h / ny, w / nx + 0.5, h / ny + 0.5);
  g.restore();
  return true;
}

// Downloads the campus part of the newest USDA NAIP aerial photo (public domain, 0.6 m per pixel,
// flown 6 and 9 November 2024) and resamples it to the game's map frame:
//   node scripts/fetch-aerial.ts
// Output (git-ignored): data/raw/aerial.rgb (8-bit RGB, rows from north to south, 0.5 m) and
// aerial.json (size, position, and the 0.75 m shift between photo and map that `scripts/aerial.ts align` measured). Only used to check and correct roads and walks; not shipped.
import { writeFile } from 'node:fs/promises';
import { fromUrl } from 'geotiff';
import { project, unproject } from '../src/geo/projection.ts';

const [S, W, N, E] = [32.9745, -96.7600, 32.9975, -96.7415], STEP = 0.5;
const BASE = 'https://naipeuwest.blob.core.windows.net/naip/v002/tx/2024/tx_060cm_2024/32096/';
const FILES = ['m_3209603_nw_14_060_20241106.tif', 'm_3209602_ne_14_060_20241109.tif'];

/** WGS84 to UTM zone 14N (Snyder's series; NAD83 and WGS84 are taken as the same, about 1 m apart here at most). */
function utm14(lat: number, lon: number): [number, number] {
  const a = 6378137, e2 = 6.69437999014e-3, k0 = 0.9996, D = Math.PI / 180, ep = e2 / (1 - e2);
  const p = lat * D, l = (lon + 99) * D, s = Math.sin(p), c = Math.cos(p), t = Math.tan(p) ** 2, C = ep * c * c, A = l * c;
  const n = a / Math.sqrt(1 - e2 * s * s);
  const M = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * p - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * Math.sin(2 * p)
    + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * Math.sin(4 * p) - (35 * e2 ** 3 / 3072) * Math.sin(6 * p));
  return [500000 + k0 * n * (A + (1 - t + C) * A ** 3 / 6 + (5 - 18 * t + t * t + 72 * C - 58 * ep) * A ** 5 / 120),
    k0 * (M + n * Math.tan(p) * (A * A / 2 + (5 - t + 9 * C + 4 * C * C) * A ** 4 / 24 + (61 - 58 * t + t * t + 600 * C - 330 * ep) * A ** 6 / 720))];
}

const [x0, y0] = project(S, W), [x1, y1] = project(N, E);
const w = Math.floor((x1 - x0) / STEP), h = Math.floor((y1 - y0) / STEP);
const out = Buffer.alloc(w * h * 3), done = new Uint8Array(w * h);
const at = (i: number, j: number) => { const { lat, lon } = unproject(x0 + (i + 0.5) * STEP, y1 - (j + 0.5) * STEP); return utm14(lat, lon); };
for (const f of FILES) {
  const img = await (await fromUrl(BASE + f)).getImage();
  const [ox, oy] = img.getOrigin(), [rx, ry] = img.getResolution(), iw = img.getWidth(), ih = img.getHeight();
  const corners = [[S, W], [S, E], [N, W], [N, E]].map(([a, b]) => utm14(a, b));
  const px = corners.map(c => (c[0] - ox) / rx), py = corners.map(c => (c[1] - oy) / ry);
  const win = [Math.max(0, Math.floor(Math.min(...px)) - 2), Math.max(0, Math.floor(Math.min(...py)) - 2), Math.min(iw, Math.ceil(Math.max(...px)) + 2), Math.min(ih, Math.ceil(Math.max(...py)) + 2)];
  console.log(f, 'window', win, 'EPSG', img.getGeoKeys()?.ProjectedCSTypeGeoKey);
  const bands = (await img.readRasters({ window: win, samples: [0, 1, 2] })) as unknown as Uint8Array[];
  const ww = win[2] - win[0], wh = win[3] - win[1];
  let n = 0;
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const k = j * w + i;
    if (done[k]) continue;
    const [ux, uy] = at(i, j), fx = (ux - ox) / rx - 0.5 - win[0], fy = (uy - oy) / ry - 0.5 - win[1];
    const a = Math.floor(fx), b = Math.floor(fy);
    if (a < 0 || b < 0 || a >= ww - 1 || b >= wh - 1) continue;
    const u = fx - a, v = fy - b, q = b * ww + a;
    if (!bands[0][q] && !bands[1][q] && !bands[2][q]) continue; // no data
    for (let c = 0; c < 3; c++) out[k * 3 + c] = Math.round((bands[c][q] * (1 - u) + bands[c][q + 1] * u) * (1 - v) + (bands[c][q + ww] * (1 - u) + bands[c][q + ww + 1] * u) * v);
    done[k] = 1; n++;
  }
  console.log(`  filled ${(100 * n / (w * h)).toFixed(1)}% of the map`);
}
await writeFile('data/raw/aerial.rgb', out);
await writeFile('data/raw/aerial.json', JSON.stringify({ w, h, x0, y1, step: STEP, shift: [0.75, 0], source: FILES.map(f => BASE + f), flown: ['2024-11-06', '2024-11-09'], licence: 'USDA NAIP, public domain', fetched: new Date().toISOString() }));
console.log(`aerial ${w} x ${h} at ${STEP} m`);

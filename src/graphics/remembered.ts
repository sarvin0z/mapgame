// What the graphics settled on, kept between visits, and recovery from a load that crashed.
import { ORDER, type QualityName } from './quality.ts';

const KEY = 'utd-ems-graphics', LOADING = 'utd-ems-loading', SETTINGS = 'utd-ems-settings';

export interface Remembered { level?: QualityName; pixels?: number; detail?: number }

type Store = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;
function json(s: Store, key: string): Record<string, unknown> {
  try { const v = JSON.parse(s.getItem(key) ?? '{}'); return v && typeof v === 'object' ? v : {}; } catch { return {}; }
}
function write(s: Store, key: string, v: string) { try { s.setItem(key, v); } catch { /* storage unavailable */ } }

const positive = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) && v > 0 ? v : undefined);
const level = (v: unknown) => (ORDER.includes(v as QualityName) ? v as QualityName : undefined);

export function recall(s: Store): Remembered {
  const v = json(s, KEY);
  return { level: level(v.level), pixels: positive(v.pixels), detail: positive(v.detail) };
}
export function remember(s: Store, v: Remembered) { write(s, KEY, JSON.stringify(v)); }

/** The detail level chosen in Settings, or undefined for Auto. */
export function chosenLevel(s: Store): QualityName | undefined { return level(json(s, SETTINGS)['quality-select']); }

/**
 * Makes the next start one detail level below `now`, whether that level was automatic or chosen
 * in Settings. Returns false when there is no lower one.
 */
export function stepDown(s: Store, now: QualityName): boolean {
  const i = ORDER.indexOf(now);
  if (i <= 0) return false;
  remember(s, { level: ORDER[i - 1] });
  const set = json(s, SETTINGS);
  if (level(set['quality-select'])) write(s, SETTINGS, JSON.stringify({ ...set, 'quality-select': ORDER[i - 1] }));
  return true;
}

/** Marks a start in progress. Still marked at the next start means this one took the tab down. */
export function markLoading(s: Store, on: boolean) {
  if (on) write(s, LOADING, '1'); else try { s.removeItem(LOADING); } catch { /* storage unavailable */ }
}
export function lastLoadCrashed(s: Store) { try { return s.getItem(LOADING) === '1'; } catch { return false; } }

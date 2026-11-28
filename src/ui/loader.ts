// The loading screen: message, percentage and bar.
export const loading = document.getElementById('loading')!;
export const setLoading = (t: string) => { document.getElementById('load-msg')!.textContent = t; };

/**
 * Loading percentage. Real milestones set a floor (`at`) and the ceiling of the current stage
 * (`cap`); between milestones the figure creeps toward the ceiling so it never looks stalled,
 * and the shown number eases toward its target every frame, so it counts up smoothly.
 */
export const loader = (() => {
  const pct = document.getElementById('load-pct')!.firstChild!, bar = document.getElementById('load-bar')!, meter = loading.querySelector('.load-meter')!;
  let target = 0, cap = 4, shown = 0, last = performance.now(), stop = false;
  const tick = (now: number) => {
    if (stop) return;
    const dt = Math.min(0.1, (now - last) / 1000); last = now;
    target = Math.min(cap, target + dt * 2.5);
    shown += (target - shown) * (1 - Math.exp(-dt * 7));
    const v = Math.min(100, Math.floor(shown + 0.02));
    pct.nodeValue = String(v);
    bar.style.transform = `scaleX(${(shown / 100).toFixed(4)})`;
    meter.setAttribute('aria-valuenow', String(v));
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  // Frames can stall (a background tab, a long main-thread step); a timer keeps the count moving.
  const timer = setInterval(() => { if (stop) clearInterval(timer); else if (performance.now() - last > 90) tick(performance.now()); }, 100);
  return {
    /** A milestone: progress is at least `at`, and may creep up to `cap` before the next one. */
    set(at: number, cap2: number, msg?: string) { target = Math.max(target, at); cap = Math.max(cap2, target); shown = Math.max(shown, at - 4); if (msg) setLoading(msg); },
    /** Lets the browser paint the new figure before a long synchronous step. */
    paint: () => new Promise<void>(r => { let done = false; const go = () => { if (!done) { done = true; r(); } }; requestAnimationFrame(() => requestAnimationFrame(go)); setTimeout(go, 80); }),
    /** Runs the count to 100 %; resolves when it shows. */
    async finish() { target = cap = 100; for (let i = 0; i < 40 && shown < 99.5; i++) await new Promise(r => setTimeout(r, 16)); stop = true; pct.nodeValue = '100'; bar.style.transform = 'scaleX(1)'; },
  };
})();

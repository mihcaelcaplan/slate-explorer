// The idle turn: a slow turn of the map while nobody touches it. Wanted or not is the reader's choice (set); a hand on the map, a menu, the card, a page being
// scrolled or a hidden tab only hold it. Once nothing has happened for a moment it goes on by itself, easing in from the angle it was left at.
// Same pace and same waits as in the Space tab (src/tabs/space/stage.js), which also shares the device setting: localStorage 'slate-explorer.idle', 'on' or 'off'.
const QUIET = 1500, EASE = 1.2, SPEED = .13;      // milliseconds; seconds; radians a second
const USED = '#dock, .beside', OPEN = 'dialog[open], details.older[open], [role=menu]:not([hidden]), [role=dialog]:not([hidden])';
const HANDS = ['scroll', 'pointerdown', 'input', 'wheel'];      // anywhere on the page
// box: the map's frame. may(): is there anything to turn. held(): is something else moving it. turn(angle). settle(): it has just stopped.
export function createIdle({ box, may, held, turn, settle }) {
  let on = false, pace = 0, touched = -1e9, frame = 0, wait = 0, last = 0, sight = true;
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), wants = () => on && !calm.matches && may();
  const inUse = () => { const f = document.activeElement; return document.hidden || !!document.querySelector(OPEN) || !!f && (f.matches('select, input[type=search], input[type=text]') || !!f.closest(USED)); };
  const free = t => { if (held() || inUse() || !sight) { touched = t; return false; } return t - touched > QUIET; };
  const stop = () => { last = 0; if (pace) { pace = 0; settle(); } };
  const ask = () => { if (wants()) frame ||= requestAnimationFrame(go); else stop(); };
  const later = () => { wait ||= setTimeout(() => { wait = 0; if (!wants()) return; if (free(performance.now())) ask(); else later(); }, 200); };      // held: look again now and then, without drawing
  function go(t) {
    frame = 0; if (!wants()) return stop(); if (!free(t)) { stop(); return later(); }
    const dt = last ? Math.min(.05, (t - last) / 1000) : 0; last = t; pace = Math.min(1, pace + dt / EASE + 1e-6); turn(dt * SPEED * pace * pace * (3 - 2 * pace)); frame = requestAnimationFrame(go);
  }
  const touch = () => { touched = performance.now(); stop(); if (wants()) later(); };
  const eye = new IntersectionObserver(x => { sight = x.at(-1).isIntersecting; }); eye.observe(box); for (const t of HANDS) addEventListener(t, touch, { capture: true, passive: true }); calm.addEventListener('change', ask);
  return {
    set(x) { on = !!x; touched = -1e9; ask(); }, on: () => on, turning: () => pace > 0, touch, wake: ask,
    end() { on = false; cancelAnimationFrame(frame); clearTimeout(wait); eye.disconnect(); for (const t of HANDS) removeEventListener(t, touch, { capture: true }); calm.removeEventListener('change', ask); },
  };
}

// Experiment 1: turn through the main directions of a layer around one show.
import { h, tag } from '../../core/dom.js';
import { AXIS } from './spaces.js';
import { swap } from './maths.js';
import { oneScene } from './one.js';

export function axes(lab) {
  let S = null, now = [0, 1, 2], fresh = [0, 1, 2], past = [], turnNow = null, touring = false, timer = 0, pin = null, last = null;      // now: the axis in each slot; fresh: slots, the longest unchanged first
  const slots = h('div', { class: 'space-slots' }), steps = h('div'), K = () => S.axes.length;
  const poles = k => { const a = S.axes[k]; return a.low ? [a.low, a.high] : a.like ? a.like.map(i => `like ${lab.name(i)}`) : [`axis ${k + 1}`, '']; }, title = k => { const a = S.axes[k]; return a.low ? `${a.low} – ${a.high}` : `axis ${k + 1}`; };
  const marks = (slot, k) => ({ dir: S.main[k], color: AXIS[slot], low: poles(k)[0], high: poles(k)[1] });

  function still() { const F = now.map(k => S.main[k]); turnNow = null; lab.stage.show(last = oneScene(lab, S, { path: { at: () => F }, from: pin, to: pin, axes: now.map((k, s) => marks(s, k)) }), 0); draw(); }
  function go(slot, k, ms = 2600) {
    if (now.includes(k)) return; const F = now.map(j => S.main[j]), was = now[slot], list = [...now.map((j, s) => marks(s, j)), marks(slot, k)];
    lab.stage.show(last = oneScene(lab, S, { path: swap(F, slot, S.main[k]), from: pin, to: pin, axes: list }), 0); now = now.map((j, s) => (s === slot ? k : j)); fresh = [...fresh.filter(s => s !== slot), slot]; turnNow = { slot, was, k }; save(); draw(); lab.stage.play(1, ms, () => { draw(); if (touring) later(900); });
  }
  const free = (from, step) => { let k = from; do k = (k + step + K()) % K(); while (now.includes(k)); return k; };
  function next() { const s = fresh[0]; past.push([s, now[s]]); go(s, free(turnNow ? turnNow.k : Math.max(...now), 1)); }
  function previous() { tour(false); const p = past.pop(); if (p) { go(p[0], p[1]); fresh = [p[0], ...fresh.filter(s => s !== p[0])]; turnNow.k = Math.max(...now); } }
  // The tour goes on by itself; a hand on the picture only holds it, like the idle turn.
  const later = ms => { clearTimeout(timer); timer = setTimeout(() => (lab.stage.free() ? next() : later(300)), ms); };
  function tour(on) { touring = on; clearTimeout(timer); if (on) next(); draw(); }
  const save = () => lab.put('axes', now.join('.') === '0.1.2' ? null : now.join('.'));
  const step = (s, d) => { tour(false); past.push([s, now[s]]); go(s, free(now[s], d), 1800); };

  function draw() {
    steps.replaceChildren(h('div', { class: 'controls' }, h('button', { type: 'button', onclick: previous, disabled: !past.length }, 'Previous axis'), h('button', { type: 'button', class: 'go', onclick: () => { tour(false); next(); } }, 'Next axis'), h('button', { type: 'button', 'aria-pressed': String(touring), onclick: () => tour(!touring) }, touring ? 'Stop the tour' : 'Tour')));
    slots.replaceChildren(...now.map((k, s) => h('div', { class: 'space-slot', style: `--c:${AXIS[s]}` }, h('button', { type: 'button', 'aria-label': `Another axis before ${title(k)}`, onclick: () => step(s, -1) }, '‹'), h('span', {}, h('b', {}, title(k)), ` ${(100 * S.axes[k].share).toFixed(0)}%`, turnNow?.slot === s && lab.stage.playing() ? h('span', { class: 'muted' }, ` for ${title(turnNow.was)}`) : ''), h('button', { type: 'button', 'aria-label': `Another axis after ${title(k)}`, onclick: () => step(s, 1) }, '›'))));
    lab.say([`These three axes hold ${Math.round(100 * now.reduce((t, k) => t + S.axes[k].share, 0))}% of all differences between shows in this layer; all ${K()} hold ${Math.round(100 * S.axes.reduce((t, a) => t + a.share, 0))}%. No show moves here: only the side one looks from. `, lab.names ? tag(lab.names) : '', now.some(k => !S.axes[k].low) ? ' An axis with only a number had no pair of words that passed the test; its ends show an example each.' : '']);
  }
  return {
    controls: steps, under: slots, wants: ['layer'],
    pose(space, i) { const other = S !== space[0]; S = space[0]; const was = pin; pin = i; clearTimeout(timer); if (other) { past = []; const saved = (lab.get('axes') || '').split('.').map(Number); now = saved.length === 3 && new Set(saved).size === 3 && saved.every(k => k >= 0 && k < K()) ? saved : [0, 1, 2]; fresh = [0, 1, 2]; }
      if (other || was == null || was === i) { still(); if (touring) later(900); return; }
      const F = now.map(k => S.main[k]); turnNow = null; lab.stage.show(last = oneScene(lab, S, { path: { at: () => F }, from: was, to: i, axes: now.map((k, s) => marks(s, k)) }), 0); draw(); lab.stage.play(1, 1200, () => { still(); if (touring) later(900); }); },
    replay: () => { if (turnNow) { lab.stage.seek(0); lab.stage.play(1, 2600); } else next(); },
    touch() { if (touring) later(300); }, halt() { if (touring) tour(false); }, end() { clearTimeout(timer); touring = false; },
  };
}

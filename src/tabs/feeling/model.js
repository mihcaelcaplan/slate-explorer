// The numbers behind every view. Pure: takes the bundle, draws nothing, changes no score.
import { ELEMENTS } from '../../core/evidence.js';
import { mainPeriod } from '../../core/lines.js';

// One colour per feeling, fixed. Ring order checked so that neighbours on the glyph stay apart for
// colour-blind readers (worst neighbouring pair ΔE 15.7 under protan, deutan and tritan simulation).
// Colour is the third cue: position on the glyph and the two-letter code come first.
export const COLOR = { warmth: '#f47230', amusement: '#a0489e', wonder: '#008a17', hope: '#00b894', longing: '#8a6a1e',
  grief: '#257de0', shame: '#f2a600', anger: '#d03b3b', dread: '#ee7fac', tension: '#6a4ce2' };
export const CODE = { warmth: 'Wa', amusement: 'Am', wonder: 'Wo', hope: 'Ho', longing: 'Lo', grief: 'Gr', shame: 'Sh', anger: 'An', dread: 'Dr', tension: 'Te' };

export const seasonLabel = p => (p.seasons === 'all' ? '' : `s${p.seasons}`);
export const vec = p => ELEMENTS.map(e => p.elements[e]?.score ?? null);
export const complete = p => vec(p).every(v => v != null);
export const dist = (a, b) => Math.hypot(...a.map((v, i) => v - b[i]));

// One item per show and period. `main` is the period in force in the chosen year.
export function items(data, year) {
  return Object.keys(data.feelings).filter(id => data.shows[id]).flatMap(id => {
    const main = mainPeriod(data, id, year), ps = data.feelings[id].periods;
    return ps.map((p, i) => ({ id, i, key: `${id}/${i}`, p, v: vec(p), main: p === main, w: 1 / ps.length }));
  });
}

// Principal components of the ten scores, each show counting once however many periods it has.
// Only rows with all ten scores go in; a sparser set (two feelings read from text) would be placed otherwise.
export function pca(rows) {
  const full = rows.filter(r => r.v.every(v => v != null)), n = ELEMENTS.length;
  const W = full.reduce((a, r) => a + r.w, 0);
  const mean = ELEMENTS.map((_, j) => full.reduce((a, r) => a + r.w * r.v[j], 0) / W);
  const cov = ELEMENTS.map((_, a) => ELEMENTS.map((_, b) => full.reduce((s, r) => s + r.w * (r.v[a] - mean[a]) * (r.v[b] - mean[b]), 0) / W));
  const total = cov.reduce((s, row, i) => s + row[i], 0);
  const axes = [];
  for (let k = 0; k < 2; k++) {
    let x = ELEMENTS.map((_, i) => Math.cos(i * 1.7 + k)), val = 0;
    for (let it = 0; it < 500; it++) {
      let y = cov.map(row => row.reduce((s, c, j) => s + c * x[j], 0));
      for (const a of axes) { const d = y.reduce((s, c, j) => s + c * a.dir[j], 0); y = y.map((c, j) => c - d * a.dir[j]); }
      val = Math.hypot(...y); x = y.map(c => c / (val || 1));
    }
    // A fixed sign, so the picture does not flip: the lighter feelings point right and up.
    if (x[0] + x[1] + x[3] < 0) x = x.map(c => -c);
    axes.push({ dir: x, share: val / total });
  }
  const place = v => axes.map(a => v.reduce((s, c, j) => s + (c - mean[j]) * a.dir[j], 0));
  const pull = a => { const o = ELEMENTS.map((e, j) => [e, a.dir[j]]).sort((p, q) => q[1] - p[1]);
    return { plus: o.filter(x => x[1] > 0.25).slice(0, 3).map(x => x[0]), minus: o.reverse().filter(x => x[1] < -0.25).slice(0, 3).map(x => x[0]) }; };
  return { axes, mean, place, pulls: axes.map(pull), n: full.length };
}

// Average profile of a list of items, each show counting once.
export function average(list) {
  const W = list.reduce((a, r) => a + r.w, 0);
  return ELEMENTS.map((_, j) => (W ? list.reduce((a, r) => a + r.w * (r.v[j] ?? 0), 0) / W : 0));
}

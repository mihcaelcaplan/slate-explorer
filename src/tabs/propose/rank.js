// Which proposals first, and why to doubt each. Pure: used by the tab and by scripts/propose.
// No weighted score: a proposal passes checks or it does not, and the count of passes is what sorts.
import { evidenceFor } from '../../core/evidence.js';

export const CHECKS = [
  ['copy', 'Not a renamed show', p => (p.checks?.copy ? !p.checks.copy.is_copy : null)],
  ['far', 'Not close to an existing show', p => (p.checks?.nearest ? !p.checks.nearest.too_close : null)],
  ['parent', 'Parent can be read back', p => p.checks?.readback?.parent_hit ?? null],
  ['tone', 'Tone reads back', p => p.checks?.tone?.hit ?? null],
  ['twist', 'Twist can be read back', p => p.checks?.readback?.twist_hit ?? null],
];
export const passes = p => CHECKS.filter(([, , f]) => f(p) === true).length;

// What a slate has: how many of its shows use each twist and each kind of parent, among those whose lineage is known.
export function slateHas(shows, ids) {
  const known = ids.filter(id => shows[id]), kinds = {}, twists = {};
  for (const id of known) { (kinds[shows[id].kind] ??= []).push(id); for (const t of [shows[id].twist].flat()) (twists[t] ??= []).push(id); }
  return { known, unknown: ids.filter(id => !shows[id]), kinds, twists };
}
// 2: neither the kind of parent nor the twist is on the slate; 1: one of them; 0: it has both.
export const fit = (p, has) => (has.kinds[p.kind]?.length ? 0 : 1) + (has.twists[p.twist]?.length ? 0 : 1);

export function rank(list, has) {
  const copy = p => (p.checks?.copy?.is_copy ? 1 : 0), far = p => p.checks?.nearest?.sim ?? 1;
  return [...list].sort((a, b) => copy(a) - copy(b) || (has ? fit(b, has) - fit(a, has) : 0) || passes(b) - passes(a) || far(a) - far(b));
}
export { evidenceFor };

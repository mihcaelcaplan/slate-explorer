// The slate-level numbers. Pure.
import { ELEMENTS } from '../../core/evidence.js';

export function spread(data, showIds) {
  const ids = showIds.filter(id => data.feelings[id]);
  const reach = (id, e) => Math.max(...data.feelings[id].periods.map(p => p.elements[e]?.score ?? 0));
  const offered = Object.fromEntries(ELEMENTS.map(e => [e, ids.filter(id => reach(id, e) >= 2)]));
  const group = key => {
    const m = new Map();
    for (const id of ids) for (const k of new Set(data.feelings[id].periods.map(key))) m.set(k, [...(m.get(k) || []), id]);
    return [...m].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]));
  };
  const leads = group(p => p.lead), pairs = group(p => `${p.lead} against ${p.counter}`);
  const neverTogether = !ids.length ? [] : ELEMENTS.flatMap((a, i) => ELEMENTS.slice(i + 1)
    .filter(b => !ids.some(id => data.feelings[id].periods.some(p => p.elements[a]?.score >= 2 && p.elements[b]?.score >= 2)))
    .map(b => `${a} + ${b}`));
  return { n: ids.length, offered, leads, pairs, neverTogether,
    neverFull: ids.length ? ELEMENTS.filter(e => !ids.some(id => reach(id, e) === 3)) : [],
    never: ids.length ? ELEMENTS.filter(e => !offered[e].length) : [], neverLead: ids.length ? ELEMENTS.filter(e => !leads.some(([k]) => k === e)) : [] };
}

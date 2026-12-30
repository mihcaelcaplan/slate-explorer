// The one place that knows where the vocabulary comes from. Everything else uses this shape:
// { standin, source, kinds: [{ id, name }], twists: [{ id, name, says }],
//   shows: { id: { title?, kind, twist (id or list), twist_text?, parents: [{ id?, title }], evidence } } }
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT } from './plan.mjs';
export const TWISTS = process.env.TWISTS_DIR || join(ROOT, 'data/twists');

export async function source() {
  if (!existsSync(TWISTS)) return (await import('./standin/make.mjs')).default;
  throw new Error('data/twists is here, but nothing reads it yet: write the adapter in scripts/propose/source.mjs');
}
export const cellsOf = src => {
  const full = new Map();
  for (const [id, x] of Object.entries(src.shows)) for (const t of [x.twist].flat().filter(Boolean)) { const k = `${x.kind}/${t}`; full.set(k, [...(full.get(k) || []), id]); }
  return full;
};
export const emptyCells = src => { const full = cellsOf(src); return src.kinds.flatMap(k => src.twists.filter(t => !full.has(`${k.id}/${t.id}`)).map(t => ({ kind: k.id, twist: t.id }))); };

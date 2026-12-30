// Every show the twist lane knows, and those it does not yet (WB, UPN, Syfy), by the ids it uses: "bbc/x", and plain ids for the rosters.
import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT } from './plan.mjs';
export function records() {
  const out = {};
  const dir = (base, d, prefix) => { for (const f of readdirSync(join(ROOT, base, d))) if (f.endsWith('.json')) { const r = JSON.parse(readFileSync(join(ROOT, base, d, f), 'utf8')); if (r?.id && r.title) out[prefix ? `${d}/${r.id}` : r.id] ??= { ...r, key: prefix ? `${d}/${r.id}` : r.id, from: d }; } };
  for (const d of ['apple', 'hbo']) dir('data/roster', d, false);
  if (existsSync(join(ROOT, 'data/pool'))) for (const e of readdirSync(join(ROOT, 'data/pool'), { withFileTypes: true })) if (e.isDirectory() && e.name !== '_premiere') dir('data/pool', e.name, true);
  return out;
}
export const year = r => +(r.first_release || '').slice(0, 4) || null;
export const story = r => r.premise_text || (r.opening_about ? r.opening_text : null) || null;

// Fails when the Space data was made from another pool than the one in public/data: other shows, another order, or other vectors.
import fs from 'node:fs';
import { crc32 } from 'node:zlib';
const read = f => fs.readFileSync(new URL(`../../public/data/${f}`, import.meta.url)), json = f => JSON.parse(read(f)), wrong = [];
const ids = json('pool-shows.json').shows.map(x => x.id), order = crc32(ids.join('\n')), { made_from: from, layers } = json('space.json'), words = json('space-words.json');
if (from?.order !== order) wrong.push(`space.json was made from ${from?.shows ?? 'an unknown number of'} shows in another order; the pool now has ${ids.length}`);
if (words.order !== order) wrong.push('space-words.json was made from another order of shows');
for (const [f, c] of Object.entries(from?.files || {})) if (crc32(read(f)) !== c) wrong.push(`${f} has changed since the directions were made`);
for (const [l, x] of Object.entries(words.layers || {})) if (read(`space-words-${l}.bin`).length !== 2 * x.per * ids.length) wrong.push(`space-words-${l}.bin has the wrong length`);
if (read('space-directions.bin').length !== Object.values(layers).reduce((t, x) => t + 2 * 12 * x.dims, 0)) wrong.push('space-directions.bin has the wrong length');
const names = Object.keys(layers); names.forEach((a, i) => names.slice(i + 1).forEach(b => { if (read(`space-turn-${a}-${b}.bin`).length !== 2 * layers[a].dims * layers[b].dims) wrong.push(`space-turn-${a}-${b}.bin has the wrong length`); }));
if (wrong.length) { console.error(`Space data does not match the map:\n- ${wrong.join('\n- ')}\nRun: sh scripts/space/build.sh`); process.exit(1); }
console.log(`Space data matches the pool of ${ids.length} shows.`);

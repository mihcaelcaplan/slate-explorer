// The wide pool: one record and one text vector per show. Two files, read once, by whichever tab asks first.
import { json } from './data.js';
import { unpack } from './taste-maths.js';

export function createPool({ taste }) {
  let got = null, asked = null;
  async function read() {
    const [file, r] = await Promise.all([json('pool-shows.json'), fetch(`${import.meta.env.BASE_URL}data/pool-vectors.bin`)]);
    const html = (r.headers.get('content-type') || '').includes('html'); // the dev server's answer for a missing file
    if (!file || !r.ok || html) throw new Error('The wide pool is not built yet (public/data/pool-shows.json and pool-vectors.bin).');
    const bytes = await r.arrayBuffer();
    if (bytes.byteLength !== file.shows.length * file.dims) throw new Error(`pool-vectors.bin has ${bytes.byteLength} bytes; ${file.shows.length} shows of ${file.dims} need ${file.shows.length * file.dims}.`);
    const { shows, dims, evidence } = file;
    const index = new Map(shows.map((x, i) => [x.id, i]));
    const short = new Map(shows.filter(x => x.slug).map(x => [x.slug, x.id]));
    got = { shows, dims, evidence, index, short, vectors: unpack(bytes, dims) };
    taste.settle(short);
    return got;
  }
  return {
    // -> { shows, dims, evidence, index: Map id -> row, vectors: Float32Array of unit rows }
    load: () => (asked ??= read().catch(e => { asked = null; throw e; })),
    loaded: () => got,
    // By address or short id. null until loaded.
    find: id => got?.shows[got.index.get(got.short.get(id) || id)] || null,
  };
}

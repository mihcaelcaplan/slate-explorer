// Loads the two generated files. Missing files give an empty dataset, not a crash.
const EMPTY = {
  shows: {}, seasons: {}, feelings: {}, characters: {}, ties: {}, worlds: {}, people: {},
  relations: [], claims: [], roles: {}, meta: { years: [], default_year: null, slates: [], rosters: [] },
};

// Big files a single tab needs are read by that tab: json('clusters.json').
export async function json(name) {
  const r = await fetch(`${import.meta.env.BASE_URL}data/${name}`);
  // The dev server answers a missing file with index.html, so look at the type too.
  if (!r.ok || !(r.headers.get('content-type') || '').includes('json')) return null;
  return r.json();
}

export async function load() {
  const [bundle, layouts] = await Promise.all([json('bundle.json'), json('layouts.json')]);
  return { data: { ...EMPTY, ...(bundle || {}) }, layouts, missing: { bundle: !bundle, layouts: !layouts } };
}

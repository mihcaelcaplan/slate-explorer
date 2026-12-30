// The tab registry. A tab appears when src/tabs/<id>/index.js exists, in this order.
// To add one: create the folder and put its id here. To drop one: take its id out.
const ORDER = ['roster', 'meaning', 'time', 'patterns', 'feeling', 'people'];

const found = import.meta.glob('./*/index.js', { eager: true });

export const tabs = ORDER.map(id => found[`./${id}/index.js`]).filter(Boolean);

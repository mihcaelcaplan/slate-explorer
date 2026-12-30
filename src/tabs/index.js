// The tab registry. A tab appears when src/tabs/<id>/index.js exists, in this order.
// To add one: create the folder and put its id here. To drop one: take its id out.
const ORDER = ['roster', 'propose', 'meaning', 'patterns', 'feeling', 'people'];

// Archive: tabs that are gone, one line on why, and where their addresses lead now.
export const ARCHIVE = {
  time: { now: 'meaning', filters: { 'meaning.view': 'time' }, why: 'Folded into Meaning (round two): the same cloud; its year slider and on-air lists taught more than a second map did.' },
};

const found = import.meta.glob('./*/index.js', { eager: true });

export const tabs = ORDER.map(id => found[`./${id}/index.js`]).filter(Boolean);

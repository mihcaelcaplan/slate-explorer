// The tab registry. Meaning is the view; the others sit under "Older views" and keep their addresses.
// A tab appears when src/tabs/<id>/index.js exists, in this order.
// To add one: create the folder and put its id here. To drop one: take its id out.
const ORDER = ['meaning', 'space', 'roster', 'propose', 'patterns', 'feeling', 'people'];
export const HOME = 'meaning';
export const FRONT = [HOME, 'space'];      // the tabs in the top bar; the others sit under "Older views"

// Archive: tabs that are gone, one line on why, and where their addresses lead now.
export const ARCHIVE = {
  time: { now: 'meaning', filters: { 'meaning.view': 'time' }, why: 'Folded into Meaning (round two): the same cloud; its year slider and on-air lists taught more than a second map did.' },
};

const found = import.meta.glob('./*/index.js', { eager: true });

export const tabs = ORDER.map(id => found[`./${id}/index.js`]).filter(Boolean);

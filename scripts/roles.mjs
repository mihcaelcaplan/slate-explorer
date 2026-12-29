// Calculates roles per show, slate and year. The words of each rule live in data/roles/rules.json;
// this file holds the test for each. If the words change, the build stops until the test is updated.
const MONTH = 30.4375 * 864e5;
const months = (a, b) => (Date.parse(b) - Date.parse(a)) / MONTH;
const r1 = n => Math.round(n * 10) / 10;
const median = l => { const s = [...l].sort((a, b) => a - b), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };

// Each test gets { show, year, dated, slate, starts, sizeOf } and returns its inputs, or null for no match.
// input = { name, value, tag }: the tag is the evidence the number rests on.
const TESTS = {
  extender: {
    rule: "The show's world contains another show whose first season started earlier.",
    test: ({ show, starts, shows, slate }) => {
      if (!show.world) return null;
      const older = Object.values(shows).filter(o => o.id !== show.id && o.world === show.world && starts[o.id] && starts[o.id] < starts[show.id]);
      return older.length ? older.map(o => ({ name: `earlier show in world ${show.world}`,
        value: `${o.title}, ${starts[o.id]}${o.slates.some(s => s.owner === slate) ? '' : ', outside this slate'}`, tag: 'fact' })) : null;
    },
  },
  event: {
    rule: 'Season size is 4 or 5, and the gap to the previous season is 20 months or more (or the show is limited).',
    test: ({ show, year, dated, sizeOf }) => {
      for (const [i, s] of dated.entries()) {
        if (+s.start.slice(0, 4) !== year) continue;
        const size = sizeOf(s), gap = i ? months(dated[i - 1].start, s.start) : null;
        if (size.value >= 4 && (show.status_kind === 'limited' || gap >= 20))
          return [{ ...size, name: `season ${s.n} size` }, show.status_kind === 'limited' ? { name: 'status', value: 'limited', tag: 'fact' }
            : { name: 'months between season starts', value: r1(gap), tag: 'fact' }];
      }
      return null;
    },
  },
  anchor: {
    rule: 'By this year the show has released 3 or more seasons, and one of them started in this year or the year before.',
    test: ({ year, dated }) => {
      const out = dated.filter(s => +s.start.slice(0, 4) <= year), last = out.at(-1);
      return out.length >= 3 && +last.start.slice(0, 4) >= year - 1
        ? [{ name: `seasons released by ${year}`, value: out.length, tag: 'fact' }, { name: 'latest season start', value: last.start, tag: 'fact' }] : null;
    },
  },
  return_engine: {
    rule: 'Repeatable score is 4 or 5, and the median gap between season starts is 14 months or less (with one season: the next season is dated within 14 months).',
    test: ({ show, year, dated }) => {
      if (!(show.scores?.repeatable >= 4)) return null;
      const n = dated.filter(s => +s.start.slice(0, 4) <= year).length;
      const use = n === 1 ? dated.slice(0, 2) : dated.slice(0, n);
      if (use.length < 2) return null;
      const gap = median(use.slice(1).map((s, i) => months(use[i].start, s.start)));
      return gap <= 14 ? [{ name: 'repeatable score', value: show.scores.repeatable, tag: 'judged' },
        { name: n === 1 ? 'months to the next dated season' : `median months between season starts by ${year}`, value: r1(gap), tag: 'fact' }] : null;
    },
  },
  experiment: {
    rule: 'Strange score is 4 or 5 and size is 1 or 2.',
    test: ({ show }) => (show.scores?.strange >= 4 && show.scores?.size && show.scores.size <= 2
      ? [{ name: 'strange score', value: show.scores.strange, tag: 'judged' }, { name: 'size', value: show.scores.size, tag: show.evidence?.['scores.size']?.tag || show.evidence?.scores?.tag || 'judged' }] : null),
  },
  maker_bet: {
    rule: "This is the show's first or second year, it is not in an existing world, and 'maker' is among its bets with a source or reason.",
    test: ({ show, shows, year, starts, first }) => {
      if (year > first + 1 || !show.bets?.includes('maker')) return null;
      // A world exists already if an older show in the data is set in it, or if the world was itself a bet.
      const inWorld = show.world && (show.bets.includes('world')
        || Object.values(shows).some(o => o.id !== show.id && o.world === show.world && starts[o.id] < starts[show.id]));
      if (inWorld) return null;
      return [{ name: 'year of the show', value: year - first + 1, tag: 'fact' }, { name: 'bets', value: show.bets.join(', '), tag: show.evidence?.bets?.tag || 'judged' }];
    },
  },
};

export function calculateRoles(rules, shows, seasons, lastYear) {
  for (const r of rules.rules) {
    if (!TESTS[r.role]) throw new Error(`data/roles/rules.json: no test for role “${r.role}”. Add one in scripts/roles.mjs.`);
    if (TESTS[r.role].rule !== r.rule) throw new Error(`data/roles/rules.json: the words of “${r.role}” changed. Update its test in scripts/roles.mjs.`);
    if (!rules.precedence.includes(r.role)) throw new Error(`data/roles/rules.json: “${r.role}” is not in precedence.`);
  }
  const datedOf = id => (seasons[id]?.seasons || []).filter(s => s.start).sort((a, b) => (a.start < b.start ? -1 : 1));
  const starts = Object.fromEntries(Object.keys(shows).map(id => [id, datedOf(id)[0]?.start || null]));
  const roles = {};
  for (const show of Object.values(shows)) {
    const dated = datedOf(show.id);
    if (!dated.length) continue; // no dates, no years, no role
    const first = +dated[0].start.slice(0, 4), last = dated.at(-1);
    const to = Math.max(+(last.end || last.start).slice(0, 4), show.status_kind === 'running' ? lastYear : 0);
    const sizeOf = s => (s.size != null
      ? { value: s.size, tag: s.evidence?.size?.tag || seasons[show.id].evidence?.size?.tag || seasons[show.id].evidence?.seasons?.tag || 'judged' }
      : { value: show.scores?.size ?? null, tag: 'judged' });
    roles[show.id] = {};
    for (const { owner } of show.slates) {
      const byYear = roles[show.id][owner] = {};
      for (let year = first; year <= to; year++) {
        const matched = rules.precedence.flatMap(role => {
          const r = rules.rules.find(r => r.role === role);
          const inputs = r && TESTS[role].test({ show, shows, year, dated, slate: owner, starts, sizeOf, first });
          return inputs ? [{ role, rule: r.rule, inputs }] : [];
        });
        byYear[year] = { primary: matched[0]?.role || null, matched, tag: 'calculated' };
      }
    }
  }
  return roles;
}

// What is generated, and what each generator may see. Nothing here knows how the judge works.
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '../..');
export const OUT = process.env.GENERATED_DIR || join(ROOT, 'data/generated');
export const ROSTER = process.env.ROSTER_DIR || join(ROOT, 'data/roster');
export const PER_BATCH = 16;
export const SAMPLE = 24; // real premises shown to a batch, of 112 (Apple) and 146 (HBO)

// target   the studio the pitches are meant for, and scored against
// says     the studio name in the prompt (null: no studio is mentioned)
// shows    whose real premises are in the prompt ([]: none)
// control  null for the plain batches; otherwise what is different
export const ROUND0 = [
  { id: 'r0-apple', target: 'apple', says: 'Apple TV', shows: ['apple'], control: null },
  { id: 'r0-hbo', target: 'hbo', says: 'HBO', shows: ['hbo'], control: null },
  { id: 'r0-neither', target: 'neither', says: null, shows: ['apple', 'hbo'], control: null },
  { id: 'r0-apple-name-only', target: 'apple', says: 'Apple TV', shows: [], control: 'name_only' },
  { id: 'r0-hbo-name-only', target: 'hbo', says: 'HBO', shows: [], control: 'name_only' },
  { id: 'r0-apple-premises-only', target: 'apple', says: null, shows: ['apple'], control: 'premises_only' },
  { id: 'r0-hbo-premises-only', target: 'hbo', says: null, shows: ['hbo'], control: 'premises_only' },
  { id: 'r0-apple-swapped', target: 'apple', says: 'Apple TV', shows: ['hbo'], control: 'swapped' },
  { id: 'r0-hbo-swapped', target: 'hbo', says: 'HBO', shows: ['apple'], control: 'swapped' },
  { id: 'r0-nothing', target: null, says: null, shows: [], control: 'nothing' },
];

// The loop starts from the plain batches. no_verdict sees its last round but not what the judge said:
// what happens there is repetition, not feedback.
export const LOOP = [
  { arm: 'apple', target: 'apple', says: 'Apple TV', verdict: true },
  { arm: 'hbo', target: 'hbo', says: 'HBO', verdict: true },
  { arm: 'neither', target: 'neither', says: null, verdict: true },
  { arm: 'apple-no-verdict', target: 'apple', says: 'Apple TV', verdict: false, start: 'apple' },
  { arm: 'hbo-no-verdict', target: 'hbo', says: 'HBO', verdict: false, start: 'hbo' },
];
export const batchOf = (arm, round) => `r${round}-${arm.arm}`;
export const before = (arm, round) => (round === 1 ? `r0-${arm.start || arm.arm}` : batchOf(arm, round - 1));

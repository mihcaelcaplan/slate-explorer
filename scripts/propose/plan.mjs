// What the proposer is asked for. Conditioned on a parent and a twist, never on a studio: round 0 of scripts/generate
// showed that a studio's name moves nothing.
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '../..');
export const OUT = process.env.PROPOSALS_DIR || join(ROOT, 'data/proposals/wide');
export const PER_BATCH = 16;
// The test of one voice. The same 16 parents in every arm that has parents, so only the twist differs. Two runs of each,
// because one run of a prompt differs from the next by up to 0.10 in variety.
// Every arm but "nothing" also gets a tone, the same one for the same line, except in other_tone.
export const ARMS = {
  cell: 'parent and twist of an empty cell',
  no_twist: 'the same parents, no twist',
  wrong_twist: 'the same parents, with a twist dealt from another cell',
  other_tone: 'the same cells with the opposite tone',
  nothing: 'no parent, no twist, no tone',
};
export const RUNS = 2;

// Tones a text can be checked for. The reviews lane found that a show's text, read against a plain sentence for a feeling,
// tracks the hand scores for these three (0.6 to 0.8 in two models) and not reliably for the other seven. So only these are
// asked for: a tone nobody can check is not worth stating.
export const TONES = [
  { id: 'amusement', name: 'funny', opposite: 'dread', says: 'It is funny: people are ridiculous, and their troubles are played for laughs.' },
  { id: 'dread', name: 'full of dread', opposite: 'amusement', says: 'It is full of dread: something terrible is coming, and the people in it can feel it.' },
  { id: 'wonder', name: 'full of wonder', opposite: 'dread', says: 'It is full of wonder: the world is larger and stranger than the people in it thought.' },
];

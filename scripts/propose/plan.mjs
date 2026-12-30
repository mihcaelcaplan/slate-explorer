// What the proposer is asked for. Conditioned on a parent and a twist, never on a studio: round 0 of scripts/generate
// showed that a studio's name moves nothing.
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '../..');
export const OUT = process.env.PROPOSALS_DIR || join(ROOT, 'data/proposals');
export const PER_BATCH = 16;
// The test of one voice. The same 16 parents in every arm that has parents, so only the twist differs. Two runs of each,
// because one run of a prompt differs from the next by up to 0.10 in variety.
export const ARMS = {
  cell: 'parent and twist of an empty cell',
  no_twist: 'the same parents, no twist',
  wrong_twist: 'the same parents, with a twist dealt from another cell',
  nothing: 'no parent, no twist',
};
export const RUNS = 2;

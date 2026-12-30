// node scripts/twists/run.mjs <pool|parents|words|tests|vocabulary|ask> [arguments]     See README.md.
import { fileURLToPath } from 'node:url';
import { runPython } from '../embed/python.mjs';

const [step] = process.argv.splice(2, 1);
if (!/^[a-z]+$/.test(step || '')) { console.error('Which step? pool, parents, words, tests, vocabulary, code or ask'); process.exit(1); }
runPython(fileURLToPath(new URL(`${step}.py`, import.meta.url)));

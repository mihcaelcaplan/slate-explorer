// npm run corpus [-- --refresh]   Fetches episode summaries into data/corpus/wikipedia. See README.md.
import { fileURLToPath } from 'node:url';
import { runPython } from '../embed/python.mjs';

runPython(fileURLToPath(new URL('fetch.py', import.meta.url)));

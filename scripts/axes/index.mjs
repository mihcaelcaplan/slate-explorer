// npm run axes   See README.md.
import { fileURLToPath } from 'node:url';
import { runPython } from '../embed/python.mjs';

runPython(fileURLToPath(new URL('build.py', import.meta.url)));

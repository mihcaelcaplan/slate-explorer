// npm run judge   See README.md.
import { fileURLToPath } from 'node:url';
import { runPython } from '../embed/python.mjs';

runPython(fileURLToPath(new URL('judge.py', import.meta.url)));

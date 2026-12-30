// npm run embed [-- --data dir --out file]   Rebuilds public/data/layouts.json.
// Makes a Python virtualenv the first time (needs python3 with venv, and the network for packages and two small models).
import { fileURLToPath } from 'node:url';
import { runPython } from './python.mjs';

runPython(fileURLToPath(new URL('embed.py', import.meta.url)));

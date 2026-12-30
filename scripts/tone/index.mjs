// npm run tone                       reads every show; npm run -s tone -- pitches.json reads new texts. See data/tone/README.md.
import { fileURLToPath } from 'node:url';
import { runPython } from '../embed/python.mjs';

runPython(fileURLToPath(new URL('publish.py', import.meta.url)));

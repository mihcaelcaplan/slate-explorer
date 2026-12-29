// npm run embed [-- --data dir --out file]   Rebuilds public/data/layouts.json.
// Makes a Python virtualenv the first time (needs python3 with venv, and the network for packages and two small models).
import { spawnSync } from 'node:child_process';
import { copyFileSync, existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const venv = process.env.EMBED_VENV || join(here, '.venv');
const python = join(venv, process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const wanted = join(here, 'requirements.txt'), installed = join(venv, 'installed.txt');
const run = (cmd, args) => {
  const r = spawnSync(cmd, args, { stdio: 'inherit' });
  if (r.error) console.error(r.error.message);
  if (r.status !== 0) process.exit(r.status || 1);
};

if (!existsSync(installed) || readFileSync(installed, 'utf8') !== readFileSync(wanted, 'utf8')) {
  run(process.platform === 'win32' ? 'python' : 'python3', ['-m', 'venv', venv]);
  run(python, ['-m', 'pip', 'install', '-q', '-r', wanted]);
  copyFileSync(wanted, installed);
}
run(python, [join(here, 'embed.py'), ...process.argv.slice(2)]);

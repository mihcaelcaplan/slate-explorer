// node scripts/generate/score.mjs <round>
// Runs the judge on every batch of a round (one at a time, so "nearest pitch" means the same batch), writes the
// verdicts into the round file, and measures variety. JUDGE_DIR: a checkout that has the judge (default: this one).
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { OUT, ROOT, ROSTER } from './plan.mjs';

const run = promisify(execFile), judgeDir = process.env.JUDGE_DIR || ROOT;
const path = join(OUT, `round-${process.argv[2]}.json`), file = JSON.parse(readFileSync(path, 'utf8'));
const tmp = mkdtempSync(join(tmpdir(), 'judge-')), batches = Object.keys(file.batches);

async function judge(batch) {
  const mine = file.pitches.filter(p => p.batch === batch), inn = join(tmp, `${batch}.json`), out = join(tmp, `${batch}.out.json`);
  writeFileSync(inn, JSON.stringify(mine.map(({ id, text }) => ({ id, text })))); // the judge never sees the target
  await run('npm', ['run', '-s', 'judge', '--', inn, '--out', out], { cwd: judgeDir });
  const r = JSON.parse(readFileSync(out, 'utf8'));
  if (r.draft && !process.argv.includes('--draft')) throw new Error('the judge is still a draft: it has not been trained on the rosters');
  const by = Object.fromEntries(r.judged.map(j => [j.id, j]));
  for (const p of mine) {
    const { studio, axes, nearest, collapse, notes, masked } = by[p.id];
    p.verdict = { studio, axes, nearest, collapse, notes, masked };
    p.evidence.verdict = { tag: 'calculated', method: `npm run judge, commit ${commit.trim()}, trained on ${r.trained_on.shows} real shows. ${r.trust}` };
  }
  return r;
}
const { stdout: commit } = await run('git', ['log', '-1', '--format=%h', '--', 'scripts/axes'], { cwd: judgeDir });
const first = await judge(batches[0]);
for (const b of batches.slice(1)) await judge(b); // in turn: the judge writes a cache that two runs would spoil
rmSync(tmp, { recursive: true });
file.judge = { commit: commit.trim(), draft: first.draft, trained_on: first.trained_on, trust: first.trust, studio_supported: first.studio_supported };
writeFileSync(path, JSON.stringify(file, null, 2) + '\n');
const py = await run(join(judgeDir, 'scripts/embed/.venv/bin/python'), [join(ROOT, 'scripts/generate/measure.py'), OUT, ROSTER, judgeDir]);
console.log(py.stdout);

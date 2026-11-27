import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join, resolve } from 'node:path';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { installTransportProbe } from './http-transport.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const mode = process.env.BROWSER_MODE ?? 'production';
assert.ok(['production', 'development'].includes(mode));
assert.equal(process.env.SEARCH_RECOVERY_FAULT_EVIDENCE, undefined, 'normal recovery traces only');
assert.equal(process.env.WEB_DIR, undefined, 'observe this checkout only');
const directory = join(root, 'web/test-results/search-transport', mode);
assert.equal(resolve(process.env.TRANSPORT_PROBE_DIRECTORY ?? ''), resolve(directory), 'owned trace directory required');
const git = (...args) => execFileSync('git', ['-C', root, ...args], { encoding: 'utf8' }).trim();
assert.equal(git('status', '--porcelain', '--untracked-files=no'), '', 'tracked source must be clean');
const paths = execFileSync('git', ['-C', root, 'ls-files', '-z'], { encoding: 'utf8' }).split('\0').filter(Boolean);
const sourceSha256 = Object.fromEntries(paths.map(path => [path, createHash('sha256').update(readFileSync(join(root, path))).digest('hex')]));
const checkedOutCommit = git('rev-parse', 'HEAD'), checkedOutTree = git('rev-parse', 'HEAD^{tree}');
// Read the object itself: shallow boundaries hide parents from `git show %P`.
const checkedOutParents = git('cat-file', '-p', 'HEAD').split('\n')
  .filter(line => line.startsWith('parent ')).map(line => line.slice(7));
const requestedHead = process.env.SOURCE_HEAD ?? checkedOutCommit;
assert.match(requestedHead, /^[a-f0-9]{40}$/);
// checkout@v6 defaults to depth 1: a direct parent ID is in the signed merge
// object even when the parent object is absent. Deeper ancestry needs objects.
if (requestedHead !== checkedOutCommit && !checkedOutParents.includes(requestedHead)) {
  git('merge-base', '--is-ancestor', requestedHead, checkedOutCommit);
}
if (process.env.CI) assert.equal(process.env.GITHUB_SHA, checkedOutCommit);
const web = join(root, 'web');
// The fallback keeps source-identity-only calibration independent of installed Next.
// A real runner still needs Next; the wrapper rejects a missing lifecycle trace.
let nextCli = join(web, 'node_modules/next/dist/bin/next');
try { nextCli = createRequire(join(web, 'package.json')).resolve('next/dist/bin/next'); } catch {}
installTransportProbe(directory, {
  schema: 1, mode, requestedHead, checkedOutCommit, checkedOutTree,
  checkedOutParents,
  runId: process.env.GITHUB_RUN_ID ?? null, runAttempt: process.env.GITHUB_RUN_ATTEMPT ?? null,
  nodeVersion: process.version, sourceSha256,
  command: 'node --import diagnostics/preload.mjs web/scripts/verify-search-quiz-recovery.mjs',
  scope: 'runner Node http.request loopback demo assessment API and its matched owned Next CLI lifecycle; browser transport and Next descendants are not observed',
  limitations: 'Shared monotonic time establishes event order, not causality or listener readiness. Synchronous observation may affect timing. Abrupt process/runner termination may leave a partial trace. No historical cause is established.'
}, 5000, { cwd: web, nextCli });

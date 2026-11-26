// Optional isolated SQL runner. Copy into a temporary npm directory containing
// @electric-sql/pglite@0.5.13; no project/runtime dependency is required.
// Usage: node run-populated-fixture-pglite.mjs <absolute fixture SQL path>
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { PGlite } from '@electric-sql/pglite';

assert.equal(process.argv.length, 3, 'provide the fixture SQL path');
const source = await readFile(process.argv[2], 'utf8');
const directive = '\\set ON_ERROR_STOP on';
assert.equal(source.split(directive).length, 2, 'expected one psql directive');
const sql = source.replace(directive, '');
assert.ok(!/^\s*\\/m.test(sql), 'unsupported psql directive');

function replaceOnce(text, before, after) {
  assert.equal(text.split(before).length, 2, `mutation target must occur once: ${before}`);
  return text.replace(before, after);
}

const guard = "               WHEN a.effective_at IS NULL OR a.effective_at > decision_at THEN 'HOLD'\n";
const scenarios = [
  { name: 'fixture-UTC', timezone: 'UTC', sql },
  { name: 'fixture-Asia-Seoul', timezone: 'Asia/Seoul', sql },
  {
    name: 'mutation-remove-future-guard', timezone: 'UTC',
    sql: replaceOnce(sql, guard, ''),
    expectedError: /rights fixture future-only expected HOLD, got ELIGIBLE/,
  },
  {
    name: 'mutation-filter-future-before-selection', timezone: 'UTC',
    sql: replaceOnce(sql, 'WHERE x.content_id=t.content_id',
      'WHERE x.content_id=t.content_id AND x.effective_at <= decision_at'),
    expectedError: /rights fixture future-after-authorized expected HOLD, got ELIGIBLE/,
  },
  {
    name: 'mutation-exclusive-start', timezone: 'UTC',
    sql: replaceOnce(sql, 'a.effective_at > decision_at', 'a.effective_at >= decision_at'),
    expectedError: /rights fixture effective-boundary expected ELIGIBLE, got HOLD/,
  },
  {
    name: 'mutation-inclusive-expiry', timezone: 'UTC',
    sql: replaceOnce(sql, 'a.expires_at <= decision_at', 'a.expires_at < decision_at'),
    expectedError: /rights fixture expiry-boundary expected HOLD, got ELIGIBLE/,
  },
];

const report = {
  scope: 'SYNTHETIC_PGLITE_WASM_ONLY; native PostgreSQL/psql and live integration NOT_RUN',
  executedAtUtc: new Date().toISOString(),
  nodeVersion: process.version,
  sourceSha256: createHash('sha256').update(source).digest('hex'),
  cases: [],
};
for (const scenario of scenarios) {
  const notices = [];
  // No dataDir or connection URL: each case gets a new in-memory database.
  const db = new PGlite();
  const options = { onNotice: (notice) => notices.push(notice.message) };
  let observedError = null;
  try {
    const version = (await db.query('SELECT version() AS version')).rows[0].version;
    await db.query("SELECT set_config('TimeZone', $1, false)", [scenario.timezone]);
    if (scenario.expectedError) {
      await assert.rejects(db.exec(scenario.sql, options), (error) => {
        assert.equal(error.code, 'P0001', 'expected a fixture assertion, not setup/syntax failure');
        assert.match(error.message, scenario.expectedError);
        observedError = { sqlstate: error.code, message: error.message };
        return true;
      });
      await db.exec('ROLLBACK');
    } else {
      await db.exec(scenario.sql, options);
      assert.equal(notices.filter((n) => n.startsWith('SYNTHETIC rights fixture ')).length, 11);
      assert.ok(notices.some((n) => n.startsWith('SYNTHETIC rights assertions PASS: 11;')));
    }
    const remaining = (await db.query(`
      SELECT
        (SELECT count(*)::int FROM pg_roles
          WHERE rolname IN ('sec11_fixture_reader','sec11_fixture_snapshot')) AS roles,
        (SELECT count(*)::int FROM pg_namespace
          WHERE nspname = 'sec11_fixture') AS schemas
    `)).rows[0];
    assert.deepEqual(remaining, { roles: 0, schemas: 0 }, 'rollback must remove fixture objects');
    report.cases.push({
      name: scenario.name, result: 'PASS', version,
      expectedMutationRejected: Boolean(scenario.expectedError),
      observedError,
      fixtureObjectsAfterRollback: remaining,
      notices: notices.filter((n) => n.startsWith('SYNTHETIC')),
    });
  } finally {
    await db.close();
  }
}
console.log(JSON.stringify(report, null, 2));

# Request body lifecycle source evidence

The three request body reports in PR11 CI #63 had `sourceHead` and
`checkoutHead`, but no per-file source hashes. That historical run and its
original ZIPs remain unchanged. This follow-up provides new evidence only.

Before starting a custom/CLI probe, `collectBodyLifecycleSource` records:

- `sourceHead`: the requested PR head from `SOURCE_HEAD`, or null locally.
- `checkoutHead` and `checkoutTree`: actual Git checkout identity. A CI merge
  commit can differ from the requested head; neither is substituted for the other.
- `runId` and `runAttempt`: GitHub run identity, or null outside Actions.
- `manifestScope`: `git-tracked web files`; SHA-256 keys are relative to `web/`.
- `sourceSha256`: raw bytes of every tracked web file, including the probe and
  manifest helper. Untracked/generated evidence is excluded.
- `trackedWebChanges`: Git's tracked web worktree/index status. An empty value
  means no tracked changes; a local dirty checkout is reported explicitly.

Git failures, missing tracked bytes and empty manifests stop the probe before
it starts a child server. A subsequent probe/startup/assertion failure still
writes a FAIL report with the successfully collected source evidence.

The existing filenames remain `after-wire.json`, `cli-production-wire.json`
and `cli-development-wire.json`. The custom `--baseline` report also receives
the metadata. Existing lifecycle assertions, runtime observations, source-head
fields, capacity evidence and seven-day retention are preserved.

The manifest binds only listed tracked web source bytes. It does not cover
root ontology files, workflow sources, installed dependencies, build output,
external hosting or test coverage completeness. It does not backfill CI #63.

Run the dependency-free failure/byte/identity regression:

```sh
node --test scripts/verify-body-lifecycle-source.mjs
```

The normal PR workflow also runs the existing three actual lifecycle probes
against the built application. Those new reports must be checked against the
new submitted source; the historical CI #63 success is not reused as their result.

Only test scripts, this note and a regression step change. Product routes,
4096-byte body limit, ten-second read deadline, Origin/ownership checks,
canonical DTO V1, package files and publication HOLD are unchanged.

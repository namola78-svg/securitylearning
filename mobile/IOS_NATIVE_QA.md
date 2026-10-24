# iOS native validation

This integration candidate adds PR #42's iOS gate on PR #41's Android/CI
head `54eb0b860b7fcc116b6afbfb0ffc90e01af7a7c3`. The iOS verifier and app
configuration are imported unchanged from `c81ce945478b6eea52e41513b82634d07bc0accc`.
Both branches originate at PR #32, `3ddc7c6744f09724a2b7ca3df90ae773915f165e`.
Android checkpoint QA and iOS Hermes export do not count as passing this gate. No operational deployment, Apple
account, distribution certificate, App Store or TestFlight upload is involved.

## Execution

The integration workflow defaults to `IOS_USE_CHECKPOINT=0`: CNG, CocoaPods and
an unsigned Release simulator build run from this candidate's exact source HEAD.
The combined tracked-source inventory differs from the historical iOS build,
so its strict checkpoint check would reject reuse. Do not relax that binding
or attribute either source PR's native pass to this integration HEAD.
Android builds a fresh APK and binds its separate native job to the same
run/attempt, source tree, complete source hashes and exact APK bytes.
POC and web jobs run independently. Compare actual source-tree hashes before
claiming that all platform results cover the same candidate.

The first integration attempt (HEAD `811bf133c6872ea21b1ad57c0a396c20959a506b`,
iOS run `40077367656`) stopped before the native build: the online Expo
compatibility check required newly published Expo 58.0.19 / Router 58.0.26.
The follow-up pins those exact versions and regenerates the root lockfile with
npm. This includes their transitive patch dependencies; it does not disable
the compatibility check. Earlier native passes remain historical only.

Historical checkpoint mode remains available only for its original exact source
inventory and QA-only overrides. Native QA #2 (run `39942417178`, source
`281bef2a1da39463a9b7cbb118471c1c1d0750e3`) built the old app successfully,
then failed UI setup after selecting an incompatible device. QA #4 later
verified that exact old app. These are historical results, not this candidate's
results. The pinned checkpoint expires on 2026-11-22. Any app, dependency,
fixture, added path or other source change blocks its reuse. Device selection
uses each runtime's supportedDeviceTypes, preferring iPhone 17 Pro.

`Mobile iOS native QA` uses the GitHub-hosted `xcode-27` preview macOS image.
The actual image version, Xcode build, SDKs, CocoaPods, Node and simulator runtime
are retained with each run. Queue capacity or image incompatibility is a blocker,
not a passing test. The host must provide Node 24, Xcode with an available iPhone
runtime and `simctl`, CocoaPods, passwordless sudo/PF and outbound dependency
downloads. Maestro CLI 2.11.0 is downloaded with its exact release SHA-256 and is
used only on the test host. It is not included in the application.

From a **clean, disposable macOS checkout**, after installing those host tools:

```sh
python3 scripts/verify-mobile-ios.py prepare
npm ci --no-audit --no-fund
npm test
npm run verify:fixture
npm run typecheck
python3 scripts/verify-mobile-ios.py build
python3 scripts/verify-mobile-ios.py verify
python3 scripts/verify-mobile-ios.py cleanup
python3 scripts/verify-mobile-ios.py finalize
```

The verifier changes one PF anchor on the disposable host and releases its PF
enable token in `finally`; CI also runs cleanup with `if: always()`. It preserves
established host connections, denies new external IPv4/IPv6 connections and
allows loopback for the native driver. It requires both a successful baseline
external HTTPS connection and a failed new connection under the active blocking
rule. If PF is unsupported, the offline gate fails. A simulated status-bar radio
icon does not establish offline operation. Do not run on a personal/shared Mac.

## Build and test contract

- Generate the ignored `ios/` directory with locked Expo CNG inputs; run CocoaPods.
- Build a Release `.app` for `iphonesimulator` with signing disabled. Inspect its
  bundle identifier, embedded Hermes bytecode, microphone/speech usage keys and
  background audio modes. Preserve the exact simulator `.app` ZIP and hashes.
- Warm the UI driver online, then uninstall and reinstall the demo, removing its
  initial state before the counted tests. Do not start Metro or Expo Go.
- Under the verified block, start the Korean UI and inspect the seven-programme
  heading and synthetic example notice. Enter `ISMS`, select ISMS-P and inspect
  the result count and native selected state.
- Wait for AsyncStorage's on-disk search record; terminate the process, confirm
  its PID is gone, launch a different PID and inspect the saved query/filter.
- Open flashcards; select `fc-2` (identification/authentication), reveal the
  explanation and wait for its on-disk record. Terminate and launch another PID;
  reopen flashcards, confirm that card and the initially hidden explanation.
- Search, catalogue and persistence semantics reuse the unchanged portable
  packages and 15 existing tests. This does not make mocked storage tests proof
  of native persistence.

## Evidence and result interpretation

The 30-day `mobile-ios-<source-head>` artifact holds the simulator app ZIP, full
tracked-source SHA-256 binding, native inputs, toolchain inventory, build logs,
network rule/probe evidence, per-phase JUnit/text logs and native/gate JSON.
Raw driver screenshots remain temporary and are not uploaded.

`gate.json = PASS` requires both build and all six native groups to pass, followed
by a successful workflow. Missing prerequisites or unfinished tests retain
`NOT_RUN`/`VALIDATION_HOLD`; failures retain their failing phase and completed
groups. Never replace these with Android results or bundle export success.

Scope remains six credentials plus one educational programme, Korean POC,
SYNTHETIC / UNKNOWN / PROPOSED / HOLD. Audio/TTS/STT/voice/microphone remain
excluded. This validates one simulator, explicit termination and relaunch; it
does not prove physical-device behavior, low-memory eviction, reboot,
background lifecycle, all iOS releases, visual accessibility or Korean IME input.

Official references checked on 2026-10-23:

- https://docs.expo.dev/guides/local-app-production/
- https://expo.dev/changelog/sdk-58
- https://github.com/actions/runner-images/issues/14404
- https://docs.maestro.dev/reference/commands-available/assertvisible
- https://docs.maestro.dev/reference/commands-available/launchapp
- https://github.com/mobile-dev-inc/Maestro/releases/tag/cli-2.11.0

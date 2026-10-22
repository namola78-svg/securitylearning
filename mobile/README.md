# SecurityLearning mobile POC

Offline bundle of locally authored synthetic programme/concept views and flashcards.
The first flow is programmes → search → concept → flashcards, with search conditions
and card selection saved on the device. UI text is Korean in this POC.

## Run

From the repository root, using Node 24:

```sh
npm ci
npm run mobile
```

Expo Go/development build compatibility must be checked for the installed SDK.
For local Android execution use Android Studio or a device; local iOS Simulator
requires macOS/Xcode. This Linux implementation environment does not run either.

```sh
npm test
npm run verify:fixture
npm run typecheck
npm run export --workspace @securitylearning/mobile
npx playwright install chromium
node scripts/verify-mobile-browser.mjs
```

The browser check starts and stops its own loopback static server. Optional
`MOBILE_BROWSER_EXECUTABLE` can point to an installed Chromium. It records the
actual browser version. A web check is not an Android/iOS device test.

## Boundaries

- Six credentials and one education programme retain their route and canonical IDs.
- DTO V1 and rights/review/publication decisions remain in the existing adapter.
  The portable contracts are view shapes, not replacement canonical authority.
- All bundled examples remain SYNTHETIC / UNKNOWN / PROPOSED / HOLD.
- No assessment API, authentication, billing, push, audio, voice, or microphone flow.
- Local AsyncStorage contains only versioned search filters/card IDs. It is not
  encrypted and contains no credentials, score authority, or exam answer keys.
- Storage hydration completes before screens become interactive. Corruption resets
  preferences; storage failure keeps an in-memory session. Writes are serialized.
- Android/iOS export produces JavaScript/Hermes bundles, not signed APK/AAB/IPA.
- The shared source is in `packages/`. Web imports it through thin relative wrappers
  so the existing independent `web/package-lock.json` install remains supported.
- Root workspaces contain `mobile` and `packages/*`; `web` keeps its separate install.
  Do not mix the two lockfile installation scopes.

## Fixture and source evidence

`node scripts/sync-mobile-fixture.mjs` snapshots only public, locally authored demo
views. `--check` refuses drift and checks the original source digests. Server-only
definitions and answer keys are never imported by this exporter or mobile entry.

The new Mobile POC CI records **all tracked repository sources**, including shared
packages, plus export hashes. Existing web-only report fields retain their stated
scope and do not prove the complete shared dependency graph by themselves.
Export hashes identify bytes from that run; the small report artifact does not
archive every exported bundle. Existing web CI continues separately.

## Reference

The user's reference is https://yozm.wishket.com/magazine/detail/4001/ .
Only its title, introduction and search excerpts were accessible during review.
The monorepo/Expo approach is a reference, not a one-week delivery estimate.
Preparation plan: SecurityLearning-Mobile-Transition-Plan-20261022.html.
Official guidance:

- https://docs.expo.dev/guides/monorepos/
- https://docs.expo.dev/router/installation/
- https://docs.expo.dev/versions/latest/sdk/async-storage/

The original Next 16.4.0 build emitted a known-vulnerability upgrade advisory.
The web dependency version is unchanged by this mobile POC.

# SecurityLearning mobile POC

Separate iOS native build/offline/process-restoration gate: [IOS_NATIVE_QA.md](IOS_NATIVE_QA.md).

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

## Android internal test APK

`Mobile Android APK` CI generates Android sources from the locked Expo template,
then builds a standalone APK for ARM64 and x86_64 with embedded Hermes bytecode.
The temporary package identifier is `com.securitylearning.demo`. The release
variant uses the template's **public debug signing key**, with minification off;
it is only an internal demo and is not a store release or a production identity.
No EAS account, production signing key, or store submission is involved.

With the Android SDK (platform `android-37.0`, build-tools 37.0.0,
NDK 27.1.12297006, CMake 3.22.1),
Java 17 and Node 24 installed, run from the repository root:

```sh
node scripts/build-mobile-android.mjs
python scripts/inspect-mobile-apk.py
# On an already running, disposable Android emulator only:
python scripts/verify-mobile-android.py
```

The last command installs the demo and disables the emulator's network. It checks
native search input/filter selection, flashcard navigation/reveal, and persisted
query/course/card after `am force-stop` and a new process. It does not simulate
low-memory eviction, reboot, or prove behavior on a physical ARM64 device or iOS.
The APK inspector checks its signer, embedded Hermes bytecode, both ABIs, and
absence of microphone permission. Generated `android/` and `ios/` directories are
ignored; app configuration and the pinned lockfile are the editable source.
The local CNG plugin adds AGP's `compileSdkMinor = 0` to Android modules using
compile SDK 37, matching Google's published `android-37.0` platform. It leaves
the template's target SDK unchanged and does not edit installed dependencies.

CI retains the exact APK, its SHA-256, all tracked source digests, generated native
input digests, run/attempt/checkout identity and native UI report. An APK upload
alone is not a passing QA result: `apk.json` and `native-ui.json` must both say
`PASS` in a successful workflow. No native screenshot is published by this check.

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
- https://docs.expo.dev/workflow/continuous-native-generation/
- https://docs.expo.dev/guides/local-app-production/
- https://developer.android.com/tools/adb

The original Next 16.4.0 build emitted a known-vulnerability upgrade advisory.
The web dependency version is unchanged by this mobile POC.


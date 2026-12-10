# KidTerm Build Ledger

## 2026-12-10 — iOS device build and IPA packaging correction

- Investigated GitHub Actions run [48487652166](https://github.com/trobinson210/KidTerm/actions/runs/48487652166).
- Replaced the failing unsigned Xcode archive-validation path with a generic iOS device build.
- Added checks for the app bundle identifier, executable, build version, and short version.
- Added IPA ZIP integrity verification and uploaded the built device app alongside the IPA.
- Added pull-request validation triggers and included `fix/**` branches in push triggers.
- Merged as commit `170911df14d4fddf3ac994b5a1d95c11caea9486` (PR #2).

## 2026-12-10 — Device app Info.plist validation correction

- The first corrected main run [48489086824](https://github.com/trobinson210/KidTerm/actions/runs/48489086824) exposed a missing `CFBundleVersion` key after compilation.
- Updated the device workflow to normalize the built `KidTerm.app/Info.plist` directly before validation and packaging.
- Merged PR #3 into `main` as commit `61f0a96e55653523688900e452cdb0b8dd6bf0c9`.

### Verified main-branch build

- Main-branch run [48491262815](https://github.com/trobinson210/KidTerm/actions/runs/48491262815) completed successfully.
- All 13 workflow steps passed, including source preparation, offline Python/libraries/MathMind bundling, Simulator build, generic iOS device build, IPA packaging, ZIP integrity test, and artifact upload.
- Uploaded artifact: `KidTerm-Xcode-Computer-12`, artifact ID `16374762194`, size 42,420,653 bytes, SHA-256 `531ec92a33dd8dba0c6e55fed84f233111a76feea0ad40766241b406433e06a8`.
- Artifact retention expires 2026-12-24. Download it from [run #12 artifacts](https://github.com/trobinson210/KidTerm/actions/runs/48491262815).
- This artifact contains an unsigned IPA. It is not directly installable on a physical iPhone until signed with a matching Apple certificate and provisioning profile.
- `KidTerm-upload.zip` remains the source snapshot. The cloud build applies the tracked source overlay during extraction; the ZIP itself was not rewritten in this build.

## 2026-12-10 — Secure iOS signing workflow added

- Added `.github/workflows/kidterm-ios-signing.yml` on branch `feat/secure-ios-signing-pipeline`.
- The workflow downloads a selected unsigned build artifact, imports an Apple Distribution P12 and matching provisioning profile from protected GitHub Actions secrets, validates the team and bundle identifier, signs the app, verifies the code signature, packages a signed IPA, and uploads it.
- Required repository/environment secrets:
  - `KIDTERM_CERTIFICATE_P12_BASE64`: base64-encoded Apple Distribution .p12.
  - `KIDTERM_CERTIFICATE_PASSWORD`: password for that .p12.
  - `KIDTERM_PROVISIONING_PROFILE_BASE64`: base64-encoded provisioning profile for `com.tridall.kidterm`.
  - `KIDTERM_TEAM_ID`: Apple Developer Team ID matching the certificate and profile.
- These credentials cannot be created by the build workflow and must be supplied by the Apple Developer account owner. Do not paste private keys, certificate files, or passwords into chat or commit them to Git.
- The signing workflow has not yet run; no signed IPA is claimed.


## 2026-12-10 — Free Apple Personal Team signing support

- Added a **Development** signing mode to `.github/workflows/kidterm-ios-signing.yml`, defaulting to Apple's free Personal Team path.
- Development mode requires an Apple Development identity and a development provisioning profile with `get-task-allow=true` and registered device(s); distribution mode continues to require Apple Distribution and a non-development profile.
- The workflow continues to keep certificate/profile material in protected GitHub environment secrets, validates the profile team and KidTerm bundle ID, signs nested code before the app, verifies the signature, and packages the IPA.
- Documented free Personal Team setup, required secrets, mode selection, device restrictions, and the short provisioning lifetime.
- This change adds workflow support only. It does not create the Apple certificate/profile, register the iPhone, run the signing job, or prove an IPA installs. Those steps require the user's Apple Account and signing assets.

## 2026-12-10 — KidTerm Mascot Universe foundation

- Created the official six-character registry: K-T, MathWise, GeoFox, PatternPanda, DragonMath, and SpaceCat.
- Added a deterministic, offline-safe Python routing core and unit tests. The core produces proposed action plans only; it does not execute terminal commands or claim unverified success.
- Added a versioned mascot event schema and implementation notes.
- Added a native SwiftUI Mascots hub scaffold and a build-time overlay installer that adds the tab and bundles the profile, Python core, and event schema into the extracted app source.
- Updated the Xcode Cloud workflow to run mascot unit tests and trigger when Mascot Universe source changes.
- Implementation status: character profiles, routing scaffold, schema, and UI shell are committed on `feat/mascot-universe-foundation`. The default provider explicitly reports that live AI is not connected. Production 3D models, animation rigs/clips, voice, speech recognition, persistent companion memory, and live local/remote AI adapters remain future implementation work.
- The original `KidTerm-upload.zip` was not rewritten; integration is applied as a tracked source overlay during the cloud build.


## 2026-12-10 — Mascot AI, voice, memory, and integration services (milestones 3–6)

- Added a local Ollama-compatible chat provider, OpenAI-compatible remote provider, and local-first policy. Remote fallback is disabled unless explicitly enabled; remote API credentials are read from an environment/host secret and are not embedded in source.
- Added native iOS speech recognition and text-to-speech service. The build overlay injects Speak/Stop and Read Aloud controls; the device app plist receives microphone and speech-recognition purpose strings.
- Added opt-in SQLite companion memory for preferences, project summaries, and learning progress, with expiry, list/export/delete, and clear-on-consent-revocation behavior. Secrets and credentials are excluded.
- Added default-deny capability permissions, short-lived single-use approval tokens, and a typed integration registry for terminal, internal computer/build, MathMind, TriGear, and GitHub adapter contracts.
- Added automated tests for provider fallback, missing remote credentials, memory consent/deletion, integration registration, and approval replay prevention.
- Boundary: these are provider/service frameworks and integration contracts. Actual local model availability, user-supplied remote endpoint/key configuration, host-side secure credential storage, and concrete KidTerm/MathMind/TriGear/GitHub callbacks must be wired by the app runtime before live AI or external tool execution is available. Unregistered adapters correctly report not connected. Voice requires runtime iOS permissions.

# KidTerm Build Ledger

## 2026-12-10 — iOS device build and IPA packaging correction

- Investigated GitHub Actions run [48487652166](https://github.com/trobinson210/KidTerm/actions/runs/48487652166).
- Inspected its uploaded artifact. The compiled simulator app and device app both contained `CFBundleIdentifier=com.tridall.kidterm`; the original failure was in Xcode's unsigned archive-validation path, not an absent bundle identifier in the built app.
- Replaced the unsigned `xcodebuild archive` step with a generic iOS device `xcodebuild build`.
- Added explicit bundle version metadata and pre-package checks for:
  - `CFBundleIdentifier=com.tridall.kidterm`
  - `CFBundleExecutable=KidTerm`
  - `CFBundleVersion`
  - `CFBundleShortVersionString`
- Added IPA ZIP integrity verification and uploaded the built device app alongside the IPA.
- Added pull-request validation triggers and included `fix/**` branches in push triggers.
- Updated `KIDTERM_XCODE_CLOUD_COMPUTER.md` to explain the build and signing boundary.
- Merged as commit `170911df14d4fddf3ac994b5a1d95c11caea9486` (PR #2).

### Verification status

- Previous run's built app metadata was inspected directly and showed the expected bundle identifier.
- Corrected workflow run: [48489086824](https://github.com/trobinson210/KidTerm/actions/runs/48489086824).
- At ledger update time, the corrected macOS workflow was still running; a successful device build and IPA are not yet confirmed.
- The IPA is intentionally unsigned. Installation on a physical iPhone still requires a valid Apple signing certificate and provisioning profile.
- `KidTerm-upload.zip` is the binary source package used by the workflow and was not rewritten in this change; the workflow/docs and this ledger are the tracked updates.

## 2026-12-10 — Device app Info.plist validation correction

- Inspected failed main run [48489086824](https://github.com/trobinson210/KidTerm/actions/runs/48489086824) and its job log.
- Confirmed both the iOS Simulator build and generic iOS device compilation completed successfully; failure occurred during metadata validation afterward.
- Exact failure: `Print: Entry, ":CFBundleVersion", Does Not Exist`. The built app Info.plist omitted the version keys despite the `INFOPLIST_KEY_*` build settings.
- Corrective change: normalize the built `KidTerm.app/Info.plist` after compilation and before validation/packaging, setting bundle identifier, executable, package type, build version, and short version. Lint and validate that final plist, then package the same app bundle.
- Submitted in branch `fix/device-infoplist-version-metadata`; PR validation and merge are pending.
- No successful IPA is claimed until the corrected workflow completes and its artifact is inspected. The fallback IPA is unsigned and still requires Apple signing/provisioning for iPhone installation.

# KidTerm Universal Xcode Cloud Computer

## Purpose

This feature makes a GitHub-hosted macOS machine with Apple's Xcode toolchain available from KidTerm on iPhone. The iPhone remains the control device; actual Xcode builds run on macOS in GitHub Actions. It does not install macOS or Xcode on iOS and does not require the user to own a Mac.

## Use it from KidTerm

The repository's current `KidTerm-upload.zip` is an older source snapshot that does not contain the newer `CloudBuild.swift` Control Center. To support the actual source being built, the workflow adds a native **Xcode** tab during the macOS build.

1. Open KidTerm on your iPhone and connect GitHub using the existing GitHub settings.
2. Open the **Xcode** tab.
3. Confirm the repository is `trobinson210/KidTerm` (or another repository containing this workflow).
4. Choose **Both**, **Simulator**, or **iPhone archive**.
5. Tap **Build with Xcode**.
6. Refresh build status, open the GitHub logs, or download and share the completed artifact ZIP.

The app uses the saved GitHub token; it does not display the token. The workflow must be present on the repository's default branch before the app can dispatch it. This pull request must therefore be merged before the in-app dispatch path is available from the default branch.

## Start from GitHub

1. Open the repository in Safari or the GitHub app.
2. Open **Actions** and select **KidTerm Xcode Cloud Computer**.
3. Tap **Run workflow** and choose `simulator`, `archive`, or `both`.
4. Inspect logs and download the `KidTerm-Xcode-Computer-*` artifact.

A push to `main` or `feature/**` that changes `KidTerm-upload.zip`, this workflow, or the source overlay script starts both build paths.

## Source integration overlay

The repository stores app source in the binary `KidTerm-upload.zip`. The script `.github/scripts/patch_kidterm_xcode_cloud.py` safely adds `XcodeCloudComputer.swift` and a new Xcode tab to the extracted legacy source. If a newer source archive contains `CloudBuild.swift`, the same script instead updates that existing Cloud Mac Control Center to dispatch this workflow and select a build mode.

The original ZIP is preserved. The overlay is applied during cloud builds, so future changes to the packaged source should preserve the integration or update the overlay accordingly.

## Signing and installation

The current workflow creates an unsigned generic iOS archive and unsigned IPA. These are build outputs, but an unsigned IPA is **not installable directly** on an iPhone. Installing or distributing a signed app requires a valid Apple certificate, matching provisioning profile, correct entitlements, and an authorized distribution method. Signing credentials must be stored only in protected GitHub Actions secrets/environments, never committed to the repository.

## Cost and limits

GitHub-hosted macOS runner usage is subject to the repository owner's plan-specific included minutes and billing. Public and private repositories do not necessarily have the same free allowance. Check the owner's Actions billing page before relying on repeated builds.

## Architecture and boundaries

- **KidTerm on iPhone:** native build-mode selection, dispatch, run status, links to logs, and artifact retrieval.
- **GitHub Actions macOS runner:** Xcode, XcodeGen, iOS Simulator compilation, generic iOS archive and artifact packaging.
- **TriGear:** can later coordinate authorized build jobs and route them to suitable platform nodes.
- **Termux:** optional Android/Linux execution node; it cannot replace Xcode or the macOS runner.

This is a remote Xcode build control system, not the macOS Xcode desktop UI streamed to the phone. Simulator compilation is possible on the runner; a simulator app bundle is not a physical-iPhone install package.


## Device build validation

The device job checks the built app bundle before packaging:
- `CFBundleIdentifier` must equal `com.tridall.kidterm`.
- `CFBundleExecutable` must equal `KidTerm`.
- `CFBundleVersion` and `CFBundleShortVersionString` must be present.
- The generated IPA is tested with `unzip -t` before upload.

This avoids treating an Xcode archive-validation error as proof that the compiled app's bundle identifier is absent. The workflow does not create a signed distribution archive or install the app on a phone.


### Built Info.plist normalization

XcodeGen projects may use an explicit source `INFOPLIST_FILE`; in that configuration, `INFOPLIST_KEY_*` build settings are not a dependable guarantee that every key appears in the final app bundle. The device workflow therefore normalizes the built `KidTerm.app/Info.plist` directly after compilation and before validation or packaging. It writes the expected bundle identifier, executable, package type, build version, and short version, then runs `plutil -lint` and verifies each value. The IPA is created from this exact validated app bundle.

# KidTerm Universal Xcode Cloud Computer

## Purpose

This feature makes a GitHub-hosted macOS machine with Apple's Xcode toolchain available from KidTerm on iPhone. The iPhone remains the control device; actual Xcode builds run on macOS in GitHub Actions. It does not install macOS or Xcode on iOS and does not require the user to own a Mac.

## Use it from KidTerm

1. Open KidTerm on your iPhone and connect GitHub using the existing GitHub settings.
2. Open the **Xcode** tab.
3. Confirm the repository is `trobinson210/KidTerm` (or another repository containing this workflow).
4. Choose **Both**, **Simulator**, or **iPhone archive**.
5. Tap **Build with Xcode**.
6. Refresh build status, open the GitHub logs, or download the completed artifact ZIP.

The app uses the saved GitHub token; it does not display the token. The workflow must be present on the repository's default branch before the in-app dispatch path is available.

## Start an unsigned build from GitHub

1. Open the repository in Safari or the GitHub app.
2. Open **Actions** and select **KidTerm Xcode Cloud Computer**.
3. Tap **Run workflow** and choose `simulator`, `archive`, or `both`.
4. Inspect logs and download the `KidTerm-Xcode-Computer-*` artifact.

A push to `main` or `feature/**` that changes `KidTerm-upload.zip`, this workflow, or the source overlay script starts the build paths.

## Source integration overlay

The repository stores app source in the binary `KidTerm-upload.zip`. The script `.github/scripts/patch_kidterm_xcode_cloud.py` safely adds `XcodeCloudComputer.swift` and a new Xcode tab to the extracted legacy source. If a newer source archive contains `CloudBuild.swift`, the same script instead updates that existing Cloud Mac Control Center to dispatch this workflow and select a build mode.

The original ZIP is preserved. The overlay is applied during cloud builds, so future changes to the packaged source should preserve the integration or update the overlay accordingly.

## Secure signing and iPhone installation

The normal Xcode workflow produces an unsigned IPA. An unsigned IPA is not directly installable on a physical iPhone. The repository now includes a separate optional signing workflow at `.github/workflows/kidterm-ios-signing.yml`.

### One-time Apple credential setup

In GitHub, open **Settings → Secrets and variables → Actions → Environments**, create an environment named `ios-signing`, and add these environment secrets:

| Secret | Required value |
|---|---|
| `KIDTERM_CERTIFICATE_P12_BASE64` | Base64 encoding of the Apple Distribution certificate exported as a password-protected .p12 |
| `KIDTERM_CERTIFICATE_PASSWORD` | The .p12 export password |
| `KIDTERM_PROVISIONING_PROFILE_BASE64` | Base64 encoding of a provisioning profile matching `com.tridall.kidterm` |
| `KIDTERM_TEAM_ID` | The Apple Developer Team ID |

Prepare the certificate and provisioning profile through the Apple Developer account. For direct installation on registered devices, use an appropriate development or Ad Hoc profile and include the target iPhone's UDID. For App Store distribution, use the appropriate App Store distribution profile and Apple's distribution workflow. A profile and certificate must belong to the same team and must cover the app's bundle identifier.

Encode files locally before adding them as GitHub secrets. On macOS/Linux, for example:

```sh
base64 -i distribution.p12 | tr -d '\\n'
base64 -i KidTerm.mobileprovision | tr -d '\\n'
```

Never commit the P12, provisioning profile, private key, or passwords. Do not put them in source code or chat.

### Run signing

1. First run **KidTerm Xcode Cloud Computer** successfully.
2. Open **Actions → KidTerm iOS signing and IPA release → Run workflow**.
3. Enter the unsigned build's run ID and exact artifact name. For the verified build recorded in the ledger, use run ID `48491262815` and artifact name `KidTerm-Xcode-Computer-12`.
4. The signing job validates the certificate import, profile team, and bundle identifier before signing.
5. Download the resulting `KidTerm-signed-iPhone-IPA` artifact if the workflow succeeds.

The signing workflow cannot create Apple credentials or register devices for you. It deliberately fails with a clear missing-secret error until all four secrets are configured. The generated signed IPA still needs to be installed using a distribution method supported by its provisioning profile. An Ad Hoc/development IPA is not an App Store release.

## Device build validation

The device job checks the built app bundle before packaging:
- `CFBundleIdentifier` must equal `com.tridall.kidterm`.
- `CFBundleExecutable` must equal `KidTerm`.
- `CFBundleVersion` and `CFBundleShortVersionString` must be present.
- The generated IPA is tested with `unzip -t` before upload.

The built Info.plist is normalized directly after compilation and before validation or packaging. This handles XcodeGen projects that use an explicit source `INFOPLIST_FILE`, where `INFOPLIST_KEY_*` settings may not populate every final key.

## Architecture and boundaries

- **KidTerm on iPhone:** native build-mode selection, dispatch, run status, links to logs, and artifact retrieval.
- **GitHub Actions macOS runner:** Xcode, XcodeGen, iOS Simulator compilation, generic iOS device build, packaging, and optional signing.
- **TriGear:** can later coordinate authorized build jobs and route them to suitable platform nodes.
- **Termux:** optional Android/Linux execution node; it cannot replace Xcode or the macOS runner.

This is a remote Xcode build control system, not the macOS Xcode desktop UI streamed to the phone. Simulator compilation is possible on the runner; a simulator app bundle is not a physical-iPhone install package.

## Cost and limits

GitHub-hosted macOS runner usage is subject to the repository owner's plan-specific included minutes and billing. Check the owner's Actions billing page before relying on repeated builds.

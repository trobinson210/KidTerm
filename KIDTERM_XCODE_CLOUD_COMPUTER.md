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

The normal Xcode workflow produces an unsigned IPA. An unsigned IPA is not directly installable on a physical iPhone. The repository includes a separate signing workflow at `.github/workflows/kidterm-ios-signing.yml` with two modes:

- **Development (free Personal Team):** uses an Apple Development certificate and a development provisioning profile containing the target iPhone's registered UDID. This is for personal testing, not App Store release. Free Personal Team profiles are short-lived (typically 7 days), so the app must be refreshed/re-signed periodically.
- **Distribution (paid Apple Developer Program):** uses an Apple Distribution certificate and a matching distribution profile.

### Free Apple Personal Team setup

A free Apple Account can sign apps for personal testing through a Personal Team. Apple states that a Personal Team's App IDs, devices, certificates, and provisioning profiles are managed directly in Xcode. The target iPhone must be registered in the development profile. A generic local signing tool cannot independently create Apple's Personal Team authorization or bypass this requirement. The certificate's private key must accompany the Apple-issued development certificate.

1. Use your Apple Account to create/activate a free Personal Team in Apple's developer tooling.
2. Generate an **Apple Development** signing certificate and a **development provisioning profile** for bundle ID `com.tridall.kidterm`, with your iPhone registered.
3. Export the Apple Development certificate **with its private key** as a password-protected `.p12`. Obtain the matching `.mobileprovision` profile.
4. In GitHub, open **Settings → Secrets and variables → Actions → Environments**, create an environment named `ios-signing`, and add the secrets below.
5. Never paste your Apple password, P12, private key, profile, or P12 password into chat or commit them to Git.

### GitHub environment secrets

| Secret | Required value |
|---|---|
| `KIDTERM_CERTIFICATE_P12_BASE64` | Base64-encoded Apple Development P12 for free mode, or Apple Distribution P12 for paid mode |
| `KIDTERM_CERTIFICATE_PASSWORD` | Password used when exporting the P12 |
| `KIDTERM_PROVISIONING_PROFILE_BASE64` | Base64-encoded matching `.mobileprovision` file |
| `KIDTERM_TEAM_ID` | Team ID embedded in the certificate and profile |

Encode the files locally before adding them as GitHub environment secrets. On macOS/Linux:

```sh
base64 -i AppleDevelopment.p12 | tr -d '\n'
base64 -i KidTerm.mobileprovision | tr -d '\n'
```

For a free Personal Team, the profile must have `get-task-allow=true` and contain registered device(s). The signing workflow checks this and requires an Apple Development identity in **Development** mode. **Distribution** mode requires a non-development profile and an Apple Distribution identity. Both modes verify the profile's team and app identifier against `com.tridall.kidterm`.

### Run signing

1. First run **KidTerm Xcode Cloud Computer** successfully.
2. Open **Actions → KidTerm iOS signing and IPA release → Run workflow**.
3. Enter the unsigned build's run ID and exact artifact name. For the verified build recorded in the ledger, use run ID `48491262815` and artifact name `KidTerm-Xcode-Computer-12`.
4. Select **development** for free Personal Team signing, or **distribution** for a paid Developer Program distribution certificate.
5. If successful, download the `KidTerm-signed-iPhone-IPA` artifact.

A development-signed IPA can only install on devices included in its provisioning profile. Free Personal Team provisioning is temporary (commonly 7 days); this workflow does not automatically renew Apple's certificate/profile or install the IPA on the phone. App Store distribution and TestFlight require paid Apple Developer Program membership.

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


### Android / Termux signing-material preparation (investigation)

Android with Termux and OpenSSL can generate a private key and certificate signing request (CSR), protect/export a key in PKCS#12 (.p12) format after the matching Apple-issued certificate is obtained, and Base64-encode files for GitHub Actions secrets. This is preparation only.

**Important limitation for a free Personal Team:** Apple's current account documentation says Personal Team App IDs, devices, certificates, and provisioning profiles are managed directly in Xcode. Free registration on the Apple Developer website does not grant the Certificates, Identifiers & Profiles membership resources needed to independently create these assets in the web portal. A CSR generated in Termux is not an Apple-issued certificate, and it cannot create a provisioning profile. Therefore an Android-only CSR workflow does not currently complete free Personal Team signing.

The existing signing workflow can consume the required files once they legitimately exist:
- `KIDTERM_CERTIFICATE_P12_BASE64`: Base64-encoded PKCS#12 containing the Apple-issued signing certificate and its matching private key.
- `KIDTERM_CERTIFICATE_PASSWORD`: password protecting that PKCS#12 file.
- `KIDTERM_PROVISIONING_PROFILE_BASE64`: Base64-encoded Apple provisioning profile containing the registered iPhone UDID and matching app/certificate authorization.
- `KIDTERM_TEAM_ID`: Apple Team ID matching the profile and certificate.

Do not put Apple passwords, private keys, P12 files, provisioning profiles, or P12 passwords in chat, source control, workflow logs, or public artifacts. Do not use third-party sites that ask for Apple Account credentials or offer unknown enterprise certificates.
